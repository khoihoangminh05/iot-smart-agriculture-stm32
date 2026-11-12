// Smart Agriculture - nút cảm biến ESP32 (chạy trên Wokwi, nhóm STM32).
// Phần cứng ảo: DHT22 (GPIO15), biến trở = độ ẩm đất (GPIO34), quang trở = ánh sáng (GPIO35), LED xanh = rơ-le/bơm (GPIO32).
// Luồng: đọc cảm biến -> thuật toán ngưỡng động chạy tại biên (agri_logic.h) -> MQTT telemetry/event;
//        nhận lệnh auto/manual + bật/tắt bơm từ topic cmd và thực thi ngay (không chờ chu kỳ báo cáo).
// Mất MQTT: lưu đệm trong RAM, kết nối lại thì đẩy bù kèm timestamp gốc.
// Chưa làm: Deep Sleep, TLS, lưu đệm vào flash (xem btl/README.md).

#define DEMO_MODE 1            // 1: tham số rút ngắn để quan sát trên Wokwi; 0: tham số thật của đề (báo cáo mỗi 5 phút)

#if DEMO_MODE
#define AGRI_MAX_RUN_S 60      // bơm chạy tối đa 60 giây (thật: 600)
#define AGRI_MIN_GAP_S 30      // nghỉ tối thiểu 30 giây (thật: 900)
const unsigned long REPORT_MS = 5000;
#else
const unsigned long REPORT_MS = 300000;
#endif

#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <DHTesp.h>
#include <time.h>
#include "agri_logic.h"

// ---- Cấu hình ----
const char WIFI_SSID[] = "Wokwi-GUEST";
const char MQTT_HOST[] = "broker.hivemq.com";   // broker công cộng, chỉ để demo
const int  MQTT_PORT = 1883;
const char TOPIC_ROOT[] = "stm32nhom02/agri";   // phải trùng TOPIC_ROOT của backend
const char DEVICE[] = "esp32-wokwi";
const int DHT_PIN = 15, SOIL_PIN = 34, LDR_PIN = 35, PUMP_PIN = 32;

// ---- Lưu đệm (vòng): 80 mẫu x 5 phút = hơn 400 phút > 60 phút theo đề ----
struct Sample { uint32_t ts; float temp, hum, soil, lux; bool pump; char mode[8]; char rule[24]; float thr; };
const int BUF_MAX = 80;
Sample buf[BUF_MAX];
int bufHead = 0, bufCount = 0;

DHTesp dht;
WiFiClient net;
PubSubClient mqtt(net);
String tTelemetry, tEvent, tStatus, tCmd, clientId;

bool autoMode = true, manualPump = false, pumpOn = false, forceReport = true;
unsigned long nextDue = 0, lastSampleMs = 0, runS = 0, idleS = 99999, lastReconnect = 0, lastDiag = 0;
bool wifiAnnounced = false, wasConnected = false;
unsigned long lastNtp = 0, lastWifiTry = 0;

// In trạng thái chờ mỗi 3 giây để biết đang kẹt ở bước nào (Wi-Fi: 3 = đã kết nối; mqtt_state: 0 = ổn, -2 = không nối được tới broker)
void diag(const char *what) {
  if (millis() - lastDiag < 3000) return;
  lastDiag = millis();
  Serial.printf("[WAIT] %s | wifi=%d mqtt_state=%d\n", what, (int)WiFi.status(), mqtt.state());
}

// ---- Nhận lệnh ----
void onMessage(char *topic, byte *payload, unsigned int len) {
  JsonDocument d;
  if (deserializeJson(d, payload, len)) return;                 // JSON hỏng thì bỏ qua
  if (d["mode"].is<const char *>()) autoMode = strcmp(d["mode"], "manual") != 0;
  if (d["pump"].is<bool>() && !autoMode) manualPump = d["pump"];
  forceReport = true;                                           // thực thi ngay, không chờ hết chu kỳ
  Serial.printf("[CMD] auto=%d manualPump=%d\n", autoMode, manualPump);
}

// ---- Đóng gói JSON (cùng schema với simulator Python) ----
void serializeSample(const Sample &s, char *out, size_t n) {
  JsonDocument d;
  d["ts"] = s.ts; d["device"] = DEVICE; d["temp"] = s.temp; d["hum"] = s.hum; d["soil"] = s.soil;
  d["lux"] = (int)s.lux; d["pump"] = s.pump ? 1 : 0; d["mode"] = s.mode; d["rule"] = s.rule;
  if (s.thr >= 0) d["thr"] = s.thr; else d["thr"] = nullptr;
  serializeJson(d, out, n);
}

void pushBuffer(const Sample &s) {
  if (bufCount == BUF_MAX) { bufHead = (bufHead + 1) % BUF_MAX; bufCount--; }   // đầy thì bỏ mẫu cũ nhất
  buf[(bufHead + bufCount) % BUF_MAX] = s;
  bufCount++;
}

