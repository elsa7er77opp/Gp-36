// esp32_devkit_hub.ino - GP36 perception pod: ESP32 DevKit sensor hub.
// Reads TF-Luna (UART2), 2x HC-SR04, 2x MPU6050 + OLED (I2C), 2x LM393 encoders, battery voltage;
// sends them to the laptop over Wi-Fi UDP; drives the L298N only while the laptop keeps sending
// valid DRIVE commands and the range data is fresh (fail-safe STOP otherwise).
//
// STATUS: source prepared 20 Nov 2026. NOT compiled on the target, NOT flashed, NOT tested on hardware.
// 2026-11-27 (owner approval, review/plan_W10/PROMPT_FIRMWARE_BRAKE_PI.md): STOP = active short brake for every stop
// reason; EN low until setup() is done; optional closed-loop wheel speed (SPEED command, speed_pi.h).
// Compiled for ESP32 and host-tested only; NOT flashed, NOT verified on hardware (review/stage67/FIRMWARE_BRAKE_PI.md).
// Before flashing: confirm the delivered board, check the pin map (config.h) and get Ahmed's approval.
//
// Board: "ESP32 Dev Module" (Arduino IDE, esp32 core by Espressif 2.x or 3.x).
// Libraries: Adafruit SSD1306, Adafruit GFX (Library Manager). Everything else is in the esp32 core.

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "config.h"
#include "hub_logic.h"
#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "secrets_example.h"
#warning "secrets.h not found - using secrets_example.h placeholders (Wi-Fi will not connect)"
#endif

// ---------------- Globals ------------------------------------------------------------
static WiFiUDP udpCmd, udpData;
static IPAddress laptopIp;
static Adafruit_SSD1306 oled(128, 64, &Wire, -1);
static bool oledOk = false, mpuLeftOk = false, mpuRightOk = false;

static LunaParser luna;
static uint32_t lastLunaMs = 0;
static bool haveLuna = false;

// Ultrasonic: measured with interrupts so the loop never blocks.
static volatile uint32_t usRiseUs[2] = {0, 0}, usPulseUs[2] = {0, 0};
static volatile bool usDone[2] = {false, false};
static int16_t usCm[2] = {-1, -1};
static uint32_t usLastMs[2] = {0, 0};
static uint8_t usNext = 0;
static uint32_t usTrigMs = 0;

static volatile uint32_t encCount[2] = {0, 0};
static EdgeSpeed encSpeed[2];                   // edge-period speed estimate per wheel (speed_pi.h)
static HubSpeedCtl speedCtl;
static uint32_t lastPiMs = 0;
static bool motorsReady = false;                // false until setup() is done: bridge stays OFF (EN low)

static Command lastCmd;
static bool haveCmd = false;
static uint32_t lastCmdMs = 0;

static MotorOut motor{0, 0, REASON_BOOT};
static uint32_t statusSeq = 0, imuSeq = 0;
static uint32_t lastStatusMs = 0, lastOledMs = 0, lastImuUs = 0;

struct ImuSample { uint32_t t_us; int16_t v[12]; };
static ImuSample imuBuf[IMU_BATCH];
static uint8_t imuN = 0;
static ImuSample lastImu;                        // newest sample, for the OLED only
static bool haveImu = false;

static const HubLimits LIMITS = {CMD_TIMEOUT_MS, LUNA_TIMEOUT_MS, LOCAL_STOP_CM, MAX_PWM};

// ---------------- Interrupts -----------------------------------------------------------
void IRAM_ATTR echoIsr(uint8_t i, uint8_t pin) {
  uint32_t t = micros();
  if (digitalRead(pin)) usRiseUs[i] = t;
  else { usPulseUs[i] = t - usRiseUs[i]; usDone[i] = true; }
}
void IRAM_ATTR echoL() { echoIsr(0, PIN_US_L_ECHO); }
void IRAM_ATTR echoR() { echoIsr(1, PIN_US_R_ECHO); }
void IRAM_ATTR encL() { encCount[0] = encCount[0] + 1; edge_speed_on_edge(&encSpeed[0], micros()); }
void IRAM_ATTR encR() { encCount[1] = encCount[1] + 1; edge_speed_on_edge(&encSpeed[1], micros()); }

