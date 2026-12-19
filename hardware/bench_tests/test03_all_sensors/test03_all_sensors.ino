// GP36 bench test 03 - all bench sensors together on the ESP32 DevKit (USB power only). 2026-12-17
// Pins = firmware config.h (unchanged): HC-SR04 left 23/18, right 4/19; encoders left 34, right 35;
// I2C 21/22: OLED 0x3C, MPU-L 0x68 (AD0 -> GND), MPU-R 0x69 (AD0 -> 3V3).
// Parts that are not wired yet are shown as "--" (ultrasonic: -1.0). No motors, no battery, no camera.
// Encoder: raw RISING edges, no debounce. 20-slot disc -> 20 counts per turn expected; more = bounce.
// An encoder pin with nothing connected floats (GPIO34/35 have no internal pull-up): ignore its count.
// MPU: default ranges (+-2 g, +-250 deg/s), raw values, not calibrated. At rest the total |a| should be near 1 g.
// Serial 115200: send 'z' to set both encoder counts to zero.
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

const int L_TRIG = 23, L_ECHO = 18, R_TRIG = 4, R_ECHO = 19;
const int ENC_L = 34, ENC_R = 35;
const uint8_t MPU_ADDR[2] = {0x68, 0x69};
const unsigned long US_TIMEOUT = 25000;      // ~4.3 m round trip (same as config.h)

Adafruit_SSD1306 oled(128, 64, &Wire, -1);
bool oledOk = false;
volatile unsigned long cntL = 0, cntR = 0;

struct Imu { bool ok; uint8_t who; float a[3]; float g[3]; };

void IRAM_ATTR isrL() { cntL = cntL + 1; }
void IRAM_ATTR isrR() { cntR = cntR + 1; }

float readCm(int trig, int echo) {
  digitalWrite(trig, LOW);
  delayMicroseconds(3);
  digitalWrite(trig, HIGH);
  delayMicroseconds(10);
  digitalWrite(trig, LOW);
  unsigned long us = pulseIn(echo, HIGH, US_TIMEOUT);
  if (us == 0) return -1;
  return us * 0.0343f / 2.0f;
}

bool readRegs(uint8_t addr, uint8_t reg, uint8_t *buf, int n) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if ((int)Wire.requestFrom((int)addr, n) != n) return false;
  for (int i = 0; i < n; i++) buf[i] = Wire.read();
  return true;
}

Imu readImu(uint8_t addr) {
  Imu m = {};
  Wire.beginTransmission(addr);              // wake up every time: works also if the sensor is connected late
  Wire.write(0x6B);
  Wire.write(0x00);
  if (Wire.endTransmission() != 0) return m;
  uint8_t b[14];
  if (!readRegs(addr, 0x75, &m.who, 1)) return m;
  if (!readRegs(addr, 0x3B, b, 14)) return m;
  for (int i = 0; i < 3; i++) {
    m.a[i] = (int16_t)((b[2 * i] << 8) | b[2 * i + 1]) / 16384.0f;
    m.g[i] = (int16_t)((b[8 + 2 * i] << 8) | b[9 + 2 * i]) / 131.0f;
  }
  m.ok = true;
  return m;
}

void setup() {
  Serial.begin(115200);
  pinMode(L_TRIG, OUTPUT); pinMode(R_TRIG, OUTPUT);
  pinMode(L_ECHO, INPUT);  pinMode(R_ECHO, INPUT);
  digitalWrite(L_TRIG, LOW); digitalWrite(R_TRIG, LOW);
  pinMode(ENC_L, INPUT); pinMode(ENC_R, INPUT);
  attachInterrupt(digitalPinToInterrupt(ENC_L), isrL, RISING);
  attachInterrupt(digitalPinToInterrupt(ENC_R), isrR, RISING);
  Wire.begin(21, 22);
  oledOk = oled.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  Serial.println("\nGP36 test03: ultrasonic + encoders + 2x MPU6050 + OLED");
}

void loop() {
  while (Serial.available()) if (Serial.read() == 'z') { cntL = 0; cntR = 0; }
  float l = readCm(L_TRIG, L_ECHO);
  delay(60);
  float r = readCm(R_TRIG, R_ECHO);
  delay(60);
  Imu m[2];
  for (int i = 0; i < 2; i++) m[i] = readImu(MPU_ADDR[i]);
  unsigned long cl = cntL, cr = cntR;
  int sl = digitalRead(ENC_L), sr = digitalRead(ENC_R);

  Serial.printf("[%lu ms] US L %.1f R %.1f cm | ENC L %lu (%d) R %lu (%d)", millis(), l, r, cl, sl, cr, sr);
  for (int i = 0; i < 2; i++) {
    if (m[i].ok)
      Serial.printf(" | 0x%02X who 0x%02X a %.2f %.2f %.2f g, w %.1f %.1f %.1f deg/s", MPU_ADDR[i], m[i].who,
                    m[i].a[0], m[i].a[1], m[i].a[2], m[i].g[0], m[i].g[1], m[i].g[2]);
    else
      Serial.printf(" | 0x%02X --", MPU_ADDR[i]);
  }
  Serial.println();

  if (oledOk) {
    oled.clearDisplay();
    oled.setTextColor(SSD1306_WHITE);
    oled.setTextSize(1);
    oled.setCursor(0, 0);
    oled.println("GP36 test03");
    oled.printf("US  L%6.1f R%6.1f\n", l, r);
    oled.printf("ENC L%4lu:%d R%4lu:%d\n", cl, sl, cr, sr);
    for (int i = 0; i < 2; i++) {
      oled.setCursor(0, 30 + i * 12);
      if (m[i].ok) oled.printf("%02X %5.2f %5.2f %5.2f", MPU_ADDR[i], m[i].a[0], m[i].a[1], m[i].a[2]);
      else oled.printf("%02X --", MPU_ADDR[i]);
    }
    oled.setCursor(0, 56);
    oled.printf("t = %lu s", millis() / 1000);
    oled.display();
  }
}
