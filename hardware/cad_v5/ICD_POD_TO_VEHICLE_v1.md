# Interface Control Document — GP36 perception pod to vehicle (v1, 2026-11-26)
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

## Addendum 2026-11-26 (tube guides) - I3b updated
I3b is now: **round tube 20-35 mm (design requirement), guide B1 (V-saddle + M6 U-bolts) or B2 (sleeve clamp)**, tube centres at the rail spacing 60 mm. Details and all other v2 changes: `ICD_POD_TO_VEHICLE_v2.md` section 5, `hardware/cad_v5_1/POD_V5_1_NOTES.md`.
