# Pothole / speed bump label definition v1 (GP36) — 2026-11-26
Status: written by Claude, owner-approved approach (Ahmed, chat 2026-11-26 "اه"). Used for the CARD val relabel (valfix1) and for ALL future own-data labelling (A1 test set). Change only by a new version, before labelling starts.

## Basis
Pavement distress manuals treat potholes, patches, raveling and cracks as SEPARATE distress types (FHWA LTPP Distress Identification Manual: "Patching and Potholes" lists patch/patch deterioration and potholes as different items, raveling is a surface defect). Pothole = bowl-shaped depression / hole in the pavement surface (FHWA LTPP glossary; ASTM E1778 terminology: bowl-shaped holes in the pavement surface). Our class follows this.

## pothole = label it
A hole in the road surface where pavement material is MISSING and the hole has a visible edge or depth: dark interior or shadow, broken rim, exposed lower layer/base, or loose material inside. Label one box per hole, tight around the hole edge (not the surrounding cracked area). A group of separate holes = separate boxes; holes that touch = one box.
## NOT pothole = do not label
- Patch / repair (darker or lighter flat area with straight or smooth edges, no depth) — unless the patch itself has broken into a hole (then label the hole only).
- Raveling / surface wear (rough, lighter or darker area where only fine surface texture is lost, no rim, no depth).
- Cracks (lines, alligator/block cracking) without a missing piece.
- Manhole covers, valve caps, drain grates, painted marks, stains, wet spots, shadows.
## Borderline rule
If depth/edge cannot be seen with confidence at the image resolution (very far, very small, motion blur): do NOT label, and log it as "unsure" in the review file (not in the label file). Report the unsure count; never resolve unsure cases by looking at model scores.

## speed_bump = label it
A raised transverse hump or table across the lane, including painted or unpainted asphalt humps and prefabricated rubber/plastic bumps. Box covers the visible bump across the lane. NOT: rumble strips, cable protectors, rail tracks, curbs, painted lines only.

## Process rules (to avoid bias)
- Exhaustive: every image in scope is reviewed in full, not only where a model fired.
- Model candidates (if used) come from several models and are shown WITHOUT confidence and WITHOUT model name.
- Existing GT is checked both ways: boxes that break this definition are removed or fixed, not only new boxes added.
- New labels go to a NEW folder/version; the original stays. Results are reported on both versions.
Example crops from the 2026-11-26 review (review/stage61/audit/sample50_fpcrops_claude/): label = crops #6, #13, #46, #47, #48; not label: patch #43, #45; manhole #9, #40; crack #22, #33; raveling/unsure #12, #15, #18.
