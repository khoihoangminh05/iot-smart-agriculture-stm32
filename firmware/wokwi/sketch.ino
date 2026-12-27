// Smart Agriculture - nút cảm biến + bơm dùng ESP32 (nhóm STM32).
// Luồng: đọc cảm biến mỗi 2 giây -> thuật toán ngưỡng động chạy tại biên (agri_logic.h) -> bật/tắt bơm.
// Phần điều khiển KHÔNG phụ thuộc mạng. Mạng chỉ dùng để gửi MQTT telemetry/event và nhận lệnh.
// Mất mạng: lưu đệm trong RAM, kết nối lại thì đẩy bù kèm đúng thời điểm đo.
// LOW_POWER 1: Deep Sleep giữa các chu kỳ (đệm + trạng thái giữ trong RTC RAM). Chưa làm: lưu đệm vào flash.
// Có broker.h (infra/setup_broker.py tạo): nối broker riêng qua TLS 8883 + tài khoản; không có thì dùng broker công cộng.

#define REAL_HW   0            // 0: mạch ảo Wokwi (biến trở, quang trở, LED) | 1: linh kiện thật (cảm biến đất điện dung, BH1750, rơ-le)
#define DEMO_MODE 1            // 1: thời gian rút ngắn để trình diễn | 0: thông số của đề (báo cáo 5 phút, bơm tối đa 10 phút, nghỉ 15 phút)
#define LOW_POWER 0            // 1: Deep Sleep giữa các lần đo. Lệnh từ app chỉ tới lúc thiết bị thức (chậm tối đa SLEEP_S)

#if DEMO_MODE
  #if REAL_HW
    #define AGRI_MAX_RUN_S 2   // chậu nhỏ, bơm ~20-30 ml/s: mỗi nhịp 2 s (~50 ml); 2 s cũng là chu kỳ đọc cảm biến
    #define AGRI_MIN_GAP_S 60  // nghỉ 60 s cho nước thấm tới cảm biến rồi mới quyết định tưới tiếp
  #else
    #define AGRI_MAX_RUN_S 60
    #define AGRI_MIN_GAP_S 30
  #endif
const unsigned long REPORT_MS = 5000;
const uint32_t SLEEP_S = 60;                    // demo: ngủ 60 s. Mỗi lần thức tốn ~6,5 s x 120 mA, ngủ < ~20 s thì không tiết kiệm hơn luôn thức
#else
const unsigned long REPORT_MS = 300000;
const uint32_t SLEEP_S = 300;                   // thật: 5 phút đo một lần
#endif
const unsigned long WAKE_NET_MAX_MS = 12000;    // thức tối đa 12 s chờ Wi-Fi/MQTT, quá thì ngủ tiếp (dữ liệu vẫn trong đệm)
const unsigned long CMD_LISTEN_MS = 1000;       // sau khi nối MQTT, thức thêm 1 s để nhận lệnh broker giữ hộ
// Lệnh cũ hơn mức này thì bỏ (broker giữ hộ quá lâu). Khi ngủ, lệnh phải chờ tới lần thức sau nên cho thêm 1 chu kỳ ngủ
const long CMD_MAX_AGE_S = LOW_POWER ? (long)SLEEP_S + 30 : 60;

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <Wire.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <DHTesp.h>
#include <esp_timer.h>
#include <esp_sleep.h>
#include <driver/gpio.h>
#include <time.h>
#include "agri_logic.h"

// ---- Cấu hình ----
#if REAL_HW
  #include "secrets.h"                          // WIFI_SSID, WIFI_PASS (chép từ secrets.example.h, KHÔNG đưa lên git)
  #if __has_include("broker.h")
    #include "broker.h"                         // MQTT_SECURE, MQTT_HOST/PORT/SNI/USER/PASS/CA
  #endif
