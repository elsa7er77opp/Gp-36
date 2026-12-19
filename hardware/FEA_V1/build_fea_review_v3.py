"""Builds FEA_Review_v3 PDF (2026-12-08; v3 = v2 + full mesh refinement tower/plate + tower frequency study, Claude Code autorun 2026-12-07/08)
Mesh/frequency numbers are read directly from mesh_convergence.csv (rows followed by an INVALID marker skipped) and tower_frequency.csv.
v2 header follows:
Builds FEA_Review_v2 PDF (2026-12-03) for the GP36 pod (tower + adapter plate), SolidWorks 2025 Simulation.
Usage: python build_fea_review_v2.py <screens_dir> <out_pdf>   (v1 builder build_fea_review.py kept unchanged)
Numbers copied from: results_summary.csv (step7 rows = without cap; rows after '--- step13' = WITH cap; step12 CAP_* rows INVALID),
plate_results.csv (rows after '--- step10 v2'), mesh_convergence.csv (row marked INVALID skipped), step11/12/13/14/15.txt,
hand_calc_tower_v2.md, hand_calc_plate.md."""
import os, sys, tempfile
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, PageBreak, KeepTogether

SCR, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
def read_mc():
    lines = open(os.path.join(HERE, "mesh_convergence.csv"), encoding="utf-8").read().splitlines()
    hdr = lines[0].split(","); out = []
    for i, l in enumerate(lines[1:], 1):
        if l.startswith("---"): continue
        if i + 1 < len(lines) and lines[i + 1].startswith("---") and "INVALID" in lines[i + 1]: continue
        out.append(dict(zip(hdr, l.split(","))))
    return out
MC = read_mc()
def mc(part, label):
    r = [x for x in MC if x["part"] == part and x["mesh_label"] == label]
    return r[-1]
TOWER_LABELS = [("default", "Default (max element 9.2 mm, UI mesh 2026-11-30)"), ("4mm", "Max element 4 mm (UI mesh)"),
                ("2mm", "Max element 2 mm (API, min 0.4 mm)"), ("1p5mm", "Max element 1.5 mm (API, min 0.3 mm)"),
                ("default_check", "Default re-made by API (check)")]
PLATE_LABELS = [("default", "Default (max element 10.3 mm)"), ("4mm", "Max element 4 mm (API, min 0.8 mm)"), ("2mm", "Max element 2 mm (API, min 0.4 mm)")]
FREQ = [l.split(",") for l in open(os.path.join(HERE, "tower_frequency.csv"), encoding="utf-8").read().splitlines() if l[:1].isdigit()]
def f3(x): return f"{float(x):.3f}"
def f4(x): return f"{float(x):.4f}"
def pct(a, b):
    v = (float(a) / float(b) - 1) * 100
    return "0.0 %" if abs(v) < 0.05 else f"{v:+.1f} %"
def nodes(x): return f"{int(x):,}".replace(",", " ")
def make_chart(path):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    for k, (part, labs, col) in enumerate((("tower", ["default", "4mm", "2mm", "1p5mm"], "#1f5fa8"), ("plate", ["default", "4mm", "2mm"], "#b5501f"))):
        rows = [mc(part, l) for l in labs]; n = [int(r["nodes"]) for r in rows]
        s_ = [float(r["vonMises_max_MPa"]) for r in rows]; u = [float(r["URES_max_mm"]) for r in rows]
        a = ax[k]; a.plot(n, s_, "o-", color=col, label="max von Mises (MPa)")
        for x, y, l in zip(n, s_, labs): a.annotate(l.replace("1p5", "1.5"), (x, y), textcoords="offset points", xytext=(-10, 8), fontsize=8)
        a.set_xscale("log"); import matplotlib.ticker as mt; a.xaxis.set_minor_formatter(mt.NullFormatter()); a.set_xticks(n); a.set_xticklabels([f"{x/1000:.0f}k" for x in n], fontsize=8); a.set_xlabel("nodes (log scale)"); a.set_ylabel("max von Mises (MPa)", color=col); a.grid(alpha=.3)
        b = a.twinx(); b.plot(n, u, "s--", color="grey", label="URES max (mm)"); b.set_ylabel("URES max (mm), grey dashed", color="grey")
        a.set_ylim(0, max(s_) * 1.25); b.set_ylim(0, max(u) * 1.25)
        a.set_title({"tower": "Tower, LC2 braking with cap", "plate": "Adapter plate, LC3 5 g down"}[part], fontsize=10)
    fig.tight_layout(); fig.savefig(path, dpi=160); plt.close(fig)
