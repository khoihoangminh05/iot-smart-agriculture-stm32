"""Dựng slide BÁO CÁO CUỐI KỲ từ mẫu HUST. Chạy: python make_figures.py rồi python build_final.py (python-pptx, Pillow).
Hình: docs/figures/ (make_figures.py), ảnh chụp: docs/screenshots/. Ảnh mạch thật (tùy chọn): docs/screenshots/mach_that.jpg."""
import copy, os, sys
sys.stdout.reconfigure(encoding="utf-8")
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt
from pptx.oxml.ns import qn

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "template", "hust_template.pptx")
OUT = os.environ.get("OUT_PPTX", os.path.join(HERE, "BaoCaoCuoiKy_NhomSTM32.pptx"))
FIG = os.path.join(HERE, "figures")
SHOTS = os.environ.get("SHOTS_DIR", os.path.join(HERE, "screenshots"))
ASSETS = os.path.join(HERE, "assets")
REPO_URL = "https://github.com/khoihoangminh05/iot-smart-agriculture-stm32"

RED, TEXT, GREY = "C00000", "222222", "F2F2F2"
FONT = "Arial"          # Lato thiếu một số dấu tiếng Việt (ậ, ự, ệ...) nên PowerPoint thay bằng font khác, chữ dày mỏng lệch nhau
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

def callout(slide, pic, text, lab, tgt):
    """Chú thích trên ảnh: lab, tgt là tọa độ tương đối (0-1) trên ảnh pic."""
    X = lambda f: pic.left + int(pic.width * f[0]); Y = lambda f: pic.top + int(pic.height * f[1])
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, X(lab), Y(lab), X(tgt), Y(tgt))
    ln.line.color.rgb = rgb(RED); ln.line.width = Pt(2.25)
    ln.line._get_or_add_ln().append(ln.line._get_or_add_ln().makeelement(qn("a:tailEnd"), {"type": "triangle"}))
    w, h = Inches(0.25 + 0.11 * len(text)), Inches(0.36)
    b = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, X(lab) - w // 2, Y(lab) - h // 2, w, h)
    b.fill.solid(); b.fill.fore_color.rgb = rgb("FFFFFF"); b.line.color.rgb = rgb(RED); b.line.width = Pt(1.5); b.shadow.inherit = False
    tf = b.text_frame; tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER; run(tf.paragraphs[0], text, 13, True, RED)

def asset(name):
    p = os.path.join(ASSETS, name)
    return p if os.path.exists(p) else None



def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text

def fig(name):
    p = os.path.join(FIG, name)
    return p if os.path.exists(p) else None

def shot(name):
    p = os.path.join(SHOTS, name)
    return p if os.path.exists(p) else None

PHOTO = next((shot(n) for n in ("mach_that.jpg", "mach_that.png", "mach_that.jpeg") if shot(n)), None)

# ---------------- bìa ----------------
tbs = [sh for sh in keep_title.shapes if sh.has_text_frame and sh.shape_type == 17]
t_title, t_sub = tbs[0], tbs[1]
t_title.left, t_title.top, t_title.width, t_title.height = Inches(0.42), Inches(2.0), Inches(10.6), Inches(1.5)
tf = t_title.text_frame; tf.clear(); tf.word_wrap = True
run(tf.paragraphs[0], "SMART AGRICULTURE", 48, True, RED)
run(tf.add_paragraph(), "HỆ THỐNG TƯỚI CÂY THÔNG MINH", 32, True, RED)
t_sub.left, t_sub.top, t_sub.width, t_sub.height = Inches(0.42), Inches(3.65), Inches(10.6), Inches(2.7)
tf = t_sub.text_frame; tf.clear(); tf.word_wrap = True
for i, (t, sz, b, c) in enumerate([("Báo cáo cuối kỳ – Ngưỡng tưới động và tự động hóa tại biên", 22, False, RED),
                                    ("Nhóm STM32 – IT4735 IoT và ứng dụng", 18, True, TEXT),
                                    ("Nguyễn Đình Đăng Dương (20230022) · Hoàng Minh Khôi (20230042)", 16, False, TEXT),
                                    ("Nguyễn Thanh Tú (20230075) · Nguyễn Ngọc Toàn (20230073)", 16, False, TEXT),
                                    ("Giảng viên hướng dẫn: TS. Đặng Tuấn Linh  ·  Hà Nội, 12/2026", 16, True, TEXT)]):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.space_after = Pt(6); run(p, t, sz, b, c)

