"""MEETING_2026-12-08/GP36_Tasks_Review_2026-12-08.pdf - answers to the tasks agreed on 3/12/2026 (Claude chat, 2026-12-08).
Sources: cad_v5_3/out/v5_3_report.json, Progress_Review_W8 (seeds), CONTROL_MODEL_REPORT.md, items sheet 29 Oct,
hardware/fea_v1/mesh_convergence.csv + tower_frequency.csv + AUTORUN_STATUS.md (Claude Code autorun 2026-12-07/08)."""
import io, os, tempfile
from PIL import Image
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak, KeepTogether
F = "MEETING_2026-12-08/figs/"; CAD = "UPLOAD_DRIVE_2026-11-29/2_CAD_pod_v5_3/"; FEA = "MEETING_2026-12-08/FEA/"
TMP = tempfile.mkdtemp(); ss = getSampleStyleSheet()
T = ParagraphStyle("t", parent=ss["Title"], fontSize=16, leading=19, spaceAfter=2)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12.5, spaceBefore=4, spaceAfter=3)
H3 = ParagraphStyle("h3", parent=ss["Heading3"], fontSize=10.5, spaceBefore=4, spaceAfter=2)
B = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.3, leading=12)
S = ParagraphStyle("s", parent=B, fontSize=7.8, leading=9.6, textColor=colors.HexColor("#444444"))
C = ParagraphStyle("c", parent=B, fontSize=8, leading=9.8); CH = ParagraphStyle("ch", parent=C, fontName="Helvetica-Bold")
def pic(p, cap, w=170, crop=None):
    im = Image.open(p).convert("RGB")
    if crop: im = im.crop(crop)
    im.thumbnail((1700, 1300)); q = os.path.join(TMP, os.path.basename(p)[:-4] + ".jpg"); im.save(q, quality=86)
    return [KeepTogether([RLImage(q, width=w * mm, height=w * im.size[1] / im.size[0] * mm), Paragraph(cap, S), Spacer(1, 3)])]
def tbl(rows, widths):
    rows = [[Paragraph(str(c), CH if i == 0 else C) for c in r] for i, r in enumerate(rows)]
    t = Table(rows, colWidths=[x * mm for x in widths])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde6f0")), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)])); return t
E = [Paragraph("GP36 - Answers to the tasks of 3 December 2026", T),
     Paragraph("Ahmed Elreefy (UH ID 23022692) - Supervisor: Dr. Peter Makeen - Meeting: Tuesday 8 December 2026. Labels: implemented / simulated / calculated / tested. "
               "Nothing has been tested on hardware yet; the components are being bought now (university parts are late).", S), Spacer(1, 4),
     tbl([["#", "Task agreed on 3/12", "What is in this file", "Status"],
          ["1", "Illustrate the table on page 2 of the previous report (pod / adapter numbers)", "Section 1: mass breakdown, adapter mass per car, dimensions, checks", "done"],
          ["2", "Difference between seed 0 and seed 1", "Section 2: what a seed is, our two-seed results, what it means", "done"],
          ["3", "Start and finalise the test rig", "Section 3: buying list (LiDAR waits for the university unit), print list, assembly order", "started (buying)"],
          ["4", "State the subsystems", "Section 4: block diagram + table of the 8 subsystems", "done"],
          ["5", "How to implement it on a microcontroller - different controllers", "Section 5: firmware structure on the ESP32, on/off vs P vs PI vs PID, microcontroller options", "done (simulated)"],
          ["+", "Continue the simulation", "Section 6: FEA mesh refinement finished + first frequency result", "done (simulated)"]], [8, 62, 82, 28]),
     Paragraph("1. Table on page 2 of the previous report, illustrated", H2),
     Paragraph("The table summarised the pod: mass, height, vehicle adapter, software checks and open points. The figures below show where each number comes from "
               "(CAD v5.3 model, estimated masses at 100 % infill, nothing weighed).", B)]