CHART = os.path.join(HERE, "mesh_convergence_v3.png")
make_chart(CHART)
T = {l: mc("tower", l) for l, _ in TOWER_LABELS}; P = {l: mc("plate", l) for l, _ in PLATE_LABELS}
TMP = tempfile.mkdtemp()
ss = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, spaceAfter=6)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12, spaceBefore=8, spaceAfter=4)
B = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=12.5)
S = ParagraphStyle("s", parent=B, fontSize=8, leading=10, textColor=colors.HexColor("#444444"))

def plain(path, cap, w=150):
    im = Image.open(path).convert("RGB"); q = os.path.join(TMP, os.path.basename(path)[:-4] + "_p.jpg"); im.save(q, quality=90)
    h = w * im.size[1] / im.size[0]
    return [KeepTogether([RLImage(q, width=w * mm, height=h * mm), Paragraph(cap, S), Spacer(1, 4)])]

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
E += [Paragraph("GP36 Pod v5.3 - FEA Review v3 (tower and adapter plate)", H1),
      Paragraph("Ahmed Elreefy, GP36 - SolidWorks Premium 2025 SP1.2 Simulation, linear static and frequency - 2026-12-08 (v2: 2026-12-03, v1: 2026-11-29). "
                "<b>Status: SIMULATED.</b> No part has been printed, loaded or measured.", B),
      Paragraph("Changes since v2: (1) full mesh-refinement study - tower 4 sizes, adapter plate 3 sizes (section 5); (2) the API meshing "
                "problem was found and fixed, so meshes are now made by script; (3) first natural-frequency study of the tower (section 5.3). "
                "Sections 1-4 and 6 are unchanged from v2 except the summary.", S),
      Paragraph("Changes in v2 (vs v1): (1) boundary-condition figures for both parts; (2) the tower cap (16.1 g) is now loaded on the tower "
                "and all tower cases were re-run; (3) first mesh-refinement check on the tower; (4) tower hand calculation updated with the cap.", S),
      Spacer(1, 6)]

E += [Paragraph("1. Summary", H2),
      tbl([["Part", "Governing case", "Max von Mises (MPa)", "FOS vs 32.4 MPa", "Max displacement (mm)", "Hand check"],
           ["Tower (PLA, 120 g) + cap 16.1 g", "LC2 braking 1 g fwd + 1 g down", "0.584", "55", "0.075", "0.478 MPa nominal (FEA/hand 1.22)"],
           ["Adapter plate (PLA, 169 g)", "LC3 severe 5 g down", "1.523", "21", "0.112", "0.30-0.65 MPa nominal (x holes)"]],
          [34, 40, 24, 22, 26, 34]), Spacer(1, 4),
      tbl([["Finest mesh", "Case", "Max von Mises (MPa)", "FOS", "URES max (mm)", "Note"],
           ["Tower, 1.5 mm (" + nodes(T["1p5mm"]["nodes"]) + " nodes)", "LC2 with cap", f3(T["1p5mm"]["vonMises_max_MPa"]), T["1p5mm"]["FOS"], f4(T["1p5mm"]["URES_max_mm"]), "peak at a sharp corner, still rising (section 5)"],
           ["Plate, 2 mm (" + nodes(P["2mm"]["nodes"]) + " nodes)", "LC3 5 g", f3(P["2mm"]["vonMises_max_MPa"]), P["2mm"]["FOS"], f4(P["2mm"]["URES_max_mm"]), "converged within " + pct(P["2mm"]["vonMises_max_MPa"], P["default"]["vonMises_max_MPa"])]],
          [40, 22, 24, 12, 22, 60]), Spacer(1, 4),
      Paragraph("Mesh refinement (v3): the plate peak changes by only " + pct(P["2mm"]["vonMises_max_MPa"], P["default"]["vonMises_max_MPa"]) +
                " from the default to the 2 mm mesh. The tower peak keeps rising (" + f3(T["default"]["vonMises_max_MPa"]) + " -> " + f3(T["1p5mm"]["vonMises_max_MPa"]) +
                " MPa) because it sits on a sharp re-entrant corner, while its displacement settles; even the finest-mesh value gives FOS " + T["1p5mm"]["FOS"] +
                ". First tower natural frequency (bare tower, foot fixed): " + f"{float(FREQ[0][2]):.0f}" + " Hz.", B), Spacer(1, 3),
      Paragraph("v2 summary (default meshes): Both printed parts stay far below the PLA strength in every case. Adding the tower cap raised the governing tower "
                "stress by 17.6 % (0.497 -> 0.584 MPa); the FOS is still 55. Refining the tower mesh from the default (about 9.2 mm) "
                "to 4 mm raised the peak by 3.3 %. The plate around the slots behind the rail ends remains the most loaded region "
                "analysed so far. Even with half the datasheet strength and twice the computed stress, the FOS would be about 14 (tower) "
                "and 5 (plate).", B)]

