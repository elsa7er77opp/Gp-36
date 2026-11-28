# P6.1 - Camera calibration script + synthetic test (2026-11-22, Claude Code)

No checkerboard images exist on disk (file-name search for checker / chess / calib outside venv found only
`tools/calibrate_thresholds.py` and its test, which are detector-threshold tools). The webcam was **not** opened.
So: script + test with synthetic rendered boards. **Synthetic - not a calibration of any real camera.**

## Built
- `tools/camera_calibrate.py`: OpenCV checkerboard calibration from image files only (refuses device numbers,
  COM, /dev, rtsp/http). Output JSON (not overwritten): K, distortion k1 k2 p1 p2 k3, image size, RMS and per-image
  reprojection error (px), used/rejected images with reason, board spec, date, version.
- `tests/test_camera_calibrate.py` (2 tests OK): renders a 9 x 6 inner-corner, 25 mm board in 7 poses with a known
  camera (fx = fy = 800, cx 480, cy 360, no distortion, 960 x 720) plus one blank image.
  Recovered: fx 795.5, fy 795.6, cx 485.9, cy 360.8, RMS 0.251 px; blank image rejected ("board not found").
  The tolerances in the test (2 % focal, 10 px centre, RMS < 1 px) are test tolerances, **not** A8 limits.

## Real dry run (when Ahmed is at the laptop; not done tonight)
1. Print a 9 x 6 inner-corner board (10 x 7 squares), measure one square with a ruler -> `--square_mm`.
2. Take 15-20 still photos at different angles/distances with the camera that will be used (ESP32-CAM when it
   arrives; laptop webcam only as a dry run), save to e.g. `runs/calib/webcam_dryrun_<date>/`.
3. `venv\Scripts\python tools\camera_calibrate.py --images runs\calib\webcam_dryrun_<date> --cols 9 --rows 6 --square_mm <measured> --out runs\calib\webcam_dryrun_<date>.json`
- Keep calibration footage separate from evaluation footage (AGENTS.md).
- A8 limits (reprojection error, distance error at given ranges) still need proposal + approval after inventory.
- Fallback if the board is not found in many photos: larger squares, matte paper, even light, board fills 1/3+ of the frame.
