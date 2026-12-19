"""Builds UPLOAD_DRIVE_2026-11-29/1_Progress_Review_2026-12-03.pdf (Claude chat, 2026-12-03).
Part A (new pages): work since 29/11 - CAD v5.3, FEA (tower + plate), MATLAB/Simulink pictures, status, questions, plan.
Part B: the 29/11 review (1_Progress_Review_2026-11-29.pdf, unchanged, not yet discussed because the meeting moved) appended.
Numbers: hardware/fea_v1 (results_summary.csv after '--- step13', plate_results.csv after '--- step10 v2', mesh_convergence.csv),
hardware/cad_v5_3/out/v5_3_report.json, POD_V5_3_NOTES.md."""
import os, sys, tempfile
from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak, KeepTogether
R = sys.argv[1]; OUT = sys.argv[2]
U = os.path.join(R, "UPLOAD_DRIVE_2026-11-29"); SCR = os.path.join(R, "hardware", "fea_v1", "screens")
TMP = tempfile.mkdtemp(); ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=14, spaceAfter=4)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12, spaceBefore=8, spaceAfter=4)
B = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=12.5)
S = ParagraphStyle("s", parent=B, fontSize=8, leading=10, textColor=colors.HexColor("#444444"))
C = ParagraphStyle("c", parent=B, fontSize=7.8, leading=9.5); CH = ParagraphStyle("ch", parent=C, fontName="Helvetica-Bold")
def pic(path, cap, w=170, crop=None):
    if not os.path.exists(path): return [Paragraph(f"<i>[missing: {os.path.basename(path)}]</i>", S)]
    im = Image.open(path).convert("RGB")
    if crop: im = im.crop(crop)
    im.thumbnail((1800, 1400)); q = os.path.join(TMP, os.path.basename(path)[:-4] + ".jpg"); im.save(q, quality=88)
    h = w * im.size[1] / im.size[0]
    return [KeepTogether([RLImage(q, width=w * mm, height=h * mm), Paragraph(cap, S), Spacer(1, 4)])]
def tbl(rows, widths):
    rows = [[Paragraph(str(c), CH if i == 0 else C) for c in r] for i, r in enumerate(rows)]
    t = Table(rows, colWidths=[x * mm for x in widths])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde6f0"))])); return t
CROP = (0, 205, 2240, 1480)
E = []
E += [Paragraph("GP36 - Progress Review, Weeks 11-12 (23 November - 3 December 2026)", H1),
      Paragraph("AI-Powered Multi-Modal Perception System for Autonomous Micro-Mobility Environmental Awareness<br/>"
                "Ahmed Elreefy (UH ID 23022692) - Supervisor: Dr. Peter Makeen - Meeting: 03/12/2026", B),
      Paragraph("The meeting planned for 29/11 moved to 03/12, so this file has two parts: <b>Part A</b> (first 6 pages) is the work done since 29/11; "
                "<b>Part B</b> is the 29/11 review, unchanged. Every result is labelled calculated, simulated or tested in software. The vehicles and "
                "most components have not been delivered, so nothing here is a hardware result and no acceptance criterion (A1-A9) is claimed as passed.", S),
      Paragraph("A1. Summary since 29/11", H2),
      Paragraph("&bull; <b>CAD v5.3</b> (final small fixes): HC-SR04 brackets with pitch 0..+15 deg against ground echo, tower cap and lens hood, "
                "optional electronics cover, cable-tie lugs and strain relief. Pod 672.6 g estimated (limit 1 kg); all software checks pass. "
                "Part-by-part report: CAD_v5_3_Explained.pdf.<br/>"
                "&bull; <b>FEA</b> (SolidWorks 2025 Simulation, linear static, SIMULATED): tower (with cap) and adapter plate under three assumed load "
                "cases. Governing: tower 0.584 MPa (FOS 55), plate 1.52 MPa (FOS 21) against 32.4 MPa PLA strength. Checked with hand calculations "
                "and a first mesh-refinement step. Report: FEA_Review_v2_2026-12-03.pdf.<br/>"
                "&bull; <b>Control</b>: MATLAB/Simulink/Stateflow model pictures exported for the review (plant, supervisor chart, PI, sensitivity).<br/>"
                "&bull; Detection model, firmware, wiring, protocols: no change since Part B.", B)]
