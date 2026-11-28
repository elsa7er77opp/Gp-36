# PROMPT — Claude Code: CARD val relabel to definition v1 (valfix1), Avetrana first
Run AFTER the other lanes, in parallel with GPU training only if it does not need the GPU (CPU inference is fine). Read review/stage65/POTHOLE_LABEL_DEFINITION_v1.md, review/stage61/audit/SAMPLE50_CLAUDE_REVIEW_2026-11-26.md, review/stage61/P1_1_FP_TOWN_AUDIT.md, review/stage62/vilnius_bump_review (reuse the review-page approach). Skills: ahmed-core-rules, usage-saver, routine-to-haiku, verification-before-completion, senior-computer-vision.

## Owner approval (Ahmed, chat 2026-11-26 19:59) — scope
APPROVED: create a NEW val version data/road_hazards_card_v4_valfix1/ (images hard-linked or referenced, labels new) where the 763 Avetrana val images are relabelled to definition v1; other val images copied unchanged. Claude (AI) is the reviewer, as with Vilnius; record that it is AI review, not human-verified. CPU inference of existing models on VAL to make candidates.
NOT APPROVED: changing data/road_hazards_card_v4 (original val stays the official reference), train labels, test sets, model replacement, GPU jobs that collide with the T1/T2 queue.

## Method (follow the definition's bias rules)
1. Candidates = union of predictions (conf >= 0.10) from baseline card_C_11n_tgt_s0, E1, E2 and, if finished, T1/T2 + all existing GT boxes. Show crops WITHOUT confidence and model name, in random order.
2. For every Avetrana image, also review the full image (tiles) for potholes no model found.
3. Each existing GT: keep / fix box / remove (with reason by definition). Each candidate: pothole / not (patch, raveling, crack, cover, other) / unsure.
4. Self-consistency: re-review a random 10 % with shuffled order on a separate pass; report agreement; if < 90 %, stop and report.
5. Build valfix1 labels; format check; counts before/after per class; list of every change with reason (CSV).
6. Evaluate (Ultralytics yolo val, same settings) baseline, E1, E2 (and T1/T2 if done) on BOTH CARD v4 val and valfix1; table per class AP50/P/R. Note: candidates came partly from these models, so valfix1 can favour them; report this limitation.
Deliver review/stage65/VALFIX1_REPORT.md (+ changes CSV, review page, counts, results), append PROJECT_LOG / PROJECT_STATE / STATUS_for_claude.md. Final reply to Ahmed in short Egyptian Arabic. A1 stays open (val is not the independent set).