E += [Paragraph("2. How the FEA was set up", H2),
      Paragraph("Every step was done by VBA macros run inside SolidWorks (hardware/sw_macros/step2 ... step15). Each macro writes a "
                "log (hardware/fea_v1/step*.txt) and full-screen pictures (hardware/fea_v1/screens). The mesh is made in the UI "
                "(Mesh &gt; Create Mesh) because the API mesh call hung twice [v3: cause found - the first argument of CreateMesh is the length unit (0 = mm), "
                "so the old call asked for 0.002 mm elements; since 2026-12-07 meshes are made by Python COM scripts in hardware/sw_py with the unit set correctly]; load setting, solving and reading results are done by macro. "
                "Before every solve the macro logs the document, study, node count and every load, and rejects results identical to "
                "another run (this caught two wrong runs, which are marked INVALID in the CSV files and not used here).", B),
      tbl([["Item", "Value", "Source / status"],
           ["Material", "PLA, E 2150 MPa, strength 32.4 MPa (Z / layer direction), rho 1240 kg/m3, nu 0.36", "PLA datasheet; weakest direction used for the whole part; nu ASSUMED"],
           ["Geometry", "tower.step, adapter_plate.step from hardware/cad_v5_3/out (unchanged)", "CAD v5.3; tower 120.0 g = v5_3_report.json"],
           ["Load cases", "LC1 3 g down, LC2 1 g fwd + 1 g down (braking), LC3 5 g down", "ASSUMED design factors, not measured"],
           ["Axes", "mm, Z up, +X forward (camera side)", "pod_v5_3.py frame"],
           ["Tower loads", "self-weight x case; camera 22.2 g and TF-Luna 20.3 g as forces on their pivot holes (per face, 2 faces each); "
                           "tower cap 16.1 g as one remote load at its COM (71.4, 0, 182.8) mm on the top U-face (530 mm2) + 2 M3 holes", "masses from the CAD report; cap COM computed from the CAD dimensions (13.06 cm3 vs 13.02 cm3 in the report)"],
           ["Tower fixture", "bottom face of the foot (1481.8 mm2) fixed", "bolts not modelled (stiffer than reality)"],
           ["Plate loads", "self-weight x case; rest of pod 503.3 g as one remote load at (-3.2, -1.8, 54.3) mm on the top face", "pod 672.6 g and COM from v5_3_report.json"],
           ["Plate fixture", "both rail bottoms (Z -11) + rail front ends (front stop) fixed", "dovetail clearance and contact not modelled"],
           ["Mesh", "solid tetra, blended curvature-based; default meshes (tower 29 159, plate 34 185 nodes); refined to 1.5 / 2 mm", "see section 5"]],
          [24, 86, 60])]

