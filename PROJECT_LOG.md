# GP36_AI — Append-Only Decision and Handoff Log

## 2026-11-20 — Owner-approved control-document baseline
Ahmed requested English standing rules and a general plan, then approved the scope and behavior now written in AGENTS.md and PROJECT_PLAN.md. Added PROJECT_STATE.md for durable cross-assistant resumption; this log preserves future decisions without overwriting history.

Approved decisions: full system scope; independent AP50 >=90% per hazard class; end-to-end p95 <=300 ms; >=5 FPS; absolute range error <=6 cm in an approved range; loss-stop <=1 s; IMU accuracy >=85%; tracking mandatory. Other measurement details, components and dates remain pending unless explicitly confirmed.

Routine work autonomous; important actions owner-controlled. Changing a failed method requires approval. Blocked required verification must be reported immediately. Stages advance automatically only after their gates pass. No acceptance criterion may be silently relaxed.

Immediate owner priorities: dual-model integration layers, preliminary adjustable pod CAD before Sunday 2026-11-22, and DevKit firmware/setup/parts preparation by that Sunday. Only ESP32 DevKit has arrived; camera/car/other sensors absent. Preliminary dimensions must be marked; fabrication waits for confirmed measurements and approval.

Owner requested calibration and temporal synchronization, training-time efficiency without compromising requirements, periodic project inventories with approved cleanup, weekly local supervisor packages for manual Drive upload, and persistent handoff between assistants. No scheduled automation or external upload was requested or created.

Control-file creation does not certify implementation, accuracy or hardware operation. Existing historical STATUS and test ledger remain authoritative evidence records for their respective past events and are not rewritten.

## 2026-11-20 16:56 (Africa/Cairo) — Owner decisions recorded by Claude
- Ahmed instructed: follow AGENTS.md, PROJECT_PLAN.md and PROJECT_STATE.md exactly as written, without modifying them. One explicit exception: routine, well-defined work continues to be delegated to the `routine-worker` subagent (`.claude/agents/routine-worker.md`, model Haiku). This overrides only the "automatic routine-worker delegation is superseded" line in the CLAUDE.md bridge. Decisions, approval-gated actions, test-set use, STATUS/ledger entries, hardware, training launches and supervisor-facing numbers stay with the main model; routine-worker numbers used in reports are spot-checked against their source files.
- Earlier owner decisions from the same Claude chat (19–20 Nov), recorded here for handoff:
  - Hardware: only the ESP32 DevKit has arrived (no ESP32-CAM). Exact variant still unconfirmed.
  - Training approval (given 2026-11-19 22:48): train YOLOv8n and YOLOv8s on the CARD place split with the same recipe as `card_C_11n_tgt_s0`, to answer the supervisor's 16/11 task "Compare the YOLO11n with 2 models". Scope: these two training runs only, launched by Ahmed from visible `.bat` files in `bat/`; validation-only comparison; no test-set use. Not yet prepared or launched.
  - Supervisor tasks from the 16/11/2026 signed logbook: start implementing the model on hardware; read about classification models; read 2 papers; compare YOLO11n with 2 models. The reading tasks are done as a claude.ai doc (Week 8 Reading – Classification Models and Two Papers), not yet saved in the repository.
  - Installed by Claude on 2026-11-20 at Ahmed's request: `.claude/agents/routine-worker.md` (new) and `CLAUDE.md` (new file at that time; Codex later appended the baseline bridge).

## 2026-11-20 17:12 (Africa/Cairo) — Owner decision: fair comparison (option B)
Ahmed approved expanding the 19 Nov training approval: train YOLOv8n, YOLO11n and YOLOv8s from COCO-pretrained weights on the CARD place split with the `card_C_11n_tgt_s0` recipe (only the start weights differ), validation only, launched by Ahmed from `bat/run_card_F_fair_compare_visible.bat`. Protocol and reading rule frozen in STATUS Stage 55 before any run. Does not change the approved hazard model. Hardware note: the ordered DevKit is "ESP32 DevKit V1, 30-pin, ESP32-WROOM-32, CP2102" (items sheet, 29 Oct); the delivered board's identity still needs Ahmed's photo before wiring or flashing.

## 2026-11-20 18:09 (Africa/Cairo) — Owner decisions
- Reduce the Stage 55 training time: all three runs use imgsz 640 and 15 epochs (identical settings), see STATUS Stage 55 amendment. Results compared among the three only.
- CAD: deliver as STEP, built from the components in the 29 Oct component sheet. DevKit firmware work continues tomorrow (21 Nov).

## 2026-11-20 18:20 (Africa/Cairo) — Session authorizations recorded by Claude (owner prompt; Ahmed away)
- Stage 55 is launched only by Ahmed from `bat\run_card_F_fair_compare_visible.bat`. Claude must NOT start, stop, resume or relaunch any training, and must not touch any test set.
- After the bat window shows DONE (all three runs finished or failed), Claude MAY run ONE inference-only latency benchmark on the GPU in a visible console (`start "GP36 latency" cmd /k ...`), max 15 minutes, never while training runs. Validation images only.
- Session tasks: read-only monitoring of Stage 55 + ETA; CPU-only tests; Stage 55 results write-up when done; latency benchmark after results; cleanup PROPOSAL only (no delete/move); state/log update; no git commit.
- Owner said not to ask him questions this session; blockers go to PROJECT_STATE.md.

## 2026-11-20 18:20 (Africa/Cairo) — Owner decision: usage-saver skill always active (recorded by Claude)
`.claude/skills/claude-usage-saver/` is always active for every task, like the other strict rules. It never weakens evidence, verification or approvals; AGENTS.md requirements win over usage saving. Appended to CLAUDE.md.
Same message added session tasks: build `deliverables/supervisor/2026-11-22/` (small files only, README with what is NOT verified; no progress report — Claude chat writes it) once Stage 55 RESULTS.md and the latency report exist; final PROJECT_STATE update.

## 2026-11-20 18:50 — Pod CAD v3 (Claude, claude.ai session)
- New folder `hardware/cad_v3/` (v2 in `hardware/cad/` left untouched). Main file: `out/gp36_pod_preliminary_assembly.step` (66 solids, re-imported OK).
- Added: sourced hole patterns (L298N, GY-521, HC-SR04), insert-based tilt joints, fasteners/standoffs/spacers, `BOM.csv`, 5-sheet drawings PDF, `checks.json`.
- Checks (software): interferences none; 8 printed parts valid single solids; fit assumed 220×220×250 bed; printed PLA ≤ 292.4 g at 100 % infill.
- Still preliminary: car not measured; OLED and LM2596 hole positions assumed. Report CAD image will come from CATIA (Ahmed, 21/11).

