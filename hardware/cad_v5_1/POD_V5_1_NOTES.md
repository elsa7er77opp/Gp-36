# Pod v5.1 - self-powered pod + tube guides B1/B2 (2026-11-26)

**Status: built and checked in software only. Not printed, not measured, not FEA, not approved for manufacture.**
All component envelopes are web-sourced or ASSUMED (`pod_v5_1.py` `ENV_SRC`, `BOM_v5_1.csv`). Cars not received.
Owner decisions: `review/plan_W10/PROMPT_CAD_V5_1_POWER.md` (self-powered pod, L298N off the pod, one keyed connector, no
physical E-stop, STOP on the screen) and `review/plan_W10/PROMPT_TUBE_GUIDES.md` (B1 U-bolt + V-saddle, B2 sleeve clamp).

Files: `pod_v5_1.py` (model + checks), `render_views_v5_1.py`, `out/` (STEP assembly + parts, STL, `v5_1_report.json`,
`preview_v5_1_*.png`), `BOM_v5_1.csv`, `CONTROL_PANEL_PROPOSALS.md` (C3 diff, C4 radio stop),
`../wiring/WIRING_v3_2026-11-26.md` (+ `wiring_diagram_v3.png`), `../cad_v5/ICD_POD_TO_VEHICLE_v2.md`.
cad_v4 and cad_v5 files were imported, never edited (v4 `pod_cad.py`, v5 `pod_interface_v5.py`).
Run: `%USERPROFILE%\.venvs\gp36_cad28\Scripts\python pod_v5_1.py` then `render_views_v5_1.py` (from this folder).

## 1. What changed from v5 (sensors unchanged)
Unchanged: plate 200 x 120, rails (y = +-30, 5 mm neck), tower 175 mm, camera pivot 160 mm above the plate bottom
(deck + 175 mm with a Type A guide), camera and TF-Luna tilt arcs, HC-SR04 positions and yaw arcs, IMU plates, cable
pass-throughs at (-58, 0), (0, 0), (28, 0).

| Item | v5.1 | Why |
|---|---|---|
| L298N + 4 standoffs | **removed** | owner decision: driver on each vehicle |
| Battery 2 x 18650 holder (77 x 41 x 21) | flat on the plate under the perfboard, centre (-29.5, 0), in a printed **battery_cradle** (end walls + low lips, 4 x M3 to the plate) held by a 15 mm hook-and-loop strap through two strap loops; **no glue** | lowest and most central place that is not under any sensor view; clear of both pass-throughs |
| Perfboard standoffs | 12 mm -> **30 mm** (same 4 slots) | room for battery (21) + cradle floor (2) + strap |
| LM2596 | moved to (-62, 30), rotated 90 deg, 5 mm standoffs, 2 new M3 holes | freed rear area; clears the rear-panel parts |
| 2S BMS (46.7 x 23 envelope) | in a printed **bms_tray** at the rear right (2 x M3) | freed L298N area, under the connector body |
| Rear **power_panel** (3 mm wall, 60 mm high, 108 mm wide, base + 3 gussets, 2 x M3) | GX20 12-pin connector (-36, 24), charge jack (-1, 20), rocker switch (36, 20), fuse holder (14, 52) as (y, z) on the rear face | switch, fuse and jack reachable from the rear without removing anything; connector at the rear edge |
| Plate | v5 plate + 10 new M3 holes (LM2596 2, cradle 4, BMS tray 2, panel 2). The old L298N and LM2596 slots stay as unused holes | import v5 unchanged |

## 2. Verification (`out/v5_1_report.json`, CadQuery 2.8.0)
- All printed parts (plate, tower, brackets, IMU plates, cradle, BMS tray, panel, B1 x2, B2 upper/cap x2, 7 sleeves) are
  **single valid solids** and fit the assumed 220 x 220 x 250 bed. STEP re-import valid for plate, panel, B1, B2 upper, B2 cap.
- **Interference list empty at 0.001 cm3** for the pod with all new envelopes, and for each case B1/B2 x tube 20/35 mm
  (pod + both guides + dummy tubes + U-bolts or sleeves). First run found 1 hit (cradle lip vs moved LM2596 board,
  0.006 cm3); lips shortened to y = +-7.5, re-run clean.
- Rail vs groove overlap 0.0 cm3 both sides for B1 and B2; all guides below the plate (top z = -5.0).
- **Sensor views:** 0 vertices of the new parts/envelopes inside the camera (33 deg half-angle, ASSUMED), TF-Luna (1 deg)
  or HC-SR04 (15 deg) cones.
- **Finger access** (rear face, outline-to-outline): switch min 15.6 mm (to fuse cap), jack min 15.0 mm (to connector
  flange) - both >= 15 mm (the jack is exactly at the limit).

