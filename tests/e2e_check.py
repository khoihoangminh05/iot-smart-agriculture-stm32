"""Kiểm tra đầu–cuối khi broker + backend + thiết bị (hoặc simulator) đang chạy. Lệnh thử sẽ bật bơm thủ công một lần. python tests/e2e_check.py [http://127.0.0.1:8000]"""
import json, os, sys, time, urllib.request, urllib.error
sys.stdout.reconfigure(encoding="utf-8")
B = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"

def call(path, body=None, token=None):
    h = {"Content-Type": "application/json"}
    if token: h["Authorization"] = "Bearer " + token
    r = urllib.request.Request(B + path, json.dumps(body).encode() if body is not None else None, h)
    try:
        with urllib.request.urlopen(r, timeout=10) as f: return f.status, json.loads(f.read())
    except urllib.error.HTTPError as e: return e.code, None

def check(name, ok): print(("PASS " if ok else "FAIL ") + name); return ok

def admin_password():
    """Mật khẩu admin: biến E2E_PASSWORD, nếu không có thì backend/public_secrets.json (khi chạy công khai/Docker), cuối cùng là admin."""
    if os.environ.get("E2E_PASSWORD"): return os.environ["E2E_PASSWORD"]
    f = os.path.join(os.path.dirname(__file__), "..", "backend", "public_secrets.json")
    if os.path.exists(f): return json.load(open(f, encoding="utf-8-sig"))["admin_password"]
    return "admin"

ok = True
s0 = call("/api/latest")[0]
print("API đọc không token:", s0, "(401 = đang bật PROTECT_READ)")
ok &= check("cmd không token -> 401", call("/api/cmd", {"device": "x", "mode": "manual"})[0] == 401)
ok &= check("login sai -> 401", call("/api/login", {"username": "admin", "password": "x"})[0] == 401)
s, t = call("/api/login", {"username": "admin", "password": admin_password()}); tok = (t or {}).get("token", "")
ok &= check("login đúng -> token", s == 200 and tok.count(".") == 2)
if not tok: sys.exit(1)
s, lat = call("/api/latest", token=tok); ok &= check("latest có dữ liệu", s == 200 and len(lat) > 0)
dev = lat[0]["device"]; t0 = int(time.time())
ok &= check("cmd manual + bật bơm -> 200", call("/api/cmd", {"device": dev, "mode": "manual", "pump": True}, tok)[0] == 200)
time.sleep(8)
s, lat = call("/api/latest", token=tok); ok &= check("thiết bị chuyển manual", lat[0]["mode"] == "manual")
s, ev = call(f"/api/events?device={dev}", token=tok)
ok &= check("events có lần bật bơm M_MANUAL mới", any(e["rule"] == "M_MANUAL" and e["ts"] >= t0 - 30 for e in ev))
ok &= check("cmd về auto -> 200", call("/api/cmd", {"device": dev, "mode": "auto"}, tok)[0] == 200)
s, rd = call(f"/api/readings?device={dev}&hours=1", token=tok); ts = [r["ts"] for r in rd]
ok &= check(f"readings {len(rd)} mẫu, không trùng ts", len(ts) == len(set(ts)) and len(ts) > 5)
print("alerts:", call("/api/alerts", token=tok)[1])
sys.exit(0 if ok else 1)
