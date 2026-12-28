"""Ghi chú thuyết trình cho từng slide (khóa = tiêu đề slide). build_final.py gắn vào phần Notes của PowerPoint,
và xuất ra docs/GHI_CHU_THUYET_TRINH.md để đọc trước.
Mỗi slide: NÓI (lời thuyết trình, có câu dẫn và câu chuyển) + HỎI–ĐÁP (câu thầy có thể hỏi)."""

NOTES = {
"__cover__": """NÓI:
Em chào thầy và các bạn. Nhóm STM32 trình bày đề tài hệ thống tưới cây thông minh với ngưỡng tưới động và tự động hóa tại biên.
Hai điểm chính: mức độ ẩm để bắt đầu tưới thay đổi theo thời tiết, và ESP32 tự quyết định bơm ngay tại vườn nên mất mạng vẫn tưới. Hệ thống đã chạy trên mạch thật.

MẸO THUYẾT TRÌNH:
- Mỗi slide khoảng 40–60 giây. Đọc theo ý, không đọc nguyên chữ trên slide.
- Chia người nói (mỗi người một đoạn liền): Toàn slide 1–6, Tú 7–12, Dương 13–15, Khôi 16–26 (Khôi mở video demo).
- Slide cần nhấn mạnh: Bài toán, Kiến trúc, Thuật toán (1)(2), Bảo mật, Video demo, T5, Vấn đề phát hiện khi chạy thật.
- Bị hỏi điều chưa làm thì nói thẳng "phần này nhóm chưa làm / mới ước tính", đừng đoán.""",

"Nội dung": """NÓI:
Bài trình bày gồm: bài toán và yêu cầu; thiết kế từ kiến trúc, phần cứng, firmware, thuật toán tới MQTT, backend, ứng dụng; bảo mật; thực nghiệm trên mạch thật kèm video; Deep Sleep; cuối cùng là đánh giá và hạn chế.""",

"Bài toán": """NÓI:
Nhóm hướng tới hộ trồng rau và vườn nhà. Tưới hẹn giờ hay theo ngưỡng cố định thì hôm nóng bị thiếu nước, hôm mát lại thừa. Thêm nữa, phải có người theo dõi, và nông thôn hay mất mạng.
Hướng giải quyết: ngưỡng tưới thay đổi theo nhiệt độ, độ ẩm không khí; ESP32 tự quyết định tại chỗ; người dùng vẫn theo dõi, điều khiển qua web và điện thoại.
Chuyển: Từ đó nhóm đặt ra các yêu cầu.

HỎI–ĐÁP:
- Khác gì hệ thống tưới hẹn giờ? → Hẹn giờ không biết đất đang ướt hay khô. Hệ thống này đo độ ẩm đất, và ngưỡng còn thay đổi theo thời tiết.
- Sao gọi là "tại biên" (edge)? → Quyết định bơm chạy trên chính ESP32 cạnh cây, không chờ server. Server chỉ để theo dõi và gửi lệnh tay.""",

"Yêu cầu chức năng và kết quả": """NÓI:
Có 6 yêu cầu chức năng, đều đạt, cột cuối là bằng chứng.
Giám sát 4 thông số; ngưỡng tưới động, bản chạy trên ESP32 đã được đối chiếu với bản Python trên 30.000 ca; tự động tại biên, kiểm chứng ở T1 và T5; điều khiển từ xa ở T2; lưu lịch sử kèm luật kích hoạt; và cảnh báo, kiểm chứng ở T3, T4.

HỎI–ĐÁP:
- FR2 "30.000 ca C++ = Python" là gì? → Thuật toán được viết 2 lần: bản Python để mô phỏng và kiểm thử, bản C++ chạy trên ESP32. Script tests/compare_logic.py sinh 30.000 bộ đầu vào ngẫu nhiên (độ ẩm đất, nhiệt độ, độ ẩm không khí, ánh sáng, bơm đang bật hay tắt, đã chạy bao lâu, đã nghỉ bao lâu), chạy cả hai bản rồi so quyết định bơm, tên luật và ngưỡng. Kết quả 0 ca khác nhau, tức là chép sang C++ không bị sai.
- Sao lại là 30.000? → Không có ý nghĩa đặc biệt, đủ nhiều để phủ mọi tổ hợp. Quan trọng là đầu vào cố tình lấy sát các mốc: ánh sáng 79.999/80.001 lux (mốc nắng gắt), thời gian chạy 599/600 s (mốc chạy tối đa), thời gian nghỉ 899/900 s (mốc nghỉ tối thiểu). Lỗi hay nằm ở các mốc này (dùng < hay ≤).
- Ngoài ra còn 8 test đơn vị viết tay cho từng tình huống (nóng khô, nắng gắt, chạy quá giờ...).""",

"Yêu cầu phi chức năng và kết quả": """NÓI:
Với phi chức năng, nhóm xin nói thẳng.
Độ trễ lệnh đo được 0,3 giây, đạt. Bảo mật đạt nhờ MQTT qua TLS và JWT.
Chu kỳ 5 phút đã có cấu hình, demo dùng 6 giây để dễ quan sát. Bộ đệm đủ dung lượng nhưng mới thử mất mạng 3,5 phút. Pin mới ước tính khoảng 2,8 tháng. Chạy ngoài trời thì chưa làm.
Chuyển: Tiếp theo là phần thiết kế.

HỎI–ĐÁP:
- Sao demo không dùng 5 phút? → 5 phút mới có một điểm dữ liệu thì không xem được gì trong buổi demo. Chỉ cần đổi DEMO_MODE 0 khi biên dịch là về thông số thật.
- NFR3 sao chỉ "một phần"? → Bộ đệm 80 bản ghi; ở chu kỳ 5 phút là 400 phút, vượt yêu cầu 60 phút. Nhưng mới thử mất mạng 3,5 phút, và bộ đệm nằm trong RAM nên mất điện là mất.
- NFR4 pin 6 tháng? → Chỉ ước tính khoảng 2,8 tháng với mạch tối giản, chưa có pin để đo thật (slide Deep Sleep).""",

"Kiến trúc hệ thống 4 lớp": """NÓI:
Hệ thống có 4 lớp. Thiết bị: ESP32 đọc cảm biến 2 giây một lần và tự quyết định bơm. Gateway: Wi-Fi hoặc 4G cùng broker Mosquitto, kết nối mã hóa TLS. Server: FastAPI lưu SQLite và mở API. Ứng dụng: web và điện thoại.
Lệnh đi ngược lại từ app qua backend, broker xuống ESP32. Vì quyết định nằm ở lớp thiết bị, các lớp sau có hỏng thì cây vẫn được tưới.
Chuyển: Phần tiếp theo là chi tiết lớp thiết bị, em xin mời bạn Tú trình bày.

HỎI–ĐÁP:
- Sao dùng MQTT mà không dùng HTTP? → MQTT nhẹ, ESP32 giữ một kết nối nên lệnh được đẩy xuống ngay (HTTP thì ESP32 phải hỏi liên tục). MQTT còn có Last Will để báo thiết bị chết, retained để giữ trạng thái cuối, và phiên bền để giữ lệnh khi thiết bị ngủ.
- Broker nằm ở đâu? → Mosquitto chạy bằng Docker trên laptop, cùng mạng với ESP32. App ngoài mạng đi qua Cloudflare Tunnel (HTTPS).
- Sao tách broker và backend? → Broker chỉ chuyển tin. Backend nghe broker rồi lưu CSDL, mở API. Backend tắt thì ESP32 vẫn chạy và vẫn tưới.""",

"Phần cứng: sơ đồ đấu dây": """NÓI:
Em là Tú, em xin trình bày tiếp phần thiết bị.
ESP32 nối DHT22 ở chân 15, cảm biến đất điện dung ở chân ADC 34, BH1750 qua I2C, rơ-le ở chân 32.
Nhóm thêm điện trở 100k để phát hiện đứt dây cảm biến đất, và điốt cùng tụ ở bơm để chống nhiễu. Bơm dùng nguồn riêng để không làm ESP32 bị reset.

HỎI–ĐÁP:
- Sao cảm biến đất ở GPIO34? → GPIO34 thuộc ADC1. ADC2 của ESP32 không dùng được khi bật Wi-Fi, nên cảm biến analog phải dùng ADC1.
- Điện trở 100k kéo xuống GND để làm gì? → Đứt dây thì chân ADC bị thả nổi, đọc ra số lung tung. Có 100k kéo xuống thì đứt dây sẽ đọc gần 0 (< 300). Cảm biến bình thường không bao giờ ra thấp vậy, nên firmware biết là đứt dây (S_SENSOR_FAULT).
- Điốt 1N4007 và tụ 100 µF? → Bơm là động cơ (cuộn cảm): lúc ngắt sinh xung điện áp ngược, điốt dập xung đó. Tụ giữ nguồn không bị sụt khi bơm khởi động, tránh ESP32 tự khởi động lại.
- Sao bơm dùng nguồn riêng? → Bơm kéo dòng lớn và gây nhiễu; nguồn chung dễ làm ESP32 reset.""",

"Linh kiện và chi phí (1 nút, mạch thử)": """NÓI:
Một nút mạch thử khoảng 350 đến 510 nghìn đồng, chưa tính pin và hộp chống nước, thêm khoảng 160 đến 250 nghìn. Mức này phù hợp với một hộ gia đình.

HỎI–ĐÁP:
- Sao chọn cảm biến đất điện dung mà không dùng loại 2 que (điện trở)? → Loại điện trở cho dòng điện chạy qua đất nên que bị ăn mòn sau vài tuần. Loại điện dung có lớp phủ, không tiếp xúc điện với đất nên bền hơn.
- Sao DHT22 mà không DHT11? → DHT22 chính xác hơn (±0,5 °C, ±2–5 %RH; DHT11 sai ±2 °C), mà ngưỡng tưới lại tính từ nhiệt độ và độ ẩm.
- Sao BH1750 mà không dùng quang trở? → BH1750 trả về lux đã hiệu chuẩn qua I2C. Quang trở phải tự hiệu chuẩn, không ra lux thật để so với mốc 80.000 lux.
- Rơ-le khác transistor/MOSFET thế nào? → Rơ-le là công tắc cơ: cách ly hoàn toàn mạch bơm với ESP32, đóng được cả nguồn xoay chiều, đấu đơn giản. Nhược điểm: cuộn rơ-le tốn khoảng 70 mA, kêu tách, tuổi thọ tiếp điểm có hạn. Bản chạy pin nên đổi sang MOSFET.""",

"Mạch thật": """NÓI:
Đây là mạch thật. Đầu ống nước đặt đối diện cảm biến để nước không xịt thẳng vào cảm biến, ESP32 và rơ-le để xa nước.
Cảm biến đất được hiệu chuẩn: khô đọc 2257, nhúng nước đọc 816, dưới 300 coi là đứt dây.

HỎI–ĐÁP:
- Sao đặt ống đối diện cảm biến? → Nếu xịt thẳng, cảm biến báo ướt ngay trong khi phần lớn chậu còn khô, bơm sẽ tắt quá sớm.
- Hiệu chuẩn như vậy đã chuẩn chưa? → Chưa. Mới đo trong không khí và cốc nước; đất thật cho giá trị khác, cần đo lại theo loại đất.""",

"Firmware ESP32": """NÓI:
Nguyên tắc của firmware: điều khiển bơm không phụ thuộc mạng.
Vòng 2 giây đọc cảm biến, tính ngưỡng, xét luật, điều khiển rơ-le; thêm hẹn giờ phần cứng để cắt bơm đúng hạn kể cả khi mạng treo.
Phần mạng gửi số đo, sự kiện bơm, trạng thái qua MQTT TLS và nhận lệnh. Mất mạng thì dữ liệu vào bộ đệm 80 bản ghi, có mạng gửi bù.
Lỗi cảm biến thì khóa bơm; Thủ công mà mất kết nối 60 giây thì tự về Tự động.

HỎI–ĐÁP:
- "Hẹn giờ riêng cắt bơm" là gì? → Dùng esp_timer (hẹn giờ phần cứng). Hết thời gian chạy tối đa thì rơ-le bị cắt đúng hạn, kể cả khi vòng lặp chính đang bị kẹt chờ mạng. Lỗi này nhóm gặp thật (slide Vấn đề phát hiện).
- Sao bộ đệm 80 bản ghi? → RAM có hạn và phải giữ được qua Deep Sleep (RTC RAM chỉ 8 KB). 80 × 5 phút = 400 phút, đủ yêu cầu 60 phút. Ở demo 6 s thì chỉ khoảng 8 phút.
- Sao gửi lại 3 bản ghi cuối khi nối lại? → Lúc Wi-Fi vừa rớt, thư viện vẫn báo gửi thành công dù gói tin không tới broker. Gửi lại 3 bản cuối cho chắc; trùng thì backend tự bỏ vì khóa (thiết bị, thời điểm) là duy nhất.
- Thủ công mà mất kết nối 60 s thì sao? → Tự về Tự động, tránh trường hợp người dùng bật tay rồi mất mạng, cây không được ai chăm.""",

"Thuật toán (1): ngưỡng tưới động": """NÓI:
Ngưỡng là mức độ ẩm đất mà dưới đó thì tưới. Gốc 35%, trời nóng hoặc khô thì tăng để tưới sớm hơn, trời mát hoặc ẩm thì giảm, và luôn giới hạn trong 25 đến 60%.
Ví dụ 36 độ, độ ẩm 40% thì ngưỡng lên 41,3%. Hệ số do nhóm chọn, chưa chỉnh theo loại cây.

HỎI–ĐÁP:
- Công thức lấy ở đâu? → Nhóm tự đặt dựa trên nguyên lý: trời nóng và khô thì cây thoát nước và đất bốc hơi nhanh hơn, nên phải tưới sớm hơn. Đây là công thức đơn giản hóa, không phải mô hình bốc thoát hơi chuẩn (như FAO Penman–Monteith). Hệ số chưa chỉnh theo loại cây, đó là hạn chế.
- Sao giới hạn 25–60%? → Để thời tiết bất thường hoặc cảm biến DHT đọc sai không đẩy ngưỡng tới mức vô lý (tưới liên tục hoặc không bao giờ tưới).
- Sao có cả "tối đa +8, +5"? → Mỗi yếu tố chỉ được đẩy ngưỡng một khoảng giới hạn, không yếu tố nào lấn át hết.""",

"Thuật toán (2): luật quyết định bơm": """NÓI:
Các luật xét từ trên xuống, gặp luật nào khớp thì dừng.
Trước hết là an toàn: lỗi cảm biến hoặc chạy quá giờ thì tắt. Đất dưới 15% thì bật ngay. Đất dưới ngưỡng thì bật, trừ khi vừa tưới xong cần chờ nước thấm, hoặc đang nắng gắt.
Bơm chỉ tắt khi đất vượt ngưỡng 5%, để rơ-le không bật tắt liên tục. Mỗi lần bơm đều ghi tên luật vào nhật ký.
Chuyển: Phần tiếp theo là cách dữ liệu đi từ ESP32 lên server và ứng dụng, em xin mời bạn Dương.

HỎI–ĐÁP:
- Vùng trễ 5% để làm gì? → Bật khi đất dưới ngưỡng, nhưng chỉ tắt khi đất vượt ngưỡng + 5%. Nếu bật/tắt cùng một mốc thì số đo dao động ±1–2% quanh mốc sẽ làm rơ-le bật tắt liên tục, hại bơm và rơ-le.
- Sao phải nghỉ tối thiểu (R5)? → Nước cần thời gian thấm tới cảm biến. Không nghỉ thì đất vẫn đo là khô, bơm chạy tiếp, dễ tưới quá tay. Thật 15 phút, demo 60 s.
- Sao giới hạn thời gian chạy (R4)? → Phòng khi cảm biến kẹt hay ống tuột: bơm không chạy mãi làm ngập hoặc cạn bể.
- Sao tránh nắng gắt (R6)? → Tưới lúc nắng trưa (> 80.000 lux) nước bốc hơi nhiều, phí. Nhưng nếu đất cực khô (< 15%) thì R1 vẫn tưới, vì cây chết khô còn tệ hơn.
- Cực khô mà vẫn phải nghỉ đủ? → Có. Nếu không, R4 vừa tắt thì R1 lại bật ngay, thành chạy liên tục.""",

"MQTT và backend": """NÓI:
Em là Dương, em xin trình bày phần truyền thông, backend, ứng dụng và bảo mật.
ESP32 dùng 4 topic: telemetry là số đo, event là sự kiện bơm, status là trạng thái online có Last Will để broker tự báo khi thiết bị mất kết nối, và cmd là lệnh từ backend.
Số đo dùng QoS 0 vì đã có bộ đệm và gửi bù; lệnh dùng QoS 1 để chắc chắn tới nơi, kèm thời điểm gửi để ESP32 bỏ lệnh quá cũ.
Backend FastAPI lưu SQLite và mở API; gửi lệnh bắt buộc đăng nhập JWT.

HỎI–ĐÁP (QoS):
- Sao telemetry và event để QoS 0? → (1) Thư viện PubSubClient trên ESP32 chỉ gửi được QoS 0. (2) Số đo gửi vài giây một lần, mất một bản thì bản sau thay thế. (3) Độ tin cậy được làm ở tầng ứng dụng: gửi lỗi thì giữ trong bộ đệm, nối lại thì gửi lại 3 bản cuối, backend bỏ bản trùng. Như vậy dữ liệu không mất mà không tốn thêm gói xác nhận cho mỗi bản tin.
- Sao cmd để QoS 1? → Lệnh phải tới nơi. QoS 1 cộng phiên bền thì broker giữ lệnh hộ lúc ESP32 ngủ hay rớt mạng, rồi giao lại sau. QoS 1 có thể giao trùng, nhưng lệnh mang trạng thái ("chế độ thủ công, bơm bật") chứ không phải "đảo trạng thái", nên nhận 2 lần vẫn cho cùng kết quả.
- Sao không dùng QoS 2? → QoS 2 phải bắt tay 4 bước, tốn hơn, PubSubClient không hỗ trợ, và lệnh đã chịu được việc nhận trùng nên không cần.
- Status sao QoS 1 + retained? → Retained: broker giữ bản tin cuối, backend khởi động lại là biết ngay thiết bị đang online hay không. Last Will: ESP32 khai báo trước bản tin "online: false"; mất kết nối quá khoảng 1,5 lần keepalive (keepalive 30 s → khoảng 45 s) thì broker tự phát bản tin đó.
- Lệnh có "ts" để làm gì? → Broker có thể giữ lệnh rất lâu. Không ai muốn lệnh "bật bơm" từ 3 tiếng trước lại chạy. Vì vậy ESP32 bỏ lệnh cũ hơn 60 s (bản Deep Sleep: thời gian ngủ + 30 s).
- Sao SQLite? → Một vài thiết bị, dữ liệu nhỏ, không cần chạy server CSDL riêng. Khóa duy nhất (thiết bị, ts) giúp bỏ bản trùng. Nhiều thiết bị thì chuyển sang PostgreSQL/TimescaleDB.
- Sao FastAPI? → Python nhóm quen, viết API nhanh, có sẵn tài liệu API tự sinh.""",

"Ứng dụng: web và điện thoại": """NÓI:
Dashboard có 4 thẻ số đo, thanh độ ẩm đất kèm vạch ngưỡng, khối điều khiển bơm có giải thích luật, biểu đồ và nhật ký.
Gửi lệnh xong, app chờ thiết bị xác nhận mới báo thành công. App điện thoại chính là trang web này cài lên màn hình chính, truy cập qua Cloudflare Tunnel.
Chuyển: Vì điều khiển được thiết bị thật từ xa, bảo mật rất quan trọng.

HỎI–ĐÁP:
- Sao không viết app điện thoại riêng? → App riêng phải viết cho từng hệ điều hành (Android, iOS), riêng iOS còn cần máy Mac để build. Web app (PWA) dùng chung một mã cho máy tính và điện thoại, cài lên màn hình chính như app.
- Cloudflare Tunnel để làm gì? → Laptop nằm sau NAT (4G còn là NAT của nhà mạng) nên không mở cổng được. Tunnel tạo đường HTTPS từ Internet vào laptop mà không cần mở cổng router.
- App biết lệnh đã tới bằng cách nào? → App không tin vào việc gửi lệnh thành công. Nó chờ dữ liệu mới từ thiết bị báo đúng trạng thái rồi mới hiện "Thiết bị đã xác nhận sau X giây".""",

"Bảo mật hệ thống": """NÓI:
Bản đầu nhóm dùng broker công cộng không mã hóa: ai biết tên topic là gửi được lệnh bật bơm, bỏ qua cả đăng nhập của app. Vì vậy nhóm làm lại bảo mật theo từng lớp.
Thiết bị: mật khẩu không đưa lên GitHub, bỏ lệnh quá cũ, bơm luôn có hẹn giờ cắt.
MQTT: broker riêng chỉ mở TLS; ESP32 kiểm tra chứng chỉ broker; mỗi thiết bị một tài khoản, và phân quyền để thiết bị chỉ gửi dữ liệu và nhận lệnh của chính nó.
Backend: lệnh cần JWT, mật khẩu được băm, sai 5 lần thì khóa đăng nhập.
Nhóm đã thử tấn công thật: không tài khoản, sai mật khẩu, không có chứng chỉ, giả thiết bị khác đều bị chặn. Phần còn hở là chưa mã hóa flash, và broker đang chạy trên laptop.
Chuyển: Phần thiết kế đến đây là hết, em xin mời bạn Khôi trình bày phần thực nghiệm và demo.

HỎI–ĐÁP:
- TLS bảo vệ gì? → Mã hóa đường truyền (không nghe lén được) và xác thực broker: ESP32 kiểm tra chứng chỉ broker bằng CA của nhóm nạp sẵn, nên không bị broker giả lừa.
- Chứng chỉ tự ký có an toàn không? → Với hệ thống khép kín thì được, vì ESP32 chỉ tin đúng CA của nhóm. Hạn chế là phải tự quản lý CA; đưa lên máy chủ có tên miền thì dùng chứng chỉ thật (Let's Encrypt).
- ACL là gì? → Luật trên broker: thiết bị esp32-garden chỉ được gửi vào topic của chính nó và chỉ nhận lệnh của nó; backend chỉ đọc dữ liệu và gửi lệnh. Một thiết bị bị lộ mật khẩu cũng không giả được thiết bị khác.
- JWT là gì, sao HS256? → Token có chữ ký, đăng nhập một lần rồi gửi kèm mỗi lệnh, hạn 12 giờ. HS256 dùng một khóa bí mật phía server, đủ cho một backend. So chữ ký bằng hmac.compare_digest để không bị tấn công đo thời gian.
- Băm mật khẩu PBKDF2? → Không lưu mật khẩu gốc mà lưu bản băm có salt, 200.000 vòng. Lộ file cũng khó dò ngược. Kèm khóa đăng nhập 60 s khi sai 5 lần để chống dò mật khẩu.
- Còn hở gì? → Chưa mã hóa flash (cầm board là đọc được mật khẩu); chưa thu hồi token trước hạn; broker chạy trên laptop.""",

"Kịch bản thực nghiệm trên mạch thật": """NÓI:
Em là Khôi, em xin trình bày phần thực nghiệm, demo và phần kết.
Nhóm chạy 5 bài thử trên mạch thật: tưới tự động, điều khiển từ xa, đứt dây cảm biến đất, hỏng DHT22, và mất Wi-Fi. Số liệu lấy từ log của ESP32 và cơ sở dữ liệu.
Chuyển: Mời thầy xem video demo.

HỎI–ĐÁP:
- Sao làm trên broker công cộng? → Ngày 24/12 chưa chuyển sang broker riêng. Sau khi chuyển (27/12) nhóm đã thử lại kết nối, gửi dữ liệu, lệnh và Deep Sleep, nhưng chưa chạy lại đủ T1–T5.""",

"Video demo trên mạch thật": """NÓI:
(Mở file docs/video/demo_mach_that.mp4.)
Trong video: bật bơm từ điện thoại; rút dây cảm biến thì app báo Lỗi và khóa bơm; tắt hotspot, rút cảm biến cho khô thì bơm tự bật; bật lại mạng thì dữ liệu về app; cuối cùng là biểu đồ và nhật ký.

HỎI–ĐÁP:
- Đoạn 0:49 app hiện 100% chứ không phải Lỗi? → Lúc đó đang ở chế độ Thủ công. Thủ công bỏ qua khóa lỗi cảm biến (người điều khiển tự chịu trách nhiệm). Bấm Tự động là chuyển sang S_SENSOR_FAULT và hiện Lỗi.
- Lần bơm trong video có đúng lúc mất mạng không? → Lúc quay board cắm sạc, không có log Serial nên không chứng minh được. Số liệu mất mạng chính thức lấy từ T5 ngày 24/12 (slide T5).""",

"T1 – Tưới tự động": """NÓI:
Rút cảm biến ra, đất tụt dưới 15%: bơm bật, đúng 2 giây thì tắt, nghỉ đủ 60 giây mới bơm lần hai. Cắm lại vào đất ẩm thì ngừng tưới. Các luật chạy đúng thứ tự và đúng thời gian.

HỎI–ĐÁP:
- Sao chỉ bơm 2 giây? → Chậu nhỏ, bơm khoảng 20–30 ml/s, 2 giây là khoảng 50 ml. Thông số thật là tối đa 10 phút.""",

"T5 – Mất Wi-Fi": """NÓI:
Đây là bài thử quan trọng nhất. Nhóm tắt mạng 3 phút 32 giây: bơm vẫn tự bật 2 lần đúng luật, bộ đệm tăng tới 37 bản ghi.
Có mạng lại, dữ liệu được gửi bù đủ, cơ sở dữ liệu liên tục không bị hụt, nhật ký có đủ các lần bơm lúc offline.

HỎI–ĐÁP:
- Biểu đồ dưới là gì? → Số bản ghi đang chờ trong bộ đệm theo thời gian: tăng đều khi mất mạng, về 0 khi gửi bù xong.
- Mất mạng lâu hơn 8 phút thì sao? → Bộ đệm vòng: bản cũ nhất bị ghi đè. Ở chu kỳ thật 5 phút thì giữ được hơn 6 giờ.""",

"Tổng hợp kết quả": """NÓI:
Tóm lại, cả 5 bài thử đều đạt. Lệnh tới trong khoảng 0,3 giây; lỗi cảm biến được phát hiện và khóa bơm đúng; mất mạng vẫn tưới và gửi bù đủ.
Deep Sleep và broker TLS cũng chạy được. Các bài thử T1 đến T5 làm khi còn dùng broker công cộng, sau đó nhóm đã thử lại trên broker TLS.

HỎI–ĐÁP:
- T2 đo 0,3 s thế nào? → App ghi thời điểm bấm, đến khi dữ liệu từ thiết bị báo đúng trạng thái mới thì tính thời gian. 6/6 lệnh tới.
- T3 có lỗi gì? → Bơm bị khóa đúng, nhưng web cũ hiện đất 100% khi đứt dây. Nhóm đã sửa để hiện "Lỗi".""",

"Vấn đề phát hiện khi chạy thật": """NÓI:
Chạy thật giúp nhóm tìm ra 3 lỗi mà mô phỏng không thấy.
Một: rớt Wi-Fi làm mất một bản ghi, sửa bằng gửi lại 3 bản cuối. Hai: Wi-Fi không có Internet làm bơm chạy 5 giây thay vì 2, sửa bằng hẹn giờ phần cứng. Ba: ở chế độ ngủ, lệnh bị coi là cũ và bỏ, sửa bằng nới ngưỡng thời gian.

HỎI–ĐÁP:
- Lỗi mất bản ghi khi rớt Wi-Fi? → Kết nối TCP "chết lửng": thư viện vẫn báo gửi được nhưng gói tin không tới broker. Sửa bằng gửi lại 3 bản cuối khi nối lại, backend bỏ bản trùng.
- Lỗi bơm chạy 5 s thay vì 2 s? → Wi-Fi có nhưng không có Internet thì lệnh nối MQTT treo vài giây, vòng lặp không kịp tắt bơm. Sửa bằng hẹn giờ phần cứng cắt rơ-le, không phụ thuộc vòng lặp.
- Lỗi Deep Sleep bỏ lệnh? → Ngủ 60 s, lệnh bấm ngay lúc ESP32 vừa ngủ tới nơi đã gần 60 s tuổi, bị coi là lệnh cũ và bỏ. Sửa: ngưỡng = thời gian ngủ + 30 s; thử lại thì lệnh 71 s tuổi vẫn chạy.""",

"Deep Sleep": """NÓI:
Để hướng tới chạy pin, ESP32 thức dậy đo, quyết định, gửi rồi ngủ tiếp. Dữ liệu cần nhớ được giữ trong RTC RAM, lệnh tới lúc ngủ được broker giữ hộ.
Đánh đổi là lệnh có thể trễ một chu kỳ ngủ, nên khi đang Thủ công hoặc đang bơm thì không ngủ. Với TLS, mỗi lần thức chỉ 2,5 đến 3,2 giây.

HỎI–ĐÁP:
- Ngủ thì lệnh đi đâu? → Broker giữ hộ nhờ phiên bền và QoS 1, ESP32 thức dậy là nhận.
- Sao bản demo tắt Deep Sleep? → Để lệnh từ app phản hồi ngay khi demo. Bật bằng LOW_POWER 1 khi biên dịch.
- Ngủ thì rơ-le có tự bật không? → Không, chân rơ-le được giữ ở mức TẮT trong lúc ngủ (gpio_hold).""",

"Deep Sleep có thật sự tiết kiệm? (ước tính)": """NÓI:
Mỗi lần thức tốn điện để nối lại Wi-Fi, nên ngủ dưới khoảng 10 đến 20 giây còn tốn hơn luôn thức. Vì vậy demo ngủ 60 giây, bản thật 5 phút.
Ước tính với mạch tối giản được khoảng 2,8 tháng pin, muốn 6 tháng phải ngủ 15 phút. Đây là ước tính vì nhóm chưa có pin và đồng hồ đo dòng.

HỎI–ĐÁP:
- Sao board hiện tại chỉ khoảng 12 ngày? → Board DevKit có IC ổn áp, đèn LED, chip USB luôn tốn điện kể cả khi ESP32 ngủ, cộng cảm biến đất luôn được cấp nguồn. Mạch tối giản bỏ các thứ này thì xuống khoảng 2,6 mA.
- Làm sao đạt 6 tháng? → Ngủ 15 phút thì được khoảng 8 tháng nhưng trái NFR1 (5 phút). Hướng hợp lý: tách nút cảm biến chạy pin và nút bơm cắm điện.""",

"Hạn chế và hướng phát triển": """NÓI:
Hạn chế: broker chạy trên laptop, bộ đệm mất khi mất điện, chưa có pin và hộp chống nước, hệ số ngưỡng chưa chỉnh theo cây.
Hướng phát triển: đưa broker lên máy chủ thật, lưu đệm vào flash, tách nút cảm biến chạy pin với nút bơm, thêm dự báo thời tiết để hoãn tưới khi sắp mưa.""",

"Phân công": """NÓI:
Bạn Dương làm backend, cơ sở dữ liệu và JWT; em làm firmware, thuật toán và phần cứng; bạn Tú làm web và cảnh báo; bạn Toàn làm broker, chi phí và báo cáo. Mã nguồn có trên GitHub.""",

"__thanks__": """NÓI:
Phần trình bày của nhóm đến đây là hết. Nhóm em cảm ơn thầy và các bạn đã lắng nghe, nhóm rất mong nhận được câu hỏi và góp ý ạ.""",
}

# Người nói theo đoạn liền (đại khái theo nhiệm vụ; Khôi mở video demo)
SPEAKER = {}
for _k in ("__cover__", "Nội dung", "Bài toán", "Yêu cầu chức năng và kết quả", "Yêu cầu phi chức năng và kết quả", "Kiến trúc hệ thống 4 lớp"):
    SPEAKER[_k] = "Toàn"
for _k in ("Phần cứng: sơ đồ đấu dây", "Linh kiện và chi phí (1 nút, mạch thử)", "Mạch thật", "Firmware ESP32",
           "Thuật toán (1): ngưỡng tưới động", "Thuật toán (2): luật quyết định bơm"):
    SPEAKER[_k] = "Tú"
for _k in ("MQTT và backend", "Ứng dụng: web và điện thoại", "Bảo mật hệ thống"):
    SPEAKER[_k] = "Dương"
for _k in NOTES:
    SPEAKER.setdefault(_k, "Khôi")
NOTES = {k: f"NGƯỜI NÓI: {SPEAKER[k]}\n" + v for k, v in NOTES.items()}

