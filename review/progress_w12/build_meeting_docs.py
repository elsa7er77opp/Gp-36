"""Builds MEETING_2026-12-03/00_START_HERE.pdf, 06_Likely_questions.pdf and 04_Control_MATLAB_Simulink/CONTROL_SUMMARY.pdf
(Claude chat, 2026-12-03). Numbers from FEA_Review_v2, CAD v5.3 notes/report and UPLOAD_DRIVE_2026-11-29/4_control_MATLAB/CONTROL_MODEL_REPORT.md."""
import os, sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
M = sys.argv[1]
ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=14, spaceAfter=4)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=11.5, spaceBefore=7, spaceAfter=3)
B = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=12.3)
S = ParagraphStyle("s", parent=B, fontSize=8, leading=10, textColor=colors.HexColor("#444444"))
C = ParagraphStyle("c", parent=B, fontSize=8.2, leading=10.2); CH = ParagraphStyle("ch", parent=C, fontName="Helvetica-Bold")
def tbl(rows, widths):
    rows = [[Paragraph(str(c), CH if i == 0 else C) for c in r] for i, r in enumerate(rows)]
    t = Table(rows, colWidths=[x * mm for x in widths])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde6f0"))])); return t
def build(path, E, title):
    SimpleDocTemplate(path, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=14 * mm, title=title).build(E)
    print("written", path)

# ---------------- 00 START HERE
E = [Paragraph("GP36 supervisor meeting 03/12/2026 - start here", H1),
     Paragraph("Ahmed Elreefy (UH ID 23022692) - Supervisor: Dr. Peter Makeen. Presenting order, the file to open for each item, and the one message to give.", B),
     Paragraph("1. Agenda (about 30 minutes)", H2),
     tbl([["#", "Item", "Open", "Message (one line)", "Min"],
          ["1", "What changed since 29/11", "01_Progress_Review_2026-12-03.pdf, Part A p.1", "CAD v5.3 finished in software; first FEA of the tower and adapter plate done; control model pictures ready.", "3"],
          ["2", "CAD v5.3", "02_CAD_v5_3/CAD_v5_3_Explained.pdf (+ PNGs)", "Same vehicle-independent pod; small fixes: HC-SR04 pitch, tower cap, cover, cable relief. 672.6 g estimated.", "5"],
          ["3", "FEA", "03_FEA/FEA_Review_v2_2026-12-03.pdf (pictures 01-06)", "Tower max 0.584 MPa (FOS 55), plate 1.52 MPa (FOS 21) under assumed 3 g / 5 g / braking; checked by hand calc and mesh refinement. Simulated only.", "8"],
          ["4", "Control model", "04_Control_MATLAB_Simulink (01, 02, 05, 09) + CONTROL_SUMMARY.pdf", "Simulink plant + Stateflow SAFE/WARNING/STOP + PI; proposed speeds 0.45 / 0.25 m/s pass in simulation; motor data assumed.", "5"],
          ["5", "Items from the 29/11 review", "01_Progress_Review, Part B (detection model, label definition, protocols)", "Two training runs not accepted; label audit; a pothole label definition needs a decision.", "5"],
          ["6", "Decisions needed", "this page, section 3", "Ask the questions below and write the answers down.", "4"]],
         [6, 30, 52, 82, 8]),
     Paragraph("2. Status by workstream", H2),
     tbl([["Workstream", "Implemented (software)", "Simulated / calculated", "Tested on hardware", "Next"],
          ["Pod CAD v5.3", "yes (all checks pass)", "masses estimated", "no - nothing printed", "test print after approval"],
          ["FEA tower + plate", "yes", "yes (FOS 55 / 21)", "no", "finer mesh, frequency study, print + load check"],
          ["Guides / bridge FEA", "no", "no", "no", "contact model"],
          ["Wiring v3 / firmware (brake, PI)", "yes, compiles", "host tests pass", "no - not flashed", "flash when parts arrive"],
          ["Control model (MATLAB/Simulink)", "yes", "yes", "no - motors assumed", "system identification on the car"],
          ["Detection model (A1)", "trained", "validation 0.750 / 0.748", "no own test data yet", "label decision, relabel, own data"],
          ["Test protocols A2-A8", "frozen", "-", "not started (no hardware)", "run when sensors/vehicles arrive"]],
         [36, 34, 34, 36, 40]),
     Paragraph("3. Decisions to ask for", H2),
     Paragraph("1) FEA scope enough for now, or guides/bridge (contact) and frequency study before printing?<br/>"
               "2) Approval to test-print tower + cap + adapter plate in PLA (about 305 g) to weigh and check the fit.<br/>"
               "3) HC-SR04 pitch set by a ground-echo test on the car - agreed?<br/>"
               "4) Pothole label definition (exclude patches, cracks, shallow wear - FHWA based)?<br/>"
               "5) Second, independent radio stop (433 MHz relay on the enable loop)?<br/>"
               "6) Vehicle measurements / access this week? Are the frozen test limits (A4 range 0.3-2.5 m) acceptable?", B),
     Paragraph("Honesty rule for the meeting: say 'simulated' or 'calculated' for every number; nothing has been printed, flashed or tested on a vehicle.", S)]