E += [Paragraph("2.1 Boundary conditions", H2),
      Paragraph("Pictures from a display-only study (BC_VIEW) that has the same faces and loads as the solved study; it is not meshed or solved. "
                "Green arrows: fixtures. Purple arrows: forces. Red symbol: gravity (case acceleration). Purple lines: remote load "
                "from its point of application to the loaded faces.", S), Spacer(1, 3)]
E += img("BC_tower_01_iso.png", "Fig. 1 - Tower boundary conditions (LC2 values): foot bottom fixed; gravity (9.81, 0, -9.81) m/s2; camera force "
         "(0.109, 0, -0.109) N per face on the 2 upper pivot holes; TF-Luna (0.100, 0, -0.100) N per face on the 2 lower pivot holes; "
         "tower cap remote load (0.158, 0, -0.158) N at (71.4, 0, 182.8) mm.", w=150)
E += img("BC_tower_03_iso_below.png", "Fig. 2 - Tower seen from below: fixture on the whole bottom face of the foot.", w=150)
E += img("BC_plate_01_iso.png", "Fig. 3 - Adapter plate boundary conditions (LC3 values): gravity (0, 0, -49.05) m/s2; rest of the pod as remote load "
         "(0, 0, -24.69) N at (-3.2, -1.8, 54.3) mm on the top face.", w=150)
E += img("BC_plate_03_iso_below.png", "Fig. 4 - Adapter plate from below: fixtures on both dovetail rail bottoms and the rail front ends.", w=150)

E += [PageBreak(), Paragraph("3. Tower results (with tower cap)", H2),
      tbl([["Case", "Max von Mises (MPa)", "FOS", "URES max (mm)", "Without cap (v1): von Mises / FOS", "Change"],
           ["LC1 bump 3 g down", "0.253", "128", "0.033", "0.227 / 143", "+11.3 %"],
           ["LC2 braking 1 g fwd + 1 g down", "0.584", "55", "0.075", "0.497 / 65", "+17.6 %"],
           ["LC3 severe 5 g down", "0.421", "77", "0.055", "0.378 / 86", "+11.3 %"]], [48, 26, 14, 22, 40, 20]),
      Paragraph("Checks: LC3/LC1 = 1.667 (= 5/3, linear); a second run of all three cases (step14) gave the same values (difference "
                "&lt; 1e-7 MPa); the cap adds more in LC2 because its forward load acts high on the tower (z = 183 mm). The maximum "
                "stress is at the sharp corner where the gussets meet the foot. All cases use one study (LC1_bump_3g) with loads changed "
                "by macro, so the study name in the pictures is the same.", S), Spacer(1, 4)]
E += img("CAPv2_LC2_braking_1g_fwd_plus_1g_down_02_stress_vonMises.png", "Fig. 5 - Tower with cap, LC2 braking: von Mises (N/m2), max 0.584 MPa at the foot/gusset corner.")
E += img("CAPv2_LC2_braking_1g_fwd_plus_1g_down_03_displacement.png", "Fig. 6 - Tower with cap, LC2: resultant displacement (mm), max 0.075 mm at the top. Deformed shape exaggerated 238x.")
E += img("CAPv2_LC3_severe_5g_down_02_stress_vonMises.png", "Fig. 7 - Tower with cap, LC3 severe 5 g: von Mises, max 0.421 MPa.")
E += img("CAPv2_LC1_bump_3g_down_02_stress_vonMises.png", "Fig. 8 - Tower with cap, LC1 bump 3 g: von Mises, max 0.253 MPa.")

E += [Paragraph("4. Adapter plate results", H2),
      tbl([["Case", "Max von Mises (MPa)", "FOS", "URES max (mm)", "UZ min (mm)"],
           ["LC1 bump 3 g down", "0.914", "35", "0.067", "-0.067"],
           ["LC2 braking 1 g fwd + 1 g down", "0.079", "408", "0.003", "-0.003"],
           ["LC3 severe 5 g down", "1.523", "21", "0.112", "-0.112"]], [60, 32, 18, 30, 30]),
      Paragraph("Checks: LC3/LC1 = 1.667 (linear). LC2 gives a lower plate stress because the forward moment is applied to the top face "
                "as a linearly varying pressure that lifts the rear overhang; real component mounts may load the rear differently, so the "
                "LC2 plate value is model-dependent and LC3 is taken as governing. The tower cap is inside the 'rest of pod' mass (672.6 g total).", S), Spacer(1, 4)]
