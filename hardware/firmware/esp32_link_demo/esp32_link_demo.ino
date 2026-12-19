// esp32_link_demo.ino - GP36 bench demo: laptop perception (YOLO + FSM) -> Wi-Fi UDP -> ESP32 -> LED.
// SAFE to run on a bare board: it NEVER drives any motor pin (no pinMode on L298N pins) and needs no sensors.
// Same UDP protocol as hardware/firmware/esp32_devkit_hub (port 5005 in, 5006 out), so hardware/laptop/hub_link.py works unchanged.
//   C,<seq>,<laptop_ms>,<STOP|DRIVE>,<left>,<right>   heartbeat from the laptop (20 Hz)
//   P,<seq>,<laptop_us>                               ping -> reply Q,<seq>,<laptop_us>,<esp_rx_us>,<esp_tx_us>
//   S,... (19 fields, same order as the hub; sensor fields = -1/0)  status to the laptop at 50 Hz
// LED on PIN_LED: solid ON = STOP or link lost (no command for 300 ms); slow blink = DRIVE fast (SAFE);
// fast blink = DRIVE slow (WARNING). Board: own NodeMCU ESP-32S or the DevKit V1 (Arduino board "NodeMCU-32S" / "ESP32 Dev Module").
// If the board has no LED on GPIO2, wire an LED + 220 ohm from GPIO2 to GND.
#include <WiFi.h>
#include <WiFiUdp.h>
#include "secrets.h"      // copy secrets_example.h to secrets.h and fill in Wi-Fi name, password and laptop IP

#define PIN_LED          2
#define UDP_CMD_PORT  5005
#define UDP_DATA_PORT 5006
#define CMD_TIMEOUT_MS 300
#define STATUS_PERIOD_MS 20
#define SLOW_PWM_LIMIT  60   // DRIVE with |pwm| below this = WARNING (fast blink)

static WiFiUDP udpCmd, udpData;
static IPAddress laptopIp;
static bool haveCmd = false, cmdDrive = false;
static unsigned long lastCmdMs = 0, lastCmdSeq = 0, statusSeq = 0;
static int cmdL = 0, cmdR = 0;
static int lastShown = -1;

static void pollCommands() {
  int size;
  while ((size = udpCmd.parsePacket()) > 0) {
    if (udpCmd.remoteIP() != laptopIp) {                    // reply to whoever sends commands (no fixed laptop IP needed)
      laptopIp = udpCmd.remoteIP(); Serial.printf("laptop is %s\n", laptopIp.toString().c_str());
    }
    uint32_t rxUs = micros();
    char buf[96];
    int n = udpCmd.read(buf, sizeof(buf) - 1);
    if (n <= 0) continue;
    buf[n] = 0;
    if (buf[0] == 'P') {
      unsigned long seq; unsigned long long t0;
      if (sscanf(buf, "P,%lu,%llu", &seq, &t0) == 2) {
        char out[96];
        int len = snprintf(out, sizeof(out), "Q,%lu,%llu,%lu,%lu", seq, t0, (unsigned long)rxUs, (unsigned long)micros());
        udpData.beginPacket(laptopIp, UDP_DATA_PORT); udpData.write((const uint8_t*)out, len); udpData.endPacket();
      }
    } else if (buf[0] == 'C') {
      unsigned long seq; unsigned long long ms; char mode[8] = {0}; int l = 0, r = 0;
      if (sscanf(buf, "C,%lu,%llu,%7[^,],%d,%d", &seq, &ms, mode, &l, &r) == 5) {
        if (haveCmd && seq <= lastCmdSeq && lastCmdSeq - seq < 1000) continue;   // old / duplicate packet
        haveCmd = true; lastCmdSeq = seq; lastCmdMs = millis();
        cmdDrive = (strcmp(mode, "DRIVE") == 0); cmdL = l; cmdR = r;
      }
    }
  }
}

// reasons bits as in the hub: 1 CMD_STOP, 2 LINK_LOST, 16 BOOT
static uint8_t reasons() {
  if (!haveCmd) return 16;
  if (millis() - lastCmdMs > CMD_TIMEOUT_MS) return 2;
  return cmdDrive ? 0 : 1;
}

