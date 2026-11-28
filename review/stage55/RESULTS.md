# Stage 55 — Fair 3-architecture comparison on CARD validation: RESULTS

Written 2026-11-20 (Africa/Cairo) by Claude. Plan and reading rule frozen before any run: `review/clean_r2/STATUS_for_claude.md`, "Stage 55 — PLAN" (17:20) and "Stage 55 amendment" (18:15). Machine-readable copy: `review/stage55/stage55_results_CARDVAL.csv`.

## Protocol (as run)
- Launcher: `bat/run_card_F_fair_compare_visible.bat`, started by Ahmed. All three runs completed (`runs/card_coco_*_s0_train.done`; no `.failed` marker).
- Training: start weights COCO-pretrained (`weights/yolov8n.pt`, `yolo11n.pt`, `weights/yolov8s.pt`); data `data/road_hazards_card_add/data.yaml`; **imgsz 640, 15 epochs**, patience 15, batch 8, workers 4, cache disk, seed 0, deterministic. Identical for all three. Single seed.
- Evaluation: `best.pt` of each run, `yolo val` on `data/road_hazards_card_v4/data.yaml` **split=val** (CARDVAL, place-held-out, 2,135 images, 2,428 boxes: 1,240 pothole / 1,188 speed_bump), imgsz 640, batch 8. **No test set was read.**
- Software/hardware (from the train logs): Ultralytics 8.4.192, Python 3.12.10, torch 2.11.0+cu128, NVIDIA GeForce RTX 5050 Laptop GPU (8,124 MiB).

## Results (CARDVAL, imgsz 640)
| Model | AP50 pothole | AP50 speed_bump | mAP50 | mAP50-95 | P | R | Source |
|---|---|---|---|---|---|---|---|
| YOLOv8n (`card_coco_v8n_s0`) | 0.644 | 0.653 | 0.649 | 0.398 | 0.701 | 0.596 | `runs/card_coco_v8n_s0_CARDVAL.txt` |
| YOLO11n (`card_coco_11n_s0`) | 0.656 | 0.710 | 0.683 | 0.407 | 0.709 | 0.633 | `runs/card_coco_11n_s0_CARDVAL.txt` |
| YOLOv8s (`card_coco_v8s_s0`) | 0.677 | 0.706 | 0.691 | 0.437 | 0.736 | 0.653 | `runs/card_coco_v8s_s0_CARDVAL.txt` |

## Cost
| Model | Params (train summary) | GFLOPs (train) | Params / GFLOPs (fused, val) | Ultralytics ms/image: pre / inference / post | Epochs | Ultralytics train time | Wall time (bat stamps) |
|---|---|---|---|---|---|---|---|
| YOLOv8n | 3,011,238 | 8.2 | 3,132,950 / 8.6 | 4.9 / 3.7 / 3.3 | 15 | 1.433 h | 18:16:25 → 19:45:59 = 1 h 29 m 34 s |
| YOLO11n | 2,590,230 | 6.5 | 2,597,294 / 6.4 | 5.1 / 5.3 / 3.5 | 15 | 1.640 h | 19:47:40 → 21:27:49 = 1 h 40 m 09 s |
| YOLOv8s | 11,136,374 | 28.6 | 11,126,358 / 28.4 | 4.6 / 6.0 / 3.5 | 15 | 1.366 h | 21:29:28 → 22:53:00 = 1 h 23 m 32 s |

Sources: params/GFLOPs from `runs/card_coco_*_s0_train.log` ("summary" line after `Overriding model.yaml nc=80 with nc=2`; fused line at final validation, same as in the CARDVAL file); ms from the `Speed:` line of `runs/card_coco_*_s0_CARDVAL.txt`; "epochs completed in" from the train log; wall stamps from `runs/card_coco_*_s0_time.txt` (training only, the CARDVAL run follows after END).
- The fused YOLOv8n count printed by Ultralytics (3,132,950) is higher than its training count (3,011,238); both are reported exactly as printed, cause not investigated.
- Ultralytics ms are from batch-8 validation and are **not** deployment latency (single-frame pipeline latency is in `review/stage56_checks/latency_2026-11-20.md`).
- YOLOv8s trained in less wall time than both n-models despite ~3.5–4.4× the GFLOPs. This suggests the runs were limited by data loading/caching rather than GPU compute (v8n also built the disk caches first); this is an inference from the timings, not measured.

## Reading (frozen rule: single seed; a difference < 2 points mAP50 = "no clear difference")
- **YOLOv8s vs YOLO11n:** 0.691 vs 0.683 = +0.8 points mAP50 → **no clear difference**. YOLOv8s has 4.3× the parameters (11.1 M vs 2.6 M) and 4.4× the GFLOPs.
- **YOLO11n vs YOLOv8n:** 0.683 vs 0.649 = +3.4 points → YOLO11n clearly better under the rule, with fewer parameters (2.6 M vs 3.0 M).
- **YOLOv8s vs YOLOv8n:** 0.691 vs 0.649 = +4.2 points → YOLOv8s clearly better.
- Per class (descriptive; the frozen rule is defined on mAP50): speed_bump 11n 0.710 ≈ v8s 0.706, both above v8n 0.653; pothole v8s 0.677 > 11n 0.656 > v8n 0.644.
- Answer to the supervisor's task "Compare the YOLO11n with 2 models": under identical training from COCO, YOLO11n matches YOLOv8s within single-seed noise at about a quarter of its size, and beats YOLOv8n by 3.4 points mAP50.

## Limits — read before using these numbers
- **640 px / 15 epochs** (time-reduced recipe, owner request 20 Nov 18:09). These numbers are compared with each other only. They are **NOT comparable** with `card_C_11n_tgt_s0` (960 px, 35 epochs, model-C start; CARDVAL mAP50 0.738, `runs/card_C_11n_tgt_s0_CARDVAL.txt`). The gap to 0.738 mixes resolution, epochs and start weights and cannot be attributed to any one of them.
- Single seed (s0); seed spread about ±1 point mAP50 (W7 progress review, cited in the Stage 55 plan).
- Validation only. Nothing here touches A1 (≥0.90 AP50 per class on an independent test). Best per-class here is 0.710 (speed_bump, YOLO11n) and 0.677 (pothole, YOLOv8s), far below 0.90.
- This experiment does not change the approved/default hazard model or any config (Stage 55 decision rule).
