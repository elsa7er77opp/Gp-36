"""pod_cad.py - PRELIMINARY, ADJUSTABLE perception-pod CAD (CadQuery). Stage S1, 2026-11-20.

NOT manufacturing-ready. The lab car, its deck and its mounting holes have NOT been measured, and no part
except the ESP32 DevKit has arrived. Every component size below is a typical module size and must be
measured with calipers before printing (see ASSUMPTIONS and POD_CAD_NOTES.md).

Axes: X forward (driving direction), Y left, Z up. Origin: centre of the adapter plate, bottom face.
Run:  python pod_cad.py   ->  out/: STEP (assembly + parts), STL (printable parts), parts_report.json
      python render_views.py ->  out/preview_*.png
All dimensions in mm, angles in degrees. Change PARAMS and re-run.

Adjustments built in:
- camera pitch and TF-Luna pitch: bracket ears turn about a horizontal (Y) bolt between the tower side
  flanges; a second bolt runs in an arc slot (3 deg steps) and locks the angle;
- HC-SR04 yaw: each bracket turns about a vertical bolt on the plate; lock bolt in an arc of holes (3 deg steps);
- tower fore-aft: foot slots +-8 mm; vehicle fixing: long slots (car hole pattern unknown);
- module footprints: short slots instead of holes, to absorb size errors.
"""
from __future__ import annotations

import json
import math
import os

import cadquery as cq

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")

PARAMS = {
    "plate_len": 200.0, "plate_wid": 120.0, "plate_t": 4.0,   # PDS R11 deck envelope 20 x 12 cm
    "tower_x": 55.0,            # tower upright centre (X) from plate centre
    "tower_wid": 50.0,          # outer width across the side flanges
    "tower_h": 175.0, "tower_t": 5.0,
    "flange_t": 4.0, "flange_depth": 35.0,
    "pivot_ahead": 25.0,        # pivot bolts this far in front of the upright face
    "cam_h": 160.0,             # camera pivot height above plate bottom
    "cam_tilt": -15.0,          # camera pitch, negative = looking down; arc allows -35..+5
    "luna_h": 112.0,            # TF-Luna pivot height
    "luna_tilt": 0.0,           # arc allows -20..+10
    "lock_r": 12.0,             # pivot-to-lock-bolt radius
    "us_x": 86.0, "us_y": 48.0, "us_h": 30.0, "us_yaw": 15.0,   # HC-SR04 pivots; yaw outward, arc 0..30
    "imu_x": 35.0, "imu_y": 50.0,     # near the front wheels, clear of the tower foot and perfboard standoffs
    "slot_w": 3.4,
}

ASSUMPTIONS = {  # typical sizes (L x W x H), NOT measured; measure every delivered part before printing
    "esp32_cam":  {"size": (40.5, 27.0, 12.0), "note": "AI-Thinker ESP32-CAM board + OV2640 lens; not delivered"},
    "tf_luna":    {"size": (35.0, 21.25, 13.5), "note": "Benewake TF-Luna, modelled from datasheet A05 Fig. 1 (ears with 2 x 2.2 holes 30.5 apart); 35 mm side vertical; not delivered"},
    "hc_sr04":    {"size": (45.0, 20.0, 15.0), "note": "PCB 45 x 20; 16 mm transducers 26 mm apart (ProtoSupplies); corner holes ~42 x 17 (SparkFun forum measurement); not delivered"},
    "mpu6050":    {"size": (21.0, 16.0, 3.0), "note": "GY-521; downloaded model (GrabCAD/usini); holes 15.5 mm apart (supplier pages); not delivered"},
    "oled":       {"size": (27.3, 27.8, 4.0), "note": "0.96 in SSD1306; downloaded model 25.4 x 26.2 (supplier size 27.3 x 27.8); hole positions ASSUMED; not delivered"},
    "devkit":     {"size": (51.5, 28.5, 13.0), "note": "ESP32 DevKit V1 30-pin; DELIVERED - measure it"},
    "perfboard":  {"size": (90.0, 70.0, 1.6), "note": "7 x 9 cm perfboard carrying the DevKit; not delivered"},
    "l298n":      {"size": (43.0, 43.0, 27.0), "note": "L298N with heatsink; 4 x 3 mm holes 37 mm apart (Infusion Systems); not delivered"},
    "lm2596":     {"size": (43.0, 21.0, 14.0), "note": "LM2596 buck module 43.6 x 21 (AZ-Delivery); downloaded model; 2 diagonal 3.2 mm holes 30.48 x 16.5 from the model; not delivered"},
    "battery":    {"size": (77.0, 41.0, 21.0), "note": "2 x 18650 holder; on the car - NOT in the pod CAD"},
}


