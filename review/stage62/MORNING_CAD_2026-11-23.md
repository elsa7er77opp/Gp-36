# Morning report - CAD v5 lane (2026-11-23, updated after CadQuery setup)

**CAD v5 is built and software-verified. It is not printed, measured or approved for manufacture.** All interface dimensions are assumed. Ahmed approved an isolated CadQuery environment in chat; it is at `%USERPROFILE%\.venvs\gp36_cad28` (CadQuery 2.8.0).

## Task status
| Step | Status | Evidence |
|---|---|---|
| 1. Run and fix v5 | implemented, tested | `hardware/cad_v5/pod_interface_v5.py`, original copy `pod_interface_v5_as_received_2026-11-23.py` |
| 2. Verify | tested (software) | `hardware/cad_v5/out/v5_report.json` |
| 3. Tower with CAD sections | calculated, not FEA | `hardware/cad_v5/out/tower_check_v5.json`, hand-calc file section 5 |
| 4. Renders, STEP/STL, notes | done | `hardware/cad_v5/out/`, `hardware/cad_v5/POD_V5_NOTES.md` |

## Verification numbers
- 10 printed parts: all single valid solids; exported STEP files reopen valid.
- Interference list empty at 0.001 cm3. Rail vs guide overlap 0.0 cm3 on both sides.
- All parts fit the assumed 220 x 220 x 250 mm bed.
- Groove gap 0.300 mm per flank at root and tip.
- Pod hardware clears the guides by 1.0 mm along the slide.

## Design changes Ahmed should review
1. **5 mm rail neck added.** The first CAD run found v4 M3 screws and nuts hitting the guides (8 interferences).
2. **M6 slots now run along X.** This fixes the wall and groove breaks, but gives no Y adjustment.
3. **M3 lock moved to x = 25**, with a 4.0 mm insert pilot.

## Tower check (CAD sections, weakest section used as a bound)
Fore-aft, E 2.15 GPa, strength 32.4 MPa.

| a (g) | sigma MPa (old plate) | SF (old) | camera slope deg (old) |
|---|---|---|---|
| 1 | 0.059 (0.76) | 549 (42) | 0.0035 (0.51) |
| 2 | 0.118 (1.53) | 275 (21) | 0.0070 (1.02) |
| 3 | 0.177 (2.29) | 183 (14) | 0.0106 (1.53) |
| 5 | 0.295 (3.82) | 110 (8.5) | 0.0176 (2.55) |

Excluded: foot and M3 joint compliance, channel torsion, bracket compliance, vibration, creep and heat. Camera stability is therefore still unverified.

## Open risks
- Thin walls around the M6 head pockets: 1.5 mm and 1.89 mm.
- M6 head height must be 4 mm or less.
- Camera height is **deck + 175 mm** in v5. `TOWER_HEIGHT_ANALYSIS.md` uses deck + 164 mm and appears to count the plate twice.
- Pod mass upper bound of known items: 432.0 g, or 573.2 g with both guides.

## Decision recorded
Ahmed accepted the 5 mm neck and X-slot layout on 2026-11-23 as the preliminary layout. This is not manufacturing approval.

## One next action
Test-print a short rail and groove piece when Ahmed gives the go-ahead.
