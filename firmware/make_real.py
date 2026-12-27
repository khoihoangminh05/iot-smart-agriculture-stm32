"""Tạo thư mục sketch cho linh kiện thật: firmware/garden/garden.ino (REAL_HW 1).
Arduino IDE bắt buộc tên thư mục = tên file .ino nên không mở thẳng wokwi/sketch.ino được.
Dùng:  python make_real.py            (DEMO_MODE 1: thời gian rút ngắn, để chạy thử)
       python make_real.py --sleep 1  (bật Deep Sleep)
       python make_real.py --demo 0   (thông số thật: báo cáo 5 phút, bơm tối đa 10 phút, nghỉ 15 phút)
       python make_real.py --public   (dùng broker công cộng dù đã có wokwi/broker.h)
Sau khi sửa wokwi/sketch.ino (ví dụ chỉnh SOIL_RAW_DRY/WET) chạy lại lệnh này."""
import argparse
import os
import re
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "wokwi")
OUT = os.path.join(HERE, "garden")

ap = argparse.ArgumentParser()
ap.add_argument("--demo", type=int, choices=[0, 1], default=1)
ap.add_argument("--sleep", type=int, choices=[0, 1], default=0, help="1: bật Deep Sleep (LOW_POWER 1)")
ap.add_argument("--public", action="store_true", help="bỏ qua broker.h, dùng broker công cộng (không TLS)")
args = ap.parse_args()

secrets = os.path.join(SRC, "secrets.h")
if not os.path.exists(secrets):
    sys.exit("Thiếu wokwi/secrets.h: chép wokwi/secrets.example.h thành secrets.h rồi điền Wi-Fi 2.4 GHz.")
if "TEN_WIFI" in open(secrets, encoding="utf-8").read():
    sys.exit("secrets.h vẫn còn TEN_WIFI/MAT_KHAU: hãy điền Wi-Fi thật.")

text = open(os.path.join(SRC, "sketch.ino"), encoding="utf-8").read()
text, n1 = re.subn(r"^#define REAL_HW\s+\d", "#define REAL_HW   1", text, count=1, flags=re.M)
text, n2 = re.subn(r"^#define DEMO_MODE\s+\d", f"#define DEMO_MODE {args.demo}", text, count=1, flags=re.M)
text, n3 = re.subn(r"^#define LOW_POWER\s+\d", f"#define LOW_POWER {args.sleep}", text, count=1, flags=re.M)
if n1 != 1 or n2 != 1 or n3 != 1:
    sys.exit("Không tìm thấy #define REAL_HW / DEMO_MODE trong sketch.ino")

os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, "garden.ino"), "w", encoding="utf-8", newline="\n").write(text)
for f in ("agri_logic.h", "secrets.h"):
    shutil.copy(os.path.join(SRC, f), os.path.join(OUT, f))
# broker.h (infra/setup_broker.py tạo): có thì firmware nối broker riêng qua TLS; không có thì dùng broker công cộng
broker = os.path.join(SRC, "broker.h")
if os.path.exists(broker) and not args.public:
    shutil.copy(broker, os.path.join(OUT, "broker.h")); mqtt = "broker riêng, TLS 8883"
else:
    if os.path.exists(os.path.join(OUT, "broker.h")): os.remove(os.path.join(OUT, "broker.h"))
    mqtt = "broker công cộng broker.hivemq.com:1883"
print(f"Đã tạo {OUT}\\garden.ino (REAL_HW 1, DEMO_MODE {args.demo}, LOW_POWER {args.sleep}, MQTT: {mqtt}). Mở file này bằng Arduino IDE.")