const char DEVICE[] = "esp32-garden";
const int SOIL_RAW_DRY = 2257;                  // HIỆU CHUẨN: soil_raw khi cảm biến để khô ngoài không khí
const int SOIL_RAW_WET = 816;                   // HIỆU CHUẨN: soil_raw khi cắm vào cốc nước (không ngập phần mạch)
const int SOIL_RAW_FAULT = 300;                 // thấp hơn mức này = đứt dây (cần điện trở 100k từ GPIO34 xuống GND)
const int PUMP_ON_LEVEL = HIGH;                 // rơ-le kích mức cao; module kích mức thấp thì đổi thành LOW
#else
const char WIFI_SSID[] = "Wokwi-GUEST";
const char WIFI_PASS[] = "";
const char DEVICE[] = "esp32-wokwi";
const int SOIL_RAW_DRY = 0, SOIL_RAW_WET = 4095, SOIL_RAW_FAULT = -1;
const int PUMP_ON_LEVEL = HIGH;
#endif
#ifndef MQTT_SECURE
#define MQTT_SECURE 0
const char MQTT_HOST[] = "broker.hivemq.com";   // broker công cộng, không mã hóa, không tài khoản: chỉ để demo
const int  MQTT_PORT = 1883;
const char *MQTT_USER = nullptr, *MQTT_PASS = nullptr;
#endif
const char TOPIC_ROOT[] = "stm32nhom02/agri";   // phải trùng TOPIC_ROOT của backend
const int DHT_PIN = 15, SOIL_PIN = 34, LDR_PIN = 35, PUMP_PIN = 32;
const int SDA_PIN = 21, SCL_PIN = 22, BH1750_ADDR = 0x23;

const unsigned long SAMPLE_MS = 2000;           // chu kỳ đọc cảm biến và ra quyết định (DHT22 cần >= 2 giây)
const uint32_t SENSOR_TIMEOUT_S = 30;           // quá lâu không đọc được DHT22 thì tắt bơm
const uint32_t MANUAL_LOST_S = 60;              // đang thủ công mà mất kết nối quá lâu thì tự về tự động

// ---- Lưu đệm (vòng): 80 bản ghi. Chế độ thật: 80 x 5 phút, hơn mức 60 phút của đề ----
struct Sample { uint32_t up; float temp, hum, soil, lux; bool pump, event; char mode[8]; char rule[24]; float thr; };
const int BUF_MAX = 80;
// RTC_DATA_ATTR: biến nằm trong RTC RAM, còn nguyên sau Deep Sleep (mất khi rút điện hoặc nạp lại)
RTC_DATA_ATTR Sample buf[BUF_MAX];
RTC_DATA_ATTR int bufHead = 0, bufCount = 0;
// 3 bản ghi gửi thành công gần nhất. Khi Wi-Fi vừa rớt, publish() vẫn báo thành công (gói nằm trong
// bộ đệm TCP) nhưng không tới broker. Mỗi lần MQTT nối lại thì gửi lại 3 bản này; backend bỏ qua bản trùng.
const int RECENT_MAX = 3;
RTC_DATA_ATTR Sample recent[RECENT_MAX];
RTC_DATA_ATTR int recentNext = 0, recentCount = 0;
RTC_DATA_ATTR uint8_t wifiIdx = 0;               // đang dùng mạng nào (secrets.h có thể khai báo thêm WIFI_SSID2)

// Hai mạng Wi-Fi (vd hotspot điện thoại + router): mất mạng thì lần thử sau đổi sang mạng kia
void wifiBegin(int32_t ch = 0, const uint8_t *bssid = nullptr) {
#ifdef WIFI_SSID2
  if (wifiIdx) { WiFi.begin(WIFI_SSID2, WIFI_PASS2, ch, bssid); return; }
#endif
  WiFi.begin(WIFI_SSID, WIFI_PASS, ch, bssid);
}

DHTesp dht;
#if MQTT_SECURE
WiFiClientSecure net;                           // TLS: kiểm tra chứng chỉ broker bằng CA của nhóm (không dùng setInsecure)
#else
WiFiClient net;
#endif
PubSubClient mqtt(net);
String tTelemetry, tEvent, tStatus, tCmd, clientId;

