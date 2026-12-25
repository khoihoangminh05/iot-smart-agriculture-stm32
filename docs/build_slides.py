"""Dựng slide Checkpoint 1 từ mẫu HUST. Chạy: python build_slides.py  (cần python-pptx, Pillow).
Ảnh chụp: docs/screenshots/. Ảnh sản phẩm/icon (tùy chọn): docs/assets/ (xem ASSETS bên dưới), có thì tự chèn."""
import copy, os, sys
sys.stdout.reconfigure(encoding="utf-8")
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt
from pptx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "template", "hust_template.pptx")
OUT = os.environ.get("OUT_PPTX", os.path.join(HERE, "Checkpoint1_STM32_v2.pptx"))
SHOTS = os.environ.get("SHOTS_DIR", os.path.join(HERE, "screenshots"))
ASSETS = os.path.join(HERE, "assets")
REPO_URL = "https://github.com/khoihoangminh05/iot-smart-agriculture-stm32"

RED, TEXT, GREY = "C00000", "222222", "F2F2F2"
FONT = "Lato"
rgb = lambda h: RGBColor.from_string(h)

prs = Presentation(TEMPLATE)
orig = list(prs.slides)
keep_cover, keep_title, keep_thanks = orig[0], orig[2], orig[14]
LAYOUT = prs.slide_layouts


def layout(name):
    return [l for l in LAYOUT if l.name == name][0]


# ---------------- helpers ----------------
def run(p, t, size=20, bold=False, color=TEXT):
    r = p.add_run(); r.text = t
    f = r.font; f.size = Pt(size); f.bold = bold; f.name = FONT; f.color.rgb = rgb(color)

def textbox(slide, x, y, w, h):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.text_frame.word_wrap = True
    return tb

def bullets(slide, items, x=0.6, y=1.15, w=10.6, h=4.9, size=20, space=8):
    """items: chuỗi -> gạch đầu dòng; ("h", chuỗi) -> dòng tiêu đề đỏ; ("s", chuỗi) -> gạch con."""
    tf = textbox(slide, x, y, w, h).text_frame
    first = True
    for it in items:
        kind, t = ("b", it) if isinstance(it, str) else it
        p = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        p.space_after = Pt(space)
        if kind == "h":
            run(p, t, size, True, RED)
        else:
            ind = 0.35 if kind == "b" else 0.7
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(int(Inches(ind)))); pPr.set("indent", str(int(-Inches(0.3))))
            bu = pPr.makeelement(qn("a:buChar"), {"char": "•" if kind == "b" else "–"}); pPr.append(bu)
            run(p, t, size if kind == "b" else size - 2)
    return tf

def add_slide_number(slide):
    for ph in slide.slide_layout.placeholders:
        if "SLIDE_NUMBER" in str(ph.placeholder_format.type):
            el = copy.deepcopy(ph._element)
            nv = el.find(qn("p:nvSpPr")).find(qn("p:cNvPr"))
            for ch in list(nv): nv.remove(ch)
            ids = [int(i) for i in slide.shapes._spTree.xpath("//p:cNvPr/@id")] or [1]
            nv.set("id", str(max(ids) + 1))
            for ch in list(el.find(qn("p:spPr"))): el.find(qn("p:spPr")).remove(ch)
            for ch in list(el.find(qn("p:txBody")).find(qn("a:lstStyle"))): el.find(qn("p:txBody")).find(qn("a:lstStyle")).remove(ch)
            slide.shapes._spTree.append(el)
            return

def new_slide(title):
    s = prs.slides.add_slide(layout("Section Header"))
    for ph in list(s.placeholders):
        if "TITLE" not in str(ph.placeholder_format.type):
            ph._element.getparent().remove(ph._element)
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(0.37), Inches(0.12), Inches(11.3), Inches(0.6)
    tf = t.text_frame; tf.clear(); tf.word_wrap = True
    run(tf.paragraphs[0], title, 28, True, RED)
    add_slide_number(s)
    return s

