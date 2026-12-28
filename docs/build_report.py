"""Dựng báo cáo Word cuối kỳ: docs/BaoCaoCuoiKy_NhomSTM32.docx (python-docx, Windows Python).
Chạy sau make_figures.py. Số liệu thực nghiệm lấy từ log Serial và CSDL ngày 24-25/12/2026 (xem docs/KICH_BAN_THUC_NGHIEM.md).
Ảnh mạch thật (tùy chọn): docs/screenshots/mach_that.jpg."""
import os, sys
sys.stdout.reconfigure(encoding="utf-8")
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
SHOTS = os.path.join(HERE, "screenshots")
OUT = os.path.join(HERE, "BaoCaoCuoiKy_NhomSTM32.docx")
REPO_URL = "https://github.com/khoihoangminh05/iot-smart-agriculture-stm32"
PHOTO = next((os.path.join(SHOTS, n) for n in ("mach_that.jpg", "mach_that.png", "mach_that.jpeg") if os.path.exists(os.path.join(SHOTS, n))), None)

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21)
sec.top_margin = sec.bottom_margin = Cm(2); sec.left_margin = Cm(3); sec.right_margin = Cm(2)

st = doc.styles["Normal"]
st.font.name = "Times New Roman"; st.font.size = Pt(13)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
st.paragraph_format.space_after = Pt(6); st.paragraph_format.line_spacing = 1.3
for lvl, size in ((1, 16), (2, 14), (3, 13)):
    h = doc.styles[f"Heading {lvl}"]
    h.font.name = "Times New Roman"; h.font.size = Pt(size); h.font.bold = True; h.font.color.rgb = RGBColor(0, 0, 0)
    rf = h.element.rPr.rFonts; rf.set(qn("w:eastAsia"), "Times New Roman")
    for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rf.get(qn(k)) is not None: del rf.attrib[qn(k)]
    h.paragraph_format.space_before = Pt(12 if lvl > 1 else 18); h.paragraph_format.space_after = Pt(6)

n_fig = n_tab = 0

def para(text="", bold=False, italic=False, align=None, size=None, after=None):
    p = doc.add_paragraph()
    if text:
        r = p.add_run(text); r.bold = bold; r.italic = italic
        if size: r.font.size = Pt(size)
    if align is not None: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    return p

def rich(parts):
    """parts: list of (text, bold)"""
    p = doc.add_paragraph()
    for t, b in parts:
        p.add_run(t).bold = b
    return p

def bullet(text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    if isinstance(text, (list, tuple)):
        for t, b in text: p.add_run(t).bold = b
    else:
        p.add_run(text)
    p.paragraph_format.space_after = Pt(2)
    return p

def numbered(text):
    p = doc.add_paragraph(style="List Number"); p.add_run(text); p.paragraph_format.space_after = Pt(2)

def caption(kind, text):
    global n_fig, n_tab
    if kind == "Hình": n_fig += 1; n = n_fig
    else: n_tab += 1; n = n_tab
    p = para(f"{kind} {n}. {text}", italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=12, after=10)
    return n

def figure(path, text, width=15.5):
    if not path or not os.path.exists(path):
        para(f"[Thiếu hình: {os.path.basename(path or '')}]", italic=True); return None
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width))
    return caption("Hình", text)

def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), color)
    tcPr.append(sh)

def table(rows, widths, text, size=11):
    caption_n = None
    p = para(""); p.paragraph_format.space_after = Pt(0); p.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = t.cell(i, j); c.width = Cm(widths[j])
            c.text = ""
            r = c.paragraphs[0].add_run(str(val)); r.font.size = Pt(size); r.bold = i == 0
            c.paragraphs[0].paragraph_format.space_after = Pt(1); c.paragraphs[0].paragraph_format.line_spacing = 1.1
            if i == 0: shade(c, "D9E2F3")
            if i < len(rows) - 1: c.paragraphs[0].paragraph_format.keep_with_next = True   # giữ cả bảng trên một trang
    for j, w in enumerate(widths):
        for c in t.columns[j].cells: c.width = Cm(w)
    caption_n = caption("Bảng", text)
    return caption_n

def code(text):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.0; p.paragraph_format.left_indent = Cm(0.5)
    r = p.add_run(text); r.font.name = "Consolas"; r.font.size = Pt(10)
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    pPr = p._p.get_or_add_pPr(); sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), "F2F2F2"); pPr.append(sh)

def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

def toc():
    p = doc.add_paragraph()
    r = p.add_run()
    for tag, txt in (("begin", None), (None, 'TOC \\o "1-3" \\h \\z \\u'), ("separate", None), (None, "Nhấn chuột phải → Update Field để cập nhật mục lục."), ("end", None)):
        if tag:
            f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), tag); r._r.append(f)
        elif txt.startswith("TOC"):
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; r._r.append(it)
        else:
            t = OxmlElement("w:t"); t.text = txt; r._r.append(t)

def page_numbers():
    sec.different_first_page_header_footer = True                # bìa không đánh số
    p = sec.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), tag); r._r.append(f)
        else:
            it = OxmlElement("w:instrText"); it.text = txt; r._r.append(it)

f = lambda n: os.path.join(FIG, n)
s = lambda n: os.path.join(SHOTS, n)

# ====================== BÌA ======================
for t, sz, b, after in [("ĐẠI HỌC BÁCH KHOA HÀ NỘI", 15, True, 0), ("TRƯỜNG CÔNG NGHỆ THÔNG TIN VÀ TRUYỀN THÔNG", 14, True, 60),
                        ("BÁO CÁO BÀI TẬP LỚN", 22, True, 6), ("Học phần: IT4735 – IoT và ứng dụng", 14, False, 40),
                        ("SMART AGRICULTURE", 24, True, 0), ("HỆ THỐNG TƯỚI CÂY THÔNG MINH", 18, True, 0),
                        ("Ngưỡng tưới động và tự động hóa tại biên", 15, False, 50)]:
    para(t, bold=b, align=WD_ALIGN_PARAGRAPH.CENTER, size=sz, after=after)
para("Nhóm STM32", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=14, after=6)
for name, mssv in [("Nguyễn Đình Đăng Dương", "20230022"), ("Hoàng Minh Khôi", "20230042"),
                   ("Nguyễn Thanh Tú", "20230075"), ("Nguyễn Ngọc Toàn", "20230073")]:
    para(f"{name} – {mssv}", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, after=0)
para("", after=30)
para("Giảng viên hướng dẫn: TS. Đặng Tuấn Linh", align=WD_ALIGN_PARAGRAPH.CENTER, size=13, after=80)
para("Hà Nội, 12/2026", align=WD_ALIGN_PARAGRAPH.CENTER, size=13)
page_break()

para("MỤC LỤC", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=15)
toc()
page_break()
page_numbers()

