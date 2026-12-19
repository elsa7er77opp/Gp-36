"""pod_v5_1.py - PRELIMINARY pod v5.1: self-powered pod (2S 18650 + BMS + switch + fuse + charge jack + one keyed
vehicle connector), L298N removed (motor driver moves to each vehicle), and two tube-frame guides (B1 U-bolt + V-saddle,
B2 sleeve clamp). 2026-11-26. Owner decisions: PROMPT_CAD_V5_1_POWER.md, PROMPT_TUBE_GUIDES.md.

Imports the UNCHANGED v4 model (../cad_v4/pod_cad.py) and v5 interface (../cad_v5/pod_interface_v5.py); never edits them.
Sensor positions and angles are unchanged (camera pivot 160 mm above the plate bottom / deck + 175 mm, tilt arcs,
TF-Luna, HC-SR04 yaw). ALL component envelopes are ASSUMED or web-sourced (see ENV_SRC); nothing has been measured.
Axes as v4: X forward, Y left, Z up, origin = centre of the plate bottom face.
Run with the CadQuery venv:  %USERPROFILE%\\.venvs\\gp36_cad28\\Scripts\\python pod_v5_1.py  -> out/
"""
import json
import math
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad_v4"))
sys.path.insert(0, os.path.join(HERE, "..", "cad_v5"))
import cadquery as cq  # noqa: E402
import components as C  # noqa: E402

C.CACHE = os.path.join(HERE, "..", "cad_v5", "_vendor_cache")      # reuse v5 cache, never write into cad_v4
import pod_cad as V4  # noqa: E402
import pod_interface_v5 as V5  # noqa: E402

V5.V4_COMPONENTS.CACHE = C.CACHE
OUT = os.path.join(HERE, "out")
BED = V5.BED
PLA = 1.24          # g/cm3, PLA (same factor as v4/v5 reports)
T = V4.PARAMS["plate_t"]

# ---------------------------------------------------------------- component envelopes (L x W x H, mm) and masses (g)
ENV_SRC = {
    "battery_holder_2x18650": {"size": "77 x 41 x 21", "mass_g": 20.0, "src": "size: project BOM (pod_cad.py ASSUMPTIONS 'battery'); holder mass ASSUMED"},
    "cell_18650": {"size": "dia 18.4 x 65", "mass_g": 45.0, "src": "Samsung ICR18650-26J spec v2.0: 45.0 g max, 18.4 x 65.0 mm max (copy on e2e.ti.com); rev 2020 says 46 g max -> 46 used in the upper bound"},
    "bms_2s": {"size": "46.7 x 23 x 3.15", "mass_g": 5.0, "src": "HX-2S-JH20 2S 10A listing (largest common 2S board found; other HX-2S boards 18-41 mm); mass ASSUMED"},
    "rocker_switch": {"size": "cutout 21.2 x 15.0, bezel 24 x 17 x 8, body depth 20", "mass_g": 5.0, "src": "cutout: LCSC KCD1 guide (secondary source, verify with the bought part); bezel/body/mass ASSUMED"},
    "fuse_holder_5x20": {"size": "panel hole 12.5, cap dia 16 x 15, body dia 12 x 35", "mass_g": 8.0, "src": "ASSUMED generic 5x20 panel holder (no maker cutout found; Littelfuse 345 drawing not read)"},
    "dc_jack_5521": {"size": "panel hole 11, nut dia 14 x 3, body dia 11 x 15", "mass_g": 4.0, "src": "ASSUMED (DC-022 class 5.5 x 2.1 jack; no maker cutout found)"},
    "connector_gx20_12": {"size": "panel hole 20.2, flange/nut dia 26 x 4, body dia 20 x 25", "mass_g": 25.0, "src": "ASSUMED GX20 12-pin receptacle (shell size 20, Elecbee listing; thread 19-20 mm per Renhotec; no cutout drawing found)"},
    "lm2596": {"size": "43 x 21 x 14", "mass_g": 10.5, "src": "v4 components.py / AZ-Delivery datasheet (checks.json)"},
}
I51 = {
    "battery": {"cx": -29.5, "cy": 0.0, "lx": 41.0, "ly": 77.0, "h": 21.0, "fit": 0.3},
    "cradle_floor": 2.0, "cradle_wall": 3.0, "cradle_wall_h": 12.0, "cradle_end_x": (-43.0, -15.0),
    "perfboard_standoff": 30.0,                  # v4: 12 mm; raised so the battery + strap fit under the perfboard
    "lm2596": {"cx": -62.0, "cy": 30.0, "rot": 90.0, "standoff": 5.0},
    "bms_tray": {"x0": -85.0, "x1": -58.0, "y0": -57.5, "y1": -7.8, "h": 6.0, "wall": 1.5},
    "panel": {"x0": -97.0, "t": 3.0, "y": 54.0, "z1": 64.0, "base_x1": -85.0, "base_t": 3.0, "screws": ((-91.0, 46.0), (-91.0, -46.0))},
    # rear-face items (y, z) on the panel; z from the plate bottom
    "conn": (-36.0, 24.0), "jack": (-1.0, 20.0), "switch": (36.0, 20.0), "fuse": (14.0, 52.0),
}
FINGER_MM = 15.0


