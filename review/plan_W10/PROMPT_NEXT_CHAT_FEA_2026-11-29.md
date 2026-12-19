# Prompt for the next chat - GP36 FEA (SolidWorks macros), continue from 2026-11-29 22:45

Paste everything below into the new chat.

---

I am Ahmed (GP36 graduation project, supervisor Dr. Peter Makeen). Talk to me in short **Egyptian Arabic**; files for the
supervisor in English. Apply my `ahmed-core-rules` skill. Supervisor meeting: **Tuesday 2026-12-01**.

## How we work (keep exactly this method)
- My laptop folder `C:\Users\ahmed\Desktop\GP36_AI` is connected (device tools). You read/write files there yourself
  (device_bash: `$HOME/mnt/GP36_AI/...`). SolidWorks Premium 2025 SP1.2 with the Simulation add-in is on my laptop.
- You write **small VBA macros, one step at a time**, saved in `hardware\sw_macros\stepN_*.bas`. I run each one:
  open the .bas in Notepad (`Win+R` -> `notepad <path>`), Tools > Macro > New (name stepN.swp), **Ctrl+A + Delete first**
  (the new-macro template already has a `Sub main` -> "Ambiguous name"), paste, Ctrl+S, **close the VBA editor**,
  then Tools > Macro > **Run** (so the editor is not in the screenshots). I say "finished"; you read the log yourself.
