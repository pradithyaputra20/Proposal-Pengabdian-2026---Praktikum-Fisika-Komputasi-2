/**
 * esp32_master.ino — Smart Integrated Power Grid & Bug Preventer (Master Node)
 * Kompatibel dengan ESP32 Arduino Core 2.x (ESP-IDF 4.x) DAN Core 3.x (ESP-IDF 5.x).
 * Sesuai Technical Sheet Rev. 0:
 *  - PV Array 1.740 Wp (3x LESSO 580 Wp 3S), LiFePO4 51,2V 100Ah (80% DoD, cutoff 20%)
 *  - Wi-Fi SoftAP Lokal ("PowerGrid-Sawah", 192.168.4.1) + LittleFS (/index.html)
 *  - RS485 / Modbus RTU Master ke 3 Pole Remote Node (pola segitiga 10m)
 *  - Sensor Tabel 4: PV V/I, Battery V/I/SOC, DS18B20, SHT31, Capacitive Soil, E-Stop NC
 *  - Kendali Fail-Safe Sec. 7.4: Boot LOCKED_OFF, Hardware Watchdog, Timeout > 3 dtk
 */

#include <math.h>
#include <string.h>
#include <WiFi.h>
#include <WebServer.h>
#include <LittleFS.h>
#include <ArduinoJson.h>
#include <Wire.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <Adafruit_SHT31.h>
#include <esp_idf_version.h>
#include <esp_task_wdt.h>

// Versi Siap Pakai: default 0 (baca sensor fisik). Ubah ke 1 hanya untuk uji meja tanpa sensor.
#define USE_DUMMY_SENSORS 0

// Konfigurasi Wi-Fi AP Lokal (Offline di Lahan Persawahan)
const char* WIFI_AP_SSID = "PowerGrid-Sawah";
const char* WIFI_AP_PASS = "pkm2026sawah";
IPAddress AP_IP(192, 168, 4, 1);
IPAddress AP_GW(192, 168, 4, 1);
IPAddress AP_SUBNET(255, 255, 255, 0);

// Pinout ESP32 Master (Sesuai Tabel 4 & Gambar 2)
#define PIN_RS485_RX     16
#define PIN_RS485_TX     17
#define PIN_RS485_DE_RE  4
#define PIN_DS18B20_BAT  15
#define PIN_I2C_SDA      21
#define PIN_I2C_SCL      22
#define PIN_SOIL_ADC     34
#define PIN_PV_VOLT_ADC  35
#define PIN_SHUNT_ADC    32
#define PIN_BAT_VOLT_ADC 33
#define PIN_ESTOP_NC     27   // Normally Closed (HIGH = E-Stop ditekan / putus)
#define PIN_LOAD_RELAY   26   // Relay beban AC uji opsional
#define PIN_ALARM_BUZZER 25   // Output buzzer alarm aktif (daya rendah / sistem rusak)

#define RS485_TIMEOUT_MS 3000
#define WDT_TIMEOUT_S    8

WebServer server(80);
OneWire oneWire(PIN_DS18B20_BAT);
DallasTemperature batTempSensor(&oneWire);
Adafruit_SHT31 sht31 = Adafruit_SHT31();

struct PoleState {
  uint8_t id;
  uint8_t modbusAddr;
  bool on;
  bool online;
  float driverTempC;
  unsigned long lastRxMs;
};

struct SystemState {
  String mode;            // LOCKED_OFF | MANUAL | SCHEDULED
  bool estopLatched;
  float pvW;
  float pvV;
  float vocColdV;
  float socPct;
  bool loadOn;
  float loadW;
  float batTempC;
  float boxTempC;
  float airTempC;
  float airHumPct;
  float soilPct;
  float batV;
  float shuntA;
  bool alarmActive;
  String alarmReason;
  uint8_t schedStart;
  uint8_t schedEnd;
  uint8_t currentHour;
  uint8_t freqKhz;
  uint8_t dutyPct;
  PoleState poles[3];
} sysState = {
  "LOCKED_OFF", false,
  1380.0f, 126.2f, 169.7f, 84.0f,
  false, 0.0f,
  32.0f, 36.0f, 31.0f, 68.0f, 58.0f,
  53.1f, 0.0f, false, "OK",
  17, 6, 18, 32, 50,
  {
    {1, 1, false, true, 31.0f, 0},
    {2, 2, false, true, 31.0f, 0},
    {3, 3, false, true, 31.0f, 0}
  }
};

unsigned long lastPollMs = 0;
unsigned long lastHourTickMs = 0;