bool autoMode = true, manualPump = false, pumpOn = false, forceReport = true;
RTC_DATA_ATTR bool everPumped = false, dhtEverOk = false;
RTC_DATA_ATTR uint32_t pumpChangedAt = 0, lastDhtOk = 0, lastLinkOk = 0, bootEpoch = 0;
RTC_DATA_ATTR float lastTemp = 0, lastHum = 0;
RTC_DATA_ATTR uint32_t upBase = 0, wakeCount = 0, clientNo = 0;
RTC_DATA_ATTR uint8_t wifiCh = 0, wifiBssid[6];                 // nhớ kênh + BSSID của điểm phát: lần thức sau vào Wi-Fi nhanh hơn   // upBase: số giây đã trôi qua trước lần khởi động này
unsigned long nextSample = 0, nextReport = 0, lastReconnect = 0, lastDiag = 0, lastNtp = 0, lastWifiTry = 0, mqttUpAt = 0;
bool sampledThisWake = false;

// Đồng hồ "uptime" liên tục qua các lần ngủ, để luật R4/R5 và timestamp bộ đệm vẫn đúng
uint32_t uptimeS() { return upBase + (uint32_t)(esp_timer_get_time() / 1000000ULL); }

// ---- Nhận lệnh ----
void onMessage(char *topic, byte *payload, unsigned int len) {
  JsonDocument d;
  if (deserializeJson(d, payload, len)) return;                 // JSON hỏng thì bỏ qua
  uint32_t sent = d["ts"] | 0, now = bootEpoch ? bootEpoch + uptimeS() : 0;
  long age = (sent && now) ? (long)now - (long)sent : -1;
  if (age > CMD_MAX_AGE_S) {                                    // lệnh broker giữ hộ quá lâu (lúc ngủ/mất mạng): bỏ qua
    Serial.printf("[CMD] bo qua lenh cu %ld s\n", age);
    return;
  }
  Serial.printf("[CMD] lenh gui cach day %ld s\n", age);
  if (d["mode"].is<const char *>()) {
    autoMode = strcmp(d["mode"], "manual") != 0;
    if (autoMode) manualPump = false;
    else if (!d["pump"].is<bool>()) manualPump = pumpOn;        // chỉ đổi chế độ thì giữ nguyên bơm
  }
  if (d["pump"].is<bool>() && !autoMode) manualPump = d["pump"];
  nextSample = millis();                                        // thực thi ngay
  forceReport = true;
  Serial.printf("[CMD] auto=%d manualPump=%d\n", autoMode, manualPump);
}

// ---- Cảm biến ----
int readSoilRaw() {
  long sum = 0;
  for (int i = 0; i < 10; i++) sum += analogRead(SOIL_PIN);     // lấy trung bình để bớt nhiễu ADC
  return sum / 10;
}

float soilPercent(int raw) {
  float p = (raw - SOIL_RAW_DRY) * 100.0 / (SOIL_RAW_WET - SOIL_RAW_DRY);
  return p < 0 ? 0 : (p > 100 ? 100 : p);
}

#if REAL_HW
void lightBegin() {
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.beginTransmission(BH1750_ADDR);
  Wire.write(0x10);                                             // đo liên tục, độ phân giải cao
  if (Wire.endTransmission() != 0) Serial.println("[BH1750] khong thay cam bien, kiem tra SDA/SCL");
}
float readLux() {
  if (Wire.requestFrom(BH1750_ADDR, 2) != 2) {                  // lỗi đọc: coi như 0 lux (chỉ ảnh hưởng luật tránh nắng gắt), thử khởi động lại
    Serial.println("[BH1750] loi doc");
    lightBegin();
    return 0;
  }
  uint16_t v = Wire.read() << 8;
  v |= Wire.read();
  return v / 1.2;
}
#else
void lightBegin() {}
float readLux() { return analogRead(LDR_PIN) * 100000.0 / 4095.0; }   // quy đổi thô, chỉ để mô phỏng
#endif