void flushBuffer() {
  char msg[300];
  while (bufCount > 0 && mqtt.connected()) {                    // đẩy bù mẫu cũ, giữ timestamp gốc
    serializeSample(buf[bufHead], msg, sizeof(msg));
    if (!mqtt.publish(tTelemetry.c_str(), msg)) break;          // gửi lỗi thì giữ mẫu trong đệm, thử lại lần sau
    bufHead = (bufHead + 1) % BUF_MAX; bufCount--;
    mqtt.loop();
  }
}

// ---- Kết nối lại, không chặn loop(): chỉ thử mỗi 3 giây ----
void tryReconnect() {
  if (WiFi.status() != WL_CONNECTED || mqtt.connected() || millis() - lastReconnect < 3000) return;
  lastReconnect = millis();
  Serial.printf("[MQTT] ket noi lai, state truoc do=%d (-4 het han keepalive, -3 mat ket noi, -1 da ngat)\n", mqtt.state());
  if (mqtt.connect(clientId.c_str(), nullptr, nullptr, tStatus.c_str(), 1, true, "{\"online\": false}")) {
    mqtt.publish(tStatus.c_str(), "{\"online\": true}", true);
    bool sub = mqtt.subscribe(tCmd.c_str(), 1);
    Serial.printf("[MQTT] connected, subscribe=%d, connected()=%d\n", sub, mqtt.connected());
  } else {
    Serial.printf("[MQTT] connect failed, state=%d\n", mqtt.state());
  }
}

// In mọi sự kiện Wi-Fi để chẩn đoán; khi bị ngắt in mã lý do (201 = không thấy AP, 15/2 = lỗi bắt tay, 202 = lỗi xác thực)
void onWifiEvent(arduino_event_id_t event, arduino_event_info_t info) {
  const char *name = "";
  if (event == ARDUINO_EVENT_WIFI_STA_START) name = "STA_START";
  else if (event == ARDUINO_EVENT_WIFI_SCAN_DONE) name = "SCAN_DONE";
  else if (event == ARDUINO_EVENT_WIFI_STA_CONNECTED) name = "STA_CONNECTED (da lien ket voi AP)";
  else if (event == ARDUINO_EVENT_WIFI_STA_GOT_IP) name = "GOT_IP (da nhan IP tu DHCP)";
  else if (event == ARDUINO_EVENT_WIFI_STA_DISCONNECTED) name = "STA_DISCONNECTED";
  Serial.printf("[EVENT] id=%d %s", (int)event, name);
  if (event == ARDUINO_EVENT_WIFI_STA_DISCONNECTED) Serial.printf("  (mat ket noi, reason=%d)", info.wifi_sta_disconnected.reason);
  Serial.println();
}

void setup() {
  Serial.begin(115200);
  pinMode(PUMP_PIN, OUTPUT);
  digitalWrite(PUMP_PIN, LOW);
  dht.setup(DHT_PIN, DHTesp::DHT22);
  String base = String(TOPIC_ROOT) + "/" + DEVICE;
  tTelemetry = base + "/telemetry"; tEvent = base + "/event"; tStatus = base + "/status"; tCmd = base + "/cmd";
  // clientId được đặt trong loop() sau khi có giờ NTP: mỗi lần chạy một mã khác nhau (broker công cộng chỉ cho 1 kết nối/mã client)
  WiFi.onEvent(onWifiEvent);
  WiFi.mode(WIFI_STA);
  int n = WiFi.scanNetworks();                                  // cùng trình tự với wifi_test.ino (đã nối được trên Wokwi)
  Serial.printf("[WIFI] quet thay %d mang\n", n);
  WiFi.begin(WIFI_SSID, "", 6);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setCallback(onMessage);
  mqtt.setBufferSize(512);
  mqtt.setKeepAlive(30);
  mqtt.setSocketTimeout(5);
  Serial.println("[BOOT] Smart Agriculture node v12");
}