E += img("PL_LC3_severe_5g_down_02_stress_vonMises.png", "Fig. 9 - Plate, LC3 severe 5 g: von Mises, max 1.52 MPa at the slots/notches near the rail ends.")
E += img("PL_LC3_severe_5g_down_03_displacement.png", "Fig. 10 - Plate, LC3: displacement, max 0.112 mm at the rear overhang (deformation exaggerated).")
E += img("PL_LC1_bump_3g_down_02_stress_vonMises.png", "Fig. 11 - Plate, LC1 bump 3 g: von Mises, max 0.914 MPa.")

E += [PageBreak(), Paragraph("5. Mesh refinement", H2),
      Paragraph("Same studies, fixtures and loads as sections 3-4; only the mesh changes. For every run the script logs the document, study, "
                "node count and each load before solving, and refuses to solve if a load is missing (hardware/fea_v1/autorun_sw.txt, "
                "mesh_convergence.csv). Differences are relative to the default mesh.", S),
      Paragraph("5.1 Tower, LC2 braking with cap", H2),
      tbl([["Mesh", "Nodes", "Elements", "Max von Mises (MPa)", "Diff.", "FOS", "URES max (mm)", "Diff.", "Solve (s)"]] +
          [[lab, nodes(T[l]["nodes"]), nodes(T[l]["elements"]), f3(T[l]["vonMises_max_MPa"]), "-" if l == "default" else pct(T[l]["vonMises_max_MPa"], T["default"]["vonMises_max_MPa"]),
            T[l]["FOS"], f4(T[l]["URES_max_mm"]), "-" if l == "default" else pct(T[l]["URES_max_mm"], T["default"]["URES_max_mm"]), T[l]["solve_s"]] for l, lab in TOWER_LABELS],
          [44, 16, 16, 20, 15, 11, 18, 15, 13]), Spacer(1, 3),
      Paragraph("The check row re-made the default mesh by script with the original settings (29 159 nodes again) and gave " +
                f"{float(T['default_check']['vonMises_max_MPa']):.9f}" + " MPa, identical to the default-mesh result of 2026-11-30 - the setup is reproducible. "
                "The 2 mm case was also meshed and solved twice with the same result. 2 mm and 1.5 mm meshes use minimum element = max / 5.", S), Spacer(1, 3)]
E += plain(CHART, "Fig. 12 - Peak von Mises stress (left axis) and maximum displacement (right axis, grey dashed) against node count. Tower: stress rises, displacement settles. Plate: both settle.", w=175)
E += img("MC_tower_1p5mm_02_stress.png", "Fig. 13 - Tower LC2 with cap on the 1.5 mm mesh (" + nodes(T["1p5mm"]["nodes"]) + " nodes): max " + f3(T["1p5mm"]["vonMises_max_MPa"]) + " MPa, at the same foot/gusset corner as on the default mesh.", w=140)
E += img("MC_tower_1p5mm_01_mesh.png", "Fig. 14 - Tower 1.5 mm mesh (mesh quality plot showing the elements).", w=120)
E += [Paragraph("Reading (tower): from the default to the 1.5 mm mesh the displacement changes by " + pct(T["1p5mm"]["URES_max_mm"], T["default"]["URES_max_mm"]) +
                " and only " + pct(T["1p5mm"]["URES_max_mm"], T["2mm"]["URES_max_mm"]) + " between 2 mm and 1.5 mm, so the global stiffness has converged. "
                "The peak stress does not converge: it rises by " + pct(T["1p5mm"]["vonMises_max_MPa"], T["default"]["vonMises_max_MPa"]) + " overall and still by " +
                pct(T["1p5mm"]["vonMises_max_MPa"], T["2mm"]["vonMises_max_MPa"]) + " from 2 mm to 1.5 mm. It sits on a sharp re-entrant corner (gusset to foot, "
                "no fillet in the CAD). In linear FE theory the stress at such a corner is a singularity: it grows without limit as the elements get smaller, "
                "so this peak is a mesh artefact, not a real material stress. The nominal section stress from the hand calculation, 0.478 MPa (section 6), is the "
                "reference there; the real printed corner is slightly rounded by the nozzle. Even taking the highest computed peak, FOS = " + T["1p5mm"]["FOS"] +
                ". A 1-2 mm fillet at this corner in the CAD would remove the singularity and could be checked the same way.", B)]
