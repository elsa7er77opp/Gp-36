# Stage 59 — Error analysis of `card_C_11n_tgt_s0` on CARD validation: RESULTS

Written 2026-11-21 (Africa/Cairo) by Claude, from existing output files only (read-only). Run authorized by Ahmed (PROJECT_LOG 2026-11-21 06:15). Claude launched it in a visible window from `bat/run_eval_H_error_analysis_visible.bat`: START 06:15:19, END 06:19:23 (`runs/error_analysis/stage59_time.txt`). Inference only, **CARD v4 val only**, no test set read.

## Setup
- Model `runs/detect/card_C_11n_tgt_s0/weights/best.pt` (sha256 prefix `1b4e4082b543`), imgsz 960. Data `data/road_hazards_card_v4` split `val`: 2,135 images, 18 recording sequences. Source: `runs/error_analysis/tgt_s0_val/summary.json`, `per_sequence.csv`.
- Matching (`tools/error_analysis.py`): predictions with conf ≥ 0.25 are matched greedily by confidence to same-class GT at IoU ≥ 0.5 (TP).
  - A prediction overlapping a GT box of the *other* class at IoU ≥ 0.5 counts as **confused_as** (counted against the predicted class's precision; the GT stays FN).
  - Anything else counts as FP.
  - This is a single operating point (conf 0.25), unlike the threshold-free mAP below.

## Per class (source `runs/error_analysis/tgt_s0_val/summary.json`)
| Class | GT | TP | FP | confused_as | FN | Precision | Recall |
|---|---|---|---|---|---|---|---|
| pothole | 1,240 | 887 | 416 | 0 | 353 | 0.681 | 0.715 |
| speed_bump | 1,188 | 771 | 123 | 14 | 417 | 0.849 | 0.649 |

- Precision = TP / (TP + FP + confused_as). Recall = TP / GT. Checked by hand: 887/1303 = 0.681, 887/1240 = 0.715, 771/908 = 0.849, 771/1188 = 0.649.
- The 14 confusions are speed_bump predictions on pothole GT, all in `Germany-Batch2__bibi_night_3` (`per_sequence.csv`).
- Ultralytics val on the same model/split (`runs/erran_tgt_s0_CARDVAL_plots.txt`, imgsz 960):

| | P | R | mAP50 | mAP50-95 |
|---|---|---|---|---|
| all | 0.770 | 0.675 | 0.738 | 0.487 |
| pothole | 0.692 | 0.717 | 0.750 | 0.555 |
| speed_bump | 0.849 | 0.634 | 0.726 | 0.418 |

  These match the earlier CARDVAL result (0.738).
- Confusion matrix (stays on this laptop): `runs/detect/erran_tgt_s0_CARDVAL_plots/confusion_matrix.png`, normalized `runs/detect/erran_tgt_s0_CARDVAL_plots/confusion_matrix_normalized.png`. PR/F1 curves are in the same folder.
- The 16 worst images (drawn boxes): `runs/error_analysis/tgt_s0_val/examples/`.

## 10 worst sequences by FN + FP (source `runs/error_analysis/tgt_s0_val/per_sequence.csv`)
| # | Sequence | Images | Pothole TP / FP / FN (GT) | Speed_bump TP / FP / FN (GT) | FN+FP |
|---|---|---|---|---|---|
| 1 | Italy__avetrana_1 | 428 | 390 / 205 / 98 (488) | 22 / 17 / 0 (22) | 320 |
| 2 | Germany-Batch2__bibi_night_7 | 127 | 0 / 2 / 0 (0) | 1 / 29 / 173 (174) | 204 |
| 3 | Italy__monte_1 | 239 | 28 / 45 / 29 (57) | 141 / 16 / 45 (186) | 135 |
| 4 | Germany-Batch2__bibi_night_4 | 105 | 86 / 23 / 96 (182) | 0 / 0 / 0 (0) | 119 |
| 5 | Italy__avetrana_4_highspeed | 163 | 193 / 66 / 42 (235) | 0 / 2 / 0 (0) | 110 |
| 6 | Italy__avetrana_3 | 172 | 140 / 58 / 25 (165) | 18 / 12 / 0 (18) | 95 |
| 7 | Germany-Batch2__BiBi1_cam1_contaminated | 90 | 0 / 0 / 0 (0) | 10 / 0 / 80 (90) | 80 |
| 8 | Germany-Batch2__bibi_night_3 | 38 | 0 / 1 / 36 (36) | 0 / 10 / 2 (2) | 49 (+14 confused_as) |
| 9 | Germany-Batch2__Bibi1 | 154 | 0 / 7 / 0 (0) | 114 / 1 / 40 (154) | 48 |
| 10 | Germany-Batch2__Korntal1 | 137 | 0 / 0 / 0 (0) | 116 / 20 / 21 (137) | 41 |

FN+FP is computed by Claude from the per-sequence columns (pothole_fp + pothole_fn + speed_bump_fp + speed_bump_fn). Confusions are shown separately.

## Grouped by sequence name (Claude's sums from `per_sequence.csv`; groups are by name only)
| Group (sequences) | Images | Pothole recall | Speed_bump recall | Pothole FP | Speed_bump FP |
|---|---|---|---|---|---|
| Day (12 sequences, no "night"/"contaminated" in the name) | 1,606 | 801/1,022 = 0.784 | 596/753 = 0.792 | 390 | 82 |
| Night (`bibi_night_3/4/6/7`) | 367 | 86/218 = 0.394 | 96/273 = 0.352 | 26 | 39 (+14 confused) |
| Contaminated lens (`BiBi1/BiBi2_cam1_contaminated`) | 162 | — (no pothole GT) | 79/162 = 0.488 | 0 | 2 |

The sums match the totals in summary.json (GT 1,240 / 1,188; pothole FP 416; speed_bump FN 417).

## Findings (plain English)
1. **Night is the largest recall gap.** Recall at night is 0.394 (pothole) and 0.352 (speed bump), against about 0.78–0.79 by day. It is not uniform: `bibi_night_6` finds 95 of 97 bumps, while `bibi_night_7` finds 1 of 174 and `bibi_night_3` finds 0 of 36 potholes. Something specific to those recordings (lighting, bump type or camera exposure) matters more than "night" as such. This is not inspected yet.
2. **Pothole false positives are concentrated in Avetrana (Italy).** 329 of the 416 pothole FPs (79 %) come from the three `avetrana` sequences. These are also the sequences with the most pothole GT. The FPs could be real defects that aren't labelled, patches or cracks that look like potholes, or boxes that miss IoU 0.5 on large irregular potholes. The images were not reviewed, so the cause is open. The worst-image examples (13 of the 16 are Avetrana, by file name in `examples/`) are the place to look.
3. **A contaminated lens can disable bump detection, but not always.** `BiBi1_cam1_contaminated` finds 10 of 90 bumps; `BiBi2_cam1_contaminated` finds 69 of 72. A dirty lens is a real failure mode for the pod camera; a lens-cleanliness or image-quality check would be a sensible safety input. That is a suggestion only.
4. **Speed bumps are missed more than they are falsely reported.** The model is conservative on bumps: precision 0.849, recall 0.649. 260 of the 417 bump FNs come from night and contaminated sequences (177 + 83).
5. **Class confusion is rare:** 14 cases in total, all in one night sequence. The pothole-vs-bump distinction is not the main problem; detection itself is.

## Limits
- Validation only. CARDVAL is the split this model was selected on (`perception/config_card_candidate_laptop.yaml`: "selected by CARD place-held-out validation"), so it is not an independent estimate. Nothing here addresses A1 (≥0.90 per class on an independent test).
- One operating point (conf 0.25, IoU 0.5). Groups are inferred from sequence names, not from metadata. Causes in findings 1–3 are hypotheses until the example images are inspected.
- No "parking-lot bump" grouping is possible from these files: sequence names do not mark the scene type.