void initTaskWatchdog(uint32_t timeoutSeconds) {
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)
  esp_task_wdt_config_t wdtCfg = {
    .timeout_ms = timeoutSeconds * 1000UL,
    .idle_core_mask = (1 << portNUM_PROCESSORS) - 1,
    .trigger_panic = true
  };
  if (esp_task_wdt_reconfigure(&wdtCfg) != ESP_OK) {
    esp_task_wdt_init(&wdtCfg);
  }
#else
  esp_task_wdt_init(timeoutSeconds, true);
#endif
  esp_task_wdt_add(NULL);
}

uint16_t modbusCrc16(const uint8_t* buf, size_t len) {
  uint16_t crc = 0xFFFF;
  for (size_t i = 0; i < len; i++) {
    crc ^= buf[i];
    for (int b = 0; b < 8; b++) {
      if (crc & 0x0001) crc = (crc >> 1) ^ 0xA001;
      else crc >>= 1;
    }
  }
  return crc;
}

bool isWithinSchedule(uint8_t hour, uint8_t startHour, uint8_t endHour) {
  if (startHour == endHour) return true;
  if (startHour < endHour) return hour >= startHour && hour < endHour;
  return hour >= startHour || hour < endHour;
}

void forceAllPolesOff() {
  for (int i = 0; i < 3; i++) {
    sysState.poles[i].on = false;
  }
}

void enforceFailSafe() {
  if (!USE_DUMMY_SENSORS && digitalRead(PIN_ESTOP_NC) == HIGH) {
    sysState.estopLatched = true;
    sysState.mode = "LOCKED_OFF";
  }

  bool overTemp = (sysState.batTempC > 45.0f) || (sysState.boxTempC > 55.0f);
  bool lowCutoff = (sysState.socPct <= 20.0f);
  bool lowWarn = (sysState.socPct < 35.0f);
  bool overload = sysState.loadOn && (sysState.loadW > 2000.0f);
  bool pvOverVolt = (sysState.pvV >= 250.0f) || (sysState.vocColdV >= 250.0f);
  bool outsideSchedule = (sysState.mode == "SCHEDULED")
    && !isWithinSchedule(sysState.currentHour, sysState.schedStart, sysState.schedEnd);

  unsigned long now = millis();
  bool hasTimeout = false;
  bool driverOverTemp = false;
  for (int i = 0; i < 3; i++) {
    if (!USE_DUMMY_SENSORS && (now - sysState.poles[i].lastRxMs > RS485_TIMEOUT_MS)) {
      sysState.poles[i].online = false;
      sysState.poles[i].on = false;
    }
    if (!sysState.poles[i].online) hasTimeout = true;
    if (sysState.poles[i].driverTempC > 65.0f) {
      sysState.poles[i].on = false;
      driverOverTemp = true;
    }
  }

  if (sysState.estopLatched || overTemp || lowCutoff || pvOverVolt || sysState.mode == "LOCKED_OFF" || outsideSchedule) {
    forceAllPolesOff();
  }
  if (lowCutoff || sysState.estopLatched || overTemp || overload || pvOverVolt) {
    sysState.loadOn = false;
    sysState.loadW = 0.0f;
  }

  sysState.alarmActive = sysState.estopLatched || lowWarn || overTemp || overload || pvOverVolt || hasTimeout || driverOverTemp;
  if (sysState.estopLatched) sysState.alarmReason = "ESTOP";
  else if (lowCutoff) sysState.alarmReason = "CUTOFF_20";
  else if (overTemp) sysState.alarmReason = "OVERTEMP";
  else if (overload) sysState.alarmReason = "OVERLOAD";
  else if (pvOverVolt) sysState.alarmReason = "PV_OVERVOLT";
  else if (driverOverTemp) sysState.alarmReason = "DRIVER_OVERTEMP";
  else if (hasTimeout) sysState.alarmReason = "RS485_TIMEOUT";
  else if (lowWarn) sysState.alarmReason = "LOW_SOC";
  else sysState.alarmReason = "OK";

  digitalWrite(PIN_LOAD_RELAY, sysState.loadOn ? HIGH : LOW);
  digitalWrite(PIN_ALARM_BUZZER, sysState.alarmActive ? HIGH : LOW);
}

void sendCorsHeaders() {
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.sendHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  server.sendHeader("Access-Control-Allow-Headers", "Content-Type");
}