# ====================== 1. GIỚI THIỆU ======================
doc.add_heading("1. Giới thiệu", 1)
doc.add_heading("1.1. Bài toán", 2)
para("Hộ trồng rau, vườn nhà và nhà màng nhỏ thường tưới theo giờ cố định hoặc theo một ngưỡng độ ẩm đất cố định. "
     "Cách này không tính đến thời tiết: ngày nóng và hanh khô cây cần nhiều nước hơn, ngày mát và ẩm thì tưới theo lịch lại thừa nước, "
     "gây úng và lãng phí. Người trồng cũng phải có mặt ở vườn để tưới hoặc kiểm tra. Ở nông thôn, kết nối Internet không ổn định, "
     "nên một hệ thống chỉ tưới khi nhận được lệnh từ máy chủ sẽ dừng hoạt động đúng lúc mất mạng.")
doc.add_heading("1.2. Mục tiêu", 2)
bullet("Đo nhiệt độ, độ ẩm không khí, độ ẩm đất và ánh sáng; hiển thị trên web và điện thoại.")
bullet("Tính ngưỡng tưới động theo nhiệt độ và độ ẩm không khí thay cho ngưỡng cố định.")
bullet("Quyết định bật/tắt bơm ngay trên ESP32 (tự động hóa tại biên), mất mạng vẫn tưới đúng luật.")
bullet("Cho phép điều khiển từ xa, lưu lịch sử và nhật ký bơm ghi rõ luật kích hoạt, cảnh báo khi có sự cố.")
doc.add_heading("1.3. Phạm vi và kết quả đạt được", 2)
para("Nhóm đã lắp một nút đo – tưới hoàn chỉnh trên phần cứng thật (ESP32, DHT22, cảm biến đất điện dung, BH1750, rơ-le, bơm mini) với một chậu cây, "
     "chạy backend trên laptop, dashboard web và ứng dụng điện thoại dạng PWA. Hệ thống đã được thử nghiệm qua 5 kịch bản trên mạch thật "
     "(tưới tự động, điều khiển từ xa, đứt dây cảm biến đất, hỏng DHT22, mất Wi-Fi) và chế độ Deep Sleep cấp nguồn USB. "
     "Các phần chưa làm được nêu rõ ở mục 7: chưa có pin và hộp chống nước, broker riêng mới chạy trên laptop, tuổi pin mới là ước tính.")

# ====================== 2. YÊU CẦU ======================
doc.add_heading("2. Yêu cầu hệ thống", 1)
doc.add_heading("2.1. Yêu cầu chức năng", 2)
table([["Mã", "Yêu cầu"],
       ["FR1", "Giám sát 4 thông số: nhiệt độ, độ ẩm không khí, độ ẩm đất, ánh sáng"],
       ["FR2", "Ngưỡng tưới động theo nhiệt độ và độ ẩm không khí"],
       ["FR3", "Tự động hóa tại biên: thuật toán chạy trên ESP32, mất mạng vẫn tưới"],
       ["FR4", "Điều khiển từ xa: chuyển Tự động/Thủ công, bật/tắt bơm"],
       ["FR5", "Lưu lịch sử (giờ/ngày/tuần/tháng), nhật ký bơm ghi rõ luật kích hoạt"],
       ["FR6", "Cảnh báo: đất quá khô, nhiệt độ cao, mất tín hiệu thiết bị, lỗi cảm biến"]], [1.6, 14.4], "Yêu cầu chức năng")
doc.add_heading("2.2. Yêu cầu phi chức năng", 2)
table([["Mã", "Yêu cầu", "Chỉ tiêu"],
       ["NFR1", "Chu kỳ gửi dữ liệu", "5 phút/lần"],
       ["NFR2", "Độ trễ lệnh thủ công từ ứng dụng tới rơ-le", "≤ 5 giây"],
       ["NFR3", "Đệm dữ liệu khi mất mạng, gửi bù kèm thời điểm đo", "≥ 60 phút"],
       ["NFR4", "Tiết kiệm năng lượng", "Deep Sleep, pin ≥ 6 tháng"],
       ["NFR5", "Độ bền ngoài trời", "Chống nước/bụi IP65, chịu 50 °C"],
       ["NFR6", "Bảo mật", "MQTT qua TLS, API dùng JWT, không lộ bí mật trong mã nguồn"]], [1.6, 9.4, 5.0], "Yêu cầu phi chức năng")

# ====================== 3. THIẾT KẾ ======================
doc.add_heading("3. Thiết kế hệ thống", 1)
doc.add_heading("3.1. Kiến trúc 4 lớp", 2)
para("Hệ thống chia thành 4 lớp. Dữ liệu đi từ thiết bị lên ứng dụng; lệnh điều khiển đi theo chiều ngược lại qua backend và topic cmd.")
table([["Lớp", "Thành phần", "Nhiệm vụ", "Giao thức ra"],
       ["1. Thiết bị", "ESP32 + DHT22, cảm biến đất, BH1750, rơ-le, bơm", "Đọc cảm biến mỗi 2 s, tính ngưỡng, quyết định bơm, gửi số đo", "MQTT qua TLS (cổng 8883), Wi-Fi 2.4 GHz"],
       ["2. Gateway", "Router Wi-Fi hoặc hotspot 4G; broker Mosquitto riêng (Docker, trên laptop)", "Đưa ESP32 ra Internet; broker chuyển tin theo topic", "MQTT"],
       ["3. Server", "Backend FastAPI + SQLite (chạy trên laptop)", "Subscribe broker, lưu CSDL, cấp REST API, kiểm tra JWT, gửi lệnh", "HTTP REST + JWT"],
       ["4. Ứng dụng", "Dashboard web; app điện thoại (PWA)", "Hiển thị số đo, biểu đồ, nhật ký, cảnh báo; điều khiển bơm", "HTTPS (Cloudflare Tunnel)"]],
      [2.2, 4.6, 5.8, 3.4], "Các lớp của hệ thống", size=10)
figure(f("sd_kien_truc.png"), "Sơ đồ khối của nút đo – tưới", 15)

doc.add_heading("3.2. Phần cứng", 2)
table([["Linh kiện", "SL", "Vai trò", "Giá tham khảo (VNĐ)"],
       ["ESP32 DevKit 30 chân (CH340)", "1", "Vi điều khiển, Wi-Fi, ADC, I2C", "120–150k"],
       ["DHT22", "1", "Nhiệt độ, độ ẩm không khí", "70–110k"],
       ["Cảm biến độ ẩm đất điện dung V1.2", "1", "Độ ẩm đất (analog)", "30–40k"],
       ["BH1750 (GY-302)", "1", "Cường độ ánh sáng (I2C)", "30–40k"],
       ["Module rơ-le 1 kênh 5 V", "1", "Đóng/ngắt nguồn bơm", "15–25k"],
       ["Bơm mini USB 3–6 V + ống", "1", "Bơm nước, khoảng 20–30 ml/s", "30–60k"],
       ["Điốt 1N4007, tụ 100 µF, điện trở 100 kΩ", "1 bộ", "Dập xung khi ngắt bơm; kéo xuống để phát hiện đứt dây", "≈ 5k"],
       ["Breadboard, dây, sạc USB 5 V ≥ 1 A", "1 bộ", "Lắp mạch; nguồn riêng cho bơm", "50–80k"],
       ["Tổng", "", "", "≈ 350–510k"]], [5.2, 1.0, 6.4, 3.4], "Linh kiện của nút thử nghiệm", size=11)
