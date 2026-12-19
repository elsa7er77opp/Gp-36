"""Builds FEA_Review_v1 PDF for the GP36 pod (tower + adapter plate), SolidWorks 2025 Simulation.
Usage: python build_fea_review.py <screens_dir> <out_pdf>
Screenshots are full-screen PNGs (2560x1600) taken by the macros; they are cropped to the tree + graphics area.
Every number below is copied from hardware/fea_v1/step7.txt, results_summary.csv, step10.txt (v2 block),
plate_results.csv (rows after '--- step10 v2'), hand_calc_tower.md, hand_calc_plate.md (2026-11-29)."""
import os, sys, tempfile
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak, KeepTogether

SCR, OUT = sys.argv[1], sys.argv[2]
TMP = tempfile.mkdtemp()
ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, spaceAfter=6)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12, spaceBefore=8, spaceAfter=4)
B = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=12.5)
S = ParagraphStyle("s", parent=B, fontSize=8, leading=10, textColor=colors.HexColor("#444444"))

def img(name, cap, w=170):
    p = os.path.join(SCR, name)
    if not os.path.exists(p):
        return [Paragraph(f"<i>[missing screenshot: {name}]</i>", S)]
    im = Image.open(p).convert("RGB").crop((0, 205, 2240, 1480))
    im.thumbnail((1600, 1000))
    q = os.path.join(TMP, name[:-4] + ".jpg"); im.save(q, quality=85)
    h = w * im.size[1] / im.size[0]
    return [KeepTogether([RLImage(q, width=w * mm, height=h * mm), Paragraph(cap, S), Spacer(1, 4)])]

