# Kịch bản demo và quay video (phần cứng thật, broker riêng TLS)

Thông số bản đang nạp (`python firmware/make_real.py`, firmware v15): bơm tối đa **2 s** mỗi nhịp, nghỉ **60 s**, đọc cảm biến mỗi 2 s, gửi dữ liệu mỗi **5–6 s**, ngưỡng cơ sở 35 %, dưới 15 % là cực khô, DHT22 lỗi quá 30 s thì khóa bơm. Hiệu chuẩn đất: khô 2257, ướt 816.

Sơ đồ mạng lúc demo: ESP32, laptop đều nối **hotspot 4G của điện thoại**. Broker Mosquitto (TLS 8883) và backend chạy bằng Docker trên laptop; iPhone xem app qua link Cloudflare Tunnel (HTTPS).

## 1. Chuẩn bị (trước khi quay)
- [ ] Bể đủ nước, bơm chìm hẳn, ống ra kẹp ở mép chậu **phía đối diện** cảm biến đất. Mạch, rơ-le, ổ điện cách chậu và bể ≥ 20 cm.
- [ ] Cắm USB ESP32 vào laptop, cắm sạc của bơm.
- [ ] Bật hotspot trên điện thoại, laptop nối hotspot. Trên hotspot iPhone laptop thường có IP `172.20.10.5`. IP khác thì xem mục 5.
- [ ] Đồng bộ giờ Windows: Settings → Time & language → Date & time → **Sync now** (đồng hồ lệch làm Serial in "lệnh gửi cách đây X s" sai).
- [ ] Bật đèn phòng (BH1750 đo lux; phòng tối thì luôn 0).
- [ ] Điện thoại sạc pin, tắt thông báo. Quay màn hình iPhone: Trung tâm điều khiển → Ghi màn hình.
- [ ] Video **không** được lộ `secrets.h`, `broker.h`, `public_secrets.json`, `broker_secrets.json`, `backend.env` hay mật khẩu trên màn hình.

