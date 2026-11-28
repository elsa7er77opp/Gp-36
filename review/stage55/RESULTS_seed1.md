# Stage 55b — Seed repeat (seed 1) of the 3-architecture comparison: RESULTS

Written 2026-11-21 by Claude, from existing output files only (read-only). Run authorized by Ahmed (PROJECT_LOG 2026-11-21 06:15). Claude launched it in a visible window from `bat/run_card_F2_fair_compare_seed1_visible.bat` at 06:20:23, after Stage 59 ended. The reading rule was written in STATUS ("Stage 55b") before launch.

## Protocol
- Identical to seed 0 (`review/stage55/RESULTS.md`) except `seed=1` and run names `card_coco_{v8n,11n,v8s}_s1`. Confirmed in each `runs/card_coco_*_s1_train.log` trainer line: `seed=1`, `imgsz=640`, `epochs=15`, `data=data\road_hazards_card_add\data.yaml`, start weights `weights\yolov8n.pt` / `yolo11n.pt` / `weights\yolov8s.pt`.
- Evaluation: `best.pt` → `yolo val` on `data/road_hazards_card_v4/data.yaml` **split=val** (CARDVAL: 2,135 images, 2,428 boxes), imgsz 640, batch 8 (bat line 40). **No test set read.**
- All three completed: `.done` markers, no `.failed`, no Traceback/Error in the train logs.

| Run | START | END | Wall (training) | Ultralytics "epochs completed in" |
|---|---|---|---|---|
| card_coco_v8n_s1 | 06:20:24 | 07:09:41 | 49 m 17 s | 0.806 h |
| card_coco_11n_s1 | 07:10:58 | 08:07:05 | 56 m 07 s | 0.920 h |
| card_coco_v8s_s1 | 08:08:20 | 09:03:04 | 54 m 44 s | 0.898 h |

Source: `runs/card_coco_*_s1_time.txt`, `_train.log`. The s1 runs were about 35–45 % faster than s0 (1.37–1.64 h). A likely reason is that the disk caches built during s0 were reused, but this was not measured.

## Seed 1 results (CARDVAL, imgsz 640; source `runs/card_coco_*_s1_CARDVAL.txt`)
| Model | AP50 pothole | AP50 speed_bump | mAP50 | mAP50-95 | P | R | inference ms (val, batch 8) |
|---|---|---|---|---|---|---|---|
| YOLOv8n | 0.652 | 0.700 | 0.676 | 0.411 | 0.704 | 0.616 | 2.9 |
| YOLO11n | 0.655 | 0.654 | 0.655 | 0.388 | 0.680 | 0.646 | 3.4 |
| YOLOv8s | 0.676 | 0.671 | 0.673 | 0.427 | 0.695 | 0.654 | 5.8 |

## Seed 0 vs seed 1 (seed 0 from `runs/card_coco_*_s0_CARDVAL.txt` via `review/stage55/RESULTS.md`; mean and range computed by Claude)
| Model | Metric | seed 0 | seed 1 | mean | range (points) |
|---|---|---|---|---|---|
| YOLOv8n | mAP50 | 0.649 | 0.676 | 0.6625 | 2.7 |
| | AP50 pothole | 0.644 | 0.652 | 0.648 | 0.8 |
| | AP50 speed_bump | 0.653 | 0.700 | 0.6765 | 4.7 |
| YOLO11n | mAP50 | 0.683 | 0.655 | 0.669 | 2.8 |
| | AP50 pothole | 0.656 | 0.655 | 0.6555 | 0.1 |
| | AP50 speed_bump | 0.710 | 0.654 | 0.682 | 5.6 |
| YOLOv8s | mAP50 | 0.691 | 0.673 | 0.682 | 1.8 |
| | AP50 pothole | 0.677 | 0.676 | 0.6765 | 0.1 |
| | AP50 speed_bump | 0.706 | 0.671 | 0.6885 | 3.5 |

## Reading (rule frozen in STATUS "Stage 55b" before launch: 2-seed mean, < 2 points mAP50 = no clear difference; fragile if the seed range ≥ the between-model difference)
| Pair | Δ mean mAP50 | Under the 2-point rule | Seed-0 conclusion | Holds? |
|---|---|---|---|---|
| YOLOv8s − YOLO11n | +1.3 points | no clear difference (fragile: ranges 1.8 / 2.8 ≥ 1.3) | no clear difference | **Yes** |
| YOLO11n − YOLOv8n | +0.65 points | no clear difference (fragile: ranges 2.8 / 2.7) | 11n > v8n (+3.4) | **No** |
| YOLOv8s − YOLOv8n | +1.95 points | no clear difference, just under 2 (fragile) | v8s > v8n (+4.2) | **No** |

- **The seed-0 conclusion "11n > v8n" does not survive the seed repeat.** In seed 1 the order is reversed: v8n 0.676 > v8s 0.673 > 11n 0.655. With two seeds, all three models are within 2 points of each other on mean mAP50.
- The seed-to-seed range of mAP50 for a single model (1.8–2.8 points) is larger than the ±1 point assumed in the Stage 55 plan (from the W7 review). Under this time-reduced recipe the 2-point threshold is about the size of seed noise.
- Per class (descriptive): pothole AP50 is very stable across seeds for 11n and v8s (range 0.1) and v8s is highest on both seeds (0.677 / 0.676). Most of the instability is in speed_bump (range 3.5–5.6 points).
- Updated answer for the supervisor's task "Compare YOLO11n with 2 models": with 2 seeds under identical 640 px / 15-epoch training from COCO, YOLOv8n, YOLO11n and YOLOv8s **cannot be separated** on CARD validation (mean mAP50 0.6625 / 0.669 / 0.682). YOLO11n reaches this level with the fewest parameters (2.6 M vs 3.0 M and 11.1 M, from the s0 train logs).

## Limits
- Two seeds only; the ranges are min–max of 2 values, not a standard deviation.
- Same limits as seed 0: 640 px / 15 epochs, so not comparable with `card_C_11n_tgt_s0` (0.738). Validation only, nothing about A1 (≥0.90 per class on an independent test).
- This does not change the approved/default hazard model or any config.
