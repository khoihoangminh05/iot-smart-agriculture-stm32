# Smart Agriculture – Nhóm STM32

```
simulator/  bản Python của thuật toán + trình phát dữ liệu thử (công cụ kiểm thử)
firmware/   wokwi/: sketch.ino, agri_logic.h, diagram.json cho ESP32 (Wokwi và linh kiện thật)
backend/    FastAPI: MQTT -> SQLite, REST + JWT
web/        dashboard (Chart.js), backend tự phục vụ
infra/      docker-compose Mosquitto (broker local, chưa TLS)
tests/      e2e_check.py – kiểm tra đầu–cuối
docs/       build_slides.py -> Checkpoint1_STM32_v2.pptx (dựng từ template/hust_template.pptx), screenshots/
```

## Thiết bị thật (ESP32 DevKit + DHT22, BH1750, cảm biến đất điện dung, rơ-le, bơm 5V)
Sơ đồ: `docs/so_do_phan_cung.html`. Lắp, test từng linh kiện bằng `firmware/hwtest`, nạp và kiểm tra: `docs/HUONG_DAN_LAP_THAT.md`. Tạo sketch cho mạch thật: chép `firmware/wokwi/secrets.example.h` thành `secrets.h` (Wi-Fi 2.4 GHz), rồi `python firmware/make_real.py` → `firmware/garden/garden.ino`. Dashboard hiện thiết bị `esp32-garden`.

## App điện thoại (iPhone / Android)
Dashboard là web app cài được: `run_public.ps1` bật backend và mở Cloudflare Quick Tunnel (cần `cloudflared`), in ra link `https://…trycloudflare.com` và mật khẩu ngẫu nhiên (lưu ở `backend/public_secrets.json`, không đưa lên git; khi chạy công khai không dùng admin/admin). Trên iPhone: mở link bằng Safari → Chia sẻ → Thêm vào MH chính. Laptop phải đang bật; link đổi mỗi lần chạy lại. Tắt: `stop_public.ps1`. Không phải app iOS gốc (cần Mac + Xcode để build). Kịch bản thực nghiệm và quay video: `docs/KICH_BAN_THUC_NGHIEM.md`.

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
Mở `http://localhost:8000`. Đăng nhập: admin / admin (đổi bằng `ADMIN_PASSWORD`, `JWT_SECRET` khi chạy thật). `OFFLINE_AFTER_S` = sau bao lâu không có dữ liệu thì báo mất tín hiệu (mặc định 660 giây cho chu kỳ 5 phút).

## Công cụ kiểm thử (không phải thiết bị)
- `simulator/esp32_sim.py`: trình phát dữ liệu thử bằng Python để kiểm tra phía server khi chưa có mạch (`python esp32_sim.py --host broker.hivemq.com --root stm32nhom02/agri --interval 2`; thêm `--offline-after 20 --offline-for 20` để thử đệm khi mất mạng). Số đo là sóng hình sin giả, KHÔNG phải cảm biến.
- `tests/e2e_check.py`: 9 kiểm tra đầu–cuối trên backend đang chạy (cần có thiết bị hoặc trình phát thử đang gửi dữ liệu).
- `simulator/test_dynamic_threshold.py`: 7 test thuật toán Python.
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
Firmware v14 đã chạy trên linh kiện thật và qua 5 bài thực nghiệm T1–T5 ngày 24/12/2026 (kết quả: `docs/BaoCaoCuoiKy_NhomSTM32.docx`). Deep Sleep (`python firmware/make_real.py --sleep 1`) đã chạy trên mạch cấp USB, chưa có pin nên tuổi pin chỉ là ước tính. Chưa làm: chạy lại trên Wokwi sau các lần sửa; hiệu chuẩn cảm biến đất trong đất thật; TLS cho MQTT; đệm vào flash (hiện đệm trong RAM/RTC); mật khẩu băm; Docker cho backend; hộp chống nước.

## Dựng lại slide và báo cáo
`cd docs`, rồi `python make_figures.py` (biểu đồ từ CSDL và log thật), `python build_final.py` (slide cuối kỳ), `python build_report.py` (báo cáo Word). Cần `pip install python-pptx python-docx matplotlib Pillow`. Ảnh mạch thật đặt ở `docs/screenshots/mach_that.jpg` thì tự được chèn. `build_slides.py` là bộ slide Checkpoint 1 cũ.
