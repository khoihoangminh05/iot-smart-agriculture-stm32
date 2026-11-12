# Nội dung slide Checkpoint 1 – Nhóm STM32 (10–15 phút, ~12 slide)

Ghi chú: mục "đề xuất" là chưa được nhóm xác nhận; "ước tính" là số tự tính, cần kiểm lại trước khi trình bày.

## Slide 1 – Giới thiệu
- Đề tài: **Hệ thống Nông nghiệp thông minh – ngưỡng tưới động và tự động hóa tại biên** (Smart Agriculture with Dynamic Thresholding & Edge Automation)
- Nhóm STM32: Nguyễn Đình Đăng Dương (20230022), Hoàng Minh Khôi (20230042), Nguyễn Thanh Tú (20230075), Nguyễn Ngọc Toàn (20230073)

## Slide 2 – Vấn đề và người dùng
- Người dùng: nông hộ, hợp tác xã, chủ nhà màng trồng rau/hoa màu.
- Vấn đề: tưới theo giờ hoặc ngưỡng cố định gây lãng phí nước, úng hoặc héo cây; vùng nông thôn hay mất mạng; người trồng không giám sát từ xa được.
- Giải pháp: tưới theo điều kiện thực tế (nhiệt độ, độ ẩm không khí, độ ẩm đất), quyết định ngay tại thiết bị nên mất mạng vẫn chạy; theo dõi và điều khiển từ web.

## Slide 3 – Yêu cầu chức năng (đề cần ≥ 5)
- FR1 Giám sát 4 thông số thời gian thực (nhiệt độ, độ ẩm KK, độ ẩm đất, ánh sáng) trên dashboard web
- FR2 Ngưỡng tưới động theo ma trận đa biến (nhiệt độ, độ ẩm KK, độ ẩm đất)
- FR3 Tự động hóa tại biên: thuật toán chạy trên ESP32, vẫn điều khiển bơm khi mất Internet
- FR4 Điều khiển từ xa: chuyển Auto/Manual, bật/tắt bơm từ web
- FR5 Lưu lịch sử chuỗi thời gian (biểu đồ ngày/tuần/tháng) và nhật ký ghi rõ bơm bật theo "Luật" nào
- FR6 Cảnh báo khi vượt ngưỡng an toàn hoặc mất tín hiệu thiết bị

## Slide 4 – Yêu cầu phi chức năng (đề cần ≥ 4)
- NFR1 Chu kỳ gửi dữ liệu 5 phút/lần
- NFR2 Lệnh bơm thủ công từ web đến rơ-le ≤ 5 giây
- NFR3 Đệm ≥ 60 phút dữ liệu khi rớt Wi-Fi, đồng bộ bù với timestamp gốc
- NFR4 Deep Sleep giữa các chu kỳ, chạy pin ≥ 6 tháng
- NFR5 Hộp chống nước/bụi (IP65), ổn định ở 50°C
- NFR6 Bảo mật: MQTT qua TLS, API quản trị dùng JWT, không để thông tin nhạy cảm trong mã nguồn

## Slide 5 – Kiến trúc 4 lớp và giao thức từng chặng
```mermaid
flowchart LR
  subgraph L1[Lớp 1 – Thiết bị]
    S[Cảm biến DHT22 / độ ẩm đất / ánh sáng] -->|ADC, 1-Wire, I2C| E[ESP32 + thuật toán ngưỡng động]
    E -->|GPIO| R[Rơ-le + máy bơm]
  end
  subgraph L2[Lớp 2 – Gateway]
    G[Router Wi-Fi + MQTT broker]
  end
  subgraph L3[Lớp 3 – Server]
    B[Backend FastAPI + JWT] --> D[(SQLite / chuỗi thời gian)]
  end
  subgraph L4[Lớp 4 – Ứng dụng]
    W[Dashboard web]
  end
  E <-->|MQTT QoS1, TLS 8883| G
  G <-->|MQTT subscribe / publish| B
  B <-->|HTTPS REST + JWT, polling| W
```
- Topic: `agri/<device>/telemetry | event | status | cmd`. Lệnh điều khiển đi ngược chiều qua topic `cmd` (QoS 1). `status` dùng LWT + retained để phát hiện mất kết nối.

## Slide 6 – Thiết bị và chi phí (ước tính, VNĐ, một nút)
| Hạng mục | Giá |
|---|---|
| ESP32 DevKit | 120–150k |
| DHT22 hoặc SHT31 | 70–110k |
| Cảm biến độ ẩm đất capacitive | 30–40k |
| BH1750 (ánh sáng) | 30–40k |
| Rơ-le 1 kênh | 15–25k |
| Bơm mini | 30–60k |
| 2 pin 18650 + đế + TP4056 | 100–150k |
| Hộp IP65 | 60–100k |
| Dây, đầu nối | 50k |
| **Tổng** | **khoảng 500–750k** |
- Tùy chọn: tấm pin mặt trời 60–100k; server VPS nhỏ ~100–150k/tháng (hoặc chạy trên máy cá nhân).
- Lợi ích dự kiến (giả định, chưa đo): giảm lượng nước tưới và công tưới thủ công; phát hiện sớm sự cố.

