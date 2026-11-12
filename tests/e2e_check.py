"""Kiểm tra đầu–cuối khi broker + backend + simulator đang chạy. python tests/e2e_check.py [http://127.0.0.1:8000]"""
import json, sys, time, urllib.request, urllib.error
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

ok = True
s, lat = call("/api/latest"); ok &= check("latest có dữ liệu", s == 200 and len(lat) > 0)
dev = lat[0]["device"]
ok &= check("cmd không token -> 401", call("/api/cmd", {"device": dev, "mode": "manual"})[0] == 401)
ok &= check("login sai -> 401", call("/api/login", {"username": "admin", "password": "x"})[0] == 401)
s, t = call("/api/login", {"username": "admin", "password": "admin"}); tok = t["token"]
ok &= check("login đúng -> token", s == 200 and tok.count(".") == 2)
ok &= check("cmd manual + bật bơm -> 200", call("/api/cmd", {"device": dev, "mode": "manual", "pump": True}, tok)[0] == 200)
time.sleep(8)
s, lat = call("/api/latest"); ok &= check("thiết bị chuyển manual + bơm bật", lat[0]["mode"] == "manual" and lat[0]["pump"] == 1)
s, ev = call(f"/api/events?device={dev}"); ok &= check("events có rule M_MANUAL", any(e["rule"] == "M_MANUAL" for e in ev))
ok &= check("cmd về auto -> 200", call("/api/cmd", {"device": dev, "mode": "auto"}, tok)[0] == 200)
s, rd = call(f"/api/readings?device={dev}&hours=1"); ts = [r["ts"] for r in rd]
ok &= check(f"readings {len(rd)} mẫu, không trùng ts", len(ts) == len(set(ts)) and len(ts) > 5)
print("alerts:", call("/api/alerts")[1])
sys.exit(0 if ok else 1)
