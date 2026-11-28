# GP36 AI Progress and Results Brief

**Prepared for:** Dr. Peter Makeen  
**Student:** Ahmed Mohamed Elsayed Elreefy — 23022692  
**Date:** 17 November 2026  
**Follow-up to:** Project logbook meeting dated 16 November 2026

## The headline

Three existing YOLO checkpoints were evaluated on the same CARD route-split validation set, using 2,135 images and 2,428 labeled boxes. The current YOLO11n candidate achieved **73.8% mAP50**, compared with **33.7% for the legacy YOLOv8s** and **30.6% for the legacy YOLOv8n**. No training was started, and no test split was accessed.

This is a useful checkpoint/generalization comparison, but **not a controlled architecture-only experiment**: YOLO11n was trained on the newer `road_hazards_card_add` data, while both YOLOv8 checkpoints were trained on the older `road_hazards_v2` release. Their original dataset folder is no longer present. The difference therefore reflects both model and training-data/recipe differences.

![Three YOLO checkpoint comparison on CARDVAL](/C:/Users/ahmed/Desktop/GP36_AI/outputs/supervisor_brief_2026-11-17/model_comparison_CARDVAL.png)

## Three-model CARDVAL comparison

All checkpoints have the same two classes in the same order: `pothole`, `speed_bump`. Evaluation used `road_hazards_card_v4/data.yaml`, the `val` split only, 960-pixel input, batch 8, confidence 0.001 and IoU 0.70 on the RTX 5050 Laptop GPU.

| Existing checkpoint | Training release | Precision | Recall | mAP50 | mAP50–95 | Pothole AP50 | Speed-bump AP50 | Model inference* |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| YOLO11n CARD-C candidate | `road_hazards_card_add`, 35 epochs | 77.0% | 67.5% | **73.8%** | 48.7% | **75.0%** | **72.6%** | 7.4 ms/image |
| YOLOv8s legacy | `road_hazards_v2`, 150 epochs | 49.1% | 36.3% | 33.7% | 15.0% | 23.4% | 43.9% | 13.5 ms/image |
| YOLOv8n legacy | `road_hazards_v2`, 150 epochs | 40.3% | 36.1% | 30.6% | 12.6% | 21.3% | 39.8% | **6.1 ms/image** |

**Reading the result:** the current YOLO11n checkpoint is the strongest of these three on CARDVAL. YOLOv8n is the fastest model-only timing here, but it gives up substantial detection performance. These timings are from validation runs, not camera-to-decision latency or ESP32 performance. A single NMS time-limit warning appeared during the YOLO11n evaluation; its mAP50 agrees with the saved CARDVAL result to rounding, and the timing should be treated as indicative.

For context, existing CARD-trained records also show YOLO11s at 73.4% mAP50 and an earlier CARD-C YOLO11n baseline at 71.7% on CARDVAL. The current candidate’s 0.4-point lead over YOLO11s is small; one run per checkpoint is not enough to claim statistical significance.

### Split and target discipline

CARD v4 uses whole route/sequence groups for the split: the recorded build assigns 92 sequences across train, validation and test, and the leak check reported zero confirmed cross-split pairs. The 2,135-image CARDVAL result is validation evidence, not a test result. Source records: `review/clean_r2/STATUS_for_claude.md` (Stages 45h–45l), `review/card_v1/build_report_v4.json`, and `runs/compare_three_yolo_CARDVAL_20261117/`.

The handwritten **96.7%** corresponds to **mAP50** on a different, random-by-frame PAPERTEST split (1,537 images; seed 0). It is not generic accuracy. More importantly, the project’s registered ≥90% success criterion counts only a per-class mAP50 or A1–A3 metric on a leak-free, sequence-aware set; a random-frame score does not qualify. Current CARDVAL per-class AP50 is 75.0% for potholes and 72.6% for speed bumps, so the registered target has **not** been met. The old test result is recorded once and remains untouched.

## What the 96.7% result actually says

