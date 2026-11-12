"""Dựng bộ slide Checkpoint 1 từ mẫu HUST. Chạy: python build_slides.py  (cần python-pptx).
Ảnh chụp đặt ở docs/screenshots/ (dashboard.png, events.png); có ảnh thì tự chèn, chưa có thì hiện khung nhắc.
Sửa link repo ở REPO_URL rồi chạy lại."""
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
OUT = os.path.join(HERE, "Checkpoint1_NhomSTM32.pptx")
SHOTS = os.path.join(HERE, "screenshots")
REPO_URL = "https://github.com/khoihoangminh05/iot-smart-agriculture-stm32"

RED, DEEP, ORANGE = "C00000", "8E0B13", "F28C28"
TINT, GREY, TEXT, GREEN, WHITE = "FBE9E7", "F3F3F3", "262626", "2E7D32", "FFFFFF"
FONT = "Lato"
rgb = lambda h: RGBColor.from_string(h)

prs = Presentation(TEMPLATE)
orig = list(prs.slides)
keep_cover, keep_title, keep_thanks = orig[0], orig[2], orig[14]
LAYOUT = {l.name: l for l in prs.slide_layouts}
LAYOUT["Red"] = orig[13].slide_layout


# ---------------- helpers ----------------
def add_run(p, text, size=14, bold=False, color=TEXT, italic=False):
    r = p.add_run(); r.text = text
    f = r.font; f.size = Pt(size); f.bold = bold; f.italic = italic; f.name = FONT; f.color.rgb = rgb(color)
    return r

def box(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06, name=None, lw=1.0):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE: s.adjustments[0] = radius
    if fill: s.fill.solid(); s.fill.fore_color.rgb = rgb(fill)
    else: s.fill.background()
    if line: s.line.color.rgb = rgb(line); s.line.width = Pt(lw)
    else: s.line.fill.background()
    s.shadow.inherit = False
    if name: s.name = name
    tf = s.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.12); tf.margin_top = tf.margin_bottom = Inches(0.06)
    tf.vertical_anchor = MSO_ANCHOR.TOP
    return s

