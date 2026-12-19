# GP36 Station - design (phase 1)

Mode: elite-design "Dashboard / app". Written 2026-12-17 by Claude Code (unattended night task).
Native program: PySide6 + Qt Quick (QML). No web view, no HTML page, no local web server in the program
(the fake camera of `--demo` is a separate test helper, not part of the UI).

## 1. Concept lines

1. **Concept** - a calibrated laboratory instrument. The road picture is the light source of the screen; everything
   around it is a quiet bezel with engraved scales, like the frame of an oscilloscope screen.
2. **Who looks** - Ahmed at the bench at night (dark room, close, long sessions); a supervisor seeing it for the first
   time from two metres away, who must read the state and its reason in one second.
3. **Feeling in the first 3 s** - "this measures, it does not decorate": calm, exact, trustworthy.
4. **Anti-default move** - no grid of equal rounded cards, no neon-on-black, no glass, no round gauges. Read-outs are
   engraved scale rows (label - value - unit - source/age) in one column beside the picture; plots are a stacked
   desk with one shared time axis.
5. **Signature moment** - the state change SAFE -> WARNING -> STOP. The whole instrument answers within one frame
   (< 200 ms, no animation needed): the bezel around the picture changes **shape** (SAFE hairline, WARNING thick
   frame with hatched corners, STOP solid thick frame with cut corners), the **state word** changes (large text in the
   top bar and beside the picture), the **reason in words** appears under it ("Person ahead in the corridor (0.82)").
   Colour follows, but shape and text alone carry the meaning (works in grayscale).
6. **Rhythm** - Live: picture (hero) -> instrument column -> state history strip. Sensors: toolbar -> stacked plots ->
   cursor read-out. Sessions: library -> editor with one timeline. Each screen has one focus.

## 2. Tokens (`gp36station/ui/qml/Theme.qml` is the single home)

Qt uses sRGB hex; oklch values were picked first, the hex values below are what ships.

| Token | Dark (default at night) | Light (presentation) | Job |
|---|---|---|---|
| `bg` | #0E1012 | #F3F2EE | window |
| `surface` | #15181B | #FFFFFF | panels |
| `raised` | #1C2024 | #FAF9F6 | menus, dialogs only |
| `line` | #2A3036 | #D8D6D0 | hairlines, scales |
| `text` | #E7E9EB | #17191B | primary text |
| `text2` | #A3ACB4 | #50565C | labels |
| `text3` | #78828B | #6B7177 | units, ages (AA on bg checked in phase 6) |
| `accent` | #7FB2FF | #1F5FBF | interaction only: focus ring, selection, active nav |
| `safe` | #3DB57F | #1D7A4F | SAFE only |
| `warn` | #E3A82B | #8F6200 | WARNING only |
| `stop` | #F0484E | #C3262B | STOP only (red is never used for anything else) |
| `sim` | hatch `text` on `bg` | hatch `text` on `bg` | SIMULATED / REPLAY mark (pattern, not colour) |

- Type: **Bahnschrift** (DIN-like, engraved-scale feel) for state words, headings and labels; **Segoe UI Variable**
  for body text; **Cascadia Mono** for every changing number (monospaced, so nothing jumps; falls back to Consolas).
- Scale (px at 100 %): 12 caption, 14 body, 16 read-out label, 20 value, 28 section, 56 state word (4x body),
  96 STOP word in presentation mode.
- Space: 8 px grid (4 only inside dense rows). Radius: 2 px (instrument edges), 0 on the picture bezel.
- Elevation: none on panels; one shadow only for popups (command palette, dialogs).
- Motion: state change is instant (<= 1 frame), bezel colour fade 120 ms; with "Reduce motion" all transitions are 0.
- Icons: one family drawn in code (QML `Shape`, 1.5 px stroke, square caps, 20 px grid): live, sensors, camera, test,
  sessions, evidence, system, record, stop, resume, snapshot, export, search, pause.

## 3. Screens (layout sketches at 1366x768)

```
Shell (all screens)
+----+-------------------------------------------------------------------------------+
|nav | GP36 Station   [SIMULATED]   cam * ser * hub * wrk *   00:12:31   (REC)  STATE | STOP/RESUME
|rail+-------------------------------------------------------------------------------+
| L  |                                                                               |
| S  |                          screen content                                       |
| C  |                                                                               |
| T  |                                                                               |
| R  |                                                                               |
| E  +-------------------------------------------------------------------------------+
| Y  | status line: last event / hint                                                |
+----+-------------------------------------------------------------------------------+

Live                                              Sensors (plotting desk)
+---------------------------------+----------+    +-------------------------------------+------+
|  bezel (shape = state)          | STATE    |    | [pause] [10s 30s 2m] [export sel]   |cursor|
|  +---------------------------+  | reason   |    | IMU L  ax ay az ------------------- |t=..  |
|  | picture, boxes + ids,     |  |----------|    | IMU R  ax ay az ------------------- |val.. |
|  | corridor lines            |  | Dist L   |    | Gyro   L/R ------------------------ |      |
|  |                           |  | Dist R   |    | Ultrasonic L/R -------------------- |      |
|  +---------------------------+  | Speed    |    | Encoders L/R ---------------------- |      |
|                                 | Tilt     |    | Battery --------------------------- |      |
|                                 | Hazards  |    |  one shared time axis, drag = select|      |
|  state history strip (60 s)     | cam fps  |    +-------------------------------------+------+
|                                 | det ms   |
+---------------------------------+ age      |
                                  +----------+

Camera                                            Guided tests
+-------------------------+----------------+      +-----------+------------------------------+
| preview (shared stream) | address [v]    |      | Tape L/R  | step 2 of 6: hold at 50 cm   |
|                         | connect        |      | MPU zero  |   live value  49.6 cm        |
|                         | size [QVGA..]  |      | MPU tilt  |   [Start 5 s sample]         |
|                         | quality --o--  |      | Encoder   | results table                |
|                         | fps, kB/frame  |      |           | [Save CSV + PDF]  limit 6 cm |
|                         | snapshot       |      +-----------+------------------------------+
+-------------------------+ delay wizard   |
                          +----------------+

Sessions (editor)                                 Evidence
+-----------+-----------------------------------+ +-------------------------------------------+
| search    | video + boxes                     | | A1 target | status [v] | measured | files  |
| thumb row |-----------------------------------| | A2 p95 <=300 ms | live p95 | session link   |
| thumb row | plots (same time)                 | | A3 >=5 FPS      | live fps |                |
| ...       |===== one timeline, events ========| | ...  (the program never sets "passed")    |
| notes     | [export MP4] [CSV] [PDF]          | +-------------------------------------------+
+-----------+-----------------------------------+

System: health table of every source | self test | log viewer | settings | crash reports | About
```

