# Interface Control Document — GP36 perception pod to vehicle (v3, 2026-11-28)
v3 = copy of v2 (hardware/cad_v5/ICD_POD_TO_VEHICLE_v2.md, kept unchanged) + section 6 (pod v5.2: universal tube bridge, Type A guide v5.2, battery door, masses). Where earlier rows conflict, section 6 wins, then section 5. PRELIMINARY, software-verified; envelopes ASSUMED.
Status: DRAFT, owner-approved approach (2026-11-26). Interface values are design REQUIREMENTS set by the GP36 team, not measurements of a vehicle. Vehicles not yet received.

## 1. Concept
- Pod (fixed, vehicle-independent): adapter plate 200 x 120 mm with two dovetail rails underneath, tower 175 mm, sensors. Source: hardware/cad_v5/.
- Vehicle guide (variable, one pair per vehicle): slides onto the rails, locked by one M3 screw; fixed to the vehicle by its own method. Two guide types:
  - Type A, flat deck: guide blocks bolted through M6 slots (exists in cad_v5, M6 head height <= 4 mm).
  - Type B, tube frame: guide blocks clamped to two parallel tubes (to be designed; tube range below is assumed).

## 2. Requirements on the vehicle (what any car must provide)
| ID | Requirement | Value (design requirement) | Reason / source |
|---|---|---|---|
| I1 | Free mounting envelope | >= 200 x 120 mm footprint, >= 260 mm clear height above mounting surface | Pod plate size (PDS R11 deck 20 x 12 cm); tower 175 mm + camera bracket |
| I2 | Mounting surface height above ground | <= 400 mm | Camera tilt arc -35..+5 deg keeps blind zone ~0.4 m up to ~400 mm (calc, assumed vertical FOV 43 deg, see section 4) |
| I3a | Type A fixing | flat, rigid area; 4 x M6 through holes or slots, positions per guide drawing | cad_v5 guide |
| I3b | Type B fixing | two parallel tubes, diameter range TBD (proposed 20-32 mm, ASSUMED), spacing to be measured | steel tube frame seen in video 2026-11-23 |
| I4 | Orientation | rails parallel to driving direction; mounting surface level within +-2 deg (tilt is re-calibrated per car) | camera calibration A8 |
| I5 | Forward view | no vehicle part inside the camera / TF-Luna / HC-SR04 field of view in front of the pod | sensing |
| I6 | Keep-out | no fixing on moving parts (chain, sprockets, bearings, wheels) or hot parts | safety |
| I7 | Payload | vehicle carries pod mass <= 1 kg (known items upper bound 432 g, 573.2 g with guides) | PDS R11; MORNING_CAD_2026-11-23.md |
| I8 | Power and signal | battery and motor driver location to be agreed; cable path to the plate pass-throughs | wiring v2 |
| I9 | Electrical isolation | pod electronics must not touch a metal frame (printed parts / nylon standoffs isolate) | steel frame |

## 3. Per-vehicle steps when a car arrives
1. Measure I1-I3 and the deck/tube height. 2. Choose guide Type A or B and set its parameters. 3. Print guides, fit, lock. 4. Set camera tilt from the table in section 4 and re-run calibration (A8). 5. Log the vehicle record (photos, measurements, tilt, calibration version).

## 4. Camera height and tilt (calculated, not measured)
Camera height above ground = mounting surface height + 175 mm (cad_v5; the older TOWER_HEIGHT_ANALYSIS.md used +164 mm, superseded).
Assumed vertical FOV 43 deg (lens not confirmed). Target near edge of view 0.40 m.
| Surface height | Camera height | Near edge at tilt 15 deg | Tilt for 0.40 m |
|---|---|---|---|
| 100 mm | 0.275 m | 0.37 m | 13 deg |
| 200 mm | 0.375 m | 0.51 m | 22 deg |
| 300 mm | 0.475 m | 0.64 m | 28 deg |
| 400 mm | 0.575 m | 0.78 m | 34 deg |
| 500 mm | 0.675 m | 0.91 m | 38 deg (outside the -35 deg arc) |
Formula: near = H / tan(tilt + vFOV/2). Re-compute with the measured lens FOV.

