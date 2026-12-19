# Claude Code prompt - prepare the supervisor meeting package (Thursday 2026-12-03)

Written by Claude chat on 2026-12-02 22:4x. Repo root: `C:\Users\ahmed\Desktop\GP36_AI`.
I am Ahmed (GP36 graduation project, supervisor Dr. Peter Makeen). Talk to me in short Egyptian Arabic; every file for the
supervisor in English. Apply my `ahmed-core-rules` skill. Meeting moved from Tue 1/12 to **Thursday 2026-12-03** - everything must be
ready tonight.

## 0. Start
1. Read `AGENTS.md`, `PROJECT_STATE.md`, `PROJECT_LOG.md` (entries 2026-11-28 to 2026-12-01) and
   `review/plan_W10/PROMPT_NEXT_CHAT_FEA_2026-11-29.md` (FEA method + SolidWorks API lessons). Verify the files below exist before using them.
2. Tell me in 3 lines where things are, then make a task list and work through it. Ask me only when a step needs my hands
   (SolidWorks / CATIA GUI) or my approval.

## 1. Rules for this job
- **Copy, never move/overwrite/delete** existing files. Everything new goes into the new folder `MEETING_2026-12-03\` (section 6) or
  into new versioned files (`*_v2*`, `*_2026-12-03*`). Old folders stay as they are.
- No training, no test-set use, no hardware actions, no uploads, no messages to anyone. I upload to Drive myself.
- FEA: do **not** change material, fixtures, loads or load values. Never call the SolidWorks API `CreateMesh` (it hung SolidWorks twice
  for > 1 h). Meshes are made by me in the UI; macros only apply cases and solve.
- Every number in a supervisor file must come from a file (give the path) and be labelled **simulated / tested / estimated / assumed**.
  Nothing on the pod is printed or physically tested yet.
- Check every picture you put in a document by opening it (not by file name). Reject pictures that show the VBA editor, a dialog box,
  or the wrong part/study.
- Append every result/decision to `PROJECT_LOG.md` (append only) and update `PROJECT_STATE.md` at the end.
- Routine work (copying, listing, formatting) may go to a Haiku subagent; numbers for the supervisor are checked by you.

## 2. FEA - current state (all SIMULATED, SolidWorks Premium 2025 SP1.2 Simulation, linear static)
Material PLA (ASSUMED isotropic): E 2150 MPa, nu 0.36, rho 1240 kg/m3, strength 32.4 MPa (weakest, layer direction). Load factors
3 g bump / 1 g fwd + 1 g down braking / 5 g severe are ASSUMED. Model axes: mm, Z up, +X forward (camera side).

**Tower** (`hardware\fea_v1\tower.SLDPRT`, study `LC1_bump_3g`, foot bottom fixed, camera 22.2 g + TF-Luna 20.3 g as forces on their
pivot holes, gravity = case acceleration). The tower cap (16.1 g, COM (71.4, 0, 182.8) mm) was added on 29/11 as a remote load on the
tower top U-face (530 mm2) + 2 back-wall M3 holes. Valid numbers:
| case | without cap (`results_summary.csv`, step7 rows) | WITH cap (rows after `--- step13`) |
|---|---|---|
| LC2 braking 1 g fwd + 1 g down (governing) | 0.497 MPa, FOS 65 | **0.584 MPa, FOS 55.5, URES 0.075 mm** |
| LC3 5 g down | 0.378 MPa, FOS 86 | 0.421 MPa, FOS 76.9 |
| LC1 3 g down | 0.227 MPa, FOS 143 | 0.253 MPa, FOS 128.2 |
- The `CAP_*` rows after `--- step12` are **INVALID** (cap load on the wrong face). step14 re-solved step13 and got the same values.
- Hand check: `hardware\fea_v1\hand_calc_tower.md/.py` (beam theory at Z = 9, WITHOUT cap). Add the cap to the hand calc
  (new file `hand_calc_tower_v2.py/.md`, keep the old one) and compare with 0.584 MPa.

**Adapter plate** (`adapter_plate.SLDPRT`, study `PLATE_all_cases`, rails fixed, rest of pod 503.3 g as remote load at
(-3.2, -1.8, 54.3) mm): LC1 0.914 MPa FOS 35.5; LC2 0.079 MPa (model-dependent, see `hand_calc_plate.md`); **LC3 1.523 MPa FOS 21.3
(governing)**. Use only `plate_results.csv` rows after `--- step10 v2`.

**Mesh convergence** (`hardware\fea_v1\mesh_convergence.csv`, macro `hardware\sw_macros\step15_mesh_convergence.bas` / `fea_v1\step15.swp`,
skip the row marked INVALID): tower LC2 with cap: default (max element 9.2 mm, 29 159 nodes) 0.584 MPa / 0.0753 mm; 4 mm (46 413 nodes)
0.603 MPa (+3.3 %) / 0.0787 mm (+4.5 %). **2 mm and 1.5 mm not done; plate not done.**
- Ask me ONCE whether I want to do them now (about 5 min each). If yes, the procedure is: I open the part, click the study tab
  (`LC1_bump_3g` / `PLATE_all_cases`), right-click Mesh > Create Mesh > Mesh Parameters > max element size > OK; then
  **Tools > Macro > Run > step15.swp** (VBA editor closed - Alt+Q - mouse on the taskbar), type the size label. You read
  `fea_v1\step15.txt` and the CSV, and check that the cap load line says `cap RemoteLoads/...` (step15 re-adds it if it is missing).
- If no, report the 2-point trend honestly ("+3.3 % from 9.2 to 4 mm; finer meshes not run; peak at a sharp re-entrant corner may keep
  rising with refinement - stress singularity; nominal section stress from the hand calc is the reference").

**Pictures** (`hardware\fea_v1\screens\`, crop used before: (0, 205, 2240, 1480) of 2560x1600):
- Boundary conditions: `BC_tower_01_iso.png`, `BC_tower_02_front.png`, `BC_tower_03_iso_below.png` (LC2 values incl. cap),
  `BC_plate_01_iso.png`, `BC_plate_02_front.png`, `BC_plate_03_iso_below.png` (LC3 values). Display-only study `BC_VIEW` (same faces/loads, not solved).
- Tower with cap: `CAPv2_LC1/LC2/LC3_*_02_stress_vonMises.png`, `*_03_displacement.png` (displacement plots are exaggerated 238x - say so).
- Plate: `PL_LC1/LC2/LC3_*_02_stress_vonMises.png`, `*_03_displacement.png`.
- Mesh: `MC_tower_default_01_mesh/02/03`, `MC_tower_4mm_01_mesh/02/03`.
- **Do not use**: any `*_01_setup*.png`, `LC1_01_*`, `LC1b_01_*`, `BC_tower_03_right.png`, `BC_plate_03_bottom.png` (Y-up), `CAP_*`
  (step12, invalid). Old tower result pictures `LC1c_*`, `LC2_*`, `LC3_*` are WITHOUT cap - only for the "before cap" comparison.

## 3. Task A - FEA_Review_v2 (English PDF)
Build `hardware\fea_v1\FEA_Review_v2_2026-12-03.pdf` with the existing builder `hardware\fea_v1\build_fea_review.py` (copy it to
`build_fea_review_v2.py` and extend). Content, short and student-style (no marketing words):
1. Purpose + parts analysed (tower, adapter plate) and parts NOT analysed (guides, bridge, U-bolts, saddles - need contact).
2. How the FEA was set up: software, material table, load cases table (with ASSUMED labels), mesh type/size, boundary-condition
   figures (BC_* pictures, one figure per part with a caption naming each fixture/load and its value).
3. Tower results with cap (table above + stress/displacement figures) and the "without -> with cap" comparison (+17.6 % in LC2).
4. Plate results (table + figures).
5. Mesh convergence table + small line chart (stress and URES vs nodes) + honest conclusion.
6. Hand calculations (tower v2 with cap, plate) vs FEA.
7. Assumptions & limitations (bolts not modelled, rails fully fixed, isotropic PLA, no fatigue/creep/temperature, no print-quality
   factor, linear static only) and next steps (print + weigh parts, tap/pull test, contact model for guides/bridge).
Open every page as an image and check it before saying it is done.

## 4. Task B - MATLAB / Simulink pictures
- Run `matlab\control_v1\capture_week_review.m` yourself if MATLAB R2024b is reachable from the shell
  (`matlab -batch "cd('C:\Users\ahmed\Desktop\GP36_AI\matlab\control_v1'); capture_week_review"`). It writes `01..06_*.png` into
  `UPLOAD_DRIVE_2026-11-29\4_control_MATLAB\screens\` (Simulink plant diagram, Stateflow supervisor, demo plots). If batch mode cannot
  print Simulink diagrams, tell me and I run it in the MATLAB GUI (`cd` there, then `capture_week_review`).
- Open each PNG and check it shows what its name says. Existing screens: `chat_demo_plant.png`, `chat_demo_latency_0p3/0p8.png`.
- Write a short `CONTROL_SUMMARY.md` (English, 1 page): what the plant model and supervisor do, which parameters are measured vs assumed
  (read `matlab\control_v1\params.m`, `results\`), what the demo plots show. All simulated.
- `review\plan_W10\PROMPT_SIMSCAPE.md` is NOT part of this job.

## 5. Task C - CAD v5.3 pictures (CATIA) + CAD explained report
- Macro (not yet run): `hardware\catia_macros\capture_cad_views_v5_3.CATScript`, output
  `UPLOAD_DRIVE_2026-11-29\2_CAD_pod_v5_3\catia_screens\`. I run it in CATIA (Tools > Macro > Macros > Macro libraries > folder
  `hardware\catia_macros` > select > Run). Before asking me, read the macro and check the paths and file names it opens exist
  (`hardware\cad_v5_3\out\`). Then check every picture.
- Build `UPLOAD_DRIVE_2026-11-29\2_CAD_pod_v5_3\CAD_v5_3_Explained.pdf` from the v5.2 version
  (`UPLOAD_DRIVE_2026-11-29\2_CAD_pod_v5_2\CAD_v5_2_Explained.pdf`, find its builder script; if none, rebuild) + `hardware\cad_v5_3\POD_V5_3_NOTES.md`
  + `cad_v5_3\out\v5_3_report.json`: every part explained (tower, tower cap, lens hood, adapter plate + rails, guides A, bridge,
  saddles, U-bolts, US brackets, battery tray/door, power panel, pb_frame, optional cover), how the pod mounts
  (rails -> guides -> deck or bridge on tubes), masses (estimated, not weighed), open points (F1 HC-SR04 ground echo - car test needed).
  If the CATIA pictures cannot be made tonight, use the existing v5.3 renders in `2_CAD_pod_v5_3\` and say so in the caption.

## 6. Task D - progress review + the meeting folder
- Update `UPLOAD_DRIVE_2026-11-29\1_Progress_Review_2026-11-29.pdf` (10 pages, written for CAD v5.2, before FEA) into a NEW file
  `1_Progress_Review_2026-12-03.pdf`: CAD v5.3, FEA summary (1-2 pages, numbers from section 2), MATLAB/Simulink pictures, CATIA
  pictures, updated plan (next 2 weeks). Find the builder script used for the 29/11 version (search `review\` and `UPLOAD_DRIVE_2026-11-29\`);
  if none exists, rebuild from its text with the same structure. Keep the old PDF.
- Create `C:\Users\ahmed\Desktop\GP36_AI\MEETING_2026-12-03\` (copies only) in the order I will present:
  ```
  00_START_HERE.pdf               one page: agenda in presenting order, 1-line message per item, file to open, time per item
  01_Progress_Review_2026-12-03.pdf
  02_CAD_v5_3\        CAD_v5_3_Explained.pdf + best 6-8 pictures (labelled, exploded, mounting)
  03_FEA\             FEA_Review_v2_2026-12-03.pdf + 6 key pictures (BC tower, BC plate, tower LC2 stress, tower LC2 displacement,
                      plate LC3 stress, mesh convergence chart) + results tables as one CSV/XLSX
  04_Control_MATLAB_Simulink\  CONTROL_SUMMARY.md/.pdf + Simulink/Stateflow/demo pictures
  05_Other_workstreams\         only what the progress review references (wiring/firmware, model & labels, test protocols/ICD) -
                      copy from UPLOAD_DRIVE_2026-11-29\3_*, 5_*, 6_*; do NOT copy 2_CAD_pod_v5_1 or v5_2
  06_Likely_questions.pdf        10-12 supervisor questions with short honest answers (FEA assumptions, why PLA, FOS meaning,
                      mesh, what is not tested, HC-SR04 ground echo, total mass on the car, next steps)
  ```
  File names in English, numbered so they sort in presenting order. Total size small enough for Drive (report the size).
- In `00_START_HERE.pdf` also add a short "status labels" box: implemented / simulated / tested / not started per workstream.

## 7. Finish
- Open-check every PDF page and every copied picture. List anything you could not do and why.
- Append to `PROJECT_LOG.md`, update `PROJECT_STATE.md` (current state + next action), and tell me in short Egyptian Arabic:
  what is in `MEETING_2026-12-03\`, what is still missing, and anything I must do by hand before the meeting.
