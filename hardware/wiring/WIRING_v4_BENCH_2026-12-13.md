# GP36 pod - bench wiring v4 (parts as delivered, invoice 4839, 12/12/2026) - 13 Dec 2026

New file. WIRING.md, WIRING_v2, WIRING_v3 and wiring_diagram_v3.png are unchanged and stay the design reference.
Pin numbers = firmware `hardware/firmware/esp32_devkit_hub/config.h` (unchanged). Nothing tested yet.
Changes from v3 because of the bought parts: inline fuse holder + 3 A glass fuse (v3: T2A panel holder); 2-pin switch
"17 x 11 mm"; echo divider 1k + 4.7k (top) / 10k (bottom) = 3.18 V (calculated; 2k not bought); 1 screw terminal;
no GX20, no TF-Luna, no car yet -> those wires are prepared only (section 6).

## 0. Breadboard (830, not split rails)
- Top rail pair: red = +5V, blue = GND. Bottom rail pair: red = +3V3, blue = GND.
- DevKit straddles the centre gap, USB at the board edge. Leave the DevKit 3V3 / GND / VIN pins free of other parts.
- Two spare columns are the I2C bus: column "SDA" and column "SCL" (all SDA wires in one, all SCL wires in the other).

## 1. Stage 1 - USB power only (battery NOT connected)
| W | From | To | Wire | Note |
|---|---|---|---|---|
| W01 | top GND rail | bottom GND rail | M/M | one common GND |
| W02 | DevKit GND | top GND rail | M/M | |
| W03 | DevKit 3V3 | bottom +3V3 rail | M/M | 3V3 loads only |
| W04 | DevKit VIN | top +5V rail | M/M | on USB, VIN gives about 4.7 V for the HC-SR04 |
| W05 | DevKit D21 | SDA column | M/M | I2C SDA |
| W06 | DevKit D22 | SCL column | M/M | I2C SCL |
| W07 | OLED VCC | +3V3 rail | M/F | read the OLED pin order first |
| W08 | OLED GND | GND rail | M/F | |
| W09 | OLED SDA | SDA column | M/F | |
| W10 | OLED SCL | SCL column | M/F | |
| W11 | MPU-L VCC | +3V3 rail | M/F | MPU-L = left, address 0x68 |
| W12 | MPU-L GND | GND rail | M/F | |
| W13 | MPU-L SCL | SCL column | M/F | |
| W14 | MPU-L SDA | SDA column | M/F | |
| W15 | MPU-L AD0 | GND rail | M/F | -> 0x68 |
| W16 | MPU-R VCC | +3V3 rail | M/F | MPU-R = right, address 0x69 |
| W17 | MPU-R GND | GND rail | M/F | |
| W18 | MPU-R SCL | SCL column | M/F | |
| W19 | MPU-R SDA | SDA column | M/F | |
| W20 | MPU-R AD0 | +3V3 rail | M/F | -> 0x69 |
| W21 | US-L VCC | +5V rail | M/F | ultrasonic left |
| W22 | US-L GND | GND rail | M/F | |
| W23 | US-L TRIG | DevKit D23 | M/F | |
| W24 | US-L ECHO | divider L top (R1 1k) | M/F | R1 1k + R2 4.7k in series -> node L |
| W25 | node L | DevKit D18 | M/M | R3 10k from node L to GND rail |
| W26 | US-R VCC | +5V rail | M/F | ultrasonic right |
| W27 | US-R GND | GND rail | M/F | |
| W28 | US-R TRIG | DevKit D4 | M/F | |
| W29 | US-R ECHO | divider R top (R4 1k) | M/F | R4 1k + R5 4.7k in series -> node R |
| W30 | node R | DevKit D19 | M/M | R6 10k from node R to GND rail |
| W31 | ENC-L VCC | +3V3 rail | M/F | LM393 left (4-pin: VCC GND DO AO) |
| W32 | ENC-L GND | GND rail | M/F | |
| W33 | ENC-L DO | DevKit D34 | M/F | AO not connected |
| W34 | ENC-R VCC | +3V3 rail | M/F | |
| W35 | ENC-R GND | GND rail | M/F | |
| W36 | ENC-R DO | DevKit D35 | M/F | |
Echo divider (calculated): 5 V x 10 / (1 + 4.7 + 10) = 3.18 V at D18 / D19 (ESP32 max 3.6 V).
Tests (firmware TEST_MODE, each flash needs Ahmed's go-ahead): 4 OLED, 3 both MPU6050, 2 both ultrasonic,
5 encoders (spin the disc by hand). Fallback: test01_i2c_oled.ino (I2C scan).

## 2. Stage 2 - battery power path (off the breadboard; red/black cable)
Cells: use the matched pair (same type, voltages within 0.05 V). Check the holder is SERIES (about 7.4 V red-black).
| W | From | To | Note |
|---|---|---|---|
| P01 | holder black (pack -) | BMS B- | |
| P02 | holder middle link (cell1 + / cell2 -) | BMS BM | solder a wire to the link on the holder back |
| P03 | holder red (pack +) | BMS B+ | |
| P04 | BMS P+ (= B+ on most 2S boards; read the board) | fuse holder wire 1 | 3 A glass fuse |
| P05 | fuse holder wire 2 | node N1 | |
| P06 | N1 | DC jack centre (+) | charge input, 8.4 V 2S charger ONLY |
| P07 | DC jack sleeve (-) | BMS P- | |
| P08 | N1 | switch pin 1 | |
| P09 | switch pin 2 | node N2 | switch cuts the loads, not the charge path |
| P10 | N2 | LM2596 IN+ | |
| P11 | BMS P- | LM2596 IN- | P- = pod GND |
| P12 | N2 | R7 10k -> node B -> R8 4.7k -> GND | battery divider |
| P13 | node B | DevKit VP (GPIO36) | 8.4 V -> 2.69 V (calculated) |
| P14 | LM2596 OUT+ | +5V rail | ONLY after the output is set to 5.0 V with no load |
| P15 | LM2596 OUT- | GND rail | |
Rule: when P14 is connected, do NOT plug the DevKit USB (two 5 V sources on VIN) until the board's USB diode is checked.

## 3. Stage 3 - ESP32-CAM
| W | From | To | Note |
|---|---|---|---|
| C01 | CAM 5V | +5V rail | programme it first on the ESP32-CAM-MB (separately, on USB) |
| C02 | CAM GND | GND rail | |
| C03 | 1000 uF + | CAM 5V pin | at the CAM pins, stripe (-) to GND |
| C04 | 1000 uF + (second) | CAM 5V pin | parallel with C03 |

## 4. Resistors used (bought 5 of each)
1k: 2 (R1, R4). 4.7k: 3 (R2, R5, R8). 10k: 3 (R3, R6, R7) + 2 pull-downs later (section 6) = 5. 2.2k: not used.

## 5. Order of the day (one stage at a time, multimeter first)
1. Stage 1 wires with the USB unplugged; photo check; USB in; tests per sensor.
2. Stage 2 without the DevKit: cells -> BMS -> fuse -> switch -> LM2596; measure, set 5.0 V, then P14/P15 with USB out.
3. Stage 3 camera.

## 6. Prepared only (parts or car missing)
- L298N on the car: D25 -> ENA, D26 -> IN1, D27 -> IN2, D14 -> ENB, D32 -> IN3, D33 -> IN4, GND -> L298N GND;
  remove the ENA/ENB jumpers; 10k pull-down ENA -> GND and ENB -> GND. Motors only with wheels off the ground and approval.
- TF-Luna (from the university): 5V, GND, TF-Luna TX -> D16 (RX2), TF-Luna RX -> D17 (TX2). Keep a 4-pin female header ready.
- GX20 connector and the enable loop relay: not bought; jumper wires on the bench instead.
