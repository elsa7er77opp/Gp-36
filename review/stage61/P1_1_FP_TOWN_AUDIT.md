# P1.1 - Audit of the pothole false-positive town (Avetrana, Italy) - CARD v4 VAL only

Written 2026-11-22 (overnight) by Claude Code. Read-only on data and labels. No test set read; no GPU job.
New inference was needed because Stage 59 saved counts only, not boxes (`runs/error_analysis/tgt_s0_val/per_image.csv`).
It ran on **CPU** (`device=cpu`), VAL only, with `tools/stage61_place_audit.py` (refuses any 'test' path).
Run settings and time: `review/stage61/audit/run_info.json` (2,135 images, 282.9 s inference). Log `review/stage61/audit_run.log`.

Model `runs/detect/card_C_11n_tgt_s0/weights/best.pt` (sha256 prefix `1b4e4082b543`, same as Stage 59), imgsz 960,
conf 0.001 / NMS IoU 0.7 / max_det 300. AP50 = greedy match by confidence at IoU >= 0.5, 101-point interpolation.

## 1. The town and its images
- Source of the 79 %: `review/stage59/RESULTS.md` (329 of 416 pothole FPs at conf 0.25 in the three `avetrana` sequences).
- Avetrana images: **763 in val** (`avetrana_1` 428, `avetrana_3` 172, `avetrana_4_highspeed` 163; `per_sequence.csv`),
  **0 in train** (file-name count in `data/road_hazards_card_v4/images/train`). Test folder not opened.
- Avetrana holds 888 of the 1,240 val pothole GT boxes (`ap_per_place.csv`).

## 2. Sanity check against Ultralytics val
| | this script (`audit/ap_all.csv`) | `yolo val` (`runs/erran_tgt_s0_CARDVAL_plots.txt`) |
|---|---|---|
| pothole AP50 | 0.752 | 0.750 |
| speed_bump AP50 | 0.747 | 0.726 |
Speed_bump differs by 0.021. Likely causes: different matching routine and rectangular batching in Ultralytics
(not checked further). Use the table below for **relative** comparison between places, not as a replacement
for the official number.

## 3. Per-place AP50, CARD VAL (source `review/stage61/audit/ap_per_place.csv`; per sequence in `ap_per_sequence.csv`)
| Place | Images | Pothole GT | Pothole AP50 | Speed_bump GT | Speed_bump AP50 |
|---|---|---|---|---|---|
| Germany-Batch2 bibi (incl. night, contaminated) | 683 | 218 | 0.534 | 589 | 0.596 |
| Germany-Batch2 korntal | 137 | 0 | n/a | 137 | 0.918 |
| Germany-Batch2 speedbump | 1 | 0 | n/a | 1 | 0.995 (1 image) |
| **Italy avetrana** | 763 | 888 | **0.831** | 40 | 0.901 |
| Italy carmiano | 312 | 77 | 0.780 | 235 | 0.890 |
| Italy monte | 239 | 57 | 0.407 | 186 | 0.892 |
"Place" = region + first word of the sequence name (grouping by name only, as in Stage 59).

## 4. What kind of false positives (source `review/stage61/audit/fp_breakdown.csv`, conf >= 0.25)
| Place | Class | best IoU with a same-class GT = 0 | 0-0.1 | 0.1-0.3 | 0.3-0.5 | total |
|---|---|---|---|---|---|---|
| Italy avetrana | pothole | 301 | 6 | 7 | 15 | 329 |
(all places in the csv)

## 5. Findings
1. Avetrana has the **highest** pothole AP50 of all places (0.831 vs 0.752 overall). Its many FPs come with many GT:
   it holds 72 % of the val pothole GT (888 / 1,240) and 79 % of the pothole FPs. So it is not a town where the
   model fails; it is the town that dominates the pothole val set.
2. **301 of 329 (91 %)** Avetrana pothole FPs do not touch any pothole GT box (IoU 0). So they are not mostly
   "right pothole, box too loose" errors. They are detections on road areas without a label: either unlabelled
   real potholes or look-alikes (patches, cracks, shadows). Only 15 are near-misses (IoU 0.3-0.5).
3. My own look at 2 of the 50 drawn images (`00_...` and `25_...`): the FP boxes sit on cracked / patched asphalt
   near a labelled pothole. This is an impression from 2 images, not a verdict; Ahmed's check decides.
4. Weakest places for potholes are **monte (0.407)** and **bibi (0.534, mostly night: `bibi_night_3` 0.110)**.
   For speed bumps: `bibi_night_7` 0.038, `BiBi1_cam1_contaminated` 0.261, `carmiano_3` 0.394 (`ap_per_sequence.csv`).

## 6. For Ahmed: 50-image check
- Folder: `review/stage61/audit/sample50/` (50 drawn images, stays on the laptop). GT green, TP blue, FP red with confidence.
- Picked with seed 61 from the 250 Avetrana val images that have >= 1 pothole FP at conf >= 0.25.
- Fill column `ahmed_verdict` in `review/stage61/audit/sample50/sample50.csv` (please save as a copy, e.g.
  `sample50_ahmed.csv`): unlabelled_pothole / patch_or_crack / box_too_small_or_big / shadow_or_other / label_ok_model_wrong.

## 7. Next step and fallback
- If most FPs are **unlabelled potholes**: label fixing is a dataset change -> needs Ahmed's approval; then the
  val number would change, so record it as a new val version.
- If most are **patches/cracks**: hard-negative images (P1.2 candidate) - training needs approval.
- Fallback if the images do not show a clear cause: send 10 of the 50 to the supervisor with the question
  "should cracked/patched asphalt count as pothole?" and keep the current labels until he answers.

## Limits
Validation only; CARDVAL was used to select this model, so it is not independent. Nothing here addresses A1.
One model, one seed. FP counts at one operating point (conf 0.25).
