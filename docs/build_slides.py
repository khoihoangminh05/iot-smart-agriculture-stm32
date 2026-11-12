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
layers = [("Thiết bị", ["ESP32", "Cảm biến", "Rơ-le + bơm"]), ("Gateway", ["Router Wi-Fi", "MQTT broker"]),
          ("Server", ["Backend", "CSDL SQLite"]), ("Ứng dụng", ["Dashboard web"])]
for i, (nm, it) in enumerate(layers):
    x = 0.5 + i * 3.0
    box(s, x, 1.5, 1.8, 1.9, [(nm, True)] + [(t, False) for t in it], size=18)
    if i < 3: arrow(s, x + 1.8 + 0.35, 2.35, 0.5)
for i, t in enumerate(["MQTT + TLS", "MQTT", "HTTP REST + JWT"]):
    label(s, 0.5 + i * 3.0 + 1.8, 1.75, 1.2, t, size=12, bold=True, color=RED)
bullets(s, ["Broker: trạm chuyển tin MQTT, thiết bị gửi (publish) vào topic, server nhận (subscribe)",
            "Lệnh bơm đi ngược lại qua topic cmd",
            "Trong thiết bị: cảm biến → ESP32 qua ADC, 1-Wire (DHT22), I2C"], y=3.9, size=18, space=8)

# ---------------- 7. Thiết bị, chi phí ----------------
s = new_slide("Thiết bị và chi phí ước tính (1 nút)")
rows = [["Thiết bị", "Giá (VNĐ)"], ["ESP32 DevKit", "120–150k"], ["DHT22 (nhiệt độ, độ ẩm KK)", "70–110k"],
        ["Cảm biến độ ẩm đất", "30–40k"], ["BH1750 (ánh sáng)", "30–40k"], ["Rơ-le 1 kênh", "15–25k"],
        ["Máy bơm mini", "30–60k"], ["Pin 18650 + mạch sạc", "100–150k"], ["Hộp IP65", "60–100k"],
        ["Dây, đầu nối", "50k"], ["Tổng", "≈ 500–750k"]]
