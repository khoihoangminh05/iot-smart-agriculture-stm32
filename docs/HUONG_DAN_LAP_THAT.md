# Lắp và chạy thử phần cứng thật (1 node, cấp nguồn USB)

Sơ đồ đấu dây: `docs/so_do_phan_cung.html`. Cách lắp đã dùng thực tế: ESP32 **không cắm lên breadboard** (board 30 chân che hết lỗ), đặt úp trên bìa cứng, nối bằng dây cái–đực; breadboard 830 chỉ để gắn cảm biến và làm ray 3V3/GND. Ray (+) là **3V3**, không đưa 5V vào ray này. Rơ-le cọc vít nối thẳng ESP32: VIN → DC+, GND (cạnh VIN) → DC−, GPIO32 → IN. Firmware chính: `firmware/wokwi/sketch.ino` (v13). Test từng linh kiện: `firmware/hwtest/hwtest.ino`.

**Trạng thái trung thực (22/12/2026, ESP32 DevKit CH340, esp32 core 4.0.0):**
- Đã chạy trên mạch thật với hwtest: BH1750 (0x23, lux đổi theo ánh sáng), DHT22 (≈20 °C, ≈58 %RH), cảm biến đất (khô 2257, ướt 816, rút AOUT thì về 0), rơ-le (đóng/ngắt đúng mức HIGH), bơm (`pump 3`, `pump 5` chạy đúng thời gian, BH1750 đọc 18/18 lần trong lúc bơm chạy, ESP32 không reset), Wi-Fi 2.4 GHz và MQTT tới broker.hivemq.com.
- Firmware chính (DEMO_MODE 1) đã chạy trên mạch: kết nối Wi-Fi và MQTT, lấy giờ NTP, gửi telemetry JSON mỗi 6 s, tự bật bơm khi đất khô (`R1_CRITICAL_DRY`), tự ngắt sau 10 s (`R4_MAX_RUNTIME`), giữ khoảng nghỉ (`R5_MIN_GAP`).
- Lỗi đã gặp và sửa: firmware gọi lại `configTime` mỗi 10 s làm SNTP khởi động lại liên tục nên không bao giờ có giờ, dữ liệu kẹt trong bộ đệm. Đổi thành 60 s thì có giờ ngay lần đầu.
- Hệ thống đầy đủ đã chạy với chậu cây thật (bể dưới sàn, chậu trên bàn): dashboard nhận `esp32-garden` trực tuyến; lệnh Thủ công/Bật bơm từ web tới mạch sau khoảng 0,25 s, bơm chạy 2,0 s rồi tự ngắt (`M_MAX_RUNTIME`); chuyển về Tự động thì đất ẩm 96 % cho `R0_IDLE`.
- Đã chỉnh cho chậu nhỏ: bơm khoảng 20–30 ml/s nên bản demo trên phần cứng thật bơm tối đa **2 s mỗi nhịp, nghỉ 60 s** cho nước thấm (bản Wokwi giữ 60 s / 30 s). Đầu ống đặt phía đối diện cảm biến đất, nếu không cảm biến báo ướt gần 100 % chỉ sau 1 s bơm.
- Lỗi web đã sửa: nhấn Enter trong hộp đăng nhập bị hiểu là bấm Hủy (nút Hủy đứng trước), nay nút Hủy là `type="button"`.
- **24/12/2026 (firmware v14):** đã thử bài 5–7 ở mục 4 trên mạch thật: rút DHT22 (khóa sau 30 s), rút dây đất (báo lỗi ngay), mất Wi-Fi 3,5 phút (bơm vẫn chạy, gửi bù đủ). Thêm hẹn giờ cắt bơm độc lập, gửi lại 3 bản ghi khi nối lại, Deep Sleep (`--sleep 1`, đã chạy khi cấp USB).
- **Chưa thử:** hiệu chuẩn lại trong đất thật (giá trị hiện tại đo trong không khí và cốc nước); chạy dài với `--demo 0`; chạy bằng pin.