// ---------------- Motors (L298N) ----------------------------------------------------------
static void pwmSetup(uint8_t pin) {
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(pin, 1000, 8);
#else
  static uint8_t ch = 0;
  ledcSetup(ch, 1000, 8);
  ledcAttachPin(pin, ch);
  ch++;
#endif
}
static void pwmWrite(uint8_t pin, uint8_t ch, uint8_t duty) {
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
  (void)ch; ledcWrite(pin, duty);
#else
  (void)pin; ledcWrite(ch, duty);
#endif
}
static void motorSide(int16_t v, uint8_t mode, uint8_t en, uint8_t ch, uint8_t a, uint8_t b) {
  if (mode == MOTOR_BRAKE) {                    // L298 fast motor stop: Ven = H, C = D (both LOW)
    digitalWrite(a, LOW); digitalWrite(b, LOW); pwmWrite(en, ch, (uint8_t)BRAKE_PWM); return;
  }
  if (mode != MOTOR_RUN) v = 0;                 // MOTOR_OFF (before init): bridge off
  if (v > 0)      { digitalWrite(a, HIGH); digitalWrite(b, LOW);  pwmWrite(en, ch, (uint8_t)v); }
  else if (v < 0) { digitalWrite(a, LOW);  digitalWrite(b, HIGH); pwmWrite(en, ch, (uint8_t)(-v)); }
  else            { digitalWrite(a, LOW);  digitalWrite(b, LOW);  pwmWrite(en, ch, 0); }
}
static void applyMotors(const MotorOut& m) {
  motorSide(m.left,  m.mode, PIN_MOT_ENA, 0, PIN_MOT_IN1, PIN_MOT_IN2);
  motorSide(m.right, m.mode, PIN_MOT_ENB, 1, PIN_MOT_IN3, PIN_MOT_IN4);
}
[[maybe_unused]] static MotorOut motorRun(int16_t l, int16_t r) { MotorOut m{l, r, REASON_NONE}; m.mode = MOTOR_RUN; return m; }
static MotorOut motorBrake(uint8_t why) { MotorOut m{0, 0, why}; m.mode = MOTOR_BRAKE; return m; }
static void motorsInitStopped() {
  // Safe state first: EN pins driven LOW as plain GPIO before the PWM peripheral is attached (EN low = bridge off).
  pinMode(PIN_MOT_ENA, OUTPUT); pinMode(PIN_MOT_ENB, OUTPUT);
  digitalWrite(PIN_MOT_ENA, LOW); digitalWrite(PIN_MOT_ENB, LOW);
  pinMode(PIN_MOT_IN1, OUTPUT); pinMode(PIN_MOT_IN2, OUTPUT);
  pinMode(PIN_MOT_IN3, OUTPUT); pinMode(PIN_MOT_IN4, OUTPUT);
  digitalWrite(PIN_MOT_IN1, LOW); digitalWrite(PIN_MOT_IN2, LOW);
  digitalWrite(PIN_MOT_IN3, LOW); digitalWrite(PIN_MOT_IN4, LOW);
  pwmSetup(PIN_MOT_ENA); pwmSetup(PIN_MOT_ENB);
  applyMotors(MotorOut{0, 0, REASON_BOOT});     // mode MOTOR_OFF (default): EN duty 0
}
static void wheelSpeeds(float out[2]) {
  uint32_t nowUs = micros();
  for (int i = 0; i < 2; i++) {
    noInterrupts(); EdgeSpeed copy = encSpeed[i]; interrupts();   // consistent pair of edge times
    out[i] = edge_speed_get(&copy, nowUs);
  }
}