def table(slide, x, y, col_w, rows, size=16, row_h=0.45):
    shp = slide.shapes.add_table(len(rows), len(col_w), Inches(x), Inches(y), Inches(sum(col_w)), Inches(row_h * len(rows)))
    tbl = shp.table
    for i, cw in enumerate(col_w): tbl.columns[i].width = Inches(cw)
    for r, row in enumerate(rows):
        tbl.rows[r].height = Inches(row_h)
        for c, val in enumerate(row):
            cell = tbl.cell(r, c); cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Inches(0.1); cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.fill.solid(); cell.fill.fore_color.rgb = rgb(RED if r == 0 else ("FFFFFF" if r % 2 else GREY))
            p = cell.text_frame.paragraphs[0]; p.text = ""
            run(p, val, size, r == 0, "FFFFFF" if r == 0 else TEXT)
    return shp

def picture(slide, path, x, y, w, h, border=True):
    from PIL import Image
    iw, ih = Image.open(path).size
    sc = min(w / iw, h / ih); pw, ph = iw * sc, ih * sc
    pic = slide.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))
    if border: pic.line.color.rgb = rgb("BBBBBB"); pic.line.width = Pt(1)
    return pic

def box(slide, x, y, w, h, lines, size=16, fill="FFFFFF"):
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = rgb(fill); s.line.color.rgb = rgb(RED); s.line.width = Pt(1.5); s.shadow.inherit = False
    tf = s.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, (t, b) in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = PP_ALIGN.CENTER
        run(p, t, size if b else size - 2, b, RED if b else TEXT)
    return s

def arrow(slide, x, y, w=0.45):
    a = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(0.3))
    a.fill.solid(); a.fill.fore_color.rgb = rgb("555555"); a.line.fill.background(); a.shadow.inherit = False

def label(slide, x, y, w, t, size=14, bold=False, color=TEXT, align=PP_ALIGN.CENTER):
    tf = textbox(slide, x, y, w, 0.6).text_frame
    tf.paragraphs[0].alignment = align; run(tf.paragraphs[0], t, size, bold, color)

def asset(name):
    p = os.path.join(ASSETS, name)
    return p if os.path.exists(p) else None


# ---------------- bìa + giới thiệu ----------------
tbs = [sh for sh in keep_title.shapes if sh.has_text_frame and sh.shape_type == 17]
t_title, t_sub = tbs[0], tbs[1]
t_title.left, t_title.top, t_title.width, t_title.height = Inches(0.42), Inches(2.0), Inches(10.6), Inches(1.5)
tf = t_title.text_frame; tf.clear(); tf.word_wrap = True
run(tf.paragraphs[0], "SMART AGRICULTURE", 48, True, RED)
run(tf.add_paragraph(), "NÔNG NGHIỆP THÔNG MINH", 32, True, RED)
t_sub.left, t_sub.top, t_sub.width, t_sub.height = Inches(0.42), Inches(3.75), Inches(10.6), Inches(2.4)
tf = t_sub.text_frame; tf.clear(); tf.word_wrap = True
for i, (t, sz, b, c) in enumerate([("Ngưỡng tưới động và tự động hóa tại biên", 22, False, RED),
                                    ("Nhóm STM32 – IT4735 IoT và ứng dụng", 18, True, TEXT),
                                    ("Nguyễn Đình Đăng Dương (20230022) · Hoàng Minh Khôi (20230042)", 16, False, TEXT),
                                    ("Nguyễn Thanh Tú (20230075) · Nguyễn Ngọc Toàn (20230073)", 16, False, TEXT)]):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.space_after = Pt(6); run(p, t, sz, b, c)

