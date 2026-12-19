# Tube-frame guides B1 and B2 (2026-11-26) - pointer file
Status: implemented and tested in software only (CadQuery); not printed, not fitted, tube size not measured.
The guides were built together with pod v5.1 (owner prompt PROMPT_CAD_V5_1_POWER.md Part A), so the full notes are in
`hardware/cad_v5_1/POD_V5_1_NOTES.md` section 4 (design, assumptions, print settings, how to choose a sleeve, per-car
fitting steps, B3 bridging option). Evidence: `out_tube/tube_report.json` (extract of `hardware/cad_v5_1/out/v5_1_report.json`).
Files: `hardware/cad_v5_1/out/guide_B1_L/R`, `guide_B2_upper_L/R`, `guide_B2_cap_L/R`, `sleeve_B2_<D>mm` (.step/.stl),
previews `preview_v5_1_guide_B1_tube20/35.png`, `preview_v5_1_guide_B2_tube20/35.png`.
Requirement (ICD I3b): round tube 20-35 mm, tube centres at the rail spacing 60 mm; B1 or B2. Result: all parts single valid
solids, interference 0 at 0.001 cm3 with the pod for tubes 20 and 35 mm, rail-vs-groove overlap 0, guides below the plate.
Deviation for review: B2 uses an inner M5 hinge pin + one outer M5 clamp bolt (a symmetric 2-bolt clamp would make the two
guides overlap at 60 mm spacing).
