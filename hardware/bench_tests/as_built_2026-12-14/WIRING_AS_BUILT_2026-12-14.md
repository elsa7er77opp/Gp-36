# GP36 bench wiring - AS BUILT on 13-14/12/2026 (what is really connected now)

Source: Ahmed's photos and step-by-step chat (Claude chat 13-14/12). Pins = firmware hardware/firmware/esp32_devkit_hub/config.h.
Design reference: hardware/wiring/WIRING_v4_BENCH_2026-12-13.md (some placements below differ from it - THIS file is the real state).
Power: USB only (laptop, COM3). No battery, no LM2596, no motors connected. Status: TESTED on the bench (see section 5).

## 1. Breadboard and orientation
- One 830-point breadboard (the right one of two joined boards). Rows (numbers) 1-63, columns a-e and f-j, centre gap between e and f.
- Rails: each side has a red (+) and blue (-) line; the rail lines are split at row 30 -> only rows 1-29 are used.
  The multimeter probe does not reach the rail clips: measure through a jumper wire pushed into the hole.
- "3V3 rail" = the rail strip next to column a.  "5V rail" = the rail strip next to column j.

## 2. ESP32 DevKit (ESP-WROOM-32, 30 pins, CP2102, AMS1117) - OFF the breadboard
The pin rows are too far apart for a free hole on both sides, so the DevKit lies next to the breadboard (on its foam) and EVERY pin has a
M/F jumper (female on the pin, male in the breadboard), in pin order (photo P1, P2, P5):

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

Free holes for each pin: b-e of the same row (3V3 side) and f-i of the same row (VIN side).

Rail jumpers (M/M):
- b1 -> 3V3 rail red (+), row 1;  b2 -> 3V3 rail blue (-), row 2
- i1 -> 5V rail red (+), row 1;   i2 -> 5V rail blue (-), row 2
Checked before power (continuity): 3V3 rail = 3V3 pin, 5V rail = VIN pin, both blue rails = GND, NO continuity 3V3 rail - 5V rail.
On USB the 5V rail carries about 4.7 V (USB through the board diode) - enough for the HC-SR04.

## 3. OLED 0.96" SSD1306 I2C (address 0x3C), pins left to right: GND VCC SCL SDA (photo P6)
| OLED pin | to | wire |
|---|---|---|
| GND | 3V3-rail blue (-) | M/F |
| VCC | 3V3-rail red (+) = 3.3 V | M/F |
| SCL | b14 (D22) | M/F |
| SDA | b11 (D21) | M/F |
Free I2C holes for the MPU6050s: c11-e11 (SDA) and c14-e14 (SCL).

## 4. Ultrasonic HC-SR04 x2 (from the supervisor), pins Vcc Trig Echo Gnd (photo P7)
Echo divider: 1k + 4.7k in series (top) and 10k to GND (bottom): 5 V -> 3.18 V at the ESP32 pin (calculated).

LEFT sensor (upper half a-e) - photo P3, P4:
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
Measured before power: Echo pad -> D18 = 5.56 kOhm (expected about 5.7 k).

RIGHT sensor (lower half f-j):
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
Measured before power: Echo pad -> D19 about 5.6 kOhm (Ahmed: "correct").

Resistors used: 1k x2, 4.7k x2, 10k x2. Still in the bag: 1k x3, 4.7k x3, 10k x3, 2.2k x5.

## 5. Tests done (TESTED, qualitative)
| Date | Sketch (hardware/bench_tests/) | Result |
|---|---|---|
| 13/12 | test01_i2c_oled | 1 I2C device at 0x3C, OLED shows text |
| 13/12 | test02_ultrasonic (left only) | L follows a notebook: 4.7, 16.9, 37.2, 42.5, 113.3 cm; R = -1 (not connected) |
| 14/12 | test02_ultrasonic (both) | book on both 3.7 / 3.4 cm; open room 185.4 / 183.8 cm; different targets 31.8 / 58.9 and 41.6 / 51.6 cm |
Not done: accuracy against a tape measure. test02 is still the program on the DevKit.

## 6. Not connected yet
MPU6050 x2 (headers not soldered), encoders (D34/D35), battery path (BMS, fuse, switch, LM2596, VP divider), ESP32-CAM, L298N, TF-Luna (RX2/TX2).

## Photos in this folder
P1 DevKit off the board with all jumpers; P2 rows 1-15 and rail jumpers close-up; P3 breadboard with OLED and both HC-SR04 wired (top view);
P4 divider area (angled); P5 DevKit pin labels; P6 OLED pinout; P7 HC-SR04 pinout; P8 bench with both HC-SR04 (14/12); P9 OLED L 185.4 / R 183.8 cm.
The photos are not sharp enough to read every hole: the tables above are the reference.

## Added 17/12: empty breadboard photos (before wiring, 13/12)
- P0a_breadboard_single_empty_13-12.jpg: the single long breadboard, first choice, NOT used (DevKit left no free hole).
- P0b_breadboard_double_empty_USED_13-12.jpg: the double breadboard that IS used. Rails are split in the middle (row 30), so only rows 1-29 are used. Columns a-e / f-j, numbers 1-60.
