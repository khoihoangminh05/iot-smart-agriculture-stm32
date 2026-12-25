// Test từng linh kiện thật qua Serial Monitor (115200, kết thúc dòng = Newline).
// Dùng TRƯỚC khi nạp firmware chính. Gõ "help" để xem lệnh.
// Thư viện: "DHT sensor library for ESPx" (DHTesp), PubSubClient.
// Lệnh wifi/mqtt cần file secrets.h (chép từ ../wokwi/secrets.example.h) đặt cạnh file này.

#include <WiFi.h>
#include <Wire.h>
#include <DHTesp.h>
#include <PubSubClient.h>
#if __has_include("secrets.h")
  #include "secrets.h"
  #define HAVE_SECRETS 1
#else
  #define HAVE_SECRETS 0
#endif

const int DHT_PIN = 15, SOIL_PIN = 34, RELAY_PIN = 32, SDA_PIN = 21, SCL_PIN = 22;
const int BH1750_ADDR = 0x23;
const unsigned long PUMP_TEST_MAX_MS = 5000;     // an toàn: lệnh "pump" không bao giờ chạy quá 5 giây

DHTesp dht;
int activeLevel = HIGH;                          // mức logic làm rơ-le đóng; đổi bằng lệnh "level lo"
unsigned long relayOffAt = 0;                    // 0 = không hẹn giờ
bool relayOn = false;

void relaySet(bool on) {
  digitalWrite(RELAY_PIN, on ? activeLevel : !activeLevel);
  relayOn = on;
  Serial.printf("[RELAY] %s (chan GPIO%d = %s)\n", on ? "DONG (bom chay)" : "NGAT", RELAY_PIN,
                (on ? activeLevel : !activeLevel) == HIGH ? "HIGH" : "LOW");
}

void help() {
  Serial.println(
    "\n=== HWTEST ===\n"
    "all          doc DHT22 + dat + BH1750 mot lan\n"
    "scan         quet I2C (BH1750 phai ra 0x23)\n"
    "lux          doc BH1750 (lux)\n"
    "dht          doc DHT22 (nhiet do, do am)\n"
    "dhtfind      do xem DHT22 dang noi vao chan nao\n"
    "soil         in 20 mau soil_raw (moi 0.5 s)\n"
    "cal dry      lay mau 3 s khi cam bien de KHO ngoai khong khi -> SOIL_RAW_DRY\n"
    "cal wet      lay mau 3 s khi cam vao COC NUOC (khong ngap mach) -> SOIL_RAW_WET\n"
    "relay on|off dong/ngat ro-le (nen nghe tieng tach, CHUA noi bom khi thu lan dau)\n"
    "level hi|lo  chon muc logic dong ro-le (module jumper L thi dung 'level lo')\n"
    "pump <giay>  dong ro-le toi da 5 giay roi tu ngat\n"
    "wifi         ket noi Wi-Fi trong secrets.h\n"
    "mqtt         ket noi broker.hivemq.com va gui 1 ban tin thu\n"
    "help         hien lai bang nay\n");
}

void doScan() {
  int n = 0;
  for (int a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) { Serial.printf("[I2C] thay thiet bi 0x%02X%s\n", a, a == BH1750_ADDR ? "  <- BH1750" : ""); n++; }
  }
  if (!n) Serial.println("[I2C] khong thay gi: kiem tra SDA=GPIO21, SCL=GPIO22, VCC=3V3, GND");
}

bool readLux(float &lux) {
  Wire.beginTransmission(BH1750_ADDR);
  Wire.write(0x10);                              // đo liên tục, độ phân giải cao
  if (Wire.endTransmission() != 0) return false;
  delay(180);                                    // thời gian đo tối đa của chế độ này
  if (Wire.requestFrom(BH1750_ADDR, 2) != 2) return false;
  uint16_t v = Wire.read() << 8;
  v |= Wire.read();
  lux = v / 1.2;
  return true;
}

void doLux() {
  float lux;
  if (readLux(lux)) Serial.printf("[BH1750] %.1f lux (che tay -> phai giam, soi den dien thoai -> phai tang)\n", lux);
  else Serial.println("[BH1750] LOI: khong doc duoc, chay 'scan' de kiem tra day");
}

void doDht() {
  TempAndHumidity th = dht.getTempAndHumidity();
  if (dht.getStatus() == 0 && !isnan(th.temperature)) Serial.printf("[DHT22] %.1f C, %.1f %%RH (hoi tay vao -> phai tang)\n", th.temperature, th.humidity);
  else Serial.printf("[DHT22] LOI: %s (cho >= 2 s giua 2 lan doc; kiem tra OUT=GPIO15, +=3V3)\n", dht.getStatusString());
}

// Dò xem DHT22 đang nối vào chân nào: gửi xung khởi động rồi đếm sườn xuống (DHT22 trả lời khoảng 41-42 sườn).
void doDhtFind() {
  const int pins[] = {15, 2, 4, 16, 17, 5, 18, 19, 23, 13, 12, 14, 27, 26, 25, 33};
  bool found = false;
  for (int p : pins) {
    pinMode(p, INPUT_PULLDOWN); delay(5);
    int idle = digitalRead(p);                   // 1 = có điện trở kéo lên bên ngoài (module DHT22 đang có nguồn)
    pinMode(p, OUTPUT_OPEN_DRAIN); digitalWrite(p, LOW); delay(2);
    pinMode(p, INPUT_PULLUP);
    int edges = 0, last = 1;
    unsigned long t0 = micros();
    while (micros() - t0 < 7000) { int v = digitalRead(p); if (last && !v) edges++; last = v; }
    Serial.printf("[DHTFIND] GPIO%-2d keo_len_ngoai=%d suon=%d%s\n", p, idle, edges, edges >= 35 ? "  <- DHT22 O DAY" : "");
    if (edges >= 35) found = true;
    pinMode(p, INPUT);
  }
  if (!found) Serial.println("[DHTFIND] khong chan nao co DHT22 tra loi");
  dht.setup(DHT_PIN, DHTesp::DHT22);
}

