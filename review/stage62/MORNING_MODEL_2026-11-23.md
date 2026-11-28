# Morning report - Model lane (2026-11-23)

**A1 is still open.** Baseline: `card_C_11n_tgt_s0`, CARD v4 place-held-out val, Ultralytics: pothole 0.750, speed_bump 0.726 (`runs/card_C_11n_tgt_s0_CARDVAL.txt`). No training or test evaluation was run, and no dataset, label, split, model, threshold or existing config was changed.

## Done
| Item | Label | Evidence |
|---|---|---|
| Inventory of data, weights, tools | tested (read-only) | below and `ERROR_ANALYSIS.md` |
| Val error analysis from saved predictions | tested | `ERROR_ANALYSIS.md`, `error_analysis/error_analysis.json` |
| Data search and 120-image sample audit | tested, labels unverified | `DATA_CANDIDATES.md`, `candidates/` |
| 4 experiment proposals | proposal | `EXPERIMENT_PROPOSALS.md` |
| Own-data protocol | draft | `OWN_DATA_PROTOCOL.md` |
| Launchers E4 and E1 | dry-run only: paths and config load | `bat/run_stage62_E4_wbf_val_visible.bat`, `bat/run_stage62_E1_scale_visible.bat`, `configs/stage62_E1_scale09.yaml` |

## Main findings (val, diagnostic protocol)
1. **Pothole:** background false positives are the largest loss. Removing them would lift AP from 0.752 to 0.916 (oracle upper bound).
2. **Speed bump:** missed bumps are the largest loss. Recall ceiling is 0.795; the missed-GT oracle gives 0.902. Val bumps are larger than train bumps (median sqrt-area 0.150 vs 0.085).
3. **Data gap:** CARD v4 train and val contain **no hazard-free images**, so current val cannot measure false alarms on clean road.
4. **Camera height:** 160 mm is above the plate, not the ground. With the v5 interface, H = deck + 175 mm, and deck height is unknown.
5. Thresholds cannot close A1, because they do not raise AP50.

## Blockers
- Full external download and label QA need a Roboflow API key or a manual export.
- The viewpoint experiment needs deck height and pod-camera footage.
- Avetrana 50-image check is still open, so some pothole "FPs" may be missing labels.
- This script's bump AP differs from Ultralytics by 0.021 (0.747 vs 0.726), unexplained. Official comparisons use Ultralytics.

## Owner update
Ahmed cancelled fusion (E4) and asked for one improved YOLO model. E1 and E2 are prepared as one queue, estimated at about 8.9 h GPU from the 4.45 h baseline. E2 uses 1,200 hazard-free crops from CARD v4 train (`data/incoming_2026-11-23/card_train_bg_crops/`). A 60-image QA sheet showed no obvious hazard at thumbnail size, which does not rule out unlabelled ones.

## One next action
Ahmed double-clicks `bat\run_stage62_yolo_E1_E2_queue_visible.bat`.
