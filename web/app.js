// Dashboard Smart Agriculture. Thăm dò nhẹ: /api/latest mỗi 3 giây; biểu đồ (đã gộp điểm ở server) mỗi 30 giây.
const $ = id => document.getElementById(id);
const RULES = {
  R0_IDLE: "Đất đủ ẩm, chưa cần tưới",
  R1_CRITICAL_DRY: "Đất cực khô (dưới 15%): tưới khẩn cấp",
  R2_DYNAMIC_ON: "Đất khô hơn ngưỡng động: bật bơm",
  R2_DYNAMIC_KEEP: "Đang tưới, chưa đạt ngưỡng",
  R3_REACHED_TARGET: "Đã vượt ngưỡng + 5%: tắt bơm",
  R4_MAX_RUNTIME: "Chạy quá thời gian tối đa: tắt bơm",
  R5_MIN_GAP: "Đất khô nhưng chưa đủ thời gian nghỉ: chờ",
  R6_AVOID_NOON_SUN: "Nắng gắt: hoãn tưới",
  M_MANUAL: "Điều khiển thủ công",
  M_MAX_RUNTIME: "Bơm thủ công quá thời gian tối đa: tự tắt",
  S_SENSOR_FAULT: "Lỗi cảm biến: tắt bơm để an toàn"
};
// Token lưu trong localStorage để mở lại app trên điện thoại không phải đăng nhập lại (tới khi token hết hạn).
const tokenExp = t => { try { return JSON.parse(atob(t.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))).exp * 1000; } catch { return 0; } };
const saveToken = t => { token = t; t ? localStorage.setItem("agri_token", t) : localStorage.removeItem("agri_token"); };
let token = localStorage.getItem("agri_token"), device = null, hours = 24, last = null, pending = null, envChart, soilChart, lastChartKey = "";

const fmt = t => new Date(t * 1000).toLocaleString("vi-VN");
const num = (v, d = 1) => v == null ? "–" : Number(v).toFixed(d);
// Gửi kèm token nếu đã đăng nhập (backend có thể bật PROTECT_READ: đọc dữ liệu cũng cần JWT)
async function api(path, opt = {}) {
  const headers = { ...(opt.headers || {}) };
  if (token && !headers.Authorization) headers.Authorization = "Bearer " + token;
  const r = await fetch(path, { ...opt, headers });
  if (!r.ok) { const e = new Error(r.status); try { e.detail = (await r.json()).detail; } catch {} throw e; }
  return r.json();
}

// ---------- đăng nhập / lệnh ----------
if (token && tokenExp(token) < Date.now()) saveToken(null);
$("loginBtn").onclick = () => token ? (saveToken(null), refreshControls()) : $("loginDlg").showModal();
// Nút Hủy là type="button": nhấn Enter trong ô mật khẩu sẽ gửi form, không bị hiểu nhầm là Hủy.
$("loginCancel").onclick = () => $("loginDlg").close();
$("loginForm").onsubmit = async e => {
  e.preventDefault();
  try {
    const r = await api("/api/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ username: $("u").value, password: $("p").value }) });
    saveToken(r.token); $("p").value = ""; $("loginMsg").textContent = ""; $("loginDlg").close(); refreshControls(); poll(); loadHeavy(true);
  } catch (e) { $("loginMsg").textContent = e.message === "429" ? (e.detail || "Sai quá nhiều lần, thử lại sau.") : "Sai tài khoản hoặc mật khẩu"; }
};
async function sendCmd(body) {
  if (!token || !device) return;
  const t0 = performance.now();
  try {
    await api("/api/cmd", { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + token }, body: JSON.stringify({ device, ...body }) });
    pending = { body, t0 }; $("cmdMsg").textContent = "Đã gửi lệnh, chờ thiết bị xác nhận…";
    poll();
  } catch (e) { $("cmdMsg").textContent = e.message === "401" ? "Phiên đăng nhập hết hạn, hãy đăng nhập lại." : "Gửi lệnh thất bại."; if (e.message === "401") { saveToken(null); refreshControls(); } }
}
document.querySelectorAll(".seg button").forEach(b => b.onclick = () => sendCmd({ mode: b.dataset.mode }));
$("pumpOn").onclick = () => sendCmd({ pump: true });
$("pumpOff").onclick = () => sendCmd({ pump: false });

