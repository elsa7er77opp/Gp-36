"""Short printable week review (about 10 pages): MEETING_2026-12-03/GP36_Week_Review_2026-12-03_SHORT.pdf (Claude chat, 2026-12-03).
Condensed from: 1_Progress_Review_2026-12-03.pdf (Part A + Part B 29/11), CAD_v5_3_Explained.pdf, FEA_Review_v2_2026-12-03.pdf,
CONTROL_SUMMARY.pdf, 06_Likely_questions.pdf. Same numbers, fewer words; pictures two per row."""
import io, os, tempfile
from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak, KeepTogether
U = "UPLOAD_DRIVE_2026-11-29"; SCR = "hardware/fea_v1/screens"; CAD = f"{U}/2_CAD_pod_v5_3"; CTL = f"{U}/4_control_MATLAB/screens"
TMP = tempfile.mkdtemp(); ss = getSampleStyleSheet()
T = ParagraphStyle("t", parent=ss["Title"], fontSize=17, leading=20, spaceAfter=2)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12, spaceBefore=6, spaceAfter=3)
B = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.3, leading=12)
S = ParagraphStyle("s", parent=B, fontSize=7.8, leading=9.6, textColor=colors.HexColor("#444444"))
C = ParagraphStyle("c", parent=B, fontSize=8, leading=9.8); CH = ParagraphStyle("ch", parent=C, fontName="Helvetica-Bold")
CROP = (0, 205, 2240, 1480)
def jpg(path, crop=None):
    im = Image.open(path).convert("RGB")
    if crop: im = im.crop(crop)
    im.thumbnail((1500, 1100)); q = os.path.join(TMP, os.path.basename(path)[:-4] + ".jpg"); im.save(q, quality=85); return q, im.size
def one(path, cap, w=120, crop=None):
    q, (a, b) = jpg(path, crop); return [KeepTogether([RLImage(q, width=w * mm, height=w * b / a * mm), Paragraph(cap, S), Spacer(1, 3)])]
def two(p1, c1, p2, c2, crop1=None, crop2=None, w=88):
    cells = []
    for p, c, cr in ((p1, c1, crop1), (p2, c2, crop2)):
        q, (a, b) = jpg(p, cr); h = min(w * b / a, 70); ww = h * a / b
        cells.append([RLImage(q, width=ww * mm, height=h * mm), Paragraph(c, S)])
    t = Table([[cells[0], cells[1]]], colWidths=[90 * mm, 90 * mm]); t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")])); return [t, Spacer(1, 3)]
def tbl(rows, widths):
    rows = [[Paragraph(str(c), CH if i == 0 else C) for c in r] for i, r in enumerate(rows)]
    t = Table(rows, colWidths=[x * mm for x in widths])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde6f0")), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)])); return t
