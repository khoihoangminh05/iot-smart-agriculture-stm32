# Smart Agriculture – Nhóm STM32

```
simulator/  giả lập ESP32 + thuật toán ngưỡng động (dynamic_threshold.py, có test)
firmware/   wokwi/: sketch.ino + diagram.json cho ESP32 trên Wokwi (CHƯA kiểm thử, xem bên dưới)
backend/    FastAPI: MQTT -> SQLite, REST + JWT
web/        dashboard (Chart.js), backend tự phục vụ
infra/      docker-compose Mosquitto (broker local, chưa TLS)
tests/      e2e_check.py – kiểm tra đầu–cuối
docs/       SLIDES.md (nội dung), build_slides.py -> Checkpoint1_NhomSTM32.pptx (dựng từ template/hust_template.pptx), screenshots/
```

## Chạy trên Windows (đã kiểm chứng)
Cần `pip install -r backend/requirements.txt`. Mở 2 cửa sổ cmd/PowerShell:

```bat
:: 1. backend + web  -> http://localhost:8000   (broker công cộng, tiền tố topic riêng)
cd backend
set MQTT_HOST=broker.hivemq.com
set TOPIC_ROOT=stm32nhom02/agri
python -m uvicorn app:app --port 8000

:: 2. thiết bị giả lập
cd simulator
python esp32_sim.py --host broker.hivemq.com --root stm32nhom02/agri --interval 2
```
- Thử mất mạng/đệm: thêm `--offline-after 20 --offline-for 30`.
- Kiểm tra đầu–cuối (khi 2 tiến trình trên đang chạy): `python tests\e2e_check.py` → 9 dòng PASS.
- Test thuật toán: `cd simulator && python test_dynamic_threshold.py`.
- Broker local thay cho HiveMQ: `docker compose -f infra/docker-compose.yml up`, bỏ `MQTT_HOST`/`--host` (mặc định `localhost`).
- Đăng nhập dashboard: admin / admin. Đặt `ADMIN_PASSWORD`, `JWT_SECRET` qua biến môi trường khi chạy thật.
- Lưu ý: broker công cộng ai cũng đọc/ghi được topic; chỉ dùng để demo.

## Firmware Wokwi (chưa kiểm thử)
Tạo project ESP32 mới trên wokwi.com, dán 3 file trong `firmware/wokwi/`. Cùng tiền tố topic và schema JSON với simulator nên backend dùng được cho cả hai (device `esp32-wokwi`; muốn điều khiển từ web thì gửi `device` tương ứng trong `/api/cmd`). Chưa có phần nào được biên dịch; nếu lỗi cú pháp/thư viện thì sửa theo thông báo của Wokwi.

## Chưa làm
TLS cho MQTT, Deep Sleep, đệm vào flash (hiện đệm trong RAM), mật khẩu băm, Docker cho backend, biểu đồ theo tuần/tháng đã có API nhưng chưa có dữ liệu thật dài ngày, dashboard chỉ điều khiển thiết bị `esp32-01` (cố định trong `web/index.html`).

## Dựng lại slide
`cd docs && python build_slides.py` (cần `pip install python-pptx Pillow`). Điền `REPO_URL` trong script khi có repo; ảnh `screenshots/dashboard.png`, `events.png` tự được chèn.