def box(size, centre):
    return cq.Workplane("XY").box(*size).translate(centre)


def zcut(wp, cx, cy, d=3.4):
    return wp.cut(cq.Workplane("XY").center(cx, cy).circle(d / 2).extrude(60, both=True))


def zslot(wp, cx, cy, length, width, angle=0.0):
    return wp.cut(cq.Workplane("XY").center(cx, cy).slot2D(length, width, angle).extrude(60, both=True))


def ycyl(x, y, z, d, length=80):
    """Cylinder along Y through (x, *, z)."""
    return cq.Workplane("XZ").center(x, z).circle(d / 2).extrude(length / 2, both=True).translate((0, y, 0))


# ---------------- layout (all positions derived from PARAMS) ------------------------------------
def layout(p):
    face = p["tower_x"] + p["tower_t"] / 2
    return {
        "face_x": face,
        "pivot_x": face + p["pivot_ahead"],
        "flange_y": p["tower_wid"] / 2 - p["flange_t"] / 2,
        "foot": (p["tower_x"] - 15.0, 0.0),
        "perfboard": (-15.0, 0.0),          # 70 along X, 90 along Y
        "l298n": (-76.0, -28.0),
        "lm2596": (-76.0, 32.0),            # 43 along X
    }


def adapter_plate(p):
    L, W, T = p["plate_len"], p["plate_wid"], p["plate_t"]
    lay = layout(p)
    pl = cq.Workplane("XY").box(L, W, T).translate((0, 0, T / 2)).edges("|Z").fillet(6)
    for x in (-45, 10):                       # vehicle fixing: slots along Y (M3/M4), pattern unknown
        for y in (-54, 54):
            pl = zslot(pl, x, y, 20, 4.2, 90)
    fx, fy = lay["foot"]
    for y in (-15, 15):                       # tower foot: fore-aft slots +-8 mm
        pl = zslot(pl, fx, y, 16, p["slot_w"])
    cx, cy = lay["perfboard"]
    for dx in (-32, 32):
        for dy in (-42, 42):
            pl = zslot(pl, cx + dx, cy + dy, 6, p["slot_w"])
    cx, cy = lay["l298n"]
    for dx in (-18.5, 18.5):                  # L298N: 4 x M3, 37 mm square (sourced); 1 mm slots absorb tolerance
        for dy in (-18.5, 18.5):
            pl = zslot(pl, cx + dx, cy + dy, 4.4, p["slot_w"])
    cx, cy = lay["lm2596"]
    for dx, dy in ((-15.24, 8.25), (15.24, -8.25)):  # LM2596: 2 diagonal M3 (from the downloaded model - measure)
        pl = zslot(pl, cx + dx, cy + dy, 5.4, p["slot_w"])
    for s in (-1, 1):                         # HC-SR04 pivot + yaw arc (outward 0..30 deg)
        px, py = p["us_x"], s * p["us_y"]
        pl = zcut(pl, px, py)
        for a in range(0, 31, 3):
            ang = math.radians(180 + s * a)
            pl = zcut(pl, px + 12 * math.cos(ang), py + 12 * math.sin(ang))
        for dx in (-7.75, 7.75):              # IMU plate (GY-521 holes 15.5 mm apart)
            pl = zcut(pl, p["imu_x"] + dx, s * p["imu_y"] + 5.0, 3.4)
    for c in ((-58, 0), (0, 0), (28, 0)):      # cable pass-throughs
        pl = pl.cut(cq.Workplane("XY").center(*c).circle(7).extrude(60, both=True))
    return pl


