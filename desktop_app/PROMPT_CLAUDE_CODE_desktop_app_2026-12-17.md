# Build "GP36 Station" - the native Windows desktop program for the GP36 pod

You are Claude Code in `C:\Users\ahmed\Desktop\GP36_AI`. Ahmed started you and left the laptop for the night.
Build a complete, installable, native desktop program: the ground station that runs the camera, the AI detection, the sensors,
recording, replay and evidence for his graduation project. He opens it tomorrow by double-click and shows it to his supervisor
about 22/12.

Read first: `CLAUDE.md`, `AGENTS.md`, the last 3 checkpoints of `PROJECT_STATE.md`, the last 30 lines of `PROJECT_LOG.md`.
Use the skills that fit (elite-design, verification-before-completion, systematic-debugging, usage saver) when they are listed.

## Working alone tonight

- Nobody answers questions. Take the most reasonable option, write it under "Decisions" in `desktop_app/PROGRESS.md`, go on.
- A blocked item gets one different attempt, then a line under "Blocked" with the reason, and you continue with the next item.
- The disk has only about 24 GB free. Keep everything you create under 4 GB in total, and stop writing test recordings when less than
  15 GB is free. Remove only your own temporary files inside `desktop_app/`.
- `desktop_app/PROGRESS.md` is the resume point: phase, done with evidence, next step. Update it at the end of every phase, so a
  new session can continue after a usage limit.
- Every phase ends with a program that starts and works. A smaller finished program beats a bigger broken one.

**Approved by Ahmed for this task:** all new files inside `desktop_app/`; a separate environment `desktop_app/.venv`
(Python 3.12) with packages from PyPI; short inference runs of the existing models on the laptop GPU; building the exe.

**Stays outside this task (needs Ahmed):** opening a COM port, flashing, contacting the real ESP32 boards, driving motors, the
laptop webcam, training, any train/val/test image or video, changing models or thresholds, uploads, deleting, git commits, changes
in the main `venv`, system-wide installs, admin rights.
Files outside `desktop_app/` are read-only, except one appended entry in `PROJECT_LOG.md` and one in `PROJECT_STATE.md` at the end.

## What already exists - reuse it, import it, keep it the single source of truth

| Need | Where |
|---|---|
| Detection, two models in one namespaced list | `perception/detectors.py` `CombinedDetector.predict(frame)` -> detections, hazard ms, coco ms |
| SAFE / WARNING / STOP logic | `perception/fsm.py` (`update`, `tick`), tracking `perception/tracking.py` |
| Model profile | `perception/config_card_candidate_laptop.yaml` (default), the other `perception/config*.yaml` selectable, shown read-only |
| Reference live loop and run-folder format | `detect_stream.py` (`frames.csv`, `detections.csv`, `summary.json`) |
| ESP32 hub link: status, IMU, clock sync, STOP heartbeat | `hardware/laptop/hub_link.py` `HubLink` |
| Simulated hub, no hardware | `hardware/laptop/hub_sim.py` `HubSim` |
| STOP latch, two-step RESUME, GUI heartbeat | `tools/control_panel.py` `ControlPanel` (use the class, build a new window) |
| What is wired on the bench now | `hardware/bench_tests/as_built_2026-12-14/`, `as_built_2026-12-17/` |

Live sources that exist on the bench today:

- **ESP32-CAM** (`hardware/bench_tests/test05_esp32cam_tune/`): `http://<ip>:81/stream` (MJPEG), `http://<ip>/jpg`,
  `http://<ip>/stat` (one text line), `http://<ip>/set?size=qvga|cif|hvga|vga&q=8..40`. It serves one stream viewer at a time, so
  the program opens it once and shares the frames. Known addresses: 192.168.4.1 (its own network GP36-CAM), 172.20.10.2 (phone
  hotspot).
