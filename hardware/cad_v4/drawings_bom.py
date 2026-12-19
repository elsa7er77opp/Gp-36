"""drawings_bom.py - preliminary drawing sheets (PDF), bill of materials (CSV) and design checks for the pod CAD.
Run after pod_cad.py and render_views.py.  Outputs in out/: GP36_pod_drawings_preliminary.pdf, BOM.csv, checks.json
"""
from __future__ import annotations

import csv
import json
import os
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import matplotlib.image as mpimg

import pod_cad
import components as C

OUT = pod_cad.OUT
P = pod_cad.PARAMS
BED = (220.0, 220.0, 250.0)   # ASSUMED printer build volume (common 220 x 220 class) - confirm with the lab printer

parts, env = pod_cad.build()

# ---------------- checks ----------------
checks = {"printer_bed_assumed_mm": BED, "parts": {}}
for n, wp in parts.items():
    sh = wp.val()
    bb = sh.BoundingBox()
    dims = sorted([bb.xlen, bb.ylen, bb.zlen])
    fits = dims[0] <= sorted(BED)[0] and dims[1] <= sorted(BED)[1] and dims[2] <= sorted(BED)[2]
    checks["parts"][n] = {"valid_solid": bool(sh.isValid()), "solids": len(wp.solids().vals()),
                          "bbox_mm": [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)], "fits_bed": bool(fits)}
rep = json.load(open(os.path.join(OUT, "parts_report.json")))
checks["interferences_cm3"] = rep["interferences_cm3"]

# ---------------- BOM ----------------
# Component masses only where a source gives one (others left blank = not known).
MASS = {"tf_luna": ("<5", "Benewake product page"), "hc_sr04": ("8.7", "Adafruit 3942 product overview"),
        "l298n": ("30", "supplier pages (approx.)"), "lm2596": ("10.5", "AZ-Delivery datasheet"),
        "gy521": ("1.8", "openelab supplier page (approx.)"), "lm393": ("8", "RobotShop WPSE347 page")}
bom = []
for n, v in rep["parts"].items():
    bom.append({"group": "Printed (PLA)", "item": n, "qty": 1, "sheet_line": "-", "size_mm": " x ".join(map(str, v["bbox_mm"])),
                "unit_mass_g": f"<= {v['pla_mass_100pct_infill_g']} (100 % infill)", "note": "print flat side down; see notes"})
SHEET = [
    ("ESP32-CAM AI-Thinker", 1, 1, "27 x 40.5 x 4.5", "", "camera cradle on tower; modelled from spec"),
    ("ESP32 DevKit V1 30-pin", 1, 3, "51.8 x 28.2", "", "on female headers on perfboard; modelled"),
    ("TF-Luna LiDAR", 1, 4, "35 x 21.25 x 13.5", MASS["tf_luna"][0], "cradle under camera; modelled from datasheet Fig. 1"),
    ("HC-SR04", 2, 5, "45 x 20 x 15", MASS["hc_sr04"][0], "front corner brackets, 4 x M2 (42.5 x 17.6); downloaded model"),
    ("MPU6050 GY-521", 2, 6, "21 x 16", MASS["gy521"][0], "IMU plates on 6 mm spacers; downloaded model"),
    ("OLED 0.96 in SSD1306", 1, 7, "25.4 x 26.2 (model)", "", "tower back face, 4 x M2 (assumed); downloaded model"),
    ("L298N motor driver", 1, 8, "43 x 43 x 27", MASS["l298n"][0], "4 x M3 on 12 mm standoffs; modelled"),
    ("LM2596 buck (5 V)", 1, 14, "43.6 x 21 x 14", MASS["lm2596"][0], "2 x M3 diagonal (30.5 x 16.5) on 12 mm standoffs; downloaded model"),
    ("Perfboard 7 x 9 cm", 1, 17, "70 x 90", "", "4 x M3 on 12 mm standoffs"),
    ("Capacitor 1000 uF 16 V", 2, 18, "10 dia x 17", "", "on perfboard (ESP32-CAM supply)"),
    ("Screw terminal 2-pin 5.08", 4, 21, "10.2 x 7.6 x 10", "", "on perfboard"),
    ("Nylon standoff M3 x 12", 10, 23, "5.5 x 12", "", "perfboard 4, L298N 4, LM2596 2 (sheet: 3 packs of 10)"),
    ("LM393 speed sensor", 2, 24, "32 x 14 x 7", MASS["lm393"][0], "on the car - not in pod CAD"),
    ("2 x 18650 + holder + BMS", 1, "10-12", "77 x 41 x 21 (holder)", "", "on the car - not in pod CAD"),
]
for item, q, line, size, m, note in SHEET:
    bom.append({"group": "Component sheet", "item": item, "qty": q, "sheet_line": line, "size_mm": size,
                "unit_mass_g": m, "note": note})