C = ParagraphStyle("c", parent=B, fontSize=7.8, leading=9.5)
CH = ParagraphStyle("ch", parent=C, fontName="Helvetica-Bold")
def tbl(rows, widths, hdr=True):
    rows = [[Paragraph(str(c), CH if (hdr and i == 0) else C) for c in r] for i, r in enumerate(rows)]
    t = Table(rows, colWidths=[x * mm for x in widths])
    st = [("FONTSIZE", (0, 0), (-1, -1), 8), ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    if hdr:
        st += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde6f0")), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    t.setStyle(TableStyle(st)); return t

E = []
E += [Paragraph("GP36 Pod v5.3 - FEA Review v1 (tower and adapter plate)", H1),
      Paragraph("Ahmed Elreefy, GP36 - SolidWorks Premium 2025 SP1.2 Simulation, linear static - 2026-11-29. "
                "<b>Status: SIMULATED.</b> No part has been printed, loaded or measured.", B), Spacer(1, 6)]

E += [Paragraph("1. Summary", H2),
      tbl([["Part", "Governing case", "Max von Mises (MPa)", "FOS vs 32.4 MPa", "Max displacement (mm)", "Hand check"],
           ["Tower (PLA, 120 g)", "LC2 braking 1 g fwd + 1 g down", "0.497", "65", "0.064", "0.406 MPa nominal (FEA/hand 1.22)"],
           ["Adapter plate (PLA, 169 g)", "LC3 severe 5 g down", "1.523", "21", "0.112", "0.30-0.65 MPa nominal (x holes)"]],
          [32, 40, 26, 22, 26, 34]), Spacer(1, 4),
      Paragraph("Both printed parts are far from the PLA strength in every case. The weakest region of the pod analysed so far "
                "is the plate around the slots/notches just behind the rail ends (45 mm rear overhang). The results depend on the "
                "assumptions in section 2; the large margins mean the conclusion holds even if the printed strength is half the "
                "datasheet value and the real stress is twice the computed one (tower FOS ~16, plate FOS ~5).", B)]

E += [Paragraph("2. Method and assumptions", H2),
      Paragraph("Workflow: every step was done by VBA macros run in SolidWorks (hardware/sw_macros/step2 ... step10); each macro "
                "writes a log (hardware/fea_v1/step*.txt) and full-screen screenshots (hardware/fea_v1/screens). "
                "The mesh was created once in the UI per study (Mesh &gt; Create Mesh, default settings) because the API mesh call "
                "hung; all load setting, solving and result reading was by macro.", B),
      tbl([["Item", "Value", "Source / status"],
           ["Material", "PLA, E 2150 MPa, strength 32.4 MPa (Z / layer direction), rho 1240 kg/m3", "PolyMax PLA TDS v5.4 (as used in the macro); weakest direction applied to the whole part"],
           ["Poisson ratio", "0.36", "ASSUMED"],
           ["Geometry", "tower.step, adapter_plate.step from hardware/cad_v5_3/out (imported, unchanged)", "CAD v5.3; masses match v5_3_report.json (tower 120.0 g)"],
           ["Load factors", "LC1 3 g down (bump), LC2 1 g forward + 1 g down (braking), LC3 5 g down (severe)", "ASSUMED design factors, not measured on the vehicle"],
           ["Forward", "+X = sensor / camera direction", "pod_v5_3.py frame (+X along the sensor)"],
           ["Tower loads", "self-weight x case; camera 22.2 g and TF-Luna 20.3 g as forces on their pivot holes", "masses from the CAD report"],
           ["Tower fixture", "bottom face of the foot fully fixed", "bolts not modelled (stiffer than reality)"],
           ["Plate loads", "self-weight x case; rest of pod 503.3 g as one remote direct load at its COM (-3.2, -1.8, 54.3) mm on the top face", "pod 672.6 g and COM from v5_3_report.json; plate COM from SolidWorks"],
           ["Plate fixture", "both rail bottoms (Z -11) + rail front ends (front stop) fixed", "dovetail clearance and contact not modelled"],
           ["Mesh", "tower 29 159 nodes / 16 350 elements; plate 34 185 nodes", "default mesh, no convergence study yet"]],
          [26, 78, 66])]

E += [PageBreak(), Paragraph("3. Tower results", H2),
      tbl([["Case", "Max von Mises (MPa)", "FOS", "URES max (mm)", "UX max (mm)", "UZ min (mm)"],
           ["LC1 bump 3 g down", "0.227", "143", "0.030", "0.029", "-0.0077"],
           ["LC2 braking 1 g fwd + 1 g down", "0.497", "65", "0.064", "0.062", "-0.0151"],
           ["LC3 severe 5 g down", "0.378", "86", "0.050", "0.048", "-0.0128"]], [52, 28, 16, 26, 24, 24]),
      Paragraph("Checks: LC3 = 5/3 x LC1 (linear); LC1 re-run reproduces 0.2269 MPa; UZ negative in all cases (loads act "
                "downward); LC2 UX 0.062 mm vs about 0.010 mm from 1 g down alone (forward load acts along +X). The maximum "
                "stress is at the sharp corner where the gussets meet the foot. Note: all tower cases were run in one study "
                "named LC1_bump_3g (loads changed by macro), so the study name in the pictures is the same.", S), Spacer(1, 4)]
E += img("LC2_braking_1g_fwd_plus_1g_down_02_stress_vonMises.png", "Fig. 1 - Tower, LC2 braking: von Mises (N/m2), max 0.497 MPa at the foot/gusset corner. Pink arrows: camera and TF-Luna forces; red arrow: gravity.")
E += img("LC2_braking_1g_fwd_plus_1g_down_03_displacement.png", "Fig. 2 - Tower, LC2 braking: resultant displacement (mm), max 0.064 mm at the top (deformation exaggerated).")
E += img("LC1c_03_stress_vonMises.png", "Fig. 3 - Tower, LC1 bump 3 g: von Mises, max 0.227 MPa.")
E += img("LC1c_04_displacement.png", "Fig. 4 - Tower, LC1 bump 3 g: displacement, max 0.030 mm.")
E += img("LC3_severe_5g_down_02_stress_vonMises.png", "Fig. 5 - Tower, LC3 severe 5 g: von Mises, max 0.378 MPa.")
E += img("LC3_severe_5g_down_03_displacement.png", "Fig. 6 - Tower, LC3 severe 5 g: displacement, max 0.050 mm.")

E += [Paragraph("4. Tower hand calculation (beam theory)", H2),
      Paragraph("The side flanges are not connected to the foot (their bottom face at Z 9 mm is free), so the joint section at "
                "Z = 9 mm is the back-wall strip over the foot (2.5 x 50 mm) plus two gussets (12.5 x 4 mm): A = 225 mm2, "
                "neutral axis x = 50.42 mm, I = 4492 mm4, c = 10.42 mm. Tower centroid from simple solids x 63.5, z 85.4 mm "
                "(volume 96.6 cm3 vs 96.8 cm3 in SolidWorks). M = sum(Fx (z - 9)) + sum(Fz (x - xs)); sigma = N/A + M c / I.", B),
      tbl([["Case", "M (N mm)", "N (N)", "sigma hand (MPa)", "sigma FEA (MPa)", "FEA / hand", "FOS hand", "FOS FEA"],
           ["LC1 3 g down", "86.4", "4.78", "0.222", "0.227", "1.02", "146", "143"],
           ["LC2 braking", "172.1", "1.59", "0.406", "0.497", "1.22", "80", "65"],
           ["LC3 5 g down", "144.0", "7.97", "0.369", "0.378", "1.02", "88", "86"]], [30, 18, 14, 24, 24, 18, 18, 18]),
      Paragraph("Beam theory gives the nominal stress; the FEA also captures the corner concentration, so FEA &gt;= hand is "
                "expected. It is largest in LC2, where bending dominates. (hardware/fea_v1/hand_calc_tower.md, .py)", S)]

E += [Paragraph("5. Adapter plate results", H2),
      tbl([["Case", "Max von Mises (MPa)", "FOS", "URES max (mm)", "UZ min (mm)"],
           ["LC1 bump 3 g down", "0.914", "35", "0.067", "-0.067"],
           ["LC2 braking 1 g fwd + 1 g down", "0.079", "408", "0.003", "-0.003"],
           ["LC3 severe 5 g down", "1.523", "21", "0.112", "-0.112"]], [60, 32, 18, 30, 30]),
      Paragraph("Checks: LC3/LC1 = 1.667 (= 5/3, linear); results are logged with the study and document name "
                "(PLATE_all_cases in adapter_plate.SLDPRT). A first run (step10 v1) returned numbers identical to the tower and "
                "was rejected. LC2 gives a lower plate stress because the forward moment is spread over the top face as a linear "
                "pressure that lifts the rear overhang; the real component mounts may load the rear differently, so the LC2 plate "
                "value is model-dependent and LC3 is taken as governing.", S), Spacer(1, 4)]
E += img("PL_LC3_severe_5g_down_02_stress_vonMises.png", "Fig. 7 - Plate, LC3 severe 5 g: von Mises, max 1.52 MPa at the slots/notches near the rail ends. Pink lines: remote load (rest of pod) to the top face.")
E += img("PL_LC3_severe_5g_down_03_displacement.png", "Fig. 8 - Plate, LC3: displacement, max 0.112 mm at the rear overhang.")
E += img("PL_LC1_bump_3g_down_02_stress_vonMises.png", "Fig. 9 - Plate, LC1 bump 3 g: von Mises, max 0.914 MPa.")
E += img("PL_LC1_bump_3g_down_03_displacement.png", "Fig. 10 - Plate, LC1: displacement, max 0.067 mm.")
E += img("PL_LC2_braking_1g_fwd_plus_1g_down_02_stress_vonMises.png", "Fig. 11 - Plate, LC2 braking: von Mises, max 0.079 MPa (see note above).")

E += [Paragraph("6. Plate hand calculation", H2),
      Paragraph("Rear overhang behind the rail ends treated as a cantilever plate strip loaded by the 3 g pressure "
                "q = 7.98e-4 N/mm2 (rest of pod + plate self-weight). sigma = 6 M / (b t2), t = 4 mm.", B),
      tbl([["Section", "L (mm)", "b (mm)", "M (N mm)", "sigma nominal (MPa)", "FEA max (MPa)", "FEA / hand"],
           ["Rail end X = -55, full width", "45", "120", "97.0", "0.30", "0.91", "3.0"],
           ["Notch line X ~ -45, net width", "55", "84", "144.8", "0.65", "0.91", "1.4"]], [48, 14, 14, 18, 28, 24, 20]),
      Paragraph("The FEA maximum sits on the slot/notch holes of this line, so nominal 0.30-0.65 MPa times a hole "
                "concentration of about 1.5-3 matches 0.91 MPa in order of magnitude. This check is looser than the tower "
                "check (2-D plate, many holes). (hardware/fea_v1/hand_calc_plate.md, .py)", S)]

E += [Paragraph("7. Not covered yet / limitations", H2),
      Paragraph("- Guides (PETG), bridge, saddles and U-bolts not analysed (need contact definitions).<br/>"
                "- Tower cap 16.1 g not included in the tower loads (estimated +15 % stress in LC2, FOS still about 55).<br/>"
                "- No mesh convergence study; peak values at sharp corners/holes can rise with refinement.<br/>"
                "- Printed PLA (infill, layer adhesion) may be weaker than the datasheet; heat (PLA softens about 55-60 C) and "
                "creep not analysed; vibration fatigue not analysed; bolts and threads not analysed.<br/>"
                "- Load factors 3 g / 5 g / 1 g braking are assumed; they should be replaced by IMU measurements on the vehicle.<br/>"
                "- Setup screenshots (fixtures and loads before solving) still to be recaptured cleanly.", B)]

E += [Paragraph("8. Files", H2),
      Paragraph("hardware/fea_v1: tower.SLDPRT, adapter_plate.SLDPRT, step*.txt logs, results_summary.csv (tower), "
                "plate_results.csv (use the rows after '--- step10 v2'), hand_calc_tower.*, hand_calc_plate.*, screens/*.png. "
                "hardware/sw_macros: step2 ... step10 macros, fullscreen_shot.ps1. PROJECT_LOG.md entries of 2026-11-29.", B)]

SimpleDocTemplate(OUT, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                  title="GP36 FEA Review v1").build(E)
print("written", OUT)