States designed for every data region: first start (what to connect), nothing connected, connecting, stale (value
dimmed + age), fault (text + icon, STOP), empty library, long names (elide in the middle, full name in tooltip).

## 4. Processes

```
 GP36 Station.exe / desktop_app\.venv (UI process, no torch)
 +---------------------------------------------------------------------------+
 | camera thread (MJPEG HTTP) -+                                             |
 | serial thread (test03 text) +--> core.Bus (session clock, samples with    |
 | HubLink threads (UDP)      -+     t_src, t_rx, age) --> core.Safety        |
 |                                   |        (ControlPanel latch)           |
 | recorder thread <-----------------+--> ui (QML, GPU, 60 fps timer)        |
 |      | newest frame (BGR)                                                  |
 +------|--------------------------------------------------------------------+
        | shared memory (2 slots) + named pipe (multiprocessing.connection)
 +------v--------------------------------------------------------------------+
 | worker: venv\Scripts\python.exe (torch, CUDA if visible)                   |
 |   CombinedDetector.predict -> IoUTracker -> PerceptionFSM.update          |
 |   one frame in flight; the UI always sends the newest frame                |
 +---------------------------------------------------------------------------+
 --demo adds: HubSim (UDP on 127.0.0.1), fake serial feed (test03 text format),
              fake MJPEG camera server (drawn road scene) - all marked SIMULATED
```

## 5. Feature -> screen -> data source -> test

| Feature | Screen | Data source | Test (pytest unless noted) |
|---|---|---|---|
| Picture, boxes, ids, conf, corridor | Live | camera thread + worker results | `test_worker_match` (worker == direct predict), `test_ui_flows` (pytest-qt) |
| State + reason, signature change | Live, top bar | worker FSM + safety latch | `test_safety` (latch, stale, worker dead -> STOP), `test_ui_flows` |
| Distances, speed, tilt, hazards, fps, det ms, age | Live | serial / hub / worker / camera stats | `test_bus` (age, stale, missing -> None) |
| STOP / two-step RESUME, Space from everywhere | all | `ControlPanel` | `test_safety`, `test_ui_flows` (Space in dialog) |
| Drive lock on real hub | Live (drive panel) | `core.safety.DriveGate` | `test_safety` |
| Live plots, pause, zoom, cursor, export | Sensors | bus history | `test_plots_export` |
| Connect, addresses, size/quality, fps, kB/frame, snapshot | Camera | camera thread, `/set`, `/stat` | `test_camera_mjpeg` (fake server) |
| Delay measurement wizard | Camera | typed readings | `test_benchtests` (median, spread) |
| HC-SR04 tape check, MPU zero/tilt, encoder counts | Guided tests | serial / hub | `test_benchtests` (independent calc), CSV+PDF written |
| Recording (video+det+telemetry+events) | top bar, Sessions | recorder | `test_session_format`, `test_recovery` |
| Library, search, notes, replay in sync | Sessions | session folders | `test_session_format` (sync within one frame) |
| Export MP4 / CSV / PDF | Sessions | session folder | `test_exports` |
| Acceptance criteria A1..A9 with status | Evidence | `PROJECT_PLAN.md` + `evidence_status.json` | `test_evidence` (never auto "passed") |
| A2 p95, A3 fps live | Evidence | worker timing | `test_evidence` |
| Health, self test, logs, settings, crash report, About | System | all sources | `test_ui_flows` |
| Single instance, remembered layout, detach panel, presentation, Ctrl+K, themes, scaling | shell | settings | `test_ui_flows`, screenshots in phase 6 |
| Parsers (test03 line, cam /stat) incl. bad/partial lines | - | - | `test_parsers` |

## 6. Decisions recorded here

- Video is recorded as the camera's own JPEG frames (no re-encode, no quality loss, cheap): `video.mjpg` + `frames.csv`
  index (frame, byte offset, size, t_rx). MP4 with overlay is made only on export.
- A2 in this program = time from the frame's **receive** on the laptop to the FSM decision. Capture-to-receive delay is
  not visible in MJPEG; it is measured separately with the guided delay wizard. Both are shown, never added silently.
- Battery is shown only from the hub (`vbat_mv`); test03 has no battery field, so the Battery plot says "hub only".
