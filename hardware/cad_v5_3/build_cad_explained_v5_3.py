"""Builds UPLOAD_DRIVE_2026-11-29/2_CAD_pod_v5_3/CAD_v5_3_Explained.pdf (2026-12-03, Claude chat).
Text updated from CAD_v5_2_Explained.pdf + POD_V5_3_NOTES.md + out/v5_3_report.json; FEA numbers from hardware/fea_v1/FEA_Review_v2.
Pictures: v5.3 renders in 2_CAD_pod_v5_3 (CadQuery/matplotlib); mounting explanation pictures from 2_CAD_pod_v5_2 (mounting unchanged).
CATIA v5.3 screenshots were not made (macro capture_cad_views_v5_3.CATScript not run yet)."""
import os, sys, tempfile
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak, KeepTogether
ROOT = sys.argv[1]; OUT = sys.argv[2]
D3 = os.path.join(ROOT, "UPLOAD_DRIVE_2026-11-29", "2_CAD_pod_v5_3"); D2 = os.path.join(ROOT, "UPLOAD_DRIVE_2026-11-29", "2_CAD_pod_v5_2")
TMP = tempfile.mkdtemp(); ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, spaceAfter=6)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12, spaceBefore=8, spaceAfter=4)
B = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=12.5)
S = ParagraphStyle("s", parent=B, fontSize=8, leading=10, textColor=colors.HexColor("#444444"))
C = ParagraphStyle("c", parent=B, fontSize=7.8, leading=9.5); CH = ParagraphStyle("ch", parent=C, fontName="Helvetica-Bold")
def pic(folder, name, cap, w=170):
    p = os.path.join(folder, name)
    if not os.path.exists(p): return [Paragraph(f"<i>[missing: {name}]</i>", S)]
    im = Image.open(p).convert("RGB"); im.thumbnail((1800, 1400)); q = os.path.join(TMP, name[:-4] + ".jpg"); im.save(q, quality=88)
    h = w * im.size[1] / im.size[0]
    return [KeepTogether([RLImage(q, width=w * mm, height=h * mm), Paragraph(cap, S), Spacer(1, 4)])]
def tbl(rows, widths):
    rows = [[Paragraph(str(c), CH if i == 0 else C) for c in r] for i, r in enumerate(rows)]
    t = Table(rows, colWidths=[x * mm for x in widths])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dde6f0"))])); return t
E = []
E += [Paragraph("GP36 Perception Pod - CAD v5.3 explained", H1),
      Paragraph("Part-by-part description of the pod and its vehicle mounting, for the supervisor meeting (03/12/2026). Ahmed Elreefy, "
                "UH ID 23022692. Model: hardware/cad_v5_3 (CadQuery, builds on v5.2). <b>Preliminary:</b> software-verified only; component "
                "envelopes from datasheets/web or ASSUMED; nothing printed or measured. FEA of the tower and adapter plate: see FEA_Review_v2.", B),
      Paragraph("1. What the pod is", H2),
      Paragraph("One self-contained sensor unit on top of a small vehicle: camera, distance sensors, IMUs, the ESP32 hub and its own battery. "
                "It slides on two dovetail rails into a pair of guide blocks; only the guide blocks (or a bridge with tube clamps) change from one "
                "vehicle to another, so the same pod fits the large lab car and the small car. Axes: X forward, Y left, Z up; origin at the centre "
                "of the plate bottom.", B),
      Paragraph("What changed from v5.2 to v5.3 (small final fixes from the 28/11 review): F1 HC-SR04 brackets can now pitch up 0..+15 deg; "
                "F2 tower cap and optional lens hood; F3 optional vented electronics cover; F4 cable-tie lugs and a strain-relief shelf under the "
                "vehicle connector; F6 clearer labelled views.", B)]