E += [Paragraph("A2. CAD v5.3", H2)]
E += pic(os.path.join(U, "2_CAD_pod_v5_3", "labelled_v5_3_front.png"), "Fig. A1 - Pod v5.3 (software render): tower cap, lens hood, HC-SR04 brackets with pitch, optional cover, cable lugs.", w=120)
E += [tbl([["Item", "v5.2 (29/11)", "v5.3 (now)"],
           ["Pod mass, known items (estimate)", "649.7 g", "672.6 g (694.7 g with hood + cover)"],
           ["Overall height from a flat deck", "197 mm", "203 mm (limit 260 mm)"],
           ["HC-SR04", "level, yaw 0-30 deg", "yaw 0-30 deg + pitch 0..+15 deg (default +9)"],
           ["Open point", "ground echo of the HC-SR04 (F1)", "setting to be chosen by a ground-echo / low-obstacle test on the car"]], [55, 50, 75])]
E += [PageBreak(), Paragraph("A3. FEA of the tower and the adapter plate (SIMULATED)", H2),
      Paragraph("Model: PLA (E 2150 MPa, strength 32.4 MPa in the weak layer direction, used for the whole part), linear static. Load cases "
                "(ASSUMED design factors, to be replaced by IMU measurements): LC1 bump 3 g down, LC2 braking 1 g forward + 1 g down, LC3 severe 5 g down. "
                "Tower: foot fixed, camera, TF-Luna and tower cap as loads at their mounting holes. Plate: rails fixed, rest of the pod (503 g) as a "
                "remote load at its centre of mass. Every step was done by VBA macros with logs.", B),
      tbl([["Part", "Governing case", "Max von Mises", "FOS", "Max displ.", "Hand check (nominal)"],
           ["Tower + cap 16.1 g", "LC2 braking", "0.584 MPa", "55", "0.075 mm", "0.478 MPa (FEA/hand 1.22, corner effect)"],
           ["Adapter plate", "LC3 5 g down", "1.523 MPa", "21", "0.112 mm", "0.30-0.65 MPa x hole effect"]], [30, 26, 24, 12, 20, 68]),
      Spacer(1, 4),
      Paragraph("Mesh check (tower LC2): default mesh (29 159 nodes) 0.584 MPa, 4 mm mesh (46 413 nodes) 0.603 MPa (+3.3 %); finer meshes not run yet. "
                "Adding the tower cap raised the tower stress by 17.6 %. Even with half the datasheet strength and double the computed stress, FOS "
                "stays about 14 (tower) and 5 (plate). Not analysed: guides, bridge, U-bolts (need contact), printed-part strength, heat, creep, fatigue.", B)]