String buildStatusJson() {
  JsonDocument doc;
  doc["mode"] = sysState.mode;
  doc["estopLatched"] = sysState.estopLatched;
  doc["pvW"] = sysState.pvW;
  doc["pvV"] = sysState.pvV;
  doc["vocColdV"] = sysState.vocColdV;
  doc["socPct"] = sysState.socPct;
  doc["loadOn"] = sysState.loadOn;
  doc["loadW"] = sysState.loadOn ? sysState.loadW : 0.0f;
  doc["batTempC"] = sysState.batTempC;
  doc["boxTempC"] = sysState.boxTempC;
  doc["airTempC"] = sysState.airTempC;
  doc["airHumPct"] = sysState.airHumPct;
  doc["soilPct"] = sysState.soilPct;
  doc["batV"] = sysState.batV;
  doc["shuntA"] = sysState.shuntA;
  doc["alarmActive"] = sysState.alarmActive;
  doc["alarmReason"] = sysState.alarmReason;
  doc["currentHour"] = sysState.currentHour;
  doc["schedStart"] = sysState.schedStart;
  doc["schedEnd"] = sysState.schedEnd;
  doc["freqKhz"] = sysState.freqKhz;
  doc["dutyPct"] = sysState.dutyPct;

  JsonArray arr = doc["poles"].to<JsonArray>();
  for (int i = 0; i < 3; i++) {
    JsonObject p = arr.add<JsonObject>();
    p["id"] = sysState.poles[i].id;
    p["on"] = sysState.poles[i].on;
    p["online"] = sysState.poles[i].online;
    p["driverTempC"] = sysState.poles[i].driverTempC;
  }

  String out;
  serializeJson(doc, out);
  return out;
}

void handleRootIndex() {
  if (LittleFS.exists("/index.html")) {
    File f = LittleFS.open("/index.html", "r");
    server.streamFile(f, "text/html");
    f.close();
    return;
  }
  server.send(
    200,
    "text/html",
    "<!doctype html><html lang='id'><meta charset='utf-8'><body><h2>ESP32 Master Aktif</h2>"
    "<p>Upload <code>data/index.html</code> ke LittleFS atau gunakan aplikasi Android Power Grid Sawah.</p></body></html>"
  );
}

void handleApiStatus() {
  sendCorsHeaders();
  server.send(200, "application/json", buildStatusJson());
}

void handleApiControl() {
  sendCorsHeaders();
  if (!server.hasArg("plain")) {
    server.send(400, "application/json", "{\"error\":\"Body JSON kosong\"}");
    return;
  }
  JsonDocument doc;
  if (deserializeJson(doc, server.arg("plain"))) {
    server.send(400, "application/json", "{\"error\":\"JSON tidak valid\"}");
    return;
  }

  if (doc["estop"].is<const char*>()) {
    String act = doc["estop"].as<String>();
    if (act == "trigger") {
      sysState.estopLatched = true;
      sysState.mode = "LOCKED_OFF";
      forceAllPolesOff();
    } else if (act == "reset") {
      sysState.estopLatched = false;
      sysState.mode = "LOCKED_OFF";
    }
  }

  if (doc["mode"].is<const char*>()) {
    String nextMode = doc["mode"].as<String>();
    if (!sysState.estopLatched && (nextMode == "LOCKED_OFF" || nextMode == "MANUAL" || nextMode == "SCHEDULED")) {
      sysState.mode = nextMode;
      if (nextMode == "LOCKED_OFF") forceAllPolesOff();
    }
  }

  if (doc["clientHour"].is<int>()) {
    sysState.currentHour = constrain(doc["clientHour"].as<int>(), 0, 23);
    lastHourTickMs = millis();
  }

  if (doc["loadOn"].is<bool>()) {
    bool reqLoad = doc["loadOn"].as<bool>();
    float reqLoadW = doc["loadW"].is<float>() ? doc["loadW"].as<float>() : 350.0f;
    bool overTemp = (sysState.batTempC > 45.0f) || (sysState.boxTempC > 55.0f);
    bool pvOverVolt = (sysState.pvV >= 250.0f) || (sysState.vocColdV >= 250.0f);
    if (!reqLoad) {
      sysState.loadOn = false;
      sysState.loadW = 0.0f;
    } else if (sysState.socPct > 20.0f && !sysState.estopLatched && !overTemp && !pvOverVolt && reqLoadW >= 0.0f && reqLoadW <= 2000.0f) {
      sysState.loadOn = true;
      sysState.loadW = reqLoadW;
    }
  }

  if (doc["pole"].is<int>() && doc["on"].is<bool>()) {
    int id = doc["pole"].as<int>();
    bool targetOn = doc["on"].as<bool>();
    if (id >= 1 && id <= 3) {
      int idx = id - 1;
      bool overTemp = (sysState.batTempC > 45.0f) || (sysState.boxTempC > 55.0f);
      bool pvOverVolt = (sysState.pvV >= 250.0f) || (sysState.vocColdV >= 250.0f);
      bool schedOk = (sysState.mode != "SCHEDULED")
        || isWithinSchedule(sysState.currentHour, sysState.schedStart, sysState.schedEnd);
      if (!targetOn) {
        sysState.poles[idx].on = false;
      } else if (!sysState.estopLatched && !overTemp && !pvOverVolt && sysState.mode != "LOCKED_OFF" && schedOk && sysState.poles[idx].online && sysState.poles[idx].driverTempC <= 65.0f && sysState.socPct > 20.0f) {
        sysState.poles[idx].on = true;
      }
    }
  }

  enforceFailSafe();
  server.send(200, "application/json", buildStatusJson());
}

