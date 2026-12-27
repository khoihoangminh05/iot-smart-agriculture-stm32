# Smart Agriculture – Nhóm STM32

```
simulator/  bản Python của thuật toán + trình phát dữ liệu thử (công cụ kiểm thử)
firmware/   wokwi/: sketch.ino, agri_logic.h, diagram.json cho ESP32 (Wokwi và linh kiện thật)
backend/    FastAPI: MQTT -> SQLite, REST + JWT
web/        dashboard (Chart.js), backend tự phục vụ
infra/      broker Mosquitto riêng (TLS 8883, tài khoản, ACL) + backend chạy bằng docker compose
tests/      e2e_check.py – kiểm tra đầu–cuối
docs/       build_final.py / build_report.py -> slide và báo cáo cuối kỳ (dựng từ template/hust_template.pptx), screenshots/
```

## Thiết bị thật (ESP32 DevKit + DHT22, BH1750, cảm biến đất điện dung, rơ-le, bơm 5V)
Sơ đồ: `docs/so_do_phan_cung.html`. Lắp, test từng linh kiện bằng `firmware/hwtest`, nạp và kiểm tra: `docs/HUONG_DAN_LAP_THAT.md`. Tạo sketch cho mạch thật: chép `firmware/wokwi/secrets.example.h` thành `secrets.h` (Wi-Fi 2.4 GHz), rồi `python firmware/make_real.py` → `firmware/garden/garden.ino`. Dashboard hiện thiết bị `esp32-garden`.

## Broker riêng có TLS (mặc định khi đã cài)
Cần Docker và openssl. Trong thư mục `infra`:
```bat
python setup_broker.py          :: lần đầu: CA + chứng chỉ "agri-broker", tài khoản MQTT, backend.env, firmware/wokwi/broker.h
docker compose up -d --build    :: Mosquitto chỉ mở TLS 8883 + backend http://localhost:8000
```
- ESP32 và laptop phải **cùng mạng Wi-Fi**. `broker.h` ghi IP laptop; đổi mạng thì chạy lại `python setup_broker.py --host <IP mới>` rồi nạp lại firmware (chứng chỉ giữ nguyên vì ESP32 kiểm tra theo tên `agri-broker`, không theo IP).
- `secrets.h` có thể khai báo thêm mạng thứ hai (`WIFI_SSID2`, `WIFI_PASS2`, xem `secrets.example.h`): mất mạng thì ESP32 lần lượt thử từng mạng.
- ACL (`infra/acl`): mỗi thiết bị một tài khoản, chỉ gửi dữ liệu của mình và chỉ nhận lệnh của mình; backend chỉ đọc dữ liệu và gửi lệnh.
- Các file sinh ra (`infra/certs/`, `passwd`, `backend.env`, `broker_secrets.json`, `firmware/wokwi/broker.h`) chứa bí mật, đã nằm trong `.gitignore`.
- Không dùng broker riêng: bỏ qua bước trên (hoặc `python firmware/make_real.py --public`, `run_demo_local.ps1 -Public`), hệ thống dùng broker công cộng `broker.hivemq.com:1883` (không mã hóa, chỉ để thử).

## App điện thoại (iPhone / Android)
Dashboard là web app cài được: `run_public.ps1` bật backend và mở Cloudflare Quick Tunnel (cần `cloudflared`), in ra link `https://…trycloudflare.com` và mật khẩu ngẫu nhiên (lưu ở `backend/public_secrets.json`, không đưa lên git; khi chạy công khai không dùng admin/admin, và xem dữ liệu cũng phải đăng nhập). Nếu backend Docker đang chạy ở cổng 8000 thì script chỉ mở tunnel. Trên iPhone: mở link bằng Safari → Chia sẻ → Thêm vào MH chính. Laptop phải đang bật; link đổi mỗi lần chạy lại. Tắt: `stop_public.ps1`. Không phải app iOS gốc (cần Mac + Xcode để build). Kịch bản thực nghiệm và quay video: `docs/KICH_BAN_THUC_NGHIEM.md`.

## Thiết bị: mạch ảo trên Wokwi (khi không có phần cứng)
1. wokwi.com → New Project → ESP32 (Arduino). Dán nội dung `firmware/wokwi/sketch.ino`, `diagram.json`, `libraries.txt`; thêm file mới `agri_logic.h` (nút ▾ cạnh các tab) và dán nội dung tương ứng.
2. Nhấn Play. Serial Monitor phải hiện `[MQTT] connected`, rồi mỗi 5 giây một dòng JSON.
3. Chạy backend (bên dưới). Dashboard `http://localhost:8000` sẽ có thiết bị `esp32-wokwi`.
4. Tương tác: bấm biến trở để đổi độ ẩm đất, bấm DHT22 để đổi nhiệt độ/độ ẩm; LED xanh (bơm) bật/tắt theo luật. Trên web: đăng nhập, chọn Thủ công, bật/tắt bơm → LED đổi trong vài giây.
Wokwi không với được `localhost` nên dùng broker công cộng `broker.hivemq.com` (cùng `TOPIC_ROOT` với backend). `DEMO_MODE 1` rút ngắn thời gian chạy/nghỉ bơm để quan sát; `DEMO_MODE 0` là thông số thật (báo cáo mỗi 5 phút).

