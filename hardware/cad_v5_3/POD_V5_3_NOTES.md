# Pod v5.3 - final small fixes F1-F4, F6 (2026-11-28)

**Status: PRELIMINARY, software-verified only.** Not printed, not measured, no FEA, not approved for manufacture.
Envelopes web-sourced or ASSUMED. Owner request: Ahmed, chat 2026-11-28 20:52. Prompt:
`review/plan_W10/PROMPT_CAD_V5_3_FINAL.md`; review: `review/plan_W10/CAD_V5_2_FINAL_REVIEW_2026-11-28.md`.
Numbers below are from `out/v5_3_report.json` (CadQuery 2.8.0, `all_checks_pass: true`) unless another file is named.

Files: `pod_v5_3.py` (model + checks + exports; imports v5.2, older folders untouched), `render_views_v5_3.py`, `out/`
(STEP, STL, assemblies, report, PNGs, logs), `../catia_macros/capture_cad_views_v5_3.CATScript` (not run).
Run: `pod_v5_3.py` (about 13 min), then `render_views_v5_3.py`, with `%USERPROFILE%\.venvs\gp36_cad28`.

## 1. Status
| # | Fix | Status |
|---|---|---|
| F1 | HC-SR04 pitch 0..+15 deg (3 deg steps), default +9, yaw kept | DONE (software). **+9 does not fully remove ground echo - section 2** |
| F2 | Tower cap + camera lens hood | DONE |
| F3 | Electronics cover (optional) | DONE |
| F4 | Cable-tie lugs (tower back 6, plate 4) + strain-relief shelf under the GX20 | DONE |
| F5 | (review) pod and vehicle adapter masses reported separately | section 4 |
| F6 | Rear-view labels, camera-pivot dimension moved to the front | DONE (strain shelf is labelled on the tray-out view, it is behind the panel in the rear view) |

## 2. F1 - HC-SR04 bracket and ground reflection
Bracket: two printed parts per side. `us_base` keeps the v4 plate pivot + yaw arc holes and has two cheeks (pivot hole +
3 deg lock arc); `us_carrier` holds the sensor, two ears with M3 heat-set inserts, M3 x 8 pivot + lock screw per side
(ear wall around the insert 2 mm, PLA, pod side). The sensor face is **7 mm further forward** than v5.2 (needed so the tilted
carrier clears the tower); the axis is 35.3 mm above the plate bottom at +9 (v5.2: 34). Pose sweep yaw 0/15/30 x pitch
0/3/6/9/12/15 (18 poses, both sides): no interference.

**Correction to the review:** plate bottom is 15 mm above a flat deck (guide), not 18; level axis = deck + 49 mm.

Distance where the lower beam edge reaches flat ground (m), and the lowest height the cone covers at 0.5 m (mm above
ground; LOCAL_STOP_CM = 50). "-" = never reaches the ground.
| Mounting, surface height | hit, half 15: level / +9 / +15 | hit, half 7.5: level / +9 / +15 | lower edge at 0.5 m, half 15: level / +9 / +15 |
|---|---|---|---|
| flat deck 100 | 0.56 / 1.43 / - | 1.13 / - / - | 15 / 98 / 151 |
| flat deck 200 | 0.93 / 2.38 / - | 1.89 / - / - | 115 / 198 / 251 |
| flat deck 300 | 1.30 / 3.33 / - | 2.65 / - / - | 215 / 298 / 351 |
| flat deck 400 | 1.68 / 4.28 / - | 3.41 / - / - | 315 / 398 / 451 |
| bridge (D20 tube top) 100 | 0.66 / 1.68 / - | 1.34 / - / - | 42 / 125 / 178 |
| bridge (D20) 200 | 1.03 / 2.64 / - | 2.09 / - / - | 142 / 225 / 278 |
| bridge (D20) 300 | 1.40 / 3.59 / - | 2.85 / - / - | 242 / 325 / 378 |
| bridge (D20) 400 | 1.78 / 4.54 / - | 3.61 / - / - | 342 / 425 / 478 |
D35 rows and the 2 m values are in `ground_table`. "Surface height" = deck or tube top above ground. Geometry only.
- The datasheet "measuring angle 15 deg" can mean half or full angle. If the half-angle is 7.5, +9 removes ground echo.
  If it is 15, **+9 still reaches the ground at 1.43 m (deck 100), inside the 2.0 m WARNING zone**; only +15 never does.
