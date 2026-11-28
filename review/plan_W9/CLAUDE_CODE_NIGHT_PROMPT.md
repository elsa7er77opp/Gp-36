# Claude Code - overnight run (Week 9), prepared 2026-11-22 00:25 by Claude (chat)

Authorization (Ahmed, 2026-11-22 00:20): run the [CC] items of review/plan_W9/PLAN_W9_DRAFT.md that are listed below, unattended, tonight.
NOT authorized: GPU jobs or any training, any test-set use or TEST_LEDGER change, COM ports / flashing / hardware, deletes or overwrites, git commits, uploads, changes to the FSM, approved model, thresholds or datasets.

## First (every session)
Read AGENTS.md, PROJECT_PLAN.md, PROJECT_STATE.md (last checkpoint), the end of PROJECT_LOG.md, review/plan_W9/PLAN_W9_DRAFT.md. Check files against the checkpoint. If the supervisor changes from the 22/11 meeting are written at the end of PLAN_W9_DRAFT.md, follow them over this list.

## Tasks (one at a time; if one fails, record it and continue with the next independent one)
1. P1.1 - Read-only audit of the false-positive town (79 % of pothole FPs, source review/stage59/RESULTS.md): find the town and its images, per-place AP table on CARD VAL only, a sample of 50 images with labels and predictions for Ahmed to check by eye. Output: review/stage61/ (new folder). No new model inference on test data; reuse existing prediction files, or run inference on VAL only only if it needs no GPU job (otherwise stop and write what a visible .bat would need).
2. P2.2 - Fix the latent `esp_to_laptop_us` issue in the laptop link code (first read where it is used and describe the problem in review/stage61/ESP_US_NOTE.md). FSM unchanged. Add a test and run tests/. If the fix needs a protocol change, stop and write the options.
3. P3.1 - Read-only analysis of runs/demo_esp/esp_link_20261121-204656 and -204912: time from last command to LINK_LOST STOP. Add software fault-injection tests (stream, sensor, link loss) for the laptop side and the existing simulator. Label results "simulation, not a physical pass".
4. P4.1 - Tracker module behind the existing interface, tests on recorded permitted video already on disk. Verify the candidate tracker exists in the installed Ultralytics version before using it; fallback simple IoU tracker. No quality thresholds invented.
5. P5.1 - IMU pipeline skeleton (windows, features, classifier, confusion matrix; classes bump / pothole / smooth) tested on synthetic data only unless a public dataset is already on disk. Mark synthetic results as not evidence for A6.
6. P6.1 - Camera calibration script + dry run with a checkerboard image set only if images already exist; do not open the webcam or any device. Otherwise write the script and its test with synthetic data.
7. P7.2 - New corrected copy of the wiring notes (do not overwrite WIRING.md): fix "Only the DevKit has arrived" (correct: nothing arrived). Power budget table with datasheet numbers, source next to each; "not found" if missing.
8. P8.3 - Inventory against the previous one; list stale paths, duplicates, incomplete artifacts; propose cleanup in a file only. Exclude secrets.h from all output.

## Rules while running
- Every number has its source file; unknown = "not found". No invented numbers, no success percentages.
- New outputs in new files/folders only. Routine reading/searching/running existing tests may go to the routine-worker (Haiku); spot-check every number it returns.
- Use verification-before-completion before saying a task is done: run the check, open the file.
- After each task: append a short dated entry to PROJECT_LOG.md. At the end: checkpoint in PROJECT_STATE.md and a morning summary in review/MORNING_2026-11-22.md (what finished, what failed, what needs Ahmed).
- Each plan or failure note includes a ready fallback.
- Talk to Ahmed in short Egyptian Arabic; project files in simple English.
