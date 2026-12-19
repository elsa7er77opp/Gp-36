# Pod v5.2 - fixes D1-D6 of the v5.1 design review (2026-11-28)

**Status: PRELIMINARY, software-verified only.** Not printed, not measured, no FEA, not approved for manufacture.
All component envelopes are web-sourced or ASSUMED (`pod_v5_2.py` `V52_SRC` + v5.1 `ENV_SRC`). Vehicles not received.
Owner approval: Ahmed, chat 2026-11-28 19:27 ("review the design and fix it"). Prompt: `review/plan_W10/PROMPT_CAD_V5_2_FIXES.md`.
Review: `review/plan_W10/CAD_V5_1_DESIGN_REVIEW_2026-11-28.md`. All numbers below are from `out/v5_2_report.json` (run 2026-11-28, CadQuery 2.8.0, `all_checks_pass: true`).

Files: `pod_v5_2.py` (model + all checks + exports), `render_views_v5_2.py` (labelled views, exploded views, dimensions,
bar drawing), `out/` (STEP/STL, assemblies, `v5_2_report.json`, PNGs, `run_log.txt`, `render_log.txt`), `ICD_POD_TO_VEHICLE_v3.md`.
cad_v4, cad_v5 and cad_v5_1 are imported, never edited.
Run: `%USERPROFILE%\.venvs\gp36_cad28\Scripts\python pod_v5_2.py` (about 13 min), then `render_views_v5_2.py`.

Unchanged on purpose: tower 175 mm, camera/TF-Luna/HC-SR04/IMU parts, positions and angles, plate 200 x 120, rails
(y = +-30, 0.3 mm per flank), the same four rear-panel components (connector, switch, jack, fuse), connector pinout.

## 1. D1-D6 status
| # | Fix | Status | Evidence (v5_2_report.json) |
|---|---|---|---|
| D1 | Universal tube bridge + 4 V-saddles + Type A guides on top; flat-bar variant beyond | DONE (software) | `vehicle_cases`: 12 bridge cases + 4 bar cases all `pass`, all saddles `seated` |
| D2 | Walls >= 3.0 mm around every bolt/insert/counterbore, vehicle side; B1/B2 dropped | DONE | `min_walls_mm_measured` min 3.0 mm, `min_walls_pass_ge_3mm: true` |
| D3 | Slide-out battery tray through a door in the rear panel | DONE (software) | pod interference empty; access 18.8 / 17.9 mm |
| D4 | Printed perfboard frame (posts + floor), lower stack | DONE (software) | pod interference empty |
| D5 | Lighter vehicle-side parts; pod vs adapter mass separate; pod CoM | DONE | `mass_and_com` |
| D6 | Labelled renders, exploded mounting views (deck, tubes 0/90 deg), side/rear views with dimensions | DONE | `out/labelled_*.png`, `exploded_*.png`, `side_dims_v5_2.png`, `rear_dims_v5_2.png` |

## 2. D1 - universal tube bridge (vehicle side, PETG)
- **Bridge plate** 214 x 210 x 17 mm (fits the assumed 220 x 220 bed). Main section (under the guides) 3 mm skin + 6 mm rim +
  ribs (12 mm deep) + skin windows; two **end bands** 8 mm thick (top 9 mm lower than the guide seat) carry two long slots
  (6.6 wide, along the band, centres x = -66 and 116, slot ends at +-97).
- **Type A guide pair on top** at the pod rail spacing (y = +-30), bolted with M6 low-head bolts into **captive hex nuts**
  in bosses under the skin (pockets AF 10.4, 6.5 deep).
- **4 V-saddles** (30 x 48 x 19.5, from B1: 90 deg V, 1.5 mm rubber pad) under the bands, one per tube per band. Each is
  clamped by one **square-bend M6 U-bolt (ASSUMED, leg centres 48)**: legs run in two side grooves of the saddle, up through
  the slot, washer + nut on the band top. The saddle slides continuously along the slot.
- **Spacing covered (printed bridge): 60.0 to 139.4 mm**, tubes D20-D35. Max = outer leg at the slot end; min = inner washers
  of the two saddles 1 mm apart. Tube centres are symmetric about the pod centre line.