# ---------------- nội dung ----------------
s = new_slide("Nội dung")
bullets(s, ["Bài toán và yêu cầu", "Thiết kế: kiến trúc 4 lớp, phần cứng, firmware, thuật toán ngưỡng động",
            "Thiết kế: MQTT, backend, ứng dụng web và điện thoại", "Bảo mật hệ thống", "Thực nghiệm trên mạch thật (T1–T5), video demo",
            "Deep Sleep và ước tính năng lượng", "Đánh giá, hạn chế, hướng phát triển"], size=22, space=10)

s = new_slide("Bài toán")
bullets(s, [("h", "Người dùng"), "Hộ trồng rau, vườn nhà, nhà màng nhỏ",
            ("h", "Vấn đề"), "Tưới theo giờ hoặc ngưỡng cố định: trời nóng thì thiếu, trời mát thì thừa nước",
            "Phải có người ở vườn; nông thôn hay mất mạng",
            ("h", "Hướng giải quyết"), "Ngưỡng tưới thay đổi theo nhiệt độ và độ ẩm không khí",
            "ESP32 tự quyết định tại chỗ, mất mạng vẫn tưới",
            "Theo dõi, điều khiển qua web và điện thoại"], size=20, space=6)

s = new_slide("Yêu cầu chức năng và kết quả")
table(s, 0.4, 1.1, [0.9, 6.3, 1.4, 2.8], [["Mã", "Yêu cầu", "Kết quả", "Bằng chứng"],
      ["FR1", "Giám sát nhiệt độ, độ ẩm không khí, độ ẩm đất, ánh sáng", "Đạt", "Dashboard, mạch thật"],
      ["FR2", "Ngưỡng tưới động theo nhiệt độ, độ ẩm không khí", "Đạt", "Test 30.000 ca C++ = Python"],
      ["FR3", "Tự động tại biên, mất mạng vẫn tưới", "Đạt", "T1, T5"],
      ["FR4", "Điều khiển từ xa: Tự động/Thủ công, bật/tắt bơm", "Đạt", "T2"],
      ["FR5", "Lưu lịch sử, nhật ký bơm kèm luật kích hoạt", "Đạt", "Bảng events, dashboard"],
      ["FR6", "Cảnh báo đất khô, nhiệt độ cao, mất tín hiệu, lỗi cảm biến", "Đạt", "T3, T4"]], size=15, row_h=0.6)

s = new_slide("Yêu cầu phi chức năng và kết quả")
table(s, 0.4, 1.1, [0.9, 3.4, 2.4, 1.6, 3.1], [["Mã", "Yêu cầu", "Chỉ tiêu", "Kết quả", "Ghi chú"],
      ["NFR1", "Chu kỳ gửi dữ liệu", "5 phút", "Có cấu hình", "Demo dùng 6 s"],
      ["NFR2", "Độ trễ lệnh thủ công", "≤ 5 s", "Đạt", "≈ 0,3 s (đo trên app)"],
      ["NFR3", "Đệm khi mất mạng", "≥ 60 phút", "Một phần", "Đã thử 3,5 phút; 80 bản ghi"],
      ["NFR4", "Tiết kiệm năng lượng", "Pin ≥ 6 tháng", "Một phần", "Deep Sleep chạy; ước tính ~2,8 tháng"],
      ["NFR5", "Chạy ngoài trời", "IP65, 50 °C", "Chưa làm", "Chạy trong nhà"],
      ["NFR6", "Bảo mật", "TLS, JWT", "Đạt", "MQTT TLS 8883 + tài khoản + ACL; JWT"]], size=14, row_h=0.62)

# ---------------- kiến trúc ----------------
s = new_slide("Kiến trúc hệ thống 4 lớp")
layers = [("1. Thiết bị", ["ESP32 + 3 cảm biến", "+ rơ-le, bơm"], "esp32.png"),
          ("2. Gateway", ["Wi-Fi / hotspot 4G", "+ Mosquitto (TLS)"], "router.png"),
          ("3. Server", ["FastAPI + SQLite", "(laptop, Docker)"], "server.png"),
          ("4. Ứng dụng", ["Dashboard web", "App điện thoại (PWA)"], "web.png")]
top = 2.3
duties = ["Đọc cảm biến mỗi 2 s, tự quyết định bơm, gửi số đo",
          "Đưa ESP32 ra Internet; broker chuyển tin theo topic",
          "Nghe broker, lưu CSDL, cấp API, kiểm tra JWT, gửi lệnh",
          "Số đo, biểu đồ, nhật ký; đổi chế độ, bật/tắt bơm"]
