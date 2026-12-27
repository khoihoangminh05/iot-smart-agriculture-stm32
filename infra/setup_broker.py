"""Chuẩn bị broker riêng (Mosquitto, TLS 8883, có tài khoản) cho hệ thống. Chạy một lần trên laptop:
    python setup_broker.py [--host <IP laptop>] [--devices esp32-garden ...] [--new-certs]
Cần: openssl và docker trong PATH. Tạo ra (đều KHÔNG đưa lên git):
  certs/ca.crt, ca.key         CA tự ký của nhóm (ESP32 và backend dùng ca.crt để kiểm tra broker)
  certs/server.crt, server.key chứng chỉ broker, tên "agri-broker" (+ localhost, mosquitto)
  passwd                       tài khoản MQTT đã băm (mosquitto_passwd)
  broker_secrets.json          mật khẩu MQTT của backend và từng thiết bị
  backend.env                  biến môi trường cho backend chạy bằng docker compose
  ../firmware/wokwi/broker.h   địa chỉ broker, tài khoản và CA cho ESP32 (make_real.py chép kèm)
ESP32 nối tới IP laptop nhưng kiểm tra chứng chỉ theo tên "agri-broker", nên đổi mạng (IP khác) chỉ cần chạy lại
script với --host mới rồi nạp lại firmware, không phải tạo lại chứng chỉ."""
import argparse, hashlib, json, os, secrets, socket, subprocess, sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
CERTS = os.path.join(HERE, "certs")
SNI = "agri-broker"
ap = argparse.ArgumentParser()
ap.add_argument("--host", help="IP của laptop trong mạng mà ESP32 bắt (mặc định: tự dò)")
ap.add_argument("--devices", nargs="+", default=["esp32-garden"])
ap.add_argument("--new-certs", action="store_true", help="tạo lại CA và chứng chỉ (phải nạp lại firmware)")
args = ap.parse_args()


def run(*cmd):
    # openssl trên Windows hay thiếu openssl.cnf: dùng một file cấu hình tối thiểu
    cnf = os.path.join(CERTS, "min.cnf")
    with open(cnf, "w") as f:
        f.write("[req]\ndistinguished_name = dn\n[dn]\n")
    r = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, "OPENSSL_CONF": cnf})
    if r.returncode:
        sys.exit(f"Lỗi khi chạy {' '.join(cmd[:3])}...:\n{r.stderr}")
    return r.stdout


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))        # không gửi gói nào, chỉ để hệ điều hành chọn card mạng đang dùng
        return s.getsockname()[0]
    finally:
        s.close()


# ---- 1. Chứng chỉ ----
os.makedirs(CERTS, exist_ok=True)
p = lambda f: os.path.join(CERTS, f)
if args.new_certs or not os.path.exists(p("server.crt")):
    run("openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "3650", "-subj", "/CN=Agri Nhom STM32 CA",
        "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign,cRLSign",
        "-addext", "subjectKeyIdentifier=hash", "-keyout", p("ca.key"), "-out", p("ca.crt"))
    run("openssl", "req", "-newkey", "rsa:2048", "-nodes", "-subj", f"/CN={SNI}", "-keyout", p("server.key"), "-out", p("server.csr"))
    with open(p("san.ext"), "w") as f:
        f.write(f"subjectAltName=DNS:{SNI},DNS:localhost,DNS:mosquitto,IP:127.0.0.1\n"      # OpenSSL 3 kiểm tra chặt các mục dưới
                "basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\n"
                "extendedKeyUsage=serverAuth\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid,issuer\n")
    run("openssl", "x509", "-req", "-in", p("server.csr"), "-CA", p("ca.crt"), "-CAkey", p("ca.key"), "-CAcreateserial",
        "-days", "3650", "-extfile", p("san.ext"), "-out", p("server.crt"))
    for f in ("server.csr", "san.ext", "ca.srl", "min.cnf"):
        if os.path.exists(p(f)): os.remove(p(f))
    print("Đã tạo CA và chứng chỉ broker (tên agri-broker).")
else:
    print("Giữ chứng chỉ cũ (thêm --new-certs để tạo lại).")

# ---- 2. Tài khoản MQTT ----
sec_file = os.path.join(HERE, "broker_secrets.json")
sec = json.load(open(sec_file, encoding="utf-8")) if os.path.exists(sec_file) else {}
users = sec.setdefault("mqtt", {})
for u in ["backend", *args.devices]:
    users.setdefault(u, secrets.token_urlsafe(18))
json.dump(sec, open(sec_file, "w", encoding="utf-8"), indent=2)
# mosquitto_passwd -U băm cả file "tên mật_khẩu" tại chỗ; chạy trong container nên không cần cài Mosquitto
plain = os.path.join(HERE, "passwd")
with open(plain, "w", newline="\n") as f:
    f.write("\n".join(f"{u}:{pw}" for u, pw in users.items()) + "\n")
run("docker", "run", "--rm", "-v", f"{HERE}:/work", "eclipse-mosquitto:2", "mosquitto_passwd", "-U", "/work/passwd")
print("Tài khoản MQTT:", ", ".join(users))

# ---- 3. Backend: dùng lại mật khẩu quản trị và khóa JWT của run_public.ps1 nếu có ----
pub = os.path.join(HERE, "..", "backend", "public_secrets.json")
ps = json.load(open(pub, encoding="utf-8-sig")) if os.path.exists(pub) else {}
admin_pw = ps.get("admin_password") or sec.setdefault("admin_password", secrets.token_urlsafe(9))
jwt = ps.get("jwt_secret") or sec.setdefault("jwt_secret", secrets.token_urlsafe(32))
json.dump(sec, open(sec_file, "w", encoding="utf-8"), indent=2)
salt = secrets.token_bytes(16)
h = f"pbkdf2_sha256:200000:{salt.hex()}:{hashlib.pbkdf2_hmac('sha256', admin_pw.encode(), salt, 200000).hex()}"
with open(os.path.join(HERE, "backend.env"), "w", newline="\n") as f:
    f.write(f"MQTT_PASS={users['backend']}\nADMIN_PASSWORD_HASH={h}\nJWT_SECRET={jwt}\nPROTECT_READ=1\n")

# ---- 4. ESP32 ----
host = args.host or local_ip()
ca = open(p("ca.crt")).read().strip()
dev = args.devices[0]
hdr = os.path.join(HERE, "..", "firmware", "wokwi", "broker.h")
with open(hdr, "w", encoding="utf-8", newline="\n") as f:
    f.write(f"""// Tạo bởi infra/setup_broker.py - KHÔNG đưa lên git. Có file này thì firmware nối broker riêng qua TLS.
#pragma once
#define MQTT_SECURE 1
const char MQTT_HOST[] = "{host}";      // IP laptop chạy Mosquitto (đổi mạng: chạy lại setup_broker.py --host ...)
const int  MQTT_PORT = 8883;
const char MQTT_SNI[] = "{SNI}";        // tên trong chứng chỉ broker, ESP32 kiểm tra theo tên này
const char MQTT_USER[] = "{dev}";
const char MQTT_PASS[] = "{users[dev]}";
const char MQTT_CA[] = R"EOF(
{ca}
)EOF";
""")
print(f"Đã tạo firmware/wokwi/broker.h: ESP32 nối {host}:8883 (tài khoản {dev}).")
print("Tiếp theo: docker compose up -d --build  (trong thư mục infra), rồi python firmware/make_real.py và nạp lại ESP32.")
