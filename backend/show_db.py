"""In nội dung CSDL SQLite thật (bảng readings, events) dạng bảng, để chụp màn hình làm bằng chứng lớp CSDL.
Chạy: python show_db.py [đường_dẫn_agri.db] [số_dòng]   (mặc định: agri.db cạnh file này, 8 dòng)"""
import datetime, os, sqlite3, sys
db = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "agri.db")
n = int(sys.argv[2]) if len(sys.argv) > 2 else 8
con = sqlite3.connect(db)
t = lambda ts: datetime.datetime.fromtimestamp(ts).strftime("%d/%m %H:%M:%S")
total = con.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
print(f"SQLite: {os.path.basename(db)} | bang readings: {total} dong | {n} dong moi nhat")
print(f"{'thoi gian':<15}{'thiet bi':<13}{'T(C)':>6}{'RH(%)':>7}{'dat(%)':>8}{'lux':>8}{'bom':>5}  {'che do':<8}{'luat':<20}{'nguong':>7}")
for r in con.execute("SELECT ts,device,temp,hum,soil,lux,pump,mode,rule,thr FROM readings ORDER BY ts DESC LIMIT ?", (n,)):
    ts, dev, temp, hum, soil, lux, pump, mode, rule, thr = r
    print(f"{t(ts):<15}{dev:<13}{temp:>6.1f}{hum:>7.1f}{soil:>8.1f}{lux:>8.0f}{('BAT' if pump else 'TAT'):>5}  {mode:<8}{(rule or ''):<20}{('-' if thr is None else f'{thr:.1f}'):>7}")
print(f"\nbang events (lan bat/tat bom, kem luat):")
print(f"{'thoi gian':<15}{'thiet bi':<13}{'bom':>5}  {'che do':<8}{'luat':<20}{'dat(%)':>8}{'nguong':>7}")
for r in con.execute("SELECT ts,device,pump,mode,rule,soil,thr FROM events ORDER BY ts DESC LIMIT ?", (n,)):
    ts, dev, pump, mode, rule, soil, thr = r
    print(f"{t(ts):<15}{dev:<13}{('BAT' if pump else 'TAT'):>5}  {mode:<8}{(rule or ''):<20}{soil:>8.1f}{('-' if thr is None else f'{thr:.1f}'):>7}")