// ---------------- MPU6050 ------------------------------------------------------------------
static bool mpuWrite(uint8_t addr, uint8_t reg, uint8_t val) {
  Wire.beginTransmission(addr); Wire.write(reg); Wire.write(val);
  return Wire.endTransmission() == 0;
}
static bool mpuInit(uint8_t addr) {
  Wire.beginTransmission(addr); Wire.write(0x75);            // WHO_AM_I
  if (Wire.endTransmission(false) != 0) { Serial.printf("MPU 0x%02X: no answer on I2C\n", addr); return false; }
  if (Wire.requestFrom((int)addr, 1) != 1) { Serial.printf("MPU 0x%02X: WHO_AM_I not read\n", addr); return false; }
  uint8_t who = Wire.read();
  Serial.printf("MPU 0x%02X: WHO_AM_I=0x%02X\n", addr, who);  // 2026-12-18: diagnose clone modules
  // MPU6050 answers 0x68; the bench clone modules answer 0x74 (0x68 addr) and 0x70 (0x69 addr) with the same
  // registers used below. Like test03, accept any real answer; 0x00 / 0xFF = bus fault.
  if (who == 0x00 || who == 0xFF) return false;
  return mpuWrite(addr, 0x6B, 0x00) &&                        // wake up, internal clock
         mpuWrite(addr, 0x1A, 0x02) &&                        // DLPF ~94 Hz (sampling 200 Hz)
         mpuWrite(addr, 0x1B, 0x08) &&                        // gyro +-500 dps (65.5 LSB/dps)
         mpuWrite(addr, 0x1C, 0x10);                          // accel +-8 g (4096 LSB/g)
}
static bool mpuRead(uint8_t addr, int16_t* out6) {
  Wire.beginTransmission(addr); Wire.write(0x3B);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((int)addr, 14) != 14) return false;
  uint8_t b[14];
  for (int i = 0; i < 14; i++) b[i] = Wire.read();
  out6[0] = (b[0] << 8) | b[1];  out6[1] = (b[2] << 8) | b[3];  out6[2] = (b[4] << 8) | b[5];
  out6[3] = (b[8] << 8) | b[9];  out6[4] = (b[10] << 8) | b[11]; out6[5] = (b[12] << 8) | b[13];
  return true;
}

// ---------------- Sensors -----------------------------------------------------------------
static void pollLuna() {
  while (Serial2.available()) {
    if (luna.feed((uint8_t)Serial2.read())) { lastLunaMs = millis(); haveLuna = true; }
  }
}
static void pollUltrasonic() {
  uint32_t now = millis();
  for (uint8_t i = 0; i < 2; i++) {
    if (usDone[i]) {
      noInterrupts(); uint32_t p = usPulseUs[i]; usDone[i] = false; interrupts();
      usCm[i] = (p > US_TIMEOUT_US) ? -1 : hub_us_to_cm(p);
      usLastMs[i] = now;
    }
  }
  if (now - usTrigMs >= US_PERIOD_MS) {          // alternate left / right
    uint8_t i = usNext; usNext ^= 1; usTrigMs = now;
    if (now - usLastMs[i] > 3 * US_PERIOD_MS) usCm[i] = -1;   // no echo -> mark invalid
    uint8_t trig = (i == 0) ? PIN_US_L_TRIG : PIN_US_R_TRIG;
    digitalWrite(trig, HIGH); delayMicroseconds(10); digitalWrite(trig, LOW);
  }
}
static void sampleImu() {
  uint32_t nowUs = micros();
  if (nowUs - lastImuUs < IMU_PERIOD_US) return;
  lastImuUs += IMU_PERIOD_US;
  if (nowUs - lastImuUs > 4 * IMU_PERIOD_US) lastImuUs = nowUs;   // re-sync after a long stall
  ImuSample& s = imuBuf[imuN];
  s.t_us = nowUs;
  bool okL = mpuLeftOk && mpuRead(MPU_LEFT_ADDR, &s.v[0]);
  bool okR = mpuRightOk && mpuRead(MPU_RIGHT_ADDR, &s.v[6]);
  if (!okL) for (int k = 0; k < 6; k++) s.v[k] = INT16_MIN;       // INT16_MIN = missing
  if (!okR) for (int k = 6; k < 12; k++) s.v[k] = INT16_MIN;
  lastImu = s; haveImu = true;
  if (++imuN >= IMU_BATCH) {
    // I,<seq>,<n>,then n x (t_us, axL,ayL,azL,gxL,gyL,gzL, axR,ayR,azR,gxR,gyR,gzR)
    static char pkt[1100];
    int len = snprintf(pkt, sizeof(pkt), "I,%lu,%u", (unsigned long)imuSeq++, (unsigned)imuN);
    for (uint8_t j = 0; j < imuN && len < (int)sizeof(pkt) - 120; j++) {
      len += snprintf(pkt + len, sizeof(pkt) - len, ",%lu", (unsigned long)imuBuf[j].t_us);
      for (int k = 0; k < 12; k++) len += snprintf(pkt + len, sizeof(pkt) - len, ",%d", imuBuf[j].v[k]);
    }
    if (WiFi.status() == WL_CONNECTED) {
      udpData.beginPacket(laptopIp, UDP_DATA_PORT); udpData.write((const uint8_t*)pkt, len); udpData.endPacket();
    }
    imuN = 0;
  }
}
static uint16_t readVbatMv() {
  // 18/12: one ADC sample jumped a lot -> mean of 16 samples, then a slow filter (called ~54 times/s, ~0.4 s smoothing).
  static float filt = -1.0f;
  uint32_t sum = 0;
  for (int k = 0; k < 16; k++) sum += analogReadMilliVolts(PIN_VBAT);
  float mv = (sum / 16.0f) * VBAT_DIVIDER * VBAT_CAL;
  filt = (filt < 0.0f) ? mv : filt + 0.05f * (mv - filt);
  return (uint16_t)filt;
}