## 2. Khởi động (theo thứ tự, trong thư mục gốc repo)
1. Mở Docker Desktop, chờ chạy xong. Rồi: `cd infra` → `docker compose up -d` (broker TLS + backend, http://localhost:8000).
2. `powershell -ExecutionPolicy Bypass -File .\run_public.ps1`. Backend Docker đang chạy nên script chỉ mở tunnel. Ghi lại link `https://....trycloudflare.com` (mật khẩu admin nằm trong `backend\public_secrets.json`; **không** mở file này khi đang quay).
3. Cửa sổ khác: `powershell -ExecutionPolicy Bypass -File .\firmware\serial_log.ps1` (tự tìm cổng COM, ghi ra `firmware\logs\`). Không mở Serial Monitor của Arduino IDE cùng lúc.
4. iPhone: mở link bằng **Safari** → Chia sẻ → **Thêm vào MH chính** → mở app từ màn hình chính → đăng nhập `admin` + mật khẩu.
5. Kiểm tra: thiết bị `esp32-garden`, nhãn **Online · vài giây trước**, chế độ **Tự động**. Chưa online thì nhấn nút EN trên ESP32.
6. (Tùy chọn) Chạy thử nhanh: `python tests\e2e_check.py` → 9 PASS (lệnh này bật bơm thủ công 2 s).

Link tunnel đổi mỗi lần chạy lại `run_public.ps1`; khi đó xóa app cũ trên màn hình chính và thêm lại.

## 3. Kịch bản quay (≈ 6 phút)

Quay song song: điện thoại thứ hai quay cận cảnh chậu/bơm/mạch, iPhone ghi màn hình app (hoặc quay màn hình laptop có Serial). Sau mỗi lần bơm phải chờ 60 s (luật R5) mới bơm tự động lại được, nên làm theo đúng thứ tự dưới. T1 (tưới tự động) và T5 (mất mạng) gộp thành một cảnh liền mạch.

| # | Cảnh / thao tác | Phải thấy | Lời thoại gợi ý |
|---|---|---|---|
| 1 | **Giới thiệu** (20 s). Quay toàn cảnh, chỉ lần lượt: ESP32, DHT22, BH1750, cảm biến đất, rơ-le, bơm, chậu | | "Đây là hệ thống tưới cây của nhóm STM32. ESP32 đọc nhiệt độ, độ ẩm không khí, ánh sáng và độ ẩm đất, tự quyết định bật bơm qua rơ-le." |
| 2 | **App thời gian thực** (30 s). Mở app trên iPhone. Lấy tay che BH1750 | 4 thẻ số đo cập nhật vài giây một lần; lux giảm khi che | "App trên iPhone đi qua 4G, dữ liệu cập nhật mỗi 5–6 giây. Che cảm biến ánh sáng thì lux giảm ngay." |
| 3 | **Bảo mật** (30 s). Trên laptop chỉ vào cửa sổ Serial dòng `[BOOT] ... TLS` / `[MQTT] connected`. Mở link app ở tab ẩn danh | Serial báo nối broker qua TLS 8883; tab ẩn danh hiện "Cần đăng nhập để xem dữ liệu" | "ESP32 nối broker Mosquitto riêng qua TLS, có tài khoản và phân quyền theo topic. Chưa đăng nhập thì không xem được dữ liệu." |
| 4 | **T2 – Điều khiển từ xa** (40 s). Trên app: Thủ công → Bật bơm | Bơm chạy, app hiện "Thiết bị đã xác nhận sau ~0,5 giây"; tự tắt sau 2 s (`M_MAX_RUNTIME`) | "Lệnh đi từ app qua backend, broker xuống ESP32 dưới 1 giây. Kể cả thủ công cũng có giới hạn thời gian chạy để an toàn." |
| 5 | Bấm **Tự động** lại | Chế độ Tự động | |
| 6 | **T3 – Lỗi cảm biến** (40 s). Rút dây AOUT của cảm biến đất | Ô độ ẩm đất hiện **"Lỗi"**, thanh cảnh báo đỏ "Lỗi cảm biến, bơm đang bị khóa", luật `S_SENSOR_FAULT`, bơm không chạy | "Cảm biến hỏng thì không tưới mù: bơm bị khóa và app báo lỗi." |
| 7 | Cắm AOUT lại | Hết lỗi sau vài giây | |
| 8 | **T1 + T5 – Tưới tự động, kể cả khi mất mạng** (≈ 3 phút). (a) Rút cảm biến đất khỏi chậu, lau khô, đặt trên mép chậu | Đất về ~0 % → bơm bật 2 s (`R1_CRITICAL_DRY`) rồi tắt (`R4_MAX_RUNTIME`); app đổi ĐANG BẬT/ĐANG TẮT, nhật ký ghi luật | "Đất dưới 15 % là cực khô, bơm bật ngay. Mỗi lần chỉ bơm 2 giây rồi nghỉ 60 giây cho nước thấm, tránh tưới quá tay." |
| 9 | (b) Ngay sau lần bơm đầu, **tắt hotspot**. Chuyển máy quay sang cận cảnh bơm + Serial trên laptop, chờ ~2 phút | Serial: `[WIFI] chua co mang ...`; sau 60 s bơm **vẫn** tự bật 2 s lần nữa (rồi lần nữa sau 60 s); `[BUFFER] n ban ghi cho gui` tăng dần | "Giờ mất mạng hoàn toàn, nhưng ESP32 vẫn tự tưới đúng luật vì quyết định nằm ngay trên thiết bị. Dữ liệu được giữ trong bộ đệm." |
| 10 | (c) **Bật hotspot lại** (mở màn hình hotspot trên iPhone) | Serial `[MQTT] connected`, bộ đệm về 0; app: biểu đồ có đủ điểm trong lúc mất mạng, nhật ký có các lần bơm lúc offline | "Có mạng lại thì gửi bù toàn bộ, trên biểu đồ không bị hụt đoạn nào." |
| 11 | (d) Cắm cảm biến lại vào đất ướt | Đất lên > ngưỡng, luật `R0_IDLE` / `R3_REACHED_TARGET`, ngừng tưới | "Đất đủ ẩm thì hệ thống dừng tưới." |
| 12 | **Kết** (20 s). Mở biểu đồ lịch sử và nhật ký bơm trên app | Nhật ký có M_MANUAL, S_SENSOR_FAULT, R1/R4 | "Toàn bộ lịch sử và lý do mỗi lần bơm được lưu lại để xem." |

Ghi chú:
- Thủ công **bỏ qua** khóa lỗi cảm biến (người điều khiển chịu trách nhiệm), nên T3 làm ở Tự động.
- Cảnh 8 cách lần bơm thủ công ở cảnh 4 hơn 60 s nhờ cảnh 6–7, nên bơm bật ngay. Nếu nhật ký ghi `R5_MIN_GAP` thì chỉ cần chờ hết 60 s.
- Cảnh 9: laptop cũng dùng hotspot nên lúc tắt hotspot app trên iPhone và tunnel cũng mất; vì vậy quay Serial trên laptop. Có mạng lại thì Windows thường tự nối lại hotspot (giữ màn hình hotspot trên iPhone mở). Tunnel tự nối lại **chưa được thử**: nếu sau 1 phút app vẫn báo mất kết nối máy chủ, xem dashboard trên laptop `http://localhost:8000` hoặc chạy lại `run_public.ps1`. Bộ đệm giữ 80 bản ghi (≈ 8 phút ở chu kỳ 6 s).
- Nếu tắt hotspot quá 60 s khi đang ở Thủ công, ESP32 tự về Tự động (`[MODE] mat ket noi, tu chuyen ve tu dong`).

## 4. Xử lý sự cố

| Hiện tượng | Cách xử lý |
|---|---|
| App/laptop báo "Mất tín hiệu", Serial in `TLS khong noi duoc` | Laptop đổi IP. Xem mục 5 |
| Serial dừng ở `[WIFI]` | Hotspot chưa bật hoặc đang ở màn hình khóa; mở màn hình hotspot, nhấn EN |
| `docker compose up` báo lỗi pipe | Docker Desktop chưa chạy xong, chờ thêm |
| http://localhost:8000 không đăng nhập được bằng admin/admin | Đúng: backend Docker dùng mật khẩu trong `backend\public_secrets.json` |
| Lux luôn 0 | Phòng tối; nếu bật đèn vẫn 0 và Serial có `[BH1750] khong thay cam bien` thì kiểm tra dây SDA/SCL |
| Serial in `[CMD] bo qua lenh cu` | Đồng hồ laptop lệch nhiều: đồng bộ giờ Windows |

## 5. Khi IP laptop trên hotspot thay đổi
ESP32 nối broker theo IP laptop ghi trong `broker.h`. Nếu IP khác `172.20.10.5`:
1. Xem IP: `ipconfig` (mục Wi-Fi, IPv4).
2. `cd infra` → `python setup_broker.py --host <IP mới>` (giữ nguyên chứng chỉ và mật khẩu) → `docker compose restart mosquitto`.
3. `python firmware\make_real.py` rồi nạp lại `firmware\garden\garden.ino` (tắt `serial_log.ps1` trước khi nạp).

## 6. Sau buổi quay
- `stop_public.ps1` (tắt tunnel), Ctrl+C cửa sổ `serial_log.ps1`. Broker/backend: `cd infra` → `docker compose stop`.
- Gom `firmware\logs\serial_*.txt` và video. Ghi đúng cái chạy được và cái không.
