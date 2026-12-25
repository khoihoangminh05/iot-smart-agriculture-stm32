# Kịch bản thực nghiệm và quay video (phần cứng thật)

Thông số đang nạp (bản demo trên mạch thật): bơm tối đa **2 s** mỗi nhịp, nghỉ **60 s**, báo cáo mỗi **5–6 s**, ngưỡng cơ sở 35 %, dưới 15 % là cực khô, mất DHT22 quá 30 s là lỗi cảm biến. Hiệu chuẩn đất: khô 2257, ướt 816 (đo trong không khí và cốc nước).

## 1. Chuẩn bị (trước khi quay)
- [ ] Bể đủ nước, bơm chìm hẳn, ống ra kẹp ở mép chậu **phía đối diện** cảm biến đất.
- [ ] Mạch, rơ-le, ổ điện cách chậu và bể ≥ 20 cm.
- [ ] Cắm USB ESP32 vào laptop, cắm sạc của bơm.
- [ ] Điện thoại sạc pin, tắt thông báo, bật quay màn hình (iPhone: Trung tâm điều khiển → Ghi màn hình).
- [ ] Ảnh/video **không** quay `secrets.h`, `public_secrets.json`, mật khẩu trên màn hình laptop.

## 2. Khởi động (theo thứ tự)
1. Laptop: `powershell -ExecutionPolicy Bypass -File D:\LapTrinh\vovan\IT4735\btl\run_public.ps1`. Ghi lại link `https://....trycloudflare.com` và mật khẩu in ra. Lệnh có thể đứng ở cuối; đóng cửa sổ đó cũng được, backend và tunnel vẫn chạy nền.
2. Laptop, cửa sổ khác: `powershell -ExecutionPolicy Bypass -File D:\LapTrinh\vovan\IT4735\btl\firmware\serial_log.ps1` (ghi Serial ra `firmware\logs\`). Không mở Serial Monitor của Arduino IDE cùng lúc.
3. Điện thoại: mở link bằng **Safari** → nút Chia sẻ → **Thêm vào MH chính** → mở app "Tưới cây" từ màn hình chính. Đăng nhập `admin` + mật khẩu ở bước 1.
4. Kiểm tra: thiết bị `esp32-garden`, nhãn **Online · vài giây trước**. Chưa online thì nhấn nút EN trên ESP32 hoặc rút cắm lại USB.

Link đổi mỗi lần chạy lại `run_public.ps1`; khi đó xóa app cũ trên màn hình chính và thêm lại. Xong buổi: `stop_public.ps1`.

## 3. Các thí nghiệm

| # | Làm gì | Kết quả đúng (Serial / app) | Ghi lại |
|---|---|---|---|
| T1 | **Tưới tự động.** Rút cảm biến đất khỏi chậu, lau khô, để trên mép chậu (đầu ống vẫn chĩa vào đất) | đất ≈ 0 % → `[PUMP] ON (R1_CRITICAL_DRY)`, bơm 2 s → `OFF (R4_MAX_RUNTIME)` → `R5_MIN_GAP` 60 s → lặp lại. App: ô bơm ĐANG BẬT/TẮT, nhật ký có dòng R1/R4 | số lần bơm, thời gian giữa 2 lần |
| T1b | Cắm cảm biến lại vào đất ướt | đất tăng lên > ngưỡng + 5 % → `R0_IDLE` hoặc `R3_REACHED_TARGET`, bơm không bật nữa | % đất sau khi cắm |
| T2 | **Điều khiển từ điện thoại.** Chọn Thủ công → Bật bơm → (sau 1 s) Tắt bơm | `[CMD] auto=0 manualPump=1`, `[PUMP] ON (M_MANUAL)`; app hiện "Thiết bị đã xác nhận sau x giây". Không bấm Tắt thì sau 2 s tự tắt `M_MAX_RUNTIME` | độ trễ x giây (3 lần) |
| T3 | **Đứt dây cảm biến đất.** Về Tự động, rút dây AOUT khỏi ô B15 | `soil_raw` ≈ 0 → `S_SENSOR_FAULT`, bơm không chạy. App hiện đất **100 %** (raw 0 thấp hơn mốc ướt nên bị kẹp ở 100 %), luật `S_SENSOR_FAULT` | thời gian từ lúc rút tới lúc báo |
| T3b | Cắm AOUT lại B15 | hết `S_SENSOR_FAULT` trong vài giây | |
| T4 | **Hỏng DHT22.** Rút dây OUT của DHT22 (chân D15) | `[DHT] loi doc cam bien` mỗi 2 s; sau 30 s → `S_SENSOR_FAULT`, bơm khóa | thời gian tới khi khóa (≈ 30 s) |
| T4b | Cắm lại dây DHT22 | đọc lại nhiệt độ/độ ẩm, hết lỗi | |
| T5 | **Mất Wi-Fi.** Cảm biến đất để ngoài không khí (như T1), ESP32 nối hotspot điện thoại, laptop nối Wi-Fi khác; tắt hotspot 2–3 phút rồi bật lại (giữ màn hình hotspot mở) | `[WIFI] chua co mang -> ket noi lai (bom van tu dong)`, bơm **vẫn** tự bật/tắt theo R1/R4/R5, `[BUFFER] n ban ghi cho gui` tăng; có mạng lại thì `[MQTT] connected`, bộ đệm về 0; biểu đồ trên app có đủ điểm trong 2 phút mất mạng | n lớn nhất, đã gửi bù đủ chưa |
| T6 | (tùy chọn) Đang **Thủ công** thì tắt hotspot > 60 s | `[MODE] mat ket noi, tu chuyen ve tu dong` | |

Ghi chú:
- Chế độ Thủ công **bỏ qua** khóa lỗi cảm biến (người điều khiển chịu trách nhiệm), nên T3/T4 làm ở chế độ Tự động.
- Đã làm T5 ngày 24/12/2026 bằng cách tắt hotspot của ESP32 (laptop ở mạng khác): mất mạng 3 phút 32 giây, bơm vẫn chạy, gửi bù 37 bản ghi. Nếu tắt router chung thì laptop cũng mất mạng. Tunnel và backend được thiết kế để tự nối lại (link giữ nguyên), nhưng **chưa thử**; nếu sau khi có mạng 1 phút app vẫn báo "Mất kết nối máy chủ" thì chạy lại `run_public.ps1` và mở link mới. Dữ liệu không mất vì ESP32 vẫn giữ trong bộ đệm. Bộ đệm giữ được 80 bản ghi (≈ 8 phút ở chu kỳ 6 s); mất mạng lâu hơn thì bản ghi cũ nhất bị bỏ.
- Mỗi T, quay cùng lúc: cận cảnh bơm/chậu + màn hình app (hoặc Serial trên laptop).

## 4. Danh sách cảnh quay (video ~3–5 phút)
1. Toàn cảnh hệ thống: bể, bơm, ống, chậu, mạch (5–10 s), chỉ từng linh kiện.
2. Mở app trên iPhone từ màn hình chính, số liệu thời gian thực; che tay lên BH1750 cho lux giảm.
3. T1: rút cảm biến → bơm tự tưới, app đổi trạng thái và ghi nhật ký kèm luật.
4. T2: bật/tắt bơm từ điện thoại, thấy độ trễ xác nhận.
5. T3 hoặc T4: rút dây cảm biến → cảnh báo, bơm bị khóa.
6. T5: tắt hotspot → bơm vẫn tự động → bật lại, dữ liệu gửi bù.
7. Kết: biểu đồ lịch sử và nhật ký bơm trên app.

## 5. Sau buổi thực nghiệm
- `stop_public.ps1` (tắt tunnel + backend), Ctrl+C cửa sổ `serial_log.ps1`.
- Gom file `firmware\logs\serial_*.txt`, ảnh/video, bảng kết quả ở mục 3 để đưa vào slide/báo cáo. Ghi đúng cái chạy được và cái không.
