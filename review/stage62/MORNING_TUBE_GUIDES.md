# Morning report - tube guides B1/B2 (2026-11-26)

Done together with pod v5.1 (see `review/stage62/MORNING_CAD_V5_1.md`). Status: implemented and tested in software only.

- **B1** V-saddle (90 deg, 1.5 mm pad recess) + 2 x M6 U-bolts (ASSUMED leg centres 42 mm) for round tubes 20-35 mm.
- **B2** hinged sleeve clamp (inner M5 hinge pin + outer M5 clamp bolt, 1 mm squeeze gap) with sleeves 20/22/25/27/30/32/35 mm.
- Numbers (`hardware/cad_v5/out_tube/tube_report.json`): all parts single valid solids and fit the assumed bed; interference
  with the pod 0 at 0.001 cm3 for dummy tubes 20 and 35 mm; rail vs groove 0.0 cm3; guides below the plate (top z = -5 mm);
  minimum walls 2.15-4.7 mm around holes; sleeve wall 1.5 mm at 35 mm; guide gap at y = 0 is 2.0 mm.
- Issues: tubes must be 60 mm apart (else B3 bridge, not modelled); U-bolt size, pad and tube size are assumptions;
  B2 hinge is a change from the prompt (reason in `hardware/cad_v5_1/POD_V5_1_NOTES.md` section 4).
- One next action: measure the big car's tube diameter and spacing, then pick B1 or B2 (or B3).