## 0. Cài một lần (Arduino IDE 2)
1. Cài Arduino IDE 2. File → Preferences → "Additional boards manager URLs": `https://espressif.github.io/arduino-esp32/package_esp32_index.json`.
2. Boards Manager: cài **esp32 by Espressif Systems** (3.x). Chọn board **ESP32 Dev Module**.
3. Library Manager: **DHT sensor library for ESPx** (cung cấp `DHTesp.h`), **PubSubClient**, **ArduinoJson** (bản 7.x, vì code dùng `JsonDocument`).
4. Cắm USB. Board DevKit CH340 cần driver CH340 nếu Windows chưa nhận cổng COM. Chọn đúng cổng ở Tools → Port, tốc độ Serial Monitor 115200.
5. Nếu nạp báo lỗi kết nối: giữ nút **BOOT** trên board lúc IDE hiện "Connecting...".

## 1. Lắp theo thứ tự, test từng bước bằng hwtest
Mở `firmware/hwtest/hwtest.ino`, nạp, mở Serial Monitor (115200, **Newline**). Gõ `help`.

| Bước | Lắp | Lệnh | Kết quả đúng |
|---|---|---|---|
| 1 | BH1750 (VCC 3V3, GND, SDA 21, SCL 22) | `scan`, `lux` | thấy `0x23`; che tay lux giảm, soi đèn điện thoại lux tăng |
| 2 | DHT22 (+ 3V3, OUT GPIO15, − GND) | `dht` | nhiệt độ hợp lý; hà hơi thì độ ẩm tăng. Cách 2 s giữa 2 lần đọc |
| 3 | Cảm biến đất (VCC 3V3, AOUT GPIO34, GND) + điện trở 100k từ GPIO34 xuống GND | `soil` | số raw ổn định, khô cao, ướt thấp; rút AOUT thì về gần 0 |
| 4 | Hiệu chuẩn | `cal dry` (cảm biến khô ngoài không khí), rồi `cal wet` (cắm cốc nước tới vạch, không ngập mạch) | in ra giá trị trung bình; ghi lại |
| 5 | Rơ-le (VCC VIN, GND, IN GPIO32), **chưa nối bơm** | `relay on`, `relay off` | nghe tiếng "tách", LED trên module đổi. Nếu ngược (tắt thì kêu): `level lo` |
| 6 | Mạch bơm: dây đỏ USB-A của bơm cắt đôi, đầu phía sạc vào COM, đầu phía bơm vào NO; dây đen nối liền. Điốt 1N4007 (vạch bạc về dây đỏ) và tụ hóa 100 µF ≥ 10 V (chân dài về dây đỏ) hàn song song hai đầu bơm. Dây mảnh thì gập đôi, tráng thiếc trước khi vặn vít. Bơm nằm trong cốc nước | `pump 3` | cắm sạc khi rơ-le ngắt thì bơm đứng yên; `pump 3` chạy đúng 3 giây rồi tự ngắt; điốt không nóng |
| 7 | Mạng | `wifi` (cần `secrets.h` cạnh hwtest.ino), `mqtt` | có IP; `connect OK, publish OK` |

Giá trị đã đo trên bộ linh kiện của nhóm (đã ghi vào code): `SOIL_RAW_DRY = 2257`, `SOIL_RAW_WET = 816`, `PUMP_ON_LEVEL = HIGH`. Đổi cảm biến hoặc điện trở thì đo lại. Hiệu chuẩn xong, sửa trong `firmware/wokwi/sketch.ino` (nhánh `#if REAL_HW`): `SOIL_RAW_DRY` = số của `cal dry`, `SOIL_RAW_WET` = số của `cal wet`. Nếu bước 5 phải dùng `level lo` thì đặt `PUMP_ON_LEVEL = LOW`.

Lưu ý chống nước: bơm hút từ bể, ống ra phải cao hơn mặt nước để không chảy ngược; rơ-le, breadboard và ESP32 để xa nước; chỉ cắt/nối dây ở phía bơm, không đụng vào củ sạc.

## 2. Nạp firmware chính
1. Chép `firmware/wokwi/secrets.example.h` thành `firmware/wokwi/secrets.h`, điền Wi-Fi 2.4 GHz (file này không lên git).
2. `cd firmware` rồi `python make_real.py` (chạy thử: DEMO_MODE 1, bơm tối đa 2 s mỗi nhịp, nghỉ 60 s, báo cáo mỗi 5 s). Script tạo `firmware/garden/garden.ino` với `REAL_HW 1`.
3. Mở `garden.ino` trong Arduino IDE, nạp. Serial phải thấy `[BOOT] Smart Agriculture node v14 (LOW_POWER 0)`, `[MQTT] connected`, rồi dòng `[ADC] soil_raw=... -> ...%` mỗi 5 giây.
4. Chạy thật lâu dài: `python make_real.py --demo 0` rồi nạp lại.

