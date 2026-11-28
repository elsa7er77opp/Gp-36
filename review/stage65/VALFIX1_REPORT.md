# valfix1 - Avetrana val relabel to definition v1: STOPPED at the self-consistency check (2026-11-28)

**Result: STOPPED by the prompt's own rule.** Primary self-agreement was **87.2 %** (177 of 203), below the required 90 %
(`review/plan_W10/PROMPT_VAL_RELABEL.md` step 4: "if < 90 %, stop and report"). The following were therefore **NOT done**:
- the valfix1 labels were not built; `data/road_hazards_card_v4_valfix1/` was not created;
- the full-image band review (step 2) was not done;
- nothing was evaluated on valfix1.

The original `data/road_hazards_card_v4` was only read, never changed. VAL only; no test set; no GPU (CPU inference);
no model replaced. Reviewer: Claude (AI visual review, **not human-verified**). A1 stays open.

## 1. What was done
| Step | Status | Evidence |
|---|---|---|
| Scope check | 763 Avetrana val images (avetrana_1 428, _3 172, _4_highspeed 163), 928 GT boxes: pothole 888, speed_bump 40, 0 empty | `tools/stage68_valfix1.py` (assert 763), profile run |
| 1. Candidates | CPU inference, conf >= 0.10, imgsz 960, NMS IoU 0.7: base 1,472, E1 1,455, E2 1,581, T1 1,654, T2 1,510 predictions | `review/stage65/valfix1/preds_m_*.csv`, `infer_info.json`, `review/stage65/valfix1_infer_log.txt` |
| | Union of GT and all predictions (same class, greedy IoU >= 0.5): **2,033 candidates** (928 seeded by GT, 1,105 model-only; pothole 1,921, speed_bump 112) | `valfix1/candidates.csv` |
| | Crops shown in a random order (seed 68), with no confidence, model name or GT/prediction source: 68 sheets of 30 crops; speed bumps on 10 larger sheets | `valfix1/sheets_cand/`, `valfix1/sheets_bump/` |
| 3. Pass-1 verdicts | all 2,033 reviewed: P 695, U (unsure) 908, N-crack 135, N-other 134, N-patch 81, N-cover 80 | `valfix1/claude_decisions_pass1.csv` |
| 4. Self-check | random 10 % (203 items; seed 6868), new shuffled order, separate pass; the mapping file was read only after pass 2 was written | `valfix1/claude_decisions_selfcheck.csv`, `selfcheck_map.csv`, `selfcheck_result.json` |
| 2. Band review (missed potholes) | sheets built (128 road-band sheets, every image, all candidates outlined); **not reviewed** (stopped) | `valfix1/sheets_band/`, `band_index.csv` |
| 5-6. Build + evaluate | **not done** (stopped) | - |

## 2. Self-consistency result
Rule written before pass 2 (`valfix1/selfcheck_rule.txt`): primary = same label decision (label vs do-not-label, where U
and every N-* count as do-not-label); stop if below 90 %. Secondary = exact verdict code (reported only).

| | Count | Rate |
|---|---|---|
| Primary agreement (label decision) | 177 / 203 | **87.2 %** (< 90 % -> STOP) |
| Exact verdict agreement | 163 / 203 | 80.3 % |
| pass 1 label -> pass 2 no label | 13 | |
| pass 1 no label -> pass 2 label | 13 (12 from U, 1 from N-crack) | |

All 26 disagreements are listed in `valfix1/selfcheck_disagreements.csv`. 25 of the 26 are between P and U: the
borderline "is depth/edge visible?" case, which these 200 px crops (3x the box) do not settle. 15 of the 26 are on
existing GT boxes. The flips go both ways in equal numbers, so this is decision noise, not a drift in one direction.

## 3. What pass 1 says (reported for information; NOT used for labels because the check failed)
- Existing GT, 928 boxes: label 406; unsure 380; not a pothole 142 (crack 102, patch 16, cover 11, other 13).
  Pass 1 would therefore have removed or left unsure more than half of the Avetrana GT, mainly as "unsure".
- Model-only candidates, 1,105: label 289 (unlabelled holes); not a pothole 288; unsure 528.
- **Speed bumps:** all 40 Avetrana speed_bump GT boxes are painted pedestrian crossings. In these frames no raised
  edge or ramp can be seen; some show yellow/orange markings. Under the definition ("NOT: painted lines only";
  unsure = do not label) all 40 are "unsure". This needs Ahmed's call, because the original CARD annotators may have
  known which crossings are raised.

