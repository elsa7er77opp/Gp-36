# Pod mass budget (R11) and tower cantilever hand-check — 2026-11-23
Status: CALCULATED from assumed/sourced inputs. Not measured. Not a FEA result. Cars not received.

## 1. Mass budget (R11: pod <= 1 kg)
| Item | g | Source |
|---|---|---|
| 8 printed PLA parts, 100 % infill (upper bound) | 291.0 | hardware/cad_v4/out/checks.json |
| TF-Luna | <5 (use 5) | Benewake product page (in checks.json) |
| HC-SR04 x2 | 17.4 | Adafruit 3942 (8.7 each, in checks.json) |
| L298N | 30 | supplier approx. (checks.json) |
| LM2596 | 10.5 | AZ-Delivery datasheet (checks.json) |
| GY-521 x2 | 3.6 | openelab approx. (checks.json) |
| ESP32-CAM | 10 | arducam.com / manuals.plus spec table (another listing says 8) |
| ESP32 DevKit | 9.6 | Adafruit ESP32 dev board product page (same class, NOT the exact DOIT V1 board) |
Known sum = 377.1 g -> margin to 1000 g = 622.9 g.
Not yet sourced: OLED, perfboard, capacitors, terminals, fasteners, wiring. R11 stays OPEN until parts are weighed; it fails only if these unknowns exceed ~620 g.

## 2. Tower cantilever, quasi-static, fixed base
Inputs (ASSUMED, from pod_cad.py params): section b=50 mm x t=5 mm (weak axis, I=b t^3/12), h=175 mm; camera+bracket 22.2 g at 160 mm; TF-Luna+bracket 20.3 g at 112 mm; tower self mass 118.8 g (upper bound) uniform.
Material: PLA E = 2.15 GPa, strength 32.4 MPa (layer direction, Z) — PolyMax PLA TDS v5.4. Alternative Prusament PLA: E 2.3 GPa, yield 51 MPa horizontal.
Acceleration is a SWEEP (the real value is unknown until the car is run).
| a (g) | base moment N·m | sigma MPa | safety factor (32.4 MPa) | slope at camera (deg) |
|---|---|---|---|---|
| 1 | 0.16 | 0.76 | 42 | 0.51 |
| 2 | 0.32 | 1.53 | 21 | 1.02 |
| 3 | 0.48 | 2.29 | 14 | 1.53 |
| 5 | 0.80 | 3.82 | 8.5 | 2.55 |
Reading: strength is not the issue; STIFFNESS is. Slope at the camera (thin plate loaded across its thickness, worst case) is ~1 deg at 2 g. Camera tilt error shifts the ground range, so the camera cradle needs ribs/flange stiffness or a lock. The real tower has a flange (flange_depth 35 mm) that is NOT in this bound. Check orientation of loads vs section in CAD, then confirm in SolidWorks Simulation after the tower height is frozen.
Excluded: vibration/resonance, joint compliance, bolt preload, creep, heat.

## 3. Heat (PLA) — data sheets
Glass transition 50-60 C (PolyPlus TDS); HDT 1.8 MPa: 55 C (Prusament TDS), 52 C (PolyMax TDS). Vendor guidance: dark parts in sun can reach +20-30 C over ambient (qidi3d), keep >=20 C margin between HDT and service temperature. So PLA is OK for indoor prototype only; final in PETG/ASA if used in sun.

## 4. Update 2026-11-23 (Stage 62, Claude Code): tower with its real channel section
Status: CALCULATED, quasi-static. **Not CAD-kernel verified:** CadQuery is not installed, so `tower_sections` from `v5_report.json` does not exist yet. The section was rasterised (0.1 mm) from the cut list in `hardware/cad_v4/pod_cad.py::tower()`. Not FEA, nothing measured. Script and output: `review/stage62/v5_static_review.py`, `review/stage62/v5_static_review.json`.
Inputs: same masses, positions, E 2.15 GPa and strength 32.4 MPa as section 2; fixed at z=0. Checks: the script reproduces the old plate result (0.764 MPa, 0.511 deg at 1 g); raster I at z=130 equals the exact channel value (81,934 mm4).

