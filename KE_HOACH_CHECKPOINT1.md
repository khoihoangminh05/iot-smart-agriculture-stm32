# Kế hoạch Checkpoint 1 – Nhóm STM32 (Smart Agriculture)

Đề tài và yêu cầu gốc: `SmartAgriculture_NhomSTM32.docx`. Đề checkpoint: `DE_CHECKPOINT1.md`.
Mục tiêu: bộ slide 10–15 phút (~12–14 slide), có thể kèm demo luồng dữ liệu tối giản.

## Ánh xạ nội dung đề → slide

| # | Mục đề yêu cầu | Slide | Nguồn / việc cần làm |
|---|----------------|-------|----------------------|
| 1 | Giới thiệu | 1 | Có sẵn (tên đề tài, nhóm STM32, 4 thành viên) |
| 2 | Vấn đề & người dùng | 2 | Viết mới: nông hộ/HTX trồng rau–hoa màu, nhà màng; tưới theo ngưỡng cố định gây lãng phí nước/héo cây; mất mạng ở vùng nông thôn |
| 3 | Yêu cầu hệ thống | 3–4 | Có sẵn 6 FR + 6 NFR trong docx → rút gọn, đánh mã FR1…FR6, NFR1…NFR6 (đề cần ≥5 FR, ≥4 NFR) |
| 4 | Kiến trúc 4 lớp | 5 | Vẽ mới (xem bên dưới) |
| 5 | Thiết bị & chi phí | 6 | Lập bảng BOM, tra giá thực tế |
| 6 | Công nghệ | 7 | Chốt stack + lý do (xem bên dưới) |
| 7 | Tiến độ | 8–9 | Làm một luồng đầu–cuối tối giản (xem bên dưới) |
| 8 | Phân công | 10 | Bảng nhiệm vụ + link repo + khó khăn |
| – | Thuật toán tưới động | 11 | Điểm nhấn của đề tài: ma trận ngưỡng, luật (Rule ID) |
| – | Kế hoạch tiếp theo | 12 | Mốc đến checkpoint sau |

## Đề xuất kiến trúc 4 lớp (cần nhóm chốt)

- **Lớp 1 – Thiết bị:** ESP32 + cảm biến (DHT22, độ ẩm đất, BH1750/LDR) + rơ-le bơm. Chạy thuật toán ngưỡng động tại biên, Deep Sleep, đệm dữ liệu cục bộ ≥ 60 phút (NVS/LittleFS/RTC).
- **Lớp 2 – Gateway:** đề cương chưa nêu rõ. Phương án đơn giản: ESP32 kết nối Wi-Fi trực tiếp tới broker, và router Wi-Fi đóng vai gateway. Phương án khác: Raspberry Pi làm gateway cục bộ. Cần nhóm chọn một và ghi rõ trên sơ đồ.
- **Lớp 3 – Server:** MQTT broker (TLS, cổng 8883), backend REST (JWT), CSDL chuỗi thời gian, bộ ghi nhật ký luật.
- **Lớp 4 – Ứng dụng:** dashboard web (4 biểu đồ, ngày/tuần/tháng), nút Auto/Manual, bật/tắt bơm, cảnh báo.
- **Giao thức từng chặng:** Cảm biến → ESP32 (ADC/1-Wire/I2C); ESP32 → broker (MQTT over TLS); broker → backend (MQTT subscribe); backend → Web (HTTPS REST + WebSocket/SSE); lệnh điều khiển đi ngược lại qua topic `cmd` (QoS 1).

## Đề xuất stack (cần nhóm chốt)

| Thành phần | Gợi ý | Lý do chính |
|------------|-------|-------------|
| Firmware | Arduino/PlatformIO trên ESP32 | Quen từ Bài 4, hỗ trợ Deep Sleep, NVS |
| Broker | Mosquitto hoặc EMQX (Docker) | Hỗ trợ TLS, nhẹ, miễn phí |
| Backend | Python (FastAPI) hoặc Node.js | Có JWT, WebSocket; Python hợp với thói quen của nhóm |
| CSDL | PostgreSQL + TimescaleDB, hoặc InfluxDB, hoặc SQLite cho bản đầu | Truy vấn chuỗi thời gian theo ngày/tuần/tháng |
| Web | React/Vue + Chart.js, hoặc HTML thuần ở giai đoạn đầu | Dashboard trực quan |
| Mô phỏng | Wokwi (đã dùng ở Bài 4) | Chưa có phần cứng thật vẫn demo được |

## Danh sách thiết bị cần ước giá (BOM)

ESP32 DevKit, DHT22/SHT31, cảm biến độ ẩm đất (capacitive), BH1750 hoặc quang trở, module rơ-le 5V, máy bơm mini 5–12V, pin 18650 + mạch sạc/BMS (+ tấm pin mặt trời nếu cần), hộp chống nước IP65, dây/đầu nối. Tra giá từ Shopee/Hshop/Nshop rồi tính tổng. Phần lợi ích dự kiến: tiết kiệm nước, giảm công tưới (cần số liệu giả định rõ ràng, ghi là ước tính).

## Tiến độ tối thiểu nên có (demo luồng dữ liệu đầu–cuối)

Mục tiêu khả thi trong thời gian ngắn, không cần hoàn thiện:
1. Wokwi hoặc ESP32 thật đọc DHT22 + độ ẩm đất + ánh sáng, gửi JSON qua MQTT lên broker (có thể dùng broker công cộng trước, TLS sau).
2. Script Python subscribe và ghi vào SQLite/Influx.
3. Trang web đơn giản hoặc Grafana hiển thị giá trị và đồ thị.
4. Nếu kịp: hàm ngưỡng động chạy trên ESP32 và in ra Rule ID.

Nếu phần nào chưa làm được thì ghi trung thực ở slide 9 là "chưa làm" cùng lý do.

## Việc cần làm ngay (thứ tự)

1. **Hỏi nhóm / chốt các điểm còn mở:** gateway là gì, stack, người phụ trách từng phần, repo chung (chưa có; cần tạo GitHub và điền link).
2. Tạo repo và cấu trúc thư mục dự án trong `btl/` (firmware, backend, web, docs).
3. Dựng luồng đầu–cuối tối giản (mục trên).
4. Vẽ sơ đồ kiến trúc (draw.io hoặc Mermaid) và lập BOM có giá.
5. Làm slide theo bảng ánh xạ, tập nói 10–15 phút.
6. Chuẩn bị demo dự phòng (ảnh chụp/video) phòng khi mạng lớp không ổn.

## Phân công gợi ý (nhóm điều chỉnh)

| Thành viên | Việc đề xuất |
|------------|--------------|
| Dương | Backend + CSDL, JWT |
| Khôi | Firmware ESP32 (đọc cảm biến, thuật toán ngưỡng động, buffer) |
| Tú | Web dashboard + cảnh báo |
| Toàn | Broker/TLS, BOM, sơ đồ, slide |

Đây chỉ là đề xuất, chưa được nhóm xác nhận.
