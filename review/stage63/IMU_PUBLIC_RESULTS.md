# IMU surface classification on public data (PVS) - 2026-11-26

**PUBLIC-DATA STUDY. NOT EVIDENCE FOR A6** (A6 needs our own labelled MPU6050 recordings, split by session, PROJECT_PLAN.md).
Owner approval 2026-11-26 (`review/plan_W10/PROMPT_IMU_PUBLIC_DATA.md`). CPU only; no GPU; no project test set used.
Code: `tools/imu_public_download.py`, `tools/imu_public_eval.py` (uses `perception/imu_surface.py` features and its
GaussianNB unchanged). Tests: `tests/test_imu_public_eval.py` (5/5 OK, loader / window labels / no-leak split).
Results: `review/stage63/imu_public_results.json`, log `review/stage63/imu_public_eval_log.txt`.
Environment: separate venv `%USERPROFILE%\.venvs\gp36_imu` (scikit-learn 1.9.1, scipy 1.18.1, numpy 2.5.5); main venv unchanged.

## 1. Datasets
| | PVS (used) | RSC-IoT (not used) |
|---|---|---|
| Source | Menegazzo & von Wangenheim, Arquivos UFSC share `arquivos.ufsc.br/d/55ee83c2c9d647eaa252/` (linked from github.com/jefmenegazzo/Intelligent-Vehicle-Perception-Based-on-Inertial-Sensing-and-Artificial-Intelligence) | IEEE DataPort, DOI 10.21227/jk8r-sx32 |
| Licence | CC BY-NC-ND 4.0 (research use; no redistribution of modified data) | CC BY 4.0 listed |
| Access | public download | **"requires an IEEE DataPort Subscription"** -> skipped as the approval requires (free only) |
| Downloaded | 45 CSV files (no videos), 1,301,206,774 bytes, sizes match the server listing (`data/incoming_2026-11-26/imu_public/pvs/download_report.json`); 3 passes because the server timed out | - |
| Sensors | MPU-9250 at dashboard / above suspension / below suspension, left and right of the front axle; 100 Hz; acc in m/s2 (converted to g), gyro deg/s | MPU-6050 + ESP32 on a dashboard |
| Recordings | 9 (PVS 1-9) = 3 vehicles x 3 scenarios; 15.3-24.0 min each | - |
| Classes in the files | per-sample one-hot: surface (dirt/cobblestone/asphalt), paved/unpaved, **no_speed_bump / speed_bump_asphalt / speed_bump_cobblestone**, good/regular/bad road per side | Smooth, Real Anomalies (potholes, cracks), Man-Made Anomalies (bumps) |

Per recording (from the loaded data): vehicles PVS 1-3 VW Saveiro, 4-6 Fiat Bravo, 7-9 Fiat Palio (README);
median GPS speed 5.3-8.6 (column `speed`; m/s judging by the size, units not stated in the files read); bump samples
606-3,455 per recording (about 0.5-2.4 % of samples).

## 2. Label mapping (inspected real columns)
- **bump** = `speed_bump_asphalt` or `speed_bump_cobblestone` -> maps to our class bump (real label).
- **pothole: does NOT exist in PVS.** Version B uses **pothole_proxy = `bad_road_left` or `bad_road_right`** (roughness
  label, not potholes) **as an explicit ASSUMPTION**; reported separately.
- **smooth** (version B) = `good_road` on both sides and no bump. Version A uses no_bump = every window without bump samples.
- Window labels from per-sample labels (lesson in `review/stage61/IMU_PIPELINE.md`): bump if >= 30 % of the window's
  samples are bump; no_bump / smooth only if 0 bump samples (smooth also needs 100 % good both sides); pothole_proxy if
  >= 50 % bad; anything else is ambiguous and dropped (never filled).

## 3. Split, features, models
- Channels as our hub (`azL, azR, gxL, gxR, gyL, gyR`) from the **above_suspension** MPUs (closest to a body-mounted pod).
- **Leave-one-vehicle-out** (3 folds; every recording tested once, none in train and test - unit-tested).
- Window length (100 or 200 samples = 1 or 2 s, 50 % overlap) and model (project GaussianNB on a class-balanced subsample,
  random forest, histogram gradient boosting; both class-weighted) chosen on an **inner split inside the two training
  vehicles** (train on one, validate on the other, both ways, mean balanced accuracy). Each test vehicle scored once.
- Features: the 16 of `perception/imu_surface.features` (az stats and jerk per side, gyro std, L/R correlation, |ptp diff|).
- Optional 1D-CNN: not run (time; the feature models already show the domain limits below).

