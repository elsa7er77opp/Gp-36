# GP36 bench wiring - FULL AS BUILT on 18/12/2026 (use this to rebuild after the prints)

This file joins everything that is really connected now, in one place:
- hardware/bench_tests/as_built_2026-12-14/WIRING_AS_BUILT_2026-12-14.md (DevKit, OLED, both HC-SR04)
- hardware/bench_tests/as_built_2026-12-17/WIRING_ADDED_2026-12-17.md (encoders, both MPU6050)
- the 18/12 chat (battery path, fuse, LM2596, bulk caps, ESP32-CAM). Photos R1-R11 in this folder.
The two older files are not changed. If this file and an older one disagree, this file is the newer state.

Source: holes given step by step in the chat, connected by Ahmed, checked by beep tests and function tests.
The photos do not show every hole, so the tables are the reference. Items marked **TO CONFIRM** were not recorded exactly.
Pins = firmware hardware/firmware/esp32_devkit_hub/config.h. Bench sketch on the DevKit now: test03_all_sensors.
Bench sketch on the ESP32-CAM now: test05_esp32cam_tune.

## 0. Block diagram (power)

```
2S holder (2 x Li-ion, 4.1 V each)
  red  -> BMS B+          black -> BMS B-          white (middle) -> BMS BM
BMS P+ -> F2AL 2 A glass fuse (soldered in line, taped) -> switch pin 1  (= node N1, DC jack red also here)
switch pin 2 -> LM2596 IN+
BMS P- -> LM2596 IN-
LM2596 OUT+ (5.000 V) -> 5V rail red (+)  -> DevKit VIN (via i1) , HC-SR04 Vcc x2 , ESP32-CAM 5V
LM2596 OUT- (GND)     -> 5V rail blue (-) -> DevKit GND (via i2) , ESP32-CAM GND
2 x 1000 uF on the 5V rail (+ red, - blue)
DevKit 3V3 pin -> 3V3 rail (via b1) -> OLED, both MPU6050, both encoders
```

## 1. Breadboard
- The double breadboard (right board of two joined boards). Rows 1-60, columns a-e and f-j, centre gap between e and f.
- Rails: red (+) and blue (-) on each side. The rail lines are split at row 30, so ONLY rows 1-29 are used.
- "3V3 rail" = rail strip next to column a. "5V rail" = rail strip next to column j.
- In photo R9 the 5V rail red line is the inner one and the blue line is the outer one (at the board edge).
- The multimeter probe does not reach the rail clips: measure through a jumper pushed into the hole.

## 2. ESP32 DevKit (ESP-WROOM-32, 30 pins, CP2102, AMS1117) - OFF the breadboard
Every pin has an M/F jumper (female on the pin, male in the breadboard), in pin order:

| Row | Column a (3V3-side pin) | Column j (VIN-side pin) |
|---|---|---|
| 1 | 3V3 | VIN |
| 2 | GND | GND |
| 3 | D15 | D13 |
| 4 | D2 | D12 |
| 5 | D4 | D14 |
| 6 | RX2 (GPIO16) | D27 |
| 7 | TX2 (GPIO17) | D26 |
| 8 | D5 | D25 |
| 9 | D18 | D33 |
| 10 | D19 | D32 |
| 11 | D21 (SDA) | D35 |
| 12 | RX0 | D34 |
| 13 | TX0 | VN (GPIO39) |
| 14 | D22 (SCL) | VP (GPIO36) |
| 15 | D23 | EN |

Rail jumpers (M/M):
- b1 -> 3V3 rail red (+), row 1;  b2 -> 3V3 rail blue (-), row 2
- i1 -> 5V rail red (+), row 1;   i2 -> 5V rail blue (-), row 2

Power now: from the battery through the 5V rail into VIN. **USB cable unplugged while the battery switch is ON.**
(On USB only, the 5V rail is about 4.7 V through the board diode.)

## 3. OLED 0.96" SSD1306 I2C (0x3C), pins GND VCC SCL SDA
| OLED pin | to | wire |
|---|---|---|
| GND | 3V3-rail blue (-) | M/F |
| VCC | 3V3-rail red (+) = 3.3 V | M/F |
| SCL | b14 (D22) | M/F |
| SDA | b11 (D21) | M/F |

## 4. Ultrasonic HC-SR04 x2, pins Vcc Trig Echo Gnd
Echo divider: 1k + 4.7k in series (top) and 10k to GND (bottom): 5 V -> 3.18 V at the ESP32 pin (calculated).

