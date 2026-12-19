# PROMPT — Claude Code: CAD v5.3 = final small fixes F1-F4 (+F6) from review/plan_W10/CAD_V5_2_FINAL_REVIEW_2026-11-28.md
Read that review, hardware/cad_v5_2/{pod_v5_2.py,POD_V5_2_NOTES.md,out/v5_2_report.json}. Skills: ahmed-core-rules, usage-saver, systematic-debugging, verification-before-completion.
Owner request (Ahmed, chat 2026-11-28 20:52: "review the CAD well, this will probably be the final"). New folder hardware/cad_v5_3/ (import v5.2 code; never edit older folders). No printing, no hardware, no deletes.
1. F1 HC-SR04 brackets: add pitch-up adjustment 0..+15 deg (3 deg steps, pivot + lock in an arc like the camera bracket), default +9 deg, yaw 0..30 kept. Report, for flat-deck heights 100/200/300/400 mm and the bridge case, the distance where the lower edge of the beam (half-angle 15 deg and 7.5 deg, datasheet measuring angle 15 deg) meets the ground, before and after.
2. F2 tower cap (printed, M3 or snap) + optional camera lens hood outside the camera cone (check cone).
3. F3 optional electronics cover (vents; must not block OLED, switch, jack, connector, battery door, sensor cones); give mass.
4. F4 cable clip points on tower back and plate, strain-relief tab at the GX20 connector.
5. F6 fix label overlap in the rear labelled view and the camera-pivot dimension position in the side-dimension view.
6. Re-run every v5.2 check (valid solids, interference 0.001 cm3 incl. all 17 vehicle cases, slide-in sweep, bed fit, FOV cones, access, walls >= 3 mm vehicle side), masses/CoM; STEP/STL; v5_3_report.json; POD_V5_3_NOTES.md; labelled/exploded renders; copy renders to UPLOAD_DRIVE_2026-11-29/2_CAD_pod_v5_3/ and VERIFY the copy (list the files).
7. Update hardware/catia_macros/capture_cad_views.CATScript as a NEW file capture_cad_views_v5_3.CATScript pointing to cad_v5_3.
Deliver review/stage62/MORNING_CAD_V5_3.md; append PROJECT_LOG / PROJECT_STATE. Final reply to Ahmed in short Egyptian Arabic.