## 2026-11-20 19:25 — Pod CAD v4: real component models, pod only (Claude, claude.ai session)
- Ahmed: design the pod only, not the car, until the supervisor approves; the car comes later via Eng. Mostafa. Battery and LM393 encoders removed from the model.
- Ahmed: the components must be real models from the internet, not blocks. Downloaded from GitHub (sources/licences in `vendor_models/SOURCES.md`): HC-SR04, GY-521, OLED 0.96", LM2596. No reachable STEP for ESP32-CAM, DevKit, L298N or TF-Luna, so these were modelled in detail from datasheets (TF-Luna from Benewake datasheet A05 Fig. 1).
- New folder `hardware/cad_v4/` (v2 `hardware/cad/` and v3 `hardware/cad_v3/` left untouched). Main file: `out/gp36_pod_preliminary_assembly.step` (165 MB; reopened: 406 valid solids).
- Design changes forced by the models: HC-SR04 bracket holes 42.54 × 17.6 + crystal window + solder pocket; LM2596 holes 30.48 × 16.5 diagonal; OLED header on top + tower slot; DevKit +2.5 mm.
- Checks (software): interferences none at 10 mm³ and at 1 mm³; 8 printed parts valid, fit an assumed 220×220×250 bed; PLA ≤ 291.0 g. Report CAD image will come from CATIA (Ahmed, 21/11).

## 2026-11-20 23:10 (Africa/Cairo) — Session summary (Claude)
- Stage 55 finished (launched by Ahmed 18:16, last run ended 22:53); results recorded in STATUS and `review/stage55/RESULTS.md`. No recipe change, no test set.
- Authorized latency benchmark run once at 22:56:48 in visible window "GP36 latency" after the bat finished; < 1 min; `review/stage56_checks/latency_2026-11-20.md`.
- CPU tests saved; one simulator test failing (`test_imu_and_clock_sync`), not fixed.
- Cleanup proposal written, nothing deleted/moved. Supervisor package `deliverables/supervisor/2026-11-22/` created (copies + README). No git commit.

## 2026-11-21 04:55 — Stage 55 fair comparison finished (read-only check, Claude)
- All three runs done, no .failed. CARD val (2135 img), from runs/card_coco_*_CARDVAL.txt:
  YOLOv8n mAP50 0.649 (pothole 0.644, bump 0.653, mAP50-95 0.398, 3.7 ms);
  YOLO11n mAP50 0.683 (0.656, 0.710, 0.407, 5.3 ms);
  YOLOv8s mAP50 0.691 (0.677, 0.706, 0.437, 6.0 ms).
- Wall time train+val (time.txt): v8n 90 min, 11n 100 min, v8s 84 min. Test set not used.
- Written into the Progress Review doc (section 3 + status table): YOLO11n kept (v8s +0.8 = below the 2-point rule).

## 2026-11-21 (Africa/Cairo) — Owner tasks + clock-sync test fix (Claude)
- Owner prompt: investigate `test_imu_and_clock_sync`; fix only in `hardware/laptop/*.py` if the cause is there; if in the firmware-shared packet format, report and stop. Root cause was in the test's expected value (sim's 32-bit micros() wrap vs unwrapped Windows perf_counter uptime), not in laptop code or the packet format; fixed in `hardware/tests/test_hub_link.py` only, same 2000 us limit. Evidence and details: STATUS "Stage 56b"; tests 9/9 + 27/27 in `review/stage56_checks/tests_2026-11-21_clocksync_fix.txt`.
- Owner-approved move (not delete) of the v2 CAD files in `deliverables/supervisor/2026-11-22/` to `_superseded_cad_v2/`, plus copies of CAD v4 and wiring files; STEP not copied.
- Recorded the new Stage 58/59 bats, tools, `hardware/cad_v4/`, `hardware/wiring/` (Claude chat). Ahmed runs the bats; Claude reads outputs read-only afterwards.

## 2026-11-21 06:15 (Africa/Cairo) — Owner authorization for tonight (Ahmed asleep ~8 h), recorded by Claude
- Explicit approval for these GPU runs ONLY, each in a visible console window, one at a time: (a) `bat\run_eval_H_error_analysis_visible.bat` (Stage 59, CARD VAL only, inference only); (b) a seed-1 repeat of Stage 55 via a new `bat\run_card_F2_fair_compare_seed1_visible.bat`, an exact copy of `run_card_F_fair_compare_visible.bat` with only seed=1 and run names `card_coco_{v8n,11n,v8s}_s1` changed (training approved; same data, 640, 15 epochs, batch 8, VAL only); diff shown in STATUS before launch; launched only after (a) ends.
- NOT authorized: `bat\run_demo_G_latency_webcam_visible.bat` (needs Ahmed at the webcam), anything else on the GPU, test sets, hardware/COM ports, deletes, git commits.
- Failures: stop that step, record it, continue with the next independent step. Morning summary: `review/MORNING_2026-11-21.md`.

## 2026-11-21 09:10 — overnight runs finished (Claude)
- Stage 59 (06:15:19–06:19:23) and Stage 55b seed 1 (06:20:24–09:03:04) both completed, sequentially, visible windows, val only. Results: `review/stage59/RESULTS.md`, `review/stage55/RESULTS_seed1.md`; summary `review/MORNING_2026-11-21.md`.
- Finding: with 2 seeds the seed-0 claim "YOLO11n > YOLOv8n" does not hold; all three architectures are within 2 points mean mAP50. Stage 58 webcam not run (owner). No test set, hardware, deletes or commits.

## 2026-11-21 - ESP32 link demo prepared (not yet on hardware)
- New: hardware/firmware/esp32_link_demo/ (LED-only sketch, never touches motor pins; same UDP protocol as the hub), tools/demo_fsm_to_esp.py (webcam -> CombinedDetector -> PerceptionFSM unchanged -> HubLink), tools/test_demo_fsm_to_esp.py, bat/run_esp_I_link_demo_visible.bat (Stage 60).
- Checks: sketch g++ -fsyntax-only with stub headers OK; loopback test with an emulated ESP on 127.0.0.1 OK (6/6 state changes acknowledged, 0 bad packets). Loopback timings are not hardware results.
- Not done: compile for the board, flash, real run. Needs Ahmed (his upload = approval).

## 2026-11-21 20:44-20:50 - Stage 60 first hardware loop RUN (Ahmed present, he flashed the board)
- Setup: laptop webcam -> hazard+COCO YOLO -> PerceptionFSM (unchanged, config_card_candidate_laptop.yaml) -> Wi-Fi UDP -> own NodeMCU ESP-32S (esp32_link_demo, LED only, no motors). Network: phone hotspot 2.4 GHz WPA2 (laptop hotspot WPA2/WPA3 refused association).
- 3 runs x 90 s: runs/demo_esp/esp_link_20261121-204415, -204656, -204912. Run 1 = nobody in view (719 frames all SAFE); first ack 1428 ms = start-up (ESP learns laptop IP from first command), excluded.
- Runs 2+3 (Ahmed walking towards/away): 29 state changes, decision-to-ESP-acknowledged p50 35.6 ms, p95 65.6 ms, max 76.8 ms (STOP n=14 p50 36.2 ms). Detector+FSM p50 43.7 / 57.4 ms. Ping RTT p50 ~10 ms; 0 bad packets.
- Wi-Fi dropouts on the phone hotspot (largest status gap 2194 ms, run 3): ESP went to LINK_LOST STOP by itself twice (cmd_age >= 310 ms), i.e. the fail-safe worked.
- Only SAFE<->STOP seen; WARNING never triggered (a person in front of a laptop webcam is close/large -> STOP directly). Video recorded by Ahmed on his phone.