LEFT sensor (US L):
| Item | from | to |
|---|---|---|
| Vcc | sensor | 5V rail red (+) |
| Gnd | sensor | a GND rail (-) |
| Trig | sensor | b15 (D23) |
| Echo | sensor | b20 |
| 1k (brown-black-red) | c20 | c24 |
| 4.7k (yellow-violet-red) | d24 | d28 |
| 10k (brown-black-orange) | a28 | 3V3-rail blue (-), row 28 |
| M/M jumper (node -> D18) | b28 | b9 |

RIGHT sensor (US R):
| Item | from | to |
|---|---|---|
| Vcc | sensor | 5V rail red (+) |
| Gnd | sensor | any GND rail (-) |
| Trig | sensor | c5 (D4) |
| Echo | sensor | i20 |
| 1k | h20 | h24 |
| 4.7k | g24 | g28 |
| 10k | j28 | 5V-rail blue (-), row 28 |
| M/M jumper (node -> D19) | i28 | c10 |

## 5. Encoders x2: LM393 slotted IR module (pins VCC GND D0 A0), M/F jumpers
| Pin | LEFT encoder | RIGHT encoder |
|---|---|---|
| VCC | 3V3 rail red (+) | 3V3 rail red (+) |
| GND | 3V3-rail blue (-) | 3V3-rail blue (-) |
| D0 | i12 (D34) | i11 (D35) |
| A0 | not connected | not connected |

## 6. MPU6050 (GY-521) x2, M/F jumpers, red wire = VCC, blue wire = GND
| Pin | 0x68 = LEFT position | 0x69 = RIGHT position |
|---|---|---|
| VCC | 3V3 rail red (+) | 3V3 rail red (+) |
| GND | 3V3-rail blue (-) | 3V3-rail blue (-) |
| SCL | c14 (D22) | d14 (D22) |
| SDA | c11 (D21) | d11 (D21) |
| AD0 | 3V3-rail blue (-) -> 0x68 | 3V3 rail red (+) -> 0x69 |
| XDA, XCL, INT | not connected | not connected |

MPU module no. 1 (solder bridge) is set aside, not used.

## 7. Battery path (soldered, off the breadboard)
| Item | Part | Connection |
|---|---|---|
| Cells | 2 x Li-ion in a 2S holder, 4.1 V each (measured 17/12, DC V) | - |
| Holder red | - | BMS **B+** (soldered) |
| Holder black | - | BMS **B-** (soldered) |
| Holder middle (white wire / jumper to the rivet between the cells) | - | BMS **BM** (soldered) |
| BMS P+ | - | fuse cap 1 (soldered) |
| Fuse | spare glass fuse **F2AL 250V** (fast, 2 A), about 5x20 mm, soldered in line, NO holder, taped | cap 2 -> switch pin 1 |
| Switch pin 1 | rocker switch | fuse cap 2 + DC jack red = node N1 |
| Switch pin 2 | - | LM2596 **IN+** |
| BMS P- | - | LM2596 **IN-** (re-soldered 18/12, checked with the multimeter by Ahmed) |
| DC charge jack black | - | **NOT CONNECTED YET** (will go to BMS P-) |
| LM2596 | buck module, trimmer set 18/12 | OUT+ -> 5V rail red (+), OUT- -> 5V rail blue (-). Rail row **TO CONFIRM** (asked row 15) |

Fuse wire ends: the fuse caps had to be scratched and fluxed before the solder held. Replace the fuse by desoldering.
For the final pod: buy an inline holder (blade fuse 3 A recommended) and test the fit in the shop.

## 8. Bulk capacitors on the 5V rail (for the ESP32-CAM WiFi current peaks)
| Cap | Part | Place |
|---|---|---|
| C1 | "H2515 105C" electrolytic, value/voltage **TO CONFIRM** (any rating >= 6.3 V is OK at 5 V) | 5V rail, row **TO CONFIRM** (asked row 20) |
| C2 | Nichicon PW 1000 uF 25 V (photo R8) | 5V rail, row 29 |
Both: long leg (+) in the red line, short leg / grey stripe (-) in the blue line (checked by Ahmed).
Do not use row 30: it is the split point of the rail.

## 9. ESP32-CAM (AI Thinker, OV2640) - OFF the MB board, M/F jumpers
Pin labels (photo R10, camera side up, lens at the top):
- Left column top to bottom: **5V**, **GND**, IO12, IO13, IO15, IO14, IO2, IO4
- Right column top to bottom: 3V3, IO16, IO0, GND, VCC, U0R, U0T, GND

| CAM pin | to |
|---|---|
| 5V (left column, top) | 5V rail red (+), row **TO CONFIRM** |
| GND (left column, 2nd) | 5V rail blue (-), same row |
| all other pins | not connected (right column 3V3 / VCC must NOT get 5 V) |