// ---------------- Network -------------------------------------------------------------------
static void pollCommands() {
  int size;
  while ((size = udpCmd.parsePacket()) > 0) {
    uint32_t rxUs = micros();
    char buf[96];
    int n = udpCmd.read(buf, sizeof(buf) - 1);
    if (n <= 0) continue;
    buf[n] = 0;
    Command c;
    if (!hub_parse_command(buf, c)) continue;
    if (c.type == 'P') {                         // time sync: reply with receive and send times
      char out[96];
      int len = snprintf(out, sizeof(out), "Q,%lu,%llu,%lu,%lu", (unsigned long)c.seq,
                         (unsigned long long)c.laptop_t, (unsigned long)rxUs, (unsigned long)micros());
      udpData.beginPacket(laptopIp, UDP_DATA_PORT); udpData.write((const uint8_t*)out, len); udpData.endPacket();
    } else {
      if (haveCmd && c.seq <= lastCmd.seq && lastCmd.seq - c.seq < 1000) continue;  // old/duplicate packet
      lastCmd = c; haveCmd = true; lastCmdMs = millis();
    }
  }
}
static void sendStatus() {
  uint32_t now = millis();
  // S,seq,t_us,reasons,motL,motR,luna_cm,luna_amp,luna_age_ms,usL_cm,usR_cm,usL_age_ms,usR_age_ms,
  //   encL,encR,vbat_mV,cmd_age_ms,last_cmd_seq,luna_bad,rssi
  char out[200];
  int len = snprintf(out, sizeof(out),
    "S,%lu,%lu,%u,%d,%d,%d,%u,%ld,%d,%d,%lu,%lu,%lu,%lu,%u,%ld,%lu,%lu,%d",
    (unsigned long)statusSeq++, (unsigned long)micros(), motor.reasons, motor.left, motor.right,
    luna.dist_cm, luna.amp, haveLuna ? (long)(now - lastLunaMs) : -1L,
    usCm[0], usCm[1], (unsigned long)(now - usLastMs[0]), (unsigned long)(now - usLastMs[1]),
    (unsigned long)encCount[0], (unsigned long)encCount[1], readVbatMv(),
    haveCmd ? (long)(now - lastCmdMs) : -1L, (unsigned long)lastCmd.seq,
    (unsigned long)luna.bad_frames, (int)WiFi.RSSI());
  if (WiFi.status() == WL_CONNECTED) {
    udpData.beginPacket(laptopIp, UDP_DATA_PORT); udpData.write((const uint8_t*)out, len); udpData.endPacket();
  }
}
// 18/12: battery percent for the OLED, 2S Li-ion, from the voltage per cell. APPROXIMATE: voltage under load,
// generic Li-ion curve (not measured for these cells, not a fuel gauge).
static int battPercent(uint16_t packMv) {
  static const uint16_t cellMv[] = {3300, 3600, 3700, 3750, 3800, 3900, 4000, 4100, 4200};
  static const uint8_t  pct[]    = {   0,    5,   12,   25,   40,   65,   80,   90,  100};
  uint16_t c = packMv / 2;
  if (c <= cellMv[0]) return 0;
  for (int i = 1; i < 9; i++)
    if (c <= cellMv[i]) return pct[i - 1] + (int)((c - cellMv[i - 1]) * (pct[i] - pct[i - 1]) / (cellMv[i] - cellMv[i - 1]));
  return 100;
}
static void oledImuLine(const char* name, int base) {
  if (!haveImu || lastImu.v[base] == INT16_MIN) { oled.printf("%s MISSING\n", name); return; }
  // accel +-8 g = 4096 LSB/g (mpuInit)
  oled.printf("%s%5.2f%6.2f%6.2f\n", name, lastImu.v[base] / 4096.0f, lastImu.v[base + 1] / 4096.0f,
              lastImu.v[base + 2] / 4096.0f);
}
static void drawOled() {
  // 8 lines x 21 characters (128x64, text size 1). Same data as the S/I packets, plus IP and uptime.
  if (!oledOk) return;
  bool wifiOk = WiFi.status() == WL_CONNECTED;
  oled.clearDisplay(); oled.setTextSize(1); oled.setTextColor(SSD1306_WHITE); oled.setCursor(0, 0);
  if (wifiOk) oled.printf("%s why:%02X %ddBm\n", motor.stopped() ? "STOP" : "DRIVE", motor.reasons, (int)WiFi.RSSI());
  else        oled.printf("%s why:%02X noWiFi\n", motor.stopped() ? "STOP" : "DRIVE", motor.reasons);
  oled.printf("IP %s\n", wifiOk ? WiFi.localIP().toString().c_str() : "-");
  oled.printf("US L%4d R%4d cm\n", usCm[0], usCm[1]);
  oled.printf("ENC L%6lu R%6lu\n", (unsigned long)encCount[0], (unsigned long)encCount[1]);
  oledImuLine("68 ", 0);
  oledImuLine("69 ", 6);
  bool lunaOk = haveLuna && (millis() - lastLunaMs) < LUNA_TIMEOUT_MS;
  uint16_t mv = readVbatMv();
  char lunaTxt[8], batTxt[16];
  if (lunaOk) snprintf(lunaTxt, sizeof(lunaTxt), "%d", luna.dist_cm); else strcpy(lunaTxt, "--");
  if (mv >= 5500) snprintf(batTxt, sizeof(batTxt), "%.1fV %d%%", mv / 1000.0f, battPercent(mv));   // 2S pack
  else if (mv >= 3000) snprintf(batTxt, sizeof(batTxt), "%.1fV", mv / 1000.0f);   // switch OFF: USB back-feed
  else strcpy(batTxt, "--");                                                       // < 3 V = no divider
  oled.printf("Luna %s Bat %s\n", lunaTxt, batTxt);
  oled.printf("t = %lu s", (unsigned long)(millis() / 1000));
  oled.display();   // ~25 ms on the shared I2C bus: IMU samples carry their own timestamps, so gaps are visible
}