- **Tubes along X (0 deg) or across X (90 deg):** the bridge has a second guide-bolt hole pattern (set B = set A turned
  90 deg about (25, 0)); for tubes across the driving direction the whole bridge is turned 90 deg under the guides.
  Same saddles, same range. **Change from the prompt wording, for Ahmed:** the prompt asked for a saddle bolt pattern for
  0 and 90 deg on one slot set; two crossing slot pairs on one plate cut it into separate pieces (checked: the crossed
  version is **2 solids**, `bridge_crossed_slots_solids`), so the bridge turns instead.
- **Pod slides in:** the U-bolt nuts and legs (legs cut to <= 3 mm above the nut) stay below z = -14.2 mm, under the rails
  (-11) - that is why the bands are stepped down. Sweep check of rails and every under-plate nut/screw head from x = -700 to
  the final position: no hit in any case.
- **Checks (each case = pod + all envelopes + bridge + guides + bolts/nuts + 4 saddles + pads + U-bolts + 2 dummy tubes):**
  0 and 90 deg x D20 / D35 x spacing 60.0 / 99.7 / 139.4 -> no interference at 0.001 cm3, rails vs grooves 0.0 cm3, slide-in
  sweep clean, every saddle seated (tube to both pads 0.01 mm = model under-size, saddle top to bridge 0.0, U-bolt bar to
  tube 0.06 mm).
- Tube top is 41.8 mm (D20) / 44.9 mm (D35) below the plate bottom -> camera pivot 201.8 / 204.9 mm above the tube top
  (bridge case; 175 mm above a flat deck). Re-set tilt from ICD section 4 with the real height.
- **Aluminium flat-bar variant (beyond 139.4 mm or any spacing):** two 6061 flat bars 30 x 5 (ASSUMED stock), length per car.
  Guides bolt into **tapped M6** holes in the bars; saddles hang under the bars on **2 x M6 countersunk screws** (flush top,
  so they may sit under the guides) + 5 mm steel bottom bar + nuts. 0 deg: bars along Y at x = -35 / 85, length
  max(s + 66, 116) mm. 90 deg: bars along X at y = +-55. Drawing with hole positions: `out/bar_drawing_v5_2.png`
  (example s = 200 mm: L = 266 mm); positions for any s from `pod_v5_2.bar_layout()`. Checked at s = 200, D20/D35, both
  orientations: no interference, slide clean, all seated. Bar bending not checked (open).

## 3. D2 - wall table, vehicle side (measured on the solids: BRepExtrema distance from each feature's faces to every
non-adjacent face; formula values in `min_walls_mm_formula`)
| Part / feature | min wall mm |
|---|---|
| Guide A: M6 slot + head pocket (x2) | 3.0 (pocket end to guide end; first run found **2.0**, slots moved 1 mm in) |
| Guide A: M3 lock + insert pilot (now at 5 mm depth) | 3.0 |
| Bridge: saddle slots (x2) | 8.0 |
| Bridge: guide bolt + captive nut, set A (x4) / set B (x4) | 3.0 / 3.5 |
| Saddle: U-bolt leg grooves (x2) | 4.7 (formula, perpendicular to the V: 3.32) |
| Flat bar: hole edge distance (aluminium) | 5.7 (9 mm to the centre) |
Guide A v5.2 vs v5: outer half-width 25 -> 29, bolt line 17 -> 19 mm from the rail centre, slot 14 -> 15 mm from the ends,
lock/insert 3 -> 5 mm deep (v5 pocket-to-outer wall was 1.5 mm, insert to top 1.0 mm).
**B1 and B2 dropped:** at the fixed 60 mm rail spacing the guide half-width is limited to 29 mm; B1 needs >= 29.8 mm for a
3 mm wall beside its nut counterbore (21 + 5.8 + 3); B2 (v5.1 report: bolt hole to bore 2.15, knuckle wall 2.25, bore to
groove floor 2.6, sleeve wall at D35 1.5, knuckle already 1.0 mm from the inner face) has no width left to add 0.75-1.5 mm
per wall inside the 29 mm limit. The bridge covers 60 mm tubes too. All vehicle-side parts in PETG.

