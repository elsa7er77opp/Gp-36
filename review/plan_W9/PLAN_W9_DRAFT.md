# GP36 - Week 9 plan (DRAFT for the 22/11 meeting)

Status: draft written 2026-11-22 00:30 by Claude (chat). Not approved. Nothing here is run until Ahmed approves it after the meeting.
Week covered: after the 22/11 meeting until the next one (next meeting date: not found, ask).
Every number has its source. Targets A1-A9 are from PROJECT_PLAN.md. None of A1-A9 is met yet.

Tags: [CC] = Claude Code can do it overnight (no GPU, no hardware, no test set, no deletes). [AHMED] = needs Ahmed physically or his double-click. [DECIDE] = needs a decision from the supervisor or Ahmed.

## Where we are (sources)
- A1: place-split val mAP50 0.738 (pothole 0.750, speed bump 0.726), target 0.90 each. Source: PROJECT_PLAN.md, runs/card_C_11n_tgt_s0_CARDVAL.txt. The 0.967 is a random-frame split and does not count for A1 (AGENTS.md).
- Error analysis: night recall 0.394 / 0.352 vs day 0.784 / 0.792; 79 % of pothole false positives come from one Italian town. Source: review/stage59/RESULTS.md (via handoff 29).
- YOLO11n / v8n / v8s: mean mAP50 0.663 / 0.669 / 0.682, within 2 points. Source: review/stage55/RESULTS_seed1.md. Lesson: use at least 2 seeds.
- ESP32 link demo: decision to ESP-confirmed p50 35.6 / p95 65.6 ms; 2 LINK_LOST STOPs on Wi-Fi drops. Source: runs/demo_esp/esp_link_20261121-204656 and -204912.
- Hardware: no requested component has arrived (PROJECT_STATE.md checkpoint 2026-11-21 22:50). The place-split TEST set has not been used (00_START_HERE.md).

## Work packages