def tower(p):
    T, H, t = p["plate_t"], p["tower_h"], p["tower_t"]
    lay = layout(p)
    x0, face, fy, ft = p["tower_x"], lay["face_x"], lay["flange_y"], p["flange_t"]
    z0 = T + 5
    upright = box((t, p["tower_wid"], H - 5), (x0, 0, z0 + (H - 5) / 2))
    foot = box((30, p["tower_wid"], 5), (lay["foot"][0], 0, T + 2.5))
    tw = upright.union(foot)
    for s in (-1, 1):
        fl = box((p["flange_depth"], ft, H - 5), (face + p["flange_depth"] / 2, s * fy, z0 + (H - 5) / 2))
        g = (cq.Workplane("XZ").polyline([(x0 - 15, z0), (x0 - t / 2, z0), (x0 - t / 2, z0 + 55)]).close()
             .extrude(ft / 2, both=True).translate((0, s * fy, 0)))
        tw = tw.union(fl).union(g)
    fx, _ = lay["foot"]
    for y in (-15, 15):
        tw = tw.cut(cq.Workplane("XY").center(fx, y).circle(1.7).extrude(100, both=True))
    px = lay["pivot_x"]

    def pivot_arc(z, a_min, a_max):
        nonlocal tw
        tw = tw.cut(ycyl(px, 0, z, 3.4))
        lock = ycyl(px, 0, z - p["lock_r"], 3.4)
        for a in range(int(a_min), int(a_max) + 1, 3):
            tw = tw.cut(lock.rotate((px, 0, z), (px, 1, z), -a))
    pivot_arc(p["cam_h"], -35, 5)
    pivot_arc(p["luna_h"], -20, 10)
    tw = tw.cut(box((20, 24, 28), (x0, 0, T + 40)))                      # wire window
    for dy in (-11.5, 11.5):                                             # OLED on the back face
        for dz in (-11.5, 11.5):
            tw = tw.cut(cq.Workplane("YZ").center(dy, T + 85 + dz).circle(1.1).extrude(30, both=True).translate((x0, 0, 0)))
    tw = tw.cut(box((20, 13, 5), (x0, 0, T + 85 + 11.8)))               # slot for the OLED header pins / wires
    return tw


def tilt_bracket(p, z, tilt, module_hwd):
    """Cradle between the tower flanges. module_hwd = (height along Z, width along Y, depth along X) of the module.
    Each side ear (5 mm) takes two M3 heat-set inserts: one on the pivot, one on the lock radius. Short M3 x 8 screws
    go through the tower flange (pivot hole / arc hole) into the inserts, so no bolt crosses the module."""
    mh, mw, md = module_hwd
    wall = 2.4
    inner = p["tower_wid"] - 2 * p["flange_t"]            # free width between flanges
    ear_t = 5.0
    ear_y = inner / 2 - 0.5 - ear_t / 2                    # 0.5 mm clearance to each flange
    cradle = box((md + wall, mw + 2 * wall, mh + 2 * wall), (6, 0, 0))
    cradle = cradle.cut(box((md, mw, mh), (6 - wall / 2 - 0.01, 0, 0)))        # pocket open to the back
    cradle = cradle.cut(box((10, mw - 6, mh - 6), (6 + md / 2, 0, 0)))         # front window
    br = cradle
    for s in (-1, 1):
        ear = box((22, ear_t, 30), (2, s * ear_y, -6))
        bridge = box((md + wall, abs(ear_y) - (mw / 2 + wall) + ear_t / 2, 6),
                     (6, s * ((mw / 2 + wall) + abs(ear_y) - ear_t / 2) / 2 + s * ear_t / 4, -mh / 2 + 3))
        br = br.union(ear).union(bridge)
        for zz in (0.0, -p["lock_r"]):
            ins = cq.Workplane("XZ").center(0, zz).circle(2.0).extrude(ear_t / 2 + 0.1, both=True).translate((0, s * ear_y, 0))
            br = br.cut(ins)
    br = br.rotate((0, 0, 0), (0, 1, 0), -tilt)           # same sense as the tower arc
    return br.translate((layout(p)["pivot_x"], 0, z))