| z (mm) | Area mm2 | I fore-aft mm4 | I lateral mm4 |
|---|---|---|---|
| 40 (wire window) | 454.0 | 78,684 | 218,151 |
| 80 | 530.0 | 81,934 | 200,576 |
| 130 | 530.0 | 81,934 | 200,576 |
| 150 (lock-hole arc) | 481.2 | 74,817 | 174,696 |

Fore-aft load (old plate values in brackets):
| a (g) | sigma max MPa | safety factor | slope at camera (deg) |
|---|---|---|---|
| 1 | 0.041 (0.76) | 783 (42) | 0.003 (0.51) |
| 2 | 0.083 (1.53) | 392 (21) | 0.006 (1.02) |
| 3 | 0.124 (2.29) | 261 (14) | 0.009 (1.53) |
| 5 | 0.207 (3.82) | 157 (8.5) | 0.015 (2.55) |

Lateral load at 5 g: sigma 0.078 MPa, safety factor 416, slope 0.006 deg.
Reading: the section 2 stiffness concern came from the 50x5 plate bound and does not apply to tower bending. This does NOT show the camera is stable: excluded are foot and M3 joint compliance (now likely the larger term, not quantified), torsion of the open channel, bracket and pivot compliance, vibration/resonance, print-layer effects, creep and heat. Confirm with the CAD section and SolidWorks Simulation.
Script note: `tower_section()` in `pod_interface_v5.py` labels `Value(3,3)` as lateral, but for a face in the XY plane that is the polar moment. Lateral bending needs `Value(1,1)`.

## 5. Update 2026-11-23 (Stage 62, Claude Code): tower check from the CAD sections
Status: CALCULATED, quasi-static, from CadQuery 2.8.0 sections. Not FEA, nothing measured. **This replaces the section 4 numbers**, which came from a raster of the cut list. Sources: `hardware/cad_v5/out/v5_report.json`, `hardware/cad_v5/tower_check_v5.py`, `hardware/cad_v5/out/tower_check_v5.json`.
Inputs: masses, positions, E 2.15 GPa and strength 32.4 MPa from section 2; base moment 159.12 N*mm per g. Bound: highest M*c/I over the four CAD sections, and the weakest section's I over the full height.

| z (mm) | Area mm2 | Iyy fore-aft mm4 | Ixx lateral mm4 |
|---|---|---|---|
| 40 | 453.5 | 78,470.2 | 217,862.1 |
| 80 | 530.0 | 81,934.4 | 200,576.7 |
| 130 | 530.0 | 81,934.4 | 200,576.7 |
| 150 | 484.3 | 75,529.1 | 176,345.9 |

Fore-aft (old 50x5 plate values in brackets):
| a (g) | sigma bound MPa | safety factor | slope at camera (deg) |
|---|---|---|---|
| 1 | 0.059 (0.76) | 549 (42) | 0.0035 (0.51) |
| 2 | 0.118 (1.53) | 275 (21) | 0.0070 (1.02) |
| 3 | 0.177 (2.29) | 183 (14) | 0.0106 (1.53) |
| 5 | 0.295 (3.82) | 110 (8.5) | 0.0176 (2.55) |

Lateral at 5 g: sigma 0.113 MPa, safety factor 287, slope 0.0075 deg.
Reading: tower bending is not the limiting case. Excluded and still open: foot and M3 joint compliance, channel torsion, bracket/pivot compliance, vibration, print-layer effects, creep and heat. Camera stability is not verified.
Mass with v5 (100 % infill upper bound, `v5_report.json`): pod printed parts 345.9 g + known components 86.1 g = 432.0 g; with both car guides (141.2 g) = 573.2 g. Unsourced items remain excluded.