## 4. Why it failed, and backup paths (each needs Ahmed's choice before any rerun)
Cause: definition v1 hinges on "visible edge or depth", but at this camera distance most Avetrana holes are 20-40 px
wide. At the crop resolution a large share of cases stays borderline, so the reviewer's decision flips between passes.
1. **Higher-resolution review:** re-crop at native pixels (no downscale; 2x upscale for boxes under 40 px), one
   pass + a 10 % re-check under the same 90 % rule. About 70 sheets more. Ready to run with the current tool.
2. **Consensus labelling:** run a full second pass on all 2,033 candidates. Label only items marked P in both passes;
   disagreements count as unsure. Report the agreement on all items (not only 10 %). Tighter, but costs one more full review.
3. **Human check of the borderline set:** Ahmed (or a teammate) reviews only the U and disagreement items, using the
   existing sheets (`sheets_cand/`, verdicts in the CSV).
4. **Change the definition** (v2) for far/small holes, e.g. a minimum box size below which holes are always "unsure"
   and are ignored in scoring (Ultralytics cannot ignore regions, so this needs a custom matcher). Needs a written
   v2 before labelling.
5. **Speed bumps:** decide whether painted crossings with yellow/orange markings count as raised (labelled) or not.

## 5. Files
`tools/stage68_valfix1.py` (infer / cluster / sheets / selfcheck; `build` not run); all outputs are under
`review/stage65/valfix1/`. No file under `data/` was created or changed.

---
# Addendum 2026-11-28: backup path 1 (higher-resolution review), chosen by Ahmed. STOPPED again
Rule (written in STATUS before the pass): a new pass B over all 1,921 pothole candidates, using native-resolution crops
(side max(3x box, 120 px), shown at 240 px), in a new random order (seed 69), with pass-1 verdicts hidden. Then a new
random 10 % re-check (seed 6969, 192 items) in a separate pass. Continue only if label-decision agreement >= 90 %.

| | Count | Rate |
|---|---|---|
| Pass B verdicts (1,921) | P 602, U 814, N-crack 163, N-patch 127, N-other 114, N-cover 101 | `valfix1/claude_decisions_passb.csv` |
| **Re-check agreement (label decision)** | **155 / 192** | **80.7 % (< 90 % -> STOP)** |
| Exact verdict agreement | 123 / 192 | 64.1 % |
| pass B label -> re-check no label | 26 (P->U 21, P->N-crack 3, P->N-patch 2) | |
| pass B no label -> re-check label | 11 (U->P 10, N-patch->P 1) | |
| For information: pass 1 vs pass B label agreement, all 1,921 | 1,618 / 1,921 = 84.2 % (P in both: 497) | |

Evidence: `valfix1/sheets_passb/` (81 sheets), `sheets_passb_check/` (8), `passb_map.csv`, `passb_check_map.csv`,
`claude_decisions_passb_check.csv`, `passb_check_result.json` (lists every disagreement).
Tool: `tools/stage68_valfix1.py passb | passb_check`.

**Reading.** Higher resolution did not raise consistency: 80.7 % now vs 87.2 % in pass 1, so it went down. The flips are
again almost all P <-> U on small, shallow surface-loss holes: a hole edge is visible but its depth cannot be judged.
Under definition v1 these cases are inherently borderline. One AI reviewer cannot settle them reliably, at either
resolution. Over the whole set, two independent passes agree on 84 % of decisions. Nothing was built and nothing was
evaluated. Original val unchanged; no test set used; A1 open.

**Backup paths left (Ahmed decides; each needs a rule written before it runs):**
1. **Human check of the borderline set** (recommended): Ahmed or a teammate reviews only the items where the two AI
   passes disagree or either pass said U. The existing sheets and CSVs can serve as a review page.
2. **Consensus labels without a new pass:** label = P in both pass 1 and pass B (497 boxes); not-pothole in both = remove;
   all others = "unsure", scored as ignore regions with a custom matcher (Ultralytics val cannot ignore regions).
   Needs a written rule and the custom matcher. Report it as AI-consensus, not as verified.
3. **Definition v2:** add a measurable cut. For example, holes under a minimum box size, or with no visible dark interior
   or rim, are always "unsure" and ignored. Write it before relabelling.
4. **Drop valfix1:** keep CARD v4 val as the only reference, and put the effort into the A1 own-data test labels, using
   the v1 definition with a human labeller.