// ---------------- Bench test modes (one part at a time) ------------------------------------
#if TEST_MODE != 0
static void benchLoop() {
  static uint32_t last = 0;
  (void)last;
#if TEST_MODE == 1
  pollLuna();
  if (millis() - last > 100) { last = millis(); Serial.printf("TF-Luna dist=%d cm amp=%u bad=%lu age=%lu ms\n",
      luna.dist_cm, luna.amp, (unsigned long)luna.bad_frames, (unsigned long)(millis() - lastLunaMs)); }
#elif TEST_MODE == 2
  pollUltrasonic();
  if (millis() - last > 200) { last = millis(); Serial.printf("HC-SR04 left=%d cm right=%d cm\n", usCm[0], usCm[1]); }
#elif TEST_MODE == 3
  if (millis() - last > 100) { last = millis(); int16_t a[6], b[6];
    bool l = mpuLeftOk && mpuRead(MPU_LEFT_ADDR, a), r = mpuRightOk && mpuRead(MPU_RIGHT_ADDR, b);
    if (l) Serial.printf("L acc %6d %6d %6d gyr %6d %6d %6d | ", a[0], a[1], a[2], a[3], a[4], a[5]); else Serial.print("L missing | ");
    if (r) Serial.printf("R acc %6d %6d %6d gyr %6d %6d %6d\n", b[0], b[1], b[2], b[3], b[4], b[5]); else Serial.println("R missing"); }
#elif TEST_MODE == 4
  if (millis() - last > 500) { last = millis(); drawOled(); Serial.println(oledOk ? "OLED drawn" : "OLED not found at 0x3C"); }
#elif TEST_MODE == 5
  if (millis() - last > 500) { last = millis(); Serial.printf("enc L=%lu R=%lu  vbat=%u mV\n",
      (unsigned long)encCount[0], (unsigned long)encCount[1], readVbatMv()); }
#elif TEST_MODE == 6
  // WHEELS OFF THE GROUND. Needs Ahmed's approval. Type GO in the Serial Monitor to run once.
  static bool done = false;
  if (!done && Serial.available() && Serial.readStringUntil('\n').startsWith("GO")) {
    const int16_t seq[][2] = {{120, 0}, {-120, 0}, {0, 120}, {0, -120}};
    for (auto& s : seq) { Serial.printf("motors L=%d R=%d for 1 s\n", s[0], s[1]);
      applyMotors(motorRun(s[0], s[1])); delay(1000); applyMotors(motorBrake(REASON_CMD_STOP)); delay(500); }
    Serial.println("motor test done (motors braked)"); done = true;
  }
#endif
}
#endif