## 2026-11-21 21:20 - Cleanup (Ahmed's request)
- Deleted regenerable caches and duplicates: C1 image .npy caches (14,226), C2 last.pt (32, best.pt kept), C9 2 .bak, C10 8 __pycache__, my 2 loopback test runs. Log + lists: review/cleanup_2026-11-21/. alldata_v1 ONNX prediction .npy kept (evidence). C3-C8, C11 untouched.

## 2026-11-21 22:10 - Folders for the meeting
- Upload folder moved (Ahmed asked) from deliverables/upload_drive_2026-11-22 to UPLOAD_DRIVE_2026-11-22/ (project root).
- New STUDY_2026-11-22/: PDF exports of the Arabic CAD guide + meeting notes (34 p) and the project knowledge book (19 p).

## 2026-11-21 22:45 - PROJECT_FILES collection
- PROJECT_FILES/: 01_Reports (originals), 02_Papers (20 PDFs, renamed by number; missing 03,14,15 + extras 18,22,24,25), 03_CAD_and_Wiring (+ circuit PDF), 04_Planning_and_Logbooks (Word copies of planning docs, Gantt v1 xlsx, Logbooks_W3-W8 in form layout + original photos), 05_Code_key_files, 00_Week_Explanation. tools/download_papers.py + bat/run_download_papers.bat added (MDPI blocks scripts).

## 2026-11-22 00:30 (Africa/Cairo) - Week 9 plan draft (Claude chat)
- Read AGENTS/PLAN/STATE/CLAUDE/LOG/START_HERE; handoff 29 matches the files (no contradictions). Wrote review/plan_W9/PLAN_W9_DRAFT.md for the 22/11 meeting. Nothing run: no GPU, hardware, test set, delete.

## 2026-11-22 00:19 - Owner approval of Week 9 plan draft (Claude chat)
- Ahmed approved review/plan_W9/PLAN_W9_DRAFT.md as the meeting plan. Scope limited to the plan; no training, test set, hardware or deletes approved. Overnight [CC] items wait for the meeting outcome.

## 2026-11-22 00:25 - Overnight prompt for Claude Code prepared (Claude chat)
- review/plan_W9/CLAUDE_CODE_NIGHT_PROMPT.md written. Not started. Ahmed launches it himself.

## 2026-11-22 overnight (Claude Code) - P2.2 esp_to_laptop_us fixed (software only)
- Problem: offset is on the unwrapped ESP timeline but `esp_to_laptop_us` used raw 32-bit micros(); wrong by wraps x 2^32 us after the first wrap. No callers today. Note: review/stage61/ESP_US_NOTE.md.
- Fix in hardware/laptop/hub_link.py: new `ClockSync.to_unwrapped()` (nearest 2^32 multiple to the latest ping; no wrap-state change); `esp_to_laptop_us` uses it. Old body was: `off = self.offset_us; return None if off is None else esp_us - off`. No protocol, firmware or FSM change.
- Test: test_hub_link.TestClockSync.test_esp_to_laptop_across_wraps (fails on the old code, passes now). test_hub_link 10/10 OK.

## 2026-11-22 overnight (Claude Code) - P3.1 LINK_LOST log analysis + fault injection (simulation)
- Stage 60 logs: 2 LINK_LOST episodes, both in run -204912; ESP cmd_age at first LINK_LOST status 313 / 310 ms (last OK 293 / 290 ms). Source review/stage61/link_lost_episodes.csv (tools/stage61_linklost_analysis.py).
- New hardware/tests/test_fault_injection.py (8 tests OK, sim): link loss 312.0 ms, sensor loss 31.0 ms, stream loss >1 s (see correction entry below), frozen loop keeps DRIVE (known gap). Simulation, not a physical pass. Findings + options: review/stage61/FAULT_INJECTION.md (need owner decision; nothing changed in FSM/thresholds).

## 2026-11-22 overnight (Claude Code) - P1.1 FP-town audit (VAL only, CPU)
- New tools/stage61_place_audit.py; CPU inference of card_C_11n_tgt_s0 on CARD v4 val (2,135 images, 282.9 s), no test, no GPU job. Outputs review/stage61/audit/ (preds_val.csv, ap_per_place/sequence.csv, fp_breakdown.csv, sample50/ for Ahmed).
- Town = Avetrana (763 val images, 0 train). Its pothole AP50 0.831 (overall 0.752 by this script vs 0.750 yolo val); 301/329 FPs have IoU 0 with any pothole GT. Weakest: monte 0.407, bibi 0.534. Write-up review/stage61/P1_1_FP_TOWN_AUDIT.md. Ahmed checks 50 images.

## 2026-11-22 01:40 - FEA tool decided (Claude chat)
- Ahmed confirmed SolidWorks static FEA (outline O3). Plan updated in review/plan_W9/PLAN_W9_DRAFT.md (speed 1 m/s and mass <= 1 kg taken from the outline PDS R10/R11).