static void sendStatus() {
  unsigned long now = millis();
  uint8_t why = reasons();
  int l = why ? 0 : cmdL, r = why ? 0 : cmdR;
  char out[200];
  int len = snprintf(out, sizeof(out), "S,%lu,%lu,%u,%d,%d,%d,%u,%ld,%d,%d,%lu,%lu,%lu,%lu,%u,%ld,%lu,%lu,%d",
    statusSeq++, (unsigned long)micros(), why, l, r, -1, 0, -1L, -1, -1, 0UL, 0UL, 0UL, 0UL, 0,
    haveCmd ? (long)(now - lastCmdMs) : -1L, lastCmdSeq, 0UL, (int)WiFi.RSSI());
  udpData.beginPacket(laptopIp, UDP_DATA_PORT); udpData.write((const uint8_t*)out, len); udpData.endPacket();
}

static void showLed() {
  uint8_t why = reasons();
  int shown;   // 0 STOP/lost, 1 WARNING, 2 SAFE
  if (why) shown = 0; else shown = (abs(cmdL) < SLOW_PWM_LIMIT && abs(cmdR) < SLOW_PWM_LIMIT) ? 1 : 2;
  unsigned long now = millis();
  if (shown == 0) digitalWrite(PIN_LED, HIGH);
  else if (shown == 1) digitalWrite(PIN_LED, (now / 125) % 2);
  else digitalWrite(PIN_LED, (now / 500) % 2);
  if (shown != lastShown) {
    lastShown = shown;
    Serial.printf("[%lu ms] %s (reasons=%u, seq=%lu)\n", now, shown == 0 ? "STOP" : (shown == 1 ? "WARNING" : "SAFE"), why, lastCmdSeq);
  }
}

void setup() {
  pinMode(PIN_LED, OUTPUT); digitalWrite(PIN_LED, HIGH);   // STOP until the laptop says otherwise
  Serial.begin(115200);
  delay(200);
  Serial.println("\nGP36 link demo (no motors). Connecting to Wi-Fi...");
  laptopIp.fromString(LAPTOP_IP);
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  int n = WiFi.scanNetworks();                               // diagnostic: ESP32 sees 2.4 GHz networks only
  bool seen = false;
  Serial.printf("Networks seen (2.4 GHz only): %d\n", n);
  for (int i = 0; i < n; i++) {
    Serial.printf("  '%s'  ch %d  rssi %d  enc %d\n", WiFi.SSID(i).c_str(), WiFi.channel(i), WiFi.RSSI(i), (int)WiFi.encryptionType(i));
    if (WiFi.SSID(i) == WIFI_SSID) seen = true;
  }
  Serial.printf("'%s' %s\n", WIFI_SSID, seen ? "FOUND" : "NOT FOUND -> hotspot off or on 5 GHz, or name differs");
  WiFi.scanDelete();
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  unsigned long t0 = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - t0 < 15000) delay(100);
  Serial.printf("Wi-Fi %s, ESP32 IP %s, laptop %s\n", WiFi.status() == WL_CONNECTED ? "connected" : "NOT connected",
                WiFi.localIP().toString().c_str(), LAPTOP_IP);
  udpCmd.begin(UDP_CMD_PORT);
  udpData.begin(UDP_DATA_PORT + 1);
}

void loop() {
  static unsigned long lastStatus = 0, lastTry = millis();
  if (WiFi.status() != WL_CONNECTED) {
    digitalWrite(PIN_LED, HIGH);
    if (millis() - lastTry > 10000) {                        // retry slowly; a retry every 2 s cut the attempt short
      lastTry = millis();
      Serial.printf("Wi-Fi status %d, retrying\n", (int)WiFi.status());
      WiFi.disconnect(); WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    }
    return;
  }
  pollCommands();
  if (millis() - lastStatus >= STATUS_PERIOD_MS) { lastStatus = millis(); sendStatus(); }
  showLed();
  delay(1);
}