para("Giá là giá tham khảo thị trường. Nhóm chưa mua pin 18650 và hộp IP65 (dự kiến thêm khoảng 160–250 nghìn đồng).", italic=True, size=12)
para("Sơ đồ đấu dây ở hình dưới. ESP32 không cắm lên breadboard (board 30 chân che hết lỗ) mà nối bằng dây cái–đực; breadboard dùng để gắn cảm biến "
     "và làm ray 3V3/GND. Cảm biến đất dùng chân GPIO34 (chỉ đọc ADC) với điện trở 100 kΩ kéo xuống GND: nếu dây AOUT bị đứt, ADC đọc gần 0 "
     "và firmware nhận ra lỗi thay vì hiểu nhầm là đất rất ướt hay rất khô. Bơm dùng một củ sạc USB riêng, đi qua tiếp điểm COM–NO của rơ-le, "
     "để dòng khởi động của bơm không làm ESP32 bị reset. Điốt và tụ mắc song song hai đầu bơm để dập xung điện áp khi ngắt.")
figure(f("sd_dau_day.png"), "Sơ đồ đấu dây cảm biến và rơ-le với ESP32", 15.5)
figure(f("sd_mach_bom.png"), "Mạch công suất của bơm (nguồn riêng qua rơ-le)", 15)
para("Hiệu chuẩn cảm biến đất: đo soil_raw khi để khô ngoài không khí được 2257, khi cắm vào cốc nước được 816. "
     "Phần trăm độ ẩm tính tuyến tính giữa hai mốc và kẹp trong 0–100 %. Giá trị dưới 300 coi là đứt dây. "
     "Hai mốc này đo trong không khí và nước, chưa hiệu chuẩn trong đất thật.")
if PHOTO: figure(PHOTO, "Mạch thật: bể nước, bơm, chậu cây và mạch ESP32", 14)

doc.add_heading("3.3. Firmware ESP32", 2)
para("Firmware viết bằng Arduino (C++), một mã nguồn chung cho mạch ảo Wokwi (REAL_HW 0) và linh kiện thật (REAL_HW 1). "
     "Nguyên tắc thiết kế: phần điều khiển bơm không bao giờ chờ mạng. Mỗi 2 giây, vòng điều khiển đọc cảm biến, tính ngưỡng, áp dụng luật và ghi rơ-le; "
     "phần mạng chạy xen kẽ và chỉ gửi/nhận dữ liệu.")
figure(f("sd_luu_do.png"), "Lưu đồ vòng điều khiển trên ESP32", 13)
table([["Cấu hình", "Bơm tối đa", "Nghỉ tối thiểu", "Gửi dữ liệu"],
       ["DEMO_MODE 1 (mạch thật, chậu nhỏ)", "2 s", "60 s", "≈ 6 s/lần"],
       ["DEMO_MODE 0 (thông số của đề)", "10 phút", "15 phút", "5 phút/lần"]], [6.4, 3.0, 3.2, 3.4], "Hai bộ thông số thời gian")
para("Các cơ chế chính:", bold=True)
bullet([("Bộ đệm khi mất mạng: ", True), ("mọi bản ghi đều đi qua một bộ đệm vòng 80 phần tử; chỉ xóa khỏi đệm khi gửi thành công. "
        "Bản ghi lưu thời điểm đo, nên khi gửi bù backend đặt điểm dữ liệu đúng chỗ trên biểu đồ. Với chu kỳ 5 phút, 80 bản ghi tương đương hơn 6 giờ.", False)])
bullet([("Gửi lại 3 bản ghi gần nhất: ", True), ("ngay khi vừa rớt Wi-Fi, thư viện PubSubClient vẫn báo gửi thành công vì gói tin nằm trong bộ đệm TCP "
        "nhưng không bao giờ tới broker. Firmware nhớ 3 bản ghi gửi gần nhất và gửi lại mỗi khi kết nối MQTT lại; backend bỏ qua bản trùng "
        "(khóa duy nhất thiết bị + thời gian, sự kiện bơm kiểm tra trùng trước khi ghi).", False)])
bullet([("Hẹn giờ cắt bơm độc lập: ", True), ("khi bật bơm, firmware khởi động một bộ hẹn giờ esp_timer bằng thời gian chạy tối đa. "
        "Nếu vòng lặp bị chặn (ví dụ Wi-Fi có nhưng không có Internet, lệnh kết nối MQTT chờ vài giây), bộ hẹn giờ vẫn cắt rơ-le đúng hạn.", False)])
bullet([("An toàn cảm biến: ", True), ("không đọc được DHT22 quá 30 s, hoặc soil_raw < 300 (đứt dây), thì khóa bơm với luật S_SENSOR_FAULT.", False)])
bullet([("Mất điều khiển từ xa: ", True), ("đang ở chế độ Thủ công mà mất kết nối quá 60 s thì tự về Tự động, tránh bơm bị bỏ quên.", False)])
bullet([("Lệnh cũ: ", True), ("backend gắn thời điểm gửi vào lệnh; ESP32 bỏ qua lệnh cũ hơn 60 s (broker có thể giữ lệnh hộ khi thiết bị ngủ hoặc mất mạng). Bản Deep Sleep nới thành thời gian ngủ + 30 s, vì lệnh bấm lúc thiết bị vừa ngủ phải chờ tới lần thức sau.", False)])
bullet([("Bí mật Wi-Fi: ", True), ("tên và mật khẩu Wi-Fi nằm trong secrets.h, không đưa lên Git.", False)])

doc.add_heading("3.4. Thuật toán ngưỡng tưới động", 2)
para("Ngưỡng tưới là mức độ ẩm đất (%) mà dưới đó cần tưới. Ngưỡng gốc là 35 %, được điều chỉnh theo thời tiết rồi giới hạn trong 25–60 %:")
table([["Điều kiện", "Điều chỉnh", "Giới hạn"],
       ["Nhiệt độ T > 30 °C", "+ (T − 30) × 0,8", "tối đa +8"],
       ["Độ ẩm không khí H < 50 %", "+ (50 − H) × 0,15", "tối đa +5"],
       ["Nhiệt độ T < 20 °C", "− (20 − T) × 0,4", "tối đa −4"],
       ["Độ ẩm không khí H > 80 %", "− (H − 80) × 0,25", "tối đa −5"]], [6, 5.5, 4.5], "Công thức ngưỡng động")
para("Ví dụ T = 36 °C, H = 40 %: ngưỡng = 35 + (36 − 30) × 0,8 + (50 − 40) × 0,15 = 35 + 4,8 + 1,5 = 41,3 %. Ngày nóng và khô, đất 40 % đã phải tưới; "
     "ngày bình thường thì chưa. Quyết định bơm theo bảng luật dưới đây, xét từ trên xuống, luật nào thỏa trước thì dùng:")
