# Preliminary adjustable pod CAD — notes (v3, components from the component sheet)

Prepared 2026-11-20 (Stage S1, PROJECT_PLAN.md). **Preliminary, NOT manufacturing-ready.** The lab car (deck size, hole pattern, wheels, lower deck) is not measured and only the ESP32 DevKit has arrived. Printing or drilling needs confirmed measurements and Ahmed's approval.

## What changed from v2
- Real mounting holes where a source gives them (L298N 37 mm square, GY-521 15.5 mm, HC-SR04 transducers 26 mm + corner holes ~42 × 17); the rest are marked ASSUMED below.
- Tilt joints redone: each camera/TF-Luna cradle has two 5 mm side ears with M3 heat-set inserts at the pivot and at a 12 mm lock radius; short M3 × 8 screws go through the tower flanges into the ears, so no screw crosses a sensor.
- Fasteners, standoffs and spacers are now in the assembly, and the interference check covers them.
- New outputs: `BOM.csv`, `GP36_pod_drawings_preliminary.pdf` (5 sheets) and `checks.json`.

## Files
| File | What it is |
|---|---|
| `out/gp36_pod_preliminary_assembly.step` | **Main file** — the whole pod (printed parts + components + fasteners). Open in CATIA / SolidWorks as STEP. |
| `out/<part>.step` / `.stl` | 8 printed parts: adapter_plate, tower, cam_bracket, luna_bracket, us_bracket_L/R, imu_plate_L/R |
| `out/components/*.step` | 55 component and fastener bodies placed in assembly position |
| `out/GP36_pod_drawings_preliminary.pdf` | Sheet 1 assembly views, 2 plate, 3 tower, 4 brackets, 5 BOM |
| `out/BOM.csv` | Printed parts, component-sheet items (with sheet line numbers) and lab-stock fasteners |
| `out/parts_report.json`, `out/checks.json` | Parameters, assumptions, volumes, interference list, validity, bed fit, mass |
| `out/preview_*.png` | Software previews only — the report figure will come from CATIA |

Rebuild: `python pod_cad.py` → `python render_views.py` → `python drawings_bom.py` (CadQuery 2.8). Axes: X forward, Y left, Z up; origin = centre of the adapter plate, bottom face; mm.

## Components (from `Elreefy_Ahmed_23022692_Items_Sheet.xlsx`)
| Sheet line | Component | Qty | Size used (mm) | Mounting used | Source |
|---|---|---|---|---|---|
| 1 | ESP32-CAM AI-Thinker | 1 | 27 × 40.5 × 4.5 (+ lens) | cradle on tower | DFRobot DFR0602 wiki |
| 3 | ESP32 DevKit V1 30-pin | 1 | 51.8 × 28.2 | female headers on perfboard; Ø2.8 holes 43.9 × 23.8 | Fritzing forum measurement — **measure the delivered board** |
| 4 | TF-Luna | 1 | 35 × 21.25 × 13.5 | cradle under camera | Benewake product page |
| 5 | HC-SR04 | 2 | 45 × 20 × 15 | 2 × Ø16.6 holes 26 apart, 4 × M2 ~42 × 17 | ProtoSupplies; SparkFun forum measurement |
| 6 | MPU6050 GY-521 | 2 | 21 × 16 | 2 × M3, 15.5 apart, 6 mm spacers | openelab / Flux Workshop pages |
| 7 | OLED 0.96" SSD1306 | 1 | 27.3 × 27.8 | 4 × M2 — **positions ASSUMED** | LCDwiki (size only) |
| 8 | L298N | 1 | 43 × 43 × 27 | 4 × M3, 37 mm square, 12 mm standoffs | Infusion Systems |
| 14 | LM2596 | 1 | 43.6 × 21 × 14 | 2 diagonal M3 — **positions ASSUMED** | AZ-Delivery datasheet (size) |
| 17 | Perfboard 7 × 9 cm | 1 | 70 × 90 × 1.6 | 4 × M3, 12 mm standoffs | sheet line 17 |
| 18 | Capacitor 1000 µF / 16 V | 2 | Ø10 × 17 | on perfboard | typical — measure |
| 21 | Screw terminal 2-pin 5.08 | 4 | 10.2 × 7.6 × 10 | on perfboard | typical — measure |
| 23 | Nylon standoff M3 × 12 | 10 | Ø5.5 × 12 | perfboard 4, L298N 4, LM2596 2 | sheet line 23 |
| 24 | LM393 speed sensor | 2 | 32 × 14 × 7 | at the wheels (car not measured) | RobotShop WPSE347 |
| 10–12 | 2 × 18650 + holder + BMS | 1 | holder 77 × 41 × 21 | car lower deck — **ASSUMED** | 18650 format; holder measure |

Not on the pod: ESP32-CAM-MB (2), charger (13), jumpers (15–16), resistors (19, on perfboard), USB cable (20), breadboard (22), spares (25–27).

## Layout (default parameters)
- **Adapter plate** 200 × 120 × 4 (PDS R11 deck envelope), 4 long vehicle slots (car pattern unknown), module holes, cable holes.
- **Front tower** (U-channel, 175 high, 50 wide, slides ±8 mm): ESP32-CAM pivot at z 160, pitch −35° … +5° (default −15°); TF-Luna pivot at z 112, pitch −20° … +10° (default 0°); OLED on the back face.
- **HC-SR04** at the front corners (Y ±48, 30 mm up), yaw 0 … 30° outward (default 15°) on an M3 pivot + arc slot.
- **IMUs** at X 35, Y ±50 on 6 mm spacers.
- **Electronics**: perfboard + DevKit in the middle, L298N and LM2596 at the rear, all on 12 mm standoffs.

## Checks (software only, 2026-11-20)
- Interference check, all printed parts + components + fasteners: **none** (`interferences_cm3: []`).
- All 8 printed parts are single valid solids and fit an **assumed** 220 × 220 × 250 mm print bed (confirm the lab printer).
- Printed PLA at 100 % infill (upper bound): **292.4 g** (`checks.json`). Known component masses are listed with sources; ESP32-CAM, DevKit, OLED, perfboard and small parts are not weighed, so R11 (≤ 1 kg) is still open.

## Open items before manufacture
1. Measure the lab car (deck, holes, height, wheels, lower deck) and each delivered module; update `components.py` / `PARAMS`, rebuild, re-check.
2. Confirm OLED and LM2596 hole positions on the delivered boards (marked ASSUMED).
3. Sight lines: HC-SR04 beams vs wheels; camera field of view at −15° vs the planned look-ahead distance.
4. Weigh the parts for the mass and centre-of-mass check; static FEA of the tower and brackets (Gantt 3.4).
5. These positions and angles are the starting values for camera–range calibration (A8); log every bracket change with a calibration version.