def bx(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0).translate(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def xcyl(r, x0, x1, y, z):
    return cq.Workplane("YZ").center(y, z).circle(r).extrude(x1 - x0).translate((x0, 0, 0))


# ---------------------------------------------------------------- printed parts (pod side)
def plate_v5_1(p):
    """v5 plate (v4 plate + rails) + new holes. Former L298N / LM2596 slots stay as unused holes (harmless)."""
    pl, tip = V5.plate_v5(p)
    holes = []
    lm = I51["lm2596"]
    for dx, dy in ((-15.24, 8.25), (15.24, -8.25)):              # LM2596 diagonal holes, rotated 90 deg
        a = math.radians(lm["rot"])
        holes.append((lm["cx"] + dx * math.cos(a) - dy * math.sin(a), lm["cy"] + dx * math.sin(a) + dy * math.cos(a)))
    for x in (-44.0, -15.0):                                       # battery cradle: 4 x M3, between the rails
        for y in (-15.0, 15.0):
            holes.append((x, y))
    holes += [(-80.0, -15.0), (-63.0, -50.0)]                      # BMS tray: 2 x M3
    holes += list(I51["panel"]["screws"])                          # power panel: 2 x M3
    for x, y in holes:
        pl = V4.zcut(pl, x, y, 3.4)
    return pl, tip, holes


def battery_cradle():
    b, f = I51["battery"], I51["cradle_floor"]
    hx, hy = b["lx"] / 2 + b["fit"], b["ly"] / 2 + b["fit"]
    floor = bx(b["cx"] - hx, b["cx"] + hx, -hy, hy, T, T + f)
    lips = bx(b["cx"] - hx - 1.6, b["cx"] - hx, -7.5, 7.5, T, T + f + 4).union(
        bx(b["cx"] + hx, b["cx"] + hx + 1.6, -7.5, 7.5, T, T + f + 4))         # low X lips (y +-7.5: clear of the LM2596 board)
    cr = floor.union(lips)
    x0, x1 = I51["cradle_end_x"]
    for s in (-1, 1):
        y0, y1 = (hy, hy + I51["cradle_wall"]) if s > 0 else (-hy - I51["cradle_wall"], -hy)
        wall = bx(x0, x1, y0, y1, T, T + f + I51["cradle_wall_h"])
        loop_y0, loop_y1 = (y1, y1 + 3.5) if s > 0 else (y0 - 3.5, y0)
        loop = bx(x0 + 4, x1 - 4, loop_y0, loop_y1, T, T + 6).cut(bx(x0 + 7, x1 - 7, loop_y0 - 1, loop_y1 + 1, T, T + 3.5))
        cr = cr.union(wall).union(loop)                           # strap loop: 15 mm hook-and-loop strap over the cells
    for x in (-44.0, -15.0):
        for y in (-15.0, 15.0):
            cr = V4.zcut(cr, x, y, 3.4)
    return cr


def bms_tray():
    t = I51["bms_tray"]
    w = t["wall"]
    tr = bx(t["x0"], t["x1"], t["y0"], t["y1"], T, T + t["h"])
    tr = tr.cut(bx(t["x0"] + w, t["x1"] - w, t["y0"] + w, t["y1"] - w, T + 1.5, T + t["h"] + 1))
    tr = tr.cut(bx(t["x1"] - w - 1, t["x1"] + 1, -30, -15, T + 1.5, T + t["h"] + 1))   # wire exit
    for x, y in ((-80.0, -15.0), (-63.0, -50.0)):
        tr = V4.zcut(tr, x, y, 3.4)
    return tr


def panel_face_cut(y, z, kind):
    x0 = I51["panel"]["x0"] - 1
    if kind == "switch":
        return bx(x0, x0 + I51["panel"]["t"] + 2, y - 10.6, y + 10.6, z - 7.5, z + 7.5)
    d = {"conn": 20.2, "jack": 11.0, "fuse": 12.5}[kind]
    return xcyl(d / 2, x0, x0 + I51["panel"]["t"] + 2, y, z)


def power_panel():
    pn = I51["panel"]
    x0, x1 = pn["x0"], pn["x0"] + pn["t"]
    wall = bx(x0, x1, -pn["y"], pn["y"], T, pn["z1"]).edges("|X").fillet(3)
    base = bx(x0, pn["base_x1"], -pn["y"], pn["y"], T, T + pn["base_t"])
    gus = [bx(x1, x1 + 8, y - 1.5, y + 1.5, T, T + 20) for y in (-52.5, 52.5, 6.0)]
    p = wall.union(base)
    for g in gus:
        p = p.union(g)
    for k in ("conn", "jack", "switch", "fuse"):
        p = p.cut(panel_face_cut(*I51[k], k))
    for x, y in pn["screws"]:
        p = V4.zcut(p, x, y, 3.4)
    return p


# ---------------------------------------------------------------- envelopes (pod side, new)
def new_envelopes():
    env = {}
    b = I51["battery"]
    z0 = T + I51["cradle_floor"]
    env["battery_holder_2x18650"] = bx(b["cx"] - b["lx"] / 2, b["cx"] + b["lx"] / 2, -b["ly"] / 2, b["ly"] / 2, z0, z0 + b["h"])
    env["strap_15mm"] = bx(-38.0, -23.0, -b["ly"] / 2 - 7.5, b["ly"] / 2 + 7.5, z0 + b["h"], z0 + b["h"] + 1.5)
    t = I51["bms_tray"]
    env["bms_2s"] = bx(-82.0, -61.0, -55.0, -8.3 - 1.5, T + 1.5, T + 1.5 + 3.15)    # 46.7 x 23 board laid in the tray
    x0, x1 = I51["panel"]["x0"], I51["panel"]["x0"] + I51["panel"]["t"]
    y, z = I51["conn"]
    env["connector_gx20_12"] = xcyl(10.0, x1, x1 + 25, y, z).union(xcyl(13.0, x0 - 4, x0, y, z))
    y, z = I51["jack"]
    env["dc_jack_5521"] = xcyl(5.5, x1, x1 + 15, y, z).union(xcyl(7.0, x0 - 3, x0, y, z))
    y, z = I51["fuse"]
    env["fuse_holder_5x20"] = xcyl(6.0, x1, x1 + 35, y, z).union(xcyl(8.0, x0 - 15, x0, y, z))
    y, z = I51["switch"]
    env["rocker_switch"] = bx(x1, x1 + 20, y - 10.5, y + 10.5, z - 7.4, z + 7.4).union(bx(x0 - 8, x0, y - 12, y + 12, z - 8.5, z + 8.5))
    return env


def pod_envelopes(p):
    """v4 envelopes, minus the L298N, with the perfboard stack raised and the LM2596 moved (rotated 90 deg)."""
    env = V4.envelopes(p)
    dz = I51["perfboard_standoff"] - 12.0
    lay = V4.layout(p)
    cx, cy = lay["perfboard"]
    for k in [k for k in env if k.startswith(("l298n", "standoff_l298n", "lm2596", "standoff_lm2596", "standoff_pb_"))]:
        del env[k]
    for k in [k for k in env if k.startswith(("perfboard_7x9", "devkit_headers", "esp32_devkit_v1", "cap_1000uF", "screw_terminal"))]:
        env[k] = env[k].translate((0, 0, dz))
    for i, (dx, dy) in enumerate(((-32, -42), (-32, 42), (32, -42), (32, 42))):
        env[f"standoff_pb30_{i}"] = C.standoff(I51["perfboard_standoff"]).translate((cx + dx, cy + dy, T))
    lm = I51["lm2596"]
    env["lm2596"] = C.lm2596().rotate((0, 0, 0), (0, 0, 1), lm["rot"]).translate((lm["cx"], lm["cy"], T + lm["standoff"]))
    a = math.radians(lm["rot"])
    for i, (dx, dy) in enumerate(((-15.24, 8.25), (15.24, -8.25))):
        x, y = lm["cx"] + dx * math.cos(a) - dy * math.sin(a), lm["cy"] + dx * math.sin(a) + dy * math.cos(a)
        env[f"standoff_lm2596_5mm_{i}"] = C.standoff(lm["standoff"]).translate((x, y, T))
    return V4.flatten(env)


# ---------------------------------------------------------------- tube guides (vehicle side)
G = {"len": V5.I["guide_len"], "fw": V5.I["front_wall"], "half_in": 29.0, "half_out": 29.0,
     # B1
     "v_apex": -11.2, "v_depth": 13.4, "pad": 1.5, "ubolt_y": 21.0, "ubolt_hole": 6.6, "cb_d": 11.6, "cb_depth": 8.0,
     "ubolt_dx": 25.0,
     # B2
     "bore": 38.2, "z_c": -28.0, "gap": 1.0, "clamp_len": 40.0, "pin_y": 23.0, "pin_dz": -9.0, "pin_r": 5.0,
     "b2_half_out": 31.0, "bolt_y": 24.0, "bolt_hole": 5.5, "head_cb": 9.5, "head_cb_depth": 6.0, "nut_cb": 9.5,
     "sleeves": (20, 22, 25, 27, 30, 32, 35), "sleeve_fit": 0.2, "sleeve_slit": 2.0}


def guide_x():
    x1 = V5.I["rail_x1"] + G["fw"]
    x0 = V5.I["rail_x1"] - (G["len"] - G["fw"])
    return x0, x1


def groove_block(side, z_bottom, half_in, half_out):
    """Guide body with the v5 dovetail groove, front stop and M3 lock (same as v5), in guide-local z (top = 0)."""
    x0, x1 = guide_x()
    yc = side * V5.I["rail_y"]
    y_out, y_in = yc + side * half_out, yc - side * half_in
    blk = bx(x0, x1, min(y_out, y_in), max(y_out, y_in), z_bottom, 0).edges("|Z").fillet(3)
    pts, _ = V5.profile(grow=V5.I["clear"])
    groove = cq.Workplane("YZ").polyline(pts).close().extrude((x1 - G["fw"]) - x0 + 5).translate((x0 - 5, yc, 0))
    blk = blk.cut(groove)
    zl = -V5.I["height"] / 2
    d = (0, -side, 0)
    blk = blk.cut(cq.Workplane("XY").add(cq.Solid.makeCylinder(V5.I["lock_d"] / 2, half_out + 1, cq.Vector(V5.I["lock_x"], y_out + side, zl), cq.Vector(*d))))
    blk = blk.cut(cq.Workplane("XY").add(cq.Solid.makeCylinder(V5.I["insert_d"] / 2, V5.I["insert_depth"] + 1, cq.Vector(V5.I["lock_x"], y_out + side, zl), cq.Vector(*d))))
    return blk


def v_prism(yc, apex, depth, grow, x0, x1):
    """90-deg V opening downwards. grow > 0 offsets both faces outward (normal) by grow."""
    a = apex + grow * math.sqrt(2)
    h = depth + grow * math.sqrt(2) + 5
    pts = [(yc, a), (yc + h, a - h), (yc - h, a - h)]
    return cq.Workplane("YZ").polyline(pts).close().extrude(x1 - x0 + 2).translate((x0 - 1, 0, 0))


def guide_b1(side):
    x0, x1 = guide_x()
    yc = side * V5.I["rail_y"]
    zb = G["v_apex"] - G["v_depth"]
    blk = groove_block(side, zb, G["half_in"], G["half_out"])
    blk = blk.cut(v_prism(yc, G["v_apex"], G["v_depth"], G["pad"], x0, x1))          # V-saddle with 1.5 mm pad recess
    for xu in (x0 + G["ubolt_dx"], x1 - G["fw"] - G["ubolt_dx"]):
        for s in (-1, 1):
            y = yc + s * G["ubolt_y"]
            blk = blk.cut(cq.Workplane("XY").center(xu, y).circle(G["ubolt_hole"] / 2).extrude(80, both=True))
            blk = blk.cut(cq.Workplane("XY").workplane(offset=-G["cb_depth"]).center(xu, y).circle(G["cb_d"] / 2).extrude(G["cb_depth"] + 1))
    return blk.translate((0, 0, -V5.I["neck"]))


def b1_tube_center_z(D):
    return G["v_apex"] - (D / 2) * math.sqrt(2) - V5.I["neck"]


def ubolt_env(side, D):
    """M6 U-bolt envelope (ASSUMED: leg centres 42 mm, inner width 36, rod 6), bow under the tube, nut + washer in the counterbore."""
    x0, x1 = guide_x()
    yc = side * V5.I["rail_y"]
    zc = b1_tube_center_z(D)
    out = None
    for xu in (x0 + G["ubolt_dx"], x1 - G["fw"] - G["ubolt_dx"]):
        legs = None
        for s in (-1, 1):
            leg = cq.Workplane("XY").workplane(offset=zc).center(xu, yc + s * G["ubolt_y"]).circle(3.0).extrude(-V5.I["neck"] - G["cb_depth"] + 6.8 - zc)
            nut = cq.Workplane("XY").workplane(offset=-V5.I["neck"] - G["cb_depth"]).center(xu, yc + s * G["ubolt_y"]).polygon(6, 11.05).extrude(6.8)
            legs = leg.union(nut) if legs is None else legs.union(leg).union(nut)
        bow = (cq.Workplane("YZ").center(yc, zc).circle(G["ubolt_y"] + 3).circle(G["ubolt_y"] - 3).extrude(6).translate((xu - 3, 0, 0))
               .intersect(bx(xu - 4, xu + 4, yc - 40, yc + 40, zc - 40, zc)))
        u = legs.union(bow)
        out = u if out is None else out.union(u)
    return out


def b2_parts(side):
    """Upper half (groove block + hinge knuckles), lower cap, at the middle of the guide. Hinge pin M5 on the inner side,
    one M5 clamp bolt on the outer side = 2 x M5 bolts + nuts. Clamp gap 1 mm at the parting plane."""
    x0, x1 = guide_x()
    yc = side * V5.I["rail_y"]
    zc, r = G["z_c"], G["bore"] / 2
    zp_up, zp_lo = zc + G["gap"] / 2, zc - G["gap"] / 2
    xm = (x0 + x1 - G["fw"]) / 2
    cx0, cx1 = xm - G["clamp_len"] / 2, xm + G["clamp_len"] / 2
    y_in = yc - side * G["half_in"]
    y_out = yc + side * G["b2_half_out"]
    py, pz = yc - side * G["pin_y"], zc + G["pin_dz"]
    up = groove_block(side, zp_up, G["half_in"], G["b2_half_out"])
    cap_bot = zc - r - 3.0
    cap = bx(cx0, cx1, min(y_in, y_out), max(y_in, y_out), cap_bot, zp_lo).edges("|X").fillet(2)
    # hinge (pin along X on the inner side): upper knuckles at both clamp ends, cap knuckle in the middle, 0.5 mm gaps
    k0, k1 = cx0 + 13.0, cx1 - 13.0
    y_web = yc - side * (G["pin_y"] - G["pin_r"])              # inner region starts here (towards the inner face)
    for a, b in ((cx0, k0 - 0.5), (k1 + 0.5, cx1)):
        kn = xcyl(G["pin_r"], a, b, py, pz).union(bx(a, b, min(y_web, y_in), max(y_web, y_in), pz, zp_up + 0.01))
        up = up.union(kn)
    y_clear = yc - side * (G["pin_y"] - G["pin_r"] - 0.5)
    for a, b in ((cx0 - 1, k0), (k1, cx1 + 1)):
        cap = cap.cut(bx(a, b, min(y_clear, y_in) - 1, max(y_clear, y_in) + 1, cap_bot - 1, zp_lo + 1))
    cap = cap.union(xcyl(G["pin_r"], k0, k1, py, pz))
    up = up.cut(xcyl(r, x0 - 1, x1 + 1, yc, zc))
    cap = cap.cut(xcyl(r, x0 - 1, x1 + 1, yc, zc))
    pin = xcyl(G["bolt_hole"] / 2, cx0 - 1, cx1 + 1, py, pz)
    up, cap = up.cut(pin), cap.cut(pin)
    by = yc + side * G["bolt_y"]
    bolt = cq.Workplane("XY").center(xm, by).circle(G["bolt_hole"] / 2).extrude(100, both=True)
    up, cap = up.cut(bolt), cap.cut(bolt)
    up = up.cut(cq.Workplane("XY").workplane(offset=-G["head_cb_depth"]).center(xm, by).circle(G["head_cb"] / 2).extrude(G["head_cb_depth"] + 1))
    cap = cap.cut(cq.Workplane("XY").workplane(offset=cap_bot - 1).center(xm, by).circle(G["nut_cb"] / 2).extrude(5.0))
    # upper half outside the clamp zone: keep only material above the bore top + 4 mm (saves mass), knuckle zone excluded
    keep = bx(x0 - 1, x1 + 1, -999, 999, zc + r - 1e-3, 1).union(bx(cx0, cx1, -999, 999, -999, 999))
    up = up.intersect(keep)
    nz = (0, 0, -V5.I["neck"])
    return up.translate(nz), cap.translate(nz), (cx0, cx1, py, pz - V5.I["neck"], by)


def sleeve(D, side=1, at=None):
    """Split sleeve for tube D: OD = clamp bore, ID = D + fit, 2 mm axial slit at the bottom, length = clamp length."""
    r_o, r_i = G["bore"] / 2, (D + G["sleeve_fit"]) / 2
    s = cq.Workplane("YZ").circle(r_o).circle(r_i).extrude(G["clamp_len"])
    s = s.cut(bx(-1, G["clamp_len"] + 1, -G["sleeve_slit"] / 2, G["sleeve_slit"] / 2, -r_o - 1, -r_i + 0.01))
    if at is None:
        return s
    cx0, yc, zc = at
    return s.translate((cx0, yc, zc))


def dummy_tube(side, D, zc):
    x0, x1 = guide_x()
    return xcyl(D / 2, x0 - 30, x1 + 30, side * V5.I["rail_y"], zc)


# ---------------------------------------------------------------- checks
def solid_report(w, bed=True):
    v = w.val()
    bb = v.BoundingBox()
    r = {"volume_cm3": round(v.Volume() / 1000, 2), "pla_100pct_g": round(v.Volume() / 1000 * PLA, 1),
         "bbox_mm": [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)], "valid": v.isValid(),
         "solids": len(w.solids().vals())}
    if bed:
        r["fits_assumed_bed"] = V5.bed_fit(bb)
    return r


