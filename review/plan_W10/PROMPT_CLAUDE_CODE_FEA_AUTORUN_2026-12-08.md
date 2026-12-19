# Claude Code prompt - finish the SolidWorks FEA by yourself (autonomous run, 2026-12-07 night)

Repo: `C:\Users\ahmed\Desktop\GP36_AI`. I am Ahmed (GP36). Supervisor meeting **Tuesday 2026-12-08**.
**I am asleep / away. Do not stop and do not ask me anything until the job is finished.** Take the most reasonable choice,
write it down, and continue. I follow your progress from my phone through Claude chat, which reads the status file below.
Approval (Ahmed, 2026-12-07 23:23): you may drive SolidWorks on this laptop yourself (COM automation, scripts, UI automation),
close / kill / restart SolidWorks when it hangs, install Python packages you need (pywin32, pywinauto, psutil).
Still forbidden: deleting or overwriting existing result files, logs, CSV rows or pictures; changing material, fixtures,
load values or geometry; uploads; anything outside this FEA job.

## 0. Read first (do not skip)
- `review/plan_W10/PROMPT_NEXT_CHAT_FEA_2026-11-29.md` - method + **SolidWorks API lessons 1-12** (read all of them).
- `PROJECT_LOG.md` entries 2026-11-29 to 2026-12-07 (FEA steps step2 ... step15, what was invalid and why).
- `hardware/sw_macros/step13_tower_cap_fix.bas` and `step15_mesh_convergence.bas` - the exact load setup per case
  (tower LC2 with cap; plate LC3) and the cap-face search by geometry. Port this logic; do not invent new loads.
- `hardware/fea_v1/mesh_convergence.csv`, `results_summary.csv`, `plate_results.csv` (valid rows: see the markers in them).

## 1. Status file (Claude chat reads it - keep it current)
Create `hardware/fea_v1/AUTORUN_STATUS.md` and append one line after every step: time, what you did, result or error, next step.
Append (never rewrite) to `PROJECT_LOG.md` at the end and after every finished mesh size.

## 2. The job, in this order
Use the same studies, never new ones (except a frequency study in step 2.5):
| # | Part / study | Case | Mesh (max element size, blended curvature-based) | Output |
|---|---|---|---|---|
| 2.1 | `tower.SLDPRT` / `LC1_bump_3g` | LC2 braking WITH cap | 2 mm | 1 row in mesh_convergence.csv |
| 2.2 | same | same | 1.5 mm | 1 row |
| 2.3 | `adapter_plate.SLDPRT` / `PLATE_all_cases` | LC3 5 g | default, 4 mm, 2 mm | 3 rows |
| 2.4 | tower: restore the default mesh and re-run LC2 with cap | - | default | must reproduce 0.583819687 MPa (check) |
| 2.5 | optional, only if 2.1-2.4 are done: frequency study of the tower (new study `TOWER_freq`, same material + fixture, default mesh, first 5 modes) | - | default | modes in Hz to a CSV |

Per run, exactly as step15 does: check the document title and study name; list the loads; tower: if the cap remote load is
missing re-add it by geometry (top face area 530 mm2 at Z 179 + 2 holes 53.4 mm2 at Y +-12, Z 174; remote load at (71.4, 0, 182.8) mm),
then set LC2 (gravity (9.81, 0, -9.81); camera per face (0.1089, 0, -0.1089) N; TF-Luna per face (0.0996, 0, -0.0996) N; cap
(0.158, 0, -0.158) N); plate: gravity (0, 0, -49.05), remote load (0, 0, -24.687) N. Refuse to solve if a load is missing.
Read nodes, elements, max von Mises (MPa), FOS vs 32.4, URES max; append a CSV row with the mesh label; save the part; take
screenshots (mesh, stress, displacement) with `hardware/sw_macros/fullscreen_shot.ps1` into `hardware/fea_v1/screens/MC_*`,
with SolidWorks in the foreground and no editor / terminal / dialog in front (check each picture by opening it).
Flag and reject a result identical to another case or part (lesson 6).

## 3. How to drive SolidWorks (meshing is the hard part)
- Preferred: Python + pywin32 COM. Attach to the running SolidWorks (`win32com.client.GetActiveObject("SldWorks.Application")`
  or start it), open the part, get `GetAddInObject("SldWorks.Simulation").CosmosWorks`, the study, set loads, `RunAnalysis`,
  read results (calls and units in lesson 11). Re-acquire every object after every solve (lesson 6). Keep each COM object in its
  own variable (lesson 4). Pass arrays as the API expects (lesson 3).
- **Meshing:** `CreateMesh` from the API hung SolidWorks twice (> 1 h) on 2026-11-29. So:
  1. Run every mesh attempt in a **separate process with a watchdog** (e.g. 15 min). Before meshing, close any modal dialog;
     the UI shows "Remeshing will delete the results ... OK/Cancel" - a hidden modal dialog may be what blocked the API call:
     watch for it with pywinauto / win32gui and press OK.
  2. If the API call hangs: kill SLDWORKS.exe (the part was saved before), restart SolidWorks, and use UI automation instead
     (pywinauto, uia backend): Simulation tree -> right-click "Mesh" -> "Create Mesh..." -> tick "Mesh Parameters" ->
     blended curvature-based -> maximum element size -> OK -> confirm the delete-results dialog. Wait until the node count is > 0.
  3. If both fail twice for one mesh size, write it in the status file, skip that size and continue with the next item.
- After any SolidWorks restart, re-open the part, re-check the study and the loads before solving.
- A solve that has not finished after 30 min counts as hung: kill, record, continue.

## 4. Report
When the table in section 2 is done (or every item tried), build `hardware/fea_v1/FEA_Review_v3_2026-12-08.pdf` with
`hardware/fea_v1/build_fea_review_v2.py` copied to `build_fea_review_v3.py` (keep v2 untouched): update section 5 (mesh refinement)
with the full tower table + chart (all mesh sizes) and a plate table, use the new mesh pictures you checked, add the frequency
results if made, and keep all other sections. Honest conclusion: if the tower peak keeps rising with refinement, say it sits on a
sharp re-entrant corner (stress singularity) and that the nominal hand-calc stress (0.478 MPa) is the reference there.
Open every page as an image and check it. Copy the PDF and the new pictures into `MEETING_2026-12-03\03_FEA\` as NEW files
(do not replace the old ones) and also into a new folder `MEETING_2026-12-08\FEA\`.

## 5. Finish
Last lines of AUTORUN_STATUS.md: DONE, a table of every mesh size with nodes / max stress / URES / status, files made,
what failed and why. Append the same to PROJECT_LOG.md. Leave SolidWorks open with tower.SLDPRT and study LC1_bump_3g on the
default mesh (step 2.4) so the screen matches the 0.584 MPa result.