table([["Luật", "Điều kiện", "Kết quả"],
       ["S_SENSOR_FAULT", "Lỗi DHT22 > 30 s hoặc đứt dây cảm biến đất", "Khóa bơm"],
       ["R4_MAX_RUNTIME", "Bơm đã chạy đủ thời gian tối đa", "Tắt"],
       ["R1_CRITICAL_DRY", "Đất < 15 %", "Bật (bỏ qua luật nắng, vẫn phải nghỉ đủ)"],
       ["R3_REACHED_TARGET", "Đang bơm và đất > ngưỡng + 5", "Tắt"],
       ["R2_DYNAMIC_KEEP", "Đang bơm, chưa đủ", "Giữ bật"],
       ["R5_MIN_GAP", "Đất < ngưỡng nhưng mới tắt chưa đủ thời gian nghỉ", "Chờ"],
       ["R6_AVOID_NOON_SUN", "Đất < ngưỡng nhưng nắng gắt (> 80.000 lux)", "Chờ"],
       ["R2_DYNAMIC_ON", "Đất < ngưỡng, qua R5 và R6", "Bật"],
       ["R0_IDLE", "Còn lại", "Tắt"],
       ["M_MANUAL / M_MAX_RUNTIME", "Chế độ Thủ công (vẫn giới hạn thời gian chạy)", "Theo lệnh / tự tắt"]], [4.4, 7.6, 4.0], "Luật quyết định bơm", size=11)
para("Vùng trễ 5 % (bật khi dưới ngưỡng, tắt khi trên ngưỡng + 5) tránh bơm bật tắt dồn dập. Thuật toán viết hai lần: C++ (agri_logic.h, chạy trên ESP32) "
     "và Python (bộ mô phỏng). 8 test Python đều đạt, và chương trình so khớp cho thấy hai bản ra cùng quyết định, cùng luật và cùng ngưỡng "
     "trên 30.000 ca sinh ngẫu nhiên (0 ca khác nhau). Các hệ số do nhóm chọn, chưa hiệu chỉnh theo loại cây và đất cụ thể.")

doc.add_heading("3.5. Giao thức MQTT", 2)
table([["Topic", "Bên gửi", "QoS / cờ", "Nội dung"],
       ["…/telemetry", "ESP32", "0", "Số đo định kỳ và trạng thái bơm"],
       ["…/event", "ESP32", "0", "Mỗi lần bơm bật/tắt, kèm luật"],
       ["…/status", "ESP32, broker", "1, retained", "{\"online\": true/false}; false do Last Will khi rớt kết nối"],
       ["…/cmd", "Backend", "1", "{\"mode\": \"auto\"|\"manual\", \"pump\": true|false, \"ts\": …}"]],
      [2.6, 2.6, 2.4, 8.4], "Các topic MQTT (gốc stm32nhom02/agri/<thiết bị>/)", size=11)
para("Ví dụ một bản tin telemetry thật lấy từ log Serial của mạch:")
code('{"ts":1798127135,"device":"esp32-garden","temp":20.6,"hum":70.8,"soil":87.71687,\n "lux":148,"pump":0,"mode":"auto","rule":"R0_IDLE","thr":35}')
para("Trường ts là thời điểm đo (giờ Unix, ESP32 lấy qua NTP), rule là luật vừa áp dụng, thr là ngưỡng tưới lúc đó. "
     "Broker là Mosquitto riêng của nhóm chạy bằng Docker, chỉ mở cổng TLS 8883 và bắt buộc tài khoản (chi tiết ở mục 3.8). "
     "Các thực nghiệm T1–T5 ở mục 5 làm ngày 24/12 khi còn dùng broker công cộng broker.hivemq.com cổng 1883; firmware vẫn giữ chế độ này để dự phòng.")

doc.add_heading("3.6. Backend và cơ sở dữ liệu", 2)
para("Backend viết bằng Python FastAPI, dùng paho-mqtt để subscribe 3 topic telemetry, event, status và ghi vào SQLite. Ba bảng:")
bullet([("readings", True), (": device, ts, temp, hum, soil, lux, pump, mode, rule, thr; khóa duy nhất (device, ts) nên bản ghi gửi lại không bị trùng.", False)])
bullet([("events", True), (": mỗi lần bơm bật/tắt, kèm chế độ, luật, độ ẩm đất và ngưỡng; kiểm tra trùng trước khi ghi.", False)])
bullet([("status", True), (": trạng thái online cuối cùng của mỗi thiết bị.", False)])
table([["API", "Chức năng"],
       ["POST /api/login", "Đăng nhập, trả JWT (HS256); sai 5 lần trong 60 s thì khóa 60 s (mã 429)"],
       ["GET /api/devices, /api/latest", "Danh sách thiết bị; số đo mới nhất kèm trạng thái online và độ cũ"],
       ["GET /api/readings", "Lịch sử theo khoảng 1 giờ / 24 giờ / 7 ngày / 30 ngày"],
       ["GET /api/events", "Nhật ký bơm kèm luật"],
       ["GET /api/alerts", "Cảnh báo: đất < 15 %, nhiệt độ > 40 °C, mất tín hiệu, lỗi cảm biến (S_SENSOR_FAULT)"],
       ["POST /api/cmd (cần JWT)", "Gửi lệnh đổi chế độ, bật/tắt bơm xuống topic cmd"]], [5.6, 10.4], "REST API của backend")
para("Thiết bị bị coi là mất tín hiệu nếu backend không nhận telemetry trong OFFLINE_AFTER_S giây (demo 30 s), hoặc broker phát Last Will. "
     "Khi chạy công khai qua Cloudflare Tunnel, mật khẩu quản trị và khóa JWT được sinh ngẫu nhiên, lưu ở file không đưa lên Git, "
     "và các API đọc dữ liệu cũng yêu cầu JWT (PROTECT_READ=1). Mật khẩu chỉ được giữ dưới dạng băm PBKDF2-SHA256.")

doc.add_heading("3.7. Ứng dụng web và điện thoại", 2)
para("Dashboard viết bằng HTML, JavaScript và Chart.js, không cần bước build. Trang gồm 4 thẻ số đo (thanh độ ẩm đất có vạch ngưỡng tưới hiện tại), "
     "khối máy bơm (trạng thái, luật đang áp dụng kèm giải thích, nút Tự động/Thủ công và Bật/Tắt bơm), biểu đồ lịch sử và nhật ký bơm. "
     "Khi gửi lệnh, trang đo thời gian tới khi dữ liệu từ thiết bị xác nhận trạng thái mới và hiện \"Thiết bị đã xác nhận sau X giây\".")
figure(s("dashboard_final.png"), "Dashboard web với dữ liệu thực nghiệm ngày 24–25/12/2026", 15.5)
para("Ứng dụng điện thoại là chính trang web đó, cài lên màn hình chính từ trình duyệt (\"Thêm vào màn hình chính\") nhờ web app manifest, nên không phải viết app riêng cho từng hệ điều hành. "
     "Backend trên laptop được đưa ra Internet bằng Cloudflare Tunnel (HTTPS), nên điện thoại dùng 4G vẫn truy cập được.")
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True
for n in ("app_iphone.png", "app_iphone_2.png"):
    if os.path.exists(s(n)): p.add_run().add_picture(s(n), width=Cm(5.5)); p.add_run("   ")