E += [Paragraph("5.2 Adapter plate, LC3 5 g down", H2),
      tbl([["Mesh", "Nodes", "Elements", "Max von Mises (MPa)", "Diff.", "FOS", "URES max (mm)", "Diff.", "Solve (s)"]] +
          [[lab, nodes(P[l]["nodes"]), nodes(P[l]["elements"]), f3(P[l]["vonMises_max_MPa"]), "-" if l == "default" else pct(P[l]["vonMises_max_MPa"], P["default"]["vonMises_max_MPa"]),
            P[l]["FOS"], f4(P[l]["URES_max_mm"]), "-" if l == "default" else pct(P[l]["URES_max_mm"], P["default"]["URES_max_mm"]), P[l]["solve_s"]] for l, lab in PLATE_LABELS],
          [44, 16, 16, 20, 15, 11, 18, 15, 13]), Spacer(1, 3),
      Paragraph("The default-mesh plate result reproduces the v2 value exactly (" + f"{float(P['default']['vonMises_max_MPa']):.6f}" + " MPa). Stress and displacement change "
                "by about 3 % over a 7x increase in nodes: the plate result is mesh-converged; its maximum is at the slot/notch holes (rounded edges, no singularity).", S)]
E += img("MC_plate_2mm_02_stress.png", "Fig. 15 - Adapter plate LC3 on the 2 mm mesh (" + nodes(P["2mm"]["nodes"]) + " nodes): max " + f3(P["2mm"]["vonMises_max_MPa"]) + " MPa near the rail-end slots.", w=140)
E += [Paragraph("5.3 Tower natural frequencies (new)", H2),
      Paragraph("New frequency study TOWER_freq in tower.SLDPRT: same PLA material (copied from the static study), same fixture (foot bottom face 1481.8 mm2), "
                "default mesh (29 159 nodes), first 5 modes. Bare tower only: the cap, camera and TF-Luna masses are NOT included, so the real "
                "frequencies are lower (more mass at the top). Bolts are not modelled (fixed foot is stiffer than reality).", S),
      tbl([["Mode"] + [r[0] for r in FREQ], ["Frequency (Hz)"] + [f"{float(r[2]):.1f}" for r in FREQ]], [30] + [24] * len(FREQ)), Spacer(1, 3)]
E += img("FREQ_tower_mode1.png", "Fig. 16 - Tower mode 1 (" + f"{float(FREQ[0][2]):.1f}" + " Hz): bending of the tower about the foot (relative amplitude, not a stress).", w=130)
E += [Paragraph("Use: these values are to be compared with the vibration spectrum measured by the IMU on the vehicle; a road or motor excitation near "
                "the first mode would amplify camera shake. Next: repeat with the cap and sensor masses added (remote masses).", S)]