for i, (nm, it, img) in enumerate(layers):
    x = 0.4 + i * 3.0
    if asset(img): picture(s, asset(img), x, 1.05, 2.0, 1.2, border=False)
    box(s, x, top, 2.0, 1.25, [(nm, True)] + [(t, False) for t in it], size=16)
    tf = textbox(s, x - 0.05, top + 1.4, 2.2, 1.6).text_frame
    run(tf.paragraphs[0], duties[i], 13)
    if i < 3: arrow(s, x + 2.0 + 0.3, top + 0.48, 0.4)
for i, (l1, l2) in enumerate([("MQTT TLS", ":8883"), ("MQTT TLS", "subscribe"), ("HTTPS", "REST + JWT")]):
    tf = textbox(s, 0.4 + i * 3.0 + 1.95, top + 0.8, 1.1, 0.5).text_frame
    for j, t in enumerate((l1, l2)):              # 2 đoạn căn giữa riêng, không dùng xuống dòng trong một đoạn
        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph(); p.alignment = PP_ALIGN.CENTER; run(p, t, 11, True, RED)
label(s, 0.4, 5.6, 11.4, "Lệnh đi ngược lại: app → backend → topic cmd → ESP32. App ngoài mạng nhà đi qua Cloudflare Tunnel (HTTPS).", size=14, align=PP_ALIGN.LEFT, color="555555")

s = new_slide("Phần cứng: sơ đồ đấu dây")
if fig("sd_dau_day.png"): picture(s, fig("sd_dau_day.png"), 0.4, 1.0, 7.4, 3.2)
if fig("sd_mach_bom.png"): picture(s, fig("sd_mach_bom.png"), 0.4, 4.3, 7.4, 2.35)
bullets(s, ["ESP32 DevKit (CH340)", "DHT22 – GPIO15", "Đất điện dung – GPIO34 (ADC), 100k kéo xuống GND để phát hiện đứt dây",
            "BH1750 – I2C (21, 22)", "Rơ-le – GPIO32, bơm dùng nguồn sạc riêng", "Điốt 1N4007 + tụ 100 µF ở đầu bơm"],
        x=8.0, y=1.0, w=3.45, size=14, space=4)

s = new_slide("Linh kiện và chi phí (1 nút, mạch thử)")
table(s, 0.4, 1.05, [2.6, 0.7, 5.8, 1.6], [["Linh kiện", "SL", "Vai trò", "Giá (VNĐ)"],
      ["ESP32 DevKit 30 chân (CH340)", "1", "Đọc cảm biến, quyết định bơm, Wi-Fi/MQTT", "120–150k"],
      ["DHT22", "1", "Nhiệt độ, độ ẩm không khí (tính ngưỡng)", "70–110k"],
      ["Cảm biến đất điện dung V1.2", "1", "Độ ẩm đất (ADC)", "30–40k"],
      ["BH1750", "1", "Ánh sáng (I2C), hoãn tưới khi nắng gắt", "30–40k"],
      ["Rơ-le 1 kênh 5V", "1", "Đóng/ngắt nguồn bơm", "15–25k"],
      ["Bơm mini USB + ống", "1", "Bơm nước, ~20–30 ml/s", "30–60k"],
      ["Điốt 1N4007, tụ 100 µF, điện trở 100k", "1 bộ", "Bảo vệ khi bơm ngắt, phát hiện đứt dây đất", "5k"],
      ["Breadboard, dây, sạc USB", "1 bộ", "Lắp mạch, nguồn bơm riêng", "50–80k"],
      ["Tổng", "", "", "≈ 350–510k"]], size=13, row_h=0.47)
for c in s.shapes[-1].table.rows[9].cells:                # dòng Tổng in đậm
    for rr in c.text_frame.paragraphs[0].runs: rr.font.bold = True
label(s, 0.4, 5.9, 11.4, "Giá tham khảo thị trường. Chưa mua pin 18650 và hộp IP65 (thêm khoảng 160–250k).", size=13, align=PP_ALIGN.LEFT, color="666666")

s = new_slide("Mạch thật")
if PHOTO:
    pic = picture(s, PHOTO, 0.4, 1.0, 7.0, 5.0)
    for t, lab, tgt in [("ESP32", (0.14, 0.12), (0.45, 0.27)), ("Rơ-le", (0.76, 0.07), (0.61, 0.17)),
                        ("DHT22", (0.86, 0.22), (0.70, 0.33)), ("BH1750", (0.86, 0.45), (0.63, 0.30)),
                        ("Cảm biến đất", (0.74, 0.64), (0.49, 0.74))]:
        callout(s, pic, t, lab, tgt)
    bullets(s, ["Bể nước dưới sàn, chậu cây trên bàn", "Ống ra đặt đối diện cảm biến đất",
                "Rơ-le, ESP32 để xa nước", "Cấp nguồn USB"], x=7.7, y=1.2, w=4.2, size=16)
