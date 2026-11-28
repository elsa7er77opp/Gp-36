# Own-data recording protocol (pod camera) - draft 2026-11-23

**Status: protocol only. Nothing recorded.** Needs the car, camera and Ahmed's approval for any hardware action.

## 1. Before recording
- Measure and log: deck height, camera height above ground (v5 design value: deck + 175 mm, `hardware/cad_v5/POD_V5_NOTES.md`; measure the real value), tilt, camera model, resolution, FPS, lens focus.
- Freeze the camera pose for a session. Any bracket change creates a new calibration version.
- Record a checkerboard clip for each calibration version. **Calibration footage is never used for final evaluation.**

## 2. Coverage
Plan at least 8 separate places, more if possible. Each place is one split group.

| Factor | Levels |
|---|---|
| Hazard | pothole, speed bump, none |
| Hard negatives | manhole, patch, crack, shadow, painted line, zebra crossing, wet road |
| Light | morning, noon sun, late afternoon, overcast, indoor/parking if relevant |
| Speed | stopped, walking pace, up to the car limit (outline: 1 m/s) |
| Approach | straight, about 15 deg left, about 15 deg right |

Record each hazard with several separate approaches. Include long hazard-free stretches: the current val set has no hazard-free images.

## 3. File naming and log
`<date>_<place>_<session>_<light>_<speed>_<calib-version>.mp4`, plus one CSV row per clip: operator, time, weather, pose, notes. Keep originals read-only.

## 4. Frame extraction
Extract at a fixed rate before labelling (proposed 2 FPS). Do not hand-pick easy frames. Keep the clip and timestamp in each frame name.

## 5. Labelling
- Follow `audit/CLASS_MAPPING.md`: D1 flat zebra = background, D4 one defect = one box, D5 patch/manhole/crack/shadow/wet = background, D6 rumble strip is not a bump.
- Hazard-free frames keep an empty label file.
- A second person reviews at least 10% of frames, including all unclear cases. Log disagreements.
- Labelers do not see model predictions on the evaluation set.

## 6. Split (by place, before any training)
- Assign **whole places** to train, val or independent test. A clip, sequence or place never crosses splits.
- Freeze the split file and its hash before training. Run the duplicate and scene-leak checks.
- Keep the test places unseen and unlabelled by model output until the final protocol is frozen.
- Test once, with Ahmed's approval, recorded in `review/metrics_r3/TEST_LEDGER.csv`.

## 7. Report
Per-class AP50, P and R, false alarms per hazard-free image, and results per place, light and speed. A1 needs each class >= 0.90 on the independent set.

## 8. Backup paths
- Car late: record with the camera on a handheld rig at the measured H and tilt. Label it as rig data, not vehicle data.
- Too few real potholes: add places before adding synthetic images. Synthetic images never count toward A1.
- Labelling too slow: label val/test fully by hand first; pre-labels are allowed for train only, with human review.