## 3. Bật backend và dashboard
```
powershell -ExecutionPolicy Bypass -File .\run_demo_local.ps1
```
Mở http://localhost:8000, thiết bị là **`esp32-garden`** (đăng nhập admin / admin, đổi bằng `ADMIN_PASSWORD`, `JWT_SECRET` khi chạy thật). Backend và ESP32 cùng dùng broker công cộng `broker.hivemq.com`, topic `stm32nhom02/agri`. Không đưa dữ liệu nhạy cảm lên broker công cộng. Tắt backend theo `stop_demo_local.ps1`, không dùng `taskkill /im python.exe`.

## 4. Kiểm tra hệ thống (làm lần lượt, ghi lại kết quả)
| # | Thử | Đúng nếu |
|---|---|---|
| 1 | Cắm cảm biến đất vào cốc nước | `soil` tăng cao, bơm không chạy |
| 2 | Rút cảm biến ra để khô | đất xuống dưới ngưỡng, bơm bật (`R2_DYNAMIC_ON`), nước chảy; sau tối đa 2 s tắt (`R4_MAX_RUNTIME`), rồi nghỉ 60 s (`R5_MIN_GAP`) |
| 3 | Dưới 15 % đất | luật `R1_CRITICAL_DRY` |
| 4 | Web: chọn Thủ công, Bật/Tắt bơm | Serial có `[CMD]`, rơ-le đổi trong vài giây |
| 5 | Rút dây DHT22 | sau 30 s `S_SENSOR_FAULT`, bơm bị khóa |
| 6 | Rút dây đất | `soil_raw` < 300 thì `S_SENSOR_FAULT` (cần điện trở 100k) |
| 7 | Tắt Wi-Fi 1–2 phút rồi bật | bơm vẫn tự động; sau khi có mạng, các mẫu trong bộ đệm được gửi bù |

Cái nào chạy được, cái nào không: ghi đúng sự thật vào báo cáo.

## 5. Sự cố hay gặp
| Hiện tượng | Xử lý |
|---|---|
| Không thấy cổng COM | cài driver CH340; đổi cáp (nhiều cáp chỉ sạc) |
| `A fatal error occurred: Failed to connect` | giữ BOOT khi nạp |
| `DHTesp.h: No such file` | cài đúng "DHT sensor library for ESPx" |
| Lỗi `JsonDocument` | ArduinoJson đang là bản 6, nâng lên 7 |
| `[BH1750] khong thay cam bien` | đảo SDA/SCL, kiểm tra 3V3 và GND |
| soil_raw luôn 0 hoặc < 300 | thiếu 100k xuống GND hoặc đứt dây AOUT |
| Rơ-le kêu nhưng bơm không chạy, không rung | củ sạc đã cắm điện và cắm USB-A chưa; COM/NO có tuột không; sạc ≥ 1 A. Bơm rung mà không ra nước: lắc cho hết bọt khí, kiểm tra ống gập |
| Rơ-le đảo mức | `level lo` trong hwtest và `PUMP_ON_LEVEL = LOW` |
| ESP32 reset khi bơm chạy | bơm đang dùng chung 5V với ESP32, hoặc thiếu tụ 100 µF ở đầu bơm |
| Wi-Fi không nối được | chỉ 2.4 GHz, tên/mật khẩu trong `secrets.h`. Router phát chung tên cho 2.4 và 5 GHz thì vẫn nối được |
| `[NTP] dang xin gio...` lặp mãi, `[BUFFER]` tăng dần | đã sửa trong v13 (chờ 60 s giữa hai lần gọi `configTime`); nếu vẫn lỗi, kiểm tra mạng có chặn UDP 123 không |
| Firmware chính tự bật bơm liên tục khi đất để ngoài không khí | đúng luật (đất 0 %), nhưng đừng để chạy lâu khi vắng người: bơm có thể hút cạn cốc rồi chạy khô. Nạp lại hwtest để giữ bơm tắt |
