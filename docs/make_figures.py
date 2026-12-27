"""Vẽ biểu đồ kết quả thực nghiệm từ dữ liệu thật (CSDL backend + log Serial), lưu vào docs/figures/.
Chạy: python make_figures.py   (Windows Python, cần matplotlib). Không bịa số: thiếu dữ liệu thì bỏ qua hình đó."""
import datetime as dt, os, re, sqlite3, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as md
sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
BTL = os.path.dirname(HERE)
DB = os.path.join(BTL, "backend", "agri.db")
LOGS = os.path.join(BTL, "firmware", "logs")
OUT = os.path.join(HERE, "figures")
os.makedirs(OUT, exist_ok=True)
DAY = dt.date(2026, 12, 24)
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
BLUE, ORANGE, RED, GREY = "#2f6db5", "#e08a1e", "#c00000", "#888888"

def t(hms, day=DAY):
    return dt.datetime.combine(day, dt.time(*map(int, hms.split(":"))))

def readings(a, b):
    db = sqlite3.connect(DB)
    q = "SELECT ts, soil, pump, thr FROM readings WHERE device='esp32-garden' AND ts BETWEEN ? AND ? ORDER BY ts"
    return [(dt.datetime.fromtimestamp(r[0]), r[1], r[2], r[3]) for r in db.execute(q, (int(a.timestamp()), int(b.timestamp())))]

def serial(name, day=DAY):
    rows = []
    for line in open(os.path.join(LOGS, name), encoding="utf-8", errors="replace"):
        m = re.match(r"\ufeff?(\d\d:\d\d:\d\d) (.*)", line.strip())
        if m: rows.append((t(m.group(1), day), m.group(2)))
    return rows

def pump_spans(a, b):
    """Giờ bật/tắt bơm lấy từ bảng events (cùng đồng hồ ESP32 với bảng readings)."""
    db = sqlite3.connect(DB)
    q = "SELECT ts, pump FROM events WHERE device='esp32-garden' AND ts BETWEEN ? AND ? ORDER BY ts"
    spans, on = [], None
    for ts, p in db.execute(q, (int(a.timestamp()), int(b.timestamp()))):
        x = dt.datetime.fromtimestamp(ts)
        if p: on = x
        elif on: spans.append((on, x)); on = None
    return spans

def soil_axis(ax, rows, spans, title):
    ax.plot([r[0] for r in rows], [r[1] for r in rows], color=BLUE, lw=2, marker="o", ms=3, label="Độ ẩm đất (%)")
    thr = [r for r in rows if r[3] is not None]
    if thr: ax.plot([r[0] for r in thr], [r[3] for r in thr], color=ORANGE, lw=1.5, ls="--", label="Ngưỡng tưới (%)")
    for i, (a, b) in enumerate(spans):
        ax.axvspan(a, b + dt.timedelta(seconds=1), color=RED, alpha=0.25, label="Bơm bật" if i == 0 else None)
    ax.set_ylim(-5, 105); ax.set_ylabel("%"); ax.set_title(title, loc="left", fontweight="bold")
    ax.xaxis.set_major_locator(md.SecondLocator(bysecond=[0, 30])); ax.xaxis.set_major_formatter(md.DateFormatter("%H:%M:%S"))
    ax.grid(axis="y", color="#e5e5e5")
    ax.legend(loc="lower right", fontsize=9, frameon=False)