def com_of(items):
    """items: [(mass_g, workplane)] -> mass, centre of mass (uniform density per item)."""
    m = sum(a for a, _ in items)
    c = [0.0, 0.0, 0.0]
    for a, w in items:
        cc = cq.Shape.centerOfMass(w.val()) if w.val().Volume() > 0 else w.val().Center()
        for i, v in enumerate((cc.x, cc.y, cc.z)):
            c[i] += a * v
    return m, [round(v / m, 2) for v in c]


COMP_MASS_V5 = {"tf_luna": 5.0, "hc_sr04_L": 8.7, "hc_sr04_R": 8.7, "l298n": 30.0, "lm2596": 10.5, "mpu6050_L": 1.8,
                "mpu6050_R": 1.8, "esp32_cam": 10.0, "esp32_devkit_v1": 9.6}   # POD_MASS_AND_TOWER_HANDCALC sec. 1 (86.1 g)


def group_shapes(env, prefix):
    ws = [w.val() for k, w in env.items() if V4.group_of(k) == prefix]
    return cq.Workplane("XY").add(cq.Compound.makeCompound(ws)) if ws else None


def fov_check(p, parts_new):
    """Is any vertex of the new parts inside a sensor view cone? Cones (ASSUMED half-angles): camera 33 deg (horizontal,
    conservative for both axes; lens FOV not confirmed), TF-Luna 1 deg (datasheet FOV 2 deg), HC-SR04 15 deg (Elecfreaks
    sheet 'measuring angle 15 deg' used as half-angle, conservative)."""
    lay = V4.layout(p)
    def unit(a_pitch, a_yaw=0.0):
        cp, sp = math.cos(math.radians(a_pitch)), math.sin(math.radians(a_pitch))
        return (cp * math.cos(math.radians(a_yaw)), cp * math.sin(math.radians(a_yaw)), sp)
    sensors = {"camera": ((lay["pivot_x"] + 8, 0, p["cam_h"]), unit(p["cam_tilt"]), 33.0),
               "tf_luna": ((lay["pivot_x"] + 8, 0, p["luna_h"]), unit(p["luna_tilt"]), 1.0)}
    for s, nm in ((1, "L"), (-1, "R")):
        sensors[f"hc_sr04_{nm}"] = ((p["us_x"] + 15, s * p["us_y"], T + p["us_h"]), unit(0, s * p["us_yaw"]), 15.0)
    hits = {}
    for nm, w in parts_new.items():
        vs, _ = w.val().tessellate(0.5)
        for sn, (o, d, half) in sensors.items():
            c = math.cos(math.radians(half))
            n = 0
            for v in vs:
                r = (v.x - o[0], v.y - o[1], v.z - o[2])
                L = math.sqrt(sum(t * t for t in r))
                if L > 1e-6 and sum(a * b for a, b in zip(r, d)) / L > c:
                    n += 1
            if n:
                hits[f"{nm} in {sn}"] = n
    return {"cones_half_angle_deg": {k: v[2] for k, v in sensors.items()}, "vertices_inside": hits}