def us_bracket(p, side):
    T = p["plate_t"]
    base = box((26, 40, 4), (0, 0, 2))
    face = box((4, 52, p["us_h"] + 14), (11, 0, (p["us_h"] + 14) / 2))
    br = base.union(face)
    for dy in (-13, 13):      # transducer holes: 16 mm transducers 26 mm apart (sourced) + 0.6 mm clearance
        br = br.cut(cq.Workplane("YZ").center(dy, p["us_h"]).circle(8.3).extrude(30, both=True))
    for dy in (-21.27, 21.27):  # 4 x M2 holes on the HC-SR04 corner pattern 42.54 x 17.6 (downloaded model; forum: ~42 x 17)
        for dz in (-9.0, 8.6):
            br = br.cut(cq.Workplane("YZ").center(dy, p["us_h"] + dz).circle(1.2).extrude(30, both=True))
    br = br.cut(box((8, 12.8, 6.0), (11, 0, p["us_h"] + 7.2)))              # window for the crystal on the sensor front
    br = br.cut(box((1.6, 11.2, 3.1), (9.0 + 0.8, 0, p["us_h"] - 10 + 1.05)))  # pocket for the header solder joints
    br = zcut(br, 0, 0)       # pivot
    br = zcut(br, -12, 0)     # lock bolt -> plate arc
    br = br.rotate((0, 0, 0), (0, 0, 1), side * p["us_yaw"])
    return br.translate((p["us_x"], side * p["us_y"], T))


def imu_plate(p, side):
    pl = box((30, 25, 3), (0, 0, 1.5))
    for dx in (-7.75, 7.75):                  # matches GY-521 holes (15.5 mm apart)
        pl = zcut(pl, dx, 5.0, 3.4)
    return pl.translate((p["imu_x"], side * p["imu_y"], p["plate_t"]))


