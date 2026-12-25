"""Backend: MQTT subscriber -> SQLite; REST API có JWT (HS256 tự cài, không cần thư viện thêm); phục vụ web.
Chạy: JWT_SECRET=... ADMIN_PASSWORD=... uvicorn app:app --port 8000
Biến môi trường: MQTT_HOST, MQTT_PORT, DB_PATH, OFFLINE_AFTER_S (mặc định 2 chu kỳ của chu kỳ 300 s)."""
import base64, hashlib, hmac, json, mimetypes, os, sqlite3, threading, time
import paho.mqtt.client as mqtt
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

SECRET = os.environ.get("JWT_SECRET", "dev-only-change-me")
ADMIN = (os.environ.get("ADMIN_USER", "admin"), os.environ.get("ADMIN_PASSWORD", "admin"))
DB = os.environ.get("DB_PATH", "agri.db")
TOPIC_ROOT = os.environ.get("TOPIC_ROOT", "agri")
OFFLINE_AFTER = float(os.environ.get("OFFLINE_AFTER_S", 660))
lock = threading.Lock()
db = sqlite3.connect(DB, check_same_thread=False)
db.executescript("""
CREATE TABLE IF NOT EXISTS readings(device TEXT, ts INTEGER, temp REAL, hum REAL, soil REAL, lux REAL, pump INTEGER, mode TEXT, rule TEXT, thr REAL, UNIQUE(device, ts));
CREATE TABLE IF NOT EXISTS events(device TEXT, ts INTEGER, pump INTEGER, mode TEXT, rule TEXT, soil REAL, thr REAL);
CREATE TABLE IF NOT EXISTS status(device TEXT PRIMARY KEY, online INTEGER, ts INTEGER);
""")
db.row_factory = sqlite3.Row


# ---------- JWT HS256 ----------
def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def unb64(s): return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
def sign(data): return b64(hmac.new(SECRET.encode(), data.encode(), hashlib.sha256).digest())

def make_token(user, ttl=12 * 3600):                     # 12 giờ: đủ một buổi demo trên điện thoại
    head = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = b64(json.dumps({"sub": user, "exp": int(time.time()) + ttl}).encode())
    return f"{head}.{body}.{sign(head + '.' + body)}"

def auth(authorization: str = Header(default="")):
    try:
        head, body, sig = authorization.removeprefix("Bearer ").split(".")
        ok = hmac.compare_digest(sig, sign(f"{head}.{body}")) and json.loads(unb64(body))["exp"] > time.time()
    except Exception:
        ok = False
    if not ok:
        raise HTTPException(401, "Token không hợp lệ hoặc đã hết hạn")


# ---------- MQTT ----------
sleep_of = {}  # thiết bị -> giây ngủ giữa hai lần thức (firmware LOW_POWER gửi trong status), 0 = luôn thức
last_rx = {}   # thiết bị -> giờ backend nhận bản tin telemetry gần nhất (đồng hồ ESP32/Wokwi có thể lệch giờ máy chủ)

def on_message(_c, _u, msg):
    try:
        d = json.loads(msg.payload)
    except ValueError:
        return
    kind = msg.topic.rsplit("/", 1)[-1]
    dev = msg.topic.split("/")[-2]
    with lock:
        if kind == "telemetry":
            last_rx[dev] = time.time()
            db.execute("INSERT OR IGNORE INTO readings VALUES(?,?,?,?,?,?,?,?,?,?)", (dev, d["ts"], d["temp"], d["hum"], d["soil"], d["lux"], d["pump"], d["mode"], d.get("rule"), d.get("thr")))
        elif kind == "event":
            # ESP32 gửi lại vài bản ghi gần nhất sau khi nối lại MQTT: bỏ qua sự kiện đã có
            db.execute("INSERT INTO events SELECT ?,?,?,?,?,?,? WHERE NOT EXISTS (SELECT 1 FROM events WHERE device=? AND ts=? AND pump=?)",
                       (dev, d["ts"], d["pump"], d["mode"], d.get("rule"), d["soil"], d.get("thr"), dev, d["ts"], d["pump"]))
        elif kind == "status":
            sleep_of[dev] = int(d.get("sleep_s", 0))
            db.execute("INSERT OR REPLACE INTO status VALUES(?,?,?)", (dev, int(d["online"]), int(time.time())))
        db.commit()