def access_check():
    """Finger space on the rear face: distance from the switch / jack outline to every other item outline (y, z)."""
    out_r = {"conn": 13.0, "jack": 7.0, "fuse": 8.0}
    def outline(k):
        y, z = I51[k]
        if k == "switch":
            return ("box", y - 12, y + 12, z - 8.5, z + 8.5)
        return ("circ", y, z, out_r[k])
    def dist(a, b):
        def box_of(o):
            return (o[1], o[2], o[3], o[4]) if o[0] == "box" else (o[1] - o[3], o[1] + o[3], o[2] - o[3], o[2] + o[3])
        a0, a1, a2, a3 = box_of(a)
        b0, b1, b2, b3 = box_of(b)
        dy = max(0, max(a0, b0) - min(a1, b1))
        dz = max(0, max(a2, b2) - min(a3, b3))
        return math.hypot(dy, dz)                                # box-to-box distance (circles as their boxes: conservative)
    res = {}
    items = ("conn", "jack", "switch", "fuse")
    for k in ("switch", "jack"):
        d = {o: round(dist(outline(k), outline(o)), 1) for o in items if o != k}
        pn = I51["panel"]
        y, z = I51[k]
        half = 12.0 if k == "switch" else 7.0
        d["panel_top_edge_z"] = round(pn["z1"] - (z + (8.5 if k == "switch" else 7.0)), 1)
        d["panel_side_edge_y"] = round(pn["y"] - (abs(y) + half), 1)
        res[k] = {"min_mm": min(v for kk, v in d.items() if not kk.startswith("panel")), "to": d,
                  "pass_ge_15mm_to_other_items": all(v >= FINGER_MM for kk, v in d.items() if not kk.startswith("panel"))}
    res["note"] = ("Distances on the rear face between protruding outlines (circles taken as their square boxes). Panel edges are "
                   "open space (nothing behind the pod's rear edge), listed for information.")
    return res