## 4. D3 / D4 - pod internals
- **Rear panel** moved to the plate edge (x -100..-97), 88 mm high (z 4..92). Opening 87.2 x 26 at the bottom; two feet
  along X (x -97..-53.5, 4 x M3 to the plate, new holes at (-85/-65, +-48.3)) with inner lips = **tray guides**.
  Components moved up (same parts): connector (-36, 48), switch (36, 48), jack (0, 76), fuse (-36, 77) as (y, z).
  Finger access: switch 18.8 mm (to the door screw), jack 17.9 mm (to the connector) - both >= 15.
- **Battery door** 104 x 29 x 3, vent slots, held by **1 x M3** (into an insert in the panel) + 1 printed locating pin.
- **Battery tray** (3.2 mm floor, 10 mm walls, vents, finger hole in the rear wall) holds the 2 x 18650 holder with 2 x M3
  (holder holes ASSUMED - check the bought holder; backup: hook-and-loop strap). Unscrew the door, pull the tray: cells
  reachable without touching the perfboard. The rear pass-through (-58, 0) is now under the tray (all vehicle signals use
  the GX20 connector; (0, 0) and (28, 0) stay open).
- **Perfboard frame** (D4): 4 printed posts dia 10 on a 2 mm floor, perfboard bottom 25 mm above the plate bottom (v5.1: 34,
  v4: 16), each post through-bolted (one M3 x 30 per corner, plate slot -> post -> perfboard). The floor carries the BMS
  tray and the LM2596 bosses (both now under the perfboard). Front posts have a flat at x = 19.7 below z 7.5 to clear the
  unchanged IMU plates. Stack stiffness not analysed (FreeCAD FEA open).
- Plate = v5 plate + 4 holes; the v4 slots of the removed L298N / old LM2596 stay as unused holes.

## 5. D5 - mass and centre of mass (upper bounds; not weighed)
| | v5.1 | v5.2 |
|---|---|---|
| Pod known items (R11 <= 1 kg) | 602.0 g | **649.7 g** (printed 434.6 at 100 % PLA + components 215.1) |
| Pod CoM (x, y, z) mm | (9.07, -0.95, 35.87) | **(-3.32, -1.33, 37.08)** |
| Vehicle adapter, tubes | B1 pair 390.6 g (100 % PLA) | bridge + 2 guides + 4 saddles **552.8 g** at 100 % PETG; rough 40 % infill estimate **395.6 g**; + steel hardware est. 220.6 g + pads 11.4 g |
| Vehicle adapter, flat deck | - | 2 Type A guides 142.3 g (100 % PETG) |
Pod grew 47.7 g (taller panel, door, tray, frame); CoM 12.4 mm further back and 1.2 mm higher. Per part (100 %): bridge
310.3 g (est. 230.0 at 40 %), guide A 71.2 g, saddle 25.1 g. Same exclusions as v5.1 (OLED, perfboard, capacitors,
terminals, fasteners, wiring). The 40 % figure is a shell+infill estimate, not a slicer value.

## 6. Other checks
- All printed parts single valid solids and inside the assumed 220 x 220 x 250 bed; STEP re-import valid (plate, panel,
  tray, frame, guide A, bridge, saddle).
- Sensor cones (same ASSUMED half-angles as v5.1): 0 vertices of the new pod parts or of the vehicle adapter (0 and 90 deg,
  max spacing) inside any cone.
- Guides below the plate (top z = -5.0); rails vs grooves 0.0 cm3.
- Main dimensions (out/side_dims_v5_2.png, rear_dims_v5_2.png, from the model): plate 200 x 120, tower 175 above the plate top, rail spacing 60, overall height 197 mm from a flat deck (guide bottom) to the top, camera pivot 175 above the deck.

## 7. Open items / decisions for Ahmed
1. Bridge turns 90 deg for tubes across X (instead of one plate with both slot sets) - OK?
2. Rear panel components moved up (panel 88 mm high) to fit the battery door - OK?
3. U-bolt type: square-bend M6, leg centres 48 (or 2 x M6 bolts + steel bottom bar) - to buy/measure.
4. Flat-bar variant: tapped M6 in 5 mm aluminium (light load; or rivet nuts) and bar bending - check when the car is known.
5. Measure on arrival: battery holder (holes), BMS, switch, fuse holder, jack, connector, U-bolts; re-run.
6. FEA (FreeCAD, `review/plan_W10/PROMPT_FEA_FREECAD.md`) with the section 5 masses; test print of a guide + saddle section (needs go-ahead).