mq = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="backend")
mq.on_message = on_message
mq.on_connect = lambda c, *a: c.subscribe([(f"{TOPIC_ROOT}/+/telemetry", 1), (f"{TOPIC_ROOT}/+/event", 1), (f"{TOPIC_ROOT}/+/status", 1)])
mq.connect_async(os.environ.get("MQTT_HOST", "localhost"), int(os.environ.get("MQTT_PORT", 1883)))
mq.loop_start()

# ---------- API ----------
app = FastAPI(title="Smart Agriculture")

class Login(BaseModel): username: str; password: str
class Cmd(BaseModel): device: str; mode: str | None = None; pump: bool | None = None

@app.post("/api/login")
def login(b: Login):
    if (b.username, b.password) != ADMIN:
        raise HTTPException(401, "Sai tài khoản hoặc mật khẩu")
    return {"token": make_token(b.username)}

def rows(sql, *args):
    with lock: return [dict(r) for r in db.execute(sql, args).fetchall()]

@app.get("/api/devices")
def devices():
    return [r["device"] for r in rows("SELECT DISTINCT device FROM readings ORDER BY device")]

@app.get("/api/latest")
def latest():
    out = rows("SELECT * FROM readings r WHERE ts=(SELECT MAX(ts) FROM readings WHERE device=r.device)")
    st = {s["device"]: s for s in rows("SELECT * FROM status")}
    now = time.time()
    for r in out:
        r["online"] = bool(st.get(r["device"], {}).get("online", 0))
        ref = last_rx.get(r["device"], r["ts"])             # ưu tiên giờ nhận của backend; chưa nhận gì thì dùng ts của thiết bị
        r["age_s"] = max(0, int(now - ref))
        r["stale"] = now - ref > max(OFFLINE_AFTER, 2 * sleep_of.get(r["device"], 0) + 30)   # thiết bị ngủ: chờ đủ 2 chu kỳ
    return out

@app.get("/api/readings")
def readings(device: str, hours: int = 24, points: int = 240):
    """Dữ liệu biểu đồ đã gộp theo khoảng thời gian (trung bình), tối đa ~points điểm, để web luôn nhẹ."""
    now = int(time.time()); since = now - hours * 3600
    first = rows("SELECT MIN(ts) AS t FROM readings WHERE device=? AND ts>?", device, since)[0]["t"]
    if first is None: return []
    bucket = max(1, (now - first) // max(10, points))      # độ phân giải theo khoảng dữ liệu thực có
    return rows("SELECT (ts/?)*? AS ts, AVG(temp) AS temp, AVG(hum) AS hum, AVG(soil) AS soil, AVG(lux) AS lux, "
                "MAX(pump) AS pump, AVG(thr) AS thr FROM readings WHERE device=? AND ts>? GROUP BY ts/? ORDER BY ts",
                bucket, bucket, device, since, bucket)

@app.get("/api/events")
def events(device: str, limit: int = 30):
    return rows("SELECT * FROM events WHERE device=? ORDER BY ts DESC LIMIT ?", device, limit)

@app.get("/api/alerts")
def alerts():
    out = []
    for r in latest():
        if r["stale"] or not r["online"]: out.append({"device": r["device"], "type": "OFFLINE", "msg": "Mất tín hiệu thiết bị"})
        if r["rule"] == "S_SENSOR_FAULT": out.append({"device": r["device"], "type": "SENSOR_FAULT", "msg": "Lỗi cảm biến, bơm đang bị khóa"})
        if r["temp"] > 40: out.append({"device": r["device"], "type": "HIGH_TEMP", "msg": f"Nhiệt độ cao {r['temp']}°C"})
        if r["soil"] < 15: out.append({"device": r["device"], "type": "SOIL_CRITICAL", "msg": f"Đất quá khô {r['soil']}%"})
    return out

@app.post("/api/cmd", dependencies=[Depends(auth)])
def cmd(c: Cmd):
    payload = {k: v for k, v in {"mode": c.mode, "pump": c.pump}.items() if v is not None}
    payload["ts"] = int(time.time())                           # ESP32 bỏ qua lệnh quá 60 s (broker giữ hộ lúc thiết bị ngủ/mất mạng)
    mq.publish(f"{TOPIC_ROOT}/{c.device}/cmd", json.dumps(payload), qos=1)
    return {"sent": payload}

mimetypes.add_type("application/manifest+json", ".webmanifest")   # để điện thoại nhận diện web app cài được
app.mount("/", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "..", "web"), html=True), name="web")
