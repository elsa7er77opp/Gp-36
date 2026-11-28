# Stage 62 - Experiment proposals (not run, need Ahmed's approval)

> **Owner update 2026-11-23:** Ahmed does not want model fusion. **E4 is cancelled.** Work targets one improved YOLO model. Queue: E1, then E2, from `bat/run_stage62_yolo_E1_E2_queue_visible.bat` (estimated about 8.9 h from the 4.45 h baseline). E2 data is now built from CARD v4 TRAIN crops because CARD raw has no extra frames (15,368 raw = 15,368 in v4): `data/incoming_2026-11-23/card_train_bg_crops/`. E2 accept rule: pothole >= 0.770 and speed_bump >= 0.716 on CARDVAL. False alarms on a hazard-free val set are not measured yet.

Baseline: `card_C_11n_tgt_s0`, CARD v4 place-held-out val, Ultralytics: pothole 0.750, speed_bump 0.726 (`runs/card_C_11n_tgt_s0_CARDVAL.txt`). Evidence: `review/stage62/ERROR_ANALYSIS.md`.

Rules for all: selection on val only, no test use, A1 unchanged (each class AP50 >= 0.90 on an independent protected set). A val pass does not close A1. Repeated selection on this val set makes it optimistic. Before a run, the accept rule goes into STATUS. Accept rules below are proposals.

Ranked by expected gain per GPU hour. Hours for training use the measured baseline: 16,013.5 s = 4.45 h for this recipe (`runs/detect/card_C_11n_tgt_s0/results.csv`). They are estimates for new runs.

| Rank | Experiment | GPU h | Launcher |
|---|---|---|---|
| 1 | E4 WBF of two existing models | 0 (CPU) | Ready |
| 2 | E1 scale augmentation for bumps | about 4.45 | Ready |
| 3 | E2 hazard-free and hard-negative images | about 4.45 + data build | Needs data approval |
| 4 | E3 pod-viewpoint augmentation | not estimated | Blocked on deck height and footage |

## E4 - WBF on saved val predictions
- **Hypothesis:** two models make partly different errors, so fusion raises AP.
- **Data/split:** saved CARD v4 val predictions of `card_C_11n_tgt_s0` (960) and `card_coco_v8s_s0` (640), both trained on card_add.
- **Metric:** per-class AP50 with `tools/stage62_score_preds.py`. Baseline by the same scorer: pothole 0.754, speed_bump 0.752 (`review/stage62/dryrun_score_baseline_val.json`).
- **Proposed accept:** both classes >= baseline by this scorer, and at least one +0.01.
- **Risk:** two models raise latency, so A2/A3 must be re-measured.
- **Backup:** keep the single model.
- **Launcher:** `bat/run_stage62_E4_wbf_val_visible.bat`

## E1 - Scale augmentation (one change: scale 0.5 -> 0.9)
- **Hypothesis:** bump misses come partly from the train/val scale gap (median sqrt-area 0.085 vs 0.150).
- **Data/split:** existing card_add train, CARD v4 val. No data change.
- **Metric:** Ultralytics CARDVAL per-class AP50, P, R.
- **Proposed accept:** speed_bump >= 0.746 (+0.02) and pothole >= 0.740 (-0.01).
- **Risk:** stronger scaling may hurt small potholes. One seed cannot separate small gains from noise.
- **Backup:** if bump gains but pothole falls, test scale 0.7. If no gain, drop the scale hypothesis and go to E2.
- **Launcher:** `bat/run_stage62_E1_scale_visible.bat`, config `configs/stage62_E1_scale09.yaml`

## E2 - Hazard-free and hard-negative images
- **Hypothesis:** pothole background FPs fall when training sees clean road, manholes, patches, shadows and wet road.
- **Data:** first, hazard-free frames from CARD raw **train places only** (availability not checked). Then Vilnius/work-vw866 manhole images after full export and label QA.
- **Split protocol:** whole sequences stay on one side; leak check against train/val/test before use.
- **Metric:** CARDVAL AP50 plus **a new hazard-free val set** from val places, to report false alarms per image. Current val cannot measure this.
- **Proposed accept:** pothole >= 0.770, speed_bump >= 0.716, and lower false alarms per image on the new set.
- **Risk:** too many negatives can reduce recall.
- **Backup:** cap negatives at a fixed share of train and compare two shares.
- **Needs:** approval to change the training dataset and to define the hazard-free val set.

## E3 - Pod-viewpoint augmentation
- **Hypothesis:** homography warps toward the pod viewpoint reduce the domain gap.
- **Blocked:** deck height is unknown and no pod footage exists to validate it.
- **Backup:** use `OWN_DATA_PROTOCOL.md`, then fine-tune on own train sequences and evaluate on separate own sequences.

## Bigger backbone or resolution: not proposed now
The error analysis does not single this out. Earlier 640 px results show v8s and 11n without a clear difference (`review/stage55/RESULTS.md`). Revisit after E1 and E2.
