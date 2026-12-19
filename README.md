# Road Hazard Detection: Potholes & Speed Bumps with YOLO11

Detects potholes and speed bumps from a single dashcam and raises SAFE / WARNING / STOP states, evaluated only on locations the model never trained on.

![demo](https://raw.githubusercontent.com/elsa7er77opp/portfolio-assets/main/road-hazard-yolo/demo.gif)

![precision-recall](https://raw.githubusercontent.com/elsa7er77opp/portfolio-assets/main/road-hazard-yolo/images/03_precision_recall.png)

## Results

| benchmark | model | pothole | speed bump | mean | source |
|---|---|---|---|---|---|
| Validation, locations held out (2,135 images) | `card_C_11n_tgt_s0` (YOLO11n, 960 px) | AP50 0.749 | AP50 0.726 | **mAP50 0.738** | Ultralytics val log (local; to be added to `runs/`) |
| Frozen r2 test, used once | model C (YOLO11n) | AP50 0.711, image accuracy 0.938 | AP50 0.320 | 0.515 | `review/metrics_r3/test_r2_final/report.md` |
| Frozen r2 test, used once | WBF of two YOLO11n | AP50 0.698 | AP50 0.463 | 0.580 | same |
| External BD87 set (87 images, bumps only) | model C | — | **AP50 0.731** | — | `review/metrics_r3/test_bd87_final/report.md` |

Speed: YOLO11n at 960 px takes 19 ms per frame (mean, 300 frames, RTX 5050 laptop GPU, fp32). Hazard model + COCO model together: 36 ms (`runs/latency_2026-11-01.json`).

Known limit: unmarked, low-contrast Egyptian speed bumps are the main miss on the r2 test. The supervisor report explains this, with evidence.

## How it works

```
camera / video ──► hazard YOLO11n (pothole, speed_bump) ──┐
                └► COCO YOLO11n (cars, people, …) ────────┴─► warning state machine ─► overlay + CSV log
```

- `perception/`: detectors, state machine, latency logging
- `gp36data/`: dataset build, dedup, sequence-grouped splits, strict verifier
- `tools/`: evaluation, WBF ensemble, test-use ledger
- `tests/`: 191 unit tests (`python -m unittest discover -s tests -t tests`: 0 failures, 4 skipped on Windows)

## Run

```bash
pip install -r requirements-lock.txt
python detect_stream.py --source path/to/video.mp4      # live overlay + per-frame log
python train.py                                         # training (see run_*.bat for exact recipes)
```

## Evaluation rules
- Models and thresholds are chosen on validation only.
- Each test set is used once per final model and logged in `review/metrics_r3/TEST_LEDGER.csv`.
- Splits are grouped by video sequence and checked for near-duplicates, so no scene appears in both train and test.

## Author
Ahmed Elreefy: requirements, data curation, training, evaluation, software.