# ---------------- 3. Vấn đề, người dùng ----------------
s = new_slide("Vấn đề và đối tượng người dùng")
bullets(s, [("h", "Người dùng"), "Nông hộ, hợp tác xã trồng rau, hoa màu", "Chủ nhà màng, vườn ươm",
            ("h", "Vấn đề"), "Tưới theo giờ hoặc ngưỡng cố định: lãng phí nước, úng hoặc héo cây",
            "Tốn công đi tưới, khó theo dõi từ xa", "Vùng nông thôn hay mất mạng",
            ("h", "Giải pháp"), "Tưới theo nhiệt độ, độ ẩm không khí, độ ẩm đất",
            "ESP32 tự quyết định, mất mạng vẫn chạy; giám sát và điều khiển qua web"],
        w=8.2 if asset("nongdan.png") else 10.6, size=20, space=6)
if asset("nongdan.png"): picture(s, asset("nongdan.png"), 8.9, 1.3, 2.8, 3.6, border=False)

# ---------------- 4. FR ----------------
s = new_slide("Yêu cầu chức năng")
table(s, 0.6, 1.2, [1.0, 9.6], [["Mã", "Yêu cầu"],
      ["FR1", "Giám sát 4 thông số trên web: nhiệt độ, độ ẩm không khí, độ ẩm đất, ánh sáng"],
      ["FR2", "Ngưỡng tưới động theo nhiệt độ, độ ẩm không khí, độ ẩm đất"],
      ["FR3", "Tự động hóa tại biên: thuật toán chạy trên ESP32, mất mạng vẫn tưới"],
      ["FR4", "Điều khiển từ xa: chuyển Auto/Thủ công, bật/tắt bơm trên web"],
      ["FR5", "Lưu lịch sử (ngày/tuần/tháng), nhật ký ghi rõ bơm bật theo luật nào"],
      ["FR6", "Cảnh báo khi vượt ngưỡng an toàn hoặc mất tín hiệu thiết bị"]], size=18, row_h=0.62)

# ---------------- 5. NFR ----------------
s = new_slide("Yêu cầu phi chức năng")
table(s, 0.6, 1.2, [1.2, 5.0, 4.4], [["Mã", "Yêu cầu", "Chỉ tiêu"],
      ["NFR1", "Chu kỳ gửi dữ liệu", "5 phút/lần"],
      ["NFR2", "Độ trễ lệnh thủ công (web → rơ-le)", "≤ 5 giây"],
      ["NFR3", "Đệm dữ liệu khi mất mạng", "≥ 60 phút, đồng bộ bù"],
      ["NFR4", "Tiết kiệm năng lượng", "Deep Sleep, pin ≥ 6 tháng"],
      ["NFR5", "Độ bền ngoài trời", "Chống nước/bụi, chịu 50°C"],
      ["NFR6", "Bảo mật", "MQTT qua TLS, API dùng JWT"]], size=18, row_h=0.62)

# ---------------- 6. Kiến trúc ----------------
s = new_slide("Kiến trúc hệ thống 4 lớp")
layers = [("1. Thiết bị", ["ESP32 + cảm biến", "+ rơ-le bơm"], "esp32.png"),
          ("2. Gateway", ["Router Wi-Fi", "+ MQTT broker"], "router.png"),
          ("3. Server", ["Backend FastAPI", "+ SQLite"], "server.png"),
          ("4. Ứng dụng", ["Dashboard web", "App điện thoại"], "web.png")]
HAS_IMG = any(asset(l[2]) for l in layers)
top = 2.3 if HAS_IMG else 1.4
duties = ["Đọc cảm biến, tự quyết định bơm theo thuật toán, gửi số đo lên",
          "Router đưa ESP32 ra Internet; broker nhận và chuyển tin theo topic",
          "Nghe broker, lưu CSDL, cấp API, kiểm tra đăng nhập, gửi lệnh xuống",
          "Hiển thị số đo, biểu đồ, nhật ký; bật/tắt bơm, đổi Auto/Thủ công"]
