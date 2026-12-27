"""Ghi chú thuyết trình cho từng slide (khóa = tiêu đề slide). build_final.py gắn vào phần Notes của PowerPoint,
và xuất ra docs/GHI_CHU_THUYET_TRINH.md để đọc trước. Mỗi slide: NÓI (lời thuyết trình ngắn) + HỎI–ĐÁP (câu thầy có thể hỏi)."""

NOTES = {
"__cover__": """NÓI:
- Chào thầy và các bạn. Nhóm STM32 trình bày đề tài hệ thống tưới cây thông minh: ngưỡng tưới thay đổi theo thời tiết và ESP32 tự quyết định tại chỗ.

MẸO THUYẾT TRÌNH:
- Mỗi slide khoảng 30–60 giây, đọc ý chính, không đọc hết chữ trên slide.
- Slide cần nhấn mạnh: Bài toán, Kiến trúc, Thuật toán (1)(2), Bảo mật, Video demo, T5, Vấn đề phát hiện khi chạy thật.
- Bị hỏi điều chưa làm thì nói thẳng "chưa làm / mới ước tính", đừng đoán.""",

"Nội dung": """NÓI:
- Trình bày theo thứ tự: bài toán và yêu cầu, thiết kế (kiến trúc, phần cứng, firmware, thuật toán, MQTT, app), bảo mật, thực nghiệm trên mạch thật kèm video, Deep Sleep, cuối cùng là đánh giá và hạn chế.""",

"Bài toán": """NÓI:
- Tưới theo giờ hay theo một ngưỡng cố định thì trời nóng bị thiếu nước, trời mát lại thừa.
- Nhóm làm 2 điểm: ngưỡng tưới thay đổi theo nhiệt độ và độ ẩm không khí, và ESP32 tự quyết định ngay tại vườn nên mất mạng vẫn tưới.

HỎI–ĐÁP:
- Khác gì hệ thống tưới hẹn giờ? → Hẹn giờ không biết đất đang ướt hay khô. Hệ thống này đo độ ẩm đất, và ngưỡng còn thay đổi theo thời tiết.
- Sao gọi là "tại biên" (edge)? → Quyết định bơm chạy trên chính ESP32 cạnh cây, không chờ server. Server chỉ để theo dõi và gửi lệnh tay.""",

"Yêu cầu chức năng và kết quả": """NÓI:
- 6 yêu cầu chức năng đều đạt, cột cuối là bằng chứng: bài thử nào, hoặc test nào.

HỎI–ĐÁP:
- FR2 "30.000 ca C++ = Python" là gì? → Thuật toán được viết 2 lần: bản Python để mô phỏng và kiểm thử, bản C++ chạy trên ESP32. Script tests/compare_logic.py sinh 30.000 bộ đầu vào ngẫu nhiên (độ ẩm đất, nhiệt độ, độ ẩm không khí, ánh sáng, bơm đang bật hay tắt, đã chạy bao lâu, đã nghỉ bao lâu), chạy cả hai bản rồi so quyết định bơm, tên luật và ngưỡng. Kết quả 0 ca khác nhau, tức là chép sang C++ không bị sai.
- Sao lại là 30.000? → Không có ý nghĩa đặc biệt, đủ nhiều để phủ mọi tổ hợp. Quan trọng là đầu vào cố tình lấy sát các mốc: ánh sáng 79.999/80.001 lux (mốc nắng gắt), thời gian chạy 599/600 s (mốc chạy tối đa), thời gian nghỉ 899/900 s (mốc nghỉ tối thiểu). Lỗi hay nằm ở các mốc này (dùng < hay ≤).
- Ngoài ra còn 8 test đơn vị viết tay cho từng tình huống (nóng khô, nắng gắt, chạy quá giờ...).""",

"Yêu cầu phi chức năng và kết quả": """NÓI:
- NFR2 và NFR6 đạt. NFR1 có cấu hình 5 phút nhưng demo dùng 6 s để quan sát được. NFR3, NFR4 đạt một phần, NFR5 chưa làm.

HỎI–ĐÁP:
- Sao demo không dùng 5 phút? → 5 phút mới có một điểm dữ liệu thì không xem được gì trong buổi demo. Chỉ cần đổi DEMO_MODE 0 khi biên dịch là về thông số thật.
- NFR3 sao chỉ "một phần"? → Bộ đệm 80 bản ghi; ở chu kỳ 5 phút là 400 phút, vượt yêu cầu 60 phút. Nhưng mới thử mất mạng 3,5 phút, và bộ đệm nằm trong RAM nên mất điện là mất.
- NFR4 pin 6 tháng? → Chỉ ước tính khoảng 2,8 tháng với mạch tối giản, chưa có pin để đo thật (slide Deep Sleep).""",

"Kiến trúc hệ thống 4 lớp": """NÓI:
- 4 lớp: thiết bị (ESP32, cảm biến, bơm), gateway (Wi-Fi/4G và broker Mosquitto), server (FastAPI + SQLite), ứng dụng (web và iPhone).
- Dữ liệu đi từ trái sang phải qua MQTT. Lệnh đi ngược lại: app → backend → topic cmd → ESP32.

HỎI–ĐÁP:
- Sao dùng MQTT mà không dùng HTTP? → MQTT nhẹ, ESP32 giữ một kết nối nên lệnh được đẩy xuống ngay (HTTP thì ESP32 phải hỏi liên tục). MQTT còn có Last Will để báo thiết bị chết, retained để giữ trạng thái cuối, và phiên bền để giữ lệnh khi thiết bị ngủ.
- Broker nằm ở đâu? → Mosquitto chạy bằng Docker trên laptop, cùng mạng với ESP32. App ngoài mạng đi qua Cloudflare Tunnel (HTTPS).
- Sao tách broker và backend? → Broker chỉ chuyển tin. Backend nghe broker rồi lưu CSDL, mở API. Backend tắt thì ESP32 vẫn chạy và vẫn tưới.""",

"Phần cứng: sơ đồ đấu dây": """NÓI:
- ESP32 đọc DHT22 ở chân 15, cảm biến đất ở chân 34, BH1750 qua I2C, điều khiển rơ-le ở chân 32. Bơm dùng nguồn sạc riêng.

HỎI–ĐÁP:
- Sao cảm biến đất ở GPIO34? → GPIO34 thuộc ADC1. ADC2 của ESP32 không dùng được khi bật Wi-Fi, nên cảm biến analog phải dùng ADC1.
- Điện trở 100k kéo xuống GND để làm gì? → Đứt dây thì chân ADC bị thả nổi, đọc ra số lung tung. Có 100k kéo xuống thì đứt dây sẽ đọc gần 0 (< 300). Cảm biến bình thường không bao giờ ra thấp vậy, nên firmware biết là đứt dây (S_SENSOR_FAULT).
- Điốt 1N4007 và tụ 100 µF? → Bơm là động cơ (cuộn cảm): lúc ngắt sinh xung điện áp ngược, điốt dập xung đó. Tụ giữ nguồn không bị sụt khi bơm khởi động, tránh ESP32 tự khởi động lại.
- Sao bơm dùng nguồn riêng? → Bơm kéo dòng lớn và gây nhiễu; nguồn chung dễ làm ESP32 reset.""",

"Linh kiện và chi phí (1 nút, mạch thử)": """NÓI:
- Một nút khoảng 350–510 nghìn đồng. Chưa tính pin 18650 và hộp chống nước (thêm khoảng 160–250 nghìn).

HỎI–ĐÁP:
- Sao chọn cảm biến đất điện dung mà không dùng loại 2 que (điện trở)? → Loại điện trở cho dòng điện chạy qua đất nên que bị ăn mòn sau vài tuần. Loại điện dung có lớp phủ, không tiếp xúc điện với đất nên bền hơn.
- Sao DHT22 mà không DHT11? → DHT22 chính xác hơn (±0,5 °C, ±2–5 %RH; DHT11 sai ±2 °C), mà ngưỡng tưới lại tính từ nhiệt độ và độ ẩm.
- Sao BH1750 mà không dùng quang trở? → BH1750 trả về lux đã hiệu chuẩn qua I2C. Quang trở phải tự hiệu chuẩn, không ra lux thật để so với mốc 80.000 lux.
- Rơ-le khác transistor/MOSFET thế nào? → Rơ-le là công tắc cơ: cách ly hoàn toàn mạch bơm với ESP32, đóng được cả nguồn xoay chiều, đấu đơn giản. Nhược điểm: cuộn rơ-le tốn khoảng 70 mA, kêu tách, tuổi thọ tiếp điểm có hạn. Bản chạy pin nên đổi sang MOSFET.""",

"Mạch thật": """NÓI:
- Đây là mạch thật nhóm đã lắp. Ống nước đặt phía đối diện cảm biến, để lúc tưới không xịt thẳng vào cảm biến.
- Cảm biến đất được hiệu chuẩn: để khô ngoài không khí đọc 2257, nhúng nước đọc 816, dưới 300 là đứt dây.

HỎI–ĐÁP:
- Sao đặt ống đối diện cảm biến? → Nếu xịt thẳng, cảm biến báo ướt ngay trong khi phần lớn chậu còn khô, bơm sẽ tắt quá sớm.
- Hiệu chuẩn như vậy đã chuẩn chưa? → Chưa. Mới đo trong không khí và cốc nước; đất thật cho giá trị khác, cần đo lại theo loại đất.""",

"Firmware ESP32": """NÓI:
- Firmware tách 2 phần: phần điều khiển chạy vòng 2 giây, không phụ thuộc mạng; phần mạng lo gửi MQTT và nhận lệnh.
- Mất mạng thì số đo vào bộ đệm vòng 80 bản ghi, có mạng thì gửi bù kèm thời điểm đo.

HỎI–ĐÁP:
- "Hẹn giờ riêng cắt bơm" là gì? → Dùng esp_timer (hẹn giờ phần cứng). Hết thời gian chạy tối đa thì rơ-le bị cắt đúng hạn, kể cả khi vòng lặp chính đang bị kẹt chờ mạng. Lỗi này nhóm gặp thật (slide Vấn đề phát hiện).
- Sao bộ đệm 80 bản ghi? → RAM có hạn và phải giữ được qua Deep Sleep (RTC RAM chỉ 8 KB). 80 × 5 phút = 400 phút, đủ yêu cầu 60 phút. Ở demo 6 s thì chỉ khoảng 8 phút.
- Sao gửi lại 3 bản ghi cuối khi nối lại? → Lúc Wi-Fi vừa rớt, thư viện vẫn báo gửi thành công dù gói tin không tới broker. Gửi lại 3 bản cuối cho chắc; trùng thì backend tự bỏ vì khóa (thiết bị, thời điểm) là duy nhất.
- Thủ công mà mất kết nối 60 s thì sao? → Tự về Tự động, tránh trường hợp người dùng bật tay rồi mất mạng, cây không được ai chăm.""",

"Thuật toán (1): ngưỡng tưới động": """NÓI:
- Ngưỡng là mức độ ẩm đất mà dưới đó thì tưới. Gốc 35%, nóng hoặc khô thì tăng ngưỡng (tưới sớm hơn), mát hoặc ẩm thì giảm.
- Ví dụ 36 °C, độ ẩm 40%: ngưỡng lên 41,3%.

HỎI–ĐÁP:
- Công thức lấy ở đâu? → Nhóm tự đặt dựa trên nguyên lý: trời nóng và khô thì cây thoát nước và đất bốc hơi nhanh hơn, nên phải tưới sớm hơn. Đây là công thức đơn giản hóa, không phải mô hình bốc thoát hơi chuẩn (như FAO Penman–Monteith). Hệ số chưa chỉnh theo loại cây, đó là hạn chế.
- Sao giới hạn 25–60%? → Để thời tiết bất thường hoặc cảm biến DHT đọc sai không đẩy ngưỡng tới mức vô lý (tưới liên tục hoặc không bao giờ tưới).
- Sao có cả "tối đa +8, +5"? → Mỗi yếu tố chỉ được đẩy ngưỡng một khoảng giới hạn, không yếu tố nào lấn át hết.""",

"Thuật toán (2): luật quyết định bơm": """NÓI:
- Các luật xét từ trên xuống, gặp luật nào khớp thì dừng: an toàn trước (lỗi cảm biến, chạy quá giờ), rồi cực khô, rồi mới tới ngưỡng động.
- Mỗi lần bật/tắt đều ghi tên luật vào nhật ký, nên biết vì sao bơm chạy.

HỎI–ĐÁP:
- Vùng trễ 5% để làm gì? → Bật khi đất dưới ngưỡng, nhưng chỉ tắt khi đất vượt ngưỡng + 5%. Nếu bật/tắt cùng một mốc thì số đo dao động ±1–2% quanh mốc sẽ làm rơ-le bật tắt liên tục, hại bơm và rơ-le.
- Sao phải nghỉ tối thiểu (R5)? → Nước cần thời gian thấm tới cảm biến. Không nghỉ thì đất vẫn đo là khô, bơm chạy tiếp, dễ tưới quá tay. Thật 15 phút, demo 60 s.
- Sao giới hạn thời gian chạy (R4)? → Phòng khi cảm biến kẹt hay ống tuột: bơm không chạy mãi làm ngập hoặc cạn bể.
- Sao tránh nắng gắt (R6)? → Tưới lúc nắng trưa (> 80.000 lux) nước bốc hơi nhiều, phí. Nhưng nếu đất cực khô (< 15%) thì R1 vẫn tưới, vì cây chết khô còn tệ hơn.
- Cực khô mà vẫn phải nghỉ đủ? → Có. Nếu không, R4 vừa tắt thì R1 lại bật ngay, thành chạy liên tục.""",

"MQTT và backend": """NÓI:
- 4 topic: telemetry (số đo), event (bật/tắt bơm), status (online/offline), cmd (lệnh).
- Backend nghe broker, lưu SQLite và mở REST API cho app.

HỎI–ĐÁP (QoS):
- Sao telemetry và event để QoS 0? → (1) Thư viện PubSubClient trên ESP32 chỉ gửi được QoS 0. (2) Số đo gửi vài giây một lần, mất một bản thì bản sau thay thế. (3) Độ tin cậy được làm ở tầng ứng dụng: gửi lỗi thì giữ trong bộ đệm, nối lại thì gửi lại 3 bản cuối, backend bỏ bản trùng. Như vậy dữ liệu không mất mà không tốn thêm gói xác nhận cho mỗi bản tin.
- Sao cmd để QoS 1? → Lệnh phải tới nơi. QoS 1 cộng phiên bền thì broker giữ lệnh hộ lúc ESP32 ngủ hay rớt mạng, rồi giao lại sau. QoS 1 có thể giao trùng, nhưng lệnh mang trạng thái ("chế độ thủ công, bơm bật") chứ không phải "đảo trạng thái", nên nhận 2 lần vẫn cho cùng kết quả.
- Sao không dùng QoS 2? → QoS 2 phải bắt tay 4 bước, tốn hơn, PubSubClient không hỗ trợ, và lệnh đã chịu được việc nhận trùng nên không cần.
- Status sao QoS 1 + retained? → Retained: broker giữ bản tin cuối, backend khởi động lại là biết ngay thiết bị đang online hay không. Last Will: ESP32 khai báo trước bản tin "online: false"; mất kết nối quá khoảng 1,5 lần keepalive (keepalive 30 s → khoảng 45 s) thì broker tự phát bản tin đó.
- Lệnh có "ts" để làm gì? → Broker có thể giữ lệnh rất lâu. Không ai muốn lệnh "bật bơm" từ 3 tiếng trước lại chạy. Vì vậy ESP32 bỏ lệnh cũ hơn 60 s (bản Deep Sleep: thời gian ngủ + 30 s).
- Sao SQLite? → Một vài thiết bị, dữ liệu nhỏ, không cần chạy server CSDL riêng. Khóa duy nhất (thiết bị, ts) giúp bỏ bản trùng. Nhiều thiết bị thì chuyển sang PostgreSQL/TimescaleDB.
- Sao FastAPI? → Python nhóm quen, viết API nhanh, có sẵn tài liệu API tự sinh.""",

"Ứng dụng: web và iPhone": """NÓI:
- Dashboard có 4 thẻ số đo, thanh độ ẩm đất kèm vạch ngưỡng hiện tại, khối điều khiển bơm, biểu đồ và nhật ký kèm luật.
- App iPhone chính là trang web đó, cài lên màn hình chính.

HỎI–ĐÁP:
- Sao không viết app iOS thật? → Build app iOS phải có máy Mac và Xcode, nhóm không có. Web app (PWA) dùng chung một mã cho máy tính và điện thoại, cài lên màn hình chính như app.
- Cloudflare Tunnel để làm gì? → Laptop nằm sau NAT (4G còn là NAT của nhà mạng) nên không mở cổng được. Tunnel tạo đường HTTPS từ Internet vào laptop mà không cần mở cổng router.
- App biết lệnh đã tới bằng cách nào? → App không tin vào việc gửi lệnh thành công. Nó chờ dữ liệu mới từ thiết bị báo đúng trạng thái rồi mới hiện "Thiết bị đã xác nhận sau X giây".""",

"Bảo mật hệ thống": """NÓI:
- Lúc đầu nhóm dùng broker công cộng không mã hóa: ai biết tên topic là gửi thẳng lệnh tới ESP32, bỏ qua cả đăng nhập của app.
- Nay dùng Mosquitto riêng: chỉ mở TLS, mỗi thiết bị một tài khoản, có phân quyền theo topic (ACL). Dòng đỏ là các kiểu tấn công nhóm đã thử và đều bị chặn.

HỎI–ĐÁP:
- TLS bảo vệ gì? → Mã hóa đường truyền (không nghe lén được) và xác thực broker: ESP32 kiểm tra chứng chỉ broker bằng CA của nhóm nạp sẵn, nên không bị broker giả lừa.
- Chứng chỉ tự ký có an toàn không? → Với hệ thống khép kín thì được, vì ESP32 chỉ tin đúng CA của nhóm. Hạn chế là phải tự quản lý CA; đưa lên máy chủ có tên miền thì dùng chứng chỉ thật (Let's Encrypt).
- ACL là gì? → Luật trên broker: thiết bị esp32-garden chỉ được gửi vào topic của chính nó và chỉ nhận lệnh của nó; backend chỉ đọc dữ liệu và gửi lệnh. Một thiết bị bị lộ mật khẩu cũng không giả được thiết bị khác.
- JWT là gì, sao HS256? → Token có chữ ký, đăng nhập một lần rồi gửi kèm mỗi lệnh, hạn 12 giờ. HS256 dùng một khóa bí mật phía server, đủ cho một backend. So chữ ký bằng hmac.compare_digest để không bị tấn công đo thời gian.
- Băm mật khẩu PBKDF2? → Không lưu mật khẩu gốc mà lưu bản băm có salt, 200.000 vòng. Lộ file cũng khó dò ngược. Kèm khóa đăng nhập 60 s khi sai 5 lần để chống dò mật khẩu.
- Còn hở gì? → Chưa mã hóa flash (cầm board là đọc được mật khẩu); chưa thu hồi token trước hạn; broker chạy trên laptop.""",

"Kịch bản thực nghiệm trên mạch thật": """NÓI:
- 5 bài thử trên mạch thật ngày 24/12, mỗi bài nhắm một yêu cầu: T1 tưới tự động, T2 điều khiển từ xa, T3 và T4 lỗi cảm biến, T5 mất mạng.
- Số liệu lấy từ log Serial và CSDL, không phải mô phỏng.

HỎI–ĐÁP:
- Sao làm trên broker công cộng? → Ngày 24/12 chưa chuyển sang broker riêng. Sau khi chuyển (27/12) nhóm đã thử lại kết nối, gửi dữ liệu, lệnh và Deep Sleep, nhưng chưa chạy lại đủ T1–T5.""",

"Video demo trên mạch thật": """NÓI:
- (Mở file docs/video/demo_mach_that.mp4.) Nói theo bảng mốc thời gian: bật bơm từ điện thoại, rút dây cảm biến thì app báo Lỗi, tắt hotspot và rút cảm biến thì bơm tự bật, rồi xem biểu đồ và nhật ký.

HỎI–ĐÁP:
- Đoạn 0:49 app hiện 100% chứ không phải Lỗi? → Lúc đó đang ở chế độ Thủ công. Thủ công bỏ qua khóa lỗi cảm biến (người điều khiển tự chịu trách nhiệm). Bấm Tự động là chuyển sang S_SENSOR_FAULT và hiện Lỗi.
- Lần bơm trong video có đúng lúc mất mạng không? → Lúc quay board cắm sạc, không có log Serial nên không chứng minh được. Số liệu mất mạng chính thức lấy từ T5 ngày 24/12 (slide T5).""",

"T1 – Tưới tự động": """NÓI:
- Rút cảm biến ra cho đất về gần 0%: R1 bật bơm, đúng 2 giây thì R4 tắt, nghỉ đủ 60 giây (R5) mới bơm lần 2. Cắm lại vào đất ẩm thì về R0, không bơm nữa.

HỎI–ĐÁP:
- Sao chỉ bơm 2 giây? → Chậu nhỏ, bơm khoảng 20–30 ml/s, 2 giây là khoảng 50 ml. Thông số thật là tối đa 10 phút.""",

"T5 – Mất Wi-Fi": """NÓI:
- Tắt hotspot 3 phút 32 giây: bơm vẫn tự bật 2 lần đúng luật, bộ đệm tăng tới 37 bản ghi.
- Có mạng lại thì gửi bù hết: CSDL có 48 bản ghi liên tục, không hụt khoảng nào quá 8 giây, nhật ký đủ 4 dòng bật/tắt.

HỎI–ĐÁP:
- Biểu đồ dưới là gì? → Số bản ghi đang chờ trong bộ đệm theo thời gian: tăng đều khi mất mạng, về 0 khi gửi bù xong.
- Mất mạng lâu hơn 8 phút thì sao? → Bộ đệm vòng: bản cũ nhất bị ghi đè. Ở chu kỳ thật 5 phút thì giữ được hơn 6 giờ.""",

"Tổng hợp kết quả": """NÓI:
- T1–T5 đều đạt. Deep Sleep chạy được. Broker TLS đạt: ESP32 nối được, các kiểu truy cập trái phép bị chặn.

HỎI–ĐÁP:
- T2 đo 0,3 s thế nào? → App ghi thời điểm bấm, đến khi dữ liệu từ thiết bị báo đúng trạng thái mới thì tính thời gian. 6/6 lệnh tới.
- T3 có lỗi gì? → Bơm bị khóa đúng, nhưng web cũ hiện đất 100% khi đứt dây. Nhóm đã sửa để hiện "Lỗi".""",

"Vấn đề phát hiện khi chạy thật": """NÓI:
- Đây là phần nhóm thấy giá trị nhất: chạy trên mạch thật tìm ra các lỗi mô phỏng không thấy được, và đã sửa hết.

HỎI–ĐÁP:
- Lỗi mất bản ghi khi rớt Wi-Fi? → Kết nối TCP "chết lửng": thư viện vẫn báo gửi được nhưng gói tin không tới broker. Sửa bằng gửi lại 3 bản cuối khi nối lại, backend bỏ bản trùng.
- Lỗi bơm chạy 5 s thay vì 2 s? → Wi-Fi có nhưng không có Internet thì lệnh nối MQTT treo vài giây, vòng lặp không kịp tắt bơm. Sửa bằng hẹn giờ phần cứng cắt rơ-le, không phụ thuộc vòng lặp.
- Lỗi Deep Sleep bỏ lệnh? → Ngủ 60 s, lệnh bấm ngay lúc ESP32 vừa ngủ tới nơi đã gần 60 s tuổi, bị coi là lệnh cũ và bỏ. Sửa: ngưỡng = thời gian ngủ + 30 s; thử lại thì lệnh 71 s tuổi vẫn chạy.""",

"Deep Sleep": """NÓI:
- Chế độ tiết kiệm: thức dậy đo, quyết định, gửi rồi ngủ. Bộ đệm và giờ bơm giữ trong RTC RAM nên ngủ dậy vẫn nhớ.
- Đánh đổi: lệnh từ app phải chờ tới lần thức sau. Đang Thủ công hoặc đang bơm thì không ngủ.

HỎI–ĐÁP:
- Ngủ thì lệnh đi đâu? → Broker giữ hộ nhờ phiên bền và QoS 1, ESP32 thức dậy là nhận.
- Sao bản demo tắt Deep Sleep? → Để lệnh từ app phản hồi ngay khi demo. Bật bằng LOW_POWER 1 khi biên dịch.
- Ngủ thì rơ-le có tự bật không? → Không, chân rơ-le được giữ ở mức TẮT trong lúc ngủ (gpio_hold).""",

"Deep Sleep có thật sự tiết kiệm? (ước tính)": """NÓI:
- Mỗi lần thức tốn khá nhiều điện để nối lại Wi-Fi và MQTT, nên ngủ quá ngắn còn tốn hơn luôn thức. Điểm hòa vốn khoảng 10–20 giây.
- Vì vậy nhóm tăng thời gian ngủ của demo từ 15 lên 60 giây. Bản thật ngủ 5 phút.
- Đây là ước tính: thời gian thức đo thật, còn dòng điện lấy theo datasheet.

HỎI–ĐÁP:
- Sao board hiện tại chỉ khoảng 12 ngày? → Board DevKit có IC ổn áp, đèn LED, chip USB luôn tốn điện kể cả khi ESP32 ngủ, cộng cảm biến đất luôn được cấp nguồn. Mạch tối giản bỏ các thứ này thì xuống khoảng 2,6 mA.
- Làm sao đạt 6 tháng? → Ngủ 15 phút thì được khoảng 8 tháng nhưng trái NFR1 (5 phút). Hướng hợp lý: tách nút cảm biến chạy pin và nút bơm cắm điện.""",

"Hạn chế và hướng phát triển": """NÓI:
- Nói thẳng các hạn chế: broker trên laptop, bộ đệm mất khi mất điện, chưa có pin và hộp chống nước, hệ số ngưỡng chưa chỉnh theo cây.
- Hướng tiếp: broker lên máy chủ thật, đệm vào flash, tách nút cảm biến và nút bơm, thêm dự báo thời tiết.""",

"Phân công": """NÓI:
- Giới thiệu phần việc từng người. Mã nguồn để công khai trên GitHub ở link dưới.""",

"__thanks__": """NÓI:
- Cảm ơn thầy và các bạn đã lắng nghe. Nhóm sẵn sàng trả lời câu hỏi.""",
}
