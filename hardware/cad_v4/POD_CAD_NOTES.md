# Preliminary adjustable pod CAD — notes (v4: real component models, pod only)

Prepared 2026-11-20 (Stage S1, PROJECT_PLAN.md). **Preliminary, NOT manufacturing-ready.** **Scope: the pod only** — the car is not designed here. The fixing pattern to the car, the battery and the wheel encoders wait until the supervisor approves the pod and the car is seen (Eng. Mostafa contacted). Only the ESP32 DevKit has arrived; nothing is measured yet.

## What changed from v3
- **Components are now real-looking models, not blocks.**
  - Downloaded (unchanged geometry, see `vendor_models/SOURCES.md`): HC-SR04 (Tinkerforge), GY-521 (GrabCAD/usini), OLED 0.96" (the-this-pointer), LM2596 (YAAJ).
  - Modelled here in detail from datasheet dimensions: ESP32-CAM (lens, module can, microSD, pins), TF-Luna (Benewake datasheet A05 Fig. 1: ears with 2 × Ø2.2 holes 30.5 apart, 2 × Ø10.5 lenses), ESP32 DevKit V1 (WROOM-32, USB, buttons, 2 × 15 pins), L298N (red PCB, finned heatsink, Multiwatt chip, 3 blue terminals), 1000 µF capacitors, KF301 terminals, perfboard with its 2.54 mm hole grid, female headers with sockets, nylon hex standoffs.
  - Each component is a sub-assembly with coloured pieces (PCB, metal, pins, plastic), so it shows in its real colours in CATIA.
- **Design changes forced by the real models:**
  1. HC-SR04 bracket: corner holes now follow the model (42.54 × 17.6, Ø2.4), a window for the crystal on the sensor front, and a pocket for the header solder joints.
  2. LM2596 holes now follow the model: 2 × Ø3.2, diagonal, 30.48 × 16.5 (plate and standoffs moved).
  3. OLED turned so its pin header is on top, with a 13 × 5 mm slot in the tower for the pins/wires.
  4. DevKit raised 2.5 mm, because its male-header spacer sits on the female headers.
- Car-side parts (battery, LM393 encoders) are removed from the model; they stay in `BOM.csv` marked "on the car".

## Files
| File | What it is |
|---|---|
| `out/gp36_pod_preliminary_assembly.step` | **Main file** — the whole pod: 8 printed parts + 52 components (103 coloured pieces). Open in CATIA as STEP. |
| `out/<part>.step` / `.stl` | 8 printed parts: adapter_plate, tower, cam_bracket, luna_bracket, us_bracket_L/R, imu_plate_L/R |
| `out/components/*.step` | one STEP per component, placed in assembly position |
| `out/GP36_pod_drawings_preliminary.pdf` | Sheet 1 views + close-ups, 2 plate, 3 tower, 4 brackets, 5 BOM |
| `out/BOM.csv`, `out/parts_report.json`, `out/checks.json` | BOM with sheet line numbers; parameters, assumptions, volumes, interference list, validity, bed fit, mass |
| `out/preview_*.png` | Software previews only — the report figure comes from CATIA |
| `vendor_models/` | the 4 downloaded STEP files + `SOURCES.md` (repository, commit, licence) |

Rebuild: `python pod_cad.py` → `python render_views.py` → `python drawings_bom.py` (CadQuery 2.8). The first run converts the downloaded models into `vendor_models/_cache/` (about 1 minute). Axes: X forward, Y left, Z up; origin = centre of the adapter plate, bottom face; mm.

## Licences (downloaded models)
- HC-SR04: CERN OHL v1.1.
- OLED: CC BY-NC-SA 4.0 (non-commercial, keep attribution).
- GY-521: GrabCAD user-submission licence.
- LM2596: **no licence stated** — use only inside the project; do not publish that file.

## Checks (software only, 2026-11-20)
- Interference check of all printed parts, components and fasteners: **none at 10 mm³ and none at 1 mm³** (pieces of the same component are not compared with each other).
- All 8 printed parts are single valid solids and fit an **assumed** 220 × 220 × 250 mm print bed (confirm the lab printer).
- Printed PLA at 100 % infill (upper bound): **291.0 g** (`checks.json`). Component masses are only partly sourced, so R11 (≤ 1 kg) is still open.
- The main STEP was re-opened after export (see the package log).

## Open items before manufacture
1. After the pod is approved, see the car (via Eng. Mostafa): fixing pattern, battery and encoder positions.
2. Measure every delivered module against its model. The models differ from the supplier figures in a few places, all marked:
   - OLED size: model 25.4 × 26.2, supplier 27.3 × 27.8;
   - GY-521 holes: model 16 apart, supplier 15.5;
   - HC-SR04 holes: model 42.5 × 17.6, forum 42 × 17.
3. Sight lines: HC-SR04 beams vs wheels; camera field of view at −15° vs the planned look-ahead distance.
4. Weigh the parts for the mass and centre-of-mass check; static FEA of the tower and brackets (Gantt 3.4).
5. These positions and angles are the starting values for camera–range calibration (A8); log every bracket change with a calibration version.
