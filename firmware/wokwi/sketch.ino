// Smart Agriculture - nút ESP32 (mô phỏng Wokwi). Nhóm STM32.
// DHT22 (GPIO15), biến trở = độ ẩm đất (GPIO34), quang trở = ánh sáng (GPIO35), LED xanh = máy bơm (GPIO32).
// Chạy thuật toán ngưỡng động tại biên (cùng logic simulator/dynamic_threshold.py), gửi MQTT cùng schema JSON
// với simulator Python, có đệm dữ liệu khi mất kết nối và đẩy bù kèm timestamp gốc.
// Không dùng delay() trong loop(). Chưa có TLS và Deep Sleep (xem btl/README.md).

#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <DHTesp.h>
#include <time.h>

// ---- Cấu hình ----
const char WIFI_SSID[] = "Wokwi-GUEST";
const char MQTT_HOST[] = "broker.hivemq.com";   // broker công cộng chỉ để demo
const int  MQTT_PORT = 1883;
const char TOPIC_ROOT[] = "stm32nhom02/agri";   // phải trùng TOPIC_ROOT của backend
const char DEVICE[] = "esp32-wokwi";
const unsigned long REPORT_MS = 5000;           // đề yêu cầu thật: 300000 (5 phút)

const int DHT_PIN = 15, SOIL_PIN = 34, LDR_PIN = 35, PUMP_PIN = 32;

// ---- Thuật toán ngưỡng động (khớp dynamic_threshold.py) ----
const float BASE_THR = 35.0, HYST = 5.0, CRITICAL = 15.0;
const unsigned long MAX_RUN_S = 600, MIN_GAP_S = 900;

float clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }

float dynamicThreshold(float temp, float hum) {
  float thr = BASE_THR;
  if (temp > 30) thr += clampf((temp - 30) * 0.8, 0, 8);
  else if (temp < 20) thr -= clampf((20 - temp) * 0.4, 0, 4);
  if (hum < 50) thr += clampf((50 - hum) * 0.15, 0, 5);
  else if (hum > 80) thr -= clampf((hum - 80) * 0.25, 0, 5);
  return clampf(thr, 25, 60);
}

bool decide(float soil, float temp, float hum, float lux, bool pumpOn, unsigned long runS, unsigned long idleS,
            const char **rule, float *thrOut) {
  float thr = dynamicThreshold(temp, hum);
  *thrOut = thr;
  if (pumpOn && runS >= MAX_RUN_S) { *rule = "R4_MAX_RUNTIME"; return false; }
  if (soil < CRITICAL) { *rule = "R1_CRITICAL_DRY"; return true; }
  if (pumpOn) {
    if (soil > thr + HYST) { *rule = "R3_REACHED_TARGET"; return false; }
    *rule = "R2_DYNAMIC_KEEP"; return true;
  }
  if (soil < thr) {
    if (idleS < MIN_GAP_S) { *rule = "R5_MIN_GAP"; return false; }
    if (lux > 80000) { *rule = "R6_AVOID_NOON_SUN"; return false; }
    *rule = "R2_DYNAMIC_ON"; return true;
  }
  *rule = "R0_IDLE"; return false;
}

// ---- Trạng thái ----
struct Sample { uint32_t ts; float temp, hum, soil, lux; bool pump; char mode[8]; char rule[24]; float thr; };
const int BUF_MAX = 80;                 // 80 mẫu x 5 phút > 60 phút (đề yêu cầu); RAM, chưa lưu flash
Sample buf[BUF_MAX]; int bufHead = 0, bufCount = 0;

DHTesp dht;
WiFiClient net;
PubSubClient mqtt(net);
String tTelemetry, tEvent, tStatus, tCmd;

bool autoMode = true, manualPump = false, pumpOn = false;
unsigned long lastReport = 0, lastTick = 0, runS = 0, idleS = 99999, lastReconnect = 0;

void onMessage(char *topic, byte *payload, unsigned int len) {
  JsonDocument d;
  if (deserializeJson(d, payload, len)) return;
  if (d["mode"].is<const char *>()) autoMode = strcmp(d["mode"], "manual") != 0;
  if (d["pump"].is<bool>() && !autoMode) manualPump = d["pump"];
  Serial.printf("[CMD] auto=%d manualPump=%d\n", autoMode, manualPump);
}