void handleApiConfig() {
  sendCorsHeaders();
  if (!server.hasArg("plain")) {
    server.send(400, "application/json", "{\"error\":\"Body JSON kosong\"}");
    return;
  }
  JsonDocument doc;
  if (deserializeJson(doc, server.arg("plain"))) {
    server.send(400, "application/json", "{\"error\":\"JSON tidak valid\"}");
    return;
  }
  if (doc["schedStart"].is<int>()) sysState.schedStart = constrain(doc["schedStart"].as<int>(), 0, 23);
  if (doc["schedEnd"].is<int>()) sysState.schedEnd = constrain(doc["schedEnd"].as<int>(), 0, 23);
  if (doc["freqKhz"].is<int>()) sysState.freqKhz = constrain(doc["freqKhz"].as<int>(), 20, 45);
  if (doc["dutyPct"].is<int>()) sysState.dutyPct = constrain(doc["dutyPct"].as<int>(), 10, 80);
  if (doc["clientHour"].is<int>()) {
    sysState.currentHour = constrain(doc["clientHour"].as<int>(), 0, 23);
    lastHourTickMs = millis();
  }
  enforceFailSafe();
  server.send(200, "application/json", buildStatusJson());
}

void readSensors() {
  if (USE_DUMMY_SENSORS) {
    sysState.airTempC = 30.8f + 0.4f * sinf(millis() / 15000.0f);
    float ocv = 49.0f + (sysState.socPct / 100.0f) * 5.2f;
    float loadDcW = sysState.loadOn ? (sysState.loadW / 0.90f) : 18.0f;
    sysState.shuntA = (sysState.pvW * 0.95f - loadDcW - 10.0f) / ocv;
    sysState.batV = constrain(ocv + sysState.shuntA * 0.025f, 44.8f, 58.4f);
    for (int i = 0; i < 3; i++) {
      sysState.poles[i].lastRxMs = millis();
      sysState.poles[i].online = true;
      sysState.poles[i].driverTempC = sysState.poles[i].on ? 34.5f : 30.5f;
    }
    return;
  }

  batTempSensor.requestTemperatures();
  float tBat = batTempSensor.getTempCByIndex(0);
  if (tBat > -50.0f && tBat < 120.0f) sysState.batTempC = tBat;

  float tAir = sht31.readTemperature();
  float hAir = sht31.readHumidity();
  if (!isnan(tAir)) {
    sysState.airTempC = tAir;
    sysState.boxTempC = tAir + 4.0f; // Ganti dengan sensor enclosure terpisah jika dipasang
  }
  if (!isnan(hAir)) sysState.airHumPct = hAir;

  int rawSoil = analogRead(PIN_SOIL_ADC);
  sysState.soilPct = constrain(map(rawSoil, 3200, 1200, 0, 100), 0, 100);

  int rawPv = analogRead(PIN_PV_VOLT_ADC);
  sysState.pvV = (rawPv / 4095.0f) * 200.0f;

  int rawBat = analogRead(PIN_BAT_VOLT_ADC);
  float batV = (rawBat / 4095.0f) * 65.0f;
  sysState.batV = batV;
  // Estimasi awal SOC (ganti dengan data BMS RS485/CAN saat tersedia per Tabel 4)
  sysState.socPct = constrain(((batV - 44.8f) / (54.4f - 44.8f)) * 100.0f, 5.0f, 100.0f);

  int rawShunt = analogRead(PIN_SHUNT_ADC);
  sysState.shuntA = ((rawShunt - 2048.0f) / 2048.0f) * 50.0f;
  float loadDcW = sysState.loadOn ? (sysState.loadW / 0.90f) : 18.0f;
  float netDcW = sysState.shuntA * batV;
  sysState.pvW = fmaxf(0.0f, netDcW + loadDcW);
}

