/**
 * esp32_pole_node.ino — Smart Integrated Power Grid & Bug Preventer (Remote Pole Node)
 * Kompatibel dengan ESP32 Arduino Core 2.x (ESP-IDF 4.x) DAN Core 3.x (ESP-IDF 5.x).
 * Sesuai Technical Sheet Rev. 0 Sec. 7.1, 7.4 & 8.2:
 *  - Alamat Modbus RS485 per pole: #1 (Barat), #2 (Timur), atau #3 (Utara)
 *  - Transduser ultrasonik digerakkan melalui Driver MOSFET PWM (LEDC 20-45 kHz),
 *    JANGAN menghubungkan transduser langsung ke pin GPIO ESP32.
 *  - Fail-safe wajib: Boot OFF, matikan output otomatis jika heartbeat Master putus > 3 detik
 *    atau suhu driver > 65°C.
 */

#include <math.h>
#include <string.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <esp_idf_version.h>
#include <esp_task_wdt.h>

// Ganti alamat menjadi 1, 2, atau 3 untuk masing-masing tiang di segitiga 10m
#define POLE_MODBUS_ADDR    1

#define PIN_RS485_RX        16
#define PIN_RS485_TX        17
#define PIN_RS485_DE_RE     4
#define PIN_MOSFET_PWM      25   // Menuju gate driver MOSFET transduser ultrasonik
#define PIN_DS18B20_DRV     15

#define PWM_CHANNEL         0
#define PWM_RES_BITS        8
#define FAILSAFE_TIMEOUT_MS 3000
#define DRIVER_MAX_TEMP_C   65.0f
#define WDT_TIMEOUT_S       6

OneWire oneWire(PIN_DS18B20_DRV);
DallasTemperature drvTempSensor(&oneWire);

bool actuatorOn = false;
uint8_t freqKhz = 32;
uint8_t dutyPct = 50;
float driverTempC = 30.0f;
unsigned long lastHeartbeatMs = 0;
unsigned long lastTempReadMs = 0;
uint8_t rxBuf[8] = {0};
uint8_t rxCount = 0;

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

void applyPwmOutput() {
  if (!actuatorOn || driverTempC > DRIVER_MAX_TEMP_C) {
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)
    ledcWrite(PIN_MOSFET_PWM, 0);
#else
    ledcWrite(PWM_CHANNEL, 0);
#endif
    return;
  }
  uint32_t freqHz = (uint32_t)constrain(freqKhz, 20, 45) * 1000UL;
  uint32_t dutyVal = map(constrain(dutyPct, 10, 80), 0, 100, 0, 255);
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)
  ledcChangeFrequency(PIN_MOSFET_PWM, freqHz, PWM_RES_BITS);
  ledcWrite(PIN_MOSFET_PWM, dutyVal);
#else
  ledcSetup(PWM_CHANNEL, freqHz, PWM_RES_BITS);
  ledcWrite(PWM_CHANNEL, dutyVal);
#endif
}

void setup() {
  Serial.begin(115200);

  pinMode(PIN_RS485_DE_RE, OUTPUT);
  digitalWrite(PIN_RS485_DE_RE, LOW);
  Serial2.begin(9600, SERIAL_8N1, PIN_RS485_RX, PIN_RS485_TX);

  // Sec. 7.4 Rule 1: Output wajib OFF saat boot
  actuatorOn = false;
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 0, 0)
  ledcAttach(PIN_MOSFET_PWM, 32000, PWM_RES_BITS);
  ledcWrite(PIN_MOSFET_PWM, 0);
#else
  ledcSetup(PWM_CHANNEL, 32000, PWM_RES_BITS);
  ledcAttachPin(PIN_MOSFET_PWM, PWM_CHANNEL);
  ledcWrite(PWM_CHANNEL, 0);
#endif

  drvTempSensor.begin();
  initTaskWatchdog(WDT_TIMEOUT_S);
}

void loop() {
  esp_task_wdt_reset();

  while (Serial2.available()) {
    uint8_t b = (uint8_t)Serial2.read();
    if (rxCount < 8) {
      rxBuf[rxCount++] = b;
    } else {
      memmove(rxBuf, rxBuf + 1, 7);
      rxBuf[7] = b;
    }

    if (rxCount == 8) {
      uint16_t rxCrc = rxBuf[6] | (rxBuf[7] << 8);
      if (rxBuf[0] == POLE_MODBUS_ADDR && rxBuf[1] == 0x06 && rxBuf[3] == 0x01 && rxCrc == modbusCrc16(rxBuf, 6)) {
        rxCount = 0;
        lastHeartbeatMs = millis();
        uint8_t reqDuty = rxBuf[2];
        bool reqOn = (rxBuf[4] == 0x01);
        uint8_t reqFreq = rxBuf[5];
        if (reqDuty >= 10 && reqDuty <= 80) dutyPct = reqDuty;
        if (reqFreq >= 20 && reqFreq <= 45) freqKhz = reqFreq;
        actuatorOn = reqOn && (driverTempC <= DRIVER_MAX_TEMP_C);
        applyPwmOutput();

        uint8_t tx[8];
        tx[0] = POLE_MODBUS_ADDR;
        tx[1] = 0x06;
        tx[2] = dutyPct;
        tx[3] = 0x01;
        tx[4] = actuatorOn ? 0x01 : 0x00;
        tx[5] = (uint8_t)constrain((int)roundf(driverTempC), 0, 120);
        uint16_t txCrc = modbusCrc16(tx, 6);
        tx[6] = txCrc & 0xFF;
        tx[7] = (txCrc >> 8) & 0xFF;

        digitalWrite(PIN_RS485_DE_RE, HIGH);
        Serial2.write(tx, 8);
        Serial2.flush();
        digitalWrite(PIN_RS485_DE_RE, LOW);
      }
    }
  }

  unsigned long now = millis();
  if (now - lastTempReadMs >= 1000) {
    lastTempReadMs = now;
    drvTempSensor.requestTemperatures();
    float t = drvTempSensor.getTempCByIndex(0);
    if (t > -50.0f && t < 120.0f) driverTempC = t;
  }

  // Sec. 7.4 Rule 3 & 4: Watchdog komunikasi RS485 > 3 detik -> matikan output
  if (actuatorOn && (now - lastHeartbeatMs > FAILSAFE_TIMEOUT_MS || driverTempC > DRIVER_MAX_TEMP_C)) {
    actuatorOn = false;
    applyPwmOutput();
  }
}