caption("Hình", "Ứng dụng trên khung màn hình điện thoại (390 × 844)")

# ====================== 4. TRIỂN KHAI ======================
doc.add_heading("3.8. Bảo mật", 2)
para("Ban đầu hệ thống dùng broker công cộng không mã hóa, không tài khoản: JWT chỉ bảo vệ đường app → backend, còn ai biết tên topic vẫn gửi thẳng được lệnh tới ESP32. "
     "Nhóm đã chuyển sang broker Mosquitto riêng chạy bằng Docker (infra/docker-compose.yml) với các biện pháp trong bảng dưới. "
     "Chứng chỉ, tài khoản MQTT và file cấu hình cho ESP32 do script infra/setup_broker.py sinh ra và không đưa lên Git.")
table([["Lớp", "Đã làm", "Còn lại / rủi ro"],
       ["Thiết bị", "Wi-Fi và tài khoản MQTT nằm trong secrets.h, broker.h, không đưa lên Git; bỏ lệnh cũ hơn 60 s; bơm có hẹn giờ cắt độc lập, lỗi cảm biến thì khóa bơm",
        "Chưa mã hóa flash: ai cầm được board có thể đọc ra mật khẩu"],
       ["MQTT", "Mosquitto riêng chỉ mở cổng TLS 8883 (TLS 1.2/1.3); ESP32 kiểm tra chứng chỉ broker bằng CA của nhóm theo tên agri-broker, không dùng setInsecure; "
        "mỗi thiết bị một tài khoản; ACL: thiết bị chỉ publish telemetry/event/status của chính mình và chỉ subscribe cmd của mình, backend chỉ đọc dữ liệu và gửi lệnh",
        "Broker chạy trên laptop nên ESP32 phải cùng mạng với laptop; CA tự ký; chế độ dự phòng broker công cộng vẫn không an toàn"],
       ["Backend, API", "Gửi lệnh bắt buộc JWT (HS256, hạn 12 giờ, so chữ ký bằng hmac.compare_digest); chạy công khai thì API đọc cũng cần JWT; "
        "mật khẩu băm PBKDF2-SHA256 (200.000 vòng, có salt); sai 5 lần trong 60 s thì khóa đăng nhập 60 s; bí mật sinh ngẫu nhiên",
        "Chưa thu hồi được token trước khi hết hạn; chỉ có một tài khoản quản trị"],
       ["Truy cập ngoài", "Cloudflare Tunnel: HTTPS, không phải mở cổng router",
        "Ai có link đều vào được trang đăng nhập"]], [2.6, 8.0, 5.4], "Biện pháp bảo mật theo lớp", size=10)
para("Kiểm tra ngày 27/12/2026 trên broker đang chạy (bảng dưới). ESP32 thật nối broker qua TLS bằng tài khoản esp32-garden, gửi dữ liệu và nhận lệnh từ app bình thường.")
table([["Thử", "Kết quả"],
       ["Kết nối cổng 1883 không mã hóa", "Broker không mở cổng này"],
       ["TLS nhưng không có tài khoản / sai mật khẩu", "Bị từ chối (Not authorized)"],
       ["TLS nhưng không có CA của nhóm", "Client từ chối: chứng chỉ tự ký không tin cậy"],
       ["Nói MQTT không mã hóa vào cổng 8883", "Không được trả lời"],
       ["esp32-garden gửi dữ liệu giả cho thiết bị khác", "Broker bỏ, backend không nhận"],
       ["esp32-garden tự gửi lệnh cmd", "Broker bỏ"],
       ["Lệnh gửi cho thiết bị khác", "esp32-garden không nhận được, chỉ nhận lệnh của mình"],
       ["Backend: đăng nhập sai 6 lần liên tiếp", "5 lần đầu 401, lần thứ 6 bị khóa (429), mật khẩu đúng cũng phải chờ"],
       ["Backend: gọi API đọc không có token (PROTECT_READ=1)", "401"]], [8.0, 8.0], "Kiểm tra bảo mật", size=10)

doc.add_heading("4. Triển khai và vận hành", 1)
table([["Thành phần", "Lệnh / cách chạy"],
       ["Firmware", "python firmware/make_real.py [--demo 0] [--sleep 1] [--public] → nạp firmware/garden/garden.ino bằng Arduino IDE hoặc arduino-cli; có broker.h thì nối broker riêng qua TLS"],
       ["Broker riêng + backend (Docker)", "cd infra; python setup_broker.py (lần đầu); docker compose up -d --build → broker TLS 8883, dashboard http://localhost:8000"],
       ["Backend + web (trong máy)", "run_demo_local.ps1 → http://localhost:8000 (tự dùng broker riêng nếu đã chạy setup_broker.py, -Public để dùng broker công cộng)"],
       ["Backend + tunnel công khai", "run_public.ps1 (in đường dẫn trycloudflare.com và mật khẩu ngẫu nhiên; nếu backend Docker đang chạy thì chỉ mở tunnel); dừng bằng stop_public.ps1"],
       ["Log Serial", "firmware/serial_log.ps1 ghi log kèm giờ vào firmware/logs/"],
       ["Kiểm thử thuật toán", "python simulator/test_dynamic_threshold.py; python tests/compare_logic.py"]], [4.4, 11.6], "Cách chạy các thành phần", size=11)
para(f"Mã nguồn: {REPO_URL}")

# ====================== 5. THỰC NGHIỆM ======================
doc.add_heading("5. Thực nghiệm trên mạch thật", 1)
para("Thực nghiệm làm ngày 24/12/2026 với firmware DEMO_MODE 1 (bơm tối đa 2 s, nghỉ 60 s). ESP32 kết nối hotspot 4G của điện thoại, laptop chạy backend, "
     "dashboard mở trên laptop và điện thoại. Số liệu lấy từ log Serial (có giờ của máy tính) và CSDL backend (giờ ESP32 lấy qua NTP; hai đồng hồ lệch khoảng 4 s). "
     "Video demo 2 phút 45 giây quay ngày 27/12/2026 trên broker riêng TLS (điều khiển từ điện thoại, lỗi cảm biến, tưới tự động, tắt/bật hotspot) "
     "nằm ở docs/video/demo_mach_that.mp4.")
table([["#", "Bài thử", "Cách làm", "Kết quả mong đợi"],
       ["T1", "Tưới tự động", "Rút cảm biến đất khỏi chậu, lau khô", "Bơm 2 s, nghỉ 60 s, lặp lại; cắm lại thì dừng"],
       ["T2", "Điều khiển từ xa", "Trên điện thoại: Thủ công → Bật/Tắt bơm", "Rơ-le đổi trong ≤ 5 s, app xác nhận"],
       ["T3", "Đứt dây cảm biến đất", "Rút dây AOUT", "S_SENSOR_FAULT, bơm bị khóa"],
       ["T4", "Hỏng DHT22", "Rút dây DHT22", "Sau 30 s S_SENSOR_FAULT"],
       ["T5", "Mất Wi-Fi", "Tắt hotspot, rút cảm biến đất, chờ ~3 phút, bật lại", "Bơm vẫn chạy; có mạng lại thì gửi bù đủ"]],
      [1.0, 3.2, 5.8, 6.0], "Kịch bản thực nghiệm", size=11)