E += pic(F + "t1_mass_breakdown.png", "Fig. 1 - Pod mass 672.6 g = printed parts 457.5 g + bought items 215.1 g (estimate). The adapter plate and the tower are 63 % of the printed mass.", w=150)
E += pic(F + "t1_adapter_mass.png", "Fig. 2 - The vehicle adapter changes the total on the car: about 0.8 kg on the small car, 1.3-1.5 kg on the steel car (estimate).", w=160)
E += pic(CAD + "side_dims_v5_3.png", "Fig. 3 - Height: 203 mm overall from a flat deck, camera pivot 175 mm above the deck (from the model).", w=90)
E += [tbl([["Row of the table", "Value", "How it was obtained", "Status"],
           ["Pod mass", "672.6 g (694.7 g with hood + cover), CoM (-0.9, -1.4, 40.5) mm", "CAD volumes x PLA 1.24 g/cm3 + datasheet masses of bought items", "estimated, limit 1 kg"],
           ["Height", "203 mm overall; camera pivot 175 mm above the deck", "measured in the CAD model", "from the model"],
           ["Vehicle adapter", "flat deck 142.3 g; tube set 395.6-552.8 g printed + steel 220.6 g + pads 11.4 g", "CAD volumes (PETG) + catalogue masses", "estimated"],
           ["Software checks", "no interference (pod + 17 vehicle cases), fits the print bed, no part in the sensor fields of view, walls >= 3 mm", "automatic checks in the CAD script (v5_3_report.json, all_checks_pass)", "passed in software"],
           ["Open", "HC-SR04 ground echo vs low obstacles; sizes from datasheets; total on the steel car", "test on the car; measure parts on arrival", "open"]], [26, 58, 62, 34]),
      Paragraph("2. Seed 0 and seed 1", H2),
      Paragraph("A <b>seed</b> is the number that starts the random generator used in training: the order of the images in each batch, the random augmentations "
                "(flips, crops, colour changes) and the starting weights of the new detection layers. With the same data and the same settings, a different seed "
                "gives a slightly different model. 'seed 0' and 'seed 1' are two such trainings; 's0' in a model name (e.g. card_C_11n_tgt_s0) means seed 0.", B)]
E += pic(F + "t2_seeds.png", "Fig. 4 - Week 8 comparison: each model trained twice, only the seed changed. mAP50 moved by 1.8-2.8 points (speed bumps 3.5-5.6, potholes about 1 point).", w=135)
E += [Paragraph("<b>Why it matters:</b> with seed 0 alone YOLO11n looked 3.4 points better than YOLOv8n; with seed 1 the order changed. A difference smaller than the "
                "seed-to-seed spread is not a real difference, so every comparison uses at least two seeds (or the mean of them), and accept rules are written before training.", B),
      Paragraph("3. Test rig (the pod): started", H2),
      Paragraph("Decision of 3/12: buy the components now (university parts are late) and start assembling; the TF-Luna LiDAR is <b>not bought</b> (2,250 EGP) - "
                "we wait for the university unit. It stays in the design: its bracket is printed and its cable and connector are wired now, so it only has to be plugged in.", B),
      tbl([["Buying list (29 Oct prices, some estimated)", "EGP"],
           ["All items of the sheet", "5,362"], ["Without the TF-Luna", "3,112"], ["Without the TF-Luna and the 3 spares", "2,507"],
           ["Added by CAD v5.x (to price): GX20 12-pin connector pair, rocker switch, T2A fuse + holder, 8.4 V charge jack, M3 heat-set inserts, M3/M6 screws and nuts, PLA + PETG filament", "to price"]], [140, 40]),
      Spacer(1, 4),
      tbl([["Print list (CAD v5.3, PLA, 100 % estimate)", "Mass"],
           ["Adapter plate 200 x 120 x 4 with rails", "169.3 g"], ["Tower", "120.0 g"], ["Power panel", "36.6 g"], ["HC-SR04 bases + carriers (x2)", "29.0 g"],
           ["Perfboard frame / battery tray / battery door", "22.8 / 21.4 / 9.4 g"], ["Tower cap / TF-Luna bracket / camera bracket / IMU plates (x2)", "16.1 / 15.3 / 12.2 / 5.4 g"],
           ["Vehicle side (PETG): 2 Type A guides for the small car", "142.3 g"]], [140, 40]),
      Paragraph("Assembly order (each step checked before the next)", H3),
      Paragraph("1) Power: battery holder + BMS + fuse + switch + LM2596 set to 5.0 V, measured with a multimeter before anything is connected. "
                "2) ESP32 DevKit on the perfboard, 5 V and GND rails, screw terminals. 3) Sensors one by one with a test sketch each: OLED, MPU6050 x2 (I2C 0x68 / 0x69), "
                "HC-SR04 x2 (echo through a resistor divider to 3.3 V). 4) ESP32-CAM stream to the laptop. 5) TF-Luna: 4-wire cable (5 V, GND, TX, RX) to a labelled "
                "UART header on the perfboard; tested when the unit arrives. 6) Print the parts, fit the electronics, close the pod, then the vehicle connector. "
                "Flashing and powering motors only after the bench checks.", B),
      Paragraph("4. Subsystems", H2)]
