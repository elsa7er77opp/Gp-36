# GP36 pod wiring (PROVISIONAL, 21 Nov 2026)

Diagram: `wiring_diagram.png`. Sources: pins from `hardware/firmware/esp32_devkit_hub/config.h`; power path and dividers from `hardware/docs/DEVKIT_SETUP.md` (outline, Appendix D). **Check every pin on the delivered boards before wiring.** All grounds are common. Only the DevKit has arrived; nothing has been wired yet.

## Power
- **Battery:** 2S 18650 pack + BMS + ON/OFF switch (7.4 V nominal, 8.4 V full). It feeds:
  - the L298N +12V terminal (motor supply);
  - the LM2596 input;
  - the battery divider.
- **LM2596:** set to 5.0 V and measured with a multimeter before any board is connected. The +5 V rail feeds:
  - DevKit VIN;
  - ESP32-CAM 5V, with 2 × 1000 µF at its supply pin;
  - TF-Luna;
  - both HC-SR04;
  - L298N +5V.
- **DevKit 3V3 pin:** feeds both MPU6050, the OLED and both LM393 encoders.
- **L298N jumpers:**
  - 5V-EN jumper removed, because +5 V comes from the LM2596 (check on the delivered board);
  - ENA and ENB jumpers removed, because the PWM comes from the ESP32.

## Pin table
| Part | Pin | Connects to | Note |
|---|---|---|---|
| TF-Luna | TX / RX | GPIO16 (RX2) / GPIO17 (TX2) | UART 3.3 V, 115200 baud; 5V from +5 V rail |
| HC-SR04 left | TRIG / ECHO | GPIO23 / GPIO18 | ECHO via 1 k / 2 k divider; TRIG moved from GPIO5 (strapping pin) |
| HC-SR04 right | TRIG / ECHO | GPIO4 / GPIO19 | ECHO via 1 k / 2 k divider; left and right alternate every 30 ms |
| MPU6050 left | SDA / SCL | GPIO21 / GPIO22 | 0x68 (AD0 → GND), VCC 3V3 |
| MPU6050 right | SDA / SCL | GPIO21 / GPIO22 | 0x69 (AD0 → 3V3), VCC 3V3 |
| OLED SSD1306 | SDA / SCL | GPIO21 / GPIO22 | 0x3C, VCC 3V3 |
| L298N | ENA / IN1 / IN2 | GPIO25 / GPIO26 / GPIO27 | PWM 1 kHz on ENA (left side) |
| L298N | ENB / IN3 / IN4 | GPIO14 / GPIO32 / GPIO33 | right side |
| LM393 left / right | OUT | GPIO34 / GPIO35 | input-only pins; VCC 3V3 |
| Battery divider | 10 k (top) / 4.7 k | GPIO36 (ADC1) | 8.4 V → 2.69 V |
| ESP32-CAM | 5V / GND | +5 V rail | no wire to the DevKit; video over Wi-Fi to the laptop |
| DevKit | GPIO2 | on-board LED | blinking = link OK, solid = STOP |

The DevKit talks to the laptop over Wi-Fi UDP (port 5005 for commands in, 5006 for data out). The motors run only while DRIVE heartbeats keep arriving, with a 300 ms timeout.