doc.add_heading("5.1. T1 – Tưới tự động", 2)
para("Khi rút cảm biến, độ ẩm đất giảm từ khoảng 39 % xuống dưới 15 %. Luật R1_CRITICAL_DRY bật bơm lúc 22:25:43 (giờ log), "
     "R4_MAX_RUNTIME tắt đúng 2 s sau. Đất vẫn khô nhưng bơm chờ đủ 60 s nghỉ (R5_MIN_GAP), đến 22:26:45 mới bơm lần 2, tắt lúc 22:26:47. "
     "Cắm cảm biến lại vào đất ẩm 68 % thì hệ thống về R0_IDLE. Lần thử đầu tiên bơm không ra nước do dây nguồn bơm cắm lỏng; sau khi cắm lại, kết quả như trên.")
figure(f("t1_tuoi_tu_dong.png"), "T1: độ ẩm đất, ngưỡng tưới và các lần bơm (dữ liệu CSDL)")

doc.add_heading("5.2. T2 – Điều khiển từ xa", 2)
para("Từ app trên điện thoại (qua 4G và Cloudflare Tunnel), chuyển Thủ công rồi bật bơm 3 lần. Cả 6 lệnh đều tới ESP32 (log có dòng [CMD]); "
     "rơ-le đổi trạng thái trong cùng giây với lệnh. App hiện \"Thiết bị đã xác nhận sau khoảng 0,3 giây\" (lần đo trước đó 0,25 s), "
     "đạt yêu cầu NFR2 ≤ 5 s. Lần bật để nguyên thì bơm tự tắt sau 2 s (M_MAX_RUNTIME); các lần khác tắt bằng nút.")

doc.add_heading("5.3. T3 – Đứt dây cảm biến đất", 2)
para("Rút dây AOUT lúc 22:31:44: soil_raw về 0 và firmware báo S_SENSOR_FAULT ngay ở lần đọc đầu tiên (≤ 6 s). Ở chế độ Tự động bơm không chạy. "
     "Cắm lại lúc 22:32:52 thì về R0_IDLE. Một điểm cần lưu ý: khi đứt dây, dashboard hiện độ ẩm đất 100 % (raw 0 nhỏ hơn mốc ướt 816 nên bị kẹp ở 100 %), "
     "dù bơm vẫn bị khóa đúng. Sau thực nghiệm, nhóm đã sửa dashboard: khi luật là S_SENSOR_FAULT và độ ẩm bị kẹp ở 100 % thì hiện \"Lỗi\" thay cho con số.")

doc.add_heading("5.4. T4 – Hỏng DHT22", 2)
para("Rút dây DHT22 lúc 22:35:46, firmware báo lỗi đọc mỗi chu kỳ và giữ giá trị cuối (21,1 °C, 71 %). Đúng 30 s sau (22:36:16) chuyển S_SENSOR_FAULT. "
     "Cắm lại thì lần đọc kế tiếp (22:36:53, 21,3 °C, 72 %) hết lỗi. Lúc thử đất đang ẩm nên bài này chứng minh khả năng phát hiện lỗi, "
     "còn việc khóa bơm khi đất khô được kiểm ở T3 với cùng luật S_SENSOR_FAULT.")

doc.add_heading("5.5. T5 – Mất Wi-Fi", 2)
para("Lần thử thứ nhất (22:48–22:51) bơm vẫn tự chạy 2 lần khi mất mạng và dữ liệu được gửi bù, nhưng mất đúng 1 bản ghi: bản ghi lúc bật bơm lần đầu. "
     "Nguyên nhân là hotspot vừa tắt, ESP32 chưa biết đã mất kết nối nên gửi bản ghi vào kết nối TCP đã chết; thư viện báo thành công nên bản ghi bị xóa khỏi đệm. "
     "Nhóm sửa bằng cơ chế gửi lại 3 bản ghi gần nhất (mục 3.3) và chạy lại.")
para("Lần thử thứ hai: mất kết nối từ 22:54:38 đến 22:58:10 (3 phút 32 giây). Trong thời gian đó bơm vẫn tự chạy lúc 22:54:51 và 22:55:53, "
     "cách nhau đúng 60 s; bộ đệm tăng tới 37 bản ghi. Khi có mạng lại, ESP32 gửi lại 3 bản ghi gần nhất rồi gửi bù toàn bộ đệm. "
     "CSDL có 48 bản ghi liên tục từ 22:54:05 đến 22:58:35, không có khoảng trống nào lớn hơn 8 s, và nhật ký bơm có đủ 4 dòng bật/tắt. "
     "Ở lần này ESP32 phát hiện mất mạng trước khi bơm bật, nên chưa tái hiện được đúng tình huống mất bản ghi như lần đầu; "
     "cơ chế gửi lại và chống trùng đã được kiểm riêng (gửi một sự kiện 2 lần, CSDL chỉ lưu 1 dòng).")
figure(f("t5_mat_wifi.png"), "T5: bơm vẫn chạy khi mất Wi-Fi; số bản ghi chờ gửi trong bộ đệm")

doc.add_heading("5.6. Tổng hợp", 2)
table([["#", "Bài thử", "Kết quả đo", "Đánh giá"],
       ["T1", "Tưới tự động", "2 lần bơm, mỗi lần 2,0 s, cách nhau 60 s", "Đạt"],
       ["T2", "Điều khiển từ xa", "6/6 lệnh tới; xác nhận ≈ 0,3 s; tự tắt sau 2 s", "Đạt"],
       ["T3", "Đứt dây cảm biến đất", "Phát hiện ở lần đọc đầu (≤ 6 s), bơm bị khóa", "Đạt"],
       ["T4", "Hỏng DHT22", "Khóa sau đúng 30 s; tự hết lỗi khi cắm lại", "Đạt"],
       ["T5", "Mất Wi-Fi 3,5 phút", "Bơm vẫn chạy 2 lần; gửi bù 37 bản ghi, không mất", "Đạt (sau khi sửa)"],
       ["TLS", "Broker riêng TLS + ACL (27/12)", "ESP32 nối TLS, lệnh tới ngay; các kiểu truy cập trái phép ở mục 3.8 đều bị chặn", "Đạt"]], [1.0, 3.6, 8.4, 3.0], "Kết quả thực nghiệm")