- **ESP32 DevKit over USB serial** (`hardware/bench_tests/test03_all_sensors/`): 115200 baud, one line about every 0.2 s, format in
  the `Serial.printf` calls of the sketch. It carries both ultrasonics, both encoder counts and both MPU6050. `--` means missing.
- **Hub over UDP**: the final path (`HubLink`). The hub firmware is not flashed yet.

## Architecture

- **Native UI: PySide6 with Qt Quick (QML)**, GPU rendered. Everything on screen is drawn by Qt; the program contains no web view,
  no HTML page and no local web server.
- **Perception worker = separate process** started with the main `venv\Scripts\python.exe` (torch and CUDA live there). Frames go
  through shared memory, results through a local pipe. It always takes the newest frame. If it crashes, the UI stays alive, shows
  the fault, goes to STOP and can restart it.
- One thread or process per source (camera, serial, UDP), one session clock, every sample stored with source time, receive time
  and age. The UI thread does no I/O.
- Clean layers: `sources/`, `core/` (state, safety, recorder, calibration), `worker/`, `ui/`. `core` is testable without Qt.

## Features

1. **Live** - the picture as the hero, boxes with track ids and confidence, FSM corridor, state with its reason in words,
   left/right distance, speed, tilt, hazard count, camera fps, detection ms and data age. STOP always visible.
2. **Sensors** - live plots (both MPU6050, ultrasonics, encoders, battery), pause, zoom, cursor read-out, export of the selection.
3. **Camera** - connect, remembered addresses, size and quality control, measured fps and kB per frame, snapshot, and a guided
   end-to-end delay measurement (the program shows a running clock, Ahmed films it, types the readings, it gives median and spread).
4. **Guided bench tests** - HC-SR04 tape check (20 / 50 / 100 cm, each sensor, 5 s of samples: mean, spread, error), MPU6050 zero
   offset and tilt check, encoder counts per turn. Each gives a dated CSV, a plot and a one-page PDF. The distance limit is A4 of
   `PROJECT_PLAN.md` (<= 6 cm); other limits are typed by Ahmed.
5. **Sessions** - record video, detections, telemetry and events together; library with thumbnails, search, notes; replay with one
   timeline that moves video, boxes and plots in sync; export MP4 with overlay, CSV and a PDF session report.
6. **Evidence** - the acceptance criteria A1... of `PROJECT_PLAN.md`, each with its status (implemented / tested / simulated /
   blocked / unverified) and links to session files. A2 (frame-to-decision p95) and A3 (operational FPS) are measured live and shown
   beside their targets. Ahmed sets the status; the program never sets a criterion to passed.
7. **System** - health of every source, self test, log viewer, settings, crash report.

Desktop behaviour that makes it a real program: installed look with its own icon and window frame, Start-menu shortcut, single
instance, remembers window and layout, panels that detach to a second screen, full-screen presentation mode, command palette
(Ctrl+K), complete keyboard control, recovery of an unfinished recording after a crash, light and dark theme, 100-200 % scaling.

## Safety and honesty - built in, and covered by tests

- Starts in STOP. Space or the STOP button latches STOP from every screen, including dialogs and replay. RESUME is the existing
  two-step action. Stale data, a lost link or a dead worker leads to STOP.
- Sending DRIVE or SPEED works only with the simulated hub. For the real hub the program sends the STOP heartbeat; the drive
  controls are visible but locked with the text "Locked - needs Ahmed's approval on the bench".
- Every value carries its source and age. Old values dim and show their age; missing values show a dash, never 0 or the last value.
- Simulated or replayed data puts a clear SIMULATED / REPLAY mark on the screen, in recordings, exports and PDFs.
- All numbers on screen come from a live source, a session file or a named project file. Empty screens say what to connect.

## Design - elite level, its own character

Run the elite-design loop in the "Dashboard / app" mode: concept lines first, then tokens, then components.

- **Concept to develop:** a calibrated laboratory instrument. Quiet surfaces, exact typography, one thing in focus. The road picture
  is the light source of the screen and the controls stay calm around it.