// ---------------- Setup / loop ------------------------------------------------------------------
void setup() {
  motorsInitStopped();                               // first thing: motors held stopped
  pinMode(PIN_STATUS_LED, OUTPUT); digitalWrite(PIN_STATUS_LED, HIGH);
  Serial.begin(115200);
  delay(200);
  Serial.printf("\nGP36 hub, TEST_MODE=%d\n", TEST_MODE);

  Serial2.begin(115200, SERIAL_8N1, PIN_LUNA_RX, PIN_LUNA_TX);   // TF-Luna default UART 115200
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL, 400000);
  // 18/12: the left module sometimes did not answer at power-up (1 of 3 boots) -> try up to 5 times.
  for (int k = 0; k < 5 && !mpuLeftOk; k++)  { mpuLeftOk = mpuInit(MPU_LEFT_ADDR);   if (!mpuLeftOk) delay(20); }
  for (int k = 0; k < 5 && !mpuRightOk; k++) { mpuRightOk = mpuInit(MPU_RIGHT_ADDR); if (!mpuRightOk) delay(20); }
  oledOk = oled.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
  Serial.printf("MPU left(0x68)=%s right(0x69)=%s OLED(0x3C)=%s\n",
                mpuLeftOk ? "ok" : "MISSING", mpuRightOk ? "ok" : "MISSING", oledOk ? "ok" : "MISSING");

  pinMode(PIN_US_L_TRIG, OUTPUT); pinMode(PIN_US_R_TRIG, OUTPUT);
  digitalWrite(PIN_US_L_TRIG, LOW); digitalWrite(PIN_US_R_TRIG, LOW);
  pinMode(PIN_US_L_ECHO, INPUT); pinMode(PIN_US_R_ECHO, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_US_L_ECHO), echoL, CHANGE);
  attachInterrupt(digitalPinToInterrupt(PIN_US_R_ECHO), echoR, CHANGE);
  const float mPerEdge = 2.0f * 3.14159265f * WHEEL_RADIUS_M / (float)ENC_SLOTS;
  edge_speed_init(&encSpeed[0], mPerEdge, ENC_TIMEOUT_US);
  edge_speed_init(&encSpeed[1], mPerEdge, ENC_TIMEOUT_US);
  hub_speed_init(speedCtl, PI_KP, PI_KI, PI_PERIOD_MS / 1000.0f, MAX_PWM / 255.0f);
  pinMode(PIN_ENC_L, INPUT); pinMode(PIN_ENC_R, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_L), encL, RISING);
  attachInterrupt(digitalPinToInterrupt(PIN_ENC_R), encR, RISING);
  analogSetPinAttenuation(PIN_VBAT, ADC_11db);