// ---- Gửi dữ liệu ----
// LOW_POWER: báo kèm thời gian ngủ để backend không coi là mất tín hiệu giữa hai lần thức
const char *statusOnline() {
  static char b[48];
  if (!LOW_POWER) return "{\"online\": true}";
  snprintf(b, sizeof(b), "{\"online\": true, \"sleep_s\": %u}", (unsigned)SLEEP_S);
  return b;
}

bool publishSample(const Sample &s) {
  JsonDocument d;
  d["ts"] = bootEpoch + s.up; d["device"] = DEVICE; d["temp"] = s.temp; d["hum"] = s.hum; d["soil"] = s.soil;
  d["lux"] = (int)s.lux; d["pump"] = s.pump ? 1 : 0; d["mode"] = s.mode; d["rule"] = s.rule;
  if (s.thr >= 0) d["thr"] = s.thr; else d["thr"] = nullptr;
  char msg[300];
  serializeJson(d, msg, sizeof(msg));
  if (!mqtt.publish(tTelemetry.c_str(), msg)) return false;
  if (s.event) mqtt.publish(tEvent.c_str(), msg);
  Serial.println(msg);
  return true;
}

void pushBuffer(const Sample &s) {
  if (bufCount == BUF_MAX) { bufHead = (bufHead + 1) % BUF_MAX; bufCount--; }   // đầy thì bỏ bản ghi cũ nhất
  buf[(bufHead + bufCount) % BUF_MAX] = s;
  bufCount++;
}

void rememberSent(const Sample &s) {
  recent[recentNext] = s;
  recentNext = (recentNext + 1) % RECENT_MAX;
  if (recentCount < RECENT_MAX) recentCount++;
}

void resendRecent() {                                           // gọi ngay sau khi MQTT nối lại
  if (!bootEpoch || recentCount == 0) return;
  Serial.printf("[MQTT] gui lai %d ban ghi gan nhat (phong mat luc rot mang)\n", recentCount);
  int start = (recentNext - recentCount + RECENT_MAX) % RECENT_MAX;
  for (int i = 0; i < recentCount; i++) publishSample(recent[(start + i) % RECENT_MAX]);
}

void flushBuffer() {                                            // cần có giờ (bootEpoch) mới ghi được timestamp
  bool any = false;
  while (bufCount > 0 && bootEpoch && mqtt.connected()) {
    if (!publishSample(buf[bufHead])) break;                    // lỗi thì giữ lại, thử lại lần sau
    rememberSent(buf[bufHead]);
    bufHead = (bufHead + 1) % BUF_MAX; bufCount--;
    any = true;
    mqtt.loop();
  }
  if (any) mqtt.publish(tStatus.c_str(), statusOnline(), true);
}

// ---- Điều khiển: chạy kể cả khi không có mạng ----
// Hẹn giờ cắt bơm độc lập với loop(): khi lệnh mạng bị treo (DNS/TCP chờ vài giây) bơm vẫn tắt đúng hạn.
esp_timer_handle_t pumpGuard = nullptr;
volatile bool guardFired = false;
volatile uint32_t guardOffAt = 0;
void pumpGuardCb(void *) {
  digitalWrite(PUMP_PIN, !PUMP_ON_LEVEL);
  guardOffAt = uptimeS();
  guardFired = true;
}

void setPump(bool on) {
  digitalWrite(PUMP_PIN, on ? PUMP_ON_LEVEL : !PUMP_ON_LEVEL);
  if (on == pumpOn) return;
  pumpOn = on; everPumped = true; pumpChangedAt = uptimeS();
  esp_timer_stop(pumpGuard);
  if (on) { guardFired = false; esp_timer_start_once(pumpGuard, (uint64_t)AGRI_MAX_RUN_S * 1000000ULL); }
  else if (guardFired) { pumpChangedAt = guardOffAt; guardFired = false; }   // tính giờ nghỉ R5 từ lúc rơ-le thật sự tắt
}