| PAPERTEST — random frame split | Precision | Recall | mAP50 | mAP50–95 |
|---|---:|---:|---:|---:|
| All classes | 92.8% | 92.4% | **96.7%** | 79.3% |
| Pothole | 88.0% | 87.1% | 94.4% | 78.1% |
| Speed bump | 97.7% | 97.6% | 99.1% | 80.6% |

This is strong performance on that particular random-frame protocol. It should be shown beside—not instead of—the lower route-split result because adjacent frames from the same scenes can make random-frame testing easier.

## System integration and hardware boundary

The laptop application now calls two separate models through one software interface: the project hazard detector for potholes/speed bumps and a pretrained COCO detector for the classes covered by COCO. This is a combined runtime, **not one fused set of weights**. COCO’s 80 classes are not a promise to detect every possible obstacle.

The combined stream and unit tests passed, and the RTX 5050 is available to PyTorch/CUDA. The available smoke tests do not establish real-camera FPS. The student currently has one ESP32 board, with its exact variant not yet confirmed; no ESP32-CAM stream or physical system test has been performed. The project outline places YOLO inference on the laptop, not on a bare ESP32.

## Two-paper reading requested in the logbook

1. **Liang et al. (2025), SBP-YOLO:** a pothole/speed-bump detector built from YOLO11n. Its paper reports 87.0% validation mAP50 for the distilled student and 87.7% test mAP50; it also reports TensorRT FP16 inference of 7.17 ms on a Jetson AGX Xavier. The paper uses its own 7,500-image dataset and protocol, so its result is context rather than a direct GP36 comparison. [1]
2. **Chen et al. (2024), ScooterDet:** evaluates 22 YOLO versions on a self-collected electric-scooter traffic dataset. It reports mAP@0.5 from 27.4% to 86.8%, with YOLOv5s the top result in that study. It supports benchmarking multiple detectors for micromobility, but it does not measure GP36 pothole/speed-bump performance. [2]

**Why detection, not plain classification:** classification gives a label for the whole image but no object box or location. GP36 needs to locate multiple hazards and connect them to direction/distance, so object detection is the appropriate primary AI task. Classification could only be an auxiliary model on cropped regions.

## Proposed questions for the supervisor

1. Confirm that the ≥90% target is per-class mAP50 (or another registered metric) on the sequence-aware route split; the current random-frame 96.7% does not meet the project’s stated gate.
2. Confirm whether this existing-checkpoint comparison is enough for the logbook, or whether a controlled architecture comparison is expected. The latter requires training all architectures on the same reviewed training release and recipe; the current project policy still says to wait for 13,000 reviewed training images.
3. Agree that camera/pod validation starts when the ESP32-CAM and the remaining components arrive. Until then, the evidence is dataset validation and laptop-side software integration only.

## Evidence files

- Comparison table data: [CSV](three_model_CARDVAL_results.csv) and [JSON](three_model_CARDVAL_results.json)
- Evaluation outputs and plots: `runs/compare_three_yolo_CARDVAL_20261117/`
- PAPERTEST result and one-time ledger: `runs/card_C_11n_paper_s0_PAPERTEST.txt`, `review/metrics_r3/TEST_LEDGER.csv`
- Model arguments: `runs/detect/card_C_11n_tgt_s0/args.yaml`, `runs/detect/gp36_v2_s960/args.yaml`, `runs/detect/gp36_v2_n960/args.yaml`
- Class and 90% metric rules: `audit/CLASS_MAPPING.md`, `supervisor_2026-11-08/METRICS.md`

## References

[1]: https://arxiv.org/abs/2508.01339 "SBP-YOLO: A Lightweight Real-Time Model for Detecting Speed Bumps and Potholes toward Intelligent Vehicle Suspension Systems"
[2]: https://arxiv.org/abs/2405.03039 "Performance Evaluation of Real-Time Object Detection for Electric Scooters"

*Prepared from project records and validation outputs on 17 November 2026. No model was trained, and no test split was used for the three-model comparison.*
