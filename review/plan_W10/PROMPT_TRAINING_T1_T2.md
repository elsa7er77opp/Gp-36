# PROMPT — Claude Code: two detector training runs T1 (evening) and T2 (overnight), same method as Stage 62
Start AFTER the three lanes (CAD v5.1, MATLAB, IMU) are finished and reported, or earlier if they are CPU-only and the GPU is free.
Read first: review/stage62/RESULTS_E1_E2_2026-11-23.md, review/stage62/ROUND2_QA_2026-11-23.md, review/stage62/ERROR_ANALYSIS.md, review/clean_r2/STATUS_for_claude.md (Stage 62 sections), bat/run_stage62_yolo_E1_E2_queue_visible.bat, review/metrics_r3/TEST_LEDGER.csv. Skills: ahmed-core-rules, usage-saver, routine-to-haiku, systematic-debugging, verification-before-completion, senior-computer-vision.

## Owner approval (Ahmed, chat 2026-11-26 18:48) — exact scope
APPROVED: build two NEW training-data variants (new folders only) and run exactly two YOLO11n training runs, T1 then T2, as ONE visible queue .bat. Because Ahmed will be away/asleep, Claude Code itself may START that visible .bat (a visible console window, never a hidden job); record this as a one-time exception to "Ahmed starts the .bat himself", limited to these two runs. Evaluate on CARD v4 place-held-out VALIDATION only.
NOT APPROVED: any test-set use; replacing the approved model or editing perception/config*.yaml; changing CARD v4 / existing datasets, splits or labels; more than these two runs; resume of other runs; deletes.

## Why these two (diagnosis from ERROR_ANALYSIS.md, val)
- speed_bump: largest loss = missed bumps (recall ceiling 0.795) -> T1 adds bump data not in CARD v4 train.
- pothole: largest loss = background false positives -> T2 adds pothole images plus real hazard-free road images.
- Stage 62 lesson: no more augmentation/negative-crop variants on the same data; only NEW data.

## Data variants (build, verify, then freeze; same 958x960 letterbox style as vilnius_clean)
D1 = CARD v4 train + Speed Bump v15 (data/incoming_2026-11-23/rf_speedbump_v15/; QA: 0 CARD v4 hits, 0 protected-eval hits; 1,692 images, Speed-Bump 1,076 boxes, Rumble Strip 691 boxes).
 - Map Speed-Bump -> speed_bump. Rumble Strip is NOT a speed bump: EXCLUDE every image that contains a Rumble Strip box (do not keep it as an unlabeled negative). Report counts.
 - Near-duplicate groups (dHash <= 4): keep one image per group.
D2 = (D1 if T1 is ACCEPTED, else CARD v4 train) + HRP4K present images (data/incoming_2026-11-23/hrp4k/, 4,086 images, pothole 4,748 boxes, 1,389 hazard-free).
 - Remove the 2 near matches to the protected val and their whole near-duplicate groups; keep one image per near-duplicate group; resize/letterbox 3840x2160 -> 958x960 consistently, drop boxes that become smaller than the smallest box size present in CARD v4 train (report the threshold and count).
 - Keep the hazard-free images as negatives (empty label files).
Before training, for each variant: leak check vs CARD v4 val + all protected eval/test sets (exact + dHash), label format check, class counts, image counts, contact sheet of 50 random images; write data YAML in configs/ (new files).

## Training protocol (identical to E1/E2 except the data)
YOLO11n, start weights runs/detect/v3b_C_11n_960_s0_r2/weights/best.pt, 35 epochs, imgsz 960, batch 8, seed 0, same hyperparameters as card_C_11n_tgt_s0. Names: card_C_11n_tgt_sb15_s0 (T1), card_C_11n_tgt_hrp_s0 (T2). Eval: Ultralytics yolo val on best.pt, CARD v4 place-held-out val, saved to runs/<name>_CARDVAL.txt.

## Accept rules — write them into review/clean_r2/STATUS_for_claude.md BEFORE launching (baseline pothole 0.750, speed_bump 0.726)
- T1 accept: speed_bump >= 0.746 AND pothole >= 0.740.
- T2 accept: pothole >= 0.770 AND speed_bump >= (T1 bump - 0.010 if T1 accepted, else 0.716).
- Single seed: a pass is "candidate", not proof; a follow-up seed is proposed, not run. No accepted run replaces the approved model without Ahmed.
- Report per class AP50, P, R, all; time; image counts; failure analysis (did bump recall / pothole precision move as hypothesised?).

## Execution
One visible queue .bat in bat/ (copy the style of run_stage62_yolo_E1_E2_queue_visible.bat): build-check D1 -> T1 -> eval T1 -> decide D2 base by the T1 rule -> build-check D2 -> T2 -> eval T2. Log start/end times to runs/<name>_time.txt. Check disk before each step (drive ~92 % full, 66 GB free): stop and report if < 20 GB. If a step fails: stop the queue at that step, debug systematically, report; do not improvise a different experiment.
Deliver review/stage62/RESULTS_T1_T2_2026-11-26.md + append PROJECT_LOG.md, PROJECT_STATE.md, STATUS_for_claude.md, and the morning summary in short Egyptian Arabic. A1 remains open regardless (val is not the independent set).

## ADDENDUM 2026-11-26 19:3x (Claude chat) — disk space (MANDATORY)
Measured: every Ultralytics disk-cache file for a 958x960 image is 2,759,168 bytes. E1/E2 left 11,434 .npy in data/road_hazards_card_v4/images/train (~31.5 GB) and 657 in card_add (~1.8 GB). D1 (~13k images) with cache=disk would add ~36 GB and D2 more, while only ~66 GB were free on 26/11. Therefore:
- Train T1 and T2 with cache=False (or cache="ram" only if free RAM is clearly enough; state which). Caching does not change the data or the math; record the setting in the run notes as the only non-data difference from E1/E2.
- Do NOT create .npy caches in the new data folders. Check free space before each step; stop at < 20 GB.
- Cleanup of existing caches/archives is handled separately by Ahmed's decision; do not delete anything yourself.
