# ESP32 DevKit sensor hub — firmware, I/O map, parts and setup

Prepared 2026-11-20 (Stage S1, PROJECT_PLAN.md). **Status: source code ready; compiled only against stub headers; NOT compiled for the real board, NOT flashed, NOT tested on hardware.** Nothing here is a hardware pass.

## 1. Board
- Ordered (items sheet, 29 Oct 2026, line 3): **ESP32 DevKit V1, 30-pin, ESP32-WROOM-32, CP2102 USB-serial**.
- Delivered board: **not yet confirmed**. Before any wiring or flashing, check: module name on the metal can (ESP32-WROOM-32 / 32D / 32E / 32U), pin count (30 or 38), USB chip (CP2102 or CH340). If it differs, the pin map below must be re-checked.

## 2. Files
| Path | What |
|---|---|
| `firmware/esp32_devkit_hub/esp32_devkit_hub.ino` | Hub firmware (Arduino, esp32 core 2.x or 3.x) |
| `firmware/esp32_devkit_hub/config.h` | Pins, timings, fail-safe limits (provisional) |
| `firmware/esp32_devkit_hub/hub_logic.h` | Pure logic: fail-safe decision, TF-Luna parser, command parser |
| `firmware/esp32_devkit_hub/secrets_example.h` | Copy to `secrets.h` and fill Wi-Fi + laptop IP (never commit `secrets.h`) |
| `firmware/tests/test_hub_logic.cpp` | PC unit tests of `hub_logic.h` (28 checks) |
| `laptop/hub_link.py` | Laptop side: receive status/IMU, STOP heartbeat, clock offset, CSV log |
| `laptop/hub_sim.py` | Software simulator of the hub protocol (simulation only) |
| `tests/test_hub_link.py` | Parsing, clock sync and simulator tests (9 tests) |

## 3. Provisional I/O map (ESP32 DevKit V1, 30-pin)
Based on the 24 Oct draft (`claude/05-components-and-bom.md` §4). Changes are marked **CHANGED/NEW**.

| Function | GPIO | Notes |
|---|---|---|
| TF-Luna TX → ESP32 RX2 | 16 | 3.3 V UART, 115200 baud |
| TF-Luna RX ← ESP32 TX2 | 17 | |
| I2C SDA | 21 | MPU6050 left 0x68 (AD0→GND), MPU6050 right 0x69 (AD0→3.3 V), OLED 0x3C |
| I2C SCL | 22 | 400 kHz |
| HC-SR04 left TRIG | 23 | **CHANGED** from 5: GPIO5 is a strapping pin |
| HC-SR04 left ECHO | 18 | via 1 kΩ / 2 kΩ divider (5 V → 3.3 V) |
| HC-SR04 right TRIG | 4 | **NEW** (second sensor added 29 Oct) |
| HC-SR04 right ECHO | 19 | **NEW**, via 1 kΩ / 2 kΩ divider |
| L298N ENA / IN1 / IN2 (left) | 25 / 26 / 27 | PWM 1 kHz on ENA; remove the ENA jumper on the L298N |
| L298N ENB / IN3 / IN4 (right) | 14 / 32 / 33 | remove the ENB jumper |
| LM393 encoder left / right | 34 / 35 | input-only pins; module has its own pull-up |
| Battery voltage | 36 (VP) | ADC1; divider 10 kΩ (top) / 4.7 kΩ (bottom) → 8.4 V gives 2.69 V |
| Status LED | 2 | on-board LED: blinking = driving allowed, solid = STOP |

Power (from the outline, Appendix D): LM2596 set to 5.0 V → DevKit VIN (5 V) and HC-SR04 / TF-Luna / L298N logic 5 V; MPU6050, OLED and encoders from the DevKit 3V3 pin. All grounds common. Set and measure the LM2596 output with a multimeter **before** connecting any board.

## 4. Link to the laptop (UDP over the same Wi-Fi / phone hotspot)
- Laptop → hub, port 5005: `C,<seq>,<laptop_ms>,<STOP|DRIVE>,<left>,<right>` (heartbeat, 20 Hz) and `P,<seq>,<laptop_us>` (ping, 2 Hz).
- Hub → laptop, port 5006: `S,...` status 50 Hz (19 fields, see `hub_link.FIELDS_S`), `I,...` IMU batches (10 samples, 200 Hz, both IMUs, each sample with its own ESP32 time stamp), `Q,...` ping replies.
- Time sync: NTP-style offset from the ping with the smallest round trip (`hub_link.ClockSync`); ESP32 `micros()` wrap (71.6 min) handled. Sync/accuracy limits (A8) are **not defined yet** — they need Ahmed's approval after the hardware inventory.