else:
    bullets(s, ["(Chèn ảnh mạch thật: docs/screenshots/mach_that.jpg)", "Bể nước dưới sàn, chậu cây trên bàn",
                "Ống ra đặt đối diện cảm biến đất", "Cấp nguồn USB"], size=18)
table(s, 7.7 if PHOTO else 0.6, 4.0, [2.2, 2.0] if PHOTO else [3, 3], [["Hiệu chuẩn đất", "soil_raw"],
      ["Khô (không khí)", "2257"], ["Ướt (cốc nước)", "816"], ["Đứt dây", "< 300"]], size=13, row_h=0.4)

# ---------------- firmware ----------------
s = new_slide("Firmware ESP32")
if fig("sd_luu_do.png"): picture(s, fig("sd_luu_do.png"), 0.3, 1.0, 6.2, 3.1)
bullets(s, [("h", "Điều khiển không phụ thuộc mạng"), "Vòng 2 s: đọc cảm biến → ngưỡng → luật → rơ-le",
            "Hẹn giờ riêng cắt bơm đúng hạn, kể cả khi mạng treo",
            ("h", "Mạng"), "MQTT qua TLS 8883 + tài khoản riêng: telemetry, event, status (Last Will), cmd",
            "Mất mạng: đệm vòng 80 bản ghi, gửi bù kèm thời điểm đo",
            "Nối lại: gửi lại 3 bản ghi cuối, backend bỏ bản trùng",
            ("h", "An toàn"), "Lỗi DHT22 quá 30 s hoặc đứt dây đất: khóa bơm",
            "Thủ công mà mất kết nối 60 s: tự về Tự động"], x=6.6, y=1.0, w=5.3, size=14, space=3)
label(s, 0.3, 4.3, 6.2, "Demo: bơm tối đa 2 s, nghỉ 60 s, gửi mỗi ~6 s.\nThật: tối đa 10 phút, nghỉ 15 phút, gửi mỗi 5 phút.", size=13, align=PP_ALIGN.LEFT, color="555555")

s = new_slide("Thuật toán (1): ngưỡng tưới động")
bullets(s, [("h", "Ngưỡng = độ ẩm đất (%) mà dưới đó thì tưới"), "Gốc 35%, cộng/trừ theo thời tiết",
            ("h", "Điều chỉnh"), "Nóng (>30°C): + (T−30)×0.8, tối đa +8", "Không khí khô (<50%): + (50−H)×0.15, tối đa +5",
            "Mát (<20°C): − (20−T)×0.4, tối đa −4", "Ẩm cao (>80%): − (H−80)×0.25, tối đa −5",
            "Giới hạn: 25% – 60%"], x=0.5, w=6.2, size=16, space=4)
bullets(s, [("h", "Ví dụ: T = 36°C, H = 40%"), "Nóng: +4.8; khô: +1.5", "Ngưỡng = 35 + 4.8 + 1.5 = 41.3%",
            ("h", "Kiểm thử"), "Bản C++ (ESP32) và Python cho cùng kết quả trên 30.000 ca ngẫu nhiên",
            "Hệ số do nhóm chọn, chưa chỉnh theo loại cây"], x=6.9, w=4.5, size=16, space=4)

s = new_slide("Thuật toán (2): luật quyết định bơm")
table(s, 0.4, 1.05, [0.7, 2.7, 5.0, 3.0], [["#", "Luật", "Điều kiện", "Kết quả"],
      ["0", "S_SENSOR_FAULT", "Lỗi DHT22 > 30 s hoặc đứt dây đất", "Khóa bơm"],
      ["1", "R4_MAX_RUNTIME", "Bơm đã chạy đủ thời gian tối đa", "Tắt"],
      ["2", "R1_CRITICAL_DRY", "Đất < 15%", "Bật (vẫn phải nghỉ đủ)"],
      ["3", "R3_REACHED_TARGET", "Đang bơm và đất > ngưỡng + 5", "Tắt"],
      ["4", "R2_DYNAMIC_KEEP", "Đang bơm, chưa đủ", "Giữ"],
      ["5", "R5_MIN_GAP", "Đất < ngưỡng nhưng mới tắt chưa lâu", "Chờ"],
      ["6", "R6_AVOID_NOON_SUN", "Đất < ngưỡng nhưng nắng gắt (> 80.000 lux)", "Chờ"],
      ["7", "R2_DYNAMIC_ON", "Đất < ngưỡng, qua R5 và R6", "Bật"],
      ["8", "R0_IDLE", "Còn lại", "Tắt"]], size=13, row_h=0.47)