build(os.path.join(M, "00_START_HERE.pdf"), E, "GP36 meeting start here")

# ---------------- 06 Likely questions
Q = [("Is the pod strong enough?", "In simulation yes: tower max 0.584 MPa (FOS 55), adapter plate 1.52 MPa (FOS 21) against 32.4 MPa PLA. Even with half the strength and double the stress the FOS stays about 14 / 5. Not yet checked on a printed part."),
     ("Where do the 3 g / 5 g / braking loads come from?", "They are assumed design factors (bump, severe bump, hard braking). They will be replaced by IMU measurements on the vehicle; the IMU is already on the pod."),
     ("Why PLA? Is it OK in the sun?", "PLA is for the prototype (easy to print). It softens at about 55-60 C, so the vehicle-side parts are PETG and an outdoor version would be PETG/ASA. Heat and creep were not analysed."),
     ("How do you know the FEA is right?", "Hand calculation of the tower joint gives 0.478 MPa nominal vs 0.584 MPa FEA (ratio 1.22, the FEA includes the sharp-corner effect); LC3/LC1 = 5/3 exactly (linear); the tower mass matches the CAD (120.0 g); results repeat exactly when re-run."),
     ("Did you check the mesh?", "Partly: default mesh 0.584 MPa, 4 mm mesh 0.603 MPa (+3.3 %). Finer meshes are next. The peak is at a sharp corner, where the peak can keep rising with refinement (singularity), so the nominal hand-calc stress is the better reference there."),
     ("What does FOS 55 mean?", "The part could carry about 55 times the assumed braking load before the computed stress reaches the PLA strength - in a linear model, ignoring print defects, bolts and fatigue."),
     ("Why is the plate the weakest part?", "The rear 45 mm of the plate overhangs behind the rail ends, and slots/notches there concentrate the stress (max at the hole edges)."),
     ("What was not analysed?", "Guide blocks, bridge, saddles and U-bolts (need a contact model), bolts and threads, vibration/fatigue, frequency, heat and creep."),
     ("Will the ultrasonic sensors see the road?", "If the datasheet 15 deg is the half-angle, a level sensor sees the ground at about 0.56 m on a 100 mm deck; v5.3 adds a 0..+15 deg pitch. The final angle will be set by a ground-echo and low-obstacle test on the car."),
     ("How heavy is it?", "672.6 g estimated for the pod (limit 1 kg), not weighed. With the tube adapter for the steel car the total on the car is about 1.3-1.5 kg (estimate: pod 672.6 g + printed adapter 396-553 g + steel about 221 g + pads)."),
     ("Are the control results real?", "No, simulated: motor, wheel and mass are assumed (TT-class motors). The proposed speeds 0.45 / 0.25 m/s pass in simulation for latency 0.1-1.0 s. System identification on the real car is planned."),
     ("What is the next step?", "With your approval: print tower + cap + plate, weigh them, simple load/fit check; finish the mesh study; decide the pothole label definition; measure the vehicles.")]