## Slide 7 – Lựa chọn công nghệ và lý do
| Thành phần | Chọn | Lý do |
|---|---|---|
| Vi điều khiển | ESP32 | Wi-Fi tích hợp, Deep Sleep, FreeRTOS, đã dùng ở Lab 4 |
| Giao thức | MQTT (TLS) | Nhẹ, pub/sub, QoS và LWT, hợp thiết bị pin; đã dùng ở Lab 2 |
| Broker | Mosquitto (demo dùng broker công cộng) | Miễn phí, hỗ trợ TLS |
| Backend | Python FastAPI | Nhanh để viết, có sẵn REST + JWT |
| CSDL | SQLite (giai đoạn đầu) | Không cần cài đặt; có thể nâng lên TimescaleDB |
| Web | HTML + Chart.js | Đơn giản, nhẹ |
| Mô phỏng | Wokwi + simulator Python | Chưa có phần cứng |

## Slide 8–9 – Tiến độ hiện tại (đã chạy thật, bằng mô phỏng)
Luồng: **simulator ESP32 → MQTT (broker công cộng) → backend → SQLite → dashboard**.
Đã kiểm thử bằng `btl/tests/e2e_check.py`, 9/9 đạt:
- dữ liệu mới lên `/api/latest`; lệnh `/api/cmd` không có token bị từ chối (401), sai mật khẩu 401, có JWT thì được (200)
- chuyển Manual + bật bơm: thiết bị nhận lệnh, nhật ký ghi luật `M_MANUAL`
- mất mạng giả lập 20 giây: dữ liệu được đệm rồi đẩy bù với timestamp gốc, 45 mẫu, không trùng, khoảng cách lớn nhất 3 giây ở chu kỳ 2 giây
- thuật toán ngưỡng động có 6 luật (R1–R6) và 7 test tự động đạt
Chưa làm / hạn chế (nói thẳng):
- chưa có phần cứng thật; chưa có firmware thật (chỉ mô phỏng Python)
- TLS chưa bật (demo dùng broker công cộng cổng 1883)
- Deep Sleep, đệm vào flash, IP65, 50°C mới ở mức thiết kế
- chu kỳ demo là 2–5 giây, chưa phải 5 phút

## Slide 10 – Thuật toán ngưỡng động (điểm nhấn)
- Ngưỡng cơ sở 35% độ ẩm đất; nóng và khô thì ngưỡng tăng (tưới sớm), mát và ẩm thì giảm; kẹp trong [25%, 60%]
- Luật: R1 đất cực khô (<15%) bật ngay; R2 theo ngưỡng động; R3 đạt ngưỡng + 5% thì tắt (hysteresis); R4 chạy tối đa 10 phút; R5 nghỉ tối thiểu 15 phút; R6 tránh nắng gắt
- Mỗi lần bật/tắt ghi Rule ID để truy vết

## Slide 11 – Phân công (đề xuất, nhóm cần xác nhận) và khó khăn
| Thành viên | Việc |
|---|---|
| Dương | Backend, CSDL, JWT |
| Khôi | Firmware ESP32, thuật toán ngưỡng, simulator |
| Tú | Web dashboard, cảnh báo |
| Toàn | Broker/TLS, BOM, sơ đồ, báo cáo |
- Repo chung: **(chưa tạo – cần điền link GitHub)**
- Khó khăn lớn: (1) Deep Sleep mâu thuẫn với lệnh thủ công ≤ 5 giây; hướng xử lý là tách nút cảm biến chạy pin (ngủ sâu) khỏi nút bơm luôn bật; (2) cần phần cứng thật để đo thời gian thức và dòng tiêu thụ, nhằm chứng minh pin 6 tháng; (3) cấu hình TLS cho broker và thiết bị.

## Slide 12 – Kế hoạch tiếp theo
- Firmware ESP32 thật (WiFi + MQTT + thuật toán), thử trên Wokwi rồi phần cứng
- Bật TLS 8883 trên Mosquitto; lưu mật khẩu băm; Docker hóa backend
- Đệm dữ liệu vào flash; Deep Sleep; đo dòng tiêu thụ; chạy thử ngoài trời

## Ghi chú phát biểu
- Mở đầu bằng bài toán nông dân, đừng đọc lại bảng; dành ~3 phút cho kiến trúc và ~3 phút cho tiến độ/demo.
- Nếu demo: chạy `simulator` + `backend`, mở `http://localhost:8000`; chuẩn bị ảnh chụp dự phòng.
- Khi bị hỏi điều chưa làm, trả lời trung thực: "đây là bước tiếp theo, hiện mới mô phỏng".