label(s, 0.4, 5.85, 11.5, "Xét từ trên xuống. Vùng trễ 5% tránh bật/tắt dồn dập. Mỗi lần bật/tắt ghi kèm tên luật vào nhật ký.", size=13, align=PP_ALIGN.LEFT)

# ---------------- backend, app ----------------
s = new_slide("MQTT và backend")
table(s, 0.4, 1.05, [1.7, 1.6, 2.0, 6.1], [["Topic", "Bên gửi", "QoS", "Nội dung"],
      ["telemetry", "ESP32", "0", "ts, temp, hum, soil, lux, pump, mode, rule, thr"],
      ["event", "ESP32", "0", "mỗi lần bơm bật/tắt, kèm luật"],
      ["status", "ESP32 / broker", "1, retained", "online true/false (Last Will)"],
      ["cmd", "Backend", "1", "mode, pump, ts (ESP32 bỏ lệnh cũ > 60 s)"]], size=14, row_h=0.5)
table(s, 0.4, 3.85, [3.2, 8.2], [["API (FastAPI)", "Chức năng"],
      ["POST /api/login", "Đăng nhập, trả JWT; sai 5 lần trong 60 s thì khóa 60 s"],
      ["GET /api/latest, /readings, /events", "Số đo mới nhất, lịch sử theo khoảng, nhật ký bơm (cần JWT khi chạy công khai)"],
      ["GET /api/alerts", "Cảnh báo: đất khô, nhiệt độ cao, mất tín hiệu, lỗi cảm biến (S_SENSOR_FAULT)"],
      ["POST /api/cmd (cần JWT)", "Gửi lệnh xuống topic cmd"]], size=13, row_h=0.45)
label(s, 0.4, 6.2, 11.4, "Broker: Mosquitto riêng (Docker), TLS 8883, gốc topic stm32nhom02/agri. CSDL SQLite: readings (khóa thiết bị + thời gian), events, status.", size=12, align=PP_ALIGN.LEFT, color="555555")

s = new_slide("Ứng dụng: web và điện thoại")
if shot("dashboard_final.png"): picture(s, shot("dashboard_final.png"), 0.3, 1.0, 7.3, 5.3)
if shot("app_iphone.png"): picture(s, shot("app_iphone.png"), 7.8, 1.0, 2.0, 4.3)
if shot("app_iphone_2.png"): picture(s, shot("app_iphone_2.png"), 9.9, 1.0, 2.0, 4.3)
label(s, 7.7, 5.4, 4.3, "App điện thoại = web cài lên màn hình chính (PWA), qua Cloudflare Tunnel", size=12, color="555555")

# ---------------- bảo mật ----------------
s = new_slide("Bảo mật hệ thống")
table(s, 0.4, 1.0, [1.7, 5.9, 3.8], [["Lớp", "Đã làm", "Còn lại / rủi ro"],
      ["Thiết bị", "Wi-Fi, mật khẩu MQTT trong file không lên Git\nBỏ lệnh cũ hơn 60 s; hẹn giờ phần cứng cắt bơm",
       "Chưa mã hóa flash: cầm được board thì đọc được"],
      ["MQTT", "Mosquitto riêng, chỉ mở TLS 8883; ESP32 kiểm tra chứng chỉ bằng CA của nhóm\nMỗi thiết bị một tài khoản; ACL: chỉ gửi dữ liệu của mình, chỉ nhận lệnh của mình, không gửi được lệnh",
       "Broker chạy trên laptop: ESP32 phải cùng mạng\nCA tự ký"],
      ["Backend, API", "Gửi lệnh cần JWT (HS256, hạn 12 giờ); chạy công khai thì xem dữ liệu cũng cần JWT\nMật khẩu băm PBKDF2-SHA256; sai 5 lần / 60 s thì khóa 60 s",
       "Chưa thu hồi được token trước hạn\nMột tài khoản quản trị"],
      ["Truy cập ngoài", "Cloudflare Tunnel: HTTPS, không mở cổng router", "Ai có link vẫn thấy trang đăng nhập"]], size=12, row_h=0.9)
label(s, 0.4, 5.65, 11.4, "Đã thử trên broker: không tài khoản, sai mật khẩu, không có CA, kết nối không mã hóa đều bị từ chối; "
      "thiết bị giả gửi dữ liệu thay thiết bị khác hoặc tự gửi lệnh đều bị chặn.", size=13, align=PP_ALIGN.LEFT, color="C00000")

