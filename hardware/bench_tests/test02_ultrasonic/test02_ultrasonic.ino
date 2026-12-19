// GP36 bench test 02 - two HC-SR04 on the ESP32 DevKit (USB power only) + OLED. 2026-12-13
// Pins = firmware config.h: LEFT TRIG 23 / ECHO 18, RIGHT TRIG 4 / ECHO 19. OLED on I2C 21/22 (0x3C).
// ECHO goes through 1k + 4.7k (top) / 10k (bottom): 5 V -> 3.18 V (calculated). VCC of the HC-SR04 = 5 V rail.
// Left and right are fired one after the other (60 ms apart) so they do not hear each other.
// Prints distance in cm on Serial (115200) and on the OLED. -1 = no echo (nothing within ~4 m, or not connected).
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

const int L_TRIG = 23, L_ECHO = 18, R_TRIG = 4, R_ECHO = 19;
const unsigned long TIMEOUT_US = 25000;      // ~4.3 m round trip (same as config.h)
Adafruit_SSD1306 oled(128, 64, &Wire, -1);
bool oledOk = false;

float readCm(int trig, int echo) {
  digitalWrite(trig, LOW);
  delayMicroseconds(3);
  digitalWrite(trig, HIGH);
  delayMicroseconds(10);
  digitalWrite(trig, LOW);
  unsigned long us = pulseIn(echo, HIGH, TIMEOUT_US);
  if (us == 0) return -1;
  return us * 0.0343f / 2.0f;                // speed of sound 343 m/s (about 20 C)
}

void setup() {
  Serial.begin(115200);
  pinMode(L_TRIG, OUTPUT); pinMode(R_TRIG, OUTPUT);
  pinMode(L_ECHO, INPUT);  pinMode(R_ECHO, INPUT);
  digitalWrite(L_TRIG, LOW); digitalWrite(R_TRIG, LOW);
  Wire.begin(21, 22);
  oledOk = oled.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  Serial.println("\nGP36 test02: HC-SR04 left (23/18) and right (4/19)");
}

void loop() {
  float l = readCm(L_TRIG, L_ECHO);
  delay(60);
  float r = readCm(R_TRIG, R_ECHO);
  delay(60);
  Serial.printf("[%lu ms] LEFT %.1f cm   RIGHT %.1f cm\n", millis(), l, r);
  if (oledOk) {
    oled.clearDisplay();
    oled.setTextColor(SSD1306_WHITE);
    oled.setTextSize(1); oled.setCursor(0, 0); oled.println("GP36 test02 HC-SR04");
    oled.setTextSize(2);
    oled.setCursor(0, 18); oled.printf("L %5.1f", l);
    oled.setCursor(0, 42); oled.printf("R %5.1f", r);
    oled.display();
  }
}