## 4. Results (test folds, window 2 s chosen in all folds)
### Version A - bump vs no_bump (real labels). Windows: bump 221, no_bump 10,506
| Test vehicle | Model (chosen on inner val) | Accuracy | Balanced acc. | Bump recall | Bump precision | Confusion [[bump->bump, bump->no], [no->bump, no->no]] |
|---|---|---|---|---|---|---|
| Fiat Bravo | GaussianNB | 0.695 | 0.717 | 0.740 | 0.048 | [[54, 19], [1078, 2448]] |
| Fiat Palio | hist GB | 0.986 | 0.717 | 0.437 | 0.775 | [[31, 40], [9, 3331]] |
| VW Saveiro | GaussianNB | 0.662 | 0.808 | 0.961 | 0.056 | [[74, 3], [1255, 2385]] |
| **Mean** | | **0.781** | **0.747** | | | |

### Version B - ASSUMPTION: bump / pothole_proxy (bad road) / smooth. Windows: 221 / 1,928 / 4,410
| Test vehicle | Model | Accuracy | Balanced acc. | Recall bump / proxy / smooth | Confusion (rows true bump, proxy, smooth) |
|---|---|---|---|---|---|
| Fiat Bravo | hist GB | 0.876 | 0.788 | 0.658 / 0.762 / 0.945 | [[48, 18, 7], [6, 537, 162], [0, 76, 1314]] |
| Fiat Palio | random forest | 0.535 | 0.548 | 0.296 / 0.995 / 0.354 | [[21, 49, 1], [2, 601, 1], [5, 926, 511]] |
| VW Saveiro | hist GB | 0.932 | 0.876 | 0.792 / 0.872 / 0.962 | [[61, 11, 5], [50, 540, 29], [1, 59, 1518]] |
| **Mean** | | **0.781** | **0.737** | | |

Reading the numbers: accuracy is inflated by the dominant class; balanced accuracy and bump precision show the real
difficulty. With unseen vehicles, bump precision is 5-6 % in two of three folds of version A (many false bumps). The
Fiat Palio fold fails in version B (smooth windows read as rough): its gyro x spread is 4.2-5.7 deg/s vs 3.0-3.8 on the
other cars (per-recording `gx_std`), i.e. a different vehicle response - exactly the cross-vehicle shift A6 must face.
Model choice by inner validation did not always pick the best model for the test vehicle (the per-fold information-only
numbers in the JSON show this); they were not used for selection.

## 5. Comparison with published results
- ETLNet (Ansari, Sandilya, Javed, Doermann, arXiv 2412.04990, ICPR 2024 workshop): PVS, binary speed bump detection,
  right side, dashboard placement, accel + gyro + speed; **validation accuracy 98.84 %, F1 99.33 %** (Table 3/4); the paper
  does not state which split produced these numbers (Sec. 4.2 lists leave-one-out and vehicle-held-out as options), and
  the windows were class-balanced. It also quotes Menegazzo et al. CNN-LSTM at 98.59 % / F1 99.19 % (both sides).
- **Not comparable** to ours: different split (ours is vehicle-held-out with natural class imbalance), different inputs
  (we use no speed, above-suspension sensors, 16 hand features), and a classical model. Our numbers are lower and say
  more about generalisation to a new vehicle than about the method's ceiling.

## 6. Limitations
Cars at 5-9 m/s vs our robot at <= 1 m/s (a bump lasts ~10x longer for us, so time-domain features do not transfer);
MPU-9250 vs MPU6050; above-suspension mount vs our plate mount; 100 Hz vs our hub's 200 Hz (config.h IMU_PERIOD_US
5000, would be decimated with anti-alias filtering to compare); no pothole labels; bump windows are few (221 at 2 s);
single run, no seeds variance; "speed" units inferred.

## 7. What transfers to our MPU6050 hub
- The pipeline (per-sample event labels -> windows -> features -> classifier, split by session/vehicle) works end to end on
  real data, and the no-leak split is tested.
- Class imbalance and cross-vehicle shift are the main risks: report balanced accuracy and per-class recall (A6 already
  requires no class recall < 70 %), and expect a model trained on one vehicle to fail on another without its own data.
- Window length should be set in **distance**, not time, when speed differs (2 s at 7 m/s = 14 m of road).

## 8. Recording protocol this implies for our own A6 data
1. Event marks per sample: a hand button on the laptop or a phone video synced to hub time (`hub_link` clock sync), with
   start and end of each bump/pothole crossing - never the recording label.
2. At least 3 sessions/routes per vehicle at fixed speeds (0.3, 0.6, 1.0 m/s), >= 40 events per class in the test session
   (A6), both wheel sides over potholes (one-side events), and long smooth stretches for negatives.
3. Log 200 Hz raw (`I` packets) plus encoder speed; keep the speed so windows can be defined over distance.
4. Split by session (and by vehicle if both cars are used); choose window and model on validation sessions only.
5. If pothole crossings are rare, build them deliberately (marked test obstacles), and record which are real vs man-made.