void controlStep() {
  uint32_t up = uptimeS();

  TempAndHumidity th = dht.getTempAndHumidity();
  if (dht.getStatus() == 0 && !isnan(th.temperature) && !isnan(th.humidity)) {
    lastTemp = th.temperature; lastHum = th.humidity; lastDhtOk = up; dhtEverOk = true;
  } else {
    Serial.println("[DHT] loi doc cam bien");
  }
  int rawSoil = readSoilRaw();
  float soil = soilPercent(rawSoil);
  float lux = readLux();
  bool sensorOk = dhtEverOk && up - lastDhtOk <= SENSOR_TIMEOUT_S && rawSoil > SOIL_RAW_FAULT;

  uint32_t runS = pumpOn ? up - pumpChangedAt : 0;
  unsigned long idleS = (!pumpOn && everPumped) ? up - pumpChangedAt : 99999;

  if (!autoMode && up - lastLinkOk > MANUAL_LOST_S) {           // không còn điều khiển được từ xa
    autoMode = true; manualPump = false;
    Serial.println("[MODE] mat ket noi, tu chuyen ve tu dong");
  }

  const char *rule = "M_MANUAL";
  double thr = -1;
  bool want = manualPump;
  if (!autoMode) {
    if (pumpOn && runS >= AGRI_MAX_RUN_S) { manualPump = want = false; rule = "M_MAX_RUNTIME"; }
  } else if (!sensorOk) {
    want = false; rule = "S_SENSOR_FAULT";
  } else {
    want = agriDecide(soil, lastTemp, lastHum, lux, pumpOn, runS, idleS, &rule, &thr);
  }
  bool changed = want != pumpOn;
  setPump(want);
  if (changed) Serial.printf("[PUMP] %s (%s)%s\n", pumpOn ? "ON" : "OFF", rule,
                             !pumpOn && uptimeS() > pumpChangedAt ? " - re-le da tat dung han boi hen gio" : "");

  bool periodic = !LOW_POWER && (long)(millis() - nextReport) >= 0;   // LOW_POWER: mỗi lần thức gửi 1 bản (forceReport)
  if (!periodic && !changed && !forceReport) return;
  nextReport = millis() + REPORT_MS;
  forceReport = false;
  Serial.printf("[ADC] soil_raw=%d -> %.1f%% | %.1f C, %.1f %%RH, %d lux | %s %s\n",
                rawSoil, soil, lastTemp, lastHum, (int)lux, autoMode ? "auto" : "manual", rule);
  if (!dhtEverOk) return;                                       // chưa từng đọc được DHT22: không gửi số liệu bịa

  Sample s;
  s.up = up; s.temp = lastTemp; s.hum = lastHum; s.soil = soil; s.lux = lux; s.pump = pumpOn; s.event = changed; s.thr = (float)thr;
  strlcpy(s.mode, autoMode ? "auto" : "manual", sizeof(s.mode));
  strlcpy(s.rule, rule, sizeof(s.rule));
  pushBuffer(s);                                                // mọi bản ghi đi qua đệm, gửi được mới xóa
  flushBuffer();
  if (bufCount > 0) Serial.printf("[BUFFER] %d ban ghi cho gui\n", bufCount);
}