E += pic(os.path.join(SCR, "BC_tower_01_iso.png"), "Fig. A2 - Tower boundary conditions (LC2): fixed foot, gravity, camera / TF-Luna forces, tower cap remote load.", w=125, crop=CROP)
E += pic(os.path.join(SCR, "CAPv2_LC2_braking_1g_fwd_plus_1g_down_02_stress_vonMises.png"), "Fig. A3 - Tower with cap, LC2 braking: von Mises, max 0.584 MPa at the gusset/foot corner.", w=125, crop=CROP)
E += pic(os.path.join(SCR, "PL_LC3_severe_5g_down_02_stress_vonMises.png"), "Fig. A4 - Adapter plate, LC3 5 g: von Mises, max 1.52 MPa at the slots near the rail ends.", w=125, crop=CROP)
E += [PageBreak(), Paragraph("A4. Control model pictures (MATLAB R2024b / Simulink / Stateflow, SIMULATED)", H2)]
E += pic(os.path.join(U, "4_control_MATLAB", "screens", "01_simulink_plant_diagram.png"), "Fig. A5 - Simulink plant: duty, mode, battery voltage and grade into the plant block (battery - L298N - motors - wheels - car mass), encoder output.", w=150)
E += pic(os.path.join(U, "4_control_MATLAB", "screens", "02_stateflow_top.png"), "Fig. A6 - Full chain: range -> Stateflow supervisor (SAFE / WARNING / STOP) -> latency -> hub -> plant.", w=170)
E += pic(os.path.join(U, "4_control_MATLAB", "screens", "09_p4_pi_step_disturbance.png"), "Fig. A7 - PI speed loop (Kp 0.070, Ki 6.976, Ts 20 ms) on the nonlinear plant with a disturbance at 2 s (assumed motors).", w=120)
E += [Paragraph("A5. Status against the acceptance criteria (changes since Part B in bold)", H2),
      tbl([["ID", "Status"],
           ["A1", "open - best validation 0.750 / 0.748; needs the label definition decision and own test data (no change)"],
           ["A2, A3", "software path 49 ms p95 on laptop (not end-to-end); hardware test pending"],
           ["A4, A6, A8", "protocols frozen; need delivered sensors"],
           ["A5", "implemented and simulated (0.39-0.47 s); hardware test pending"],
           ["A7", "tracking module exists; validation needs own sequences"],
           ["A9", "<b>CAD v5.3 done in software; FEA of tower and plate done (simulated, FOS 55 / 21)</b>; wiring v3, firmware, control model, ICD v3 done in software; nothing printed"]], [20, 160]),
      Paragraph("A6. Questions for the supervisor", H2),
      Paragraph("&bull; FEA scope: are the tower and adapter plate with 3 g / 5 g / braking cases enough for now, or should the guides and bridge "
                "(contact model) and a frequency study come before printing?<br/>"
                "&bull; May I test-print the tower, cap and adapter plate in PLA now (about 305 g at 100 % infill, estimated) to weigh them and check the fit?<br/>"
                "&bull; HC-SR04 pitch: accept the plan to set it by a ground-echo test on the car?<br/>"
                "&bull; The questions of Part B section 9 (radio stop, pothole label definition, vehicle measurements, frozen test limits) are still open.", B),
      Paragraph("A7. Plan for the next two weeks", H2),
      Paragraph("&bull; Finish the mesh-refinement check (2 mm, 1.5 mm, plate) and run a frequency study of the pod.<br/>"
                "&bull; With approval: test print of tower + cap + plate, weigh, simple load / fit check against the FEA.<br/>"
                "&bull; CATIA screenshots of v5.3; measure the vehicles when available and set guides / camera tilt.<br/>"
                "&bull; Human review of the borderline pothole items, then re-evaluate the models on the corrected validation labels.", B),
      PageBreak(), Spacer(1, 60), Paragraph("Part B - Progress Review of 23-29 November 2026 (prepared for 29/11, not yet discussed)", H1),
      Paragraph("Unchanged copy of 1_Progress_Review_2026-11-29.pdf. Where Part B says CAD v5.2 or 'FEA next', Part A above is the newer status.", B)]
tmp = os.path.join(TMP, "partA.pdf")
SimpleDocTemplate(tmp, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                  title="GP36 Progress Review 2026-12-03").build(E)
w = PdfWriter()
for f in (tmp, os.path.join(U, "1_Progress_Review_2026-11-29.pdf")):
    for p in PdfReader(f).pages: w.add_page(p)
w.add_metadata({"/Title": "GP36 Progress Review 2026-12-03"})
with open(OUT, "wb") as fh: w.write(fh)
print("written", OUT, len(PdfReader(OUT).pages), "pages, part A", len(PdfReader(tmp).pages))
