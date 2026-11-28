# Morning report - CAD v5.1 lane: self-powered pod + tube guides + screen STOP (2026-11-26)

**Done in software: pod v5.1 (battery, BMS, switch, fuse, charge jack, 12-pin connector; L298N removed), tube guides B1/B2,
wiring v3 with the enable loop and fuse calculation, ICD v2, and the operator STOP screen with simulation tests.**
Nothing printed, measured, wired, flashed or run on hardware. All component sizes are web-sourced or ASSUMED.

## Done, with evidence
| Part | Status | Evidence |
|---|---|---|
| A. Tube guides B1 (V-saddle + M6 U-bolts) and B2 (sleeve clamp, 7 sleeves) | implemented, tested (software) | `hardware/cad_v5_1/pod_v5_1.py`, `out/v5_1_report.json` `guide_cases`; `hardware/cad_v5/out_tube/tube_report.json`; `hardware/cad_v5/TUBE_GUIDES_NOTES.md` |
| B1-B2. Envelopes + layout (battery low/central, rear power panel, BMS tray, LM2596 moved) | implemented, tested (software) | `POD_V5_1_NOTES.md` sec. 1, `BOM_v5_1.csv` (URL/source per value) |
| B3. Enable loop, power path, connector pinout, power budget, fuse calc | written (calculated) | `hardware/wiring/WIRING_v3_2026-11-26.md`, `wiring_diagram_v3.png` |
| B4. Checks | tested (software) | `out/v5_1_report.json` (`all_checks_pass: true`) |
| B5. Notes, BOM, ICD v2, STEP/STL | done | `hardware/cad_v5_1/out/*.step|*.stl`, `hardware/cad_v5/ICD_POD_TO_VEHICLE_v2.md` (v1 kept; short I3b addendum appended to v1) |
| C1-C2. `tools/control_panel.py` + `tests/test_control_panel.py` | implemented, tested in SIMULATION (10/10 OK) | `hardware/cad_v5_1/out/control_panel_tests_SIMULATED.txt` |
| C3-C4. Integration diff, radio stop | proposal only, not applied | `hardware/cad_v5_1/CONTROL_PANEL_PROPOSALS.md` |
| Previews | done | `hardware/cad_v5_1/out/preview_v5_1_*.png` (front, rear, top, power area, B1/B2 on tubes 20 and 35 mm) |

## Numbers (source: `hardware/cad_v5_1/out/v5_1_report.json` unless stated)
- Interference at 0.001 cm3: **none** for the pod and for B1/B2 with dummy tubes 20 and 35 mm. (First run: 1 hit, cradle lip
  vs moved LM2596, 0.006 cm3; fixed.) Rail vs groove 0.0 cm3. Guides top at z = -5.0 mm (below the plate).
- All printed parts single valid solids, fit the assumed 220 x 220 x 250 bed.
- Sensor cones (camera 33 deg ASSUMED, TF-Luna 1 deg, HC-SR04 15 deg half-angles): 0 vertices of new parts inside.
- Finger space on the rear face: switch 15.6 mm, jack 15.0 mm (requirement >= 15 mm; jack exactly at the limit).
- Mass, known items, upper bound: **432.1 g (v5) -> 602.0 g (v5.1)**; CoM height **42.35 -> 35.87 mm** (-6.48 mm).
  Guides: B1 pair 390.6 g, B2 pair 277.4 g (100 % PLA).
- Power (WIRING_v3, calculated from datasheets): 5 V rail 392.8 mA avg; battery 332 mA at 7.4 V; peak bound 1.07 A at 6.0 V;
  **fuse T2A time-lag 5x20** (inrush I2t 0.039 + 0.021 A2s vs 11.68 A2s melting, Littelfuse 0215002); 20 AWG power path.
- STOP screen, SIMULATED (laptop + hub_sim, not A5): STOP press -> hub (0,0) worst of 10 = 63.8 ms / 26.6 ms (two runs);
  frozen panel -> (0,0) 440 / 575 ms (gui timeout 0.5 s); program crash -> (0,0) 276 / 284 ms (lease 0.3 s / LINK_LOST 300 ms).

## Issues
1. Component cutouts (switch, fuse holder, jack, GX20) have no maker drawings; values are ASSUMED - re-run after measuring.
2. B2 needed an inner M5 hinge + one outer M5 bolt (symmetric 2-bolt clamp would overlap the other guide by >= 1.2 mm).
3. B1/B2 only fit tubes at 60 mm centre spacing; other spacing needs the B3 bridging plate (not modelled).
4. The jack's finger space is exactly 15.0 mm (no margin).

## Decisions needed from Ahmed
1. Connector: 12-pin with IN1/IN2 per side and +3V3 encoder supply (prompt listed 10 pins and +5 V) - accept?
2. B2 hinge layout - accept?
3. Apply the C3 diff to detect_stream.py (PWM defaults 0)? Add the C4 radio stop?

## One next action
Ahmed reviews the rear-panel layout (`preview_v5_1_rear.png`) and the two deviations above; then measure the bought
switch/fuse holder/jack/connector and re-run `pod_v5_1.py`.