// ---- Mạng: không được chặn phần điều khiển ----
void networkStep() {
  if (WiFi.status() != WL_CONNECTED) {
    if (millis() - lastWifiTry > 25000) {                       // 25 giây chưa có mạng: tắt radio rồi nối lại
      lastWifiTry = millis();
      Serial.println("[WIFI] chua co mang -> ket noi lai (bom van tu dong)");
      WiFi.disconnect(true);
      WiFi.mode(WIFI_OFF);
      delay(300);
      WiFi.mode(WIFI_STA);
#ifdef WIFI_SSID2
      wifiIdx ^= 1; wifiCh = 0;
#endif
      wifiBegin();
    }
    return;
  }
  lastWifiTry = millis();
  if (LOW_POWER && !wifiCh) { wifiCh = WiFi.channel(); memcpy(wifiBssid, WiFi.BSSID(), 6); }
  if (!bootEpoch) {
    time_t t = time(nullptr);
    if (t > 1700000000) { bootEpoch = (uint32_t)t - uptimeS(); Serial.println("[NTP] da co gio"); }
    else if (lastNtp == 0 || millis() - lastNtp > 60000) {     // gọi lại configTime sẽ khởi động lại SNTP, nên chờ đủ lâu
      lastNtp = millis();
      configTime(0, 0, "pool.ntp.org", "time.google.com", "time.cloudflare.com");
      Serial.println("[NTP] dang xin gio...");
    }
  }
  if (!mqtt.connected()) {
    if (lastReconnect && millis() - lastReconnect < 5000) return;  // lần đầu thử ngay, không chờ 5 s
    lastReconnect = millis();
    // LOW_POWER: phiên bền (cleanSession = false) + mã client cố định -> broker giữ lệnh QoS1 gửi tới lúc thiết bị ngủ
#if MQTT_SECURE
    // Tự mở socket TLS: nối tới IP laptop nhưng kiểm tra chứng chỉ theo tên MQTT_SNI ("agri-broker"),
    // nên laptop đổi IP không phải tạo lại chứng chỉ. PubSubClient thấy socket đã mở thì dùng luôn.
    if (!net.connected()) {
      IPAddress ip;
      if (!ip.fromString(MQTT_HOST) && !WiFi.hostByName(MQTT_HOST, ip)) return;
      if (!net.connect(ip, MQTT_PORT, MQTT_SNI, MQTT_CA, nullptr, nullptr)) {
        if (millis() - lastDiag > 15000) { lastDiag = millis(); Serial.printf("[MQTT] TLS khong noi duoc %s:%d (sai CA/chung chi hoac broker tat)\n", MQTT_HOST, MQTT_PORT); }
        return;
      }
    }
#endif
    if (!mqtt.connect(clientId.c_str(), MQTT_USER, MQTT_PASS, tStatus.c_str(), 1, true, "{\"online\": false}", !LOW_POWER)) {
      if (millis() - lastDiag > 15000) { lastDiag = millis(); Serial.printf("[MQTT] chua noi duoc, state=%d\n", mqtt.state()); }
      return;
    }
    mqtt.publish(tStatus.c_str(), statusOnline(), true);
    mqtt.subscribe(tCmd.c_str(), 1);
    Serial.println("[MQTT] connected");
    mqttUpAt = millis();
    resendRecent();                                             // trước khi đẩy bộ đệm, để giữ đúng thứ tự thời gian
  }
  mqtt.loop();
  if (mqtt.connected()) {
    lastLinkOk = uptimeS();
    if (bufCount > 0) flushBuffer();                            // vừa có mạng lại thì đẩy bù ngay, không chờ hết chu kỳ
  }
}

// ---- Deep Sleep ----
#if LOW_POWER
bool readyToSleep() {
  if (!autoMode || pumpOn || !sampledThisWake) return false;    // thủ công hoặc đang bơm: thức hẳn để lệnh <= 5 s
  if (mqtt.connected() && bufCount == 0 && millis() - mqttUpAt >= CMD_LISTEN_MS) return true;
  // mạng không lên: ngủ tiếp, đệm vẫn giữ trong RTC RAM. Chưa có giờ NTP thì chờ lâu hơn (không có giờ thì không gửi được đệm)
  return millis() >= (bootEpoch ? WAKE_NET_MAX_MS : 30000UL);
}