E += pic(D3, "labelled_v5_3_front.png", "Fig. 1 - Pod v5.3 front-left, labelled (software render).", w=150)
E += [Paragraph("2. Main numbers", H2),
      tbl([["Item", "Value", "Note"],
           ["Base plate", "200 x 120 x 4 mm", "deck envelope 20 x 12 cm (R11)"],
           ["Tower", "175 mm above the plate top; camera pivot 175 mm above a flat deck", "with cap: top at z 188 mm"],
           ["Overall height", "203 mm from a flat deck (v5.2: 197)", "limit 260 mm (ICD I1)"],
           ["Footprint incl. HC-SR04 brackets", "x -115.0..115.5, y +-78.1 mm", "brackets overhang the plate (as in v5.2)"],
           ["Rail spacing", "60 mm (rails at Y = +-30), dovetail, 0.3 mm clearance per flank", ""],
           ["Pod mass (known items, 100 % PLA)", "672.6 g standard; 694.7 g with hood + cover", "estimated, not weighed; limit 1 kg (R11); v5.2: 649.7 g"],
           ["Pod centre of mass", "(-0.94, -1.36, 40.49) mm", "battery low"],
           ["Vehicle adapter", "flat deck: 2 guides 142.3 g; tubes: bridge + guides + saddles 552.8 g (100 % PETG; ~396 g at 40 %) + steel ~221 g", "unchanged from v5.2"],
           ["Materials", "PLA prototype for the pod; PETG for vehicle-side parts", "PETG/ASA for outdoor sun"]], [40, 80, 60])]
E += [PageBreak(), Paragraph("3. The parts of the pod", H2),
      tbl([["#", "Part (mass, 100 % PLA)", "What it does", "Key design points"],
           ["1", "Adapter plate (169.3 g)", "Carries everything; two dovetail rails underneath slide into the guides", "slots instead of holes to absorb size errors; cable pass-throughs; 4 cable-tie lugs (F4)"],
           ["2", "Tower (120.0 g)", "Holds the camera and the TF-Luna high and in front", "channel 175 mm with two side flanges, gussets to the foot; 6 cable-tie lugs on the back; 2 new M3 holes for the cap"],
           ["3", "Tower cap (16.1 g, F2)", "Closes the tower top against dust and sun; short visor over the camera", "roof z 186-188, out to x 106; side ledges rest on the flange tops; 2 x M3 x 12 + nuts through the back wall"],
           ["4", "Lens hood (0.5 g, optional)", "Shades the camera lens", "half-ring, 33 deg opening; double-sided tape on the cradle"],
           ["5", "Camera bracket (12.2 g)", "Sets the ESP32-CAM pitch", "pivot + lock bolt in an arc, -35 to +5 deg in 3 deg steps; set per vehicle"],
           ["6", "TF-Luna bracket (15.3 g)", "Holds the single-point LiDAR", "pivot at 112 mm, -20 to +10 deg"],
           ["7", "HC-SR04 brackets L/R (base 8.4 g + carrier 6.1 g each, F1)", "Ultrasonic sensors at the front corners", "yaw 0-30 deg (15 default) and now pitch 0..+15 deg (+9 default) in 3 deg steps, M3 heat-set inserts"],
           ["8", "IMU plates L/R (2.7 g each)", "Two MPU6050 for road-surface classification", "on 6 mm spacers near the front, left and right"],
           ["9", "Perfboard frame (22.8 g)", "ESP32 DevKit hub, terminals, capacitors", "4 posts on a floor, through-bolted; LM2596 5 V regulator on bosses"],
           ["10", "Battery tray (21.4 g) + door (9.4 g)", "2S 18650 holder (7.4 V) + BMS", "slides out through the rear door (1 x M3 + pin); placed low"],
           ["11", "Rear power panel (36.6 g)", "User controls and the vehicle connection", "rocker switch, fuse T2A, 8.4 V charge jack, GX20 12-pin vehicle connector; strain-relief shelf under the GX20 (F4)"],
           ["12", "Electronics cover (21.6 g, optional, F3)", "Protects the perfboard", "vented roof and side, snap hooks; clear of OLED, panel and battery door"]],
          [8, 40, 52, 80])]
E += pic(D3, "labelled_v5_3_rear.png", "Fig. 2 - Rear view, labelled: power panel, battery door, cap, cable lugs.", w=120)
E += pic(D3, "labelled_v5_3_battery_tray_out.png", "Fig. 3 - Battery tray pulled out through the rear door (perfboard hidden).", w=120)
E += pic(D3, "labelled_v5_3_hcsr04_bracket.png", "Fig. 4 - HC-SR04 bracket (F1): yaw base + pitch carrier, default pitch +9 deg, yaw 15 deg.", w=110)
E += [Paragraph("Why the HC-SR04 pitch was added (F1): level sensors 49 mm above a 100 mm deck can see the road. Geometry check "
                "(POD_V5_3_NOTES section 2): if the datasheet 15 deg is the half-angle, the beam reaches the ground at 0.56 m level, 1.43 m at +9 "
                "and never at +15; if it is the full angle (half 7.5), +9 already avoids the ground. Tilting up also misses low obstacles "
                "(at 0.5 m the cone starts 98 mm above ground at +9). <b>The setting will be decided by a ground-echo and low-obstacle test on the car.</b>", B)]