doc.add_heading("5.7. Lỗi phát hiện nhờ chạy trên mạch thật", 2)
bullet([("Mất bản ghi khi vừa rớt Wi-Fi", True), (" (T5 lần 1): sửa bằng gửi lại 3 bản ghi gần nhất và chống trùng ở backend.", False)])
bullet([("Bơm chạy 5 s thay vì 2 s", True), (": khi thử Deep Sleep, hotspot có Wi-Fi nhưng không có Internet, lệnh kết nối MQTT (phân giải tên miền, mở TCP) chặn vòng lặp vài giây "
        "nên luật R4 chạy trễ. Lỗi này có cả ở chế độ thường. Sửa bằng hẹn giờ esp_timer cắt rơ-le đúng hạn, độc lập với vòng lặp.", False)])
bullet([("Lệnh dồn dập", True), (": các lệnh bấm trong lúc thiết bị ngủ hoặc mất mạng được broker giữ lại và đẩy xuống cùng lúc. Sửa bằng cách gắn thời điểm gửi và bỏ lệnh cũ hơn 60 s.", False)])
bullet([("Lần thử MQTT đầu tiên sau khởi động bị chờ 5 s", True), (" do biến đếm giờ khởi tạo bằng 0; sửa để thử ngay.", False)])

# ====================== 6. DEEP SLEEP ======================
doc.add_heading("6. Deep Sleep và năng lượng", 1)
doc.add_heading("6.1. Thiết kế", 2)
para("Chế độ Deep Sleep bật bằng LOW_POWER 1 khi biên dịch (python make_real.py --sleep 1). Mỗi chu kỳ ESP32 thức dậy, đo, ra quyết định, "
     "nối Wi-Fi và MQTT, gửi dữ liệu, chờ thêm 1 s để nhận lệnh, rồi ngủ (demo 60 s, thật 5 phút). Các điểm chính:")
bullet("Bộ đệm, thời điểm bơm bật/tắt (cho luật R5), giờ NTP và mã client lưu trong RTC RAM nên còn nguyên sau mỗi lần ngủ.")
bullet("Đồng hồ thời gian chạy được nối liên tục qua các lần ngủ và chỉnh lại theo đồng hồ RTC, để luật R4/R5 và timestamp vẫn đúng.")
bullet("Chân rơ-le được giữ ở mức TẮT trong lúc ngủ (gpio_hold_en), không để thả nổi.")
bullet("Ngắt MQTT chủ động trước khi ngủ nên broker không phát Last Will; nhớ kênh và BSSID Wi-Fi để lần sau kết nối nhanh hơn. "
       "Bản tin status kèm sleep_s để backend chờ đủ 2 chu kỳ ngủ mới báo mất tín hiệu.")
bullet("MQTT dùng phiên bền (cleanSession = false) với mã client cố định: lệnh gửi lúc thiết bị ngủ được broker giữ và giao ở lần thức sau.")
bullet("Không ngủ khi đang ở chế độ Thủ công hoặc đang bơm, để lệnh thủ công vẫn phản hồi ngay. Mạng không lên trong 12 s (30 s nếu chưa có giờ NTP) thì vẫn ngủ, dữ liệu giữ trong đệm.")
doc.add_heading("6.2. Kết quả trên mạch (cấp nguồn USB)", 2)
para("Đo với thời gian ngủ 15 s, trong 29 chu kỳ liên tiếp, thời gian thức có trung vị 4,9 s, trung bình 6,5 s, nhỏ nhất 3,4 s, lớn nhất 14,4 s; "
     "28 chu kỳ gửi được dữ liệu, 1 chu kỳ không vào được mạng và giữ bản ghi trong đệm để gửi ở chu kỳ sau. Thời gian thức dao động chủ yếu do thời gian vào Wi-Fi. "
     "Lệnh gửi lúc thiết bị đang ngủ được nhận ở lần thức kế tiếp (khoảng 7 s sau khi gửi). Mất mạng trong lúc ngủ: bộ đệm giữ qua nhiều chu kỳ và gửi bù khi có mạng.")
para("Ngày 27/12/2026 chạy lại bản Deep Sleep với broker riêng qua TLS (ngủ 60 s, hotspot 4G): mỗi lần thức chỉ 2,5–3,2 s dù phải bắt tay TLS, "
     "lệnh gửi lúc thiết bị ngủ vẫn tới ở lần thức sau. Lần thử này phát hiện lệnh bấm ngay sau khi thiết bị vừa ngủ tới nơi đã gần 60 s tuổi và có thể bị bỏ "
     "(nhất là khi đồng hồ laptop lệch); nhóm đã nới ngưỡng bỏ lệnh của bản Deep Sleep thành thời gian ngủ + 30 s và thử lại: lệnh 71 s tuổi được thực hiện.")
figure(f("deep_sleep_thuc.png"), "Thời gian thức mỗi chu kỳ Deep Sleep (ngủ 15 s)")
doc.add_heading("6.3. Deep Sleep có thật sự tiết kiệm điện?", 2)
para("Thức dậy không miễn phí: mỗi lần thức ESP32 phải khởi động lại, nối lại Wi-Fi (quét kênh, xác thực, DHCP), mở kết nối MQTT rồi mới gửi được, "
     "mất trung bình 6,5 s ở dòng khoảng 120 mA, tức khoảng 780 mA·s mỗi lần. Nếu luôn thức, ESP32 giữ kết nối Wi-Fi ở chế độ modem-sleep và tốn khoảng 30–50 mA. "
     "Gọi T là thời gian ngủ, dòng trung bình khi dùng Deep Sleep là (780 + 0,02·T) / (T + 6,5) mA. Cho bằng dòng luôn thức thì được điểm hòa vốn T ≈ 9 s (so với 50 mA) "
     "đến T ≈ 20 s (so với 30 mA). Nghĩa là ngủ ngắn hơn khoảng 10–20 s thì Deep Sleep còn tốn điện hơn luôn thức.")
para("Bản thử ban đầu ngủ 15 s, cho dòng trung bình khoảng 36 mA, gần như không tiết kiệm. Nhóm đã đổi bản demo sang ngủ 60 s (khoảng 12 mA); "
     "bản thật ngủ 5 phút theo NFR1, khoảng 2,6 mA. Bộ đệm 80 bản ghi với chu kỳ 60 s vẫn giữ được 80 phút dữ liệu khi mất mạng.")
figure(f("deep_sleep_nang_luong.png"), "Dòng trung bình ước tính theo thời gian ngủ và điểm hòa vốn")
doc.add_heading("6.4. Ước tính tuổi pin", 2)
para("Nhóm chưa có pin và đồng hồ đo dòng, nên các số dưới đây là ước tính: dòng khi thức khoảng 120 mA, khi ngủ khoảng 20 µA, luôn thức khoảng 50 mA (theo datasheet ESP32); "
     "thời gian thức lấy từ đo đạc ở mục 6.2; pin giả định 2 cell 18650 mắc song song (khoảng 5200 mAh), bỏ qua hiệu suất bộ ổn áp.")