E += pic(F + "t4_subsystems.png", "Fig. 5 - The 8 subsystems and their interfaces.", w=150)
E += [tbl([["Subsystem", "Components", "Function", "Interface", "Status"],
           ["1 Sensing", "ESP32-CAM, TF-Luna, 2 x HC-SR04, 2 x MPU6050", "see the road and obstacles, measure range and vibration", "Wi-Fi stream, UART, GPIO, I2C", "parts being bought; LiDAR from the university"],
           ["2 Processing (pod)", "ESP32 DevKit hub", "read sensors, safety FSM, speed PI, watchdog", "GPIO / UART / I2C / Wi-Fi", "firmware written, host-tested"],
           ["3 Laptop", "YOLO11 model, operator screen", "detect potholes and speed bumps, show state, STOP button", "Wi-Fi", "model trained (validation 0.750 / 0.748)"],
           ["4 Communication", "Wi-Fi", "camera stream, commands, telemetry", "UDP/HTTP", "latency measured in software only"],
           ["5 Actuation", "L298N + 4 DC motors + encoders (on the vehicle)", "drive and brake the car", "PWM / DIR via the GX20 connector", "simulated (MATLAB)"],
           ["6 Safety", "screen STOP, link-loss stop, enable loop", "stop the car on command, on link loss or on unplugging", "Wi-Fi + hard-wired loop", "simulated / host tests"],
           ["7 Power", "2S 18650, BMS, fuse, switch, LM2596", "power the pod independently of the vehicle", "7.4 V and 5 V rails", "parts being bought"],
           ["8 Mechanical", "pod parts, rails, guides, tube bridge", "carry and protect everything; fit both cars", "dovetail rails", "CAD + FEA done, printing next"]], [22, 38, 50, 32, 38])]
E += [Paragraph("5. Implementation on the microcontroller and different controllers", H2),
      Paragraph("<b>Firmware structure on the ESP32 DevKit</b> (written and host-tested, not flashed): a 20 ms timer (50 Hz) runs the speed controller; an "
                "interrupt counts the wheel-encoder edges and measures the time between edges (speed estimate); every loop reads the range sensors, runs the "
                "SAFE / WARNING / STOP state machine (2.0 m / 0.5 m) and sets the speed target (0.45 / 0.25 / 0 m/s); a watchdog stops the car if no command "
                "arrives for 300 ms; STOP uses the L298N short brake. The laptop only sends targets and STOP over Wi-Fi; the fast loops stay on the microcontroller.", B),
      Paragraph("<b>Different controllers for the speed loop</b> - compared on a simplified first-order speed model (calculated in Python; gain 0.70 m/s per duty and "
                "time constant 0.042 s from the MATLAB plant report; target 0.30 m/s; speed-estimate noise 4 mm/s assumed). The full nonlinear MATLAB/Simulink model "
                "was used for the final PI design.", B)]