def envelopes(p):
    """Component models from the 29 Oct component sheet, placed in the pod (see components.py for sources)."""
    import components as C
    T = p["plate_t"]
    lay = layout(p)
    env = {}
    cx, cy = lay["perfboard"]
    top_pb = T + 12 + 1.6                       # perfboard on 12 mm nylon standoffs (sheet line 23)
    env["perfboard_7x9"] = C.perfboard().translate((cx, cy, T + 12))
    for i, (dx, dy) in enumerate(((-32, -42), (-32, 42), (32, -42), (32, 42))):
        env[f"standoff_pb_{i}"] = C.standoff(12).translate((cx + dx, cy + dy, T))
    env["devkit_headers"] = C.female_headers_devkit().translate((cx, cy, top_pb))
    env["esp32_devkit_v1"] = C.devkit().translate((cx, cy, top_pb + 8.5 + 2.5))   # male header spacer sits on the female header
    for i, x in enumerate((cx - 26, cx - 12)):
        env[f"cap_1000uF_{i}"] = C.capacitor_1000uf().translate((x, cy + 30, top_pb))
    for i, x in enumerate((cx - 24, cx - 8, cx + 8, cx + 24)):
        env[f"screw_terminal_{i}"] = C.screw_terminal_2p().translate((x, cy - 38, top_pb))
    lx, ly = lay["l298n"]
    env["l298n"] = C.l298n().translate((lx, ly, T + 12))
    mx, my = lay["lm2596"]
    env["lm2596"] = C.lm2596().translate((mx, my, T + 12))
    for s, nm in ((1, "L"), (-1, "R")):
        env[f"mpu6050_{nm}"] = C.gy521().translate((p["imu_x"], s * p["imu_y"], T + 3 + 6))
        us = C.hc_sr04().translate((7.2, 0, p["us_h"] - 10))
        env[f"hc_sr04_{nm}"] = (us.rotate((0, 0, 0), (0, 0, 1), s * p["us_yaw"])
                                .translate((p["us_x"], s * p["us_y"], T)))
        # Wheel encoders: real position depends on the car's motors (not measured) - shown under the plate edge.
        pass  # LM393 encoders sit on the car (wheels) - not part of the pod CAD until the car is seen
    cam = C.esp32_cam().translate((3.0, 0, -20.25))
    env["esp32_cam"] = cam.rotate((0, 0, 0), (0, 1, 0), -p["cam_tilt"]).translate((lay["pivot_x"], 0, p["cam_h"]))
    lu = C.tf_luna().translate((-1.95, 0, -17.5))
    env["tf_luna"] = lu.rotate((0, 0, 0), (0, 1, 0), -p["luna_tilt"]).translate((lay["pivot_x"], 0, p["luna_h"]))
    ol = C.oled().rotate((0, 0, 0), (0, 0, 1), -90).rotate((0, 0, 0), (0, 1, 0), -90)   # display faces -X, pin header on top
    env["oled_ssd1306"] = ol.translate((p["tower_x"] - p["tower_t"] / 2 - 4, 0, T + 85))
    # ---- fasteners and spacers (for clearance checks and the BOM) ----
    for name, zc, tilt in (("cam", p["cam_h"], p["cam_tilt"]), ("luna", p["luna_h"], p["luna_tilt"])):
        for side in (-1, 1):
            for k, zz in (("pivot", 0.0), ("lock", -p["lock_r"])):
                sc = C.m3_screw_side(side).translate((0, 0, zz)).rotate((0, 0, 0), (0, 1, 0), -tilt)
                env[f"screw_M3x8_{name}_{k}_{'L' if side > 0 else 'R'}"] = sc.translate((lay["pivot_x"], 0, zc))
    for s, nm in ((1, "L"), (-1, "R")):
        for k, (bx, by) in (("pivot", (0, 0)), ("lock", (-12, 0))):
            ang = math.radians(s * p["us_yaw"])
            x = p["us_x"] + bx * math.cos(ang) - by * math.sin(ang)
            y = s * p["us_y"] + bx * math.sin(ang) + by * math.cos(ang)
            env[f"screw_M3x12_us_{nm}_{k}"] = C.m3_screw_z(12).translate((x, y, T + 4))
            env[f"nut_M3_us_{nm}_{k}"] = C.m3_nut_z().translate((x, y, -2.4))
        for dx in (-7.75, 7.75):
            env[f"spacer_6mm_imu_{nm}_{'a' if dx < 0 else 'b'}"] = C.standoff(6).translate((p["imu_x"] + dx, s * p["imu_y"] + 5.0, T + 3))
    fx, _ = lay["foot"]
    for y in (-15, 15):
        env[f"screw_M3x12_foot_{'L' if y > 0 else 'R'}"] = C.m3_screw_z(12).translate((fx, y, T + 5))
        env[f"nut_M3_foot_{'L' if y > 0 else 'R'}"] = C.m3_nut_z().translate((fx, y, -2.4))
    for i, (dx, dy) in enumerate(((-18.5, -18.5), (-18.5, 18.5), (18.5, -18.5), (18.5, 18.5))):
        env[f"standoff_l298n_{i}"] = C.standoff(12).translate((lx + dx, ly + dy, T))
    for i, (dx, dy) in enumerate(((-15.24, 8.25), (15.24, -8.25))):
        env[f"standoff_lm2596_{i}"] = C.standoff(12).translate((mx + dx, my + dy, T))
    # Battery: ASSUMED on the car's lower deck, 40 mm under the plate (car not measured).
    # Battery: on the car, not part of the pod CAD (decided after the supervisor approves the pod and the car is seen).
    return env


def build(p=PARAMS):
    c, lu = ASSUMPTIONS["esp32_cam"]["size"], ASSUMPTIONS["tf_luna"]["size"]
    parts = {
        "adapter_plate": adapter_plate(p),
        "tower": tower(p),
        "cam_bracket": tilt_bracket(p, p["cam_h"], p["cam_tilt"], (c[0] + 1.0, c[1] + 1.0, 6.0)),
        "luna_bracket": tilt_bracket(p, p["luna_h"], p["luna_tilt"], (lu[0] + 0.6, lu[1] + 0.6, lu[2])),
    }
    for s, nm in ((1, "L"), (-1, "R")):
        parts[f"us_bracket_{nm}"] = us_bracket(p, s)
        parts[f"imu_plate_{nm}"] = imu_plate(p, s)
    return parts, flatten(envelopes(p))


