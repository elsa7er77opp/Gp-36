# Morning - CAD v5.2 (fixes D1-D6), 2026-11-28

**PRELIMINARY, software-verified only. Envelopes ASSUMED. Nothing printed, measured, flashed or connected.**
Approval: Ahmed chat 2026-11-28 19:27. Prompt: review/plan_W10/PROMPT_CAD_V5_2_FIXES.md. New folder: hardware/cad_v5_2/
(cad_v4, cad_v5, cad_v5_1 untouched). Details and every number: hardware/cad_v5_2/POD_V5_2_NOTES.md; raw: out/v5_2_report.json
(`all_checks_pass: true`).

## Result
| # | Fix | Result |
|---|---|---|
| D1 | Universal tube bridge (PETG 214 x 210) + Type A guides on top + 4 V-saddles with square M6 U-bolts in two slots | tubes D20-35, spacing **60.0-139.4 mm**, along or across X (bridge turns 90 deg); beyond: 2 alu flat bars 30x5 (drawing). 16 tube cases + flat deck: no interference (0.001 cm3), saddles seated, pod slides in |
| D2 | Vehicle-side walls >= 3 mm | measured min **3.0 mm** (guide A, bridge nuts set A), 3.5 (set B), 4.7 (saddle), 8.0 (slots). B1 and B2 dropped (cannot reach 3 mm at 60 mm rail spacing) |
| D3 | Slide-out battery tray through a door in the rear panel (1 x M3 + pin) | no interference; switch 18.8 / jack 17.9 mm finger space |
| D4 | Printed perfboard frame (4 posts + floor, through-bolted), perfboard bottom 25 mm above the plate bottom (v5.1: 34) | no interference |
| D5 | Masses | pod (R11) **649.7 g** (v5.1 602.0), CoM (-3.32, -1.33, 37.08); tube adapter printed 552.8 g at 100 % PETG (~395.6 g at 40 % infill, estimate) + steel hardware est. 220.6 g; flat-deck guides 142.3 g |
| D6 | Labelled views, exploded mounting (deck; tubes 0 and 90 deg), side/rear dimensions (overall height 197 mm deck to top), bar drawing | out/*.png, copied to UPLOAD_DRIVE_2026-11-29/2_CAD_pod_v5_2/ |

First run found two problems that the checks caught and that were fixed before the final run: guide head pocket 2.0 mm from
the guide end (slots moved), and 90-deg captive-nut pockets turned with the bridge (pre-rotated).

## Decisions for Ahmed
1. Bridge turns 90 deg for tubes across X (one plate with both slot sets splits into 2 pieces) - OK?
2. Rear panel components moved up (panel 88 mm high) to make room for the battery door - OK?
3. Hardware to buy/measure: square M6 U-bolts (leg centres 48) or M6 bolts + steel bar; battery holder screw holes.
4. Next: FEA in FreeCAD with the new masses; test print of a guide + saddle section (needs your go-ahead).
