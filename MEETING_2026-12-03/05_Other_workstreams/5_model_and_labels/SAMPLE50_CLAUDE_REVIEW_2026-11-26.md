# Avetrana 50-image pothole FP check — Claude visual review (2026-11-26)
Status: AI visual review of crops, NOT human-verified. Ahmed delegated this check to Claude in chat (2026-11-26). Read-only on data and labels; CARD v4 VAL only; no test set.
Method: every pothole prediction with conf >= 0.25 and IoU < 0.5 to any pothole GT in the 50 sample images (review/stage61/audit/sample50/, picked by Claude Code with seed 61) was cropped at 3x box size with GT (green) and FP (red) drawn: 66 FP crops. Each crop got one verdict. Evidence: sample50_fpcrops_claude/crops_00..05.jpg, meta.json, claude_verdicts_per_fp.csv. Preds from preds_val.csv (model card_C_11n_tgt_s0).

| Verdict | Crops | Share |
|---|---|---|
| unlabelled_pothole (same kind of damage that is labelled elsewhere, often next to a GT box) | 23 | 35 % |
| ambiguous_surface_loss (raveling, shallow surface loss, small dark spots) | 18 | 27 % |
| patch_or_repair | 8 | 12 % |
| crack | 8 | 12 % |
| manhole_cover_or_grate | 7 | 11 % |
| box_too_small_or_big (near miss) | 2 | 3 % |
Note: consecutive frames show the same object several times (e.g. one manhole in 3 crops, one pothole in 4), so counts are crops, not distinct objects.

## Reading
1. About one third of these "false positives" are real potholes that are not labelled, and another quarter are borderline damage. The Avetrana pothole labels are incomplete/inconsistent, so val pothole precision and AP50 are biased LOW by an unknown amount. The model is partly being punished for being right.
2. About one third are genuine look-alikes (patches, cracks, manholes/grates): a real model weakness -> hard negatives (T2 hazard-free HRP4K images help only partly; manholes/patches need explicit negatives).
3. For A1 the lesson is decisive: the independent test set must be labelled exhaustively with a written pothole definition (what counts: depth/edge visible, surface-layer loss? patches? cracks?), otherwise A1 cannot be measured fairly.

## Proposed next steps (need Ahmed's approval: dataset/label changes)
- Write the pothole label definition (one page, with example crops from this review).
- Re-label Avetrana val (763 images) to that definition as a NEW val version (old val kept), then re-evaluate baseline/T1/T2 on both versions.
- Collect hard negatives for manholes, grates and patches.
Limits: one reviewer (AI), crops at reduced resolution, one model, one operating point, one town.
