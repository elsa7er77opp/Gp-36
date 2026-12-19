# GP36_AI — Current Cross-Assistant Checkpoint

Checkpoint date: 2026-11-20, Africa/Cairo. Writer: Codex.
Read `AGENTS.md` and `PROJECT_PLAN.md` first. History: `PROJECT_LOG.md` and the legacy append-only STATUS file.

## Current task
Create the English project plan, standing rules/core prompt, and durable cross-assistant handoff from Ahmed's approved decisions. These control documents are now written. No CAD, firmware, new model integration or hardware implementation is claimed complete by this documentation task.

## Approved scope and priorities
- Complete system, with all mandatory criteria in PROJECT_PLAN.
- Routine work may proceed autonomously; major actions require explicit scope-specific approval.
- Failed approach: propose alternatives, then wait. Required verification blocked: stop the affected task and report.
- Automatic stage transitions only after their gates pass and within authority.
- Preliminary adjustable pod CAD before 2026-11-22; firmware/setup/parts preparation by 2026-11-22.
- Build on existing dual-detector software; prepare hardware integration while improving the model separately.
- Weekly local supervisor packages; Ahmed manually uploads to Drive.
- Continuous persistent checkpoints for switching between Claude, Codex and Manus.

## Confirmed hardware / missing inputs
Only ESP32 DevKit available (Ahmed's report). Exact variant/pinout not yet confirmed. Camera, car and other sensors have not arrived. Vehicle dimensions and mounting holes are unknown. Preliminary CAD with explicitly labelled assumptions is approved; manufacturing is not approved.

## Existing code and evidence
- `detect_stream.py`: streaming, warm-up, logging and FSM loop.
- `perception/detectors.py`: NamespacedDetector and CombinedDetector, two separate checkpoints.
- `perception/fsm.py`: image-based decisions plus optional range input; thresholds provisional.
- `perception/config.yaml`: still selects old `v3a_r1` hazard model. CARD candidate/paper/all-COCO profiles exist separately. Do not change the approved/default model without permission.
- Core dataset library: `gp36data/`; CARD preparation: `review/card_v1/`; training launchers: `bat/`.
- Previous inspection in this chat: 149 Python files parsed without syntax errors; 102 selected unit tests passed. These are historical checks from this session, not full-suite or hardware certification. Console results were not saved as independent report files.
- Selection used: test_perception, test_labels, test_io, test_dedup_split, test_metrics_report, test_wbf_ensemble, test_calibrate_thresholds, test_coco_eval. Loaded via unittest with `tests` added to sys.path.
- Results: PAPERTEST 0.967 random-frame mAP50 vs targeted CARDVAL 0.738 place split. See the run files in PROJECT_PLAN. Final independent >=90% per-class gate remains open.
- Existing test-use ledger: `review/metrics_r3/TEST_LEDGER.csv`; inspect before any test-related action. No new test-set inference was run during this review/documentation work.

## Known findings — not fixed in this task
1. `review/card_v1/card_leakcheck.py` uses the dataset argument inside its output filename; `data/road_hazards_card_v4` introduces a missing intermediate output directory. Static path reproduction confirmed this.
2. Stream stale-input handling happens after `cap.read()` returns; a blocking read is not covered by an independent watchdog. Failure states are not logged like ordinary frames.
3. `total_ms` excludes acquisition, rendering and output; displayed FPS is not full end-to-end operational throughput.
4. Many paths/notes describe the old layout. Git already had extensive modifications, deletions and untracked moved directories before this work. Do not reset or commit all changes indiscriminately.
5. Physical sensor fusion, tracking and vehicle control are not implemented in the reviewed live path. Calibration/time-sync/tracking acceptance limits remain to be approved after inventory.

## Files from this documentation task
New: `AGENTS.md`, `PROJECT_PLAN.md`, `PROJECT_STATE.md`, `PROJECT_LOG.md`.
Existing `CLAUDE.md`: append a discovery bridge to these files without deleting its historical content. The new approved baseline supersedes conflicting historical rules, including automatic agent delegation.

## Active jobs and authority
No training, evaluation, firmware flashing, port opening or hardware actuation was started by this documentation task. Other running jobs have not been inspected at this checkpoint; verify before any launch. No blanket approval for training, test use, hardware execution, deletion, uploads, spending or manufacturing is recorded here.

## Next action
At the next implementation session, verify this checkpoint and inspect the actual project/hardware inputs. Prepare a reviewable immediate CAD/DevKit/vision-integration work breakdown using the approved scope. Obtain the exact DevKit variant before board-specific wiring or flashing. Keep CAD assumptions visible; do not wait for absent vehicle measurements to produce the approved preliminary design. Propose calibration, synchronization and tracking limits after the hardware inventory; obtain approval before implementing/evaluating those limits.

## Checkpoint fields to maintain
For each meaningful update record: current task/gate; completed evidence; incomplete work; touched files/Git changes; running job identifiers and inspection method; approvals and their scope; blockers/pending decisions; next concrete approved action. Append material decisions to PROJECT_LOG before replacing the current summary.

## Update — 2026-11-20 16:56 (Africa/Cairo), writer: Claude
- Owner exception: routine work is delegated to the `routine-worker` subagent (Haiku); everything else in AGENTS/PLAN unchanged. See PROJECT_LOG.
- Approved but not started: YOLOv8n and YOLOv8s training on the CARD place split (same recipe as `card_C_11n_tgt_s0`), validation-only comparison for the supervisor's "compare YOLO11n with 2 models" task; launched only by Ahmed from `bat/`.
- Supervisor 16/11 reading tasks done outside the repo (claude.ai doc); add a copy to the weekly supervisor package.
- Next action unchanged: S0 verification, then the immediate CAD / DevKit firmware / vision-integration work breakdown. DevKit exact variant still needed from Ahmed.

## Update — 2026-11-20 18:20 (Africa/Cairo), writer: Claude — Stage 55 verification
- BLOCKER (verified 18:13–18:14): Stage 55 training is NOT running. No `yolo.exe`/`python.exe` process, GPU utilization 0 % / 64 MiB used (`nvidia-smi`), no `runs/card_coco_*` files and no `runs/detect/card_coco_*` folders. The only cmd.exe processes are MCP helper launchers, not the bat window. Either the bat was not launched yet or it closed before writing anything.
- Consequence: tasks 1 (ETA), 3 (results) and 4 (latency, allowed only after the bat shows DONE) are blocked. Claude does not launch training (owner rule). Next action for Ahmed: double-click `bat\run_card_F_fair_compare_visible.bat` and keep the window open.
- Independent tasks continue: CPU tests, cleanup proposal.

## Update — 2026-11-20 18:20 (Africa/Cairo), writer: Claude
- Stage 55 bat ready: `bat/run_card_F_fair_compare_visible.bat` (time-reduced recipe 640 px / 15 epochs, identical for v8n, 11n, v8s; STATUS Stage 55 + amendment). NOT launched yet at 18:20 (no run files). Launch = Ahmed.
- S1 preliminary CAD (v2) in `hardware/cad/`: assembly STEP `hardware/cad/out/gp36_pod_preliminary_assembly.step` with printed parts and the component-sheet parts; interference check clean; notes `hardware/cad/POD_CAD_NOTES.md`. Car and parts not measured -> not for manufacture.
- S1 DevKit firmware source + laptop link + tests in `hardware/` (DEVKIT_SETUP.md). Not compiled on target, not flashed. Owner: DevKit work continues 21 Nov.
- Claude Code prompt for this evening's tasks given to Ahmed in chat (monitor Stage 55, CPU tests, results, latency benchmark after training, cleanup proposal).

## Update — 2026-11-20 18:25 (Africa/Cairo), writer: Claude
- Stage 55 blocker above RESOLVED: Ahmed launched the bat; `runs/card_coco_v8n_s0_time.txt` shows `START card_coco_v8n_s0` at 18:16:25; `yolo.exe` (PID 10396) running; train log scanning the card_add labels (12,091 train entries). Monitoring read-only.
- CPU tests done (task 2): `review/stage56_checks/tests_2026-11-20.txt`. `tests/test_perception.py` 27 tests OK (unittest; pytest is not installed in venv). `hardware/tests/test_hub_link.py` 9 tests, 1 FAILURE: `test_imu_and_clock_sync` offset error 274877906824 us vs limit 2000 (simulator over 127.0.0.1, no COM port). The value is ~2^38 (274877906944) minus 120, which suggests an integer width/wrap mismatch between the simulator clock and the laptop sync code. Not fixed this session (out of task scope); pending owner decision. Simulator-only; says nothing about hardware.

## Update — 2026-11-20 18:30 (Africa/Cairo), writer: Claude — Stage 55 ETA (task 1)
- MEASURED: `runs/detect/card_coco_v8n_s0/results.csv` epoch 1, `time` = 432.889 s (Ultralytics cumulative training time, includes the per-epoch val on the card_add val split); epoch-1 val mAP50 0.48271. Run START 18:16:25 (`runs/card_coco_v8n_s0_time.txt`). Epoch 2 progress bar: 1,512 iterations at ~4.3–5.0 it/s (`runs/card_coco_v8n_s0_train.log`).
- ESTIMATE (not measured; assumes every epoch ~433 s): v8n 15 epochs ≈ 108 min → ends ≈ 20:10–20:20 incl. final val and CARDVAL. YOLO11n assumed similar → ≈ 22:20. YOLOv8s assumed ~2× n-model time (unmeasured) → ≈ 02:00–02:30 on 21 Nov. Total ≈ 8 h, about twice the 4 h amendment estimate. ETA will be re-read from the 11n/v8s results.csv when they start.
- Latency script prepared (not run): `tools/bench_latency_val.py` (CombinedDetector + FSM, config_card_candidate_laptop.yaml, 300 seeded val images + 10 warm-up; refuses test paths, refuses while yolo.exe runs, never overwrites). Existing older tool `tools/latency_bench.py` (source of 35.8 ms, `runs/latency_2026-11-01.json`) uses NamespacedDetector and the first 300 sorted images, so a new script was written; old tool untouched.

## Session checkpoint — 2026-11-20 23:10 (Africa/Cairo), writer: Claude (end of session)
Current task/gate: Stage 55 supervisor comparison (validation only) + Stage 56 software checks. No training, test-set, hardware, deletion or git action by Claude.

Done (evidence):
1. Stage 55 monitored read-only; all three runs DONE, none failed (`runs/card_coco_{v8n,11n,v8s}_s0_train.done`, `_time.txt`). CARDVAL mAP50 v8n 0.649 / 11n 0.683 / v8s 0.691 (`runs/card_coco_*_s0_CARDVAL.txt`). Write-up `review/stage55/RESULTS.md` + `review/stage55/stage55_results_CARDVAL.csv`; STATUS "Stage 55 — RESULTS" appended. Reading rule: 11n vs v8s no clear difference; both clearly above v8n. Not comparable with `card_C_11n_tgt_s0` (960/35). My 18:30 ETA (~8 h) was wrong; actual ≈ 4 h 37 min.
2. CPU tests: `review/stage56_checks/tests_2026-11-20.txt` — test_perception 27 OK; test_hub_link 8/9, `test_imu_and_clock_sync` FAILS (offset error 274877906824 µs ≈ 2^38, simulator only).
3. Latency (one authorized GPU run, visible window, after Stage 55 DONE, < 1 min): `review/stage56_checks/latency_2026-11-20.md` (+ .json, .frames.csv). Total p50 37.12 / p95 48.96 / max 66.22 ms, 22.34 FPS sequential, CARD val, laptop RTX 5050. Not A2/A3 evidence. New script `tools/bench_latency_val.py`; `tools/latency_bench.py` unchanged; no config/FSM change.
4. Cleanup PROPOSAL only: `review/cleanup_proposal_2026-11-20.md` (items C1–C11; largest C1 = 38.5 GB `.npy` caches, regenerable, delete only with approval). Nothing deleted or moved.
5. Supervisor package: `deliverables/supervisor/2026-11-22/` (10 copied files, sha256 verified, + README.md listing what each shows and what is NOT verified). Progress report NOT written (Claude chat writes it).
6. Owner decision recorded: usage-saver skill always active (CLAUDE.md + PROJECT_LOG).

Touched files (not committed): PROJECT_STATE.md, PROJECT_LOG.md, CLAUDE.md, review/clean_r2/STATUS_for_claude.md (appends only); new: tools/bench_latency_val.py, review/stage55/*, review/stage56_checks/*, review/cleanup_proposal_2026-11-20.md, deliverables/supervisor/2026-11-22/*.
Active jobs: none (no yolo.exe; the "GP36 latency" cmd window stays open for Ahmed to read, can be closed).

Blocked / pending owner decisions:
- Cleanup items C1–C11 need Ahmed's per-item approval.
- `test_imu_and_clock_sync` failure: investigate/fix needs a go-ahead (likely integer width/wrap between `hardware/laptop/hub_sim.py` clock and the sync code — hypothesis, not checked). pytest not installed in venv (unittest used).
- Whether any Stage 55 result changes the hazard-model plan: separate owner decision (none taken).
- DevKit exact variant still unconfirmed (photo needed) before wiring/flashing.

Next action: Ahmed reviews `review/stage55/RESULTS.md` and the package README; Claude chat writes the progress report; DevKit firmware work (21 Nov) per PROJECT_LOG 18:09.

## Update — 2026-11-21 (Africa/Cairo), writer: Claude
Done:
- `test_imu_and_clock_sync` root-caused and fixed in the TEST only (`hardware/tests/test_hub_link.py:101-104`): the sim's 32-bit micros() wrap vs unwrapped Windows perf_counter uptime (64 wraps; true error 120 us). Not a struct/numpy issue; no change to `hardware/laptop/*.py`, firmware or packet format. test_hub_link 9/9, test_perception 27/27: `review/stage56_checks/tests_2026-11-21_clocksync_fix.txt`. Details STATUS "Stage 56b".
- Supervisor package `deliverables/supervisor/2026-11-22/`: v2 CAD moved (not deleted) to `_superseded_cad_v2/`; `cad_v4/` (13 files) and `wiring/` (2 files) copied, sha256 all match (spot-checked); README updated (STEP path 172,296,846 bytes not copied).
- New Stage 58/59 bats, tools, `hardware/cad_v4/`, `hardware/wiring/` read and recorded (STATUS Stage 56b, PROJECT_LOG).
Pending / blocked:
- Stage 58/59 results: waiting for Ahmed to run `bat/run_eval_H_error_analysis_visible.bat` and `bat/run_demo_G_latency_webcam_visible.bat` (no outputs at check time). Then Claude writes `review/stage58_59/RESULTS.md` read-only from `runs/error_analysis/tgt_s0_val*`, `runs/erran_tgt_s0_CARDVAL_plots.txt`, `runs/stream/latency_valclip_*`, `runs/stream/webcam_demo_*`.
- Latent issue, not fixed: `ClockSync.esp_to_laptop_us` uses a raw (not unwrapped) ESP time; unused today; needs a go-ahead before fusion uses it.
- Cleanup C1–C11 approvals; DevKit exact variant photo.
Git: nothing committed. Touched today: hardware/tests/test_hub_link.py, deliverables/supervisor/2026-11-22/*, review/stage56_checks/tests_2026-11-21_clocksync_fix.txt, STATUS/LOG/STATE (append).

## Update — 2026-11-21 06:30 (Africa/Cairo), writer: Claude — overnight run in progress
- Stage 59 DONE (06:15:19–06:19:23): `review/stage59/RESULTS.md`, STATUS "Stage 59 — RESULTS".
- Stage 55b seed-1 RUNNING: `bat/run_card_F2_fair_compare_seed1_visible.bat` launched 06:20:23 in a visible window (diff in STATUS "Stage 55b"). Inspect: `runs/card_coco_{v8n,11n,v8s}_s1_time.txt`, `_train.log`, `.done/.failed`, `runs/detect/card_coco_*_s1/results.csv`. Do NOT relaunch or stop it. Expected ≈ 4.5 h (estimate from the seed-0 total of 4 h 37 min).
- Next: when all three s1 runs end, write `review/stage55/RESULTS_seed1.md`, then `review/MORNING_2026-11-21.md`, then final STATE/LOG/STATUS.
- Stage 58 webcam bat NOT run (owner: needs Ahmed at the webcam).

## Update — 2026-11-21 09:10 (Claude) — overnight run COMPLETE
- GPU idle; no job running. Stage 59 and Stage 55b seed 1 done (see `review/MORNING_2026-11-21.md`).
- Open for Ahmed: Stage 58 webcam bat; cleanup C1–C11 decision; `esp_to_laptop_us` latent issue; DevKit variant photo; whether to add the 2-seed Stage 55 result to the supervisor package (currently seed 0 only).

## Session checkpoint — 2026-11-21 22:50 (Africa/Cairo), writer: Claude (end of session, before meeting 22/11)
- **ESP32 first hardware loop RUN 21/11** (Ahmed flashed his own NodeMCU ESP-32S with `hardware/firmware/esp32_link_demo/`, LED only, no motors): webcam → hazard+COCO → PerceptionFSM (unchanged) → UDP over phone hotspot (2.4 GHz WPA2; laptop hotspot WPA2/WPA3 was refused) → ESP32 LED. Runs `runs/demo_esp/esp_link_20261121-204656` and `-204912`: 29 state changes, decision→ESP-confirmed p50 35.6 / p95 65.6 / max 76.8 ms; detector+FSM p50 43.7 / 57.4 ms; 2 LINK_LOST fail-safe STOPs on Wi-Fi drops; WARNING never reached. Launcher `bat/run_esp_I_link_demo_visible.bat` (Stage 60). Sketch learns laptop IP from incoming commands. `secrets.h` holds Wi-Fi credentials (never copy/upload).
- **Hardware status:** none of the requested components has arrived; own ESP32 is temporary until the DevKit V1 arrives. Do not redesign CAD/perfboard for it.
- **Cleanup done (Ahmed request):** C1 image .npy caches, C2 last.pt (best.pt kept), C9, C10, loopback tests. Lists: `review/cleanup_2026-11-21/`. alldata_v1 ONNX prediction .npy KEPT (evidence). C3–C8, C11 untouched.
- **Meeting 22/11 package:** `UPLOAD_DRIVE_2026-11-22/` (Progress Review PDF with 6 figures, CAD drawings + CATIA views, wiring, reading PDF + 2 papers). Error-analysis section was removed from the printed review at Ahmed's request (results stay in `review/stage59/`).
- **New folders:** `PROJECT_FILES/` (all original reports, 20 paper PDFs, CAD/wiring + circuit PDF, planning docs in Word, Gantt v1 xlsx, `Logbooks_W3-W8` in the form layout + original photos, key code, `00_Week_Explanation_16-22Nov_AR`), `STUDY_2026-11-22/` (Arabic CAD guide + meeting notes, knowledge book PDFs).
- **Open:** meeting 22/11 outcome and new tasks; 5 missing papers (03, 14, 15 + extras); Decision Matrix original xlsx not on laptop; Stage 58 webcam latency bat still not run; `esp_to_laptop_us` latent issue; WIRING.md line "Only the DevKit has arrived" is out of date (correct: nothing arrived).

## Session checkpoint — 2026-11-22 overnight (Africa/Cairo), writer: Claude Code (Week 9 [CC] items)
Task: the 8 [CC] items of `review/plan_W9/PLAN_W9_DRAFT.md` per `review/plan_W9/CLAUDE_CODE_NIGHT_PROMPT.md`. No GPU job, training, test set, TEST_LEDGER change, hardware/COM, delete, upload or git commit. FSM, approved model, thresholds and datasets unchanged. PLAN_W9 01:40 update (FEA/SolidWorks, speed/mass limits) read; it did not change tonight's list.
Done (evidence; summary `review/MORNING_2026-11-22.md`):
1. P1.1 FP town = Avetrana (val only, CPU inference): `review/stage61/P1_1_FP_TOWN_AUDIT.md`, `review/stage61/audit/` (50-image sample for Ahmed).
2. P2.2 `esp_to_laptop_us` fixed in `hardware/laptop/hub_link.py` (no protocol change) + test: `review/stage61/ESP_US_NOTE.md`.
3. P3.1 LINK_LOST log analysis + `hardware/tests/test_fault_injection.py` (simulation): `review/stage61/FAULT_INJECTION.md`.
4. P4.1 `perception/tracking.py` IoUTracker (ByteTrack needs `lap`, not installed): `review/stage61/TRACKING.md`.
5. P5.1 `perception/imu_surface.py` (synthetic only, not A6 evidence): `review/stage61/IMU_PIPELINE.md`.
6. P6.1 `tools/camera_calibrate.py` + synthetic test: `review/stage61/CALIBRATION.md`.
7. P7.2 `hardware/wiring/WIRING_v2_2026-11-22.md` (corrected copy + power budget; original unchanged).
8. P8.3 `review/stage61/INVENTORY_AND_CLEANUP_PROPOSAL_2026-11-22.md` (proposal only).
Tests: `review/stage61/tests_2026-11-22.txt` — tests/ 205 OK (2 skipped), hardware/tests 18 OK, new 13 OK.
Touched (not committed): hardware/laptop/hub_link.py, hardware/tests/test_hub_link.py; new: perception/tracking.py, perception/imu_surface.py, tests/test_{tracking,imu_surface,camera_calibrate}.py, hardware/tests/test_fault_injection.py, tools/stage61_*.py, tools/camera_calibrate.py, hardware/wiring/WIRING_v2_2026-11-22.md, review/stage61/*, review/MORNING_2026-11-22.md; PROJECT_LOG/STATE appends.
Active jobs: none (CPU scripts finished; no yolo.exe).
Pending owner decisions: (a) stream-loss STOP is > 1 s with stale_timeout_s 1.0 (threshold change?); (b) frozen capture loop keeps DRIVE — command-lease fix in hub_link.py?; (c) bat D/E retrain risk after last.pt cleanup — move to bat/old (N1)?; (d) install `lap` for ByteTrack?; (e) 50-image Avetrana check; (f) other cleanup items N2–N6, C3–C8, C11.
Stale handoff text: the 21/11 mention of `review/stage58_59/RESULTS.md` — Stage 59 results are in `review/stage59/RESULTS.md`; Stage 58 webcam bat still not run.
Next action: Ahmed reads `review/MORNING_2026-11-22.md` and answers (a)–(f); meeting 22/11 outcome to be added to PLAN_W9.
- Update 2026-11-22: pending decision (c) DONE — bat D and E moved to bat/old/ (Ahmed approved; PROJECT_LOG). Remaining: (a), (b), (d), (e), (f).

## Session checkpoint - 2026-11-22 02:20 (Africa/Cairo), writer: Claude chat
- Week 9 plan draft: review/plan_W9/PLAN_W9_DRAFT.md (approved as meeting plan only). Claude Code overnight run finished (review/MORNING_2026-11-22.md). Lease + stale 0.5 candidate implemented and tested in simulation (PROJECT_LOG 02:20). FEA tool: SolidWorks static (outline O3).
- Next: meeting 22/11 outcome and new tasks -> update plan, logbook W9, weekly package. Open for Ahmed: stale05 decision, 50 Avetrana images, N2-N6, SolidWorks Student licence (solidworks.com/support/community-download).

## Update - 2026-11-23 02:40 (Claude chat)
- Logbook 22/11 (W10) recorded and tower height analysis drafted in review/plan_W10/. Next: measurements of both cars (Eng. Mostafa, Dr. Hossam); freeze tower/plate heights; final CAD with drawings; then SolidWorks Simulation. Open for Ahmed: stale05 decision, 50 Avetrana images, N2-N6, SolidWorks Student registration.

## Session checkpoint - 2026-11-23 overnight (Africa/Cairo), writer: Claude Code (Stage 62)
- Gate: CAD v5 BLOCKED (CadQuery absent). A1 OPEN (CARDVAL pothole 0.750, speed_bump 0.726).
- Evidence: review/stage62/MORNING_CAD_2026-11-23.md, review/stage62/MORNING_MODEL_2026-11-23.md, hardware/cad_v5/POD_V5_NOTES.md.
- Active jobs: none started. Launchers E4 and E1 are prepared and dry-run only.
- Pending Ahmed: (1) isolated CadQuery 2.8 environment; (2) v5 guide layout; (3) run E4; (4) run E1; (5) build E2 hazard-free data and val set; (6) Roboflow key or manual Vilnius export; (7) earlier open items: stale05, 50 Avetrana images, N2-N6.
- Git: nothing committed. New files only, plus appends to PROJECT_LOG, PROJECT_STATE and the hand-calc file.
- Next action: Ahmed approves CadQuery setup and E4.

## Update - 2026-11-23 (Claude Code) - CAD v5 built in software
- Supersedes the "CAD v5 BLOCKED" line above. Implemented and software-tested: hardware/cad_v5/POD_V5_NOTES.md, out/v5_report.json, review/stage62/MORNING_CAD_2026-11-23.md. Not printed, measured or approved for manufacture.
- CadQuery environment: %USERPROFILE%\.venvs\gp36_cad28. Active jobs: none.
- Pending Ahmed: accept 5 mm neck and X-slot layout; E4; E1; E2 data; Roboflow key or manual export; earlier items (stale05, 50 Avetrana images, N2-N6).
- Next action: Ahmed reviews the guide layout, then a short rail/groove test print if he approves.

## Update - 2026-11-23 (Claude Code) - v5 layout accepted
- Ahmed accepted the 5 mm neck and X-slot layout (preliminary; no print or manufacturing approval). Pending: test-print go-ahead; car measurements via Eng. Mostafa; E4; E1; E2 data; Roboflow key or manual export; stale05; 50 Avetrana images; N2-N6.
- Next action: Ahmed decides on the short rail/groove test print and on running E4.

## Update - 2026-11-23 (Claude Code) - single-YOLO queue ready
- E4 cancelled by Ahmed. Ready, not started: bat/run_stage62_yolo_E1_E2_queue_visible.bat (E1 scale 0.9, then E2 hazard-free crops; val only). Active jobs: none.
- Next action: Ahmed double-clicks that bat. After it ends, read runs/card_C_11n_tgt_scale09_s0_CARDVAL.txt and runs/card_C_11n_tgt_bg_s0_CARDVAL.txt against the STATUS accept rules.

## Update - 2026-11-23 04:12 (Claude Code) - training RUNNING, do not relaunch
- Launched by Claude at 04:03:08 on Ahmed's chat instruction, visible cmd window: bat/run_stage62_yolo_E1_E2_queue_visible.bat. Order: card_C_11n_tgt_scale09_s0 (E1), then card_C_11n_tgt_bg_s0 (E2).
- Verified 04:11: one yolo.exe, epoch 1 in runs/detect/card_C_11n_tgt_scale09_s0/results.csv (371.1 s, val mAP50 0.706), args scale 0.9, imgsz 960, seed 0.
- cache=disk used about 52 GB (free disk 121.9 -> 69.6 GB); regenerable .npy files beside the images under data/. Nothing deleted.
- Inspect: runs/<name>_time.txt, _train.log, .done/.failed, runs/detect/<name>/results.csv, runs/<name>_CARDVAL.txt. Next: compare with the STATUS accept rules.

## Update - 2026-11-23 08:45 (Claude Code) - E1/E2 done, training NOT running
- Supersedes the 04:12 "training RUNNING" note. Active jobs: none. Both runs failed their accept rules; baseline card_C_11n_tgt_s0 stays (val pothole 0.750, speed_bump 0.726). A1 open. Test sets not used.
- Evidence: review/stage62/RESULTS_E1_E2_2026-11-23.md
- Blocker: new independent data. Vilnius needs a Roboflow key or manual export, then label QA and leak check.
- Next action: Ahmed provides the Vilnius export or key. Further training needs new approval.

## Update - 2026-11-23 (Claude Code) - Vilnius blocked by download cap
- Active jobs: none. Vilnius v4 archive is 5,272,170,168 bytes and does not fit the approved 5 GB incoming cap (931,617,365 bytes already used). Nothing was downloaded.
- Next action: Ahmed decides whether to raise the cap for this dataset. Label QA and leak check wait for the data.

## Update - 2026-11-23 (Claude Code) - Vilnius QA done, not usable as exported
- Active jobs: none. Vilnius export has leaks to protected sets; filtered list in review/stage62/vilnius_qa/filter_manifest.csv (3,374 kept, only 77 pothole boxes). Roboflow valid/test splits must not be used for evaluation. Evidence: review/stage62/VILNIUS_QA_2026-11-23.md
- Next action: Ahmed decides whether to run a review of the kept speedbump images against a written rule. No training approved.

## Update - 2026-11-23 (Claude Code) - waiting for bump review
- Running: local review page server only (.claude/launch.json, bump-review, 127.0.0.1:8765). No training. 0 of 840 boxes decided.
- Next action: Ahmed finishes review. Then build data/incoming_2026-11-23/vilnius_clean_958x960 with tools/stage62_build_vilnius_clean.py. Any training needs its accept rule in STATUS and Ahmed's explicit go-ahead.

## Update - 2026-11-23 (Claude Code) - Vilnius path closed for now
- Supersedes "waiting for bump review". Active jobs: none; review server stopped. Clean candidate has only 21 images (AI-reviewed, unverified), so no training was proposed. Baseline card_C_11n_tgt_s0 stays. A1 open. Test sets not used.
- Next action: Ahmed chooses own data collection (recommended) or a new open-data search with a new size approval.

## Update - 2026-11-23 (Claude Code) - open data shortlist ready
- Active jobs: none. Candidates: Speed Bump Detection v15 and HRP4K (review/stage62/DATA_CANDIDATES_ROUND2_2026-11-23.md). Not downloaded, not leak-checked, not approved for training.
- Next action: Ahmed decides on an added 18 GB download allowance for these two datasets.

## Update - 2026-11-23 (Claude Code) - round 2 QA done
- Active jobs: none. Speed Bump v15 = existing sb15, not in current CARD training data. HRP4K incomplete, on hold. Neither approved for training. Baseline card_C_11n_tgt_s0 stays. A1 open. Test sets not used. Evidence: review/stage62/ROUND2_QA_2026-11-23.md
- Next action: Ahmed decides whether to build data/incoming_2026-11-23/sb15_clean_958x960/ (new folder, no training).

## Update - 2026-11-26 20:57 (Claude Code) - T1/T2 training RUNNING, do not relaunch
- Queue bat/run_stage66_T1_T2_queue_visible.bat started by Claude Code (visible window, approved one-time exception). Runs: card_C_11n_tgt_sb15_s0 (T1) then card_C_11n_tgt_hrp_s0 (T2). Inspect: runs/stage66_queue_log.txt, runs/<name>_time.txt, runs/<name>_train.log, runs/<name>_CARDVAL.txt, runs/stage66_T1_decision.json. Re-running the bat is safe (done runs skip, stopped run resumes). VAL only.
- Other lanes in progress this session: CAD v5.1 (hardware/cad_v5_1), MATLAB control (matlab/control_v1), IMU public data.

## Update - 2026-11-26 21:03 (Claude Code) - CAD v5.1 lane done (software only)
- Evidence: review/stage62/MORNING_CAD_V5_1.md. Pending Ahmed: connector 12-pin/+3V3 decision, B2 hinge, apply C3 diff (not applied), C4 radio stop. T1 training still RUNNING (see previous update). Next lane: MATLAB control (matlab/control_v1, review/stage64).

## Update - 2026-11-26 21:32 (Claude Code) - MATLAB control lane done
- Evidence: review/stage64/MORNING_CONTROL.md. Pending Ahmed: accept v_safe/v_warn proposal; firmware short-brake + speed_pi integration (needs approval); MAX_PWM/motors vs R10. T1 still running. Next lane: IMU public data (review/stage63).

## Update - 2026-11-26 22:57 (Claude Code) - IMU public-data lane done
- Evidence: review/stage63/MORNING_IMU.md. Next: lane 4 (T1/T2) is already running; write RESULTS_T1_T2 after the queue ends.

## Update - 2026-11-26 23:26 (Claude Code) - T1 done (not accepted), T2 RUNNING - do not relaunch
- T2 card_C_11n_tgt_hrp_s0 running in the visible queue window; expected end ~02:30-03:00. Inspect runs/stage66_queue_log.txt, runs/card_C_11n_tgt_hrp_s0_train.log. After it ends: write review/stage62/RESULTS_T1_T2_2026-11-26.md, STATUS T2 entry, morning summary.

## 2026-11-27 02:12 - T1/T2 done (val only)
- T1 card_C_11n_tgt_sb15_s0 NOT ACCEPTED (bump 0.714, pothole 0.737); T2 card_C_11n_tgt_hrp_s0 NOT ACCEPTED (pothole 0.745 < 0.770; bump 0.748). Baseline card_C_11n_tgt_s0 unchanged; A1 open. Report: review/stage62/RESULTS_T1_T2_2026-11-26.md. GPU free; no job running.

## 2026-11-28 - Firmware brake + speed PI done (source only)
- hub firmware source: short brake on every stop reason + closed-loop SPEED command; host/sim tests pass; NOT flashed, NOT verified on hardware. Report review/stage67/FIRMWARE_BRAKE_PI.md. Open: host C++ run (needs compiler, OK), Adafruit display libs for a real build (download, OK), hardware brake/encoder checks after system ID.

## 2026-11-28 - valfix1 blocked
- Avetrana relabel stopped at self-consistency 87.2 % (< 90 %). CARD v4 val stays the only val. Next needs Ahmed choice of backup (higher-res review / full consensus pass / human check of borderline / definition v2; bump crossings rule). Report review/stage65/VALFIX1_REPORT.md

## 2026-11-28 - valfix1 still blocked
- Higher-res AI review re-check 80.7 % (< 90 %). Needs Ahmed choice: human check of borderline set (recommended) / AI-consensus with ignore regions / definition v2 / drop valfix1. CARD v4 val stays the reference.

## 2026-11-28 - valfix1 waiting for Ahmed human review (1,144 items, bat/open_valfix1_human_review.bat)

## 2026-11-28 - CAD v5.2 done (software only)
- hardware/cad_v5_2/ (D1-D6 fixed, all checks pass). Pending Ahmed: bridge-turn approach for tubes across X, rear panel layout (components moved up), U-bolt type to buy, FEA + test print go-ahead. Evidence review/stage62/MORNING_CAD_V5_2.md.

## 2026-11-28 - CAD v5.3 done (software only)
- hardware/cad_v5_3/ is the current pod model; all checks pass. Pending Ahmed/car: HC-SR04 pitch setting by test (+9 default), FEA, test print, CATIA screenshots. Evidence review/stage62/MORNING_CAD_V5_3.md.

## Update 2026-12-03 (Claude chat) - supervisor meeting Thursday 2026-12-03
- Meeting package ready locally: `MEETING_2026-12-03/` (start with `00_START_HERE.pdf`). Not uploaded.
- FEA (SIMULATED): tower with cap 0.584 MPa FOS 55 (LC2); plate 1.523 MPa FOS 21 (LC3); mesh check tower default -> 4 mm +3.3 %. Report `hardware/fea_v1/FEA_Review_v2_2026-12-03.pdf`.
- CAD v5.3 report: `UPLOAD_DRIVE_2026-11-29/2_CAD_pod_v5_3/CAD_v5_3_Explained.pdf`. Progress review: `UPLOAD_DRIVE_2026-11-29/1_Progress_Review_2026-12-03.pdf`.
- Open: CATIA v5.3 screenshots, tower mesh 2 / 1.5 mm + plate mesh, guides/bridge FEA (contact), test print (needs approval), supervisor decisions listed in 00_START_HERE.pdf section 3.
- Next action: after the meeting, log the supervisor's answers in PROJECT_LOG.md.

## Session checkpoint - 2026-12-17 18:05 (Africa/Cairo), writer: Claude chat
- Task / gate: HARDWARE WEEK. Supervisor (15/12) gave one week to finish all the hardware; next meeting about 22/12.
- Bench TESTED (13-14/12, USB power only): DevKit off-board, every pin by M/F jumper to rows 1-15 (3V3 side column a, VIN side column j), rails 3V3 (next to a) and 5V (next to j), rows 1-29 only. OLED 0x3C works (test01). Left + right HC-SR04 with 1k+4.7k / 10k echo dividers read independently (test02, still flashed). Distances NOT checked with a tape measure. Reference: hardware/bench_tests/as_built_2026-12-14/WIRING_AS_BUILT_2026-12-14.md + photos P0a, P0b, P1-P9.
- Not wired yet: MPU6050 x2 (headers not soldered), L298N + motors, TF-Luna, encoders, battery path (18650 x2, BMS 3A, fuse 3A, switch), camera.
- CAD v5.4 (software only): hardware/cad_v5_4 + PRINT_2026-12-11_v5_4 (self-tap 2.7 mm, switch 17.2x11.2 ASSUMED). Nothing printed. STLs given to the university print form 17/12 (Ahmed).
- Simulation (SIMULATED/CALCULATED): transfer function and block explanation in the meeting Claude Doc; Claude Code already produced matlab/control_v2_blocks/results + screens (not reviewed in this session). gp36_transfer_function.m not run.
- Missing parts: 10x M3x8, 4x M3x30, 4x M6+nuts, M2 x8, 2S charger, 3 screw terminals, 22 AWG, filament.
- Approvals still needed each time: flash, powering motors / battery, money, uploads.
- Next action: step 1 of the week plan in Project doc claude/33-HANDOFF-2026-12-17.md (tape-measure check of both HC-SR04).

## Session checkpoint - 2026-12-17 19:22 (Africa/Cairo), writer: Claude chat
- Bench TESTED (qualitative, USB power, test03_all_sensors flashed by Ahmed): OLED, both HC-SR04, both encoders (D34 / D35), MPU6050 0x68. Wiring: as_built_2026-12-14 + as_built_2026-12-17/WIRING_ADDED_2026-12-17.md, photos Q1-Q13.
- Open: MPU6050 0x69 (first module has a solder bridge and VCC-GND beep; repair or buy one, 150 EGP on the invoice), tilt test and calibration, HC-SR04 tape check (postponed by Ahmed, limit not agreed), encoder 20 counts per turn.
- Rule from Ahmed (17/12): no multimeter checks on the bench unless there is a problem; battery path is the exception.
- Next action: battery path step 1 = measure the 4 cells, photos of BMS / LM2596 / holder. Then ESP32-CAM. Approval needed for each flash, battery power, money.

## Session checkpoint - 2026-12-17 19:52 (Africa/Cairo), writer: Claude chat
- Bench TESTED (qualitative, USB power, test03): OLED, 2 HC-SR04, 2 encoders, MPU6050 0x68 + 0x69 all together. Photos Q1-Q18, wiring WIRING_ADDED_2026-12-17.md.
- Open: calibration and shake test of the IMUs, HC-SR04 tape check (postponed), encoder disc count. One damaged MPU6050 is kept aside.
- Next action: battery path step 1 = measure the 4 cells; then BMS, fuse, switch, LM2596 set to 5.0 V. Then ESP32-CAM.

## Session checkpoint - 2026-12-17 21:56 (Africa/Cairo), writer: Claude chat
- Battery path, soldered by Ahmed (photos Q19-Q35): holder -> BMS (B+, B-, BM), P- -> LM2596 IN-, switch -> LM2596 IN+, DC jack red on the other switch pin (node N1), jack black still free. P+ to P- = 8.3 V MEASURED without load.
- BLOCKED: fuse and holder broken. Needed: 3 A glass fuse + matching holder between P+ and the switch pin N1.
- After that: switch ON, LM2596 output set to 5.0 V with nothing connected, then jack black -> P-, battery divider, 5 V rail with USB unplugged. Solder only with the cells out.
- Next action that needs no battery: ESP32-CAM on the MB board (needs Ahmed's OK to flash).

## Session checkpoint - 2026-12-17 22:22 (Africa/Cairo), writer: Claude chat
- ESP32-CAM: test04 flashed, live stream works on the laptop (qualitative). test05 (tuning + fps on the page) written, not flashed.
- Order from here: (1) test05 fps table, (2) stream into detect_stream.py with the current model, (3) hub firmware esp32_devkit_hub on the DevKit with the laptop link, (4) after the purchase (fuse + holder, 2S charger): LM2596 5.0 V, battery divider, breadboard and camera from the battery, (5) L298N + TF-Luna when the car / sensor come from the university.
- Open: HC-SR04 tape check, IMU calibration and shake test, encoder disc count, pod prints from the university.

## Checkpoint 2026-12-18 16:12 (Claude chat)
- Battery path DONE with spare F2AL 2 A fuse soldered in line (no holder). LM2596 set 5.000 V no load. DevKit + all bench sensors run from battery (photo R6). Evidence: hardware/bench_tests/as_built_2026-12-18/ R1-R6, PROJECT_LOG 18/12.
- Next: 5V rail under load, OLED close-up, then ESP32-CAM from battery (2x1000 uF), VBAT divider, DC jack black -> P-.
- Disk cleanup: read-only bat/disk_report_2026-12-18.bat written, waiting for Ahmed to run it. Nothing deleted.

## Checkpoint 2026-12-18 16:25 (Claude Code, desktop_app)
- GP36 Station desktop program done (phases 1-8), SIMULATION only: desktop_app/README.md, desktop_app/REPORT.md, desktop_app/PROGRESS.md. Exe: desktop_app/dist/GP36 Station/GP36 Station.exe; shortcuts: Ahmed runs desktop_app/Create shortcut.bat.
- Not done: anything on real hardware, GPU speed, 60 fps with six plots + live picture (measured 19.2 frames/s).
- Next (each needs Ahmed's OK): (1) ESP32-CAM on the Camera page + delay wizard, (2) sensor board COM port + tape check 20/50/100 cm (A4), (3) bench STOP check with the hub, wheels off the ground (A5).

## Checkpoint 2026-12-18 16:47 (Claude chat)
- ALL bench electronics now run from the 2S battery: DevKit + OLED + 2x HC-SR04 + 2x encoder + 2x MPU6050 + ESP32-CAM streaming (photos R6, R7, R11). 5V rail under load (before camera) 4.963 V.
- Open: fps table on battery (VGA q10/q20, HVGA q15, QVGA q15) + delay; 5V rail with camera streaming; DC jack black -> P-; VBAT divider; HC-SR04 tape check (A4 <= 6 cm); MPU calibration; buy fuse holder.

## Checkpoint 2026-12-18 19:47 (Claude Code, hub Wi-Fi)
- DevKit now runs esp32_devkit_hub (TEST_MODE 0), on the iPhone hotspot at 172.20.10.4, sends to laptop 172.20.10.3:5006. GP36 Station gets US L/R, encoders, RSSI over Wi-Fi; hub stays STOP, drive locked.
- Open: both MPU6050 MISSING in the hub firmware (fine in test03) - proposed fix in mpuInit (print WHO_AM_I, accept clone IDs) waits for Ahmed's OK to edit + flash again; US R often timeout; battery value meaningless until the VBAT divider is fitted; Sensors page to be checked by Ahmed in the GUI (System > hub IP 172.20.10.4 > Connect).

## Checkpoint 2026-12-18 20:56 (Claude chat)
- DevKit runs esp32_devkit_hub over Wi-Fi (172.20.10.4 -> laptop 172.20.10.3:5006); GP36 Station shows camera (camera.py chunked fix, exe rebuilt) + sensors. OLED 8 lines incl. battery V + percent.
- Battery reading: voltage sensor module (30k/7.5k) S -> VP, VBAT_DIVIDER 5.0, mean of 16 + filter, VBAT_CAL 1.118 (7.94 V meter vs 7.1 V raw) -> OLED 7.9 V 71 %% = meter.
- Open: left MPU 0x68 sometimes MISSING (cause unknown, read Serial 115200 at boot if it repeats); US R often -1; HC-SR04 tape table (A4); MPU calibration; DC jack black -> P-; fuse holder; fps numbers; disk report bat not run yet; desktop_app soak recording 1.5 GB delete proposal not approved.

## Checkpoint 2026-12-18 21:30 (Claude Code, GP36 Station update)
- GP36 Station (exe rebuilt 21:16) now shows battery V + approx % (warning colours only), hub STOP reasons in words, IMU L/R MISSING with time + events, and System > Connect "Connect camera + hub" (remembered addresses, first time 172.20.10.2 / 172.20.10.4). Tested in unit tests + --demo only (desktop_app/REPORT.md, section "Update 2026-12-18 evening").
- Next (Ahmed, bench): switch ON, hotspot, open GP36 Station, System > Connect camera + hub; check battery vs OLED and the IMU MISSING events if MPU 0x68 drops. Open: desktop_app/dist_before_2026-12-18b (355 MB) can be deleted with Ahmed's OK.

## Checkpoint 2026-12-18 22:03 (Claude Code, GP36 Station IMU plot fix)
- Hub IMU plots went empty after a hub restart / clock wrap while connected (hub_src took samples by hub time). Fixed in desktop_app (sample identity), test + live recheck with the real hub, exe rebuilt 22:00. PROJECT_LOG 22:03.
- Next (Ahmed): open the new exe, Connect camera + hub, Sensors > Hub (UDP): IMU plots should stay live, also after pressing EN on the DevKit (look for the event 'hub clock restarted' in System > Log).

## Checkpoint 2026-12-19 14:12 (Claude Code, GitHub upload)
- Done: all current work pushed to https://github.com/elsa7er77opp/Gp-36, branch audit-fixes-2026-10-30 (main there not updated). The repo is PUBLIC (Ahmed's choice). Details and file counts: PROJECT_LOG 2026-12-19 14:12.
- Not uploaded: secrets.h, venvs, data, weights, runs/, desktop_app dist/build/station_data, media archives, 6 STEP files > 50 MB.
- Open: ESP32-CAM fallback hotspot password is visible in test04/test05 sketches (public repo) - change it or move it to secrets.h if that matters. 472 locally deleted tracked files are still uncommitted (on purpose).
- Next action: none required for the upload; for a future push use the same remote and branch.
