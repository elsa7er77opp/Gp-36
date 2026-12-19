# PRINT LIST - GP36 pod CAD v5.3 - 11/12/2026

Print the pod (PLA) and the guides for the small flat-deck car (PETG). Do NOT print bridge / saddle (steel tube car).

All dimensions are from CAD v5.3 and are ASSUMED (nothing measured yet). Masses are CALCULATED from the CAD volume at 100 % solid (source: hardware/cad_v5_3/out/v5_3_report.json, PLA 1.24 g/cm3, PETG 1.27 g/cm3); real printed parts are lighter with the infill below. Orientation and infill are suggestions - check the preview in the slicer before printing.

STL files are in STL/ (us_base and us_carrier: print the same file twice). DXF 2D drawings (front / top / side, overall dimensions) are in DXF/, previews in DXF/preview/.

## 1. Pod - PLA

| Part | Qty | Mass each g (100 %) | Suggested orientation | Suggested infill |
|---|---|---|---|---|
| adapter_plate | 1 | 169.3 | Top face down on the bed, rails up (biggest flat face on the bed). Small supports only under the zip-tie lugs. | 40 % gyroid, 4 walls |
| tower | 1 | 120.0 | Lying on its back (back wall on the bed), not standing: layer lines then run along the 175 mm height, stronger in bending. Supports under the foot only. | 40 % gyroid, 4 walls |
| tower_cap | 1 | 16.1 | Roof down on the bed, skirt up. No supports. | 20 % |
| power_panel | 1 | 36.6 | Large flat panel face down on the bed. Supports under the shelf. | 20 %, 3 walls |
| battery_tray | 1 | 21.4 | As in the file: floor on the bed. No supports. | 20 % |
| battery_door | 1 | 9.4 | Lying flat on its large face (104 x 29 mm) on the bed. | 20 % |
| pb_frame | 1 | 22.8 | As in the file: frame on the bed, standoffs up. No supports. | 20 % |
| us_base | 2 | 8.4 | As in the file: base on the bed. Supports for the ear holes if the slicer asks. | 30 %, 3 walls |
| us_carrier | 2 | 6.1 | Sensor face down on the bed. Supports under the pivot ears. | 30 %, 3 walls |
| cam_bracket | 1 | 12.2 | As in the file (tilt 0): standing on the cradle base. Tree supports under the side ears. | 30 %, 3 walls |
| luna_bracket | 1 | 15.3 | As in the file (tilt 0): standing on the cradle base. Tree supports under the side ears. | 30 %, 3 walls |
| imu_plate_L | 1 | 2.7 | Flat on the bed. | 100 % (thin part) |
| imu_plate_R | 1 | 2.7 | Flat on the bed (same shape as imu_plate_L). | 100 % (thin part) |

Total at 100 % solid: 457.5 g

## 2. Optional - PLA (only if there is time)

| Part | Qty | Mass each g (100 %) | Suggested orientation | Suggested infill |
|---|---|---|---|---|
| cam_hood | 1 | 0.5 | OPTIONAL. Lens end down on the bed. | 100 % |
| elec_cover | 1 | 21.6 | OPTIONAL. Roof down on the bed, hooks up. | 15 % |

Total at 100 % solid: 22.1 g

## 3. Vehicle side, small flat-deck car - PETG

| Part | Qty | Mass each g (100 %) | Suggested orientation | Suggested infill |
|---|---|---|---|---|
| guide_A_L | 1 | 71.2 | Flat bottom on the bed (10 mm high). No supports. | 40 % gyroid, 4 walls |
| guide_A_R | 1 | 71.2 | Flat bottom on the bed (10 mm high). No supports. | 40 % gyroid, 4 walls |

Total at 100 % solid: 142.4 g

## General settings (suggestion)
- PLA: 0.2 mm layers, 210 C nozzle / 60 C bed. PETG: 0.2 mm layers, 235-240 C / 75-80 C, slower first layer.
- Walls at least 3 (1.2 mm); the design has 3 mm minimum walls around the M3 / M6 holes (checked in CAD).
- M3 holes are for heat-set inserts: do not drill them bigger.
- Largest parts: adapter_plate 200 x 120 mm and tower 175 mm long - check they fit the printer bed.
- After printing: weigh each part and write the real mass next to the calculated one (tested value).

## Changes made for this folder
- cam_bracket, luna_bracket, imu_plate_L, imu_plate_R had no STL in hardware/cad_v5_3/out/. They were exported from the unchanged pod_v5_3.py (script hardware/print_2026_12_11/export_missing_parts.py). The two tilt brackets are exported at tilt 0 for printing; the tilt is set on the tower arc at assembly. Their volumes match v5_3_report.json exactly.
- The other STL files are copies of hardware/cad_v5_3/out/*.stl (not changed).
- Every STL was opened and checked: closed (watertight) mesh, volume equal to v5_3_report.json.
