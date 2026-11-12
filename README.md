# Smart Agriculture – Nhóm STM32

```
simulator/  bản Python của thuật toán + trình phát dữ liệu thử (công cụ kiểm thử)
firmware/   wokwi/: sketch.ino, agri_logic.h, diagram.json cho ESP32 trên Wokwi (chưa chạy thử trên Wokwi)
backend/    FastAPI: MQTT -> SQLite, REST + JWT
web/        dashboard (Chart.js), backend tự phục vụ
infra/      docker-compose Mosquitto (broker local, chưa TLS)
tests/      e2e_check.py – kiểm tra đầu–cuối
docs/       build_slides.py -> Checkpoint1_STM32_v2.pptx (dựng từ template/hust_template.pptx), screenshots/
```

## Thiết bị: mạch ảo trên Wokwi (cách chạy thật nhất khi chưa có phần cứng)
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

## Chưa làm
Firmware chưa được biên dịch bằng toolchain ESP32 và chưa chạy trên Wokwi (mới kiểm tra cú pháp bằng thư viện giả và đối chiếu thuật toán với Python); TLS cho MQTT; Deep Sleep; đệm vào flash (hiện đệm trong RAM); mật khẩu băm; Docker cho backend; phần cứng thật.

## Dựng lại slide
`cd docs && python build_slides.py` (cần `pip install python-pptx Pillow`). Điền `REPO_URL` trong script khi có repo; ảnh `screenshots/dashboard.png`, `events.png` tự được chèn.