for i, (nm, it, img) in enumerate(layers):
    x = 0.4 + i * 3.0
    if asset(img): picture(s, asset(img), x, 1.05, 2.0, 1.2, border=False)
    box(s, x, top, 2.0, 1.25, [(nm, True)] + [(t, False) for t in it], size=16)
    tf = textbox(s, x - 0.05, top + 1.4, 2.2, 1.6).text_frame
    run(tf.paragraphs[0], duties[i], 13)
    if i < 3: arrow(s, x + 2.0 + 0.3, top + 0.48, 0.4)
for i, t in enumerate(["MQTT\n:1883", "MQTT\nsubscribe", "HTTP REST\n+ JWT"]):
    label(s, 0.4 + i * 3.0 + 1.95, top + 0.8, 1.1, t, size=11, bold=True, color=RED)
label(s, 0.4, 5.6, 11.4, "Chiều dữ liệu: thiết bị → ứng dụng. Chiều lệnh: ứng dụng → backend → broker (topic cmd) → ESP32.", size=14, align=PP_ALIGN.LEFT, color="555555")

# ---------------- 6b. MQTT ----------------
s = new_slide("MQTT: topic và cấu hình")
table(s, 0.4, 1.1, [1.6, 2.2, 2.0, 5.6], [["Topic", "Bên gửi", "Cờ", "Nội dung"],
      ["telemetry", "ESP32", "QoS 0", "temp, hum, soil, lux, pump, mode, rule, thr, ts (JSON)"],
      ["event", "ESP32", "QoS 0", "bơm bật/tắt, kèm mã luật"],
      ["status", "ESP32 / broker", "QoS 1, retained", "{\"online\": true/false}, false do Last Will"],
      ["cmd", "Backend", "QoS 1", "chế độ Auto/Thủ công, bật/tắt bơm"]], size=14, row_h=0.62)
bullets(s, ["Broker: broker.hivemq.com, cổng 1883", "Gốc topic: stm32nhom02/agri/<thiết bị>/...",
            "ESP32: PubSubClient, keepalive 30 s, buffer 512 byte, client ID agri-<MSSV>-<giờ>",
            "Backend: paho-mqtt 2, subscribe telemetry, event, status (QoS 1)",
            "Last Will: QoS 1, retained, {\"online\": false}",
            "Mất mạng: bộ đệm 80 mẫu, gửi bù theo timestamp gốc"], x=0.4, y=4.3, w=11.4, size=15, space=3)

# ---------------- 6c. Giao thức từng chặng ----------------
s = new_slide("Giao thức từng chặng")
table(s, 0.4, 1.1, [2.6, 2.9, 3.6, 2.3], [["Chặng", "Giao thức", "Dữ liệu", "Trạng thái"],
      ["Cảm biến → ESP32", "1-Wire (DHT22), ADC", "nhiệt độ, độ ẩm, đất, ánh sáng", "đang làm"],
      ["ESP32 → Router", "Wi-Fi 2.4 GHz", "gói IP", "đang làm"],
      ["ESP32 → Broker", "MQTT / TCP :1883", "JSON, mỗi 5 s", "đã chạy"],
      ["Broker → Backend", "MQTT subscribe", "telemetry, event, status", "đã chạy"],
      ["Backend → Web", "HTTP REST + JWT", "JSON", "đã chạy"],
      ["Web → ESP32", "REST rồi MQTT cmd", "lệnh bơm, chế độ", "chưa thử"],
      ["Backend → App điện thoại", "REST + JWT", "như web", "chưa làm"]], size=14, row_h=0.62)
label(s, 0.4, 6.1, 11.4, "Ánh sáng: BH1750 (I2C). MQTT mã hóa TLS cổng 8883.", size=13, align=PP_ALIGN.LEFT, color="555555")