void goSleep() {
  unsigned long awakeMs = millis();
  bool online = mqtt.connected();
  if (online) {
    mqtt.loop(); delay(50);
    mqtt.disconnect();                                          // ngắt chủ động: broker không phát LWT "offline"
    recentCount = 0;                                            // đã ngắt đúng cách: lần thức sau không cần gửi lại
  } else wifiCh = 0;                                            // không vào được mạng: lần sau dò lại từ đầu (có thể đổi điểm phát)
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
  digitalWrite(PUMP_PIN, !PUMP_ON_LEVEL);
  gpio_hold_en((gpio_num_t)PUMP_PIN);                           // giữ chân rơ-le ở mức TẮT trong lúc ngủ (không để thả nổi)
  upBase = uptimeS() + SLEEP_S;
  Serial.printf("[SLEEP] lan %u: thuc %.1f s, %s, dem %d -> ngu %u s\n", wakeCount, awakeMs / 1000.0,
                online ? "da gui" : "KHONG co mang", bufCount, SLEEP_S);
  Serial.flush();
  esp_sleep_enable_timer_wakeup((uint64_t)SLEEP_S * 1000000ULL);
  esp_deep_sleep_start();
}
#endif

void setup() {
  digitalWrite(PUMP_PIN, !PUMP_ON_LEVEL);                       // đặt mức TẮT trước khi bật ngõ ra, tránh bơm giật lúc khởi động
  pinMode(PUMP_PIN, OUTPUT);
  digitalWrite(PUMP_PIN, !PUMP_ON_LEVEL);
  gpio_hold_dis((gpio_num_t)PUMP_PIN);                          // thức dậy từ Deep Sleep: nhả chân rơ-le (đã đặt mức TẮT ở trên)
  Serial.begin(115200);
  bool fromSleep = esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_TIMER;
  if (!fromSleep) { upBase = 0; clientNo = esp_random(); }      // bật điện/nạp lại: bắt đầu từ đầu
  else {
    wakeCount++;
    time_t t = time(nullptr);                                   // đồng hồ RTC vẫn chạy khi ngủ: chỉnh lại uptime cho khớp giờ thật
    if (bootEpoch && t > 1700000000) upBase = (uint32_t)t - bootEpoch - (uint32_t)(esp_timer_get_time() / 1000000ULL);
  }
  dht.setup(DHT_PIN, DHTesp::DHT22);
  lightBegin();
  String base = String(TOPIC_ROOT) + "/" + DEVICE;
  tTelemetry = base + "/telemetry"; tEvent = base + "/event"; tStatus = base + "/status"; tCmd = base + "/cmd";
  if (!LOW_POWER) clientNo = esp_random();
  clientId = String("agri-") + String(clientNo, HEX);          // broker công cộng chỉ cho 1 kết nối mỗi mã client
  const esp_timer_create_args_t ga = { .callback = pumpGuardCb, .arg = nullptr, .dispatch_method = ESP_TIMER_TASK, .name = "pump_guard" };
  esp_timer_create(&ga, &pumpGuard);
  WiFi.mode(WIFI_STA);
  if (LOW_POWER && fromSleep && wifiCh) wifiBegin(wifiCh, wifiBssid);   // bỏ qua bước quét kênh
  else wifiBegin();
  lastWifiTry = millis();
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
#if MQTT_SECURE
  net.setHandshakeTimeout(5);                                   // giây: TLS treo thì bỏ, vòng lặp chạy tiếp (bơm có hẹn giờ riêng)
#endif
  mqtt.setCallback(onMessage);
  mqtt.setBufferSize(512);
  mqtt.setKeepAlive(30);
  mqtt.setSocketTimeout(3);
  if (fromSleep) Serial.printf("[WAKE] thuc lan %u (uptime %u s)\n", wakeCount, uptimeS());
  else Serial.printf("[BOOT] Smart Agriculture node v15 (LOW_POWER %d, MQTT %s:%d%s)\n", LOW_POWER, MQTT_HOST, MQTT_PORT, MQTT_SECURE ? " TLS" : "");
}

// delay(10) chỉ để nhường CPU cho tầng mạng; các chu kỳ đều tính bằng millis().
void loop() {
  networkStep();
  if ((long)(millis() - nextSample) >= 0) {
    nextSample = millis() + SAMPLE_MS;
    controlStep();
    sampledThisWake = true;
  }
#if LOW_POWER
  if (readyToSleep()) goSleep();
#endif
  delay(10);
}