HW = [
    ("M3 heat-set insert (4 mm hole, 4-5 mm long)", 8, "camera and TF-Luna bracket ears (pivot + lock)"),
    ("M3 x 8 screw", 8, "tower flange into bracket inserts"),
    ("M3 x 12 screw + nut", 6, "HC-SR04 brackets (pivot + lock) 4, tower foot 2"),
    ("M3 x 6 screw", 20, "standoffs top and bottom (perfboard, L298N, LM2596)"),
    ("Nylon spacer M3 x 6", 4, "GY-521 boards"),
    ("M3 x 10 screw + nut", 4, "GY-521 boards through spacers and IMU plates"),
    ("M2 x 8 screw + nut", 12, "HC-SR04 (8) and OLED (4)"),
    ("M3/M4 screw + nut", 4, "adapter plate to car deck (size depends on the car holes)"),
]
for item, q, note in HW:
    bom.append({"group": "Fasteners (lab stock)", "item": item, "qty": q, "sheet_line": "-", "size_mm": "", "unit_mass_g": "", "note": note})
with open(os.path.join(OUT, "BOM.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(bom[0].keys()))
    w.writeheader()
    w.writerows(bom)

printed_g = sum(v["pla_mass_100pct_infill_g"] for v in rep["parts"].values())
checks["mass"] = {"printed_parts_upper_bound_g": round(printed_g, 1),
                  "known_component_masses": {k: v for k, v in MASS.items()},
                  "unknown_masses": ["ESP32-CAM", "ESP32 DevKit", "OLED", "perfboard", "capacitors", "terminals", "fasteners"],
                  "note": "R11 (<= 1 kg) cannot be confirmed until the parts are weighed."}
json.dump(checks, open(os.path.join(OUT, "checks.json"), "w"), indent=2)

# ---------------- drawing helpers ----------------
def wires_2d(face_sel_wp, drop):
    """Return list of polylines (2D) from all edges of the selected faces; `drop` = axis index removed (0=x,1=y,2=z)."""
    keep = [i for i in range(3) if i != drop]
    lines = []
    for e in face_sel_wp.edges().vals():
        pts = e.positions([i / 24 for i in range(25)]) if e.geomType() != "LINE" else [e.startPoint(), e.endPoint()]
        xyz = [(q.x, q.y, q.z) for q in pts]
        lines.append(([q[keep[0]] for q in xyz], [q[keep[1]] for q in xyz]))
    return lines


def proj_largest(wp, all_edges=True):
    """Project every edge of a part onto the plane of its largest planar face (true view of a rotated bracket)."""
    import numpy as np
    sh = wp.val()
    faces = [f for f in sh.Faces() if f.geomType() == "PLANE"]
    f = max(faces, key=lambda q: q.Area())
    n = np.array(f.normalAt().toTuple()); n /= np.linalg.norm(n)
    up = np.array([0, 0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(up, n); u /= np.linalg.norm(u); v = np.cross(n, u)
    lines = []
    for e in sh.Edges():
        pts = e.positions([i / 24 for i in range(25)]) if e.geomType() != "LINE" else [e.startPoint(), e.endPoint()]
        P3 = np.array([q.toTuple() for q in pts])
        lines.append((list(P3 @ u), list(P3 @ v)))
    return lines


def title_block(fig, sheet, title):
    fig.text(0.02, 0.97, f"GP36 perception pod - {title}", fontsize=13, weight="bold", va="top")
    fig.text(0.02, 0.935, "PRELIMINARY - NOT FOR MANUFACTURE (lab car and delivered parts not measured).  Units: mm.  Not to scale.",
             fontsize=8, color="#a33", va="top")
    fig.text(0.98, 0.02, f"A. M. E. Elreefy (23022692) | Supervisor: Dr. P. Makeen | {date.today():%d/%m/%Y} | Sheet {sheet}/5",
             fontsize=7.5, ha="right")


def dim(ax, p1, p2, off, text, horiz=True):
    (x1, y1), (x2, y2) = p1, p2
    if horiz:
        y = off
        ax.annotate("", (x1, y), (x2, y), arrowprops=dict(arrowstyle="<->", lw=0.7))
        ax.plot([x1, x1], [y1, y], lw=0.4, color="0.4"); ax.plot([x2, x2], [y2, y], lw=0.4, color="0.4")
        ax.text((x1 + x2) / 2, y + 1.5, text, ha="center", va="bottom", fontsize=7)
    else:
        x = off
        ax.annotate("", (x, y1), (x, y2), arrowprops=dict(arrowstyle="<->", lw=0.7))
        ax.plot([x1, x], [y1, y1], lw=0.4, color="0.4"); ax.plot([x2, x], [y2, y2], lw=0.4, color="0.4")
        ax.text(x + 1.5, (y1 + y2) / 2, text, ha="left", va="center", fontsize=7, rotation=90)


pdf_path = os.path.join(OUT, "GP36_pod_drawings_preliminary.pdf")
with PdfPages(pdf_path) as pdf:
    # Sheet 1: assembly views
    fig = plt.figure(figsize=(11.69, 8.27))
    title_block(fig, 1, "assembly views")
    for i, nm in enumerate(["iso_front", "closeup_sensors", "closeup_electronics", "top"]):
        ax = fig.add_axes([0.02 + (i % 2) * 0.49, 0.47 - (i // 2) * 0.43, 0.47, 0.44])
        ax.imshow(mpimg.imread(os.path.join(OUT, f"preview_{nm}.png"))); ax.axis("off")
    pdf.savefig(fig); plt.close(fig)

    # Sheet 2: adapter plate (top view)
    fig = plt.figure(figsize=(11.69, 8.27)); title_block(fig, 2, "adapter plate (PLA, 4 mm) - top view")
    ax = fig.add_axes([0.06, 0.08, 0.88, 0.82])
    for xs, ys in wires_2d(parts["adapter_plate"].faces(">Z"), 2):
        ax.plot(xs, ys, lw=0.8, color="k")
    L, W = P["plate_len"], P["plate_wid"]
    dim(ax, (-L / 2, -W / 2), (L / 2, -W / 2), -W / 2 - 14, f"{L:.0f}")
    dim(ax, (L / 2, -W / 2), (L / 2, W / 2), L / 2 + 10, f"{W:.0f}", horiz=False)
    lay = pod_cad.layout(P)
    notes = [((lay["l298n"][0], lay["l298n"][1]), "L298N 4 x M3\n37 x 37"),
             ((lay["lm2596"][0], lay["lm2596"][1]), "LM2596 2 x M3\n30.5 x 16.5"),
             ((lay["perfboard"][0], 0), "perfboard 4 x M3\n64 x 84"),
             ((lay["foot"][0], 0), "tower foot 2 x M3\nslots +-8"),
             ((P["us_x"], P["us_y"]), "HC-SR04 pivot +\nyaw arc 0-30 deg"),
             ((P["imu_x"], -P["imu_y"] + 5), "IMU 2 x M3\n15.5 apart"),
             ((-45, 54), "fixing slots (generic;\nset after car is seen)")]
    for (x, y), t in notes:
        ax.annotate(t, (x, y), (x + 8, y + (14 if y >= 0 else -18)), fontsize=6.5, color="#1f4e8c",
                    arrowprops=dict(arrowstyle="-", lw=0.5, color="#1f4e8c"))
    ax.set_aspect("equal"); ax.set_xlim(-L / 2 - 15, L / 2 + 25); ax.set_ylim(-W / 2 - 25, W / 2 + 25)
    ax.set_xlabel("X forward (mm)", fontsize=8); ax.set_ylabel("Y left (mm)", fontsize=8); ax.tick_params(labelsize=7)
    ax.grid(True, lw=0.2)
    pdf.savefig(fig); plt.close(fig)

    # Sheet 3: tower - side (flange face with pivots and tilt arcs) and front
    fig = plt.figure(figsize=(11.69, 8.27)); title_block(fig, 3, "sensor tower (PLA) - side and front views")
    ax = fig.add_axes([0.05, 0.08, 0.45, 0.82])
    for xs, ys in wires_2d(parts["tower"].faces(">Y"), 1):
        ax.plot(xs, ys, lw=0.8, color="k")
    px = lay["pivot_x"]
    for z, t in ((P["cam_h"], f"camera pivot\nz = {P['cam_h']:.0f}, pitch -35..+5"), (P["luna_h"], f"TF-Luna pivot\nz = {P['luna_h']:.0f}, pitch -20..+10")):
        ax.annotate(t, (px, z), (px + 12, z + 8), fontsize=6.5, color="#1f4e8c", arrowprops=dict(arrowstyle="-", lw=0.5, color="#1f4e8c"))
    T = P["plate_t"]
    dim(ax, (P["tower_x"] - 30, T), (P["tower_x"] - 30, T + P["tower_h"]), P["tower_x"] - 42, f"{P['tower_h']:.0f}", horiz=False)
    dim(ax, (P["tower_x"] - P["tower_t"] / 2, T), (lay["face_x"] + P["flange_depth"], T), T - 12, f"{P['tower_t'] + P['flange_depth']:.0f}")
    ax.set_aspect("equal"); ax.set_xlabel("X forward (mm)", fontsize=8); ax.set_ylabel("Z up (mm)", fontsize=8)
    ax.tick_params(labelsize=7); ax.grid(True, lw=0.2); ax.set_title("side view (left flange)", fontsize=9)
    ax2 = fig.add_axes([0.55, 0.08, 0.42, 0.82])
    for xs, ys in wires_2d(parts["tower"], 0):
        ax2.plot(xs, ys, lw=0.8, color="k")
    dim(ax2, (-P["tower_wid"] / 2, T), (P["tower_wid"] / 2, T), T - 12, f"{P['tower_wid']:.0f}")
    ax2.set_aspect("equal"); ax2.set_xlabel("Y left (mm)", fontsize=8); ax2.set_ylabel("Z up (mm)", fontsize=8)
    ax2.tick_params(labelsize=7); ax2.grid(True, lw=0.2); ax2.set_title("front view (all edges, looking along -X)", fontsize=9)
    pdf.savefig(fig); plt.close(fig)

    # Sheet 4: brackets
    fig = plt.figure(figsize=(11.69, 8.27)); title_block(fig, 4, "brackets (PLA)")
    specs = [("us_bracket_L", ">X", 0, "HC-SR04 bracket - front face\n2 x 16.6 holes 26 apart, 4 x M2 (42.5 x 17.6), crystal window"),
             ("cam_bracket", ">Y", 1, "Camera cradle - side (ear: M3 inserts at pivot and 12 mm lock radius)"),
             ("luna_bracket", ">Y", 1, "TF-Luna cradle - side"),
             ("imu_plate_L", ">Z", 2, "IMU plate - top (2 x M3, 15.5 apart)")]
    for i, (n, sel, drop, t) in enumerate(specs):
        ax = fig.add_axes([0.05 + (i % 2) * 0.48, 0.49 - (i // 2) * 0.42, 0.42, 0.36])
        segs = proj_largest(parts[n]) if n.startswith("us_") else wires_2d(parts[n].faces(sel), drop)
        for xs, ys in segs:
            ax.plot(xs, ys, lw=0.6 if n.startswith("us_") else 0.8, color="k")
        ax.set_aspect("equal"); ax.tick_params(labelsize=6.5); ax.grid(True, lw=0.2); ax.set_title(t, fontsize=8)
    pdf.savefig(fig); plt.close(fig)

    # Sheet 5: BOM
    fig = plt.figure(figsize=(11.69, 8.27)); title_block(fig, 5, "bill of materials")
    ax = fig.add_axes([0.02, 0.04, 0.96, 0.86]); ax.axis("off")
    cols = ["group", "item", "qty", "sheet_line", "size_mm", "unit_mass_g", "note"]
    rows = [[str(r[c]) for c in cols] for r in bom]
    tb = ax.table(cellText=rows, colLabels=["Group", "Item", "Qty", "Sheet line", "Size (mm)", "Mass (g)", "Note"],
                  loc="upper center", colWidths=[0.11, 0.2, 0.04, 0.06, 0.13, 0.12, 0.34])
    tb.auto_set_font_size(False); tb.set_fontsize(6.2); tb.scale(1, 1.05)
    pdf.savefig(fig); plt.close(fig)

print(json.dumps({"pdf": pdf_path, "bom_rows": len(bom), "checks": checks["parts"], "printed_g": round(printed_g, 1),
                  "interferences": checks["interferences_cm3"]}, indent=1))