E = []
# ---- page 1: cover, summary, agenda
E += [Paragraph("GP36 - Week Review (23 November - 3 December 2026)", T),
      Paragraph("AI-Powered Multi-Modal Perception System for Autonomous Micro-Mobility Environmental Awareness - Ahmed Elreefy (UH ID 23022692) - "
                "Supervisor: Dr. Peter Makeen - Meeting 03/12/2026", S),
      Paragraph("Labels: <b>implemented</b> (software exists), <b>simulated / calculated</b> (model results), <b>tested</b> (hardware). Vehicles and most "
                "components are not delivered: nothing here is a hardware result, nothing is printed, flashed or tested on a vehicle, and no acceptance criterion "
                "(A1-A9) is claimed as passed.", S),
      Paragraph("1. Summary", H2),
      Paragraph("&bull; <b>Pod CAD v5.3</b> (vehicle-independent pod on dovetail rails, own battery): final small fixes done in software - HC-SR04 pitch, tower cap, "
                "cover, cable relief. 672.6 g estimated (limit 1 kg).<br/>"
                "&bull; <b>FEA</b> (SolidWorks 2025, simulated): tower 0.584 MPa (FOS 55), adapter plate 1.52 MPa (FOS 21) under assumed 3 g / 5 g / braking loads; "
                "checked by hand calculation and a mesh-refinement step.<br/>"
                "&bull; <b>Electrical / firmware</b>: wiring v3 (self-powered pod, 12-pin vehicle connector, enable loop); active brake on STOP + wheel-speed PI; "
                "host / simulation tests pass, not flashed.<br/>"
                "&bull; <b>Control</b> (MATLAB / Simulink / Stateflow, simulated): stopping distance vs latency, PI, proposed speeds 0.45 / 0.25 m/s.<br/>"
                "&bull; <b>Detection model</b>: two runs with extra public data not accepted by their pre-written rules; label audit shows part of the pothole "
                "error is in the labels -> label definition needs a decision.<br/>"
                "&bull; <b>Test protocols A2-A8</b> frozen before any hardware test.", B),
      Paragraph("2. Status", H2),
      tbl([["Workstream", "Implemented", "Simulated / calculated", "Tested on hardware"],
           ["Pod CAD v5.3", "yes, all software checks pass", "masses estimated", "no - nothing printed"],
           ["FEA tower + plate", "yes", "FOS 55 / 21", "no"],
           ["Wiring v3 / firmware", "yes, compiles", "host tests pass", "no - not flashed"],
           ["Control model", "yes", "yes (motors assumed)", "no"],
           ["Detection model (A1)", "trained", "validation AP50 0.750 / 0.748", "no own test data yet"],
           ["Protocols A2-A8", "frozen", "-", "not started"]], [40, 45, 50, 45]),
      Paragraph("3. Decisions needed today", H2),
      Paragraph("(1) FEA scope enough, or guides/bridge (contact) and a frequency study before printing? (2) Approval to test-print tower + cap + plate in PLA "
                "(about 305 g) to weigh and check the fit. (3) HC-SR04 pitch set by a ground-echo test on the car? (4) Pothole label definition (exclude patches, "
                "cracks, shallow wear - FHWA based)? (5) Independent radio stop (433 MHz relay on the enable loop)? (6) Vehicle measurements this week; frozen test "
                "limits (A4 0.3-2.5 m) acceptable?", B),
      PageBreak()]
# ---- CAD
E += [Paragraph("4. Pod CAD v5.3", H2),
      Paragraph("One sensor pod for both cars: it slides on two dovetail rails (60 mm apart) into two guide blocks fixed to the vehicle and is locked by one M3 screw. "
                "Flat deck: guides bolted with M6. Steel tubes: PETG bridge + V-saddles + square M6 U-bolts, any tube D20-35 mm at 60-139 mm spacing, along or across. "
                "v5.3 adds: HC-SR04 pitch 0..+15 deg (F1), tower cap + lens hood (F2), optional vented cover (F3), cable lugs + strain relief (F4).", B)]
E += two(f"{CAD}/labelled_v5_3_front.png", "Pod v5.3 front-left (software render).", f"{CAD}/labelled_v5_3_rear.png", "Rear: power panel, battery door, cap, cable lugs.")
E += two(f"{CAD}/exploded_v5_3_b_tubes_0deg.png", "Mounting on steel tubes: bridge, saddles, U-bolts.", f"{U}/2_CAD_pod_v5_2/rail_explained.png", "How the dovetail rail locks into the guide (unchanged).")
E += [tbl([["Item", "Value", "Status"],
           ["Pod mass (known items, 100 % PLA)", "672.6 g (694.7 g with hood + cover); CoM (-0.9, -1.4, 40.5) mm", "estimated, limit 1 kg"],
           ["Height from a flat deck / tower", "203 mm overall; camera pivot 175 mm above the deck", "from the model"],
           ["Vehicle adapter", "flat deck guides 142.3 g; tube set 396-553 g printed + steel about 221 g", "estimated"],
           ["Software checks", "no interference (pod + 17 vehicle cases), fits print bed, no part in sensor fields of view, walls >= 3 mm", "passed in software"],
           ["Open", "HC-SR04 ground echo vs low obstacles; sizes from datasheets; total on steel car about 1.3-1.5 kg", "test on the car / measure"]], [45, 95, 40]),
      PageBreak()]
