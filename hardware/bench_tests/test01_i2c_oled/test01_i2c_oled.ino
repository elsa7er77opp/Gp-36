// GP36 bench test 01 - ESP32 DevKit (USB power only) + OLED SSD1306 on I2C. 2026-12-13
// Wiring: OLED VCC -> 3V3, GND -> GND, SDA -> GPIO21, SCL -> GPIO22 (pin map draft 24 Oct, I2C 21/22).
// What it does: scans the I2C bus every 2 s, prints the addresses on Serial (115200), shows them on the OLED.
// Expected: OLED at 0x3C (some boards 0x3D). Libraries: Adafruit SSD1306 + Adafruit GFX (Library Manager).
// Board: "ESP32 Dev Module". Nothing else connected. No motors, no battery.
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

const int SDA_PIN = 21, SCL_PIN = 22;
Adafruit_SSD1306 oled(128, 64, &Wire, -1);
bool oledOk = false;
uint8_t oledAddr = 0;

int scan(uint8_t *found, int maxN) {
  int n = 0;
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0 && n < maxN) found[n++] = a;
  }
  return n;
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\nGP36 test01: I2C scan + OLED");
  Wire.begin(SDA_PIN, SCL_PIN);
  uint8_t f[16];
  int n = scan(f, 16);
  for (int i = 0; i < n; i++) if (f[i] == 0x3C || f[i] == 0x3D) oledAddr = f[i];
  if (oledAddr) oledOk = oled.begin(SSD1306_SWITCHCAPVCC, oledAddr);
  Serial.printf("OLED %s at 0x%02X\n", oledOk ? "OK" : "NOT FOUND", oledAddr);
}

void loop() {
  uint8_t f[16];
  int n = scan(f, 16);
  Serial.printf("[%lu ms] I2C devices: %d ->", millis(), n);
  for (int i = 0; i < n; i++) Serial.printf(" 0x%02X", f[i]);
  Serial.println();
  if (oledOk) {
    oled.clearDisplay();
    oled.setTextSize(1);
    oled.setTextColor(SSD1306_WHITE);
    oled.setCursor(0, 0);
    oled.println("GP36 test01");
    oled.printf("I2C devices: %d\n", n);
    for (int i = 0; i < n; i++) oled.printf(" 0x%02X", f[i]);
    oled.setCursor(0, 54);
    oled.printf("t = %lu s", millis() / 1000);
    oled.display();
  }
  delay(2000);
}