function refreshControls() {
  const manual = last && last.mode === "manual";
  $("loginBtn").textContent = token ? "Đăng xuất" : "Đăng nhập";
  document.querySelectorAll(".seg button").forEach(b => { b.disabled = !token || !device; b.classList.toggle("on", !!last && last.mode === b.dataset.mode); });
  $("pumpOn").disabled = $("pumpOff").disabled = !token || !manual;
  if (!pending) $("cmdMsg").textContent = !token ? "Cần đăng nhập để điều khiển." : manual ? "Chế độ thủ công: bạn điều khiển bơm." : "Chế độ tự động: thiết bị tự quyết định. Chuyển sang Thủ công để bật/tắt bơm.";
}

// ---------- dữ liệu ----------
function render(d) {
  last = d;
  // Đứt dây cảm biến đất: raw về 0 nên bị kẹp thành 100 %. Khi firmware báo lỗi cảm biến thì không hiện con số sai đó
  const soilFault = d.rule === "S_SENSOR_FAULT" && d.soil >= 99.9;
  $("vTemp").textContent = num(d.temp); $("vHum").textContent = num(d.hum, 0); $("vSoil").textContent = soilFault ? "Lỗi" : num(d.soil); $("vLux").textContent = d.lux >= 1000 ? (d.lux / 1000).toFixed(1) + "k" : Math.round(d.lux);
  $("soilFill").style.width = soilFault ? "0%" : Math.max(0, Math.min(100, d.soil)) + "%";
  $("uSoil").style.display = soilFault ? "none" : "";
  const hasThr = d.thr != null;
  $("thrTick").style.display = hasThr ? "block" : "none";
  if (hasThr) $("thrTick").style.left = `calc(${Math.min(100, d.thr)}% - 1px)`;
  $("thrText").textContent = hasThr ? `Ngưỡng tưới hiện tại: ${num(d.thr)}%` : "Thủ công: không dùng ngưỡng";
  const on = !!d.pump;
  $("pumpState").className = "pump-state " + (on ? "on" : "off"); $("pumpText").textContent = on ? "ĐANG BẬT" : "ĐANG TẮT";
  $("ruleText").innerHTML = `<b>${d.rule || "–"}</b><br>${RULES[d.rule] || ""}`;
  const fresh = d.online && !d.stale;
  $("conn").className = "badge " + (fresh ? "on" : "off");
  $("conn").textContent = fresh ? `Online · ${d.age_s}s trước` : "Mất tín hiệu";
  if (pending) {                                    // đo độ trễ lệnh -> xác nhận thấy trên dữ liệu thiết bị
    const b = pending.body, ok = (b.mode ? d.mode === b.mode : true) && (b.pump !== undefined ? !!d.pump === b.pump : true) && d.ts * 1000 >= Date.now() - 4000 - (performance.now() - pending.t0);
    if (ok) { $("cmdMsg").textContent = `Thiết bị đã xác nhận sau ${((performance.now() - pending.t0) / 1000).toFixed(1)} giây.`; pending = null; }
    else if (performance.now() - pending.t0 > 15000) { $("cmdMsg").textContent = "Thiết bị chưa phản hồi (quá 15 giây)."; pending = null; }
  }
  refreshControls();
}

async function poll() {
  try {
    const [lat, al] = await Promise.all([api("/api/latest"), api("/api/alerts")]);
    const list = lat.map(x => x.device);
    const sel = $("device");
    if (sel.options.length !== list.length) { sel.innerHTML = list.map(x => `<option>${x}</option>`).join(""); }
    if (!device && list.length) {                                  // mở trang: ưu tiên thiết bị đang trực tuyến, rồi tới thiết bị có dữ liệu mới nhất
      device = (lat.find(x => x.online && !x.stale) || [...lat].sort((a, b) => a.age_s - b.age_s)[0]).device; sel.value = device; loadHeavy(true);
    }
    const d = lat.find(x => x.device === device);
    if (d) render(d); else { $("conn").className = "badge off"; $("conn").textContent = "Chưa có dữ liệu"; }
    $("alerts").innerHTML = al.filter(a => a.device === device).map(a => `<div class="alert">⚠ ${a.msg}</div>`).join("");
  } catch (e) {
    $("conn").className = "badge off";
    if (e.message === "401") { if (token) { saveToken(null); refreshControls(); } $("conn").textContent = "Cần đăng nhập để xem dữ liệu"; }
    else $("conn").textContent = "Mất kết nối máy chủ";
  }
}