def build_pod():
    p = V4.PARAMS
    parts, _ = V4.build(p)
    plate, tip, holes = plate_v5_1(p)
    parts["adapter_plate"] = plate
    parts["battery_cradle"] = battery_cradle()
    parts["bms_tray"] = bms_tray()
    parts["power_panel"] = power_panel()
    env = pod_envelopes(p)
    for k, w in new_envelopes().items():
        env[k] = w
    return p, parts, env, holes


def main():
    os.makedirs(OUT, exist_ok=True)
    p, parts, env, holes = build_pod()
    rep = {"status": "software check of ASSUMED geometry; not measured, not FEA, not printed, not for manufacture",
           "cadquery": cq.__version__, "I51": I51, "guides": G, "env_sources": ENV_SRC, "interference_tol_cm3": 0.001}
    # ---- pod: interference with all envelopes, printed parts
    hits = V4.interference(parts, env, tol_cm3=0.001)
    rep["pod_interferences_cm3"] = hits
    rep["pod_parts"] = {n: solid_report(w) for n, w in parts.items()}
    # ---- guides on dummy tubes, each case: pod parts + env + both guides + tubes (+ U-bolts / sleeves)
    cases = {}
    for D in (20, 35):
        gp = {"guide_B1_L": guide_b1(+1), "guide_B1_R": guide_b1(-1)}
        ge = {f"tube_L_{D}": dummy_tube(+1, D, b1_tube_center_z(D)), f"tube_R_{D}": dummy_tube(-1, D, b1_tube_center_z(D)),
              "ubolts_L": ubolt_env(+1, D), "ubolts_R": ubolt_env(-1, D)}
        allp = dict(parts, **gp)
        cases[f"B1_D{D}"] = {"interferences_cm3": V4.interference(allp, dict(env, **ge), tol_cm3=0.001),
                             "tube_centre_z_mm": round(b1_tube_center_z(D), 2),
                             "contact_below_apex_mm": round(D / 2 * math.sqrt(0.5), 2), "v_depth_mm": G["v_depth"],
                             "rail_vs_groove_cm3": {s: round(V5.overlap(V5.rail(s * V5.I["rail_y"])[0], gp["guide_B1_L" if s > 0 else "guide_B1_R"]), 6) for s in (1, -1)}}
        upL, capL, geoL = b2_parts(+1)
        upR, capR, geoR = b2_parts(-1)
        zc = G["z_c"] - V5.I["neck"]
        gp2 = {"guide_B2_upper_L": upL, "guide_B2_cap_L": capL, "guide_B2_upper_R": upR, "guide_B2_cap_R": capR,
               f"sleeve_{D}_L": sleeve(D, at=(geoL[0], V5.I["rail_y"], zc)), f"sleeve_{D}_R": sleeve(D, at=(geoR[0], -V5.I["rail_y"], zc))}
        ge2 = {f"tube_L_{D}": dummy_tube(+1, D, zc), f"tube_R_{D}": dummy_tube(-1, D, zc)}
        cases[f"B2_D{D}"] = {"interferences_cm3": V4.interference(dict(parts, **gp2), dict(env, **ge2), tol_cm3=0.001),
                             "rail_vs_groove_cm3": {s: round(V5.overlap(V5.rail(s * V5.I["rail_y"])[0], gp2["guide_B2_upper_L" if s > 0 else "guide_B2_upper_R"]), 6) for s in (1, -1)}}
    rep["guide_cases"] = cases
    gparts = {"guide_B1_L": guide_b1(+1), "guide_B1_R": guide_b1(-1)}
    upL, capL, _ = b2_parts(+1)
    upR, capR, _ = b2_parts(-1)
    gparts.update({"guide_B2_upper_L": upL, "guide_B2_cap_L": capL, "guide_B2_upper_R": upR, "guide_B2_cap_R": capR})
    rep["guide_parts"] = {n: solid_report(w) for n, w in gparts.items()}
    rep["guide_parts"].update({f"sleeve_{D}": dict(solid_report(sleeve(D)), wall_mm=round((G["bore"] - D - G["sleeve_fit"]) / 2, 2)) for D in G["sleeves"]})
    rep["guides_below_plate"] = {n: round(w.val().BoundingBox().zmax, 3) for n, w in gparts.items()}
    rep["guide_inner_gap_mm"] = round(2 * (V5.I["rail_y"] - G["half_in"]), 2)
    rep["min_walls_mm"] = {
        "B1_ubolt_hole_to_outer_face": round(G["half_out"] - G["ubolt_y"] - G["ubolt_hole"] / 2, 2),
        "B1_counterbore_to_side_face": round(G["half_in"] - G["ubolt_y"] - G["cb_d"] / 2, 2),
        "B1_ubolt_hole_to_pad_recess_at_bottom": round(G["ubolt_y"] - G["ubolt_hole"] / 2 - (G["v_depth"] + G["pad"] * math.sqrt(2)), 2),
        "B1_groove_floor_to_pad_recess_apex": round(-(V5.I["height"] + V5.I["clear"]) - (G["v_apex"] + G["pad"] * math.sqrt(2)), 2),
        "B2_bore_to_groove_floor": round(-(V5.I["height"] + V5.I["clear"]) - (G["z_c"] + G["bore"] / 2), 2),
        "B2_bolt_hole_to_bore": round(G["bolt_y"] - G["bolt_hole"] / 2 - G["bore"] / 2, 2),
        "B2_head_pocket_to_outer_face": round(G["b2_half_out"] - G["bolt_y"] - G["head_cb"] / 2, 2),
        "B2_pin_hole_to_bore": round(math.hypot(G["pin_y"], G["pin_dz"]) - G["bore"] / 2 - G["bolt_hole"] / 2, 2),
        "B2_pin_knuckle_wall": round(G["pin_r"] - G["bolt_hole"] / 2, 2),
        "B2_knuckle_edge_to_inner_face_info_only": round(G["half_in"] - G["pin_y"] - G["pin_r"], 2),
        "sleeve_wall_at_35": round((G["bore"] - 35 - G["sleeve_fit"]) / 2, 2)}
    # ---- views, access, mass and centre of mass
    new_parts = {k: parts[k] for k in ("battery_cradle", "bms_tray", "power_panel")}
    new_parts.update({k: w for k, w in new_envelopes().items()})
    rep["fov_check"] = fov_check(p, new_parts)
    rep["access_check"] = access_check()
    # mass: printed parts at 100 % PLA (upper bound) + components
    _, env_v5 = V4.build(p)
    def printed(ps):
        return [(w.val().Volume() / 1000 * PLA, w) for w in ps.values()]
    v5p, _ = V4.build(p)
    v5p["adapter_plate"] = V5.plate_v5(p)[0]
    before = printed(v5p)
    for g, m in COMP_MASS_V5.items():
        w = group_shapes(env_v5, g)
        before.append((m, w))
    after = printed(parts)
    for g, m in COMP_MASS_V5.items():
        if g == "l298n":
            continue
        w = group_shapes(env, g)
        after.append((m, w))
    b = I51["battery"]
    after.append((2 * 46.0 + ENV_SRC["battery_holder_2x18650"]["mass_g"], env["battery_holder_2x18650"]))
    for k in ("bms_2s", "rocker_switch", "fuse_holder_5x20", "dc_jack_5521", "connector_gx20_12"):
        after.append((ENV_SRC[k]["mass_g"], env[k]))
    mb, cb = com_of(before)
    ma, ca = com_of(after)
    gmass = {k: round(v.val().Volume() / 1000 * PLA, 1) for k, v in gparts.items()}
    rep["mass_and_com"] = {
        "before_v5_known_items_g": round(mb, 1), "before_com_mm": cb,
        "after_v5_1_known_items_g": round(ma, 1), "after_com_mm": ca,
        "com_height_change_mm": round(ca[2] - cb[2], 2),
        "guide_pair_mass_100pct_g": {"B1": round(gmass["guide_B1_L"] + gmass["guide_B1_R"], 1),
                                     "B2_without_sleeves": round(sum(gmass[k] for k in gmass if k.startswith("guide_B2")), 1)},
        "note": ("Upper bound: printed parts at 100 % PLA infill (1.24 g/cm3); components at sourced or ASSUMED masses (ENV_SRC, "
                 "COMP_MASS_V5); cells at 46 g (2020 spec max). Excluded (not sourced): OLED, perfboard, capacitors, terminals, "
                 "fasteners, wiring, U-bolts. CoM: each item uniform density over its envelope. Not weighed."),
        "R11_pod_le_1kg_known_items": round(ma, 1) <= 1000.0}
    # ---- exports
    for n in ("adapter_plate", "battery_cradle", "bms_tray", "power_panel"):
        cq.exporters.export(parts[n], os.path.join(OUT, n + ".step"))
        cq.exporters.export(parts[n], os.path.join(OUT, n + ".stl"), tolerance=0.05, angularTolerance=0.2)
    for n, w in gparts.items():
        cq.exporters.export(w, os.path.join(OUT, n + ".step"))
        cq.exporters.export(w, os.path.join(OUT, n + ".stl"), tolerance=0.05, angularTolerance=0.2)
    for D in G["sleeves"]:
        cq.exporters.export(sleeve(D), os.path.join(OUT, f"sleeve_B2_{D}mm.stl"), tolerance=0.05, angularTolerance=0.2)
        cq.exporters.export(sleeve(D), os.path.join(OUT, f"sleeve_B2_{D}mm.step"))
    asm = cq.Assembly(name="gp36_pod_v5_1")
    for n, w in parts.items():
        asm.add(w, name=n)
    for n, w in env.items():
        asm.add(w, name="ENV_" + n, color=cq.Color(*V4.color_of(n)) if n in V4.ROLE_OF else None)
    asm.save(os.path.join(OUT, "gp36_pod_v5_1_assembly.step"))
    asm2 = cq.Assembly(name="gp36_tube_guides_v5_1")
    for n, w in gparts.items():
        asm2.add(w, name=n)
    asm2.save(os.path.join(OUT, "gp36_tube_guides_B1_B2.step"))
    rep["exports_reopen_valid"] = {}
    for n in ("adapter_plate", "power_panel", "guide_B1_L", "guide_B2_upper_L", "guide_B2_cap_L"):
        s = cq.importers.importStep(os.path.join(OUT, n + ".step"))
        rep["exports_reopen_valid"][n] = bool(s.val().isValid())
    ok = (not hits and all(c["interferences_cm3"] == [] for c in cases.values())
          and all(r["valid"] and r["solids"] == 1 and r.get("fits_assumed_bed", True) for r in list(rep["pod_parts"].values()) + list(rep["guide_parts"].values()))
          and not rep["fov_check"]["vertices_inside"] and all(v < 0 for v in rep["guides_below_plate"].values())
          and all(rep["access_check"][k]["pass_ge_15mm_to_other_items"] for k in ("switch", "jack")))
    rep["all_checks_pass"] = ok
    with open(os.path.join(OUT, "v5_1_report.json"), "w") as f:
        json.dump(rep, f, indent=1, default=str)
    print(json.dumps({k: rep[k] for k in ("pod_interferences_cm3", "guide_cases", "guides_below_plate", "min_walls_mm",
                                          "fov_check", "access_check", "mass_and_com", "exports_reopen_valid", "all_checks_pass")}, indent=1, default=str))
    bad = {n: r for n, r in list(rep["pod_parts"].items()) + list(rep["guide_parts"].items())
           if not (r["valid"] and r["solids"] == 1 and r.get("fits_assumed_bed", True))}
    print("BAD PARTS:", json.dumps(bad))


if __name__ == "__main__":
    main()