## 5. Fail-safe in the firmware (towards A5)
Motors run only if ALL are true, checked every loop:
1. a valid `DRIVE` command arrived in the last **300 ms**;
2. a valid TF-Luna frame arrived in the last **300 ms** (and signal strength ≥ 100);
3. when moving forward: TF-Luna and both ultrasonic readings ≥ **50 cm** (same value as `range_stop_m: 0.5` in the perception configs and PDS R7).
Otherwise both motors get PWM 0 and the reason bits are reported (BOOT, CMD_STOP, LINK_LOST, LUNA_STALE, LOCAL_RANGE). Motors are held stopped from the first line of `setup()`. PWM is capped at 200/255.
These values are what the firmware does today; the A5 test procedure and timing definition still need agreement before any pass is claimed.

## 6. Setup steps (software only — no board needed)
1. Arduino IDE → Boards Manager → install **esp32 by Espressif Systems**. Library Manager → install **Adafruit SSD1306** (it also installs Adafruit GFX).
2. Open `esp32_devkit_hub.ino`. Copy `secrets_example.h` to `secrets.h` and fill it.
3. Tools → Board → **ESP32 Dev Module**. Press **Verify** (compile only). Report the result; do not press Upload yet.
4. PC tests: `g++ -std=c++17 -I hardware/firmware/esp32_devkit_hub hardware/firmware/tests/test_hub_logic.cpp -o t && t` and `venv\Scripts\python -m unittest hardware.tests.test_hub_link -v`.

## 7. Bench bring-up order (each step needs Ahmed's approval: COM port, flashing, powering)
Set `#define TEST_MODE n` at the top of `config.h` (or before the include), upload, open Serial Monitor at 115200:
| Step | TEST_MODE | Connect only | Pass check (to be agreed) |
|---|---|---|---|
| 0 | 0 (blank sketch first) | USB only | board identified, port opens, upload works |
| 1 | 1 | TF-Luna | distance changes with a target at known tape-measured distances |
| 2 | 2 | 2× HC-SR04 + dividers | both sides read; no cross-talk |
| 3 | 3 | 2× MPU6050 | both answer (0x68/0x69); ~1 g on the vertical axis at rest |
| 4 | 4 | OLED | text visible |
| 5 | 5 | encoders + battery divider | counts change by hand; voltage matches multimeter |
| 6 | 6 | L298N + motors, **wheels off the ground** | each wheel turns both ways for 1 s, then stops |
| 7 | 0 | all + Wi-Fi | `python hardware/laptop/hub_link.py --esp-ip <ip>` shows status; unplugging Wi-Fi/laptop stops the motors |

## 8. Parts needed for the bench (from the items sheet)
DevKit + micro-USB **data** cable; TF-Luna; 2× HC-SR04; 4× 1 kΩ + 2× 2 kΩ (echo dividers); 2× MPU6050 GY-521; OLED SSD1306; L298N + lab car motors; 2× LM393 encoders; 2S 18650 pack + holder/switch + BMS + charger; LM2596; 10 kΩ + 4.7 kΩ (battery divider); breadboard, jumpers; multimeter. Only the DevKit has arrived (20 Nov).

## 9. Known limitations (not fixed yet)
- Not compiled on the real esp32 core yet (only syntax-checked against stub headers in all 7 modes).
- OLED refresh (~25 ms on the shared I2C bus, 2 Hz) delays some IMU samples; samples carry real time stamps, so gaps are visible. Option if it matters: move the OLED to the second I2C controller.
- HC-SR04 speed of sound fixed at 343 m/s (≈20 °C).
- If the laptop program restarts, its command sequence starts from wall-clock time, so it is accepted at once; if the ESP32 restarts, it accepts any new command.
- Camera loss is handled on the laptop side (FSM `stale_timeout_s`), which must then send STOP; the hub stops anyway if the heartbeat stops.
