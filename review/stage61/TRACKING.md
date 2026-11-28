# P4.1 - Tracker module behind the existing interface (2026-11-22, Claude Code)

## Candidate check (installed Ultralytics)
- Installed: ultralytics 8.4.192 (`venv`, printed by `ultralytics.__version__`). Trackers present in
  `venv/Lib/site-packages/ultralytics/trackers/`: ByteTrack, BoT-SORT, OC-SORT, Deep OC-SORT, FastTrack, TrackTrack
  (configs in `ultralytics/cfg/trackers/`).
- Blocker: their matching (`ultralytics/trackers/utils/matching.py`) imports `lap`; `lap` is **not installed**
  (`ModuleNotFoundError`), and on import failure Ultralytics calls `check_requirements("lap>=0.5.12")`, which tries
  a pip install from the internet. Not allowed unattended -> **fallback used: simple IoU tracker**.

## What was built
- `perception/tracking.py`: `Tracker` interface (`update(dets, t) -> dets with track_id`, `reset()`),
  `IoUTracker` (greedy IoU per label; parameters `iou_min` 0.3, `max_age` 5 frames, `min_hits` 1 are provisional
  engineering defaults, **not** quality limits), `make_tracker(cfg)`. Uses the existing `Detection.track_id` field
  of `perception/types.py`; tracks never mix labels/namespaces. Not wired into `detect_stream.py` or the FSM
  (FSM unchanged).
- `tests/test_tracking.py`: 7 synthetic tests (id kept while moving, two objects, labels never mix, gap within /
  beyond `max_age`, `min_hits`, input not modified, interface). All OK (`review/stage61/tests_2026-11-22.txt`).
- `tools/stage61_track_recorded.py`: CombinedDetector (config_card_candidate_laptop.yaml) on **CPU** + IoUTracker
  on recorded permitted footage (CARD VAL only), writes `tracked.csv` + `summary.json`.

## Runs on recorded footage (descriptive only)
Sources: `review/stage61/tracking/val_clip/summary.json`, `review/stage61/tracking/avetrana_1_ordered/summary.json`.

| Source | Frames | Detections | Label | Tracks | Single-frame tracks | Median len | Max len |
|---|---|---|---|---|---|---|---|
| `runs/demo/val_clip.mp4` | 305 | 1,198 | hazard:pothole | 171 | 161 | 1 | 7 |
| | | | hazard:speed_bump | 56 | 38 | 1.0 | 12 |
| | | | coco:car | 294 | 163 | 1.0 | 180 |
| val `Italy__avetrana_1`, numeric frame order | 428 | 1,411 | hazard:pothole | 378 | 327 | 1.0 | 63 |
| | | | hazard:speed_bump | 5 | 1 | 8 | 12 |
| | | | coco:car | 106 | 40 | 3.0 | 124 |
(other COCO labels in the json files)

## Findings
1. **`runs/demo/val_clip.mp4` is not in time order.** `tools/make_val_clip.py` sorts file names as text, but the
   frame numbers have different lengths (e.g. `..._7501825` < `..._17101825` numerically, opposite as text), and it
   takes every 7th image. So consecutive clip frames are often far apart in time. Fine for latency, not suitable
   for tracking. Fallback used: the ordered val sequence above. (The clip and its builder were not changed.)
2. Even in time order, most pothole tracks last 1 frame (327 of 378). Val images are themselves sub-sampled
   (frame numbers 75, 77, 78, 92, 93, 95, 171, ... in `avetrana_1`), and pothole detections flicker at conf 0.25.
   Cars track longer (max 124 frames).
3. No GT track ids exist in CARD, so MOTA / IDF1 / ID switches cannot be computed. Quality limits for A7 are
   still undefined (PROJECT_PLAN.md) - question for the supervisor; nothing is invented here.

## Next / fallback
- To use ByteTrack: Ahmed approves installing `lap` (one pip package) -> add a `ByteTrackAdapter` behind the same
  interface and compare on the same ordered sequence. Fallback: keep IoUTracker.
- For A7 evidence: record a short real sequence with the pod camera and hand-label track ids for a few objects
  (needs the camera; not arrived).
