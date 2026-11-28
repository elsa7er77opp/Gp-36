# P8.3 - Inventory vs the previous one + cleanup PROPOSAL (2026-11-22, Claude Code)

**PROPOSAL ONLY. Nothing was deleted, moved or overwritten.** `secrets.h` (and any file named `secrets*`) is excluded
from every output. Script: `tools/stage61_inventory.py` (read-only). Outputs: `review/stage61/inventory_2026-11-22/`
(`sizes.csv`, `duplicates.csv`, `duplicates_real_copies.csv`, `stale_refs.csv`, `incomplete.csv`). 164,301 files listed
(venv and .git sized only).
Previous inventory: `review/cleanup_proposal_2026-11-20.md` (du sizes) and the executed cleanup
`review/cleanup_2026-11-21/CLEANUP_LOG.md`.

**Size note:** `sizes.csv` adds file bytes. Many data files are **hard links** (same file in several folders, e.g.
`data/old_track/parts_r3/...` and `data/old_track/road_hazards_v3b_C/...` share one inode, checked with
`os.path.samefile`). So byte sums overstate disk use: `data/old_track` is 7,790 MB in bytes but `du -sh` gives
2.8G + 1.4G. Use `du` for disk space.

## 1. Changes since the previous inventory (20/11)
| Item | 20/11 (proposal) | 22/11 (today) | Source |
|---|---|---|---|
| `.npy` image caches in card_v4/card_add | 38.5 GB (C1) | 0 in data/old_track; C1 deleted 21/11 | CLEANUP_LOG 21/11; `find -name *.npy` |
| `last.pt` in finished runs | 32 files (C2) | deleted 21/11 | CLEANUP_LOG 21/11 |
| `data/old_track` | 4.2G (du) | 2.8G + 1.4G (du) = same | `du -sh` today |
| New top folders | - | `PROJECT_FILES/` 201 MB, `UPLOAD_DRIVE_2026-11-22/` 14.5 MB, `STUDY_2026-11-22/` 3.1 MB, `hardware/cad_v4/` 517 MB | `sizes.csv` |
| C3-C8, C11 | proposed | still present, untouched | `sizes.csv` |

## 2. Stale paths (real ones; source `stale_refs.csv`, false positives removed by hand)
| Referenced in | Path | Note |
|---|---|---|
| `PROJECT_STATE.md` (21/11 update) | `review/stage58_59/RESULTS.md` | planned file; Stage 58 webcam bat never run, Stage 59 went to `review/stage59/` |
| `hardware/docs/DEVKIT_SETUP.md` | `tests/test_hub_link.py` | real path is `hardware/tests/test_hub_link.py` |
| `hardware/docs/DEVKIT_SETUP.md` §8, `hardware/wiring/WIRING.md` | "Only the DevKit has arrived" | wrong: nothing arrived (corrected copy `hardware/wiring/WIRING_v2_2026-11-22.md`) |
| `bat/run_cleanup_A_inventory.bat` | `review/cleanup_2026-11-13/inventory.csv` | output never produced / not present |
| `bat/run_card_C_trainval_visible.bat` | `runs/detect/card_C_11n_trval_e12/...` | run never made (bat not launched) - not an error, just unused |
| `bat/run_card_D_targeted_visible.bat`, `bat/run_card_E_paper_protocol_visible.bat` | `.../weights/last.pt` | **risk, see 4** |
Other hits (`weights/best.pt` inside bats, `runs/demo_esp/esp_link_` prefix, `deliverables/supervisor/YYYY-MM-DD/`,
`hardware/COM`) are relative names, prefixes or templates, not missing files.

## 3. Duplicates (files > 1 MB, same sha256)
- 393 groups found; **383 are hard links** (no space to free). **10 groups are real copies, 28.4 MB in total**
  (`duplicates_real_copies.csv`): papers copied into both `deliverables/supervisor/2026-11-22/` and
  `UPLOAD_DRIVE_2026-11-22/4_papers/` (intended - two packages), outline PDF/DOCX builds in `docs/supervisor/...`,
  identical `predictions.json` in `v3b_C_..._VALv4` vs `_VALv5` and in `compare_three_yolo_CARDVAL_20261117` vs
  `card_C_11n_tgt_s0_CARDVAL`, three sheet images in `docs/supervisor/...` vs `review/old/...`.
- Suggestion: keep all (small; they are parts of separate evidence packages). Not worth the risk.

## 4. Incomplete artifacts / risks (source `incomplete.csv`)
| Kind | Count / path | Comment |
|---|---|---|
| **Launcher risk after the 21/11 `last.pt` cleanup** | `bat/run_card_D_targeted_visible.bat`, `bat/run_card_E_paper_protocol_visible.bat` | Both choose "resume from last.pt" else "train from scratch" and write the train log with `>`. `last.pt` is gone, so an accidental double-click would **start a new training** (D also re-runs `card_add_build.py`) and **overwrite** `runs/card_C_11n_tgt_s0_train.log` / `runs/card_C_11n_paper_s0_train.log` (evidence of the candidate and paper models). F and B bats check `.done` first and are safe. |
| train run without `weights/best.pt` | `runs/detect/v3b_C_11n_960_s0` | old track; folder has a `weights/` dir but no best.pt |
| train logs without `.done`/`.failed` | 6 old `v3a_r2_*`, `v3b_A_*` logs | old runs from before the marker convention; informative only |
| zero-byte files | 8,608 | 8,604 are empty YOLO label files (background images) in `data/old_track` (7,783), `review/alldata_v1/ds` (718), `data/road_hazards_card_add/labels` (103) - normal. Others: `tools/__init__.py` (normal), `runs/r3_queue3.log`, `review/alldata_v1/make_copy.log`, `review/old/.../verify_r2.log` (empty logs) |
| empty dirs | 34 | mostly empty `test`/`val` split folders in `data/old_track/parts_r3/*` (normal for part folders) |

## 5. Proposed actions (Ahmed decides each; nothing done)
| # | Action | Why | Consequence | Recommendation |
|---|---|---|---|---|
| N1 | Move `bat/run_card_D_targeted_visible.bat` and `bat/run_card_E_paper_protocol_visible.bat` to `bat/old/` (or add an `if exist runs\<N>_train.done goto end` line at the top) | Prevent accidental retraining and log overwrite | Bats no longer one-click runnable (both runs are finished) | **Do it** (move = reversible) |
| N2 | Fix `tests/test_hub_link.py` path in `hardware/docs/DEVKIT_SETUP.md` and the "Only the DevKit has arrived" line (edit in place or v2 copy) | Stale doc | none | Do it (text edit) |
| N3 | Replace `review/stage58_59/RESULTS.md` mention in the next PROJECT_STATE checkpoint with `review/stage59/RESULTS.md` + "Stage 58 not run" | Stale handoff | none | Done in tonight's checkpoint text (append, history unchanged) |
| N4 | Remove 3 empty logs (`runs/r3_queue3.log`, `review/alldata_v1/make_copy.log`, `review/old/.../verify_r2.log`) | Noise | none (0 bytes) | Optional |
| N5 | Old items C3-C8, C11 from 20/11 | unchanged since the proposal | see `review/cleanup_proposal_2026-11-20.md` | Archive to external disk rather than delete (C6/C7 provenance) |
| N6 | Real duplicate copies (28.4 MB) | small | lose package completeness | **Keep** |
Fallback if unsure on any item: leave it; total recoverable space from N4-N6 is small, the main disk users are data
sets needed for provenance.