# ---------------- 7. Thiết bị, chi phí ----------------
s = new_slide("Thiết bị và chi phí ước tính (1 nút)")
rows = [["Thiết bị", "SL", "Vai trò", "Giá (VNĐ)"],
        ["ESP32 DevKit", "1", "Đọc cảm biến, tính ngưỡng, quyết định bơm, gửi MQTT qua Wi-Fi", "120–150k"],
        ["DHT22", "1", "Đo nhiệt độ và độ ẩm không khí để tính ngưỡng", "70–110k"],
        ["Cảm biến độ ẩm đất", "1", "Đo độ ẩm đất (ADC), so với ngưỡng để quyết định tưới", "30–40k"],
        ["BH1750", "1", "Đo ánh sáng (I2C), hoãn tưới khi nắng gắt", "30–40k"],
        ["Rơ-le 1 kênh", "1", "Đóng ngắt nguồn máy bơm theo lệnh của ESP32", "15–25k"],
        ["Máy bơm mini", "1", "Bơm nước tưới cho cây", "30–60k"],
        ["Pin 18650 + mạch sạc", "1 bộ", "Cấp nguồn cho nút cảm biến chạy pin", "100–150k"],
        ["Hộp IP65", "1", "Chống nước và bụi cho mạch đặt ngoài trời", "60–100k"],
        ["Dây, đầu nối", "1 bộ", "Nối cảm biến, rơ-le và bơm vào ESP32", "50k"],
        ["Tổng cho 1 nút", "", "", "≈ 500–750k"]]