## 5. Updates in v2 (2026-11-26, owner decisions: self-powered pod, tube guides, STOP on the screen)
| ID | Requirement (v2) | Value | Source |
|---|---|---|---|
| I3b | Type B fixing (tube frame) | two parallel round tubes, **diameter 20-35 mm (design requirement, not a measurement)**, tube centres at the rail spacing **60 mm (y = +-30)**; fixed with guide **B1** (V-saddle + M6 U-bolts, 1.5 mm rubber pad) or **B2** (two-half clamp + printed sleeve per tube size 20/22/25/27/30/32/35, inner hinge pin M5 + outer clamp bolt M5). Other spacing: bridging plate B3 (option, not modelled). | hardware/cad_v5_1/POD_V5_1_NOTES.md, out/v5_1_report.json |
| I7 | Payload | pod known items upper bound: see v5.1 notes (battery now on the pod); <= 1 kg (PDS R11) | out/v5_1_report.json `mass_and_com` |
| I8 | Power and signal | **Pod is self-powered** (2S 18650 + BMS + T2A fuse + switch + 8.4 V charge jack). Vehicle provides its **own motor driver and motor supply**. One keyed **12-pin connector (GX20 ASSUMED)** at the pod rear: 1 PWM L (GPIO25), 2 IN1 (26), 3 IN2 (27), 4 PWM R (14), 5 IN3 (32), 6 IN4 (33), 7 GND, 8-9 enable loop, 10 ENC L (34), 11 ENC R (35), 12 +3V3 encoders. | hardware/wiring/WIRING_v3_2026-11-26.md |
| I10 | Vehicle driver requirements | driver accepts 3.3 V logic PWM (1 kHz) and direction inputs; brake by IN1 = IN2 (or equivalent); 10 k pull-downs on PWM inputs; **enable loop**: relay (or driver enable) powered only through pins 8-9, so connector unplugged / cable cut = motors disabled regardless of the ESP32; driver continuous and stall current checked against the motor (L298N: 2 A per channel DC, ST datasheet) | WIRING_v3 section 3 |
| I11 | Remote stop rule | **No physical E-stop on the pod.** Stops for the remote operator, in priority order: (1) on-screen STOP (tools/control_panel.py, latched, Space key, RESUME only by explicit two-step action); (2) automatic STOP on link loss (hub LINK_LOST 300 ms, laptop stale timeout, drive lease); (3) enable loop (connector unplugged). Optional (proposal, not approved): independent radio key-fob relay in series with the loop. | PROMPT_CAD_V5_1_POWER.md Part C; tests/test_control_panel.py (SIMULATED) |
| I12 | Access | pod rear must stay reachable: switch, fuse, charge jack and connector are on the rear panel (finger space >= 15 mm around switch and jack) | out/v5_1_report.json `access_check` |

## 6. Updates in v3 (2026-11-28, pod v5.2 - owner approval chat 2026-11-28 19:27)
Source of every value: hardware/cad_v5_2/out/v5_2_report.json and POD_V5_2_NOTES.md.
| ID | Requirement (v3) | Value | Source |
|---|---|---|---|
| I3a | Type A fixing (flat deck) | flat rigid area; 4 x M6 through holes at the guide slot centres: x = -35 / 85, y = +-49 (pod frame; slots allow +-5.7 mm in X); M6 head height <= 4 mm; Type A guide v5.2 (outer half-width 29, walls >= 3 mm) | `vehicle_cases.deck_typeA`, `min_walls_mm_measured` |
| I3b | Type B fixing (tube frame) | two parallel round tubes **D 20-35 mm at any spacing**: **60.0-139.4 mm with the printed universal bridge** (4 V-saddles + square M6 U-bolts sliding in two slots), beyond that (or any spacing) with **2 aluminium flat bars 30 x 5** (length per car, hole drawing out/bar_drawing_v5_2.png). **Tubes along X (0 deg) or across X (90 deg)**: the bridge turns 90 deg under the guides (second guide-hole set); bars are laid along Y or X. Design requirement, not a measurement. B1/B2 of v5.1 withdrawn (walls < 3 mm). | `bridge_spacing_range_mm`, `vehicle_cases` (16 tube cases pass) |
| I3c | Space under the pod for the bridge | bridge 214 x 210 mm footprint, 17 mm thick under the guides; tube top 41.8 (D20) / 44.9 (D35) mm below the plate bottom; U-bolt legs below the tubes | `vehicle_cases.*.tube_top_z_mm` |
| I4b | Camera height | flat deck: deck + 175 mm (unchanged); tube bridge: tube top + 201.8 (D20) / 204.9 (D35) mm; flat bars: tube top + 189.8 / 192.9 mm. Use the section 4 table with these heights. | `camera_pivot_above_tube_top_mm` |
| I7 | Payload | pod known items **649.7 g** (upper bound; <= 1 kg PDS R11), CoM (-3.32, -1.33, 37.08) mm; vehicle adapter separate: tube bridge set 552.8 g printed at 100 % PETG (rough 40 % infill estimate 395.6 g) + steel hardware est. 220.6 g; flat-deck guide pair 142.3 g | `mass_and_com` |
| I12 | Access | rear panel: switch 18.8 mm and jack 17.9 mm finger space (>= 15); battery tray slides out to the rear after removing the door (1 x M3): keep >= 60 mm free behind the pod (tray length 48.7 mm + hand; recommendation, not checked against a car) | `access_check`, `pod_parts.battery_tray` |
| I13 | Vehicle-side materials | all vehicle-side printed parts PETG; every bolt/insert/nut wall >= 3.0 mm (measured) | `min_walls_mm_measured` |
