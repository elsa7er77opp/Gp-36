# Morning - CAD v5.3 (final small fixes), 2026-11-28

**PRELIMINARY, software-verified only. Envelopes ASSUMED. Nothing printed, measured, flashed or connected.**
Request: Ahmed chat 2026-11-28 20:52. New folder hardware/cad_v5_3/ (older folders untouched). Details and every number:
hardware/cad_v5_3/POD_V5_3_NOTES.md; raw: hardware/cad_v5_3/out/v5_3_report.json (`all_checks_pass: true`).

- F1 HC-SR04 pitch bracket 0..+15 (3 deg), default +9, yaw kept; 18 poses clear; sensor face 7 mm further forward.
- F2 tower cap (2 x M3) + taped lens hood. F3 optional cover. F4 cable lugs + strain shelf. F6 renders fixed.
- Pod 672.6 g standard / 694.7 g with options (v5.2 649.7). Height above deck 203 mm. 17 vehicle cases pass, walls >= 3.0.
- Images copied to UPLOAD_DRIVE_2026-11-29/2_CAD_pod_v5_3/ (13 PNG, byte-compared with the source: 0 differences).
- CATIA macro hardware/catia_macros/capture_cad_views_v5_3.CATScript (not run).

## Needs Ahmed
1. **+9 is not enough if the HC-SR04 half-angle is really 15 deg**: ground at 1.43 m (deck 100 mm), inside WARNING 2.0 m.
   +15 never touches the ground but misses obstacles below about 151 mm at 0.5 m (+9: 98 mm). Keep +9 as start, decide by
   a ground-echo + low-obstacle test on the car.
2. FEA and test print go-ahead. Run the CATIA macro if screenshots are wanted.