- Trade-off: tilting up misses low obstacles. At 0.5 m with half 15 and deck 100, the cone starts at 98 mm (+9) or 151 mm
  (+15), so lower obstacles may not be seen by the ultrasonic sensors. The default stays +9 as the prompt asked.
  **Decide after a ground-echo and low-obstacle test on the car (A4/A5)**; the bracket allows any 3 deg step without reprint.

## 3. F2-F4
- **Tower cap** (16.1 g): roof z 186..188 over the channel, out to x 106 (short visor), side ledges resting on the flange
  tops, rear skirt held by **2 x M3 x 12 + nuts** through two new 3.4 holes in the upright (tower changed: holes + 6 lugs).
- **Lens hood** (0.5 g, optional): half-ring visor, inner radius 8 at the lens, opening 33 deg; **fixed with double-sided
  tape** on the cradle front (no screw/snap modelled). Camera tilt -35..+5: no clash with cap or tower.
- **Cover** (21.6 g, optional): x -53.9..23.9, roof at z 47.5, vent slots in roof and +Y side, openings rear (wires/USB),
  front (sensor wires) and -Y (screw terminals); two snap hooks under the perfboard edges (snap force not analysed). It stays
  clear of the OLED (higher, z >= 75.9), the rear-panel parts and the battery door; battery tray pull-out sweep 0..60 mm clean.
- **Cable lugs** on the tower back (y +-17, z 66 / 122 / 158) and plate (x -25 / 0, y +-53) for 2.5 mm zip ties (ASSUMED).
- **Strain-relief shelf**: on the rear panel under the GX20 (z 30.5..33, out to x -64) with two side notches for a zip tie.

## 4. Mass, size
| | v5.2 | v5.3 standard | v5.3 + hood + cover |
|---|---|---|---|
| Pod known items (R11 <= 1 kg) | 649.7 g | **672.6 g** | **694.7 g** |
| CoM (x, y, z) mm | (-3.32, -1.33, 37.08) | (-0.94, -1.36, 40.49) | (-1.23, -1.24, 40.62) |
Same method and exclusions as v5.2 (100 % PLA upper bound; fasteners, wiring, OLED, perfboard, terminals excluded).
Vehicle adapter unchanged from v5.2: tube set 552.8 g printed at 100 % PETG (est. 395.6 g at 40 % infill) + steel est.
220.6 g; flat-deck guides 142.3 g.
- Overall height from a flat deck: **203 mm** (v5.2: 197) (`out/side_dims_v5_3.png`, from the model). I1 limit 260 mm.
- Overall pod bounding box (`out/footprint.txt`): x -115.0..115.5, y +-78.1, top z 188 (v5.2: x ..111.4, y +-76.5). The
  HC-SR04 assemblies overhang the 200 x 120 plate, as in v5.2 (ICD I1 envelope should allow about 231 x 157 mm).

## 5. Checks
- Pod interference empty (0.001 cm3); all printed parts single valid solids, fit the assumed 220 x 220 x 250 bed; STEP re-import valid.
- 17 vehicle cases (deck, 12 bridge, 4 flat-bar) pass: no interference with the v5.3 pod, slide-in sweep clean, saddles seated.
- Sensor cones (camera from both apex points, TF-Luna, HC-SR04 at +9 from the transducer plane): 0 vertices of the checked
  new parts inside. HC cones were checked at yaw 15 / pitch +9 only.
- Access: switch 18.8 / jack 17.9 mm (rear-face items unchanged). Vehicle-side measured walls min 3.0 mm.

## 6. Open
1. HC-SR04 pitch setting: test on the car (section 2). 2. Measure on arrival (HC-SR04 board/header, camera, connector), re-run.
3. FEA and test print (need your go-ahead). 4. CATIA macro written, not run. 5. ICD v3 still applies; heights there are unchanged
(camera unchanged), HC-SR04 and envelope notes are in this file.
