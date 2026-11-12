"""Giả lập nút ESP32: đọc cảm biến ảo -> chạy ngưỡng động tại biên -> gửi MQTT.
Có đệm dữ liệu khi mất mạng (đẩy bù kèm timestamp gốc) và nhận lệnh auto/manual từ topic cmd.
Chạy: python esp32_sim.py --interval 5        (đề yêu cầu thật là 300 s)
      python esp32_sim.py --offline-after 20 --offline-for 30   (thử mất mạng)
"""
import argparse, os, collections, json, math, random, time
import paho.mqtt.client as mqtt
from dynamic_threshold import decide

p = argparse.ArgumentParser()
p.add_argument("--host", default=os.environ.get("MQTT_HOST", "localhost")); p.add_argument("--root", default=os.environ.get("TOPIC_ROOT", "agri")); p.add_argument("--port", type=int, default=1883)
p.add_argument("--device", default="esp32-01"); p.add_argument("--interval", type=float, default=5)
p.add_argument("--offline-after", type=float, default=0); p.add_argument("--offline-for", type=float, default=0)
a = p.parse_args()

T = f"{a.root}/{a.device}"
buffer = collections.deque(maxlen=720)       # 60 phút @5 phút = 12 mẫu; dư để thử nghiệm
state = {"mode": "auto", "pump": False, "manual_pump": False}
cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=a.device)
cli.will_set(f"{T}/status", json.dumps({"online": False}), qos=1, retain=True)


def on_message(_c, _u, msg):
    try:
        cmd = json.loads(msg.payload)
    except ValueError:
        return
    if "mode" in cmd: state["mode"] = cmd["mode"]
    if "pump" in cmd and state["mode"] == "manual":
        state["manual_pump"] = bool(cmd["pump"])
    print("[CMD]", cmd)


def on_connect(c, _u, _f, rc, _p=None):
    c.subscribe(f"{T}/cmd", qos=1)          # subscribe trong on_connect để nối lại vẫn nhận lệnh
    c.publish(f"{T}/status", json.dumps({"online": True}), qos=1, retain=True)


cli.on_message = on_message
cli.on_connect = on_connect
cli.reconnect_delay_set(1, 30)
cli.connect(a.host, a.port); cli.loop_start()

t0 = time.time(); soil = 45.0; run_s = 0.0; idle_s = 9999.0
while True:
    now = time.time(); el = now - t0
    online = not (a.offline_after and a.offline_after <= el < a.offline_after + a.offline_for)
    # cảm biến ảo: nhiệt độ/ánh sáng dao động theo "ngày", đất khô dần, bơm làm đất ẩm lên
    day = math.sin(el / 120.0)
    temp = round(30 + 8 * day + random.uniform(-.5, .5), 1)
    hum = round(max(20, min(95, 60 - 25 * day + random.uniform(-2, 2))), 1)
    lux = int(max(0, 60000 * day + random.uniform(-2000, 2000)))
    soil = max(0, min(100, soil - (0.6 + 0.02 * temp) * a.interval / 5 + (4 * a.interval / 5 if state["pump"] else 0)))
    if state["mode"] == "auto":
        pump, rule, thr = decide(soil, temp, hum, lux, state["pump"], run_s, idle_s)
    else:
        pump, rule, thr = state["manual_pump"], "M_MANUAL", None
    if pump: run_s += a.interval; idle_s = 0
    else: run_s = 0; idle_s += a.interval
    changed = pump != state["pump"]; state["pump"] = pump
    msg = {"ts": int(now), "device": a.device, "temp": temp, "hum": hum, "soil": round(soil, 1),
           "lux": lux, "pump": int(pump), "mode": state["mode"], "rule": rule, "thr": thr}
    if online:
        while buffer:                                   # đẩy bù dữ liệu cũ (timestamp gốc)
            cli.publish(f"{T}/telemetry", json.dumps(buffer.popleft()), qos=1)
        cli.publish(f"{T}/telemetry", json.dumps(msg), qos=1)
        if changed: cli.publish(f"{T}/event", json.dumps(msg), qos=1)
        print("[SEND]", msg, flush=True)
    else:
        buffer.append(msg); print(f"[BUFFER {len(buffer)}]", msg, flush=True)
    time.sleep(a.interval)