## Backend + web (Windows, đã kiểm chứng)
Cần `pip install -r backend/requirements.txt`:
```bat
cd backend
set MQTT_HOST=broker.hivemq.com
set TOPIC_ROOT=stm32nhom02/agri
set OFFLINE_AFTER_S=30
python -m uvicorn app:app --port 8000
```
Mở `http://localhost:8000`. Đăng nhập: admin / admin (đổi bằng `ADMIN_PASSWORD` hoặc `ADMIN_PASSWORD_HASH` = kết quả `python app.py hash <mật khẩu>`, và `JWT_SECRET` khi chạy thật). Mật khẩu chỉ giữ dạng băm PBKDF2; sai 5 lần trong 60 giây thì khóa đăng nhập 60 giây. `PROTECT_READ=1`: API đọc dữ liệu cũng cần JWT. Broker có TLS: thêm `MQTT_TLS=1`, `MQTT_CA`, `MQTT_USER`, `MQTT_PASS` (hoặc dùng `run_demo_local.ps1`, tự đọc từ `infra/`). `OFFLINE_AFTER_S` = sau bao lâu không có dữ liệu thì báo mất tín hiệu (mặc định 660 giây cho chu kỳ 5 phút).

## Công cụ kiểm thử (không phải thiết bị)
- `simulator/esp32_sim.py`: trình phát dữ liệu thử bằng Python để kiểm tra phía server khi chưa có mạch (`python esp32_sim.py --host broker.hivemq.com --root stm32nhom02/agri --interval 2`; thêm `--offline-after 20 --offline-for 20` để thử đệm khi mất mạng). Số đo là sóng hình sin giả, KHÔNG phải cảm biến.
- `tests/e2e_check.py`: 9 kiểm tra đầu–cuối trên backend đang chạy (cần có thiết bị hoặc trình phát thử đang gửi dữ liệu).
- `simulator/test_dynamic_threshold.py`: 8 test thuật toán Python.
- `tests/compare_logic.py`: biên dịch `firmware/wokwi/agri_logic.h` bằng g++ và đối chiếu với bản Python trên 30.000 ca ngẫu nhiên (đang khớp 100%).

## Chạy trên linh kiện thật
1. Chép `sketch.ino`, `agri_logic.h`, `secrets.example.h` vào một thư mục tên `sketch`, đổi tên `secrets.example.h` thành `secrets.h` và điền Wi-Fi 2.4 GHz.
2. Đặt `#define REAL_HW 1`. Arduino IDE: cài board "esp32" (Espressif), thư viện `DHT sensor library for ESPx`, `PubSubClient`, `ArduinoJson`; chọn board "ESP32 Dev Module".
3. Nối dây: DHT22 DATA→GPIO15, đất AOUT→GPIO34 (thêm 100k xuống GND), BH1750 SDA/SCL→GPIO21/22, rơ-le IN→GPIO32. Bơm dùng nguồn 5V riêng.
4. Hiệu chuẩn: xem `soil_raw` trên Serial khi để khô và khi nhúng nước, ghi vào `SOIL_RAW_DRY`, `SOIL_RAW_WET`.
5. Bơm bật ngược (bật khi lẽ ra tắt): đổi `PUMP_ON_LEVEL`.

## An toàn bơm (chạy ngay trên ESP32, không cần mạng)
Giới hạn thời gian chạy (cả thủ công), nghỉ giữa hai lần bơm (cả khi đất cực khô), DHT22 lỗi quá 30 giây hoặc đứt dây cảm biến đất thì tắt bơm, chế độ thủ công mất kết nối quá 60 giây thì về tự động.

## Chưa làm
Firmware v15 (27/12/2026) nối broker riêng qua TLS 8883 + tài khoản, đã chạy trên mạch thật, cả bản thường và bản Deep Sleep (`tests/e2e_check.py` đạt 9/9). Firmware v14 đã chạy trên linh kiện thật và qua 5 bài thực nghiệm T1–T5 ngày 24/12/2026 (kết quả: `docs/BaoCaoCuoiKy_NhomSTM32.docx`). Deep Sleep (`python firmware/make_real.py --sleep 1`) đã chạy trên mạch cấp USB, chưa có pin nên tuổi pin chỉ là ước tính. T1–T5 làm với broker công cộng; sau khi chuyển sang broker TLS mới thử lại kết nối, dữ liệu và lệnh. Chưa làm: chạy lại trên Wokwi sau các lần sửa; hiệu chuẩn cảm biến đất trong đất thật; đưa broker lên máy chủ có tên miền và chứng chỉ thật (hiện chạy trên laptop, CA tự ký); đệm vào flash (hiện đệm trong RAM/RTC); hộp chống nước.

## Dựng lại slide và báo cáo
`cd docs`, rồi `python make_figures.py` (biểu đồ từ CSDL và log thật), `python build_final.py` (slide cuối kỳ), `python build_report.py` (báo cáo Word). Cần `pip install python-pptx python-docx matplotlib Pillow`. Ảnh mạch thật đặt ở `docs/screenshots/mach_that.jpg` thì tự được chèn. `build_slides.py` là bộ slide Checkpoint 1 cũ.