# ---- FEA
E += [Paragraph("5. FEA - tower and adapter plate (SIMULATED)", H2),
      Paragraph("SolidWorks Premium 2025 Simulation, linear static, all steps by VBA macros with logs. PLA E 2150 MPa, strength 32.4 MPa (weak layer direction, "
                "whole part), nu 0.36 assumed. Load cases (ASSUMED factors): LC1 bump 3 g down, LC2 braking 1 g forward + 1 g down, LC3 severe 5 g down. "
                "Tower: foot fixed; camera, TF-Luna and tower cap (16.1 g) as loads at their holes. Plate: rail bottoms + front ends fixed; rest of the pod "
                "(503 g) as a remote load at its centre of mass.", B)]
E += two(f"{SCR}/BC_tower_01_iso.png", "Tower boundary conditions (LC2): fixed foot (green), sensor forces, gravity, cap remote load.",
         f"{SCR}/BC_plate_01_iso.png", "Plate boundary conditions (LC3): rest of pod as remote load (purple lines), rails fixed.", CROP, CROP)
E += [tbl([["Part / case", "Max von Mises (MPa)", "FOS (32.4 MPa)", "Max displ. (mm)", "Note"],
           ["Tower + cap, LC1 3 g", "0.253", "128", "0.033", ""],
           ["Tower + cap, LC2 braking", "<b>0.584</b>", "<b>55</b>", "0.075", "governing; +17.6 % vs without cap (0.497)"],
           ["Tower + cap, LC3 5 g", "0.421", "77", "0.055", "LC3/LC1 = 5/3 (linear check)"],
           ["Plate, LC1 3 g", "0.914", "35", "0.067", ""],
           ["Plate, LC3 5 g", "<b>1.523</b>", "<b>21</b>", "0.112", "governing; max at slots behind the rail ends"]], [42, 30, 26, 26, 56])]
E += two(f"{SCR}/CAPv2_LC2_braking_1g_fwd_plus_1g_down_02_stress_vonMises.png", "Tower with cap, LC2: von Mises, max 0.584 MPa at the gusset/foot corner.",
         f"{SCR}/PL_LC3_severe_5g_down_02_stress_vonMises.png", "Plate, LC3: von Mises, max 1.52 MPa at the slots near the rail ends.", CROP, CROP)
E += [Paragraph("<b>Checks.</b> Hand calculation of the tower joint (beam theory, with cap): 0.247 / 0.478 / 0.411 MPa vs FEA 0.253 / 0.584 / 0.421 "
                "(FEA higher in LC2 because of the sharp-corner effect). Plate overhang hand check 0.30-0.65 MPa nominal x hole effect ~ 0.91 MPa FEA (LC1). "
                "Mesh: tower default (29 159 nodes) 0.584 MPa -> 4 mm (46 413 nodes) 0.603 MPa (+3.3 %); finer meshes next. Results repeat exactly when re-run. "
                "<b>Not covered:</b> guides / bridge / U-bolts (contact), bolts, printed-part strength, heat (PLA ~55-60 C), creep, fatigue, frequency. "
                "Even with half the strength and double the stress: FOS about 14 (tower) and 5 (plate).", B),
      PageBreak()]
# ---- Control + electrical
E += [Paragraph("6. Control model (MATLAB R2024b / Simulink / Stateflow, SIMULATED)", H2),
      Paragraph("Plant: battery - L298N - 4 DC gear motors (TT-class, ASSUMED) - wheels - car mass; discrete PI (Ts 20 ms); Stateflow supervisor SAFE / WARNING / STOP "
                "(2.0 m / 0.5 m) with latency. Simulink and the analytic model agree (steady speed to 1e-13, stopping distance within 0.48 mm).", B)]
E += one(f"{CTL}/02_stateflow_top.png", "Full chain: range -> Stateflow supervisor -> latency -> hub -> plant.", w=175)
E += two(f"{CTL}/05_demo_obstacle_latency_0p3.png", "Obstacle 3 m ahead, latency 0.3 s: SAFE -> WARNING -> STOP, stops about 0.40 m before it.",
         f"{CTL}/09_p4_pi_step_disturbance.png", "PI speed loop (Kp 0.070, Ki 6.976) with a disturbance at 2 s.")
