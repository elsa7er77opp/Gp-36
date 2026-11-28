# GP36_AI — folder map (18 Nov 2026)

Project: AI-Powered Multi-Modal Perception System for Autonomous Micro-Mobility (Ahmed Elreefy, 23022692; supervisor Dr. Peter Makeen).
Full history and every decision: `review/clean_r2/STATUS_for_claude.md` (append-only). Test-use ledger: `review/metrics_r3/TEST_LEDGER.csv` (10 uses).

## Current state (one line)
Hazard model on CARD: paper protocol test mAP50 **0.967** (pothole 0.944, speed bump 0.991; paper 0.935). Unseen cities (place split) val **0.738** (pothole 0.750, speed bump 0.726). Place-split test not run yet.

## Folders
| What | Where |
|---|---|
| **Datasets in use** (CARD, resized to 958x960, YOLO labels, 0 pothole / 1 speed_bump) | `data/road_hazards_card_v4` (place split: 11,434 / 2,135 / 1,799), `data/road_hazards_card_paper` (paper random split: 10,757 / 3,074 / 1,537), `data/road_hazards_card_add` (657 extra train images for Run 3) |
| CARD originals (15,368 labelled frames, full size) | `data/card_raw` |
| Old track (mixed sources, model C) | `data/old_track/road_hazards_v3b_C`, `data/old_track/parts_r3`; ALLVAL/ALLTEST copies in `review/alldata_v1/ds` |
| Trained models | `runs/detect/<name>/weights/best.pt` — paper model `card_C_11n_paper_s0`, best place-split model `card_C_11n_tgt_s0`, reference model C `v3b_C_11n_960_s0_r2` |
| Run logs and metric files | `runs/*.txt` (e.g. `card_C_11n_paper_s0_PAPERTEST.txt`) |
| Run scripts in use (double-click; they `cd` to the project root) | `bat/` — `run_card_B/C/D/E_*`, `run_alldata_1/2_*`, `run_cleanup_A_inventory.bat` |
| Old run scripts (history only; paths inside are from before the 18 Nov re-organisation) | `bat/old/` |
| CARD scripts (fetch, build, split, leak check, per-place AP) | `review/card_v1/` |
| Vehicle software (hazard + COCO detectors, FSM) — do not edit without review | `perception/`, `detect_stream.py`, `tests/` |
| Reports for the supervisor | `docs/reports/` (CARD report 15 Nov), `docs/supervisor/` (briefs, meeting packs, outline), `docs/Elreefy_Ahmed_AI_Training_Log.docx` |
| Old notes, handoffs, prompts | `docs/old_notes/` |
| Tools / library code | `tools/`, `gp36data/`, `audit/`, `configs/`, `models/` |
| Older review material | `review/old/` |
| Other agents' leftovers (Manus skills, slides, work folder) | `archive/` |
| Weights at root (used by configs and bats) | `yolo11n.pt` (COCO, perception), `yolo11s.pt` (Run 2); `weights/` has the rest |

## Rules (unchanged)
No invented numbers; each number with its file. Test sets are used once, with Ahmed's OK, and recorded in the ledger. STATUS is append-only. Nothing is deleted without Ahmed's request; every move/delete is logged (`review/cleanup_2026-11-13/`, `review/cleanup_2026-11-18/`).

Old tools in `tools/` and `bat/old/` expect the pre-18-Nov layout (datasets at the root); they are history and are not meant to be re-run.
