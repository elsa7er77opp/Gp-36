# Stage 62 - Vilnius bump review and clean set (2026-11-23)

**Verdict: the clean set is built and valid, but it is too small to justify a training run. No training was started.**

Label: tested for format and geometry. The label decisions are an **AI visual review from image tiles, unverified by a human** (Ahmed delegated the review in chat). No model, CARD val or test result was used.

## Review of 840 speedbump boxes
Rule: `review/clean_r2/STATUS_for_claude.md`. Decisions: `review/stage62/vilnius_bump_review/claude_review_decisions.csv`.

| Decision | Boxes | Note |
|---|---:|---|
| raised | 28 | clear physical strip, rubber bump or ramp edge |
| synthetic | 201 | rendered road frames |
| bad_box | 4 | mostly manhole-like objects labelled as bump |
| unsure | 607 | mostly zebra or checker marks with no clear height in the image |
| flat | 0 | not used; paint without a height cue was kept as unsure because some may be raised tables |

Only `raised` is eligible, so the 607 unsure boxes are excluded. Relabelling them as raised after seeing this count would weaken the written rule.

## Clean set
Folder: `data/incoming_2026-11-23/vilnius_clean_958x960/` (`build_report.json`, QA sheet `review/stage62/vilnius_bump_review/clean_set_check.jpg`).

- 21 images, 26 speed_bump boxes, 0 pothole boxes, 2,193,611 image bytes.
- All images are 958x960 (CARD v4 size), letterboxed with no crop. Check: 0 size, class or box-range errors.
- Images with any non-raised bump box were dropped. Manhole boxes were removed. Source data was not changed.
- The 28 raised boxes come from 20 near-duplicate groups, and several images show the same locations.

## Decision
- Do not train on this set now. 21 images are 0.17% of the current 12,091 training images, and they add no pothole data, so one seed could not separate any change from noise.
- Keep `card_C_11n_tgt_s0` as the reference. A1 remains open.

## Next path
- **Recommended:** collect own raised-bump and pothole sequences with `review/stage62/OWN_DATA_PROTOCOL.md`. This is also the path to an independent set for A1.
- **Backup:** search for another open dataset of raised bumps. A new download needs a new size approval, because the incoming folder is close to the approved 12 GB cap.