#if TEST_MODE == 0
  laptopIp.fromString(LAPTOP_IP);
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);                              // lower and steadier latency
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 10000) delay(100);
  Serial.printf("Wi-Fi %s, IP %s\n", WiFi.status() == WL_CONNECTED ? "connected" : "NOT connected",
                WiFi.localIP().toString().c_str());
  udpCmd.begin(UDP_CMD_PORT);
  udpData.begin(UDP_DATA_PORT + 1);                  // local source port for outgoing data
#endif
  lastImuUs = micros();
  motorsReady = true;                                // init done: from now on every stop reason = active brake
  motor = motorBrake(REASON_BOOT);
  applyMotors(motor);
}

void loop() {
#if TEST_MODE != 0
  benchLoop();
#else
  if (WiFi.status() != WL_CONNECTED) {
    static uint32_t lastTry = 0;
    if (millis() - lastTry > 2000) { lastTry = millis(); WiFi.reconnect(); }
  }
  pollLuna();
  pollUltrasonic();
  pollCommands();
  sampleImu();
  {                                              // 18/12: a missing MPU is tried again once per second
    static uint32_t lastMpuRetryMs = 0;
    if ((!mpuLeftOk || !mpuRightOk) && millis() - lastMpuRetryMs > 1000) {
      lastMpuRetryMs = millis();
      if (!mpuLeftOk)  mpuLeftOk = mpuInit(MPU_LEFT_ADDR);
      if (!mpuRightOk) mpuRightOk = mpuInit(MPU_RIGHT_ADDR);
    }
  }

  HubInputs in;
  in.now_ms = millis();
  in.have_cmd = haveCmd; in.last_cmd_ms = lastCmdMs;
  in.cmd_drive = lastCmd.drive; in.cmd_left = lastCmd.left; in.cmd_right = lastCmd.right;
  in.have_luna = haveLuna; in.last_luna_ms = lastLunaMs; in.luna_cm = luna.dist_cm;
  in.us_left_cm = usCm[0]; in.us_right_cm = usCm[1];
  in.init_pending = !motorsReady;
  in.cmd_speed = lastCmd.speed; in.tgt_left_mps = lastCmd.v_left; in.tgt_right_mps = lastCmd.v_right;
  motor = hub_decide(in, LIMITS);
  bool piDue = (in.now_ms - lastPiMs >= PI_PERIOD_MS);
  if (piDue) lastPiMs = in.now_ms;
  float meas[2];
  wheelSpeeds(meas);
  hub_speed_tick(speedCtl, motor, meas, MAX_PWM, piDue);   // stop reason -> integrators reset, brake kept
  applyMotors(motor);

  uint32_t now = millis();
  if (now - lastStatusMs >= STATUS_PERIOD_MS) { lastStatusMs = now; sendStatus(); }
  if (now - lastOledMs >= OLED_PERIOD_MS) { lastOledMs = now; drawOled(); }
  digitalWrite(PIN_STATUS_LED, motor.stopped() ? HIGH : ((now / 250) % 2));
#endif
}