# Hình 1: T1 tưới tự động (log 22:11, bơm 2 s, nghỉ 60 s)
log = serial("serial_20261224_221156.txt")
a, b = t("22:25:00"), t("22:28:00")
rows = readings(a, b)
spans = pump_spans(a, b)
if rows:
    fig, ax = plt.subplots(figsize=(9, 3.6))
    soil_axis(ax, rows, spans, "T1 – Tưới tự động: rút cảm biến khỏi đất (mạch thật, 24/12/2026)")
    for (s0, s1) in spans: ax.annotate(f"bật {(s1 - s0).seconds} s", (s0, 50), fontsize=9, color=RED)
    if len(spans) >= 2:
        gap = (spans[1][0] - spans[0][1]).seconds
        ax.annotate("", xy=(spans[1][0], 60), xytext=(spans[0][1], 60), arrowprops=dict(arrowstyle="<->", color=GREY))
        ax.text(spans[0][1] + (spans[1][0] - spans[0][1]) / 2, 63, f"nghỉ {gap} s (R5)", ha="center", fontsize=9, color="#444")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "t1_tuoi_tu_dong.png"), dpi=170); plt.close(fig)
    print("t1:", len(rows), "điểm,", [(x.strftime('%T'), y.strftime('%T')) for x, y in spans])

# Hình 2: T5 mất Wi-Fi (log 22:53): độ ẩm đất + bơm, và số bản ghi trong bộ đệm
log = serial("serial_20261224_225316.txt")
a, b = t("22:54:00"), t("22:59:00")
rows = readings(a, b)
spans = pump_spans(a, b)
buf = [(ts, int(re.search(r"\d+", m).group())) for ts, m in log if m.startswith("[BUFFER]") and a <= ts <= b]
conn = [ts for ts, m in log if m.startswith("[MQTT] connected") and a <= ts <= b]
if rows and buf:
    first_buf = min(ts for ts, _ in buf)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 5.4), sharex=True, gridspec_kw={"height_ratios": [3, 2]})
    soil_axis(ax1, rows, spans, "T5 – Mất Wi-Fi: bơm vẫn tự chạy, dữ liệu gửi bù (mạch thật, 24/12/2026)")
    for ax in (ax1, ax2):
        ax.axvspan(first_buf, conn[0] if conn else b, color=GREY, alpha=0.12)
    ax1.text(first_buf + dt.timedelta(seconds=5), 92, "mất kết nối", fontsize=9, color="#444")
    bx = [first_buf - dt.timedelta(seconds=1)] + [x for x, _ in buf] + ([conn[0] + dt.timedelta(seconds=1)] if conn else [])
    by = [0] + [y for _, y in buf] + ([0] if conn else [])
    ax2.step(bx, by, where="post", color=BLUE, lw=2)
    ax2.set_ylabel("bản ghi chờ gửi"); ax2.grid(axis="y", color="#e5e5e5")
    if conn: ax2.annotate(f"nối lại {conn[0]:%H:%M:%S}\ngửi bù {max(by)} bản ghi", (conn[0], max(by) * 0.6), fontsize=9, ha="right", color=RED)
    ax2.xaxis.set_major_locator(md.MinuteLocator()); ax2.xaxis.set_major_formatter(md.DateFormatter("%H:%M"))
    ax2.text(0.01, 0.92, "đệm: theo giờ log Serial (lệch ~4 s so với giờ ESP32)", transform=ax2.transAxes, ha="left", va="top", fontsize=8, color=GREY)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "t5_mat_wifi.png"), dpi=170); plt.close(fig)
    print("t5:", len(rows), "điểm, đệm tối đa", max(by), ", bơm", [(x.strftime('%T'), y.strftime('%T')) for x, y in spans])

# Hình 3: Deep Sleep, thời gian thức mỗi lần (log 00:12, 25/12/2026)
log = serial("serial_20261225_001242.txt", dt.date(2026, 12, 25))
aw = []
for ts, m in log:
    r = re.match(r"\[SLEEP\] lan (\d+): thuc ([\d.]+) s, (.*?), dem", m)
    if r: aw.append((int(r.group(1)), float(r.group(2)), "KHONG" in r.group(3)))