table([["Cấu hình", "Dòng trung bình", "Tuổi pin ước tính"],
       ["Luôn thức (CPU + Wi-Fi modem-sleep)", "≈ 50 mA", "≈ 4 ngày"],
       ["Ngủ 5 phút, board DevKit hiện tại (ổn áp AMS1117, đèn nguồn, cảm biến đất luôn cấp điện, khoảng 15 mA)", "≈ 18 mA", "≈ 12 ngày"],
       ["Ngủ 5 phút, mạch tối giản, ngắt nguồn cảm biến khi ngủ", "≈ 2,6 mA", "≈ 2,8 tháng"],
       ["Ngủ 15 phút, mạch tối giản", "≈ 0,9 mA", "≈ 8 tháng"]], [9.0, 3.4, 3.6], "Ước tính tuổi pin")
para("Muốn vừa giữ chu kỳ đo 5 phút (NFR1) vừa đạt 6 tháng thì phải giảm năng lượng mỗi lần thức: dùng IP tĩnh và nhớ kênh Wi-Fi để thức khoảng 2 s, "
     "hoặc đo mỗi 5 phút nhưng chỉ bật Wi-Fi gửi gộp mỗi 15 phút (đổi lại dữ liệu và lệnh trễ hơn). Nhóm chưa làm hai cách này.")
para("Kết luận: Deep Sleep chạy đúng về chức năng, nhưng với board DevKit hiện tại chưa thể đạt 6 tháng; cần mạch tối giản và giảm thời gian thức. "
     "Ngoài ra bơm luôn cần nguồn ngoài, và Deep Sleep làm lệnh thủ công trễ tới một chu kỳ ngủ, mâu thuẫn với NFR2. "
     "Hướng hợp lý là tách thành nút cảm biến chạy pin (ngủ sâu) và nút bơm cắm điện (luôn thức). Bản firmware dùng khi demo để LOW_POWER 0.")

# ====================== 7. ĐÁNH GIÁ ======================
doc.add_heading("7. Đánh giá", 1)
table([["Yêu cầu", "Kết quả", "Ghi chú"],
       ["FR1 Giám sát 4 thông số", "Đạt", "Dashboard và app điện thoại, mạch thật"],
       ["FR2 Ngưỡng động", "Đạt", "8 test; C++ khớp Python trên 30.000 ca"],
       ["FR3 Tự động tại biên", "Đạt", "T1, T5: bơm vẫn chạy khi mất mạng"],
       ["FR4 Điều khiển từ xa", "Đạt", "T2"],
       ["FR5 Lịch sử, nhật ký theo luật", "Đạt", "Chưa có dữ liệu nhiều ngày để xem biểu đồ tuần/tháng"],
       ["FR6 Cảnh báo", "Đạt", "Đất khô, nhiệt độ cao, mất tín hiệu; lỗi cảm biến qua luật S_SENSOR_FAULT"],
       ["NFR1 Chu kỳ 5 phút", "Có cấu hình", "Thực nghiệm dùng 6 s; chưa chạy dài với DEMO_MODE 0"],
       ["NFR2 Lệnh ≤ 5 s", "Đạt", "≈ 0,3 s"],
       ["NFR3 Đệm ≥ 60 phút", "Một phần", "Dung lượng đủ (80 bản ghi); mới thử mất mạng 3,5 phút; đệm trong RAM/RTC, mất khi mất điện"],
       ["NFR4 Pin ≥ 6 tháng", "Một phần", "Deep Sleep chạy trên mạch; ước tính 2,8 tháng với chu kỳ 5 phút; chưa có pin để đo"],
       ["NFR5 IP65, 50 °C", "Chưa làm", "Chạy trong nhà"],
       ["NFR6 Bảo mật", "Đạt", "MQTT qua TLS 8883 + tài khoản + ACL; JWT; mật khẩu băm, khóa khi sai nhiều; bí mật không lên Git. Broker mới chạy trên laptop"]], [5.0, 2.8, 8.2], "Đánh giá theo yêu cầu", size=11)
para("Hạn chế khác: mới thử với một chậu cây trong thời gian ngắn, chưa đo được lượng nước tiết kiệm so với tưới theo giờ; "
     "hiệu chuẩn cảm biến đất làm trong không khí và nước; broker riêng chạy trên laptop nên ESP32 phải cùng mạng với laptop, và dùng CA tự ký.")

# ====================== 8. KẾT LUẬN ======================
doc.add_heading("8. Kết luận và hướng phát triển", 1)
para("Nhóm đã xây dựng một hệ thống tưới cây IoT đủ 4 lớp và chạy được trên phần cứng thật. Điểm chính của đề tài là ngưỡng tưới thay đổi theo thời tiết "
     "và việc ra quyết định ngay trên ESP32: thực nghiệm cho thấy bơm vẫn tưới đúng luật khi mất mạng hơn 3 phút và dữ liệu được gửi bù đầy đủ. "
     "Chạy trên mạch thật cũng giúp tìm ra ba lỗi không thấy được trên mô phỏng (mất bản ghi khi rớt mạng, bơm chạy quá giờ khi mạng treo, lệnh dồn), và nhóm đã sửa cả ba.")
para("Hướng phát triển:", bold=True).paragraph_format.keep_with_next = True
bullet("Đưa broker lên máy chủ có tên miền và chứng chỉ thật (thay CA tự ký), để ESP32 không phải cùng mạng với laptop.")
bullet("Lưu bộ đệm vào flash để không mất khi mất điện; chạy dài ngày với thông số thật (5 phút).")
bullet("Tách nút cảm biến chạy pin (Deep Sleep) và nút bơm cắm điện; đo dòng tiêu thụ thực tế.")
bullet("Hiệu chuẩn cảm biến đất trong đất thật, chỉnh hệ số ngưỡng theo loại cây; thêm dự báo thời tiết để hoãn tưới khi sắp mưa.")
bullet("Hộp chống nước, chạy thử ngoài trời; so sánh lượng nước với tưới theo giờ.")

doc.add_heading("Phân công công việc", 1)
table([["Thành viên", "MSSV", "Nhiệm vụ"],
       ["Nguyễn Đình Đăng Dương", "20230022", "Backend, CSDL, JWT"],
       ["Hoàng Minh Khôi", "20230042", "Firmware ESP32, thuật toán, lắp phần cứng, thực nghiệm"],
       ["Nguyễn Thanh Tú", "20230075", "Web dashboard, cảnh báo"],
       ["Nguyễn Ngọc Toàn", "20230073", "Broker, chi phí, báo cáo"]], [5.2, 2.6, 8.2], "Phân công")

doc.add_heading("Tài liệu tham khảo", 1)
for r in ["Espressif Systems, ESP32 Series Datasheet và ESP-IDF Programming Guide (Sleep Modes, esp_timer).",
          "OASIS, MQTT Version 3.1.1 Specification, 2014.",
          "Aosong, DHT22 (AM2302) Datasheet; ROHM, BH1750FVI Datasheet.",
          "Tài liệu FastAPI (fastapi.tiangolo.com), paho-mqtt, PubSubClient, ArduinoJson.",
          "Đề bài và tài liệu thực hành học phần IT4735 – IoT và ứng dụng."]:
    numbered(r)

doc.save(OUT)
print("Đã lưu", OUT, f"- {n_fig} hình, {n_tab} bảng", "(có ảnh mạch thật)" if PHOTO else "(chưa có ảnh mạch thật)")