photos = [asset(n) for n in ("esp32.png", "dht22.png", "soil.png", "relay.png", "pump.png", "battery.png")]
photos = [p for p in photos if p]
table(s, 0.6, 1.1, [4.4, 2.2], rows, size=16, row_h=0.42)
if photos:
    for i, p in enumerate(photos[:6]):
        picture(s, p, 7.6 + (i % 2) * 2.0, 1.1 + (i // 2) * 1.6, 1.8, 1.5, border=False)
else:
    bullets(s, ["Pin mặt trời 60–100k (tùy chọn)", "Server: máy cá nhân hoặc VPS ~100–150k/tháng"], x=7.6, y=1.3, w=4.0, size=16)
label(s, 0.6, 5.85, 8, "Giá ước tính theo thị trường, chưa có báo giá chính thức.", size=12, align=PP_ALIGN.LEFT, color="666666")

# ---------------- 8. Công nghệ ----------------
s = new_slide("Lựa chọn công nghệ")
table(s, 0.6, 1.2, [2.3, 3.0, 5.3], [["Thành phần", "Chọn", "Lý do"],
      ["Vi điều khiển", "ESP32", "Có Wi-Fi, Deep Sleep; đã dùng ở Lab 4"],
      ["Giao thức", "MQTT", "Nhẹ, pub/sub, có QoS và LWT; đã dùng ở Lab 2"],
      ["Broker", "Mosquitto", "Miễn phí, hỗ trợ TLS"],
      ["Backend", "Python FastAPI", "Viết nhanh, có REST và JWT"],
      ["CSDL", "SQLite", "Đơn giản; nâng lên TimescaleDB sau"],
      ["Web", "HTML + Chart.js", "Nhẹ, không cần build"],
      ["Mô phỏng", "Wokwi", "Chưa có phần cứng"]], size=18, row_h=0.6)

# ---------------- 9. Thuật toán ----------------
s = new_slide("Thuật toán tưới tiêu động")
bullets(s, [("h", "Ngưỡng tưới = 35% (độ ẩm đất)"), "Nóng (>30°C): cộng tối đa 8", "Không khí khô (<50%): cộng tối đa 5",
            "Mát (<20°C): trừ tối đa 4", "Ẩm cao (>80%): trừ tối đa 5", "Giới hạn 25% – 60%"], x=0.6, w=5.0, size=19, space=7)
table(s, 5.9, 1.2, [0.9, 4.6], [["Luật", "Hành động"], ["R1", "Đất < 15%: bật ngay"], ["R2", "Đất < ngưỡng: bật"],
      ["R3", "Đất > ngưỡng + 5%: tắt"], ["R4", "Chạy tối đa 10 phút"], ["R5", "Nghỉ tối thiểu 15 phút"],
      ["R6", "Nắng gắt: hoãn tưới"]], size=17, row_h=0.55)
label(s, 0.6, 5.7, 10.6, "Mỗi lần bật/tắt ghi mã luật vào nhật ký.", size=16, align=PP_ALIGN.LEFT)

# ---------------- 10. Luồng đầu–cuối ----------------
EVID = [("wokwi_circuit.png", "ESP32 ảo (Wokwi)"), ("wokwi_serial.png", "Firmware: Serial"),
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
    bullets(s, ["Cảm biến (mạch ảo Wokwi) → MQTT → backend → SQLite → dashboard",
                "Chạy bằng mạch ảo trên Wokwi, broker công cộng; chưa có phần cứng thật"], y=3.9, size=20)
else:
    bullets(s, ["Luồng: ESP32 → MQTT → backend → SQLite → dashboard"], y=1.5, size=20)
    print("Thiếu ảnh cho slide luồng đầu–cuối:", ", ".join(missing))

# ---------------- 11. Mạch Wokwi ----------------
if HAVE_ALL:
    s = new_slide("Thiết bị ESP32 ảo trên Wokwi")
    picture(s, os.path.join(SHOTS, "wokwi_circuit.png"), 0.5, 1.1, 5.5, 3.6)
    picture(s, os.path.join(SHOTS, "wokwi_serial.png"), 6.2, 1.1, 5.1, 3.6)
    bullets(s, ["ESP32 + DHT22 + biến trở (độ ẩm đất) + quang trở (ánh sáng) + LED (bơm)",
                "Serial: giá trị ADC, bản tin JSON, kết quả gửi MQTT"], y=4.95, size=18, space=6)

# ---------------- 12. Dashboard ----------------
if HAVE_ALL:
    s = new_slide("Dashboard web")
    picture(s, os.path.join(SHOTS, "dashboard_wokwi.png"), 0.5, 1.05, 10.8, 4.75)
    label(s, 0.5, 5.9, 10.8, "Dữ liệu từ mạch ảo Wokwi", size=14, color="666666")

# ---------------- 13. Hiện trạng ----------------
s = new_slide("Hiện trạng và khó khăn")
bullets(s, [("h", "Đã làm")] + (["Mạch ảo Wokwi chạy firmware, gửi MQTT"] if HAVE_ALL else ["Firmware ESP32 (chưa chạy thử)"]) +
        ["Backend, SQLite, dashboard, đăng nhập JWT", "Thuật toán ngưỡng động, 6 luật, có test",
         "Nhật ký theo luật, cảnh báo mất tín hiệu"], x=0.6, w=5.2, size=19, space=7)
bullets(s, [("h", "Chưa làm"), "Phần cứng thật", "TLS (đang dùng broker công cộng)", "Deep Sleep, lưu đệm vào flash",
            "Lệnh từ web xuống mạch ảo chưa thử"], x=6.1, w=5.2, size=19, space=7)
bullets(s, [("h", "Khó khăn chính"), "Deep Sleep mâu thuẫn với lệnh thủ công ≤ 5 giây → tách nút cảm biến (pin) và nút bơm"],
        x=0.6, y=4.6, w=10.7, size=19, space=6)

# ---------------- 14. Phân công ----------------
s = new_slide("Phân công và kế hoạch")
table(s, 0.6, 1.2, [3.8, 1.6, 5.2], [["Thành viên", "MSSV", "Nhiệm vụ"],
      ["Nguyễn Đình Đăng Dương", "20230022", "Backend, CSDL, JWT"],
      ["Hoàng Minh Khôi", "20230042", "Firmware ESP32, thuật toán"],
      ["Nguyễn Thanh Tú", "20230075", "Web dashboard, cảnh báo"],
      ["Nguyễn Ngọc Toàn", "20230073", "Broker/TLS, chi phí, báo cáo"]], size=17, row_h=0.5)
bullets(s, [("h", "Repository"), REPO_URL, ("h", "Tiếp theo"), "Chạy thử lệnh từ web xuống mạch ảo; bật TLS; Deep Sleep và đệm flash"],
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