# ---------------- thực nghiệm ----------------
s = new_slide("Kịch bản thực nghiệm trên mạch thật")
table(s, 0.4, 1.1, [0.8, 3.2, 4.6, 2.8], [["#", "Bài thử", "Cách làm", "Cần thấy"],
      ["T1", "Tưới tự động", "Rút cảm biến khỏi đất, lau khô", "Bơm 2 s, nghỉ 60 s, lặp lại"],
      ["T2", "Điều khiển từ xa", "Thủ công → Bật/Tắt bơm trên điện thoại", "Rơ-le đổi, app xác nhận"],
      ["T3", "Đứt dây cảm biến đất", "Rút dây AOUT", "S_SENSOR_FAULT, khóa bơm"],
      ["T4", "Hỏng DHT22", "Rút dây DHT22", "Sau 30 s khóa bơm"],
      ["T5", "Mất Wi-Fi", "Tắt hotspot 4G, rút cảm biến đất", "Bơm vẫn chạy, gửi bù khi có mạng"]], size=14, row_h=0.62)
label(s, 0.4, 5.1, 11.4, "Ngày 24/12/2026, ESP32 nối hotspot 4G. Số liệu lấy từ log Serial và CSDL backend.", size=14, align=PP_ALIGN.LEFT, color="555555")

VIDEO = os.path.join(HERE, "video", "demo_mach_that.mp4")
if os.path.exists(VIDEO):
    s = new_slide("Video demo trên mạch thật")
    vw = 7.6; vh = vw * 9 / 16
    picture(s, os.path.join(HERE, "video", "poster.png"), 0.4, 1.0, vw, vh)   # video để file riêng, không nhúng vào slide
    table(s, 8.2, 1.0, [0.8, 2.9], [["Phút", "Nội dung"],
          ["0:00", "Mạch và app trên điện thoại"],
          ["0:35", "Bật bơm từ điện thoại"],
          ["0:56", "Rút dây cảm biến đất: app báo Lỗi, khóa bơm"],
          ["1:38", "Tắt hotspot, rút cảm biến đất: bơm tự bật"],
          ["1:59", "Bật lại hotspot, dữ liệu về lại app"],
          ["2:06", "Biểu đồ lịch sử, nhật ký bơm"]], size=13, row_h=0.6)
    label(s, 0.4, 5.45, 11.4, "Quay ngày 27/12/2026 với broker riêng TLS, hotspot 4G. Video 2 phút 45 giây: docs/video/demo_mach_that.mp4 (mở riêng).",
          size=13, align=PP_ALIGN.LEFT, color="555555")

s = new_slide("T1 – Tưới tự động")
if fig("t1_tuoi_tu_dong.png"): picture(s, fig("t1_tuoi_tu_dong.png"), 0.4, 1.0, 11.2, 4.4)
bullets(s, ["Đất về 0–12% → R1 bật bơm, đúng 2 s thì R4 tắt", "Nghỉ đúng 60 s (R5) rồi mới bơm lần 2",
            "Cắm cảm biến lại vào đất 68% → R0_IDLE"], y=5.45, size=15, space=2)

s = new_slide("T5 – Mất Wi-Fi")
if fig("t5_mat_wifi.png"): picture(s, fig("t5_mat_wifi.png"), 0.4, 1.0, 7.6, 5.0)
bullets(s, ["Mất mạng 3 phút 32 giây", "Bơm vẫn tự chạy 2 lần, cách nhau 60 s",
            "Đệm tăng tới 37 bản ghi", "Có mạng lại: gửi bù hết, CSDL liên tục 48 bản ghi, không khoảng trống > 8 s",
            "Nhật ký bơm đủ 4 dòng bật/tắt"], x=8.2, y=1.2, w=3.7, size=15, space=6)

s = new_slide("Tổng hợp kết quả")
table(s, 0.4, 1.1, [0.8, 2.8, 5.6, 2.2], [["#", "Bài thử", "Kết quả đo", "Đánh giá"],
      ["T1", "Tưới tự động", "2 lần bơm 2,0 s, nghỉ 60 s", "Đạt"],
      ["T2", "Điều khiển từ xa", "6/6 lệnh tới; app xác nhận ≈ 0,3 s; tự tắt sau 2 s", "Đạt (≤ 5 s)"],
      ["T3", "Đứt dây đất", "Báo lỗi ở lần đọc đầu (≤ 6 s), bơm không chạy", "Đạt"],
      ["T4", "Hỏng DHT22", "Khóa bơm sau đúng 30 s, cắm lại tự hết lỗi", "Đạt"],
      ["T5", "Mất Wi-Fi 3,5 phút", "Bơm vẫn chạy; gửi bù 37 bản ghi, không mất", "Đạt"],
      ["DS", "Deep Sleep (USB)", "Ngủ 15 s: thức trung vị 4,9 s; ngủ 60 s + TLS: thức 2,5–3,2 s", "Chạy được"],
      ["TLS", "Broker riêng TLS + ACL", "ESP32 nối TLS, lệnh tới ngay; 5 kiểu truy cập trái phép bị chặn", "Đạt"]], size=14, row_h=0.56)
