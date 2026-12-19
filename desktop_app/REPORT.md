# GP36 Station - report (2026-12-18)

**Nothing was tested on real hardware tonight.** No COM port was opened, no ESP32 board was contacted, no motor was
driven, the laptop webcam was not used. Every "tested" below means tested with the simulated sources of `--demo`
(HubSim, fake test03 serial feed, fake MJPEG camera drawing a synthetic scene) or with unit tests. Simulation does not
prove hardware performance or safety. The AI worker ran on CPU (GPU not visible inside Claude Code's sandbox, D1).

## Status list
Labels: implemented / tested (simulation or unit test) / simulated / blocked / unverified.

| Feature | Status | Evidence |
|---|---|---|
| Native program (PySide6 + Qt Quick, no web view), 7 pages | implemented, tested (simulation) | `tests/test_ui_flows.py`, `evidence/phase7_exe_smoke.json` |
| Starts in STOP; Space / STOP button latch from every page; two-step RESUME (existing ControlPanel) | implemented, tested (simulation) | `tests/test_ui_flows.py`, `tests/test_safety.py` |
| Stale data / lost link / dead worker / killed source -> STOP | implemented, tested (simulation) | `tests/test_station_faults.py`, `tests/test_worker.py` (slow) |
| STOP reaching the real pod (A5 timing on the vehicle) | unverified - needs hardware and Ahmed's approval | - |
| DRIVE / SPEED with the simulated hub only; locked with a real hub ("Locked - needs Ahmed's approval on the bench") | implemented, tested (unit) | `tests/test_safety.py` |
| AI worker (existing models, own process in the main venv, frames through shared memory, restart from the UI) | implemented, tested on CPU with simulated frames | `evidence/phase3_worker_match.txt` (6 frames, 17 detections, all equal to `CombinedDetector.predict`) |
| Worker on the GPU | unverified (GPU not visible in the sandbox) | D1 in PROGRESS.md |
| Live page: picture, boxes, decision, readouts with source and age | implemented, tested (simulation) | `screens/after/`, `evidence/perf_ui_1366_c.json` |
| Sensors page (IMU x2, ultrasonic, encoders, battery plots; time window, pause, cursor, selection) | implemented, simulated | `screens/after/` |
| Camera page: connect by address, stats | implemented, tested with the fake MJPEG camera only | `tests/test_station_faults.py` |
| Camera delay wizard (phone stopwatch) | implemented, unverified (needs the real camera) | - |
| Guided tests: tape 20/50/100 cm (A4 limit 6 cm), MPU zero, tilt, encoder counts -> CSV + PNG + PDF | implemented, tested (simulation): mean / sd / error equal numpy on the raw CSV samples | `tests/test_guided_tests.py` |
| Real tape check (A4) | not done - needs hardware | - |
| Sessions: record, library, replay in sync, export MP4 / CSV / PDF, recovery of a cut recording | implemented, tested (simulation) | `tests/test_session_format.py` (420 replay times, 0 frames apart) |
| Evidence page A1..A9 (Ahmed sets status, never auto "passed", A2 p95 and A3 FPS live) | implemented, tested (unit + UI) | `tests/test_ui_flows.py` |
| System: health, self test, logs, settings, crash report, About | implemented, smoke-tested | `evidence/phase7_exe_smoke.json` |
| System > Connect: COM port + hub IP | implemented, unverified (opening a COM port is outside tonight's approval) | - |
| Single instance, remembered window, detachable panels, presentation mode (F11), Ctrl+K palette, keyboard, light/dark, 100-200 % scale | implemented; palette, keys, theme, detach, presentation exercised in tests / screenshot tours | `tests/test_ui_flows.py`, `screens/after/` |
| SIMULATED / REPLAY marks on screen, recordings, exports, PDFs | implemented, tested (simulation) | `tests/test_guided_tests.py`, `tests/test_session_format.py` |
| Exe (PyInstaller folder build, icon, version 0.1.0) | implemented, smoke-tested on all 7 pages with `--demo` | `evidence/phase7_exe_smoke.json` |
| `Create shortcut.bat` (Desktop + Start menu, no admin) | implemented, unverified (not run: it writes outside `desktop_app/`) | - |

## Quality bar (measured; laptop at 150 % Windows scaling, `--demo`, worker on CPU)

| Target | Measured | Met? | Source |
|---|---|---|---|
| Start under 3 s | exe, window shown 831-999 ms after Windows started the process (5 warm runs, with and without the worker); first run right after the build: 3313 ms (cold disk cache, `--demo` with worker) | yes when warm; the one cold run was 0.3 s over | `evidence/phase8_start_times.txt`, `evidence/phase7_exe_smoke.json` |
| UI at 60 fps with live video and boxes | Live page: frame cost p50 2.21 ms, p95 9.80 ms (budget 16.7 ms); 43.8 frames/s rendered (the window repaints only when something changes; camera sends 15 fps) | yes for the Live page (cost within the 60 fps budget) | `evidence/perf_ui_1366_c.json` |
| ... and six plots at the same time | six plots in the main window + picture in a detached window: frame cost p50 28.61 ms, p95 36.31 ms, 19.2 frames/s | **no** - about 28 fps at best (1000 / 36.31) | `evidence/perf_ui_1366_c.json` |
| Picture on screen under 50 ms after receive | Live page: p50 10.9 ms, p95 22.7 ms (n 451) | yes | `evidence/perf_ui_1366_c.json` |
|  | with six plots also on screen: p50 74.6 ms, p95 121.8 ms (n 600) | **no** | `evidence/perf_ui_1366_c.json` |
| One hour of demo recording without loss | 3620 s SIMULATED recording: 54 305 frames, frame numbers 210..54514 with 0 gaps, 0 frames that do not decode, index ends exactly at the video file end (1 439 091 237 bytes), telemetry 2 451 962 rows / decisions 25 449 / detections 42 257 with 0 damaged rows, per-source times never go back, recorder dropped 0, exceptions 0, worker ready all hour, RSS 304.7-354.7 MB after the first 35 s (`evidence/phase8_record_1h_verify.json`) | yes (simulation) | `evidence/phase8_record_1h.json` |

Before the speed work the six-plot case was 8.4 frames/s, cost p95 134.67 ms, picture p95 245.9 ms
(`evidence/perf_ui_1366.json`). Fixes: plot history by binary search, 1-device-pixel cosmetic pens on screen
(`build/bench_lines.py`: 0.03 ms vs 1.37 ms per 200-point line), plots repaint at 15 Hz. Remaining cost: all plots
and the picture are painted in Python on the GUI thread (D6). Next step if needed: paint plots into a cached image
only when new data arrives, or move plots to Qt Graphs.

Pipeline numbers seen in the same runs (A2/A3 on CPU, SIMULATED camera, laptop receive -> decision, D4): A2 p95
214.99 ms, A3 6.92 FPS (`evidence/phase7_exe_smoke.json`). These are not evidence for A2/A3 on the pod.

## Checks run
- `pytest tests -m "not slow"`: 42 passed. Slow worker tests: full run incl. slow 44 passed in 62.41 s (`evidence/phase8_all_tests.txt`).
- Existing project tests (run with `desktop_app/.venv`, D2): `hardware/tests` 36 passed + 5 subtests
  (`evidence/existing_tests_hardware.txt`); `tests/test_control_panel.py` 10 passed
  (`evidence/existing_tests_control_panel.txt`). After all changes: same results, 36 passed + 5 subtests, 10 passed (`evidence/existing_tests_*_after.txt`). No file outside `desktop_app/` was changed except one entry each in PROJECT_LOG.md and PROJECT_STATE.md.
- 10-minute demo soak: exceptions 0, threads 9 flat, RSS 248.9 -> 290.0 -> 287.8 MB (`evidence/phase2_soak_600s.json`).
- Design pass: 27 faults found and fixed (`screens/FAULTS.md`), 116 + 116 screenshots, contrast 25 pairs all AA.
- Code review of the new code: 4 defects fixed (PROGRESS.md, "Code review").

## Not done / known limits
- Nothing on real hardware (see top). GPU speed not measured.
- Six plots + live picture together do not reach 60 fps or 50 ms picture delay (numbers above).
- Shortcuts not created (Ahmed runs `Create shortcut.bat`).
- The main `venv` has no pytest, so the existing tests could not be run there (D2).
- Memory: in the 1-hour run the first two samples (15 s, 25 s) showed RSS 2435.6 / 2452.9 MB, then 316 MB at 35 s
  and 304.7-354.7 MB for the rest. Not reproduced in two 45 s runs (290-327 MB, `build/rss_check*.json`). Cause unknown.
- Telemetry rows from the hub and the serial feed are written in arrival order, so between the two sources a row can
  be up to 64.6 ms earlier than the row before it (each source alone is in order). Replay reads per channel.
- The 1-hour test recording (`station_data/sessions/20261218-151230_soak_recording`, 1.5 GB) is kept as evidence;
  Ahmed may delete it.
- Disk: everything created by this task is in `desktop_app/` (2.9 GB in total, of which the 1-hour test recording is 1.5 GB; disk free after: 17 GB).

## The 3 things to try first with real hardware
1. Camera page: connect the ESP32-CAM (192.168.4.1 or hotspot 172.20.10.2), check picture, FPS, and run the delay
   wizard with a phone stopwatch.
2. System > Connect the sensor board COM port (with Ahmed's OK), watch the Sensors page, then do the tape check
   20 / 50 / 100 cm on the Tests page (A4, limit 6 cm).
3. With the pod on the bench, wheels off the ground: connect the hub, pull the camera / Wi-Fi and check that STOP
   latches and the pod stops (A5), then try the two-step RESUME.

## Update 2026-12-18 evening - hub over Wi-Fi parts (prompt `PROMPT_CLAUDE_CODE_station_update_2026-12-18.md`)

| Item | Status | Evidence |
|---|---|---|
| Camera reads the ESP32 chunked MJPEG stream (`resp.readline` / `resp.read`, fix kept) + unit test with a CHUNKED fake server (chunk cuts inside headers and JPEG) | implemented, tested (unit test); the same test FAILS with the old `resp.fp` reads ("bad JPEG frame skipped") | `tests/test_station_update.py::test_camera_reads_chunked_mjpeg` |
| Battery V + percent (approx.) on the top bar, Live readouts and Sensors page: `core/hubinfo.py batt_percent()` = copy of `battPercent()` (same table, same integer maths); "-" for no hub or < 5.5 V; LOW < 20 %, VERY LOW < 10 % (colour + word). Display only: no new automatic STOP, no threshold changed | implemented, tested (unit test against the firmware table points + hand-worked values), seen in `--demo` | `tests/test_station_update.py` (3 battery tests) |
| Hub STOP reasons in words (bits 0x01 laptop STOP / no DRIVE, 0x02 link lost, 0x04 TF-Luna not connected, 0x08 something closer than 50 cm, 0x10 no command yet) on Live, Sensors, System > Health and System > Connect | implemented, tested (unit test, simulation) | `test_reason_words`, `test_demo_station_shows_reasons_battery_and_imu_missing` |
| IMU L / R MISSING (INT16_MIN samples) with the time it went missing; each MISSING / back is a bus event (event log + recording). "Back" after 20 good samples in a row, so a flickering MPU gives one pair of events | implemented, tested (unit test, simulation) | `test_imu_watch_events`, demo station test |
| Remembered camera address and hub IP; System > Connect > "Connect camera + hub" (first time 172.20.10.2 / 172.20.10.4). Opens no COM port | implemented, tested (unit test with the connect calls replaced; no network) | `test_connect_all_uses_remembered_addresses` |
| `--demo`: vbat 8.4 -> 6.6 V over 5 min, TF-Luna on 12 s / off 8 s (reason 0x04 from HubSim's own hub_decide copy), left IMU missing 4 s of every 30 s; SIMULATED marks kept. `hardware/laptop/hub_sim.py` not changed (a wrapper on its send socket in `sources/demo.py`) | implemented, tested (simulation) | `test_demo_hub_out_rewrites_vbat_luna_and_imu` |
| All tests | 53 passed (44 before the update + 9 new) | `evidence/update_2026-12-18b_tests.txt` |
| Exe rebuilt (same PyInstaller command as `build_exe.bat`) and smoke-tested with `--demo`: all 7 pages shown, no errors, window 2810 ms after start | tested (simulation) | `evidence/update_2026-12-18b_build_log.txt`, `evidence/update_2026-12-18b_exe_smoke.json` |
| With the real hub / camera | unverified (not run in this update: no hardware contact) | - |

Files changed (copy `<file>.before_2026-12-18b` kept for each): `gp36station/sources/hub_src.py`, `gp36station/sources/demo.py`,
`gp36station/ui/backend.py`, `gp36station/ui/qml/Main.qml`, `SensorsPage.qml`, `SystemPage.qml`, `Readout.qml`, `README.md`, `REPORT.md`.
New: `gp36station/core/hubinfo.py`, `tests/test_station_update.py`. Old exe kept in `desktop_app/dist_before_2026-12-18b/` (355 MB;
delete only with Ahmed's OK). The `.before_2026-12-18b` QML copies are also copied into the exe folder (the spec bundles the whole
qml folder); Qt ignores them.