E += [tbl([["Result", "Value"],
           ["Proposed speeds (small car)", "v_safe 0.45 m/s, v_warn 0.25 m/s: pass for latency 0.1-1.0 s, gap 0.16-0.47 m"],
           ["Braking from 0.5 m/s", "short brake 0.020 m, coast 0.041 m (latency dominates: 0.150 m at 0.3 s)"],
           ["Link loss (hub stops after 300 ms)", "0.5 m/s -> stopped after 0.39-0.47 s (A5 limit 1 s)"],
           ["Measure first on the car", "end-to-end latency, motor constant / friction, battery voltage under load, mass, tyre grip"]], [55, 125]),
      Paragraph("7. Electrical and firmware (implemented, host tests only)", H2),
      Paragraph("Pod power: 2S 18650 + BMS, fuse, switch, charge socket; the L298N stays on the vehicle; one 12-pin keyed connector. Emergency stop: latched screen STOP, "
                "automatic STOP on link loss (300 ms), hard-wired enable loop (screen-STOP 10/10 in simulation, worst 63.8 ms). STOP is an active short brake; "
                "braking current with assumed motors 1.26-1.74 A (L298 limit 2 A). ESP32 compile OK; not flashed.", B),
      PageBreak()]
# ---- Detection, IMU, protocols, plan
E += [Paragraph("8. Detection model (A1 still open)", H2),
      Paragraph("Two runs, each adding public data, with accept rules written before training (place-held-out validation only; test set not used):", B),
      tbl([["Run", "Pothole AP50", "Speed bump AP50", "Accept rule", "Result"],
           ["Baseline card_C_11n_tgt_s0", "0.750", "0.726", "-", "kept"],
           ["T1 + Speed Bump v15 (495 images)", "0.737", "0.714", "bump >= 0.746 and pothole >= 0.740", "not accepted"],
           ["T2 + HRP4K potholes + 1,521 clean-road images", "0.745", "0.748", "pothole >= 0.770 and bump >= 0.716", "not accepted"]], [55, 22, 25, 50, 28]),
      Paragraph("Label audit (50 images, 66 false-positive crops): 23 real potholes without a label, 18 borderline, 8 patches, 8 cracks, 7 manholes/grates, 2 box "
                "offsets - part of the error is in the labels. A written label definition (FHWA LTPP based) is ready; an automatic relabel stopped at 87.2 % / 80.7 % "
                "self-agreement (< 90 %), so a human review page (1,144 items) is prepared.", B),
      Paragraph("9. IMU surface classification and test protocols", H2),
      Paragraph("Public PVS data (3 cars, leave-one-vehicle-out): bump vs no-bump accuracy 0.781 (balanced 0.747) - pipeline check only, not A6 evidence. "
                "Protocols A2-A8 frozen before testing (e.g. A2: LED event -> logged decision, >= 300 events x 3 light conditions, p95 <= 300 ms).", B),
      Paragraph("10. Plan for the next two weeks", H2),
      Paragraph("&bull; Finish the mesh check (2 mm, 1.5 mm, plate) and a frequency study.<br/>&bull; With approval: test print of tower + cap + plate, weigh, "
                "load / fit check vs FEA.<br/>&bull; CATIA screenshots of v5.3; measure the vehicles and set guides / camera tilt.<br/>"
                "&bull; Human review of the borderline pothole items, then re-evaluate the models on corrected validation labels.", B)]
doc = io.BytesIO()
SimpleDocTemplate(doc, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=12 * mm, bottomMargin=13 * mm, title="GP36 Week Review short").build(E)
w = PdfWriter()
for f in (doc, "MEETING_2026-12-03/06_Likely_questions.pdf"):
    for p in PdfReader(f).pages: w.add_page(p)
n = len(w.pages)
for i, pg in enumerate(w.pages):
    W_, H_ = float(pg.mediabox.width), float(pg.mediabox.height)
    buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=(W_, H_)); c.setFont("Helvetica", 7.5); c.setFillColor(colors.HexColor("#555555"))
    c.drawCentredString(W_ / 2, 6 * mm, f"GP36 Week Review - 03/12/2026 - Ahmed Elreefy - page {i + 1} / {n}"); c.save()
    pg.merge_page(PdfReader(io.BytesIO(buf.getvalue())).pages[0])
out = "MEETING_2026-12-03/GP36_Week_Review_2026-12-03_SHORT.pdf"
with open(out, "wb") as fh: w.write(fh)
print(out, n, "pages")