void pollRs485Poles() {
  if (USE_DUMMY_SENSORS) return;

  for (int i = 0; i < 3; i++) {
    while (Serial2.available()) {
      Serial2.read();
    }

    uint8_t frame[8];
    frame[0] = sysState.poles[i].modbusAddr;
    frame[1] = 0x06;
    frame[2] = sysState.dutyPct;
    frame[3] = 0x01;
    frame[4] = sysState.poles[i].on ? 0x01 : 0x00;
    frame[5] = sysState.freqKhz;
    uint16_t crc = modbusCrc16(frame, 6);
    frame[6] = crc & 0xFF;
    frame[7] = (crc >> 8) & 0xFF;

    digitalWrite(PIN_RS485_DE_RE, HIGH);
    Serial2.write(frame, 8);
    Serial2.flush();
    digitalWrite(PIN_RS485_DE_RE, LOW);

    unsigned long waitStart = millis();
    uint8_t rx[8] = {0};
    int rxLen = 0;
    while (millis() - waitStart < 45) {
      if (Serial2.available()) {
        uint8_t b = (uint8_t)Serial2.read();
        if (rxLen < 8) {
          rx[rxLen++] = b;
        } else {
          memmove(rx, rx + 1, 7);
          rx[7] = b;
        }
        if (rxLen == 8 && rx[0] == sysState.poles[i].modbusAddr && rx[1] == 0x06 && rx[3] == 0x01) {
          uint16_t rxCrc = rx[6] | (rx[7] << 8);
          if (rxCrc == modbusCrc16(rx, 6)) {
            sysState.poles[i].online = true;
            sysState.poles[i].lastRxMs = millis();
            sysState.poles[i].on = (rx[4] == 0x01);
            sysState.poles[i].driverTempC = rx[5];
            break;
          }
        }
      }
    }
  }
}

void setup() {
  Serial.begin(115200);

  pinMode(PIN_ESTOP_NC, INPUT_PULLUP);
  pinMode(PIN_LOAD_RELAY, OUTPUT);
  digitalWrite(PIN_LOAD_RELAY, LOW);
  pinMode(PIN_ALARM_BUZZER, OUTPUT);
  digitalWrite(PIN_ALARM_BUZZER, LOW);

  pinMode(PIN_RS485_DE_RE, OUTPUT);
  digitalWrite(PIN_RS485_DE_RE, LOW);
  Serial2.begin(9600, SERIAL_8N1, PIN_RS485_RX, PIN_RS485_TX);

  // Sec. 7.4 Rule 1: Boot wajib aman (LOCKED_OFF, semua pole OFF)
  sysState.mode = "LOCKED_OFF";
  forceAllPolesOff();

  if (!USE_DUMMY_SENSORS) {
    for (int i = 0; i < 3; i++) {
      sysState.poles[i].online = false;
    }
    Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
    batTempSensor.begin();
    sht31.begin(0x44);
  }

  LittleFS.begin(true);

  WiFi.mode(WIFI_AP);
  WiFi.softAPConfig(AP_IP, AP_GW, AP_SUBNET);
  WiFi.softAP(WIFI_AP_SSID, WIFI_AP_PASS);

  server.on("/", HTTP_GET, handleRootIndex);
  server.on("/api/status", HTTP_GET, handleApiStatus);
  server.on("/api/control", HTTP_POST, handleApiControl);
  server.on("/api/config", HTTP_POST, handleApiConfig);
  server.on("/api/status", HTTP_OPTIONS, []() { sendCorsHeaders(); server.send(204); });
  server.on("/api/control", HTTP_OPTIONS, []() { sendCorsHeaders(); server.send(204); });
  server.on("/api/config", HTTP_OPTIONS, []() { sendCorsHeaders(); server.send(204); });
  server.begin();

  initTaskWatchdog(WDT_TIMEOUT_S);
}

void loop() {
  esp_task_wdt_reset();
  server.handleClient();

  unsigned long now = millis();
  if (now - lastHourTickMs >= 3600000UL) {
    lastHourTickMs = now;
    sysState.currentHour = (sysState.currentHour + 1) % 24;
  }
  if (now - lastPollMs >= 1000) {
    lastPollMs = now;
    readSensors();
    pollRs485Poles();
    enforceFailSafe();
  }
}