async function loadHeavy(force) {
  if (!device) return;
  try {
    const [rd, ev] = await Promise.all([api(`/api/readings?device=${encodeURIComponent(device)}&hours=${hours}`), api(`/api/events?device=${encodeURIComponent(device)}&limit=15`)]);
    const key = device + hours + rd.length + (rd.length ? rd[rd.length - 1].ts : 0);
    if (force || key !== lastChartKey) { lastChartKey = key; drawCharts(rd); }
    $("chartMsg").textContent = rd.length ? "" : "Chưa có dữ liệu trong khoảng thời gian này.";
    $("events").innerHTML = ev.map(e => `<tr><td>${fmt(e.ts)}</td><td><span class="tag ${e.pump ? "on" : "off"}">${e.pump ? "BẬT" : "TẮT"}</span></td><td>${e.mode === "auto" ? "Tự động" : "Thủ công"}</td><td><code>${e.rule}</code></td><td>${RULES[e.rule] || ""}</td><td>${num(e.soil)}%</td><td>${e.thr == null ? "–" : num(e.thr) + "%"}</td></tr>`).join("");
    $("eventsEmpty").hidden = ev.length > 0;
  } catch { /* giữ dữ liệu cũ */ }
}

const COMMON = { animation: false, responsive: true, maintainAspectRatio: false, interaction: { mode: "index", intersect: false }, plugins: { legend: { position: "bottom", labels: { boxWidth: 12 } } },
  scales: { x: { ticks: { maxTicksLimit: 8, maxRotation: 0 }, grid: { display: false } } }, elements: { point: { radius: 0 }, line: { borderWidth: 2, tension: .25 } } };
function drawCharts(rd) {
  const span = rd.length ? rd[rd.length - 1].ts - rd[0].ts : 0;
  const labels = rd.map(r => { const d = new Date(r.ts * 1000); if (span < 3 * 3600) return d.toLocaleTimeString("vi-VN"); return hours <= 24 ? d.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" }) : d.toLocaleDateString("vi-VN", { day: "2-digit", month: "2-digit" }) + " " + d.getHours() + "h"; });
  const set = (k, label, color, extra = {}) => ({ label, data: rd.map(r => r[k]), borderColor: color, backgroundColor: color, ...extra });
  const env = [set("temp", "Nhiệt độ (°C)", "#ef6c00"), set("hum", "Độ ẩm không khí (%)", "#1976d2")];
  const soil = [set("soil", "Độ ẩm đất (%)", "#2e7d32"), set("thr", "Ngưỡng tưới (%)", "#c62828", { borderDash: [6, 4] })];
  if (envChart) { envChart.data.labels = labels; envChart.data.datasets.forEach((d, i) => d.data = env[i].data); envChart.update(); soilChart.data.labels = labels; soilChart.data.datasets.forEach((d, i) => d.data = soil[i].data); soilChart.update(); return; }
  if (typeof Chart === "undefined") { $("chartMsg").textContent = "Không tải được thư viện biểu đồ (cần Internet)."; return; }
  envChart = new Chart($("chartEnv"), { type: "line", data: { labels, datasets: env }, options: COMMON });
  soilChart = new Chart($("chartSoil"), { type: "line", data: { labels, datasets: soil }, options: { ...COMMON, scales: { ...COMMON.scales, y: { min: 0, max: 100 } } } });
}

$("device").onchange = e => { device = e.target.value; pending = null; lastChartKey = ""; poll(); loadHeavy(true); };
$("range").onclick = e => { const b = e.target.closest("button"); if (!b) return; hours = +b.dataset.h; document.querySelectorAll("#range button").forEach(x => x.classList.toggle("on", x === b)); loadHeavy(true); };
refreshControls(); poll(); setInterval(poll, 3000); setInterval(() => loadHeavy(false), 30000);