E += [PageBreak(), Paragraph("4. Mounting on a vehicle (unchanged from v5.2)", H2),
      Paragraph("Flat deck (small car): two Type A guide blocks are bolted to the deck with M6 bolts at the rail spacing; the pod slides in from "
                "the rear to a front stop and is locked with one M3 screw. Steel tube frame (large lab car): a PETG bridge plate carries the same "
                "two guide blocks; underneath, four V-saddles with a rubber pad are clamped to the tubes with square M6 U-bolts. The saddles slide "
                "in long slots, so any tube spacing from 60 to 139 mm works for round tubes of 20-35 mm, along or across the car (bridge turned "
                "90 deg). For wider spacing, two aluminium flat bars (30 x 5 mm) replace the printed bridge. The wide bottom of each dovetail rail "
                "is trapped under the narrow lips of the groove, so the pod cannot lift or move sideways.", B)]
E += pic(D2, "rail_explained.png", "Fig. 5 - How the dovetail rail locks into the guide (schematic, from the v5.2 report; unchanged).", w=165)
E += pic(D3, "exploded_v5_3_a_flat_deck.png", "Fig. 6 - Exploded mounting on a flat deck with Type A guides (v5.3).", w=135)
E += pic(D3, "exploded_v5_3_b_tubes_0deg.png", "Fig. 7 - Exploded mounting on steel tubes along X: bridge, saddles, U-bolts (v5.3).", w=135)
E += pic(D2, "ubolt_saddle_labelled.png", "Fig. 8 - U-bolt and V-saddle on a tube (from the v5.2 report; unchanged).", w=140)
E += pic(D3, "side_dims_v5_3.png", "Fig. 9 - Side view with main dimensions: overall 203 mm from the deck, camera pivot 175 mm above the deck.", w=120)
E += [Paragraph("Fitting steps: (1) measure the deck or the tube diameter and spacing; (2) fix the guides (flat deck) or the bridge with "
                "saddles (tubes); (3) slide the pod in from the rear and tighten the M3 lock; (4) plug the GX20 connector; (5) set the camera tilt "
                "for the measured height and run the calibration; (6) switch on.", B)]
E += [Paragraph("5. Checks done (software only)", H2),
      Paragraph("All printed parts are single valid solids and fit the assumed 220 x 220 x 250 mm bed; pod interference empty at 0.001 cm3; "
                "17 vehicle cases (flat deck, 12 bridge, 4 flat-bar) without interference, slide-in sweep clean, saddles seated; HC-SR04 pose sweep "
                "(18 poses) and camera tilt sweep clean; battery tray pull-out 0..60 mm clean; no new part inside the sensor fields of view; finger "
                "space at the switch / jack 18.8 / 17.9 mm; vehicle-side walls at least 3.0 mm; STEP re-import valid (v5_3_report.json, all_checks_pass true).", B),
      Paragraph("FEA (SolidWorks 2025, SIMULATED, assumed 3 g / 5 g / braking load factors): tower with cap max 0.584 MPa, FOS 55; adapter plate "
                "max 1.52 MPa, FOS 21 (details in FEA_Review_v2_2026-12-03.pdf).", B),
      Paragraph("6. Open points", H2),
      tbl([["#", "Open point", "Plan"],
           ["1", "HC-SR04 pitch (ground echo vs low obstacles)", "ground-echo and low-obstacle test on the car (A4/A5), then fix the default"],
           ["2", "Component sizes from datasheets/web (HC-SR04 board, camera, connector)", "measure on arrival and re-run the model checks"],
           ["3", "Pod + tube adapter about 1.3-1.5 kg on the steel car (estimate)", "check the car payload when known"],
           ["4", "Nothing printed yet; FEA done only for tower and plate", "test print of tower + cap + plate, weigh, simple load check; guides/bridge need a contact model"],
           ["5", "CATIA screenshots of v5.3", "macro ready (capture_cad_views_v5_3.CATScript), not run yet"]], [8, 80, 92])]
SimpleDocTemplate(OUT, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                  title="GP36 CAD v5.3 explained").build(E)
print("written", OUT)