The board has no power LED: check it is alive from the WiFi page. To flash it again, put it back on the ESP32-CAM-MB board
(and disconnect the two jumpers first). WiFi: iPhone hotspot, page http://172.20.10.2/ ; fallback AP "GP36-CAM".

## 10. Checks and tests (18/12)
| Check | How | Result | Label |
|---|---|---|---|
| Fuse not damaged by soldering | beep, free cap to switch pin | beep | tested |
| Switch controls the buck | LM2596 LED vs switch | ON with ON, off with OFF | tested |
| LM2596 OUT, no load, before adjust | UT60S DC V | 7.857 V (photo R3) | measured |
| LM2596 OUT, no load, after adjust | UT60S DC V | 5.000 V (photo R4), same after OFF/ON | measured |
| 5V rail before power | beep: OUT+ to VIN, OUT- to GND, OUT+ to 3V3 | beep / beep / no beep | tested |
| First power from battery (USB out) | look | DevKit, OLED, encoders, MPUs, LM2596 LEDs on (photo R6) | tested |
| test03 on battery | OLED (photo R7, t = 25 s) | US L 183.3 cm; US R -1.0 at first (no echo in that direction), then both respond; ENC 0:0 at rest; 0x68 0.82/0.04/0.64 g; 0x69 -0.28/0.43/0.84 g | tested |
| 5V rail under load (no camera) | UT60S DC V, jumpers next to the LM2596 wires | 4.963 V | measured |
| ESP32-CAM before power | beep: CAM 5V to OUT+, CAM GND to OUT-, CAM 3V3 to OUT+ | beep / beep / no beep | tested |
| ESP32-CAM on battery | stream page (photo R11) | live picture, vga q12, -47 dBm | tested |

Calculated, not tested: load about 0.7 A at 5 V, about 0.55 A at the battery side (85 % buck efficiency assumed);
2 A fast fuse does not blow in normal use or at switch-on with 2 x 1000 uF.

## 11. Not done / open
- 5V rail with the camera streaming; camera fps on battery (stat line showed 0.0 fps at photo time - counter not updated).
- DC jack black -> BMS P- ; charge test.
- VBAT divider 10k / 4.7k -> VP (GPIO36).
- HC-SR04 tape check with recorded distances (Ahmed reports about 1.5 cm error or less; no table in the repo yet). A4 limit 6 cm.
- MPU calibration, encoder 20 counts per turn, L298N, motors, TF-Luna (RX2/TX2), hub firmware.

## 12. Rebuild order after the prints (suggested)
1. Battery switch OFF. Mount BMS, fuse, switch, LM2596 first; check LM2596 OUT = 5.0 V with NO load before anything is plugged in.
2. Breadboard + DevKit jumpers (section 2), rail jumpers b1/b2/i1/i2.
3. Beep checks: 3V3 rail = 3V3 pin, 5V rail = VIN, blue rails = GND, no beep 3V3 rail - 5V rail.
4. OLED, then both MPU, then both encoders (all on the 3V3 rail).
5. HC-SR04 with dividers (section 4).
6. LM2596 OUT to the 5V rail, the two caps, then the ESP32-CAM 5V/GND.
7. Beep checks of section 10, USB out, switch ON, OLED must show test03, then the camera page.

## 13. Added 18/12 evening (after this file was first written)
Notes on section 7-9: the rail rows of the LM2596 wires, cap C1 and the ESP32-CAM jumpers do not matter electrically:
any free row 1-29 of the 5V rail (next to column j) is fine. Never row 30 or more (rail split).

Battery voltage sensor module "Voltage Sensor VCC<25V" (MH-Electronic, SMD 3002 = 30k, 7501 = 7.5k; photos R12-R14):
| Module pin | to |
|---|---|
| S | h14 (VP / GPIO36 row) |
| - | 5V rail blue (-) |
| + | not connected |
| screw VCC (right, labelled) | new wire soldered to LM2596 IN+ (after the switch, so it does not drain the battery when OFF) |
| screw GND (left, labelled) | not connected (same node as -) |
Firmware: VBAT_DIVIDER (30+7.5)/7.5 = 5.0, VBAT_CAL 1.118 (multimeter 7.94 V / raw 7.1 V), mean of 16 ADC samples + slow filter.
Result: OLED 7.9 V 71 % = multimeter about 7.9 V (tested). Percent = generic Li-ion curve, approximate.
With the switch OFF and USB plugged, the LM2596 input is back-fed to about 4.6 V: the OLED then shows volts only.

DevKit program now: hardware/firmware/esp32_devkit_hub (Wi-Fi hub, TEST_MODE 0), not test03. OLED shows 8 lines
(state + why + RSSI, IP, US, ENC, MPU 68, MPU 69, Luna + Bat, uptime). To go back: flash test03 from the Arduino IDE.
