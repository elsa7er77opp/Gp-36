# PROMPT — Claude Code: IMU surface classifier (A6 pipeline) on public datasets
Read AGENTS.md, PROJECT_PLAN.md (A6), PROJECT_STATE.md, last 60 lines of PROJECT_LOG.md, review/stage61/IMU_PIPELINE.md, perception/imu_surface.py, tests/test_imu_surface.py. Apply ahmed-core-rules, usage-saver, routine-to-haiku, verification-before-completion.

## Owner approval (Ahmed, chat 2026-11-26) — scope
APPROVED: (a) download public road-IMU datasets PVS (Passive Vehicular Sensors, Menegazzo & von Wangenheim; Kaggle / UFSC) and, only if freely downloadable without paid subscription, RSC-IoT (IEEE DataPort, ESP32-based, classes smooth / real anomalies / man-made anomalies) into data/incoming_2026-11-26/imu_public/<name>/, total cap 5 GB, check disk first (drive is ~92 % full); (b) install scikit-learn (and if needed scipy) in a SEPARATE venv (not the main venv); (c) train and evaluate small CPU classifiers (Gaussian NB already in imu_surface.py, plus random forest / gradient boosting, optionally a small 1D-CNN on CPU) on these public data.
NOT APPROVED: changing the main venv, configs, approved detector models, existing datasets; GPU jobs; any project test-set use; uploads.

## Science rules
- This is a PUBLIC-DATA study. It is NOT evidence for A6 (A6 needs our own labelled recordings). Label it so everywhere.
- Inspect the real label columns first. Map labels to bump / pothole / smooth ONLY where the dataset really has them; report what does not map (e.g. PVS may label speed bumps and road quality but not potholes explicitly). Never invent a pothole class from "bad road" without stating it as an assumption and reporting both versions.
- Window labels come from event time stamps / per-sample labels, not from the recording label (lesson in IMU_PIPELINE.md).
- Split: leave-one-vehicle-out (PVS has 3 vehicles / 9 recordings) or by recording session; no window of a test recording in training. Choose model and window length on a validation split inside the training vehicles only. Evaluate each test fold once.
- Domain note: datasets come from cars/phones at road speeds; our robot runs <= 1 m/s with MPU6050 at a different mounting. Document sample rate, sensor placement, speed range, and resample/normalise to what our hub will deliver (check hub firmware rate in hardware/firmware/esp32_devkit_hub/config.h).
- Compare with published results on the same data and split where available (cite the paper and its split; e.g. ETLNet arXiv 2412.04990 uses PVS).

## Deliverables
review/stage63/IMU_PUBLIC_RESULTS.md: datasets (URL, licence, size, sensors, rate, classes, counts), label mapping, split, features/models, per-fold and mean accuracy, per-class recall, confusion matrices, comparison with literature, limitations, what transfers to our MPU6050 hub, and the recording protocol it implies for our own data. Code as new files (e.g. tools/imu_public_eval.py), tests for the loader/split (no-leak test). Append PROJECT_LOG / PROJECT_STATE. Final reply to Ahmed in short Egyptian Arabic.