ROLE_OF = {}


def flatten(env):
    """Split multi-colour components into '<component>__<role>' entries (one colour each)."""
    import components as C
    out = {}
    for name, v in env.items():
        if isinstance(v, C.Comp):
            for role, w in v.pieces.items():
                key = f"{name}__{role.replace(':', '_')}"
                out[key] = w
                ROLE_OF[key] = role
        else:
            out[name] = v
    return out


def group_of(name):
    return name.replace("COMP_", "").split("__")[0]


def color_of(name):
    """Colour (RGB 0-1) of a flattened component entry."""
    import components as C
    name = name.replace("COMP_", "").replace("ENV_", "")
    if name in ROLE_OF:
        return C.role_color(ROLE_OF[name])
    if "standoff" in name or "spacer" in name:
        return C.ROLE_COLOR["nylon"]
    return C.ROLE_COLOR["screw"]


def interference(parts, env, tol_cm3=0.01):
    """Volume of every overlapping pair of solids (should be empty). Bounding boxes are checked first."""
    items = list(parts.items()) + [(f"COMP_{k}", v) for k, v in env.items()]
    shapes = [(n, w.val(), w.val().BoundingBox()) for n, w in items]
    hits = []
    for i in range(len(shapes)):
        for j in range(i + 1, len(shapes)):
            (na, a, ba), (nb, b, bb) = shapes[i], shapes[j]
            if na.startswith("COMP_") and nb.startswith("COMP_") and group_of(na) == group_of(nb):
                continue                                                  # pieces of the same component
            if ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin or ba.zmax < bb.zmin or bb.zmax < ba.zmin:
                continue
            v = a.intersect(b).Volume() / 1000.0
            if v > tol_cm3:
                hits.append((na, nb, round(v, 3)))
    return hits


def main():
    os.makedirs(OUT, exist_ok=True)
    parts, env = build()
    asm = cq.Assembly(name="gp36_pod_preliminary")
    for name, wp in parts.items():
        asm.add(wp, name=name, color=cq.Color("orange" if name == "tower" else "gray" if name == "adapter_plate" else "steelblue"))
        cq.exporters.export(wp, os.path.join(OUT, f"{name}.stl"), tolerance=0.05, angularTolerance=0.2)
        cq.exporters.export(wp, os.path.join(OUT, f"{name}.step"))
    os.makedirs(os.path.join(OUT, "components"), exist_ok=True)
    groups = {}
    for name, wp in env.items():
        groups.setdefault(group_of(name), []).append((name, wp))
    for g, items in groups.items():
        sub = cq.Assembly(name=f"COMP_{g}")
        for name, wp in items:
            sub.add(wp, name=(name.split("__")[1] if "__" in name else name), color=cq.Color(*color_of(name)))
        asm.add(sub)
        cq.exporters.export(cq.Workplane("XY").add(cq.Compound.makeCompound([w.val() for _, w in items])),
                            os.path.join(OUT, "components", f"{g}.step"))
    asm.save(os.path.join(OUT, "gp36_pod_preliminary_assembly.step"))
    # Preview images: run render_views.py (shaded, Z up).
    report = {}
    for name, wp in parts.items():
        v = wp.val().Volume() / 1000.0
        bb = wp.val().BoundingBox()
        report[name] = {"volume_cm3": round(v, 1), "pla_mass_100pct_infill_g": round(v * 1.24, 1),
                        "bbox_mm": [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)]}
    hits = interference(parts, env)
    with open(os.path.join(OUT, "parts_report.json"), "w") as f:
        json.dump({"params": PARAMS, "assumptions": ASSUMPTIONS, "parts": report, "interferences_cm3": hits}, f, indent=2)
    print(json.dumps({"parts": report, "interferences_cm3": hits}, indent=1))


if __name__ == "__main__":
    main()
