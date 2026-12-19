# PRINT LIST - GP36 pod CAD v5.4 - 11/12/2026

v5.4 = v5.3 changed to the parts on order (quote 6598): no heat-set inserts (M3 screws cut their own thread in 2.7 mm holes), switch cutout 17.2 x 11.2 mm. Use THESE files, not PRINT_2026-12-11 (v5.3).

Pod in PLA + guides for the small flat-deck car in PETG. No bridge / saddle.

All dimensions ASSUMED (nothing measured). Masses CALCULATED at 100 % solid from hardware/cad_v5_4/out/v5_4_report.json (PLA 1.24, PETG 1.27 g/cm3). Orientation and infill are suggestions - check in the slicer.

**Print power_panel only after measuring the bought switch** (the 17 x 11 mm in the shop list is assumed to be the panel-hole size).

Self-tap holes: do NOT drill them out. Drive the M3 screw in slowly the first time, back it out, then fit the part.

## 1. Pod - PLA

| Part | Qty | Mass each g (100 %) | Suggested orientation | Suggested infill |
|---|---|---|---|---|
| adapter_plate | 1 | 169.3 | Top face down on the bed, rails up. Small supports only under the zip-tie lugs. | 40 % gyroid, 4 walls |
| tower | 1 | 120.0 | Lying on its back (back wall on the bed), not standing: layer lines along the 175 mm length, stronger in bending. Supports under the foot only. | 40 % gyroid, 4 walls |
| tower_cap | 1 | 16.1 | Roof down on the bed, skirt up. No supports. | 20 % |
| power_panel | 1 | 37.1 | WAIT: measure the switch first (cutout 17.2 x 11.2). Then large flat face down; supports under the shelf. | 20 %, 3 walls |
| battery_tray | 1 | 21.4 | As in the file: floor on the bed. No supports. | 20 % |
| battery_door | 1 | 9.4 | Flat on its large face (104 x 29 mm). | 20 % |
| pb_frame | 1 | 22.8 | As in the file: frame on the bed, posts up. No supports. | 20 % |
| us_base | 2 | 8.4 | As in the file: base on the bed. | 30 %, 3 walls |
| us_carrier | 2 | 6.2 | Sensor face down on the bed. Supports under the pivot ears. | 30 %, 3 walls |
| cam_bracket | 1 | 12.3 | As in the file (tilt 0), standing on the cradle base. Tree supports under the ears. | 30 %, 4 walls (screws cut thread in the ears) |
| luna_bracket | 1 | 15.4 | As in the file (tilt 0), standing on the cradle base. Tree supports under the ears. | 30 %, 4 walls |
| imu_plate_L | 1 | 2.7 | Flat on the bed. | 100 % |
| imu_plate_R | 1 | 2.7 | Flat on the bed. | 100 % |

Total at 100 % solid: 458.4 g

## 2. Optional - PLA

| Part | Qty | Mass each g (100 %) | Suggested orientation | Suggested infill |
|---|---|---|---|---|
| cam_hood | 1 | 0.5 | OPTIONAL. Lens end down. | 100 % |
| elec_cover | 1 | 21.6 | OPTIONAL. Roof down, hooks up. | 15 % |

Total at 100 % solid: 22.1 g

## 3. Small flat-deck car guides - PETG

| Part | Qty | Mass each g (100 %) | Suggested orientation | Suggested infill |
|---|---|---|---|---|
| guide_A_L | 1 | 71.2 | Flat bottom on the bed. No supports. | 40 % gyroid, 4 walls |
| guide_A_R | 1 | 71.2 | Flat bottom on the bed. No supports. | 40 % gyroid, 4 walls |

Total at 100 % solid: 142.4 g

## Checks (software, calculated)
- All STL closed (watertight); volumes equal to v5_4_report.json.
- v5.4 full check re-run (799 s script): no clash except the 17 expected screw-in-pilot overlaps (thread engagement, 0.005-0.009 cm3 each); pose sweeps, vehicle cases, walls >= 3 mm, FOV and access checks pass.
- Switch hole measured in the CAD: 192.6 mm2 = 17.2 x 11.2.