- Every macro writes its log line by line to `hardware\fea_v1\stepN.txt` and full-screen PNGs through
  `hardware\sw_macros\fullscreen_shot.ps1` into `hardware\fea_v1\screens\`. Check numbers in the log AND the pictures
  before telling me anything. Append every result/decision to `PROJECT_LOG.md` (append only).
- Explain results simply and honestly; always say what is simulated vs tested, and the assumptions.

## SolidWorks API lessons learned (do not repeat these errors)
1. `Imp` is a VBA operator - never name a variable `imp`; `err` shadows `Err` - use `ec`.
2. Comment lines must start with `'` (a missing `'` on line 1 gave a compile error).
3. Arrays to Simulation calls must be passed in parentheses: `AddRestraint(0, (arr), Nothing, ec)` (else ec=11 invalid array).
4. Do not chain COM calls (`st.SolidManager.GetComponentAt(0,ec).GetSolidBodyAt(0,ec)` -> "object disconnected"); keep each object in a variable.
5. **`CreateMesh` from the API hung twice (>1 h, SolidWorks had to be killed).** `RunAnalysis` does NOT mesh by itself (ec=23, 0 nodes).
   Method that works: I make the mesh once in the UI (right-click Mesh > Create Mesh > OK, default), then macros only change loads and run.
6. After `RunAnalysis` the study is reloaded and old objects disconnect: **re-acquire doc/study/loads after every solve**
   (see `FreshStudy()` / `GetLoad()` in `step10_plate_run_cases.bas`). Log the doc + study name with every result and reject a result
   identical to another part (step10 v1 returned the tower numbers - invalid).
7. Gravity on "Front Plane": `SetGravitationalAcclerationValues(dir1, dir2, dir3)` = (X, Y, Z of the model); default (0,0,1) = +1 m/s2 UP.
8. `AddForce2(0, 0, (faces), FrontPlaneFeature, ec)` + `ForceBeginEdit / SetForceComponentValues bx,by,bz, fx,fy,fz / ForceEndEdit`
   gives a directional force (type 1 = Normal, ignores components). Values are **Per item** (per selected face).
9. Remote load: `AddRemoteLoad(0 direct, (faces), 0 mm, x, y, z, ec)` + `RemoteLoadBeginEdit / SetForceOrTranslationValuesEx2 True,1,fx,1,fy,1,fz / RemoteLoadEndEdit` works.
10. Delete loads: `lr.DeleteLoadsAndRestraints(name)` works. Select faces by point: `Extension.SelectByID2("", "FACE", x, y, z (m), ...)`.
11. Result calls (from the official example): `GetMinMaxStress(9,0,0,Nothing,3,ec)` -> MPa, array (node,min,node,max);
    `GetMinMaxDisplacement(c,1,Nothing,0,ec)` -> mm, c = 0 UX, 2 UZ, 3 URES. Plot screenshot: `res.GetPlot("Stress1",ec).ActivatePlot`.
12. Units in the model: mm, **Z up**, **+X = forward** (sensor/camera side, from `hardware/cad_v5_3/pod_v5_3.py`).

## Done so far (all SIMULATED, numbers from the files)
- Tower (`hardware\fea_v1\tower.SLDPRT`, one study "LC1_bump_3g" reused for all cases, mesh 29 159 nodes):
  LC1 3 g down 0.227 MPa FOS 143; **LC2 braking 1 g +X + 1 g down 0.497 MPa FOS 65 (governing)**; LC3 5 g down 0.378 MPa FOS 86.
  Files: `step7.txt`, `results_summary.csv`, `hand_calc_tower.md/.py` (beam theory at Z = 9: 0.222 / 0.406 / 0.369 MPa).
- Adapter plate (`adapter_plate.SLDPRT`, study "PLATE_all_cases", mesh 34 185 nodes, rest of pod 503.3 g as remote load at (-3.2,-1.8,54.3) mm,
  rails fixed): LC1 0.914 MPa FOS 35; LC2 0.079 MPa (model-dependent); **LC3 1.523 MPa FOS 21 (governing)**.
  Files: `step10.txt` (v2 block), `plate_results.csv` (**only rows after "--- step10 v2"**; the PL_LC1 row before it is INVALID),
  `hand_calc_plate.md/.py`.
- Material: PLA E 2150 MPa, strength 32.4 MPa (layer direction), rho 1240, nu 0.36 ASSUMED. Load factors 3/5/1 g ASSUMED.
- Review: `hardware\fea_v1\FEA_Review_v1_2026-11-29.pdf` (8 pages) built by `hardware\fea_v1\build_fea_review.py <screens_dir> <out.pdf>`.

## Screenshots (hardware\fea_v1\screens)
- Tower: `LC1c_03_stress_vonMises.png`, `LC1c_04_displacement.png`, `LC2_braking_1g_fwd_plus_1g_down_02/03_*.png`, `LC3_severe_5g_down_02/03_*.png`.
- Plate: `PL_LC1_bump_3g_down_02/03_*.png`, `PL_LC2_braking_1g_fwd_plus_1g_down_02/03_*.png`, `PL_LC3_severe_5g_down_02/03_*.png`.
- **Not usable** (VBA editor in front / old runs): all `*_01_setup*.png`, `LC1_01_*`, `LC1b_01_*`. Crop used in the review: (0, 205, 2240, 1480) of 2560x1600.


## Also pending for the meeting: CATIA and MATLAB (not done yet - checked 2026-11-29 22:55)
**CATIA (CAD v5.3 pictures + report):**
- Macro ready, NOT run: `hardware\catia_macros\capture_cad_views_v5_3.CATScript`. I run it in CATIA: Tools > Macro > Macros >
  Macro libraries > folder `hardware\catia_macros` > select it > Run. Output: `UPLOAD_DRIVE_2026-11-29\2_CAD_pod_v5_3\catia_screens\`
  (folder does not exist yet). Same method as `capture_cad_views.CATScript` (v5.2, worked; its pictures are in
  `UPLOAD_DRIVE_2026-11-29\2_CAD_pod_v5_2\catia_screens\`).
- After the pictures exist: check them, then update the CAD explanation report to v5.3 (v5.2 version:
  `UPLOAD_DRIVE_2026-11-29\2_CAD_pod_v5_2\CAD_v5_2_Explained.pdf`; v5.3 notes: `hardware\cad_v5_3\POD_V5_3_NOTES.md`) with every
  part explained (tower, tower cap, lens hood, adapter plate + rails, guides A, bridge, saddles, U-bolts, US brackets, battery tray/door,
  power panel, pb_frame, optional cover) and how the pod mounts (rails -> guides -> deck or bridge on tubes).
- Old folder `2_CAD_pod_v5_1` should not be uploaded (superseded).
**MATLAB (control):**
- Done: `demo_plant.m`, `demo_meeting.m` run by me; 3 screenshots in `UPLOAD_DRIVE_2026-11-29\4_control_MATLAB\screens\chat_demo_*.png`.
- NOT run: `matlab\control_v1\capture_week_review.m` (saves Simulink plant diagram, Stateflow supervisor, demo plots as PNGs into
  `UPLOAD_DRIVE_2026-11-29\4_control_MATLAB\screens\01..0x_*.png`). I run it in MATLAB R2024b from `matlab\control_v1`
  (`cd` there, then `capture_week_review`). Check the PNGs after.
- NOT sent: `review\plan_W10\PROMPT_SIMSCAPE.md` (for Claude Code). Optional before the meeting.
**Progress review for the meeting:** `UPLOAD_DRIVE_2026-11-29\1_Progress_Review_2026-11-29.pdf` (10 pages, written for CAD v5.2 and
before the FEA). Update it to v5.3 + FEA summary (+ the CATIA/MATLAB pictures above) as `1_Progress_Review_2026-12-01.pdf`.
Everything is prepared locally; I upload to Drive myself.

## Next tasks (in this order, ask me before anything outside them)
1. Recapture clean **setup screenshots** (fixtures + loads, no results plot, editor closed) for tower and plate by macro; add a
   "boundary conditions" figure per part to the review.
2. Add the **tower cap 16.1 g** (top of the tower, z ~186-188, x 50-106) as a force/remote load, re-run tower LC1-LC3, update tables.
3. **Mesh convergence**: I re-mesh finer in the UI (e.g. 2 mm and 1.5 mm), the macro re-runs the governing case; report the trend.
4. Finish **FEA_Review_v2** (English, same builder): add items 1-3, a short "how the FEA was set up" figure list, and keep the hand-calc
   sections. Prepare it locally; I upload it myself.
5. CATIA v5.3 pictures + CAD v5.3 explained report, MATLAB capture, progress review update (section above).
6. Optional, only if I say yes: guides (PETG) / bridge / U-bolts (needs contact; bigger job).

Start by reading `PROJECT_LOG.md` (entries of 2026-11-29), `hardware\fea_v1\step10.txt`, `results_summary.csv`, `plate_results.csv`
and the review PDF; tell me in 3 lines where we are, then give me the first macro.