## 3. Mass and centre of mass (upper bound of KNOWN items; `mass_and_com`)
| | v5 (with L298N, no battery) | v5.1 |
|---|---|---|
| Known items | 432.1 g | **602.0 g** |
| Centre of mass (x, y, z) mm | (30.98, -1.18, **42.35**) | (9.07, -0.95, **35.87**) |
Change in CoM height: **-6.48 mm** (lower), and 21.9 mm further back. Printed parts at 100 % PLA (1.24 g/cm3); cells
46 g each (2020 spec max); holder, BMS, switch, fuse holder, jack, connector masses ASSUMED (BOM). Not included: OLED,
perfboard, capacitors, terminals, fasteners, wiring, U-bolts. R11 (pod <= 1 kg): known items 602.0 g, margin 398 g for
the unsourced items. Guides (vehicle side, 100 % PLA): B1 pair 390.6 g; B2 pair 277.4 g + one sleeve pair.
Use these numbers for the SolidWorks Simulation load case (not run).

## 4. Tube guides (Type B, vehicle side; requirement: round tube 20-35 mm, tubes at the rail spacing 60 mm)
Both keep the v5 groove (0.3 mm per flank), front stop and M3 lock with insert pilot. Guide width limited to 29 mm on
the inner side so the two guides keep a **2.0 mm gap** at y = 0 (rail spacing 60 mm is fixed by the pod).

**B1 - V-saddle + 2 x M6 U-bolts** (150 x 58 x 24.6 mm): 90 deg V underneath (apex 11.2 mm below the guide top, 13.4 mm deep)
with a 1.5 mm rubber-pad recess; tube contact is 7.07 mm (D20) to 12.37 mm (D35) below the apex, inside the 13.4 mm V.
Two U-bolts (ASSUMED M6, leg centres 42 mm, inner width 36 mm - one size for the whole 20-35 mm range), legs through
6.6 mm holes; nuts + DIN 433 washers (OD 11) in 11.6 mm counterbores 8 mm deep so nothing reaches the plate.
Walls: hole to outer face 4.7; counterbore to side face 2.2; hole to pad recess 2.18; groove floor to recess 2.78 mm.

**B2 - hinged sleeve clamp** (upper 150 x 60 x 42, cap 40 x 60 x 21.6): two halves around a 38.2 mm bore, 1 mm gap at
the parting plane so the bolts squeeze the sleeve. **Change from the prompt geometry, for Ahmed's review:** a symmetric
clamp with one M5 bolt on each side needs >= 30.6 mm half-width, so the two guides would overlap by >= 1.2 mm at the
60 mm rail spacing. B2 therefore uses an **M5 hinge pin on the inner side + one M5 clamp bolt on the outer side** (still
2 x M5 bolts + nuts). Sleeves for 20/22/25/27/30/32/35 mm: bore = D + 0.2 mm, 2 mm axial slit, wall 9.0 mm (D20) to
1.5 mm (D35). Walls: bolt hole to bore 2.15; head pocket to outer face 2.25; pin hole to bore 2.85; knuckle wall 2.25 mm.

**B3 bridging plate (option, not modelled):** if the tubes are not 60 mm apart, a flat plate clamped to both tubes
(B1 saddles underneath) carries a Type A guide pair on top.

### How to choose and fit (per car)
1. Measure tube diameter (calipers) and centre spacing. 60 +- 2 mm: B1 or B2 directly; otherwise B3.
2. B1: any 20-35 mm tube; fit the rubber pad; tighten U-bolt nuts evenly. B2: print the sleeve for the nearest size
   not smaller than the tube (sizes above); if the tube is between sizes, use the smaller sleeve and check the 1 mm gap.
3. Slide the pod in from the rear, lock the M3 set screw, set camera tilt (ICD v2 section 4), run calibration (A8).

### Print settings (proposal)
PLA for indoor prototype, PETG for the final guides and panel. 0.2 mm layers, 4 perimeters, 40 % gyroid for guides and
cradle; guides printed groove up (B1, B2 upper), cap flat face down, sleeves standing on end; power panel lying on its
back face; plate as v5 (upside down, rails up).

## 5. Open items / decisions for Ahmed
1. Connector: 12 pins (keeps IN1/IN2 per side for braking) and +3V3 (not +5 V) for the encoders - deviations from the
   prompt list, reasons in WIRING_v3 section 2.
2. B2 hinge layout (above).
3. Measure on arrival: BMS board, switch cutout, fuse holder, jack, connector panel hole; then re-run `pod_v5_1.py`.
4. SolidWorks Simulation with the section 3 masses (after the car is chosen); test print of a guide section (needs go-ahead).