label(s, 0.4, 5.75, 11.4, "T1–T5 chạy ngày 24/12 với broker công cộng; 27/12 chuyển sang broker riêng TLS và thử lại kết nối, lệnh. "
      "T3: web cũ hiện đất 100% khi đứt dây, đã sửa hiện \"Lỗi\".", size=13, align=PP_ALIGN.LEFT, color="555555")

s = new_slide("Vấn đề phát hiện khi chạy thật")
table(s, 0.4, 1.1, [5.4, 6.0], [["Hiện tượng", "Cách sửa"],
      ["Vừa rớt Wi-Fi, bản ghi bật bơm bị mất (thư viện báo gửi được nhưng không tới broker)",
       "Nhớ 3 bản ghi cuối, gửi lại khi nối lại; backend bỏ bản trùng"],
      ["Wi-Fi có nhưng không có Internet: lệnh kết nối MQTT treo vài giây, bơm chạy 5 s thay vì 2 s",
       "Thêm hẹn giờ phần cứng (esp_timer) cắt rơ-le đúng hạn, không chờ vòng lặp"],
      ["Deep Sleep: lệnh bấm lúc thiết bị vừa ngủ tới nơi đã gần 60 s tuổi, bị coi là lệnh cũ và bỏ",
       "Nới ngưỡng bỏ lệnh = thời gian ngủ + 30 s; thử lại: lệnh 71 s vẫn chạy"],
      ["Hiệu chuẩn cảm biến đất mới trong cốc nước", "Cần đo lại trong đất thật"]], size=14, row_h=0.8)

# ---------------- deep sleep ----------------
s = new_slide("Deep Sleep")
if fig("deep_sleep_thuc.png"): picture(s, fig("deep_sleep_thuc.png"), 0.4, 1.0, 7.4, 2.8)
bullets(s, [("h", "Cách làm"), "Thức → đo → quyết định → gửi → ngủ (demo 60 s, thật 5 phút)",
            "Đệm, giờ bơm, giờ NTP giữ trong RTC RAM",
            "Giữ chân rơ-le ở mức TẮT khi ngủ",
            "Broker giữ lệnh hộ (phiên bền QoS 1), thức dậy nhận",
            ("h", "Đánh đổi"), "Lệnh trễ tới 1 chu kỳ ngủ",
            "Đang Thủ công hoặc đang bơm thì không ngủ",
            "Demo đã tăng từ 15 s lên 60 s sau khi tính điểm hòa vốn (slide sau)"], x=8.0, y=1.0, w=3.6, size=14, space=3)
bullets(s, ["Thử nghiệm với chu kỳ ngủ 15 s, 29 chu kỳ, cấp USB: thức trung vị 4,9 s, trung bình 6,5 s",
            "Lệnh gửi lúc đang ngủ: nhận ở lần thức sau (≈ 7 s)",
            "27/12, ngủ 60 s, broker TLS: mỗi lần thức chỉ 2,5–3,2 s",
            "Bật/tắt bằng LOW_POWER khi biên dịch; bản demo để tắt"], x=0.4, y=4.0, w=7.4, size=15, space=4)

s = new_slide("Deep Sleep có thật sự tiết kiệm? (ước tính)")
if fig("deep_sleep_nang_luong.png"): picture(s, fig("deep_sleep_nang_luong.png"), 0.3, 1.0, 7.6, 3.2)
bullets(s, ["Mỗi lần thức tốn ≈ 6,5 s × 120 mA để nối lại Wi-Fi + MQTT", "Ngủ dưới ~10–20 s còn tốn hơn luôn thức",
            "Bản thử 15 s gần hòa vốn → đổi demo sang 60 s", "Bản thật 5 phút: ≈ 2,6 mA"], x=8.1, y=1.0, w=3.8, size=14, space=4)
table(s, 0.4, 4.35, [4.6, 1.8, 1.9, 3.1], [["Cấu hình (2 pin 18650 ≈ 5200 mAh)", "Dòng TB", "Tuổi pin", "Ghi chú"],
      ["Luôn thức", "≈ 50 mA", "≈ 4 ngày", "CPU + Wi-Fi"],
      ["Ngủ 5 phút, board DevKit hiện tại", "≈ 18 mA", "≈ 12 ngày", "LDO, LED, cảm biến đất"],
      ["Ngủ 5 phút, mạch tối giản", "≈ 2,6 mA", "≈ 2,8 tháng", "ngắt nguồn cảm biến"],
      ["Ngủ 15 phút, mạch tối giản", "≈ 0,9 mA", "≈ 8 tháng", "đạt 6 tháng, trái NFR1"]], size=12, row_h=0.36)