E = [Paragraph("GP36 - likely supervisor questions and short answers (03/12/2026)", H1), Spacer(1, 4)]
E += [tbl([["Question", "Short honest answer"]] + [[q, a] for q, a in Q], [55, 125])]
build(os.path.join(M, "06_Likely_questions.pdf"), E, "GP36 likely questions")

# ---------------- CONTROL SUMMARY
E = [Paragraph("GP36 control model - summary (SIMULATED / CALCULATED)", H1),
     Paragraph("MATLAB R2024b, Simulink, Stateflow. Full report: CONTROL_MODEL_REPORT.md (2026-11-26); code matlab/control_v1 (run_all.m). "
               "<b>No vehicle, motor or battery has been measured</b>; nothing here is a pass of A2 or A5.", B),
     Paragraph("Model", H2),
     Paragraph("Plant: battery (with sag) - L298N average model - 4 DC gear motors (TT-class, ASSUMED) - wheels - car mass with friction, rolling "
               "resistance and grade; encoder 20 edges/rev. Discrete PI speed loop (Ts 20 ms) and a Stateflow supervisor SAFE / WARNING / STOP "
               "(thresholds 2.0 m / 0.5 m) with a latency block. One equation set is shared by the analytic model, Simulink and a fast sweep engine.", B),
     Paragraph("Key results", H2),
     tbl([["Item", "Result", "Status"],
          ["Simulink vs analytic check", "steady speed equal to 1e-13; stopping distance within 0.48 mm", "PASS of the written tolerance rule"],
          ["Short brake vs coast from 0.5 m/s", "0.020 m vs 0.041 m braking distance", "calculated"],
          ["PI gains", "Kp 0.0698, Ki 6.976 per m/s; GM 13.4 dB, PM 62.1 deg; overshoot 9 % on the nonlinear plant", "simulated"],
          ["Proposed speeds", "v_safe 0.45 m/s, v_warn 0.25 m/s pass for latency 0.1-1.0 s, all brake modes; gap 0.16-0.47 m", "simulated"],
          ["Link loss (hub stops after 300 ms)", "0.5 m/s -> stopped after 0.39-0.47 s (A5 limit 1 s)", "simulated"],
          ["Reachable speed (small car)", "0.552 m/s at MAX_PWM 200 and 7.4 V", "calculated, motors assumed"],
          ["Most sensitive parameter", "latency for stopping distance; motor constant and battery voltage for speed", "calculated"]], [50, 95, 35]),
     Paragraph("Pictures in this folder", H2),
     Paragraph("01 Simulink plant, 02 full chain with the Stateflow supervisor, 03 Stateflow chart, 04 brake vs coast demo, 05/06 obstacle scenario at "
               "0.3 / 0.8 s latency, 07/08 stopping distance and max speed vs latency, 09/10 PI step and loop margins, 11 sensitivity tornado, 12 system "
               "identification test on simulated data.", B),
     Paragraph("Limitations / to measure", H2),
     Paragraph("Assumed wheel, mass, encoder, wiring and motor constants; constant L298N drop; no tyre slip; no Wi-Fi jitter. The L298N may exceed 2 A per "
               "channel at stall with two motors in parallel - to check on the car. Measure first: end-to-end latency, motor constant and friction, "
               "battery voltage under load, mass, tyre grip.", B)]
build(os.path.join(M, "04_Control_MATLAB_Simulink", "CONTROL_SUMMARY.pdf"), E, "GP36 control summary")