photos = [asset(n) for n in ("esp32.png", "dht22.png", "soil.png", "relay.png", "pump.png", "battery.png")]
photos = [p for p in photos if p]
table(s, 0.4, 1.05, [2.2, 0.7, 4.9, 1.4], rows, size=13, row_h=0.44)
if photos:
    for i, p in enumerate(photos[:6]):
        picture(s, p, 9.8 + (i % 2) * 1.6, 1.05 + (i // 2) * 1.55, 1.5, 1.45, border=False)
label(s, 0.4, 6.1, 9, "Giá ước tính theo thị trường, chưa có báo giá chính thức.", size=12, align=PP_ALIGN.LEFT, color="666666")

# ---------------- 8. Công nghệ ----------------
s = new_slide("Công nghệ sử dụng")
table(s, 0.3, 1.05, [1.5, 2.8, 3.1, 4.2], [["Thành phần", "Công nghệ", "Sử dụng", "Lý do chọn"],
      ["Vi điều khiển", "ESP32, Arduino framework (C++)", "Đọc ADC và DHT22, chạy thuật toán tưới tại chỗ", "Có sẵn Wi-Fi, ADC, Deep Sleep; giá khoảng 120k"],
      ["Thư viện firmware", "PubSubClient, ArduinoJson, DHT sensor library", "MQTT client, đóng gói JSON, đọc DHT22", "Nhẹ, phổ biến, đủ cho MQTT 3.1.1 (chỉ gửi QoS 0)"],
      ["Giao thức", "MQTT 3.1.1 trên TCP, Wi-Fi 2.4 GHz", "Last Will, retained, bộ đệm gửi bù", "Gói tin nhỏ, đẩy lệnh xuống được, Last Will báo thiết bị offline"],
      ["Broker", "HiveMQ công cộng, cổng 1883", "Trung chuyển topic telemetry, event, status, cmd", "Không cần cài, truy cập từ mọi nơi; chưa mã hóa nên sẽ chuyển sang Mosquitto + TLS"],
      ["Backend", "Python FastAPI + uvicorn, paho-mqtt 2", "Subscribe broker, ghi CSDL, REST API", "Viết nhanh, có sẵn kiểm tra dữ liệu và tài liệu API"],
      ["Xác thực", "JWT HS256", "Đăng nhập, bảo vệ API gửi lệnh", "Server không giữ phiên; cài bằng thư viện chuẩn, không thêm phụ thuộc"],
      ["CSDL", "SQLite", "Bảng số đo, sự kiện, trạng thái; API gom nhóm theo thời gian", "Một file, không cần cài; đủ cho vài thiết bị, nâng cấp sau nếu dữ liệu lớn"],
      ["Web", "HTML, JavaScript, Chart.js", "Biểu đồ, bảng nhật ký, điều khiển bơm", "Không cần bước build, nhẹ, vẽ biểu đồ nhanh"],
      ["App điện thoại", "Flutter hoặc React Native", "Gọi cùng REST API và JWT như web", "Một mã nguồn cho Android và iOS, dùng lại backend"]], size=11, row_h=0.52)

# ---------------- 9. Thuật toán ----------------
s = new_slide("Thuật toán (1): ngưỡng tưới động")
bullets(s, [("h", "Ngưỡng = mức độ ẩm đất (%) mà dưới đó thì tưới"), "Bắt đầu 35%, rồi cộng/trừ theo thời tiết",
            ("h", "Điều chỉnh"), "Nóng (>30°C): + (T−30)×0.8, tối đa +8", "Không khí khô (<50%): + (50−H)×0.15, tối đa +5",
            "Mát (<20°C): − (20−T)×0.4, tối đa −4", "Ẩm cao (>80%): − (H−80)×0.25, tối đa −5",
            "Giới hạn cuối: 25% – 60%"], x=0.5, w=6.2, size=16, space=4)
bullets(s, [("h", "Ví dụ: T = 36°C, H = 40%"), "Nóng: (36−30)×0.8 = +4.8", "Khô: (50−40)×0.15 = +1.5",
            "Ngưỡng = 35 + 4.8 + 1.5 = 41.3%", "Đất dưới 41.3% thì tưới",
            ("h", "Lưu ý"), "Hệ số do nhóm chọn, chưa hiệu chỉnh với đất và cây thật",
            "C++ trên ESP32 và Python cho kết quả giống nhau trên 30.000 ca thử"], x=6.9, w=5.0, size=16, space=4)

s = new_slide("Thuật toán (2): luật quyết định bơm")
table(s, 0.4, 1.05, [0.7, 2.6, 5.0, 3.1], [["#", "Luật", "Điều kiện", "Kết quả"],
      ["1", "R4_MAX_RUNTIME", "Bơm đã chạy đủ thời gian tối đa", "Tắt (chống chạy mãi)"],
      ["2", "R1_CRITICAL_DRY", "Đất < 15%", "Bật, bỏ qua luật nắng gắt (vẫn phải nghỉ đủ)"],
      ["3", "R3_REACHED_TARGET", "Đang bơm và đất > ngưỡng + 5", "Tắt (đủ nước)"],
      ["4", "R2_DYNAMIC_KEEP", "Đang bơm, chưa đủ", "Giữ bật"],
      ["5", "R5_MIN_GAP", "Đất < ngưỡng nhưng mới tắt chưa lâu", "Chưa bật"],
      ["6", "R6_AVOID_NOON_SUN", "Đất < ngưỡng nhưng nắng gắt (>80000 lux)", "Chưa bật"],
      ["7", "R2_DYNAMIC_ON", "Đất < ngưỡng, qua R5 và R6", "Bật"],
      ["8", "R0_IDLE", "Còn lại (đất ≥ ngưỡng)", "Tắt, không làm gì"]], size=13, row_h=0.5)
label(s, 0.4, 5.75, 11.5, "Xét từ trên xuống, luật nào đúng trước thì dùng. Bật khi đất < ngưỡng, tắt khi > ngưỡng + 5 (vùng trễ, tránh bật tắt dồn dập).", size=13, align=PP_ALIGN.LEFT)
label(s, 0.4, 6.15, 11.5, "Chạy tối đa 10 phút, nghỉ tối thiểu 15 phút.", size=13, align=PP_ALIGN.LEFT, color="555555")



# ---------------- 10. Luồng đầu–cuối ----------------
EVID = [("wokwi_circuit.png", "Mạch ESP32"), ("wokwi_serial.png", "Firmware: Serial"),
        ("hivemq_client.png", "Broker MQTT"), ("db_rows.png", "CSDL SQLite"), ("dashboard_wokwi.png", "Dashboard")]
missing = [f for f, _ in EVID if not os.path.exists(os.path.join(SHOTS, f))]
HAVE_ALL = not missing
s = new_slide("Tiến độ: luồng dữ liệu đầu–cuối")
if HAVE_ALL:
    cw, gp = 1.95, 0.32
    for i, (fn, cap) in enumerate(EVID):
        x = 0.5 + i * (cw + gp)
        picture(s, os.path.join(SHOTS, fn), x, 1.4, cw, 1.6)
        label(s, x - 0.1, 3.1, cw + 0.2, cap, size=14, bold=True)
        if i < 4: arrow(s, x + cw + 0.01, 2.05, 0.3)
    bullets(s, ["Cảm biến → ESP32 → MQTT → backend → SQLite → dashboard",
                "Đang làm: dữ liệu đã chạy qua cả chuỗi"], y=3.9, size=20)
else:
    bullets(s, ["Luồng: ESP32 → MQTT → backend → SQLite → dashboard"], y=1.5, size=20)
    print("Thiếu ảnh cho slide luồng đầu–cuối:", ", ".join(missing))

# ---------------- 11. Mạch ESP32 ----------------
if HAVE_ALL:
    s = new_slide("Mạch ESP32 và firmware")
    picture(s, os.path.join(SHOTS, "wokwi_circuit.png"), 0.5, 1.1, 5.5, 3.6)
    picture(s, os.path.join(SHOTS, "wokwi_serial.png"), 6.2, 1.1, 5.1, 3.6)
    bullets(s, ["ESP32, DHT22 (GPIO15), độ ẩm đất (ADC GPIO34), ánh sáng (ADC GPIO35), bơm (GPIO32)",
                "Serial: giá trị ADC, bản tin JSON, kết quả gửi MQTT"], y=4.95, size=18, space=6)

# ---------------- 12. Dashboard ----------------
if HAVE_ALL:
    s = new_slide("Dashboard web")
    picture(s, os.path.join(SHOTS, "dashboard_wokwi.png"), 0.5, 1.05, 10.8, 4.75)
    label(s, 0.5, 5.9, 10.8, "Dữ liệu từ ESP32", size=14, color="666666")

# ---------------- 13. Hiện trạng ----------------
s = new_slide("Hiện trạng")
table(s, 0.4, 1.05, [3.1, 1.5, 6.8], [["Hạng mục", "Tình trạng", "Chi tiết"],
      ["Thuật toán ngưỡng động, 6 luật", "Xong", "7 test Python; bản C++ trên ESP32 khớp Python trên 30.000 ca ngẫu nhiên"],
      ["Firmware ESP32", "Đang chạy", "Đọc 4 thông số, quyết định bơm, gửi MQTT mỗi 5 s, Last Will, bộ đệm 80 mẫu"],
      ["Backend", "Xong", "MQTT → SQLite, REST API, JWT; 9 mục kiểm tra tự động đầu–cuối"],
      ["Dashboard web", "Xong", "4 số đo, 2 biểu đồ, nhật ký theo luật, cảnh báo mất tín hiệu, đăng nhập"],
      ["Lệnh từ web xuống ESP32", "Xong", "Web → backend → topic cmd → ESP32 đổi chế độ và bơm sau khoảng 2 giây (đo bằng mã kiểm tra)"],
      ["TLS (MQTT cổng 8883)", "Chưa làm", "Đang dùng broker công cộng, chưa mã hóa"],
      ["Deep Sleep, bộ đệm flash", "Chưa làm", "Firmware chạy liên tục, bộ đệm nằm trong RAM"],
      ["Phần cứng thật", "Chưa làm", "Chưa lắp mạch, chưa đo dòng tiêu thụ và tuổi pin"],
      ["Ứng dụng điện thoại", "Chưa làm", "Chưa có mã nguồn"]], size=13, row_h=0.5)

# ---------------- 13b. Khó khăn ----------------
s = new_slide("Khó khăn và hướng xử lý")
table(s, 0.4, 1.05, [5.5, 5.9], [["Khó khăn", "Hướng xử lý"],
      ["Deep Sleep không nhận được lệnh, mâu thuẫn với yêu cầu lệnh thủ công ≤ 5 giây", "Tách nút cảm biến (chạy pin, ngủ) và nút bơm (cắm điện, luôn bật)"],
      ["Bộ đệm nằm trong RAM, mất khi ngủ hoặc mất điện", "Lưu vào flash hoặc RTC memory"],
      ["PubSubClient chỉ gửi QoS 0, tin có thể rơi khi mất mạng", "Bộ đệm gửi bù theo timestamp gốc; đổi thư viện nếu cần QoS 1"],
      ["Broker công cộng: không mã hóa, ai biết topic cũng đọc được", "Chuyển sang Mosquitto riêng, TLS cổng 8883"],
      ["Hệ số ngưỡng tưới do nhóm chọn, chưa kiểm với đất và cây thật", "Đo thực tế khi có phần cứng rồi chỉnh hệ số"],
      ["Chưa đo dòng tiêu thụ, tuổi pin chỉ là ước tính", "Đo bằng phần cứng thật, tính lại chu kỳ ngủ"]], size=14, row_h=0.72)

# ---------------- 14. Phân công ----------------
s = new_slide("Phân công và kế hoạch")
table(s, 0.6, 1.2, [3.8, 1.6, 5.2], [["Thành viên", "MSSV", "Nhiệm vụ"],
      ["Nguyễn Đình Đăng Dương", "20230022", "Backend, CSDL, JWT"],
      ["Hoàng Minh Khôi", "20230042", "Firmware ESP32, thuật toán"],
      ["Nguyễn Thanh Tú", "20230075", "Web dashboard, cảnh báo"],
      ["Nguyễn Ngọc Toàn", "20230073", "Broker/TLS, chi phí, báo cáo"]], size=17, row_h=0.5)
bullets(s, [("h", "Repository"), REPO_URL, ("h", "Tiếp theo"), "Chạy thử lệnh từ web xuống ESP32; bật TLS; Deep Sleep và đệm flash"],
        y=3.9, size=18, space=5)

# ---------------- cảm ơn ----------------
for sh in keep_thanks.shapes:
    if sh.has_text_frame and "THANK" in sh.text_frame.text:
        sh.text_frame.paragraphs[0].runs[0].text = "CẢM ƠN THẦY VÀ CÁC BẠN"
        for r in sh.text_frame.paragraphs[0].runs[1:]: r.text = ""
        sh.left, sh.width = Inches(0.4), Inches(11.5)
        for p in sh.text_frame.paragraphs: p.alignment = PP_ALIGN.CENTER

# ---------------- sắp xếp, xóa slide mẫu thừa ----------------
lst = prs.slides._sldIdLst
ids = list(lst)
id_of = {sl.slide_id: el for sl, el in zip(prs.slides, ids)}
final_slides = [keep_cover, keep_title] + [sl for sl in prs.slides if sl not in orig] + [keep_thanks]
final_ids = [sl.slide_id for sl in final_slides]
keep_ids = set(final_ids)
for el in ids:
    if int(el.get("id")) not in keep_ids:
        prs.part.drop_rel(el.rId); lst.remove(el)
order = [id_of[i] for i in final_ids]
for el in list(lst): lst.remove(el)
for el in order: lst.append(el)
prs.save(OUT)
print("Đã lưu", OUT, "-", len(final_slides), "slide")
