# Stage 62 - Error analysis on validation (2026-11-23)

**Status: tested on saved VAL predictions. Diagnostic only, not an A1 result.** No training, no new inference, no test-set evaluation.

- Model: `runs/detect/card_C_11n_tgt_s0/weights/best.pt`
- Dataset/split: CARD v4 val, place-held-out, 2,135 images (`data/road_hazards_card_v4`)
- Predictions: `review/stage61/audit/preds_val.csv` (imgsz 960, conf 0.001, NMS 0.7, CPU)
- Protocol: greedy same-class match at IoU 0.5, 101-point AP
- Script/output: `tools/stage62_error_analysis.py`, `review/stage62/error_analysis/error_analysis.json`

**Official baseline stays the Ultralytics result** (`runs/card_C_11n_tgt_s0_CARDVAL.txt`): mAP50 0.738, pothole 0.750, speed_bump 0.726. This script gives pothole 0.752, speed_bump 0.747. The 0.021 bump difference is not explained, so use these AP values for comparing error types only.

## Ranked causes (hypotheses backed by val evidence)

| Rank | Class | Hypothesis | Evidence |
|---|---|---|---|
| 1 | pothole | Background false positives are the main loss | AP 0.752 -> 0.916 if background FPs are removed (oracle). Localization oracle gives only 0.765, missed-GT oracle 0.795 |
| 2 | both | Training has almost no hazard-free images, and val has none | Empty-label images: CARD v4 train 0 of 11,434, val 0 of 2,135, card_add 103 of 657. **Val AP therefore cannot measure false alarms on clean road** |
| 3 | speed_bump | Missed bumps are the main loss | Recall ceiling at conf 0.001 is 0.795. AP 0.747 -> 0.902 with the missed-GT oracle, 0.845 with the localization oracle, 0.783 with the background oracle |
| 4 | speed_bump | Scale gap between train and val | Median sqrt(box area/image area): train 0.085, val 0.150. Median height: train 0.029, val 0.053 |
| 5 | both | Place-specific failure | Bump: bibi 0.596 (589 of 1,188 GT), other places with >=100 GT 0.89-0.92. Pothole: monte 0.407, bibi 0.534, carmiano 0.780, avetrana 0.831 |
| 6 | pothole | Some "FPs" may be unlabelled potholes | Not resolved. Ahmed's 50-image Avetrana check is still open (`review/stage61/audit/sample50/`) |

Oracle values are upper bounds for one error type. They do not add up and are not forecasts.

## Per-class detail

| Measure | Pothole | Speed bump |
|---|---|---|
| GT boxes | 1,240 | 1,188 |
| 95% interval, bootstrap over 18 sequences | 0.574-0.827 | 0.519-0.910 |
| At conf 0.25: P / R | 0.681 / 0.715 | 0.849 / 0.649 |
| TP / FP / FN at conf 0.25 | 887 / 416 / 353 | 771 / 137 / 417 |
| Best F1 on val | 0.701 at conf 0.35 | 0.736 at conf 0.25 |
| AP small / medium / large box | 0.784 / 0.694 / 0.388 (29 GT) | 0.929 (77 GT) / 0.652 / 0.805 |
| AP by image brightness: dim / normal / bright | 0.810 / 0.687 / no GT | 0.723 / 0.887 / 0.715 |

**Thresholds cannot close A1.** Changing a confidence threshold moves P and R but does not raise AP50. No threshold was changed.

The wide sequence intervals mean small AP changes between runs can be noise. Brightness bins are confounded with place.

## Viewpoint: important correction
The task brief describes the camera as about 16 cm above ground. In the CAD, 160 mm is **above the plate bottom** (`hardware/cad_v4/pod_cad.py:36`). With the v5 guide and rail neck, H = deck height + 175 mm (`hardware/cad_v5/POD_V5_NOTES.md`), with deck height unknown. `review/plan_W10/TOWER_HEIGHT_ANALYSIS.md:9` uses deck + 4 + 160 mm, which appears to count the plate twice, and sets a working target of 0.30-0.40 m. The viewpoint gap is still a first-class hypothesis, but **it cannot be measured or simulated correctly until the deck height is known and pod-camera footage exists.** No val image comes from the pod camera.