void mainStep() {
  if (!wifiAnnounced && WiFi.status() == WL_CONNECTED) {
    wifiAnnounced = true;
    Serial.printf("[WIFI] connected, IP=%s gateway=%s mask=%s dns=%s\n", WiFi.localIP().toString().c_str(), WiFi.gatewayIP().toString().c_str(),
                  WiFi.subnetMask().toString().c_str(), WiFi.dnsIP().toString().c_str());   // số liệu thật của mạng Wokwi, để dựng phương án IP tĩnh nếu DHCP hỏng
  }
  if (WiFi.status() != WL_CONNECTED) {
    if (millis() - lastWifiTry > 25000) {                       // sau 25 giây vẫn chưa có IP: tắt hẳn radio Wi-Fi rồi bật lại (reset cả DHCP)
      lastWifiTry = millis();
      Serial.println("[WIFI] 25 giay chua co IP -> reset radio Wi-Fi va ket noi lai");
      WiFi.disconnect(true);
      WiFi.mode(WIFI_OFF);
      delay(300);                                               // chỉ nằm trong nhánh phục hồi lỗi, không ảnh hưởng vòng lặp bình thường
      WiFi.mode(WIFI_STA);
      WiFi.begin(WIFI_SSID, "", 6);
    }
    diag("cho Wi-Fi");
    return;
  }
  time_t t = time(nullptr);
  if (t < 1700000000) {                                         // chưa có giờ: xin NTP (sau khi đã có Wi-Fi), thử lại mỗi 10 giây; chưa lấy mẫu để timestamp không sai
    if (lastNtp == 0 || millis() - lastNtp > 10000) { lastNtp = millis(); configTime(0, 0, "pool.ntp.org", "time.google.com", "time.cloudflare.com"); Serial.println("[NTP] dang xin gio..."); }
    diag("cho dong bo gio NTP");
    return;
  }
  if (clientId.length() == 0) {                                 // mã client duy nhất mỗi lần chạy: gắn thêm giờ hiện tại
    clientId = String("agri-20230042-") + String((uint32_t)t, HEX);
    Serial.printf("[MQTT] clientId=%s\n", clientId.c_str());
  }
  bool nowConn = mqtt.connected();                              // báo lý do rớt kết nối TRƯỚC khi kết nối lại (-3: mất kết nối, -4: quá hạn)
  if (wasConnected && !nowConn) Serial.printf("[MQTT] mat ket noi, state=%d, uptime=%lus\n", mqtt.state(), millis() / 1000);
  tryReconnect();
  if (!mqtt.loop() && nowConn) Serial.printf("[MQTT] loop() tra ve false, state=%d\n", mqtt.state());
  wasConnected = mqtt.connected();

  unsigned long now = millis();
  bool due = (long)(now - nextDue) >= 0;
  if (!due && !forceReport) return;                             // chưa tới chu kỳ và không có lệnh mới

  TempAndHumidity th = dht.getTempAndHumidity();
  if (dht.getStatus() != 0) {                                   // lỗi đọc cảm biến: thử lại sau 2 giây
    Serial.println("[DHT] loi doc cam bien");
    nextDue = now + 2000; forceReport = false;
    return;
  }
  int rawSoil = analogRead(SOIL_PIN), rawLdr = analogRead(LDR_PIN);
  Serial.printf("[ADC] soil_raw=%d (0-4095)  ldr_raw=%d (0-4095)\n", rawSoil, rawLdr);   // giá trị thô: kiểm tra biến trở/quang trở có đổi khi kéo thanh trượt không
  float soil = rawSoil * 100.0 / 4095.0;
  float lux = rawLdr * 100000.0 / 4095.0;                       // quy đổi thô, chỉ để mô phỏng

  unsigned long dt = lastSampleMs ? (now - lastSampleMs) / 1000 : 0;
  lastSampleMs = now;

  const char *rule = "M_MANUAL";
  double thr = -1;
  bool newPump = manualPump;
  if (autoMode) newPump = agriDecide(soil, th.temperature, th.humidity, lux, pumpOn, runS, idleS, &rule, &thr);
  if (pumpOn) runS += dt; else idleS += dt;                     // thời gian đã chạy / đã nghỉ liên tục
  if (newPump && !pumpOn) runS = 0;
  if (!newPump && pumpOn) idleS = 0;
  bool changed = newPump != pumpOn;
  pumpOn = newPump;
  digitalWrite(PUMP_PIN, pumpOn ? HIGH : LOW);

  Sample s;
  s.ts = (uint32_t)t; s.temp = th.temperature; s.hum = th.humidity; s.soil = soil; s.lux = lux; s.pump = pumpOn; s.thr = (float)thr;
  strlcpy(s.mode, autoMode ? "auto" : "manual", sizeof(s.mode));
  strlcpy(s.rule, rule, sizeof(s.rule));

  char msg[300];
  serializeSample(s, msg, sizeof(msg));
  Serial.println(msg);
  if (changed) Serial.printf("[PUMP] %s (%s)\n", pumpOn ? "ON" : "OFF", rule);

  bool sent = false;
  if (mqtt.connected()) {
    flushBuffer();
    if (bufCount == 0) {
      sent = mqtt.publish(tTelemetry.c_str(), msg);
      Serial.printf("[MQTT] publish telemetry=%d, connected()=%d, state=%d\n", sent, mqtt.connected(), mqtt.state());
      if (sent && changed) mqtt.publish(tEvent.c_str(), msg);
      if (sent) mqtt.publish(tStatus.c_str(), "{\"online\": true}", true);   // nhắc lại "online": bản tin Last Will của phiên cũ có thể đến muộn và đè trạng thái
      if (!sent) Serial.printf("[MQTT] publish loi, state=%d\n", mqtt.state());
    }
  }
  if (!sent) {                                                  // chưa gửi được (mất kết nối hoặc còn mẫu cũ chưa đẩy hết): lưu đệm, không làm mất dữ liệu
    pushBuffer(s);
    Serial.printf("[BUFFER] %d mau\n", bufCount);
  }
  nextDue = now + REPORT_MS;
  forceReport = false;
}

// Quay vòng không nghỉ làm gọi mqtt.connected()/WiFi.status() hàng nghìn lần mỗi giây; sketch thử mqtt_test.ino (có delay nhỏ) giữ kết nối ổn trong khi bản này bị rớt.
// delay(10) ở đây chỉ để nhường CPU cho tầng mạng, không dùng để chờ chu kỳ báo cáo (chu kỳ dùng millis() như cũ).
void loop() {
  mainStep();
  delay(10);
}