E += pic(F + "t5_controllers.png", "Fig. 6 - Step to 0.30 m/s. On/off oscillates; P leaves a large steady error; PI reaches the target; PID adds nothing here but moves the PWM more.", w=150)
E += [tbl([["Controller", "Result in Fig. 6 (1.5-2 s)", "On the ESP32", "Verdict for this car"],
           ["On/off (bang-bang)", "mean 0.276 m/s, ripple 38 mm/s, PWM switches 0 / 0.78", "one comparison - simplest", "too jerky; stresses the gearbox and the L298N"],
           ["P (Kp 2.0)", "mean 0.176 m/s: 41 % below target", "one multiply", "steady error, grows on slopes / low battery"],
           ["PI (Kp 0.0698, Ki 6.976)", "mean 0.300 m/s, ripple 0.3 mm/s", "+ one sum and anti-windup (clamp)", "<b>chosen</b>: no steady error, simple, margins GM 13.4 dB / PM 62 deg (MATLAB)"],
           ["PID (+ Kd 0.02)", "mean 0.300 m/s, PWM noise 8x PI", "+ a difference of noisy encoder speed", "not needed: the D term amplifies the 20-slot encoder noise"]], [30, 52, 44, 54]),
      Paragraph("Microcontroller options considered", H3),
      tbl([["Board", "CPU / RAM", "Wi-Fi", "Fit for this pod"],
           ["ESP32 DevKit (chosen)", "dual-core 240 MHz, 520 KB SRAM", "yes", "enough for 50 Hz PI + FSM + sensors + Wi-Fi in one chip"],
           ["Arduino Uno / Nano", "ATmega328P 16 MHz, 2 KB SRAM", "no", "PI fits, but needs a second board for Wi-Fi"],
           ["STM32F103 (Blue Pill)", "Cortex-M3 72 MHz, 20 KB SRAM", "no", "good timers for encoders; needs a Wi-Fi module"],
           ["Raspberry Pi Pico W", "dual Cortex-M0+ 133 MHz, 264 KB SRAM", "yes", "possible alternative; less Arduino-library support for our sensors"]], [36, 50, 14, 80]),
      PageBreak(),
      Paragraph("6. Simulation continued: FEA mesh refinement and first frequency (SIMULATED)", H2),
      Paragraph("SolidWorks 2025 Simulation, same material, fixtures and loads as before; run on 7-8/12 (logs: hardware/fea_v1/AUTORUN_STATUS.md, mesh_convergence.csv). "
                "Full report: FEA_Review_v3_2026-12-08.pdf.", B),
      tbl([["Part / case", "Mesh (max element)", "Nodes", "Max von Mises (MPa)", "FOS", "Max displ. (mm)"],
           ["Tower + cap, LC2 braking", "default (9.2 mm)", "29 159", "0.584", "55", "0.075"],
           ["", "4 mm", "46 413", "0.603", "54", "0.079"], ["", "2 mm", "182 255", "0.730", "44", "0.081"], ["", "1.5 mm", "372 230", "0.792", "41", "0.081"],
           ["Plate, LC3 5 g", "default (10.3 mm)", "34 185", "1.523", "21", "0.112"], ["", "4 mm", "55 205", "1.532", "21", "0.114"], ["", "2 mm", "249 142", "1.572", "21", "0.116"]],
          [40, 30, 22, 32, 18, 28]),
      Paragraph("<b>Reading:</b> the plate result converges (+3.3 % from default to 2 mm). The tower displacement converges (+0.5 % from 2 to 1.5 mm), but the tower peak "
                "keeps rising because it sits on a sharp re-entrant corner (gusset to foot, no fillet): a stress singularity in a linear model. The nominal stress there is "
                "the hand calculation, 0.478 MPa; even the 1.5 mm peak gives FOS 41. Action: add a small fillet at that corner in the CAD.", B)]
for p, c in ((FEA + "mesh_convergence_v3.png", "Fig. 7 - Peak stress and displacement vs nodes (from FEA_Review_v3)."),):
    if os.path.exists(p): E += pic(p, c, w=140)
E += [Paragraph("<b>First frequency (bare tower, no cap / sensor masses):</b> modes 105.0, 159.3, 256.1, 448.2 and 541.3 Hz (study TOWER_freq). With the masses the "
                "real values will be lower; the next step is the frequency study with the sensor and cap masses, to compare with the vehicle vibration from the IMUs.", B)]
doc = io.BytesIO()
SimpleDocTemplate(doc, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=12 * mm, bottomMargin=13 * mm, title="GP36 tasks 2026-12-08").build(E)
w = PdfWriter()
for p in PdfReader(doc).pages: w.add_page(p)
n = len(w.pages)
for i, pg in enumerate(w.pages):
    W_, H_ = float(pg.mediabox.width), float(pg.mediabox.height)
    b = io.BytesIO(); c = canvas.Canvas(b, pagesize=(W_, H_)); c.setFont("Helvetica", 7.5); c.setFillColor(colors.HexColor("#555555"))
    c.drawCentredString(W_ / 2, 6 * mm, f"GP36 - tasks of 3/12, meeting 08/12/2026 - Ahmed Elreefy - page {i + 1} / {n}"); c.save()
    pg.merge_page(PdfReader(io.BytesIO(b.getvalue())).pages[0])
out = "MEETING_2026-12-08/GP36_Tasks_Review_2026-12-08.pdf"
with open(out, "wb") as fh: w.write(fh)
print(out, n, "pages")
