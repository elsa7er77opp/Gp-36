# Acceptance test protocols A2-A8 — v2 FROZEN (2026-11-26)
Status: FROZEN v2. Ahmed delegated the choice of limits to Claude in chat (2026-11-26 19:35: "اعملهم انت"); limits below are now the agreed protocol. Any later change needs Ahmed's explicit decision and a new version number, and must be made BEFORE the related test is run. Nothing here is measured or passed yet. PROJECT_PLAN requires these definitions to be frozen BEFORE any result is claimed ("measurement protocol frozen before evaluation", "timing definition agreed before testing", A7/A8 limits "still pending definition"). A1 protocol is handled in the model lane (review/stage62/, OWN_DATA_PROTOCOL.md).
Rule for all tests: real hardware only (simulation does not count); every run logged with date, firmware hash, model, config, vehicle, conditions; raw logs kept; no limit is changed after seeing results.

## Common definitions
- Decision: the SAFE/WARNING/STOP state written by the FSM to the log for a given frame id.
- Clocks: laptop monotonic clock is the reference. Hub and camera timestamps are mapped to it (A8).
- Conditions matrix (where relevant): light {indoor, outdoor shade, outdoor sun}; speed {0, 0.5, 1.0 m/s} (PDS R10 <= 1 m/s); target angle {0, +-15 deg}.

## A2 — End-to-end latency p95 <= 300 ms
- Definition: t0 = moment a visual event happens in front of the camera; t1 = decision logged for the first frame that shows it. Latency = t1 - t0.
- Method (LED method, no clock trust needed): an LED in the camera view switched by the ESP32 hub; switch time sent to the laptop log on the same clock path; the detector/FSM marks the first frame where the LED is on (simple brightness check run in parallel to the normal pipeline, pipeline otherwise unchanged).
- Sample: >= 300 events per condition, 3 conditions (indoor / outdoor shade / outdoor sun), normal pipeline load.
- Pass: p95 <= 300 ms in EACH condition. Report p50, p95, max, and the breakdown capture / transfer / inference / FSM.

## A3 — Operational rate >= 5 FPS
- Definition: decisions logged per second during operation (not 1 / inference time).
- Method: >= 5 min continuous run per condition, full pipeline incl. capture, display and logging.
- Pass: every 10 s window >= 5 decisions/s (report mean, min window, dropped frames).

## A4 — Distance error <= 6 cm within the approved range
- Range: 0.3-2.5 m. Reason: datasheet accuracy of TF-Luna is +-6 cm at 0.2-3 m (white board, 90 % reflectivity, 25 C indoor), and range with 10 % reflectivity is only 0.2-2.5 m. So A4 has NO margin over the sensor datasheet; the range must stay where dark targets are still measured, and 0.3-2.5 m still covers STOP < 0.5 m and WARNING < 2.0 m (PDS R7).
- Method: flat targets (white board and dark board) at 0.3, 0.5, 1.0, 1.5, 2.0, 2.5 m measured with a tape/laser meter (reference uncertainty recorded); 50 readings per point per target; indoor and outdoor shade.
- Metric: |mean reading - reference| and |single reading - reference| p95.
- Pass: p95 absolute error of single readings <= 6 cm at every point, both targets. If it fails only on single readings, a median filter of N readings may be adopted only by a new protocol version BEFORE the final run (then its latency counts in A2).

## A5 — STOP <= 1 s on loss of stream / sensor / communication
- Faults (4 types): camera stream stopped; laptop-hub Wi-Fi cut; TF-Luna unplugged / no data; laptop process killed.
- Timing: t0 = fault injection time (logged by the injecting device or a switch also seen on video); t1 = wheels stopped = encoder (LM393) shows zero speed, cross-checked with 60 fps phone video.
- Sample: 20 trials per fault type at 1.0 m/s.
- Pass: t1 - t0 <= 1.0 s in ALL 80 trials (no averaging). Also report the motor-command-zero time.

## A6 — IMU surface classification accuracy >= 85 %
- Classes: bump, pothole, smooth. Unit = one event window (definition frozen with the classifier).
- Data: >= 3 separate recording sessions/routes; split by session (train on some, test on an unseen one); >= 40 events per class in the test set.
- Accuracy = correct windows / all test windows. Also report per-class recall and the confusion matrix. Pass: accuracy >= 85 % AND no class recall < 70 % (so one class cannot be ignored).

## A7 — Tracking implemented and validated 
- Data: >= 10 labelled sequences (persons, bicycles, cars, bumps/potholes) from the pod camera.
- Metrics: IDF1, ID switches per 100 frames, frames until a track is confirmed.
- Pass: IDF1 >= 0.70; ID switches <= 1 per 100 frames; confirmation <= 3 frames (at 5 FPS = 0.6 s, inside the 1 s budget).

## A8 — Calibration and time synchronisation 
- Camera intrinsics: checkerboard, >= 20 views; pass: RMS reprojection error <= 1.0 px.
- Camera-to-TF-Luna geometry: laser spot / target method; pass: point of TF-Luna beam in the image within +-10 px of the predicted position at 0.5, 1.0, 2.0 m.
- Time sync: offset between hub sensor timestamps and laptop clock measured with the LED/event method; pass: |offset| <= 50 ms and data age at decision <= 200 ms. Reason: at 1 m/s, 50 ms = 5 cm movement, below the 6 cm A4 limit.

## Equipment / test items (what each test runs on)
| Test | Runs on | Equipment |
|---|---|---|
| A2, A3 | full system on the vehicle (pod + laptop + hub), driving and standing | ESP32-driven LED in camera view, laptop logs |
| A4 | pod on the vehicle, standing | tape + laser distance meter, white board (90 %) and dark board (~10 %), A3 size |
| A5 | vehicle driving at 1.0 m/s on a marked straight | phone video 60 fps, encoder log, fault switches (camera power, router, sensor connector) |
| A6 | vehicle driving over real bumps / potholes / smooth stretches, >= 3 sessions | MPU6050 x2 on the pod, event marks (button or video) |
| A7 | recorded pod-camera sequences (own data) | labelled tracks (CVAT or equivalent) |
| A8 | pod on the vehicle, standing | printed checkerboard (A3, known square size), targets at 0.5 / 1 / 2 m, LED for timing |

## Decision record
Limits frozen by delegation on 2026-11-26 (see Status). Basis: A4 range from the TF-Luna datasheet (no margin over +-6 cm, dark-target range 2.5 m); A8 time limit from speed 1 m/s x 50 ms = 5 cm < 6 cm; A7 confirmation 3 frames = 0.6 s at 5 FPS < 1 s budget; A6 per-class floor so the overall accuracy cannot hide one weak class.
Sources: PROJECT_PLAN.md (A1-A9 text); TF-Luna datasheet SJ-GU-TF-Luna A05 (accuracy +-6 cm at 0.2-3 m, range 0.2-2.5 m at 10 % reflectivity); outline PDS R7, R10.