aw = [x for x in aw if x[0] <= 28]                              # lan 0..28: trước khi bạn thử tắt hotspot/bấm lệnh
if aw:
    ok = sorted(x[1] for x in aw if not x[2])
    med = ok[len(ok) // 2]
    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.bar([x[0] for x in aw], [x[1] for x in aw], color=[GREY if x[2] else BLUE for x in aw])
    ax.axhline(med, color=ORANGE, ls="--", lw=1.5); ax.text(1.0, 1.02, f"- - trung vị {med:.1f} s", transform=ax.transAxes, ha="right", va="bottom", color=ORANGE, fontsize=9)
    ax.set_xlabel("lần thức"); ax.set_ylabel("thời gian thức (s)")
    ax.set_title("Deep Sleep: thời gian thức mỗi chu kỳ (ngủ 15 s; xám = không vào được mạng)", loc="left", fontweight="bold")
    ax.grid(axis="y", color="#e5e5e5")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "deep_sleep_thuc.png"), dpi=170); plt.close(fig)
    print("sleep:", len(aw), "lần, có mạng", len(ok), ", trung vị", med, ", min", ok[0], ", max", ok[-1], ", mất mạng", sum(x[2] for x in aw))

# Hình 4: mô hình năng lượng Deep Sleep (ƯỚC TÍNH, chưa đo dòng): dòng trung bình theo thời gian ngủ
# Thức: AWAKE_S giây ở I_AWAKE (Wi-Fi), ngủ: I_SLEEP. Luôn thức: I_ON (CPU 240 MHz + Wi-Fi modem-sleep, khoảng 30-70 mA).
AWAKE_S, I_AWAKE, I_SLEEP = 6.5, 120.0, 0.02                   # 6,5 s = trung bình đo trên mạch (29 chu kỳ)
q_wake = AWAKE_S * I_AWAKE                                       # mA.s mỗi lần thức
avg = lambda T: (q_wake + I_SLEEP * T) / (T + AWAKE_S)
Ts = [5 * 1.1 ** k for k in range(70) if 5 * 1.1 ** k <= 1200]
fig, ax = plt.subplots(figsize=(9, 3.8))
ax.plot(Ts, [avg(T) for T in Ts], color=BLUE, lw=2.2, label="Deep Sleep (thức 6,5 s / chu kỳ)")
for i_on, ls in ((30, ":"), (50, "--")):
    ax.axhline(i_on, color=ORANGE, ls=ls, lw=1.5, label=f"Luôn thức ≈ {i_on} mA")
    be = (q_wake - AWAKE_S * i_on) / (i_on - I_SLEEP)
    ax.axvline(be, color=GREY, ls=ls, lw=1); ax.text(be * 1.05, 95, f"hòa vốn ≈ {be:.0f} s", fontsize=9, color="#444")
for T, lab in ((15, "15 s (bản thử cũ)"), (60, "60 s (demo mới)"), (300, "5 phút (thật)")):
    ax.plot(T, avg(T), "o", color=RED)
    if T == 15:   # tránh đè lên đường 50 mA: đặt chữ vào chỗ trống phía trên, kẻ mũi tên chỉ điểm
        ax.annotate(f"{lab}\n{avg(T):.1f} mA", (T, avg(T)), xytext=(24, 72), fontsize=9, color=RED, arrowprops=dict(arrowstyle="->", color=RED, lw=1))
    else:
        ax.annotate(f"{lab}\n{avg(T):.1f} mA", (T, avg(T)), textcoords="offset points", xytext=(6, 8), fontsize=9, color=RED)
ax.set_xscale("log"); ax.set_ylim(0, 110); ax.set_xlabel("thời gian ngủ mỗi chu kỳ (s, thang log)"); ax.set_ylabel("dòng trung bình của ESP32 (mA)")
ax.set_title("Ước tính: Deep Sleep chỉ tiết kiệm khi ngủ đủ lâu (chưa đo dòng thật)", loc="left", fontweight="bold")
ax.grid(color="#e5e5e5"); ax.legend(fontsize=9, frameon=False, loc="upper right")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "deep_sleep_nang_luong.png"), dpi=170); plt.close(fig)
print("năng lượng: 15 s ->", round(avg(15), 1), "mA; 60 s ->", round(avg(60), 1), "mA; 300 s ->", round(avg(300), 2), "mA; 600 s ->", round(avg(600), 2), "; 900 s ->", round(avg(900), 2))
