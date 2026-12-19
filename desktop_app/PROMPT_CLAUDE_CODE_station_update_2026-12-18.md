# Prompt for Claude Code - update GP36 Station with today's hardware additions - 2026-12-18 evening

Read AGENTS.md, PROJECT_STATE.md (checkpoints of 18/12), the 18/12 entries at the end of PROJECT_LOG.md,
desktop_app/README.md, desktop_app/REPORT.md and desktop_app/PROGRESS.md first. Talk to Ahmed in short Egyptian Arabic.
Label every result implemented / tested (simulation or unit test) / tested on hardware / unverified.

## What changed today (the program must follow it)
1. `desktop_app/gp36station/sources/camera.py`: reads the ESP32-CAM stream chunk-aware (resp.readline / resp.read).
   Keep this fix. Add a unit test with a CHUNKED fake MJPEG server (the old fake camera was not chunked, so the bug
   was missed).
2. The bench DevKit now runs `hardware/firmware/esp32_devkit_hub` over Wi-Fi: DevKit 172.20.10.4, laptop 172.20.10.3,
   camera 172.20.10.2 (iPhone hotspot). Status packet field vbat_mV is now REAL: voltage sensor module 30k/7.5k,
   VBAT_DIVIDER 5.0, VBAT_CAL 1.118, mean of 16 + filter -> 7.9 V matched the multimeter.
3. The hub OLED shows: state + why + RSSI, IP, US L/R, ENC L/R, MPU 0x68 / 0x69 accel (or MISSING), Luna + battery
   V and percent, uptime. Battery percent = `battPercent()` in esp32_devkit_hub.ino: 2S, per-cell volts mapped
   linearly between 3.30/3.60/3.70/3.75/3.80/3.90/4.00/4.10/4.20 V = 0/5/12/25/40/65/80/90/100 %.
   It is APPROXIMATE (generic curve, voltage under load).
4. Hub STOP reason bits (hub_logic.h): 0x01 laptop STOP / no DRIVE, 0x02 link lost, 0x04 TF-Luna stale,
   0x08 something closer than 50 cm, 0x10 no command since power-up.

## Do this (Ahmed's approval: edits inside desktop_app/ only, tests, one exe rebuild with desktop_app/build_exe.bat)
A. Battery on the Live page top bar and the Sensors page: volts + percent with the same table as the firmware
   (one Python function, unit-tested against the firmware table values), marked "approx." Show "-" when there is no
   hub or vbat < 5.5 V (switch OFF / USB back-feed). Colour: normal / warning below 20 % / alert below 10 %.
   Warning only - do NOT add any new automatic STOP or change safety thresholds (that needs Ahmed's approval).
B. Hub STOP reasons in words wherever the hub state is shown (e.g. "STOP: TF-Luna not connected, no command yet").
C. Each IMU shows MISSING clearly when its samples are missing (INT16_MIN), with the time it went missing.
   The left MPU sometimes drops on the bench; the event list should record each MISSING / back.
D. Remember the last camera address and hub IP. One button "Connect camera + hub" on the System page that uses
   them. No COM port is opened by this button.
E. Simulated sources (--demo): vbat in the 2S range (8.4 -> 6.6 V slowly), and the hub reasons bits, so the demo shows
   A-C. Keep the SIMULATED marks.
F. Tests: `pytest tests` all pass (old + new). Then rebuild the exe with `desktop_app/build_exe.bat` (Ahmed is not
   watching: run the same pyinstaller command it runs). Smoke-test the exe with `--demo` on all pages.
G. README.md: add 5 lines for the new parts. REPORT.md: add a dated section. Keep a `<file>.before_2026-12-18b`
   copy of every existing file you change.

## Forbidden
COM ports, flashing, any change in hardware/firmware, motors / DRIVE / RESUME on the real hub, new auto-STOP rules or
threshold changes, training, test sets, model changes, deleting or moving files, git commits, uploads, main venv changes.

## Backup paths
- A test fails after 2 fixes -> stop that part, report it, keep the rest.
- Exe build fails -> keep the old exe, report the build log lines, the source version still runs with
  `desktop_app/.venv`.

## Finish
Append one entry to PROJECT_LOG.md and a checkpoint to PROJECT_STATE.md. Tell Ahmed in 5 lines what changed and how
to try it with the real hardware (switch ON, hotspot, open GP36 Station, "Connect camera + hub").