label(s, 0.4, 6.2, 11.4, "Thời gian thức đo trên mạch; dòng lấy theo datasheet. Chưa có pin và đồng hồ đo dòng.", size=12, align=PP_ALIGN.LEFT, color="666666")

# ---------------- kết ----------------
s = new_slide("Hạn chế và hướng phát triển")
bullets(s, [("h", "Hạn chế"), "Broker riêng chạy trên laptop, ESP32 phải cùng mạng; CA tự ký",
            "Đệm trong RAM/RTC, mất khi mất điện; chưa thử đủ 60 phút",
            "Chưa có pin, hộp chống nước; chưa chạy ngoài trời",
            "Hệ số ngưỡng chưa chỉnh theo loại cây, đất thật",
            ("h", "Hướng phát triển"), "Đưa broker lên máy chủ có tên miền, chứng chỉ thật; đệm vào flash",
            "Tách nút cảm biến chạy pin và nút bơm", "Thêm dự báo thời tiết để hoãn tưới khi sắp mưa",
            "Chạy dài ngày để đo lượng nước tiết kiệm"], size=18, space=5)

s = new_slide("Phân công")
table(s, 0.6, 1.2, [3.8, 1.6, 5.2], [["Thành viên", "MSSV", "Nhiệm vụ"],
      ["Nguyễn Đình Đăng Dương", "20230022", "Backend, CSDL, JWT"],
      ["Hoàng Minh Khôi", "20230042", "Firmware ESP32, thuật toán, phần cứng"],
      ["Nguyễn Thanh Tú", "20230075", "Web dashboard, cảnh báo"],
      ["Nguyễn Ngọc Toàn", "20230073", "Broker, chi phí, báo cáo"]], size=17, row_h=0.5)
bullets(s, [("h", "Mã nguồn"), REPO_URL], y=4.1, size=18, space=5)

# ---------------- cảm ơn ----------------
for sh in keep_thanks.shapes:
    if sh.has_text_frame and "THANK" in sh.text_frame.text:
        sh.text_frame.paragraphs[0].runs[0].text = "CẢM ƠN THẦY VÀ CÁC BẠN"
        for r in sh.text_frame.paragraphs[0].runs[1:]: r.text = ""
        sh.text_frame.paragraphs[0].runs[0].font.name = FONT
        sh.left, sh.width = Inches(0.4), Inches(11.5)
        for p in sh.text_frame.paragraphs: p.alignment = PP_ALIGN.CENTER

# ---------------- ghi chú thuyết trình (docs/slide_notes.py) ----------------
from slide_notes import NOTES
def slide_title(sl):
    return sl.shapes.title.text_frame.text.strip() if sl.shapes.title is not None and sl not in (keep_title, keep_thanks) else None
md = ["# Ghi chú thuyết trình – Nhóm STM32", "", "Sinh tự động từ docs/slide_notes.py (cũng nằm trong phần Notes của từng slide).", ""]
deck = [keep_title] + [sl for sl in prs.slides if sl not in orig] + [keep_thanks]
missing = []
for i, sl in enumerate(deck, 1):
    key = "__cover__" if sl is keep_title else "__thanks__" if sl is keep_thanks else slide_title(sl)
    if key not in NOTES: missing.append(key); continue
    notes(sl, NOTES[key])
    md += [f"## Slide {i}: " + {"__cover__": "Bìa", "__thanks__": "Cảm ơn"}.get(key, key), "", NOTES[key], ""]
if missing: print("Slide chưa có ghi chú:", missing)
open(os.path.join(HERE, "GHI_CHU_THUYET_TRINH.md"), "w", encoding="utf-8").write("\n".join(md))

lst = prs.slides._sldIdLst
ids = list(lst)
id_of = {sl.slide_id: el for sl, el in zip(prs.slides, ids)}
final_slides = [keep_title] + [sl for sl in prs.slides if sl not in orig] + [keep_thanks]   # bỏ slide 0 của mẫu (chỉ có nền trắng)
final_ids = [sl.slide_id for sl in final_slides]
keep_ids = set(final_ids)
for el in ids:
    if int(el.get("id")) not in keep_ids:
        prs.part.drop_rel(el.rId); lst.remove(el)
order = [id_of[i] for i in final_ids]
for el in list(lst): lst.remove(el)
for el in order: lst.append(el)
prs.save(OUT)
print("Đã lưu", OUT, "-", len(final_slides), "slide", "(có ảnh mạch thật)" if PHOTO else "(chưa có ảnh mạch thật)")