int soilAvg() {
  long s = 0;
  for (int i = 0; i < 10; i++) s += analogRead(SOIL_PIN);
  return s / 10;
}

void doSoil() {
  for (int i = 0; i < 20; i++) { Serial.printf("[SOIL] raw=%d\n", soilAvg()); delay(500); }
  Serial.println("Khoang gia tri: kho ~ cao (2500-3200), uot ~ thap (1000-1500). < 300 la dut day / thieu dien tro 100k.");
}

void doCal(const char *name) {
  int mn = 4095, mx = 0; long sum = 0, n = 0;
  unsigned long t0 = millis();
  while (millis() - t0 < 3000) { int v = soilAvg(); if (v < mn) mn = v; if (v > mx) mx = v; sum += v; n++; delay(50); }
  Serial.printf("[CAL %s] min=%d  tb=%ld  max=%d  -> chep %ld vao SOIL_RAW_%s trong sketch.ino\n",
                name, mn, sum / n, mx, sum / n, strcmp(name, "dry") == 0 ? "DRY" : "WET");
  if (mx - mn > 150) Serial.println("  CANH BAO: dao dong lon, giu cam bien yen va thu lai.");
}

void doWifi() {
#if HAVE_SECRETS
  Serial.printf("[WIFI] ket noi '%s'...\n", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  unsigned long t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 20000) delay(250);
  if (WiFi.status() == WL_CONNECTED) Serial.printf("[WIFI] OK, IP=%s, RSSI=%d dBm\n", WiFi.localIP().toString().c_str(), WiFi.RSSI());
  else Serial.printf("[WIFI] LOI sau 20 s (status=%d). ESP32 chi bat Wi-Fi 2.4 GHz.\n", WiFi.status());
#else
  Serial.println("[WIFI] chua co secrets.h (chep tu ../wokwi/secrets.example.h)");
#endif
}

void doMqtt() {
  if (WiFi.status() != WL_CONNECTED) { Serial.println("[MQTT] chay 'wifi' truoc"); return; }
  WiFiClient net;
  PubSubClient mq(net);
  mq.setServer("broker.hivemq.com", 1883);
  String id = String("hwtest-") + String((uint32_t)esp_random(), HEX);
  if (!mq.connect(id.c_str())) { Serial.printf("[MQTT] LOI state=%d\n", mq.state()); return; }
  bool ok = mq.publish("stm32nhom02/agri/hwtest", "{\"hello\":\"esp32-garden\"}");
  mq.disconnect();
  Serial.printf("[MQTT] connect OK, publish %s\n", ok ? "OK" : "LOI");
}

void handle(String c) {
  c.trim(); c.toLowerCase();
  if (c == "") return;
  if (c == "help") help();
  else if (c == "all") { doDht(); Serial.printf("[SOIL] raw=%d\n", soilAvg()); doLux(); }
  else if (c == "scan") doScan();
  else if (c == "lux") doLux();
  else if (c == "dht") doDht();
  else if (c == "dhtfind") doDhtFind();
  else if (c == "soil") doSoil();
  else if (c == "cal dry") doCal("dry");
  else if (c == "cal wet") doCal("wet");
  else if (c == "relay on") { relayOffAt = millis() + 30000; relaySet(true); Serial.println("(tu ngat sau 30 s neu quen)"); }
  else if (c == "relay off") { relayOffAt = 0; relaySet(false); }
  else if (c == "level hi") { activeLevel = HIGH; relaySet(false); Serial.println("[LEVEL] dong ro-le = HIGH"); }
  else if (c == "level lo") { activeLevel = LOW; relaySet(false); Serial.println("[LEVEL] dong ro-le = LOW (nho dat PUMP_ON_LEVEL = LOW trong sketch.ino)"); }
  else if (c.startsWith("pump ")) {
    long s = c.substring(5).toInt();
    if (s < 1) s = 1;
    if (s * 1000UL > PUMP_TEST_MAX_MS) { s = PUMP_TEST_MAX_MS / 1000; Serial.printf("(gioi han %ld s)\n", s); }
    relayOffAt = millis() + s * 1000UL;
    relaySet(true);
  }
  else if (c == "wifi") doWifi();
  else if (c == "mqtt") doMqtt();
  else Serial.println("Lenh khong hop le, go 'help'");
}

void setup() {
  digitalWrite(RELAY_PIN, !activeLevel);         // mức NGẮT trước khi bật chân ra
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, !activeLevel);
  Serial.begin(115200);
  Wire.begin(SDA_PIN, SCL_PIN);
  dht.setup(DHT_PIN, DHTesp::DHT22);
  delay(500);
  Serial.println("\n[BOOT] hwtest san sang");
  help();
}

void loop() {
  if (relayOffAt && (long)(millis() - relayOffAt) >= 0) { relayOffAt = 0; relaySet(false); }
  if (Serial.available()) handle(Serial.readStringUntil('\n'));
  delay(5);
}
