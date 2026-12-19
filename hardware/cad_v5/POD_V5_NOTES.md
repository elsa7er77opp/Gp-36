# Pod v5 interface - notes (updated 2026-11-23)

**Status: implemented and software-tested in CadQuery 2.8.0. Simulated/calculated only.** Nothing printed, fitted or measured. All interface dimensions are ASSUMED. **Not approved for manufacture.**

## Files
| File | Content |
|---|---|
| `pod_interface_v5.py` | Fixed model |
| `pod_interface_v5_as_received_2026-11-23.py` | Copy of the script before fixes |
| `tower_check_v5.py`, `render_views_v5.py` | Tower check and previews |
| `out/v5_report.json`, `out/tower_check_v5.json` | Verification numbers |
| `out/gp36_pod_v5_parts_assembly.step` | 10 printed parts (no electronics) |
| `out/adapter_plate`, `car_guide_L`, `car_guide_R` (`.step`, `.stl`) | Changed and new parts |
| `out/preview_v5_*.png` | Software previews |

Environment: `%USERPROFILE%\.venvs\gp36_cad28` (outside the repo, 1,157 MB). Rebuild from this folder:

```powershell
& "$env:USERPROFILE\.venvs\gp36_cad28\Scripts\python.exe" -B pod_interface_v5.py
```

The script writes its vendor cache to `_vendor_cache/`, so `hardware/cad_v4/` stays unchanged (0 files modified there by these runs).

## Changes vs v4
v4 pod parts are unchanged except the adapter plate, which gains two integral rails. Two car-side guides are new.

| Item | Value (ASSUMED) |
|---|---|
| Rails | y = +-30, x -55..90, root 12, dovetail height 6, flank 30 deg, tip 18.93 |
| Rail neck (new) | 5 mm straight neck between plate and dovetail |
| Guides | 150 x 50 x 10 mm, front stop 10 mm, pod slides in from the rear |
| Groove clearance | 0.300 mm horizontal per flank, root and tip |
| Lock | M3 at x = 25, through the outer wall, 4.0 mm insert pilot, 6 mm deep |
| Car bolts | 2 x M6 per guide, slots along X, 18 x 6.6, head pocket 13 wide, 4 deep |

## Fixes made to the received script
1. Groove flanks made parallel to the rail. Tip gap was 0.135 mm, now 0.300 mm.
2. M6 slots moved and turned along X. They no longer break the outer wall or the groove.
3. M3 lock moved from x = -35 to x = 25, clear of the M6 slots, with an insert pilot.
4. **New defect found by the CAD run:** v4 M3 screws and nuts reach z = -4 and hit the guides (8 interferences). The 5 mm rail neck fixes this with a 1.0 mm gap along the full slide.
5. Section output now separates fore-aft `Iyy`, lateral `Ixx` and polar `Izz`.

## Verification (`out/v5_report.json`)
- All 10 printed parts: single valid solids. Exported STEP files reopen as valid.
- Interference list: **empty** at 0.001 cm3, all parts and components.
- Rail vs guide overlap: **0.0 cm3** on both sides.
- All parts fit the assumed 220 x 220 x 250 mm bed.
- Point probes all pass: groove open at rear, front stop closed, lock hole reaches the groove, M6 slots through and along X, walls intact.

## Limits and risks
- **Thin walls:** head pocket to outer wall 1.5 mm, head pocket to groove 1.89 mm. Check on the test print; widen the guide if weak.
- **M6 head must be 4 mm tall or less** (low-profile or button head). Confirm with the actual bolt.
- **M6 slots along X give no Y adjustment.** If the car holes do not match, the guide must change.
- Remove nothing else to slide: the M3 lock must be backed out before sliding the pod.
- Nominal contact at the front stop; print tolerance is not modelled.

## Camera height
`cam_h` 160 mm is measured from the plate bottom. With v5: **H = deck height + 10 (guide) + 5 (neck) + 160 = deck + 175 mm** to the camera pivot. `review/plan_W10/TOWER_HEIGHT_ANALYSIS.md:9` uses deck + 4 + 160, which appears to count the plate thickness twice. That file was not edited.

## Mass (100 % infill upper bound, printed parts from `v5_report.json`)
Pod printed parts 345.9 g + known components 86.1 g = **432.0 g**. With both guides (141.2 g) = **573.2 g**. Whether guides count toward R11 (pod <= 1 kg) is open, and unsourced items are still excluded.

## Print orientation
Plate upside down, rails up. Guides flat, groove up. Test-print a short rail and groove first to tune the 0.3 mm clearance. PLA for an indoor prototype; PETG/ASA for sun.

## Measure on each car
Deck height and flatness, usable deck area, frame tube size and spacing (big car), hole pattern or clamp points, front overhang, wheel and body clearance in sensor views, cable path, battery position.

## Open items
1. DONE 2026-11-23: Ahmed accepted the 5 mm neck and M6 slots along X as the preliminary layout. This is not manufacturing approval.
2. Test-print rail and groove (needs Ahmed's go-ahead).
3. Foot/joint stiffness and channel torsion, then SolidWorks Simulation after height is frozen.
4. Car measurements via Eng. Mostafa; then one guide pair per car.