## 2026-11-22 overnight (Claude Code) - P4.1 tracker (software)
- Ultralytics 8.4.192 has ByteTrack/BoT-SORT but needs `lap` (not installed; import would auto pip-install) -> fallback IoUTracker in new perception/tracking.py (Tracker interface, Detection.track_id). Not wired into detect_stream/FSM.
- tests/test_tracking.py 7 OK. CPU runs on CARD val footage: review/stage61/tracking/*/summary.json. Finding: runs/demo/val_clip.mp4 is name-sorted, not time-ordered (unsuitable for tracking). No A7 limits invented. Write-up review/stage61/TRACKING.md.
- Noted: PLAN_W9_DRAFT.md got a 01:40 update (FEA in SolidWorks; speed <= 1 m/s, pod <= 1 kg from the outline). It does not change tonight's [CC] list.

## 2026-11-22 overnight (Claude Code) - P5.1 IMU pipeline skeleton (synthetic only)
- No IMU dataset on disk; sklearn not installed. New perception/imu_surface.py (windows, 16 features, GaussianNB, confusion) + tests/test_imu_surface.py (4 OK).
- Synthetic run (review/stage61/imu/synthetic_confusion.json): accuracy 0.767 - SYNTHETIC, NOT EVIDENCE FOR A6. Lesson: window labels need event time marks. Write-up review/stage61/IMU_PIPELINE.md.

## 2026-11-22 overnight (Claude Code) - P6.1 camera calibration script (synthetic test only)
- No checkerboard images on disk; webcam not opened. New tools/camera_calibrate.py (image files only) + tests/test_camera_calibrate.py (2 OK; synthetic known camera fx 800 -> 795.5, RMS 0.251 px). Not a real calibration; A8 limits still pending. Write-up review/stage61/CALIBRATION.md.

## 2026-11-22 overnight (Claude Code) - P7.2 corrected wiring copy + power budget
- New hardware/wiring/WIRING_v2_2026-11-22.md (original WIRING.md unchanged; power/pin sections identical by diff). Status corrected: nothing has arrived. Same wrong line remains in hardware/docs/DEVKIT_SETUP.md section 8 (flagged, not changed).
- Power budget with online datasheet values + source per row (looked up 2026-11-22; some vendor copies). 5 V rail estimate 416.8 mA; ~402 mA from battery without motors. Encoders, motors, LM2596 efficiency at 7.4 V: not found. R12 not answerable until motor current is known.

## 2026-11-22 overnight (Claude Code) - P8.3 inventory + cleanup PROPOSAL (nothing deleted)
- New tools/stage61_inventory.py (read-only, secrets* excluded). Outputs review/stage61/inventory_2026-11-22/. Proposal review/stage61/INVENTORY_AND_CLEANUP_PROPOSAL_2026-11-22.md.
- Findings: 383 of 393 duplicate groups are hard links (no space); 10 real copies = 28.4 MB. RISK: bat D and E fall back to "train from scratch" now that last.pt was deleted 21/11 and would overwrite the train logs of card_C_11n_tgt_s0 / card_C_11n_paper_s0 if double-clicked -> proposal N1 (move to bat/old). Stale refs listed. Needs Ahmed per item.

## 2026-11-22 overnight (Claude Code) - tests + correction
- Correction (same night, own entry above edited only to point here): the first stream-loss number 1015.0 ms came from a test that measured from after the last frame; full run 1 then failed (1000.0 ms, flaky). Test fixed to measure from the last frame's time stamp: 1031-1078 ms in 5 runs, 1032.0 ms in the final run. Still > 1 s (stale_timeout_s 1.0).
- Final: tests/ 205 tests OK (2 skipped); hardware/tests 18 OK; new tests 13 OK. Output review/stage61/tests_2026-11-22.txt (run 1 kept as tests_2026-11-22_run1_flaky.txt). Software/simulation only.

## 2026-11-22 - Cleanup N1 done (Ahmed approved "Yes, move them")
- Moved (not deleted, not edited) bat/run_card_D_targeted_visible.bat and bat/run_card_E_paper_protocol_visible.bat to bat/old/. sha256 unchanged (300f0e63..., f96cc605...). No other bat/tool calls them. Reason: with last.pt deleted 21/11 they would retrain and overwrite runs/card_C_11n_tgt_s0_train.log / runs/card_C_11n_paper_s0_train.log. Undo: move them back.

## 2026-11-22 02:20 - Decisions 1 and 2 implemented as new/optional code (Claude chat, Ahmed: "choose the best and do it")
- hardware/laptop/hub_link.py: optional drive_lease_s (default None = old behaviour); original copy kept only in /tmp (diff shows additions only: 4 hunks). New perception/config_card_candidate_laptop_stale05.yaml (differs from the approved config only in stale_timeout_s 0.5; approved config, fsm.py, firmware untouched, git diff empty). New hardware/tests/test_command_lease.py. Nothing switched to the new config; no hardware, GPU, test set, delete.
- Verified by me: hardware tests 5 + 8 + 10 OK, output review/stage61/tests_lease_2026-11-22.txt. A Haiku subagent was also launched for the test run; no result came back, so the numbers above are from my own run. Full tests/ suite (205) not re-run after this change: only hub_link.py was edited and it is not touched by tests/ outside hardware/tests (not checked by grep).
- Pending Ahmed: use stale05 config? (false-STOP risk with Wi-Fi gaps); driving program must pass drive_lease_s; 50 Avetrana images; cleanup N2-N6.
- Addition 02:22: grep of tests/*.py found no reference to hub_link, so the full tests/ suite does not exercise the edited file. tools/demo_fsm_to_esp.py builds HubLink without drive_lease_s, so its behaviour is unchanged.

## 2026-11-23 02:40 - Logbook of 22/11 recorded + tower height analysis (Claude chat)
- Transcript: review/plan_W10/LOGBOOK_22-11-2026_transcript.md. Supervisor numbering is W10 (our draft said Week 9: same week). New tasks: check design against the papers; check the car design with Eng. Mostafa and Dr. Hossam; SolidWorks Simulation only after the tower height is fixed and the CAD is final; pod must fit the big lab car and the small car.
- Analysis (draft, not a decision): review/plan_W10/TOWER_HEIGHT_ANALYSIS.md. Papers give mounting heights only in Strasser 2024 (56/50 cm, ultrasonic) and Dai 2024 (0.412 m, LiDAR). OV2640 FOV not confirmed (43 deg vertical assumed from a Microchip module datasheet). Deck heights of both cars: not found. No hardware, GPU, test set, delete.

## 2026-11-23 02:40 - Owner decision and mounting research (Claude chat)
- Ahmed: tower/camera heights are our own responsibility, not the supervisor's (correction to TOWER_HEIGHT_ANALYSIS.md section 4 wording "for the supervisor"; numbers unchanged). Cars not arrived. Idea: interlocking tab-and-slot joints in acrylic.
- Research saved: review/plan_W10/MOUNTING_RESEARCH.md (web sources named per line). No hardware, GPU, test set, delete.
- 2026-11-23: appended mounting addendum (PLA pod / floating fasteners / dovetail swap) to review/plan_W10/MOUNTING_RESEARCH.md (research only, no decision)
- 2026-11-23: added review/plan_W10/POD_MASS_AND_TOWER_HANDCALC_2026-11-23.md (mass budget 377.1 g known, tower hand-calc g-sweep; assumed inputs, not measured)
- 2026-11-23: wrote review/plan_W10/PROMPT_MODEL_PARALLEL.md (model-improvement lane for Claude Code/Manus; approvals listed inside, scope-limited; training/test set/config changes NOT approved)
- 2026-11-23: wrote review/plan_W10/PROMPT_CAD_V5.md; hardware/cad_v5/pod_interface_v5.py written but not yet run (handed to Claude Code)

## 2026-11-23 overnight (Claude Code) - Stage 62 start: approvals and CAD blocker
- Owner prompt approves for this session only: dataset search; download ONLY to data/incoming_2026-11-23/<name>/ (total cap 5 GB); read-only audits; validation-only error analysis (inference, no training); prepare but not run .bat launchers and new config files. NOT approved: training, test-set use, changing datasets/splits/labels/model/thresholds/configs, deleting, uploads, spending, hardware, starting SolidWorks.
- BLOCKED: hardware/cad_v5/pod_interface_v5.py not run. CadQuery is not installed in venv, in Python 3.12, or anywhere found on the drives. Installing a package is outside the approved download scope, so it was not installed.
- Noted: running v4 code as-is would write to hardware/cad_v4/vendor_models/_cache (no .roles index there), so any v5 run must redirect that cache to a new folder.

## 2026-11-23 overnight (Claude Code) - Stage 62 Lane 1 result: CAD v5 BLOCKED
- Not run: CadQuery absent. No v5 report, STEP, STL or renders. v4 and pod_interface_v5.py not edited. Traces of an earlier 02:45-02:47 Python 3.10 attempt found (empty out/run.log, cad_v4 pycache, partial LM2596 cache); left untouched.
- Calculated without CAD kernel: review/stage62/v5_static_review.py/.json. Six v5 defects listed in hardware/cad_v5/POD_V5_NOTES.md (not fixed). Tower real-section check appended to review/plan_W10/POD_MASS_AND_TOWER_HANDCALC_2026-11-23.md section 4 (from the v4 cut list, not FEA).
- Report: review/stage62/MORNING_CAD_2026-11-23.md. Pending: approval for an isolated CadQuery environment; guide layout choice.

## 2026-11-23 overnight (Claude Code) - Stage 62 Lane 2 result: analysis and proposals, A1 still open
- Val-only error analysis from saved predictions of card_C_11n_tgt_s0: review/stage62/ERROR_ANALYSIS.md. Pothole loss mainly background FPs; bump loss mainly misses; CARD v4 train/val have 0 hazard-free images; camera 160 mm is above the plate, not the ground.
- Data: 120 sample images (12,376,776 bytes) in data/incoming_2026-11-23/. CARD v4 test image files were read for dHash leakage only (no labels, model or metric; no ledger row). No candidate approved; label QA blocked without a Roboflow key. review/stage62/DATA_CANDIDATES.md.
- Prepared, dry-run only, NOT launched: bat/run_stage62_E4_wbf_val_visible.bat, bat/run_stage62_E1_scale_visible.bat, configs/stage62_E1_scale09.yaml, tools/stage62_score_preds.py. Proposals: review/stage62/EXPERIMENT_PROPOSALS.md; protocol: review/stage62/OWN_DATA_PROTOCOL.md; report: review/stage62/MORNING_MODEL_2026-11-23.md.
- No training, test evaluation, GPU job, hardware action, deletion, upload, git commit, or change to datasets/splits/labels/model/thresholds/existing configs.

## 2026-11-23 (Claude Code) - Owner approval and CAD v5 completed in software
- Ahmed approved in chat ("Yes, set it up"): isolated CadQuery 2.8 environment and finishing CAD v5. Installed from PyPI to %USERPROFILE%\.venvs\gp36_cad28 (cadquery 2.8.0, 1,157 MB, outside the repo). No other approval implied.
- pod_interface_v5.py fixed (copy before fixes: pod_interface_v5_as_received_2026-11-23.py). Groove parallel (0.300 mm), M6 slots along X, M3 lock at x=25 with insert pilot, Ixx/Iyy/Izz separated. CAD run found v4 M3 hardware hitting the guides (8 interferences); fixed by a 5 mm rail neck, 1.0 mm slide gap.
- Tested in software (hardware/cad_v5/out/v5_report.json): 10 valid single solids, interference list empty at 0.001 cm3, rail-guide overlap 0, assumed bed fit, probes pass, STEP re-import valid. hardware/cad_v4 unchanged by these runs (0 files modified after 03:00). Not printed, measured, or approved for manufacture.
- Tower re-check from CAD sections: hand-calc file section 5 (5 g fore-aft sigma 0.295 MPa, SF 110, slope 0.0176 deg; not FEA; joints/torsion excluded).
- Correction: camera height in v5 is deck + 175 mm. The Stage 62 notes that said deck + 164 mm were corrected; TOWER_HEIGHT_ANALYSIS.md (deck + 4 + 160) appears to double-count the plate and was not edited.
- Pending Ahmed: accept the 5 mm neck and X-slot layout or request a wider guide.

## 2026-11-23 (Claude Code) - Owner decision: CAD v5 layout accepted
- Ahmed accepted ("Accept layout") the 5 mm rail neck and M6 slots along X as the preliminary v5 layout. Scope: design layout only. Printing, manufacture and hardware actions are NOT approved. Dimensions stay assumed until both cars are measured.

## 2026-11-23 (Claude Code) - Owner decision: no fusion, improve single YOLO
- Ahmed: does not want model fusion; wants the YOLO model improved; do not keep asking. E4 cancelled (its bat left in place, unused). This message did not change the rule that Ahmed launches training from visible .bat files, so no training was started.
- New, existing data untouched: data/incoming_2026-11-23/card_train_bg_crops/ (1,200 hazard-free crops from CARD v4 train, 87,700,223 bytes), tools/stage62_build_bg_crops.py, configs/stage62_E2_bg.yaml, bat/run_stage62_yolo_E1_E2_queue_visible.bat (dry-run only). Accept rules in STATUS.

## 2026-11-23 04:03 (Claude Code) - Owner approval: Claude launches E1/E2
- Ahmed in chat: "shaghal enta" (run it yourself). Scope: one launch of bat/run_stage62_yolo_E1_E2_queue_visible.bat in a visible window (E1 scale 0.9, E2 hazard-free crops, CARD v4 val only). No test set, no change to approved model/config/thresholds. Pre-check: yolo processes 0, GPU 165 MiB, 8151 MiB, 2 %, free disk 121.9 GB.

## 2026-11-23 08:45 (Claude Code) - E1/E2 finished, both rejected
- Queue finished without failure (E1 04:03-06:13, E2 06:14-08:33). CARD v4 val, Ultralytics, seed 0. Baseline pothole 0.750, speed_bump 0.726.
- E1 (scale 0.9): pothole 0.762, speed_bump 0.721, FAIL. E2 (+1,200 hazard-free crops): pothole 0.725, speed_bump 0.730, FAIL.
- Decision under the pre-written rules: keep card_C_11n_tgt_s0 as reference. Approved model, configs, thresholds and test sets untouched. Evidence: review/stage62/RESULTS_E1_E2_2026-11-23.md

## 2026-11-23 (Claude Code) - Vilnius v4 download stopped at the 5 GB cap
- Ahmed saved a Roboflow key outside the repo. Vilnius v4 metadata read: 9,051 images, CC BY 4.0, no augmentation, splits train 6,336 / valid 1,358 / test 1,357.
- tools/stage62_get_vilnius.py stopped before saving: archive 5,272,170,168 bytes, room under the approved cap 4,437,091,755 bytes. No archive or image saved; only an empty folder data/incoming_2026-11-23/rf_vilnius_full/ was created. Cap not changed; it needs Ahmed's decision.

## 2026-11-23 (Claude Code) - Owner approval: Vilnius download cap 12 GB
- Ahmed in chat: raise the cap to 12 GB. Scope: Vilnius v4 only, into data/incoming_2026-11-23/rf_vilnius_full/, total for data/incoming_2026-11-23 at most 12,000,000,000 bytes. No training, test-set use or change to existing data is approved by this.

## 2026-11-23 (Claude Code) - Vilnius v4 downloaded and QA done: blocked for training as exported
- Downloaded and extracted to data/incoming_2026-11-23/rf_vilnius_full/ under the approved 12 GB cap. Format QA clean. CARD v4 hash hits 0. Protected hash hits 1,998 (val 358, test 62, guard 326, r2 train 1,252). 22,171 near-duplicate pairs cross Roboflow splits.
- After leak filtering: 3,374 of 9,051 images kept; boxes manhole 2,686, speedbump 840, pothole 77. Speedbump label meaning is not reviewed (painted markings and synthetic frames seen). Nothing added to training. Evidence: review/stage62/VILNIUS_QA_2026-11-23.md

## 2026-11-23 (Claude Code) - Vilnius bump review and clean builder ready
- Review rule written in STATUS first. Page: review/stage62/vilnius_bump_review/review.html, 840 speedbump boxes on 710 kept images (48,739,026 bytes). Tested in the browser pane at localhost: decisions, back navigation, images and saved state. CSV export was not tested.
- Ahmed asked to clean the data afterwards to one resolution with checked labels and boxes. tools/stage62_build_vilnius_clean.py builds a NEW 958x960 letterboxed folder (CARD v4 size) from the completed decisions. Tested on 11 images in the scratchpad only: 0 size or box errors. The real folder was not built because no decisions exist yet. Training was not started.

## 2026-11-23 (Claude Code) - Owner decision: Claude reviews Vilnius bumps
- Ahmed in chat: Claude reviews, Ahmed will not. Result is an AI visual review, unverified by a human. Training is still not approved by this message.

## 2026-11-23 (Claude Code) - Vilnius clean set built, no training
- Claude reviewed all 840 speedbump boxes (AI review, not human-verified): raised 28, synthetic 201, bad_box 4, unsure 607. Built data/incoming_2026-11-23/vilnius_clean_958x960: 21 images, 26 speed_bump boxes, 958x960, 0 format or box errors. Source data unchanged.
- Not trained: 21 images are 0.17% of the 12,091 training images and contain no potholes. Evidence: review/stage62/VILNIUS_CLEAN_RESULT_2026-11-23.md

## 2026-11-23 (Claude Code) - Open data search round 2
- Ahmed asked for another open-data search. No images were downloaded. Shortlist: Speed Bump Detection v15 (110,752,758 bytes) and HRP4K (8,659,158,643 bytes), both CC BY 4.0. IRD-Dataset is on hold. Three Roboflow bump sets rejected for known family names. Leak checks and label QA not run yet. Evidence: review/stage62/DATA_CANDIDATES_ROUND2_2026-11-23.md

## 2026-11-23 (Claude Code) - Owner approval: download round 2 datasets
- Ahmed in chat: download both. Scope: Speed Bump Detection v15 and HRP4K only, into data/incoming_2026-11-23/rf_speedbump_v15/ and data/incoming_2026-11-23/hrp4k/, at most 18,000,000,000 added bytes for archives and extracted files. No training, test evaluation or change to existing data is approved by this.

## 2026-11-23 (Claude Code) - Round 2 download and QA result
- Downloaded and QA-checked Speed Bump v15 and HRP4K within the approved scope: 17,696,681,325 bytes of 18,000,000,000. No training, test evaluation or change to existing data.
- Speed Bump v15 is the existing sb15 source (1,692 of 1,692 exact matches to protected r2 train), and is absent by name from CARD v4 and card_add. HRP4K archive lacks 1,917 train images; 4,086 images remain; 2 near matches to protected val. HRP4K on hold. Evidence: review/stage62/ROUND2_QA_2026-11-23.md

## 2026-11-26 (Claude chat) - Owner decision: vehicle-independent pod + per-vehicle guides
- Ahmed could not get either car's measurements. Approved approach: freeze the pod (cad_v5, tower 175 mm) as the final pod design; only the vehicle guide changes per car (Type A flat deck exists, Type B tube clamp to be designed). Camera tilt is set per car at calibration.
- Added hardware/cad_v5/ICD_POD_TO_VEHICLE_v1.md (interface requirements, camera height/tilt table: calculated, assumed vFOV 43 deg). Camera height = surface + 175 mm; TOWER_HEIGHT_ANALYSIS.md (+164 mm) superseded on this point.
- Not done: Type B guide CAD, SolidWorks Simulation, manufacture.
- 2026-11-26 (Claude chat): wrote review/plan_W10/PROMPT_TUBE_GUIDES.md (two tube guides B1 strap / B2 sleeve, 20-35 mm range as requirement) and review/plan_W10/ACCEPTANCE_TEST_PROTOCOLS_DRAFT_v1.md (A2-A8 protocols and proposed limits, NOT approved). Key finding: A4 6 cm = TF-Luna datasheet accuracy at 0.2-3 m, so no margin; proposed range 0.3-2.5 m.
- 2026-11-26: Ahmed rejected hose-clamp guide; PROMPT_TUBE_GUIDES.md B1 changed to U-bolt + V-saddle.
- 2026-11-26 (Claude chat): Owner approval in chat ("ابدأ في واحد"): public road-IMU data study for the A6 pipeline. Scope in review/plan_W10/PROMPT_IMU_PUBLIC_DATA.md (download PVS / RSC-IoT <= 5 GB, separate venv with scikit-learn, CPU classifiers only). Not A6 evidence.
- 2026-11-26 (Claude chat): wrote review/plan_W10/PROMPT_MATLAB_CONTROL.md (MATLAB/Simulink/Simscape control + stopping-distance study, P1-P9). Ahmed confirms MATLAB installed.
- 2026-11-26 (Claude chat): Owner decision: pod self-powered (2S 18650 + BMS, switch, fuse, charge socket, hard-wired E-stop enable loop) and L298N moved off the pod to the vehicle side; pod exports motor signals via one keyed connector. Prompt: review/plan_W10/PROMPT_CAD_V5_1_POWER.md (includes tube guides).
- 2026-11-26: Ahmed: no physical E-stop on pod (far from operator); stop goes on the control screen. PROMPT_CAD_V5_1_POWER.md updated (Part C control_panel STOP + optional radio stop proposal).
- 2026-11-26 18:5x (Claude chat): Owner approval: two YOLO11n training runs T1 (+Speed Bump v15) and T2 (+HRP4K potholes and hazard-free) on CARD v4 val only, as one visible queue; Claude Code may start the visible .bat itself (one-time exception, Ahmed away). Scope and accept rules in review/plan_W10/PROMPT_TRAINING_T1_T2.md. No test set, no model replacement.
- 2026-11-26 (Claude chat): Ahmed-approved cleanup done: deleted HRP4K.zip (8,659,158,643 B), vilnius_v4_yolov8.zip (5,272,170,168 B), 12,091 Ultralytics .npy caches (card_v4 train 11,434 + card_add 657). Images/labels untouched. Free space 66 -> 109 GB (df). Log: review/cleanup_2026-11-26.log
- 2026-11-26 (Claude chat): Ahmed-approved Downloads cleanup: deleted RDD2022 zip (21431547 (1).zip), Humps-Bumps v8i zip, speedbump.v2i zip, gp36_eval.zip (~16 GB). Disk free now 124 GB (df). Kept on his choice: Forza repack, SolidWorks iso/rar, old installers.
- 2026-11-26 (Claude chat, delegated by Ahmed): (1) Avetrana 50-image pothole FP check done as AI visual review: 66 FP crops = 23 unlabelled pothole, 18 ambiguous, 8 patch, 8 crack, 7 manhole/grate, 2 box. Report review/stage61/audit/SAMPLE50_CLAUDE_REVIEW_2026-11-26.md. (2) Acceptance protocols A2-A8 frozen as v2 by delegation: review/plan_W10/ACCEPTANCE_TEST_PROTOCOLS_v2_FROZEN.md (draft v1 kept).
- 2026-11-26 19:59 (Claude chat): Ahmed approved label definition + val relabel plan. Wrote review/stage65/POTHOLE_LABEL_DEFINITION_v1.md and review/plan_W10/PROMPT_VAL_RELABEL.md (valfix1 = new val version, Avetrana relabel, AI review; original val unchanged).

## 2026-11-26 20:57 (Claude Code) - Stage 66 T1/T2 data built, queue launched (owner approval 2026-11-26 18:48)
- Built NEW folders (source data unchanged): data/incoming_2026-11-26/sb15_clean_958x960 (495 images, 547 speed_bump boxes; 687 Rumble Strip images excluded; near-duplicate groups dHash<=4 -> one per group) and hrp4k_clean_958x960 (2,985 images: 1,521 empty-label, 2,239 pothole boxes; 1,663 boxes < 11.359 px sqrt-area dropped in 989 images; the 2 protected-val near matches sat in one 906-image near-duplicate group, removed whole). Leak rule = tools/leak_check.py rule (exact or dHash<=4 & pHash<=10, dihedral) vs CARD v4 val/test + r2 val/test/guard: 0 hits kept. Evidence: review/stage66_t1t2/data_report.json, sheets, build_log.txt. Tool: tools/stage66_t1t2_data.py.
- Variants: D1 12,586 images (configs/stage66_D1_data.yaml); D2 15,571 on D1 or 15,076 on base. Accept rules written in STATUS before launch. Started bat/run_stage66_T1_T2_queue_visible.bat in a visible window (one-time exception granted in the approval). cache=false. No test set.

## 2026-11-26 21:03 (Claude Code) - Lane 1 done: CAD v5.1 self-powered pod + tube guides + screen STOP (software only)
- New: hardware/cad_v5_1/ (pod_v5_1.py, render_views_v5_1.py, out/ STEP/STL/previews/v5_1_report.json, POD_V5_1_NOTES.md, BOM_v5_1.csv, CONTROL_PANEL_PROPOSALS.md); hardware/wiring/WIRING_v3_2026-11-26.md + wiring_diagram_v3.png (+ make_wiring_v3_diagram.py); hardware/cad_v5/ICD_POD_TO_VEHICLE_v2.md, TUBE_GUIDES_NOTES.md, out_tube/tube_report.json; tools/control_panel.py; tests/test_control_panel.py. Appended a short I3b addendum to ICD_POD_TO_VEHICLE_v1.md. cad_v4/cad_v5 code not edited.
- Checks (v5_1_report.json): all parts single valid solids, bed fit; interference 0 at 0.001 cm3 (pod; B1/B2 with tubes 20 and 35 mm); no new part in sensor cones; finger space switch 15.6 / jack 15.0 mm; known-items mass 432.1 -> 602.0 g, CoM z 42.35 -> 35.87 mm. Fuse T2A time-lag (calc in WIRING_v3).
- control_panel tests 10/10 OK in SIMULATION (not A5): STOP->hub(0,0) worst 63.8/26.6 ms; frozen panel 440/575 ms; crash 276/284 ms.
- Deviations for Ahmed: 12-pin connector (IN1/IN2 per side, +3V3 encoders); B2 inner hinge + outer bolt. Report: review/stage62/MORNING_CAD_V5_1.md, MORNING_TUBE_GUIDES.md.

## 2026-11-26 21:32 (Claude Code) - Lane 2 done: MATLAB/Simulink/Stateflow control study (SIMULATED/CALCULATED only)
- New: matlab/control_v1/ (params, analytic, gp36_plant.slx, gp36_supervisor.slx (Stateflow), PI design, scenarios, sensitivity, sysid, run_all.m, figs, results, host_test/), hardware/firmware/esp32_devkit_hub/speed_pi.h (new file, not included in the .ino, not flashed), review/stage64/CONTROL_PLAN.md, CONTROL_MODEL_REPORT.md, SYSID_PROCEDURE.md, MORNING_CONTROL.md.
- Results: P3 Simulink vs analytic stop distance within 0.48 mm (coast) / 0.03 mm (short); reachable speed 0.552 m/s at MAX_PWM 200 with ASSUMED TT motors; PI Kp 0.0698 Ki 6.976 Ts 20 ms, GM 13.4 dB PM 62.1 deg; proposed v_safe 0.45 / v_warn 0.25 m/s pass for t_lat 0.1-1.0 s (gap >= 0.16 m pessimistic); link loss -> 0 speed 0.47/0.39 s from 0.5 m/s; speed_pi.h ESP32 compile OK + float32 port vs MATLAB max diff 1.8e-7.
- Findings: firmware STOP = coast (not fast brake); count-per-Ts encoder estimate unusable; no host C compiler on the laptop.

## 2026-11-26 22:57 (Claude Code) - Lane 3 done: IMU classifier on public data (PVS) - NOT A6 evidence
- PVS CSVs downloaded (1,301,206,774 B, approved cap 5 GB) to data/incoming_2026-11-26/imu_public/pvs; RSC-IoT not downloaded (IEEE DataPort subscription). Separate venv %USERPROFILE%\.venvs\gp36_imu (scikit-learn 1.9.1, scipy 1.18.1). Main venv unchanged.
- Leave-one-vehicle-out: version A bump/no_bump mean acc 0.781, balanced 0.747 (bump precision 0.048-0.775); version B (bad_road = pothole proxy, ASSUMPTION) mean acc 0.781, balanced 0.737. Evidence: review/stage63/IMU_PUBLIC_RESULTS.md, imu_public_results.json; tests/test_imu_public_eval.py 5/5 OK.

## 2026-11-26 23:26 (Claude Code) - T1 not accepted; T2 running on baseline data
- T1 card_C_11n_tgt_sb15_s0 (CARD v4 val): pothole 0.737, speed_bump 0.714 (R 0.617 vs baseline 0.634) -> NOT accepted by the pre-written rule. T2 card_C_11n_tgt_hrp_s0 started automatically on configs/stage66_D2_onBase_data.yaml (15,076 images, 1,624 empty-label). Recorded in STATUS.
- Bat note: the queue's decision echo line contains "->", which cmd parses as a redirect; the config file was checked and is unchanged (621 B, 20:35) and only the log text was cut. Fix after the queue ends (do not edit a running .bat).

## Stage 66b - T2 result and queue end (2026-11-27, Claude Code)
Val only (CARD v4 val). card_C_11n_tgt_hrp_s0 (D2 = baseline + hrp4k_clean, 15,076 images): pothole 0.745 (P 0.732, R 0.662), speed_bump 0.748 (P 0.881, R 0.641), all 0.746 (runs/card_C_11n_tgt_hrp_s0_CARDVAL.txt). Rule pothole >= 0.770 AND speed_bump >= 0.716 -> **NOT ACCEPTED**. Training 23:24:56 -> 02:10:35; QUEUE END 02:11:59. Baseline card_C_11n_tgt_s0 stays; no model replaced; no test set used; A1 open. Pothole precision rose as hypothesised (0.692 -> 0.732) but recall fell (0.717 -> 0.662); bump gain is an unplanned single-seed observation, rule not changed. Report review/stage62/RESULTS_T1_T2_2026-11-26.md. Follow-up seed / ablation = proposal only. Bat line 34 echo "->" (parsed as redirect, log line cut, config verified unchanged) fixed after the queue ended: "->" replaced by "to".
- 2026-11-27 22:23 (Claude chat): Owner approvals: (1) v_safe 0.45 / v_warn 0.25 m/s provisional for the small car; (2) firmware change short brake + speed_pi integration (not flashed) -> review/plan_W10/PROMPT_FIRMWARE_BRAKE_PI.md; (3) run valfix1 relabel (review/plan_W10/PROMPT_VAL_RELABEL.md); (4) start SolidWorks Simulation of pod v5.1 with Claude chat.

## 2026-11-28 (Claude Code) - Firmware short brake + speed PI (owner approval 2026-11-27 22:23) - host/simulation only, NOT flashed
- STOP = active short brake (EN high BRAKE_PWM 255, IN1 = IN2 = LOW, L298 "fast motor stop") for every stop reason after setup(); EN low (bridge off) until setup() ends. speed_pi.h integrated (Kp 0.06976, Ki 6.976, Ts 20 ms, MAX_PWM 200); new backward-compatible SPEED command (m/s, |v|<=1.0); stop resets both integrators in the same loop pass. LINK_LOST 300 ms and drive lease unchanged (lease now also covers SPEED). hub_link.py: additive set_speed(); hub_sim.py: Python copy + ASSUMED wheel model. Originals kept as *.before_2026-11-27. Candidate file perception/speed_targets_candidate_small_car.yaml (v_safe 0.45 / v_warn 0.25, not read by fsm.py).
- Brake current (CALCULATED, assumed TT motors, 2 per channel): 1.26-1.57 A at 0.5 m/s, max 1.74 A at 0.552 m/s -> inside L298 2 A DC; worst case R_m 2.7 ohm 2.33 A -> backup in report.
- Tests: test_hub_brake_pi 13 OK, test_hub_link 10 OK, test_fault_injection 8 OK, test_command_lease 5 OK, test_control_panel 10 OK, speed_pi port PASS; test_hub_logic.cpp compiles with xtensa -Werror but NOT executed (no host compiler). ESP32 sketch compile exit 0 (display libs = stubs, not installed). Report: review/stage67/FIRMWARE_BRAKE_PI.md

## 2026-11-28 (Claude Code) - valfix1 Avetrana relabel STOPPED at self-check (owner approval 2026-11-26 19:59)
- CPU candidates (5 models, conf>=0.10) + GT -> 2,033 candidates (928 GT-seeded); pass 1 AI review of all (P 695, U 908, N 430). Random 10 %% re-review (203): label-decision agreement 177/203 = 87.2 %% < 90 %% rule -> STOPPED as the prompt requires. valfix1 labels NOT built, data/road_hazards_card_v4_valfix1 NOT created, band review and evaluation NOT done. Original val unchanged; val only; no test; no GPU; AI review not human-verified. All 40 Avetrana speed_bump GT are painted crossings with no visible raise (unsure under v1) - needs Ahmed decision. Backup paths in review/stage65/VALFIX1_REPORT.md. A1 open.

## 2026-11-28 (Claude Code) - valfix1 backup path 1 (higher-res review, chosen by Ahmed) STOPPED at re-check
- Pass B over 1,921 pothole candidates (native-res crops, new order, pass 1 hidden): P 602, U 814, N 505. 10 % re-check (192): label agreement 155/192 = 80.7 % < 90 % -> STOPPED per rule. Pass 1 vs pass B over all: 84.2 %. Flips are P<->U on small shallow holes. valfix1 NOT built, no evaluation; original val unchanged; val only; no test; AI review not human-verified; A1 open. Remaining backup paths (human check of borderline / AI-consensus with ignore regions / definition v2 / drop valfix1) in review/stage65/VALFIX1_REPORT.md addendum.

## 2026-11-28 (Claude Code) - valfix1 human review page ready (rule in STATUS written before)
- Local page review/stage65/valfix1/human_review/review.html (open with bat/open_valfix1_human_review.bat): 1,144 items = 1,054 pothole borderline + 40 Avetrana bump GT (painted crossings) + 50 hidden AI-agreed controls; random order, no AI verdicts. Keys 1 yes / 2 no / 3 unsure; autosave in browser; Export CSV -> send to Claude. Hidden key file items_key_DO_NOT_OPEN_BEFORE_REVIEW.csv. Tested in the browser pane (keys, autosave, reload); test decisions cleared. Tools: tools/stage68_human_review.py + template. Nothing built yet; waiting for Ahmed decisions.
- 2026-11-28 (Claude chat): SolidWorks main app not installed (only eDrawings/Composer Player/Background Downloader seen in screenshots). Interim FEA in FreeCAD FEM: review/plan_W10/PROMPT_FEA_FREECAD.md; repeat in SolidWorks when a legal licence is installed.
