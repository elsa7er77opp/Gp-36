# P5.1 - IMU surface classification skeleton (2026-11-22, Claude Code)

**SYNTHETIC DATA ONLY - NOT EVIDENCE FOR A6** (A6: >= 85 % on labelled independent recordings, PROJECT_PLAN.md).

## Data check
No public or own IMU dataset is on disk (search for imu / acceler / pvs / mpu file names outside venv found only
CAD parts and images). Paper 16 (de Lima Costa 2026) was not opened in this run. So the pipeline is tested on
synthetic signals only.

## What was built
- `perception/imu_surface.py` (numpy only; scikit-learn is not installed in venv):
  `to_array` (hub_link IMU sample dicts -> array, missing -> NaN), `windows` (fixed windows; windows with a
  missing value are dropped, never filled), `features` (16 per window: az std / peak-to-peak / min / max / max jerk
  per side, gyro x/y std per side, L/R az correlation, |ptp_L - ptp_R|), `GaussianNB`, `confusion`, `accuracy`
  (= correct windows / all windows), `synthetic_recording` (clearly marked test signal).
- `tests/test_imu_surface.py`: 4 tests OK (missing data, feature shape, confusion/accuracy, split by recording id
  with no overlap). Output in `review/stage61/tests_2026-11-22.txt`.

## Synthetic run (source `review/stage61/imu/synthetic_confusion.json`)
Train recordings 0-19, test recordings 20-29 (split by recording, 3 classes each), 100-sample windows.

| true \ pred | bump | pothole | smooth |
|---|---|---|---|
| bump | 14 | 0 | 6 |
| pothole | 0 | 12 | 8 |
| smooth | 0 | 0 | 20 |
Accuracy 0.767 (46 / 60 windows). **Meaningless for A6** - synthetic signals were made by Claude Code.

## What the synthetic run already shows (design lesson, not a result)
All errors are events predicted as smooth. Each 200-sample recording gives 2 windows that both carry the
recording's label, but only one window contains the event. So **window labels must come from event time stamps,
not from the recording label**. The real data protocol needs event marks (e.g. a button press or video sync).

## Next / fallback
- [DECIDE] data protocol: drive over known bumps/potholes/smooth stretches at fixed speeds, mark event times,
  split by recording session (independent recordings). Needs the MPU6050s (not arrived).
- Fallback until the sensors arrive: a public road-IMU dataset (e.g. the one used in paper 16, if its licence
  allows) - download needs Ahmed's OK.