### P1 - A1: pothole and speed bump AP50 >= 0.90 on an independent test
1. [CC] Read-only audit of the false-positive town: list its images and labels, per-place AP table, sample of 50 images for Ahmed to check labels by eye. Output: review/stage61/. Fallback: if the cause cannot be seen from the images, Ahmed reviews the 50-image sample.
2. [DECIDE] Experiment proposal (training needs Ahmed's approval first). Candidates taken from the error analysis: low-light / night augmentation, hard-negative images from the false-positive town, extra data. Rules: validation only, at least 2 seeds, same protocol as Stage 55 so results compare. Time reference: Stage 55 seed 1 (3 models) ran 06:20-09:03 (PROJECT_LOG.md 2026-11-21). [AHMED] launches a visible bat; [CC] prepares the bat and the accept rule in STATUS before the run, but does not launch it.
   Fallback: if validation does not improve over 2 seeds, keep the current model, report it honestly, and discuss with the supervisor the other options from the classification reading (second-stage classifier for doubtful boxes).
3. [DECIDE] Final independent evaluation for A1: freeze the protocol first. The place-split test set is unused, so it can be the single approved final use (ledger entry required). Fallback if the supervisor wants new footage: record our own scenes with the real camera (camera not arrived) and keep them separate from training and calibration footage.

### P2 - A2 (p95 <= 300 ms) and A3 (>= 5 FPS)
1. [AHMED] Run Stage 58 webcam latency bat (not run yet). Fallback: repeat with the ESP32-CAM when it arrives; webcam numbers are only provisional.
2. [CC] Fix the latent `esp_to_laptop_us` issue in the laptop link code (ordinary software edit, FSM unchanged) and add a test. Fallback: if the fix changes the protocol, stop and ask.
3. [DECIDE] Write the timing definition (capture time to decision) and freeze it before the final measurement.

### P3 - A5: STOP within 1 s on stream, sensor or link loss
1. [CC] Read-only analysis of existing demo logs: time from the last command to LINK_LOST STOP. Add software fault-injection tests (stream loss, sensor loss, link loss) on the laptop side and the simulator. Label all results "simulation, not a physical pass".
2. [DECIDE] Agree the exact timing definition before any real test. A real pass needs the vehicle (blocked: lab car access).

### P4 - A7: tracking
1. [CC] Tracker module and tests on recorded permitted video, behind the existing interface. Candidate: a built-in Ultralytics tracker (to be verified before use); fallback: simple IoU tracker.
2. [DECIDE] Quality metrics and limits are still undefined (PROJECT_PLAN.md). Ahmed proposes metrics to the supervisor; no thresholds are invented here.

### P5 - A6: IMU surface classification >= 85 %
1. [CC] Pipeline skeleton (windowing, features, classifier, confusion matrix) tested on a public IMU dataset if one is found; classes bump / pothole / smooth. Check paper 16 (de Lima Costa 2026) for data. Fallback: collect our own data when the MPU6050 arrives.
2. [DECIDE] Data collection protocol and split (independent recordings).

### P6 - A4 and A8: distance, calibration, time sync
1. [CC] Camera calibration script and a dry run with the laptop webcam (checkerboard), clearly marked as a dry run.
2. [DECIDE] Distance range, error tolerance and sync tolerance must be proposed after the hardware inventory and approved (AGENTS.md). Old outline range 0.2-3 m is only a historical proposal.

### P7 - Mechanical, electrical, parts (A9)
1. [AHMED] Chase the missing components (Eng. Mostafa / PTO) and the lab car access (Dr. Hossam). Fallback: build the pod CAD and wiring on provisional dimensions only, marked as assumptions.
2. [CC] Prepare a new corrected copy of the wiring notes (the old line "Only the DevKit has arrived" is wrong; do not overwrite the original). Power budget table with datasheet numbers and their sources.
3. [DECIDE] Static FEA: choose the part and load case. Stopping-distance model: needs vehicle speed and braking data (not found in the files read).

### P8 - Documents
1. After the meeting: logbook W9 page in the same layout as Logbooks_W3-W8.docx.
2. Weekly supervisor package in deliverables/supervisor/YYYY-MM-DD/ (AGENTS.md).
3. [CC] Inventory check against the previous one; propose cleanup, do not delete.

## Overnight list for Claude Code (all without GPU, hardware, test sets, deletes)
P1.1, P2.2, P3.1, P4.1, P5.1, P6.1, P7.2, P8.3. Each step ends with a log entry and a short result file; failures are recorded and the next independent step continues.
Needs Ahmed's explicit OK before it starts: any training bat launch (P1.2), the test set (P1.3), anything on hardware.

## Questions for the supervisor
1. Final A1 evaluation: use the unused place-split test, or new footage?
2. Tracking quality metrics and limits (A7).
3. Distance range and sync tolerance (A4, A8).
4. Vehicle speed and braking data for the stopping-distance model.
5. Next meeting date and delivery date for the missing components.

## Owner approval - 2026-11-22 00:19 (Africa/Cairo)
- Ahmed approved this draft as the plan to discuss at the 22/11 meeting. Scope: the plan only. NOT approved: training, test-set use, hardware, deletes. The overnight [CC] items start after the meeting, with changes from the supervisor.

## Update 2026-11-22 01:40 - FEA decision and correction (Claude chat, owner confirmed SolidWorks)
- Owner: use SolidWorks (Simulation, static), as in the outline (O3, Table 5). Not ANSYS.
- Correction to P7.3 and question 4: speed and mass limits are NOT missing. Outline PDS: speed up to 1 m/s (R10, test speeds 0.3-1 m/s), pod mass <= 1 kg and fits a 20 x 12 cm deck (R11). Source: Project_Outline_2026-11-07b_text.md (Project docs). Use as provisional design limits, marked as assumptions.
- Pod mass does not need printing or the car: take it from the CAD (printed part volume x PLA density from the SolidWorks library) plus component masses from datasheets (source next to each; "not found" if missing). It is an estimate, to be replaced by a scale measurement later.
- Load case (provisional): tower fixed at the base plate; camera, TF-Luna, HC-SR04, IMUs, OLED as point masses; speed-bump shock as an assumed equivalent load, bump height and shock factor marked as assumptions (not found in files). Output: stress and deflection plot with the assumptions listed next to it.
- Fallback: if the Simulation add-in is not licensed, the same static check in ANSYS (tool change only, tell the supervisor). The real car is not needed for the tower check; it only affects how the pod is fixed to the car.

## Update 2026-11-22 02:30 - decisions 1 and 2 from MORNING_2026-11-22.md (Ahmed: "choose the best and do it")
- Decision 1 (stream-loss STOP > 1 s, stale_timeout_s 1.0): chose option (a), 0.5 s, as a NEW config copy perception/config_card_candidate_laptop_stale05.yaml. The approved config is unchanged (not overwritten); nothing switches to the new one until Ahmed says so. Risk to check with real stream: frame gaps > 0.5 s cause false STOPs (phone-hotspot status gap seen up to 2194 ms, runs/demo_esp run -204912, PROJECT_LOG). Fallback: keep 1.0 s and agree with the supervisor that A5 timing starts when the stream is declared lost.
- Decision 2 (frozen capture loop keeps DRIVE): chose option (a), command lease in hardware/laptop/hub_link.py: new optional parameter drive_lease_s (default None = old behaviour, so existing tests and the LED demo are unchanged). A driving program must pass drive_lease_s and call set_drive() every frame. Fallback: watchdog thread calling fsm.tick().
- Tests: hardware/tests/test_command_lease.py (simulation, not a physical pass). Results recorded below after the run.
- Not done (Ahmed only): check the 50 Avetrana images; cleanup items N2-N6. Not installed: lap (ByteTrack) - IoUTracker kept, no environment change.

- Test results 2026-11-22 (simulation, not a physical pass; source review/stage61/tests_lease_2026-11-22.txt): test_command_lease 5 OK (lease 300 ms: last set_drive -> sim motors 0 = 302.7 ms; frozen loop -> 264.6 ms; stale 0.5 s stream loss -> 561.1 ms; each run varies, 511-561 ms seen); test_fault_injection 8 OK (default behaviour unchanged, stale 1.0 s chain 1010.5 ms, known-gap test still passes); test_hub_link 10 OK. First run of the new file had 1 failure = bug in my test (waited for motors (0,0) before DRIVE arrived); fixed in the test only, 4 repeat runs OK.