void serialize(const Sample &s, char *out, size_t n) {
  JsonDocument d;
  d["ts"] = s.ts; d["device"] = DEVICE; d["temp"] = s.temp; d["hum"] = s.hum; d["soil"] = s.soil;
  d["lux"] = (int)s.lux; d["pump"] = s.pump ? 1 : 0; d["mode"] = s.mode; d["rule"] = s.rule;
  if (s.thr > 0) d["thr"] = s.thr; else d["thr"] = nullptr;
  serializeJson(d, out, n);
}

void pushBuffer(const Sample &s) {
  int idx = (bufHead + bufCount) % BUF_MAX;
  if (bufCount == BUF_MAX) { bufHead = (bufHead + 1) % BUF_MAX; idx = (bufHead + bufCount - 1) % BUF_MAX; }
  else bufCount++;
  buf[idx] = s;
}

void flushBuffer() {
  char msg[300];
  while (bufCount > 0 && mqtt.connected()) {       // đẩy bù mẫu cũ, giữ timestamp gốc
    serialize(buf[bufHead], msg, sizeof(msg));
    mqtt.publish(tTelemetry.c_str(), msg);
    bufHead = (bufHead + 1) % BUF_MAX; bufCount--;
    mqtt.loop();
  }
}

void tryReconnect() {                              // không chặn: chỉ thử mỗi 3 giây
  if (WiFi.status() != WL_CONNECTED || mqtt.connected() || millis() - lastReconnect < 3000) return;
  lastReconnect = millis();
  if (mqtt.connect(DEVICE, nullptr, nullptr, tStatus.c_str(), 1, true, "{\"online\": false}")) {
    mqtt.publish(tStatus.c_str(), "{\"online\": true}", true);
    mqtt.subscribe(tCmd.c_str(), 1);
    Serial.println("[MQTT] connected");
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PUMP_PIN, OUTPUT);
  dht.setup(DHT_PIN, DHTesp::DHT22);
  String base = String(TOPIC_ROOT) + "/" + DEVICE;
  tTelemetry = base + "/telemetry"; tEvent = base + "/event"; tStatus = base + "/status"; tCmd = base + "/cmd";
  WiFi.begin(WIFI_SSID, "", 6);
  configTime(0, 0, "pool.ntp.org");
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setCallback(onMessage);
  mqtt.setBufferSize(512);
  lastTick = millis();
}

void loop() {
  tryReconnect();
  mqtt.loop();
  unsigned long now = millis();
  if (now - lastReport < REPORT_MS) return;        // chưa tới chu kỳ đọc/gửi
  unsigned long dt = (now - lastReport) / 1000;
  lastReport = now;

  TempAndHumidity th = dht.getTempAndHumidity();
  if (dht.getStatus() != 0) { Serial.println("[DHT] loi doc cam bien"); return; }
  float soil = analogRead(SOIL_PIN) * 100.0 / 4095.0;
  float lux = analogRead(LDR_PIN) * 100000.0 / 4095.0;   // quy đổi thô, đủ để mô phỏng
  time_t t = time(nullptr);
  if (t < 100000) t = now / 1000;                        // NTP chưa sẵn sàng: dùng tạm uptime

  const char *rule; float thr = 0;
  bool newPump;
  if (autoMode) newPump = decide(soil, th.temperature, th.humidity, lux, pumpOn, runS, idleS, &rule, &thr);
  else { newPump = manualPump; rule = "M_MANUAL"; }
  if (newPump) { runS += dt; idleS = 0; } else { runS = 0; idleS += dt; }
  bool changed = newPump != pumpOn;
  pumpOn = newPump;
  digitalWrite(PUMP_PIN, pumpOn);

  Sample s = {(uint32_t)t, th.temperature, th.humidity, soil, lux, pumpOn, "", "", thr};
  strlcpy(s.mode, autoMode ? "auto" : "manual", sizeof(s.mode));
  strlcpy(s.rule, rule, sizeof(s.rule));

  char msg[300];
  serialize(s, msg, sizeof(msg));
  Serial.println(msg);
  if (mqtt.connected()) {
    flushBuffer();
    mqtt.publish(tTelemetry.c_str(), msg);
    if (changed) mqtt.publish(tEvent.c_str(), msg);
  } else {
    pushBuffer(s);
    Serial.printf("[BUFFER] %d mau\n", bufCount);
  }
}
