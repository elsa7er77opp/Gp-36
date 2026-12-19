# PROMPT — Claude Code: static + modal FEA of pod v5.1 with FreeCAD FEM (CalculiX), SolidWorks to follow
Context (2026-11-28): SolidWorks itself is NOT installed on the laptop (only eDrawings, Composer Player and Background Downloader were found). Outline commits SolidWorks Simulation; until a legal licence (student / university) is installed, run the same study in FreeCAD FEM so work continues, then repeat in SolidWorks and compare (cross-validation).
Read AGENTS.md, PROJECT_STATE.md, last 60 lines of PROJECT_LOG.md, hardware/cad_v5_3/{POD_V5_3_NOTES.md,out/v5_3_report.json} (FINAL CAD; use cad_v5_3 everywhere, not v5.1), hardware/cad_v5/out/tower_check_v5.json, review/plan_W10/POD_MASS_AND_TOWER_HANDCALC_2026-11-23.md. Skills: ahmed-core-rules, usage-saver, routine-to-haiku, systematic-debugging, verification-before-completion, dataviz (figures).

## Approval (Ahmed, chat 2026-11-27 22:23 approved starting the FEA; tool switch to FreeCAD as interim)
APPROVED: install FreeCAD (latest stable, official freecad.org / conda-forge, includes FEM + CalculiX + Gmsh) in its own location or a separate env; new folder hardware/fea_v1/; scripted (Python) study so it is reproducible. NOT APPROVED: changing CAD v5.1 files, hardware, deletes, uploads.

## Model
- Geometry: printed load path only (adapter_plate with rails, tower, tower_cap, cam/luna brackets, us_base + us_carrier, imu plates, pb_frame, battery_tray, power_panel; take any part not exported in cad_v5_3/out from the v5.3 assembly STEP) from hardware/cad_v5_3/out/*.step. Bonded contact between parts (ASSUMPTION; state it; joints/bolts are a known limitation). Electronics as point/remote masses at their CoM from v5_3_report.json (mass_and_com) + POD_V5_3_NOTES.md (source per mass; ASSUMED where not sourced).
- Material PLA (FDM, weakest = layer direction): E 2150 MPa, strength 32.4 MPa (PolyMax PLA TDS v5.4), density 1240 kg/m3, Poisson 0.36 (ASSUMED). Sensitivity run with E 2300 MPa (Prusament horizontal).
- Support: fixed on the dovetail rail faces that sit in the guides.
- Load cases: LC1 1 g down; LC2 bump 3 g down; LC3 braking 1 g forward + 1 g down; LC4 severe 5 g down; LC5 lateral 1 g + 1 g down.
- Mesh: 2nd-order tets, 3 refinement levels; convergence = max displacement at camera pivot and max von Mises change < 5 % between the last two levels (report the table).
- Outputs per case: max von Mises (value, location), safety factor vs 32.4 MPa, max displacement, displacement at camera and TF-Luna pivots, camera pitch change in degrees (from two points on the cam bracket), reaction-force sum = applied load (equilibrium check, must match within 1 %).
- Modal: first 5 natural frequencies and mode shapes (with the remote masses); compare with excitation sources (wheel rotation at 0.25 / 0.45 m/s with the assumed wheel, motor/PWM, road bumps) and state margins.
- Verification: hand check vs tower_check_v5.json (tower alone, cantilever) and a simple beam check for the plate under battery mass; explain differences.
## Deliverables
hardware/fea_v1/ (scripts, result files, figures: stress/displacement plots per case, mode shapes, convergence plot), review/stage68/FEA_FREECAD_REPORT.md (method, assumptions table, results table, verification, limitations, what to repeat in SolidWorks with identical settings), review/stage68/SOLIDWORKS_REPEAT_STEPS.md (exact click-by-click steps to rebuild the same study in SolidWorks Simulation for Ahmed). Append PROJECT_LOG / PROJECT_STATE. Label results SIMULATED (FEA), not physical tests. Final reply to Ahmed in short Egyptian Arabic.