- **Who looks:** Ahmed at the bench at night; a supervisor seeing it for the first time from two metres away. The state and its reason
  must be readable from there in one second.
- **Signature moment:** the change SAFE -> WARNING -> STOP, shown by the whole instrument in under 200 ms (shape and text as well as
  colour), with the reason in plain words.
- **Colour has a job:** neutral interface, one accent for interaction, state colours only for state, red only for STOP.
- Tabular figures for every changing number, so nothing jumps. Real hierarchy through size and space, 8 px grid, a custom icon set
  drawn as one family, both themes designed on purpose. AA contrast, visible focus, reduced-motion setting.
- Designed states for: first start, nothing connected, connecting, stale, fault, empty library, long names, 1366x768 and 4K.
- Layouts differ by task: Live is a picture with instruments, Sensors is a plotting desk, Sessions is an editor with a timeline. A grid
  of equal rounded cards, neon-on-black, glass effects and decorative gauges belong to other products.
- English interface in short, plain student words. Title: "GP36 Station". The About page names the project and Ahmed Elreefy,
  University of Hertfordshire (GAF); no logos.

## Phases - each one ends when its check is true

1. **Plan.** `desktop_app/DESIGN.md`: concept lines, tokens, one layout sketch per screen, process diagram.
   *Done when* every feature above has a screen, a data source and a test listed.
2. **Skeleton with real data flow.** Window, navigation, STOP latch, sources, demo mode (`--demo`: `HubSim`, a fake serial feed in the
   test03 format, a fake MJPEG camera server with a drawn road scene; all marked SIMULATED).
   *Done when* `--demo` runs 10 minutes without an exception or growing memory, and killing each source ends in STOP.
3. **Live + worker.** *Done when* the real models run on the demo camera through shared memory, results match
   `CombinedDetector.predict` on the same frames, and a killed worker is recovered from the UI.
4. **Sensors, Camera, Guided tests.** *Done when* each guided test gives its CSV and PDF from the demo sources, and the computed
   mean, spread and error equal an independent calculation in the tests.
5. **Sessions, Evidence, System.** *Done when* a recorded demo session replays in sync (video to telemetry within one frame), exports
   open correctly, and a recording cut by a killed process is recovered.
6. **Design pass.** Run the program, save a screenshot of every screen and state in both themes at 1366x768, 1920x1080 and 150 % scaling
   to `desktop_app/screens/`, open them and look. List at least 15 concrete faults, fix them, take the screenshots again.
   *Done when* a second look finds no clipped text, misalignment, jumping number, weak contrast or generic screen.
7. **Package.** PyInstaller folder build in `desktop_app/dist/GP36 Station/` with icon and version, `Create shortcut.bat` for desktop and
   Start menu without admin rights. Torch stays in the main `venv`; the exe finds the project folder by itself or asks once.
   *Done when* the exe itself, started outside the dev environment, passes a smoke test of every screen in `--demo`.
8. **Hand over.** `desktop_app/README.md` (start, connect camera, connect sensors, tape check, record, replay: one page) and
   `desktop_app/REPORT.md`.

Quality bar, measured on this laptop and written with the numbers in `REPORT.md`: start under 3 s to a usable window; UI at 60 fps with
live video, boxes and six plots; picture on screen under 50 ms after it is received; one hour of demo recording without loss.
A missed target is reported with the measured value.

Tests: pytest for `core` and parsers (bad, partial and missing lines included), safety rules, session format; pytest-qt for the main flows.
Run the existing `hardware/tests` and `tests/test_control_panel.py` before and after, to show that nothing outside was changed.

## Final message to Ahmed - short Egyptian Arabic

How to open it, what works, what was tested only in simulation, what is missing, and the three things he should try first with the real
camera and sensors. Start `REPORT.md` with the same list in English, using the labels implemented / tested / simulated / blocked /
unverified. Nothing here was tested on real hardware tonight, so the report says so.