E += [Paragraph("6. Hand calculations", H2),
      Paragraph("Tower: the flanges are not connected to the foot (their bottom at Z 9 mm is free), so the joint section at Z = 9 mm is "
                "the back-wall strip over the foot (2.5 x 50 mm) plus two gussets (12.5 x 4 mm): A = 225 mm2, neutral axis x = 50.42 mm, "
                "I = 4492 mm4, c = 10.42 mm. Loads: tower 120 g at its centroid (63.5, 85.4) mm, camera, TF-Luna and now the cap at "
                "(71.4, 182.8) mm. M = sum(Fx (z - 9)) + sum(Fz (x - xs)); sigma = N/A + M c / I.", B),
      tbl([["Case (with cap)", "M (N mm)", "N (N)", "sigma hand (MPa)", "sigma FEA (MPa)", "FEA / hand", "FOS hand", "FOS FEA"],
           ["LC1 3 g down", "96.3", "5.26", "0.247", "0.253", "1.02", "131", "128"],
           ["LC2 braking", "202.9", "1.75", "0.478", "0.584", "1.22", "68", "55"],
           ["LC3 5 g down", "160.6", "8.76", "0.411", "0.421", "1.02", "79", "77"]], [30, 18, 14, 24, 24, 18, 18, 18]),
      Paragraph("The FEA / hand ratio is the same as in v1 (1.02 / 1.22 / 1.02), so the cap load in the FEA behaves as expected. "
                "FEA &gt;= hand is expected because the FEA includes the corner concentration (largest in LC2, bending dominated). "
                "(hardware/fea_v1/hand_calc_tower_v2.md, .py)", S), Spacer(1, 4),
      Paragraph("Plate: rear overhang behind the rail ends as a cantilever strip under the 3 g pressure q = 7.98e-4 N/mm2; "
                "sigma = 6 M / (b t2), t = 4 mm.", B),
      tbl([["Section", "L (mm)", "b (mm)", "M (N mm)", "sigma nominal (MPa)", "FEA max (MPa)", "FEA / hand"],
           ["Rail end X = -55, full width", "45", "120", "97.0", "0.30", "0.91", "3.0"],
           ["Notch line X ~ -45, net width", "55", "84", "144.8", "0.65", "0.91", "1.4"]], [48, 14, 14, 18, 28, 24, 20]),
      Paragraph("The FEA maximum is on the slot/notch holes of this line; nominal 0.30-0.65 MPa times a hole concentration of about "
                "1.5-3 matches 0.91 MPa in order of magnitude (looser check: 2-D plate with many holes). (hardware/fea_v1/hand_calc_plate.md)", S)]

E += [Paragraph("7. Limitations and next steps", H2),
      Paragraph("- Guides (PETG), bridge, saddles and U-bolts not analysed (need contact).<br/>"
                "- Mesh: refinement done (section 5). The tower peak at the sharp gusset/foot corner is a singularity and is not a converged value; use the nominal hand-calc stress there.<br/>"
                "- Frequency study: bare tower only (no cap / sensor masses), fixed foot; not yet compared with measured vibration.<br/>"
                "- Printed PLA (infill, layer adhesion) may be weaker than the datasheet; heat (PLA softens about 55-60 C), creep and vibration fatigue not analysed; bolts and threads not analysed.<br/>"
                "- Load factors 3 g / 5 g / 1 g braking are assumed; to be replaced by IMU measurements on the vehicle.<br/>"
                "- Next: print and weigh the tower, cap and plate; simple bench check (hang a known mass, measure deflection) to compare with the FEA; "
                "add a small fillet at the gusset/foot corner if the printed part shows cracking.", B)]

E += [Paragraph("8. Files", H2),
      Paragraph("hardware/fea_v1: tower.SLDPRT (studies LC1_bump_3g, BC_VIEW), adapter_plate.SLDPRT (PLATE_all_cases, BC_VIEW), step*.txt logs, "
                "results_summary.csv (rows after '--- step13' = with cap), plate_results.csv (rows after '--- step10 v2'), mesh_convergence.csv, "
                "hand_calc_tower_v2.*, hand_calc_plate.*, screens/*.png (MC_* mesh study, FREQ_* modes), tower_frequency.csv (study TOWER_freq), autorun_sw.txt, AUTORUN_STATUS.md. "
                "hardware/sw_macros: step2 ... step15 macros; hardware/sw_py: Python COM scripts (mesh.py, run_case.py, freq.py, watch.py). PROJECT_LOG.md 2026-11-29 to 2026-12-08.", B)]

SimpleDocTemplate(OUT, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                  title="GP36 FEA Review v3").build(E)
print("written", OUT)
