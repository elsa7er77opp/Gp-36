# Preliminary adjustable pod CAD — notes (v2, components from the component sheet)

Prepared 2026-11-20 (Stage S1, PROJECT_PLAN.md). **Preliminary, NOT manufacturing-ready.** The lab car (deck size, hole pattern, wheels, lower-deck space) is not measured and only the ESP32 DevKit has arrived. Printing or drilling needs confirmed measurements and Ahmed's approval.

## Main file to open
`out/gp36_pod_preliminary_assembly.step` — the whole pod: 8 printed parts + every component of the 29 Oct component sheet that sits on the pod. Opens in SolidWorks (File → Open → STEP). Each printed part is also in `out/<part>.step` / `.stl`, each component in `out/components/<name>.step`.

Rebuild after changing a parameter: `python pod_cad.py` then `python render_views.py` (CadQuery 2.8). Axes: X forward, Y left, Z up; origin = centre of the adapter plate, bottom face; mm.

## Components in the model (from the component sheet `Elreefy_Ahmed_23022692_Items_Sheet.xlsx`)
| Sheet line | Component | Qty in model | Outer size used (mm) | Size source |
|---|---|---|---|---|
| 1 | ESP32-CAM AI-Thinker | 1 | 27 × 40.5 × 4.5 board (+ lens) | AI-Thinker spec (DFRobot DFR0602 wiki) |
| 3 | ESP32 DevKit V1 30-pin | 1 | 51.8 × 28.2 board, Ø2.8 holes 43.9 mm apart | User measurement, Fritzing forum (DOIT DevKit V1) — **measure the delivered board** |
| 4 | TF-Luna | 1 | 35 × 21.25 × 13.5 | Benewake product page (datasheet A05: height 12.5) |
| 5 | HC-SR04 | 2 | 45 × 20 × 15 | Elecfreaks HC-SR04 datasheet |
| 6 | MPU6050 GY-521 | 2 | ~21 × 16 | Supplier page (openelab) |
| 7 | OLED 0.96" SSD1306 | 1 | 27.3 × 27.8 | **Not sourced — measure** |
| 8 | L298N | 1 | 43 × 43 × 27 | Supplier pages |
| 14 | LM2596 | 1 | 43.6 × 21 × 14 | AZ-Delivery datasheet / supplier pages |
| 17 | Perfboard 7 × 9 cm | 1 | 70 × 90 × 1.6 | Sheet line 17 |
| 18 | Capacitor 1000 µF / 16 V | 2 | Ø10 × 17 | **Typical — measure** |
| 21 | Screw terminal 2-pin 5.08 | 4 | 10.2 × 7.6 × 10 | **Typical — measure** |
| 23 | Nylon standoff M3 × 12 | 4 (perfboard) | Ø5.5 × 12 | Sheet line 23 (length); width typical |
| 24 | LM393 speed sensor | 2 | 32 × 14 × 7, 5 mm slot | RobotShop WPSE347 page |
| 10–11 | 2 × 18650 + holder | 1 | cells Ø18.6 × 65; holder 77 × 41 × 21 | 18650 format; **holder measure** |

Not in the pod model (not mounted on it): ESP32-CAM-MB programmer (2), charger (13), jumper wires (15–16), resistors (19, on the perfboard), USB cable (20), breadboard (22), spares (25–27). BMS (12) goes with the battery on the car.
Internal details (lens size and position, chip positions, transducer spacing ~26 mm, terminal layout, hole positions) are illustrative.

## Layout (default parameters)
- **Adapter plate** 200 × 120 × 4 (PDS R11 deck envelope 20 × 12 cm), 4 long vehicle slots (car pattern unknown), short slots for every module, 3 cable holes.
- **Front tower** (U-channel, 175 high, 50 wide): ESP32-CAM pivot at 160 mm, pitch −35° … +5° (default −15°); TF-Luna pivot at 112 mm, pitch −20° … +10° (default 0°), mounted under the camera on the vehicle centre line; OLED on the back face; tower slides ±8 mm.
- **HC-SR04** at the front corners (Y ±48, 30 mm above the plate), yaw 0 … 30° outward (default 15°).
- **IMUs** on plates at X 35, Y ±50 (near the front wheels), on 6 mm spacers.
- **Electronics**: perfboard with DevKit (on female headers), 2 capacitors, 4 terminals on 12 mm standoffs in the middle; L298N and LM2596 at the rear on 12 mm standoffs.
- **Battery 2 × 18650** and **LM393 encoders**: shown under the plate at ASSUMED positions (car lower deck 40 mm below; encoders at the wheels) — both depend on the car.

## Checks (software only)
- Interference check of all printed parts and components: **no overlaps** (`out/parts_report.json`, `interferences_cm3: []`).
- Printed parts PLA mass at 100 % infill (upper bound): about 286 g (table in `parts_report.json`). Component masses not weighed, so the R11 ≤ 1 kg check and the centre of mass are open.

## Open items before manufacture
1. Measure the lab car (deck, holes, height, wheels, lower deck) and every delivered module; update `components.py` / `PARAMS`, re-run, re-check interferences.
2. Sight lines: HC-SR04 beams (±15° yaw, 15° measuring angle) vs wheels/car front; camera field of view at −15° vs planned look-ahead distance.
3. Centre of mass and mass check with weighed parts; static FEA of tower and brackets (Gantt 3.4).
4. Sensor positions/angles here are the starting values for camera–range calibration (A8); log every bracket change with a calibration version.
