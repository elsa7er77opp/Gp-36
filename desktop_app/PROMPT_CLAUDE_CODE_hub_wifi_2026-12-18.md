# Prompt for Claude Code - DevKit sensors to GP36 Station over Wi-Fi (no USB cable) - 2026-12-18

Read AGENTS.md, PROJECT_PLAN.md, PROJECT_STATE.md and the end of PROJECT_LOG.md (18/12 entries) first.
Talk to Ahmed in short Egyptian Arabic. Label every result tested / simulated / calculated / unverified.

## Goal
The bench DevKit sends all sensors to GP36 Station over Wi-Fi, so the Sensors page works with no USB cable.
Today the DevKit runs `hardware/bench_tests/test03_all_sensors` (OLED + serial only).
The camera already works in GP36 Station over Wi-Fi (fixed today in `desktop_app/gp36station/sources/camera.py`).

## Current hardware (do not change it)
- Wiring: `hardware/bench_tests/as_built_2026-12-18/WIRING_AS_BUILT_FULL_2026-12-18.md`.
- Power: 2S battery -> BMS -> 2 A fuse -> switch -> LM2596 5.0 V -> 5V rail -> DevKit VIN. USB to the laptop is safe
  together with the battery (board diode). ESP32-CAM is on the same 5V rail.
- Connected to the DevKit: OLED 0x3C, MPU6050 0x68 + 0x69, HC-SR04 L (23/18) + R (4/19), encoders D34/D35.
- NOT connected: L298N, motors, TF-Luna, VBAT divider (GPIO36 floats, so the battery value is meaningless - say so).
- Network: Ahmed's iPhone hotspot (camera at 172.20.10.2). Laptop must be on the same hotspot.

## Ahmed's approvals for this task (only these)
1. Create `hardware/firmware/esp32_devkit_hub/secrets.h` from `secrets_example.h`. Fill LAPTOP_IP from `ipconfig`
   (the Wi-Fi adapter on the hotspot, usually 172.20.10.x). Leave WIFI_SSID / WIFI_PASSWORD as placeholders and open the
   file in Notepad for Ahmed to type them himself. Never print, log or commit the password. Check `secrets.h` is
   git-ignored (add a `.gitignore` in that folder if not).
2. Compile `hardware/firmware/esp32_devkit_hub` (TEST_MODE 0) for "ESP32 Dev Module", esp32 core 3.3.12, with
   arduino-cli if it is installed or the Arduino IDE CLI; install only missing Arduino libraries it needs
   (Adafruit SSD1306 / GFX are already used by test03). If the compile fails, fix only compile errors and report each fix.
3. Flash it ONCE to the DevKit on COM3 (check the port first). Before flashing: confirm in config.h TEST_MODE 0 and
   that no motor or L298N is connected (it is not). Close any program using COM3 first.
4. After flashing: open COM3 serial monitor (115200) for at most 60 s to read the boot lines (MPU / OLED found, Wi-Fi
   connected, the DevKit's IP). Then the cable may stay or go.
5. Windows firewall: if GP36 Station does not receive UDP 5006, tell Ahmed the exact rule to add (he does it himself,
   admin). Do not change firewall or system settings yourself.
6. Connect GP36 Station to the hub: System page > hub IP = the DevKit's IP. Check the Sensors page shows US L/R, both
   IMUs, encoders, RSSI and that the hub state stays STOP (expected: no TF-Luna, no DRIVE command).
7. If the hub firmware or GP36 Station needs a code change to show the sensors, propose it first with the exact lines;
   keep a copy `<file>.before_2026-12-18` before any edit. Rebuild the exe only with `desktop_app/build_exe.bat`
   after Ahmed's OK.

## Forbidden
Motors / DRIVE / RESUME on the real hub, TEST_MODE 6, any change to motor or fail-safe values in config.h,
training, test sets, model or threshold changes, deleting or moving files, overwriting without a `.before_` copy,
git commits, uploads, flashing the ESP32-CAM, changes to the main `venv`.

## Backup paths
- Compile error you cannot fix in 2 tries -> stop, report the error, offer to flash test03 back (it works).
- Wi-Fi does not connect -> check SSID/password typed by Ahmed, 2.4 GHz hotspot ("Maximize Compatibility" on iPhone).
- GP36 Station gets nothing -> run `hardware/laptop/hub_link.py` alone to see if packets arrive (firewall vs app).
- Anything strange on the bench (heat, smell, resets) -> tell Ahmed to switch the battery OFF.

## Finish
Append one entry to PROJECT_LOG.md and a checkpoint to PROJECT_STATE.md (what was flashed, the DevKit IP, what the
Sensors page showed, what is unverified). Tell Ahmed in 5 lines what works and how to go back to test03.