def text(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, name=None, margin=0.0, space=4):
    """paras: list of list-of-(text,size,bold,color) runs, or a single tuple per paragraph."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name: tb.name = name
    fill_tf(tb.text_frame, paras, anchor, align, margin, space)
    return tb

def fill_tf(tf, paras, anchor=MSO_ANCHOR.TOP, align=PP_ALIGN.LEFT, margin=None, space=4):
    tf.word_wrap = True; tf.vertical_anchor = anchor
    if margin is not None:
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = Inches(margin)
    first = True
    for para in paras:
        p = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        p.alignment = align; p.space_after = Pt(space)
        runs = [para] if isinstance(para, tuple) else para
        for r in runs:
            t, size, bold, color = (list(r) + [14, False, TEXT])[:4] if len(r) < 4 else r
            add_run(p, t, size, bold, color)

def pill(slide, x, y, w, h, label, fill=RED, color=WHITE, size=12):
    s = box(slide, x, y, w, h, fill=fill, radius=0.5)
    fill_tf(s.text_frame, [(label, size, True, color)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER, 0.02)
    return s

def arrow(slide, x, y, w=0.4, h=0.34, color=ORANGE):
    a = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    a.fill.solid(); a.fill.fore_color.rgb = rgb(color); a.line.fill.background(); a.shadow.inherit = False
    return a

def set_title(slide, title, color=RED):
    t = slide.shapes.title
    if t is None:                                   # layout nền đỏ không có ô tiêu đề: dùng text box cùng vị trí
        t = slide.shapes.add_textbox(Inches(0.37), Inches(0.12), Inches(11.3), Inches(0.6)); t.name = "Tiêu đề"
    t.left, t.top, t.width, t.height = Inches(0.37), Inches(0.12), Inches(11.3), Inches(0.6)
    tf = t.text_frame; tf.clear(); tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.TOP; p = tf.paragraphs[0]; p.alignment = PP_ALIGN.LEFT
    add_run(p, title, 28, True, color)

def add_slide_number(slide):
    lay = slide.slide_layout
    for ph in lay.placeholders:
        if ph.placeholder_format.type is not None and "SLIDE_NUMBER" in str(ph.placeholder_format.type):
            el = copy.deepcopy(ph._element)
            nv = el.find(qn("p:nvSpPr")).find(qn("p:cNvPr"))
            for ch in list(nv): nv.remove(ch)
            ids = [int(i) for i in slide.shapes._spTree.xpath("//p:cNvPr/@id")] or [1]
            nv.set("id", str(max(ids) + 1))
            sp = el.find(qn("p:spPr"))
            for ch in list(sp): sp.remove(ch)
            ls = el.find(qn("p:txBody")).find(qn("a:lstStyle"))
            for ch in list(ls): ls.remove(ch)
            slide.shapes._spTree.append(el)
            return

def new_slide(layout, title, notes, title_color=RED):
    s = prs.slides.add_slide(LAYOUT[layout])
    for ph in list(s.placeholders):                       # bỏ placeholder trống để không để lại khung nhắc
        if ph.placeholder_format.type is not None and "TITLE" not in str(ph.placeholder_format.type):
            ph._element.getparent().remove(ph._element)
    set_title(s, title, title_color)
    add_slide_number(s)
    s.notes_slide.notes_text_frame.text = notes
    return s

def table(slide, x, y, w, col_w, rows, size=14, row_h=0.42, head_fill=RED, bold_last=False):
    shape = slide.shapes.add_table(len(rows), len(col_w), Inches(x), Inches(y), Inches(w), Inches(row_h * len(rows)))
    shape.name = "Bảng"
    tbl = shape.table
    for i, cw in enumerate(col_w): tbl.columns[i].width = Inches(cw)
    for r, row in enumerate(rows):
        tbl.rows[r].height = Inches(row_h)
        for c, val in enumerate(row):
            cell = tbl.cell(r, c); cell.margin_left = cell.margin_right = Inches(0.1)
            cell.margin_top = cell.margin_bottom = Inches(0.04); cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            head = r == 0
            cell.fill.fore_color.rgb = rgb(head_fill if head else (TINT if r % 2 == 0 else WHITE))
            tf = cell.text_frame; tf.word_wrap = True
            p = tf.paragraphs[0]; p.text = ""
            last = bold_last and r == len(rows) - 1
            add_run(p, val, size, head or last or c == 0, WHITE if head else TEXT)
    return shape

def picture_or_frame(slide, path, x, y, w, h, hint):
    if os.path.exists(path):
        from PIL import Image
        iw, ih = Image.open(path).size
        sc = min(w / iw, h / ih); pw, ph_ = iw * sc, ih * sc
        pic = slide.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y + (h - ph_) / 2), Inches(pw), Inches(ph_))
        pic.line.color.rgb = rgb("CCCCCC"); pic.line.width = Pt(1); pic.name = "Ảnh chụp"
        return True
    fr = box(slide, x, y, w, h, fill=GREY, line=RED, lw=1.5)
    fill_tf(fr.text_frame, [(f"Chèn ảnh chụp: {hint}", 16, True, RED)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER)
    return False


# ---------------- slide 1-2: bìa + tiêu đề (dùng slide mẫu) ----------------
tbs = [sh for sh in keep_title.shapes if sh.has_text_frame and sh.shape_type == 17]
t_title, t_sub = tbs[0], tbs[1]
t_title.left, t_title.top, t_title.width, t_title.height = Inches(0.42), Inches(2.0), Inches(10.6), Inches(1.5)
tf = t_title.text_frame; tf.clear(); tf.word_wrap = True
add_run(tf.paragraphs[0], "SMART AGRICULTURE", 48, True, RED)
p2 = tf.add_paragraph(); add_run(p2, "NÔNG NGHIỆP THÔNG MINH", 32, True, RED)
t_sub.left, t_sub.top, t_sub.width, t_sub.height = Inches(0.42), Inches(3.75), Inches(10.6), Inches(2.4)
tf = t_sub.text_frame; tf.clear(); tf.word_wrap = True
lines = [("Ngưỡng tưới động và tự động hóa tại biên", 22, False, RED),
         ("Nhóm STM32 – Project Checkpoint 1 – IT4735 IoT và ứng dụng", 18, True, TEXT),
         ("Nguyễn Đình Đăng Dương (20230022) · Hoàng Minh Khôi (20230042)", 16, False, TEXT),
         ("Nguyễn Thanh Tú (20230075) · Nguyễn Ngọc Toàn (20230073)", 16, False, TEXT)]
for i, (t, sz, b, c) in enumerate(lines):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.space_after = Pt(6); add_run(p, t, sz, b, c)
keep_title.notes_slide.notes_text_frame.text = ("(30 giây) Giới thiệu tên đề tài, nhóm STM32 và 4 thành viên. "
    "Nói ngắn: đây là hệ thống tưới thông minh, quyết định ngay trên ESP32.")


# ---------------- slide 3: vấn đề & người dùng ----------------
s = new_slide("Section Header", "Vấn đề và đối tượng người dùng",
    "(1 phút) Nhấn mạnh bài toán thực tế: tưới theo giờ hoặc ngưỡng cố định thì lãng phí nước hoặc héo cây, "
    "vùng nông thôn hay mất mạng nên quyết định phải đặt tại thiết bị.")
cards = [("1", "Ai sử dụng?", ["Nông hộ, hợp tác xã trồng rau, hoa màu", "Chủ nhà màng, vườn ươm", "Người quản lý nhiều thửa ruộng từ xa"]),
         ("2", "Vấn đề thực tế", ["Tưới theo giờ hoặc ngưỡng cố định: lãng phí nước, úng hoặc héo cây", "Tốn công đi tưới, kiểm tra", "Vùng nông thôn hay mất Internet"]),
         ("3", "Giải pháp", ["Tưới theo điều kiện thực tế: nhiệt độ, độ ẩm không khí, độ ẩm đất", "ESP32 tự quyết định, mất mạng vẫn chạy", "Theo dõi, điều khiển từ web; có nhật ký và cảnh báo"])]
for i, (n, head, items) in enumerate(cards):
    x = 0.5 + i * 3.7
    c = box(s, x, 1.1, 3.4, 4.2, fill=TINT, name=f"Thẻ {head}")
    ci = box(s, x + 0.2, 1.3, 0.55, 0.55, fill=RED, shape=MSO_SHAPE.OVAL)
    fill_tf(ci.text_frame, [(n, 18, True, WHITE)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER, 0.0)
    text(s, x + 0.9, 1.3, 2.4, 0.55, [(head, 20, True, RED)], MSO_ANCHOR.MIDDLE)
    tb = s.shapes.add_textbox(Inches(x + 0.2), Inches(2.1), Inches(3.0), Inches(3.1))
    tf = tb.text_frame; tf.word_wrap = True
    for j, it in enumerate(items):
        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph(); p.space_after = Pt(10)
        add_run(p, "• " + it, 16)
band = box(s, 0.5, 5.55, 10.8, 0.75, fill=RED)
fill_tf(band.text_frame, [("Mục tiêu: tưới đủ – đúng lúc – tiết kiệm nước", 20, True, WHITE)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER, 0.05)


# ---------------- slide 4: FR ----------------
s = new_slide("Section Header", "Yêu cầu chức năng (6)",
    "(1 phút) Đề yêu cầu tối thiểu 5 yêu cầu chức năng; nhóm có 6. Nhấn mạnh FR2 và FR3 là điểm khác biệt.")
fr = [("FR1", "Giám sát thời gian thực", "4 thông số: nhiệt độ, độ ẩm không khí, độ ẩm đất, ánh sáng trên dashboard web"),
      ("FR2", "Ngưỡng tưới động", "Ngưỡng tính từ ma trận đa biến thay vì một ngưỡng cố định"),
      ("FR3", "Tự động hóa tại biên", "Thuật toán chạy trên ESP32, vẫn điều khiển bơm khi mất Internet"),
      ("FR4", "Điều khiển từ xa", "Chuyển Auto/Manual, bật/tắt bơm từ giao diện web"),
      ("FR5", "Lưu trữ và truy vết", "Lịch sử theo ngày/tuần/tháng; nhật ký ghi rõ bơm bật theo \"Luật\" nào"),
      ("FR6", "Cảnh báo", "Khi thông số vượt ngưỡng an toàn hoặc thiết bị mất tín hiệu")]
for i, (code, head, desc) in enumerate(fr):
    x = 0.5 + (i % 3) * 3.7; y = 1.1 + (i // 3) * 2.7
    box(s, x, y, 3.4, 2.45, fill=TINT, name=f"Thẻ {code}")
    pill(s, x + 0.2, y + 0.2, 0.8, 0.36, code)
    text(s, x + 0.2, y + 0.7, 3.0, 0.4, [(head, 18, True, RED)])
    text(s, x + 0.2, y + 1.15, 3.0, 1.2, [(desc, 14, False, TEXT)])


# ---------------- slide 5: NFR ----------------
s = new_slide("Section Header", "Yêu cầu phi chức năng (6)",
    "(1 phút) Đề yêu cầu tối thiểu 4 yêu cầu phi chức năng; nhóm có 6. Nói thẳng: pin 6 tháng và IP65/50°C hiện mới ở mức thiết kế.")
nfr = [("NFR1", "5 phút", "Chu kỳ gửi dữ liệu cảm biến về máy chủ"),
       ("NFR2", "≤ 5 giây", "Từ nút bấm trên web đến rơ-le đóng mạch bơm"),
       ("NFR3", "60 phút", "Đệm dữ liệu khi rớt Wi-Fi, đồng bộ bù kèm timestamp gốc"),
       ("NFR4", "6 tháng", "Chạy pin nhờ Deep Sleep giữa các chu kỳ đọc"),
       ("NFR5", "IP65 · 50°C", "Hộp chống nước, chống bụi; ổn định dưới mưa, tới 50°C"),
       ("NFR6", "TLS + JWT", "MQTT mã hóa TLS, API xác thực JWT, không lộ thông tin nhạy cảm")]
for i, (code, big, desc) in enumerate(nfr):
    x = 0.5 + (i % 3) * 3.7; y = 1.1 + (i // 3) * 2.7
    box(s, x, y, 3.4, 2.45, fill=TINT, name=f"Thẻ {code}")
    pill(s, x + 0.2, y + 0.2, 0.9, 0.36, code)
    text(s, x + 0.2, y + 0.65, 3.0, 0.75, [(big, 32, True, RED)], MSO_ANCHOR.MIDDLE)
    text(s, x + 0.2, y + 1.45, 3.0, 0.9, [(desc, 14, False, TEXT)])


# ---------------- slide 6: kiến trúc 4 lớp ----------------
s = new_slide("Section Header", "Kiến trúc hệ thống 4 lớp",
    "(2 phút) Đi từ trái sang phải: Thiết bị -> Gateway -> Server -> Ứng dụng, đọc rõ giao thức từng chặng. "
    "Lệnh điều khiển đi ngược chiều qua topic cmd (QoS 1). Gateway chốt là router Wi-Fi cùng MQTT broker.")
layers = [("LỚP 1", "Thiết bị", ["ESP32", "DHT22, độ ẩm đất, ánh sáng", "Rơ-le + máy bơm", "Ngưỡng động chạy tại biên"]),
          ("LỚP 2", "Gateway", ["Router Wi-Fi", "MQTT broker (Mosquitto)"]),
          ("LỚP 3", "Server", ["Backend FastAPI + JWT", "CSDL SQLite", "Ghi nhật ký theo luật"]),
          ("LỚP 4", "Ứng dụng", ["Dashboard web", "Biểu đồ, cảnh báo", "Auto/Manual, bật/tắt bơm"])]
bw, gap = 2.3, 0.55
for i, (tag, name, items) in enumerate(layers):
    x = 0.5 + i * (bw + gap)
    box(s, x, 1.1, bw, 3.3, fill=TINT, name=f"Lớp {i + 1}")
    hd = box(s, x, 1.1, bw, 0.85, fill=RED)
    fill_tf(hd.text_frame, [(tag, 12, True, "FFD9B0"), (name, 20, True, WHITE)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER, 0.03, space=0)
    tb = s.shapes.add_textbox(Inches(x + 0.1), Inches(2.1), Inches(bw - 0.2), Inches(2.2)); tf = tb.text_frame; tf.word_wrap = True
    for j, it in enumerate(items):
        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph(); p.space_after = Pt(8); add_run(p, "• " + it, 16)
    if i < 3: arrow(s, x + bw + 0.07, 2.6)
protos = [("MQTT QoS 1 + TLS 8883", "qua Wi-Fi"), ("MQTT subscribe", "trong mạng nội bộ"), ("HTTPS REST + JWT", "web polling")]
for i, (a, b) in enumerate(protos):
    cx = 0.5 + (i + 1) * bw + i * gap + gap / 2
    chip = box(s, cx - 1.35, 4.65, 2.7, 0.8, fill=WHITE, line=ORANGE, lw=2.0, radius=0.2)
    fill_tf(chip.text_frame, [(a, 14, True, RED), (b, 12, False, TEXT)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER, 0.02, space=0)
text(s, 0.5, 5.65, 10.8, 0.7, [[("Trong thiết bị: ", 16, True, RED), ("cảm biến → ESP32 qua ADC, 1-Wire (DHT22), I2C.  ", 16, False, TEXT),
      ("Chiều ngược: ", 16, True, RED), ("lệnh bơm đi qua topic cmd (QoS 1).", 16, False, TEXT)]])


# ---------------- slide 7: thiết bị & chi phí ----------------
s = new_slide("Section Header", "Thiết bị và chi phí ước tính (một nút)",
    "(1 phút) Giá là ước tính theo thị trường, chưa báo giá chính thức. Một nút khoảng 500-750 nghìn đồng; "
    "server có thể chạy trên máy cá nhân khi demo.")
rows = [["Hạng mục", "Giá (VNĐ)"], ["ESP32 DevKit", "120–150k"], ["DHT22 hoặc SHT31", "70–110k"],
        ["Cảm biến độ ẩm đất (capacitive)", "30–40k"], ["BH1750 (ánh sáng)", "30–40k"], ["Rơ-le 1 kênh", "15–25k"],
        ["Máy bơm mini", "30–60k"], ["2 pin 18650 + đế + TP4056", "100–150k"], ["Hộp IP65", "60–100k"],
        ["Dây, đầu nối", "50k"], ["Tổng một nút", "≈ 500–750k"]]
table(s, 0.5, 1.05, 6.9, [4.6, 2.3], rows, size=14, row_h=0.43, bold_last=True)
st = box(s, 7.8, 1.05, 3.5, 1.5, fill=RED)
fill_tf(st.text_frame, [("≈ 500–750k", 30, True, WHITE), ("chi phí một nút cảm biến", 14, False, WHITE)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER, 0.05, space=0)
box(s, 7.8, 2.75, 3.5, 3.0, fill=TINT)
text(s, 8.0, 2.85, 3.1, 2.9, [("Chi phí khác", 18, True, RED),
     ("• Pin mặt trời 60–100k (tùy chọn)", 15, False, TEXT), ("• VPS nhỏ 100–150k/tháng, hoặc chạy trên máy cá nhân", 15, False, TEXT),
     ("Lợi ích dự kiến", 18, True, RED), ("• Giảm nước tưới và công tưới (chưa đo, cần thử nghiệm)", 15, False, TEXT)], space=8)
text(s, 0.5, 5.95, 10.8, 0.4, [("Giá ước tính theo thị trường, chưa có báo giá chính thức.", 12, False, "666666")])


# ---------------- slide 8: công nghệ ----------------
s = new_slide("Section Header", "Lựa chọn công nghệ và lý do",
    "(1 phút) Lý do chính: bám các bài lab đã làm (ESP32 ở Lab 4, MQTT ở Lab 2) để giảm rủi ro; "
    "SQLite đủ cho giai đoạn đầu, có thể nâng lên TimescaleDB.")
rows = [["Thành phần", "Lựa chọn", "Lý do"],
        ["Vi điều khiển", "ESP32", "Wi-Fi tích hợp, Deep Sleep, FreeRTOS; đã dùng ở Lab 4"],
        ["Giao thức", "MQTT qua TLS", "Nhẹ, pub/sub, có QoS và LWT, hợp thiết bị chạy pin (Lab 2)"],
        ["Broker", "Mosquitto", "Miễn phí, hỗ trợ TLS (demo hiện dùng broker công cộng)"],
        ["Backend", "Python FastAPI", "Viết nhanh, có sẵn REST; xác thực JWT"],
        ["Cơ sở dữ liệu", "SQLite → TimescaleDB", "Bắt đầu đơn giản, nâng cấp khi cần truy vấn chuỗi thời gian"],
        ["Web", "HTML + Chart.js", "Nhẹ, dashboard không cần bước build"],
        ["Mô phỏng", "Wokwi + simulator Python", "Chưa có phần cứng thật"]]
table(s, 0.5, 1.05, 10.9, [2.1, 2.8, 6.0], rows, size=14, row_h=0.62)


# ---------------- slide 9: thuật toán ----------------
s = new_slide("Section Header", "Thuật toán tưới tiêu động",
    "(1,5 phút) Điểm nhấn của đề tài. Ngưỡng cơ sở 35% rồi cộng/trừ theo nhiệt độ và độ ẩm không khí. "
    "Mỗi lần bật/tắt ghi Rule ID để truy vết. Thuật toán có 7 test tự động đạt.")
box(s, 0.5, 1.05, 5.0, 4.45, fill=TINT, name="Công thức ngưỡng")
text(s, 0.7, 1.15, 4.6, 0.45, [("Ngưỡng kích hoạt tưới", 20, True, RED)])
text(s, 0.7, 1.7, 4.6, 3.7, [
    [("Ngưỡng = 35%", 20, True, TEXT), (" độ ẩm đất (cơ sở)", 15, False, TEXT)],
    ("+ Nóng (T > 30°C): tối đa +8", 16, False, TEXT), ("+ Không khí khô (RH < 50%): tối đa +5", 16, False, TEXT),
    ("− Mát (T < 20°C): tối đa −4", 16, False, TEXT), ("− Ẩm cao (RH > 80%): tối đa −5", 16, False, TEXT),
    [("Kẹp trong [25%, 60%]", 16, True, RED)],
    ("Nóng, khô → tưới sớm hơn; mát, ẩm → tưới muộn hơn", 15, False, TEXT)], space=9)
rows = [["Luật", "Điều kiện → hành động"], ["R1", "Đất < 15% → bật ngay"], ["R2", "Đất < ngưỡng → bật"],
        ["R3", "Đất > ngưỡng + 5% → tắt"], ["R4", "Chạy tối đa 10 phút"], ["R5", "Nghỉ tối thiểu 15 phút"],
        ["R6", "Nắng gắt → hoãn tưới"]]
table(s, 5.8, 1.05, 5.5, [0.9, 4.6], rows, size=15, row_h=0.63)
band = box(s, 0.5, 5.7, 10.8, 0.65, fill=RED)
fill_tf(band.text_frame, [("Mỗi lần bật/tắt bơm ghi Rule ID vào nhật ký để truy vết và kiểm thử", 16, True, WHITE)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER, 0.05)


# ---------------- slide 10: tiến độ - pipeline (nền đỏ) ----------------
s = new_slide("Red", "Tiến độ: luồng dữ liệu đầu–cuối đã chạy",
    "(1,5 phút) Luồng đã chạy thật bằng mô phỏng: simulator ESP32 -> MQTT -> backend -> SQLite -> dashboard. "
    "9/9 kiểm thử tự động đạt. Nói rõ đây là mô phỏng, chưa có phần cứng.", title_color=WHITE)
stages = ["ESP32 mô phỏng", "MQTT broker", "Backend FastAPI", "SQLite", "Dashboard web"]
for i, st_ in enumerate(stages):
    x = 0.6 + i * 2.3
    b = box(s, x, 1.9, 1.95, 1.2, fill=WHITE, name=f"Chặng {i + 1}")
    fill_tf(b.text_frame, [(st_, 15, True, RED)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER, 0.05)
    if i < 4: arrow(s, x + 2.0, 2.33, 0.28, 0.3, ORANGE)
big = box(s, 0.6, 3.5, 2.6, 1.6, fill=DEEP)
fill_tf(big.text_frame, [("9/9", 40, True, WHITE), ("kiểm thử đầu–cuối đạt", 14, False, WHITE)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER, 0.05, space=0)
chk = box(s, 3.5, 3.5, 8.0, 1.9, fill=WHITE)
text(s, 3.7, 3.58, 7.6, 1.8, [("✓ Dữ liệu cảm biến lên dashboard và lưu vào cơ sở dữ liệu", 14, False, TEXT),
     ("✓ Lệnh bơm không có token bị từ chối (401), có JWT thì được", 14, False, TEXT),
     ("✓ Chuyển Manual + bật bơm; nhật ký ghi luật M_MANUAL", 14, False, TEXT),
     ("✓ Mất mạng 20 giây: đệm rồi đẩy bù, không trùng dữ liệu", 14, False, TEXT)], MSO_ANCHOR.MIDDLE)


# ---------------- slide 11: ảnh dashboard ----------------
s = new_slide("Section Header", "Dashboard đang chạy (mô phỏng)",
    "(1 phút) Chỉ vào: 4 chỉ số, biểu đồ 4 đường, nút Auto/Manual và bật/tắt bơm (cần đăng nhập JWT), cảnh báo. "
    "Nếu demo trực tiếp: mở http://localhost:8000.")
have1 = picture_or_frame(s, os.path.join(SHOTS, "dashboard.png"), 0.5, 1.05, 7.4, 5.3, "screenshots/dashboard.png")
box(s, 8.2, 1.05, 3.1, 5.3, fill=TINT, name="Chú thích dashboard")
text(s, 8.4, 1.15, 2.7, 5.1, [("Trên màn hình", 20, True, RED),
     ("• 4 thông số cùng trạng thái bơm, luật, ngưỡng", 16, False, TEXT),
     ("• Biểu đồ theo thời gian (1 giờ đến 30 ngày)", 16, False, TEXT),
     ("• Auto/Manual, bật/tắt bơm sau khi đăng nhập", 16, False, TEXT),
     ("• Cảnh báo khi mất tín hiệu hoặc vượt ngưỡng", 16, False, TEXT)], space=12)


# ---------------- slide 12: ảnh nhật ký ----------------
s = new_slide("Section Header", "Nhật ký bật/tắt bơm kèm Luật kích hoạt",
    "(1 phút) Đây là yêu cầu FR5: mỗi lần bật/tắt đều ghi luật. R1 là đất cực khô, R3 là đạt ngưỡng nên tắt. "
    "Lưu ý: simulator chạy nhanh nên đất khô nhanh hơn thực tế, vì vậy R1 xuất hiện nhiều.")
have2 = picture_or_frame(s, os.path.join(SHOTS, "events.png"), 0.5, 1.05, 10.8, 4.75, "screenshots/events.png")
cap = box(s, 0.5, 5.9, 10.8, 0.5, fill=RED)
fill_tf(cap.text_frame, [("Truy vết: thời gian, trạng thái bơm, chế độ, luật, độ ẩm đất, ngưỡng tại thời điểm quyết định", 14, True, WHITE)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER, 0.05)
if not (have1 and have2): print("Cảnh báo: thiếu ảnh trong", SHOTS)


# ---------------- slide 13: hiện trạng & khó khăn ----------------
s = new_slide("Section Header", "Hiện trạng và khó khăn",
    "(1,5 phút) Nói trung thực. Khó khăn lớn nhất: Deep Sleep mâu thuẫn với lệnh thủ công 5 giây; "
    "hướng xử lý là tách nút cảm biến chạy pin và nút bơm luôn bật.")
box(s, 0.5, 1.05, 5.3, 3.65, fill="E8F5E9", name="Đã có")
text(s, 0.7, 1.12, 4.9, 0.45, [("Đã có", 20, True, GREEN)])
text(s, 0.7, 1.65, 4.9, 3.0, [("✓ Luồng đầu–cuối chạy bằng mô phỏng", 16, False, TEXT), ("✓ Thuật toán 6 luật + 7 test tự động", 16, False, TEXT),
    ("✓ Đệm offline và đẩy bù (mô phỏng)", 16, False, TEXT), ("✓ JWT cho lệnh điều khiển", 16, False, TEXT),
    ("✓ Nhật ký kèm Rule ID", 16, False, TEXT), ("✓ Kiến trúc, bảng chi phí, chọn công nghệ", 16, False, TEXT)], space=7)
box(s, 6.0, 1.05, 5.3, 3.65, fill="FFF3E0", name="Chưa có")
text(s, 6.2, 1.12, 4.9, 0.45, [("Chưa có", 20, True, "E65100")])
text(s, 6.2, 1.65, 4.9, 3.0, [("• Phần cứng thật", 16, False, TEXT), ("• Firmware ESP32: đã viết cho Wokwi, chưa chạy thử", 16, False, TEXT),
    ("• TLS (demo dùng broker công cộng cổng 1883)", 16, False, TEXT), ("• Deep Sleep, đệm vào flash", 16, False, TEXT),
    ("• IP65 và 50°C mới ở mức thiết kế", 16, False, TEXT), ("• Chu kỳ demo 2–5 giây, bản thật là 5 phút", 16, False, TEXT)], space=7)
hard = box(s, 0.5, 4.95, 10.8, 1.4, fill=RED)
fill_tf(hard.text_frame, [("Khó khăn lớn nhất", 18, True, "FFD9B0"),
     ("Deep Sleep (chip ngủ) mâu thuẫn với lệnh thủ công ≤ 5 giây. Hướng xử lý: tách nút cảm biến chạy pin (ngủ sâu) khỏi nút bơm luôn bật.", 16, False, WHITE)],
     MSO_ANCHOR.MIDDLE, PP_ALIGN.LEFT, 0.15, space=2)


# ---------------- slide 13: phân công + kế hoạch ----------------
s = new_slide("Section Header", "Phân công và kế hoạch tiếp theo",
    "(1 phút) Đọc bảng phân công, nêu repo chung và 3 bước tiếp theo. LƯU Ý: bảng phân công cần nhóm xác nhận trước khi trình bày.")
rows = [["Thành viên", "MSSV", "Nhiệm vụ"],
        ["Nguyễn Đình Đăng Dương", "20230022", "Backend, cơ sở dữ liệu, JWT"],
        ["Hoàng Minh Khôi", "20230042", "Firmware ESP32, thuật toán ngưỡng, simulator"],
        ["Nguyễn Thanh Tú", "20230075", "Web dashboard, cảnh báo"],
        ["Nguyễn Ngọc Toàn", "20230073", "Broker/TLS, chi phí, sơ đồ, báo cáo"]]
table(s, 0.5, 1.05, 10.9, [3.8, 1.6, 5.5], rows, size=14, row_h=0.5)
repo = REPO_URL or "chưa tạo, sẽ bổ sung link vào tài liệu nhóm"
text(s, 0.5, 3.7, 10.9, 0.4, [[("Repository: ", 14, True, RED), (repo, 14, False, TEXT)]])
steps = [("1", "Firmware ESP32 thật", "Chạy thử trên Wokwi rồi phần cứng"), ("2", "TLS 8883 + Docker", "Mosquitto có TLS, đóng gói backend"),
         ("3", "Deep Sleep + flash", "Đệm vào flash, đo dòng tiêu thụ")]
for i, (n, h, d) in enumerate(steps):
    x = 0.5 + i * 3.7
    box(s, x, 4.3, 3.4, 1.95, fill=TINT, name=f"Bước {n}")
    ci = box(s, x + 0.2, 4.48, 0.5, 0.5, fill=RED, shape=MSO_SHAPE.OVAL)
    fill_tf(ci.text_frame, [(n, 16, True, WHITE)], MSO_ANCHOR.MIDDLE, PP_ALIGN.CENTER, 0.0)
    text(s, x + 0.85, 4.48, 2.45, 0.5, [(h, 16, True, RED)], MSO_ANCHOR.MIDDLE)
    text(s, x + 0.2, 5.15, 3.0, 1.0, [(d, 15, False, TEXT)])


# ---------------- slide cuối: cảm ơn (dùng slide mẫu) ----------------
for sh in keep_thanks.shapes:
    if sh.has_text_frame and "THANK" in sh.text_frame.text:
        sh.text_frame.paragraphs[0].runs[0].text = "CẢM ƠN THẦY VÀ CÁC BẠN"
        for r in sh.text_frame.paragraphs[0].runs[1:]: r.text = ""
        sh.left, sh.width = Inches(0.4), Inches(11.5)
        for p in sh.text_frame.paragraphs: p.alignment = PP_ALIGN.CENTER
keep_thanks.notes_slide.notes_text_frame.text = "Mời thầy và các bạn đặt câu hỏi."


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
