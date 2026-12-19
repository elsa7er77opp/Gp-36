"""pod_v5_2.py - PRELIMINARY pod v5.2 = v5.1 + fixes D1-D6 of review/plan_W10/CAD_V5_1_DESIGN_REVIEW_2026-11-28.md.
Owner approval: Ahmed, chat 2026-11-28 19:27 ("review the design and fix it"); prompt review/plan_W10/PROMPT_CAD_V5_2_FIXES.md.

Imports the UNCHANGED v4 model (../cad_v4/pod_cad.py), v5 interface (../cad_v5/pod_interface_v5.py) and v5.1 power pod
(../cad_v5_1/pod_v5_1.py); never edits those folders. Sensor parts, positions and angles are unchanged.
ALL component envelopes are ASSUMED or web-sourced (v5.1 ENV_SRC + V52_SRC below); nothing has been measured.
Axes as v4: X forward, Y left, Z up, origin = centre of the plate bottom face. Vehicle-side parts are below z = -5.

  D1 universal tube bridge (printed PETG) + Type A guide pair on top + 4 V-saddles (square-bend M6 U-bolts) that slide
     in two long slots; the bridge turns 90 deg under the guides (second guide-bolt pattern) for tubes across X.
     Aluminium flat-bar variant (2 x 30x5) for spacing beyond the printed bridge.
  D2 vehicle-side walls >= 3.0 mm (measured on the solids, BRepExtrema face distance); B1/B2 dropped (cannot meet it).
  D3 slide-out battery tray through a door in the rear power panel (door 1 x M3 + 1 printed pin).
  D4 perfboard on a printed frame (4 posts 21 mm + floor plate, through-bolted) instead of 30 mm nylon standoffs.
  D5 lighter vehicle-side parts (pockets/ribs); pod mass (R11) and vehicle-adapter mass reported separately.
Run:  %USERPROFILE%\\.venvs\\gp36_cad28\\Scripts\\python pod_v5_2.py   -> out/
"""
import json
import math
import os
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
for d in ("cad_v4", "cad_v5", "cad_v5_1"):
    sys.path.insert(0, os.path.join(HERE, "..", d))
import cadquery as cq  # noqa: E402
import components as C  # noqa: E402

C.CACHE = os.path.join(HERE, "..", "cad_v5", "_vendor_cache")      # reuse v5 cache, never write into cad_v4
import pod_cad as V4  # noqa: E402
import pod_interface_v5 as V5  # noqa: E402
import pod_v5_1 as V51  # noqa: E402

V5.V4_COMPONENTS.CACHE = C.CACHE
OUT = os.path.join(HERE, "out")
BED = V5.BED
PLA = 1.24          # g/cm3 (same factor as v4/v5/v5.1 reports) - pod printed parts
PETG = 1.27         # g/cm3 ASSUMED typical PETG filament density - vehicle-side printed parts
STEEL = 7.85        # g/cm3 steel (hardware estimate = envelope volume x density)
ALU = 2.70          # g/cm3 aluminium 6061
T = V4.PARAMS["plate_t"]
bx, xcyl = V51.bx, V51.xcyl
TOL = 0.001         # interference tolerance cm3
NECK = V5.I["neck"]
RAIL_Y = V5.I["rail_y"]

V52_SRC = {
    "u_bolt_M6_square": "ASSUMED square-bend M6 U-bolt, leg centres 48 mm, flat bottom (inner width 42 mm); "
                        "same envelope = 2 x M6 bolts + 5 mm steel bottom bar. Not sourced, buy to fit.",
    "washer_M6": "DIN 433-like M6 washer OD 11, 1.6 thick (ASSUMED)",
    "nut_M6": "ISO 4032 M6 nut AF 10, 5.2 thick (ASSUMED standard size)",
    "guide_bolt_M6": "M6 low-head bolt, head D10 x 4 (ICD: head height <= 4 mm), ASSUMED",
    "rubber_pad": "1.5 mm rubber strip in the V (density 1.5 g/cm3 ASSUMED)",
    "battery_holder_screws": "2 x M3 through the holder bottom (holder holes ASSUMED 40 mm apart on its centre line - check "
                             "the bought holder; backup: 15 mm hook-and-loop strap)",
    "flat_bar": "6061 aluminium flat bar 30 x 5, length per car (ASSUMED stock size)",
    "petg_density": "1.27 g/cm3 ASSUMED typical",
}

# ======================================================================================= POD SIDE (D3, D4)
P52 = {
    # rear power panel: moved to the plate edge (x -100..-97), taller, battery door opening at the bottom
    "panel": {"x0": -100.0, "t": 3.0, "y": 54.0, "z1": 92.0, "open_y": 43.6, "open_z1": 30.0,
              "foot_x1": -53.5, "foot_y": (43.3, 53.0), "foot_z1": 10.0, "lip_y0": 41.3, "lip_z": (7.6, 9.6),
              "foot_screws": ((-85.0, 48.3), (-65.0, 48.3), (-85.0, -48.3), (-65.0, -48.3)),
              "door_screw": (49.0, 18.0), "door_pin": (-49.0, 18.0), "boss_r": 5.0},
    # rear-face items (y, z) - same four parts as v5.1, moved up to make room for the battery door
    "conn": (-36.0, 48.0), "switch": (36.0, 48.0), "jack": (0.0, 76.0), "fuse": (-36.0, 77.0),
    "door": {"x0": -103.0, "y": 52.0, "z1": 33.0},
    "tray": {"x0": -99.7, "x1": -53.0, "x_tongue": -51.0, "y_floor": 43.0, "y_wall": (38.8, 40.8), "floor_t": 3.2,
             "wall_h": 10.0, "rear_z1": 28.0, "tongue_y": 35.0, "screw_y": 20.0},
    "holder": {"x0": -94.3, "x1": -53.3, "y": 38.5, "h": 21.0},
    "frame": {"posts": ((-47.0, -42.0), (-47.0, 42.0), (17.0, -42.0), (17.0, 42.0)), "post_r": 5.0, "post_top": 25.0,
              "floor": (-50.0, 19.7, -45.0, 45.0), "floor_t": 2.0, "front_flat_x": 19.7, "front_flat_z": 7.5,
              "pass_r": 8.0},
    "lm2596": {"cx": -22.0, "cy": 24.5, "boss_h": 2.5},
    "bms": {"tray": (-45.0, 5.0, -36.0, -9.6), "wall": 1.5, "h": 4.0},
}
PERF_DZ = P52["frame"]["post_top"] - (T + 12.0)        # perfboard stack raised vs v4 (12 mm standoffs) -> 9 mm
FINGER_MM = 15.0


def plate_v5_2(p):
    """v5 plate (v4 plate + rails) + 4 M3 holes for the power-panel feet. v4 slots for the removed L298N/LM2596 stay
    as unused holes. The perfboard frame uses the existing v4 perfboard slots."""
    pl, tip = V5.plate_v5(p)
    for x, y in P52["panel"]["foot_screws"]:
        pl = V4.zcut(pl, x, y, 3.4)
    return pl, tip


def face_cut(y, z, kind, x0):
    if kind == "switch":
        return bx(x0 - 1, x0 + 4, y - 10.6, y + 10.6, z - 7.5, z + 7.5)
    d = {"conn": 20.2, "jack": 11.0, "fuse": 12.5}[kind]
    return xcyl(d / 2, x0 - 1, x0 + 4, y, z)


def power_panel():
    pn = P52["panel"]
    x0, x1 = pn["x0"], pn["x0"] + pn["t"]
    p = bx(x0, x1, -pn["y"], pn["y"], T, pn["z1"]).edges("|X").fillet(3)
    p = p.cut(bx(x0 - 1, x1 + 1, -pn["open_y"], pn["open_y"], T - 1, pn["open_z1"]))      # battery door opening
    fy0, fy1 = pn["foot_y"]
    for s in (-1, 1):
        foot = bx(x1, pn["foot_x1"], min(s * fy0, s * fy1), max(s * fy0, s * fy1), T, pn["foot_z1"])
        lip = bx(x1, pn["foot_x1"], min(s * pn["lip_y0"], s * fy0), max(s * pn["lip_y0"], s * fy0), *pn["lip_z"])
        gus = bx(x1, x1 + 8, min(s * 47.0, s * 50.0), max(s * 47.0, s * 50.0), pn["foot_z1"], 70.0)
        p = p.union(foot).union(lip).union(gus)
    p = p.union(bx(x1, x1 + 8, 13.5, 16.5, pn["open_z1"], 65.0))                         # middle gusset on the lintel
    for (y, z) in (pn["door_screw"], pn["door_pin"]):
        p = p.union(xcyl(pn["boss_r"], x1 - 0.5, x1 + 6, y, z))                          # bosses behind the columns
    y, z = pn["door_screw"]
    p = p.cut(xcyl(2.0, x0 - 1, x1 + 4, y, z))                                           # M3 heat-set insert pilot 4.0 x 7
    y, z = pn["door_pin"]
    p = p.cut(xcyl(2.2, x0 - 1, x1 + 3, y, z))                                           # pin hole 4.4 x 6
    for k in ("conn", "jack", "switch", "fuse"):
        p = p.cut(face_cut(*P52[k], k, x0))
    for x, y in pn["foot_screws"]:
        p = V4.zcut(p, x, y, 3.4)
    return p


def battery_door():
    d, pn = P52["door"], P52["panel"]
    dr = bx(d["x0"], pn["x0"], -d["y"], d["y"], T, d["z1"]).edges("|X").fillet(3)
    for z in (9.0, 14.0, 19.0, 24.0):
        dr = dr.cut(bx(d["x0"] - 1, pn["x0"] + 1, -25, 25, z, z + 2.5))                  # vent slots
    y, z = pn["door_screw"]
    dr = dr.cut(xcyl(1.7, d["x0"] - 1, pn["x0"] + 1, y, z))
    y, z = pn["door_pin"]
    dr = dr.union(xcyl(2.0, pn["x0"] - 0.01, pn["x0"] + 5.0, y, z))                      # printed locating pin 4 x 5
    return dr


def battery_tray():
    t, f = P52["tray"], P52["tray"]["floor_t"]
    zf = T + f
    tr = bx(t["x0"], t["x1"], -t["y_floor"], t["y_floor"], T, zf)
    tr = tr.union(bx(t["x1"] - 0.01, t["x_tongue"], -t["tongue_y"], t["tongue_y"], T, zf + t["wall_h"]))      # front wall
    w0, w1 = t["y_wall"]
    for s in (-1, 1):
        wall = bx(t["x0"], t["x1"], min(s * w0, s * w1), max(s * w0, s * w1), zf - 0.01, zf + t["wall_h"])
        for xc in (-88.0, -74.0, -60.0):
            wall = wall.cut(bx(xc - 6, xc + 6, min(s * (w0 - 1), s * (w1 + 1)), max(s * (w0 - 1), s * (w1 + 1)), zf + 2.5, zf + 7.0))
        tr = tr.union(wall)
    rear = bx(t["x0"], t["x0"] + 2.0, -w1, w1, zf - 0.01, t["rear_z1"])
    rear = rear.cut(bx(t["x0"] - 1, t["x0"] + 3, -12, 12, 17.0, 25.0))                   # finger hole to pull the tray
    rear = rear.cut(bx(t["x0"] - 1, t["x0"] + 3, -36, -20, 10.0, 13.0)).cut(bx(t["x0"] - 1, t["x0"] + 3, 20, 36, 10.0, 13.0))
    tr = tr.union(rear)
    hcx = (P52["holder"]["x0"] + P52["holder"]["x1"]) / 2
    for s in (-1, 1):                                                                    # holder screws: hole + nut pocket
        tr = tr.cut(cq.Workplane("XY").center(hcx, s * t["screw_y"]).circle(1.7).extrude(30, both=True))
        tr = tr.cut(cq.Workplane("XY").workplane(offset=T - 0.5).center(hcx, s * t["screw_y"]).polygon(6, 6.35).extrude(3.1))
    for xc in (-85.0, -63.0):                                                            # floor vents (between the screws)
        tr = tr.cut(bx(xc - 5, xc + 5, -10, 10, T - 1, zf + 1))
    return tr


def pb_frame():
    """Perfboard frame (D4): 4 printed posts (dia 10, top 25 mm above the plate bottom) on a 2 mm floor plate with the
    BMS tray and LM2596 bosses; each post through-bolted with one M3 (plate slot -> post -> perfboard). Front posts
    have a flat at x = 19.7 below z 7.5 to clear the (unchanged) IMU plates."""
    fr = P52["frame"]
    x0, x1, y0, y1 = fr["floor"]
    f = bx(x0, x1, y0, y1, T, T + fr["floor_t"])
    f = f.cut(cq.Workplane("XY").circle(fr["pass_r"]).extrude(40, both=True))           # cable pass-through (0, 0)
    for x, y in fr["posts"]:
        post = cq.Workplane("XY").workplane(offset=T).center(x, y).circle(fr["post_r"]).extrude(fr["post_top"] - T)
        f = f.union(post)
    for x, y in fr["posts"]:
        if x > 0:
            f = f.cut(bx(fr["front_flat_x"], fr["front_flat_x"] + 8, y - 8, y + 8, T - 1, fr["front_flat_z"]))
        f = f.cut(cq.Workplane("XY").center(x, y).circle(1.7).extrude(60, both=True))
    b = P52["bms"]
    bx0, bx1, by0, by1 = b["tray"]
    ring = bx(bx0, bx1, by0, by1, T + fr["floor_t"] - 0.01, T + fr["floor_t"] + b["h"])
    ring = ring.cut(bx(bx0 + b["wall"], bx1 - b["wall"], by0 + b["wall"], by1 - b["wall"], T, T + 20))
    ring = ring.cut(bx(bx1 - 3, bx1 + 1, by0 + 6, by1 - 6, T + fr["floor_t"] + 1.0, T + 20))  # wire exit
    f = f.union(ring)
    for hx, hy in lm_holes():
        f = f.union(cq.Workplane("XY").workplane(offset=T + fr["floor_t"] - 0.01).center(hx, hy).circle(3.0).extrude(P52["lm2596"]["boss_h"]))
        f = f.cut(cq.Workplane("XY").center(hx, hy).circle(1.25).extrude(60, both=True))
    return f


def lm_holes():
    lm = P52["lm2596"]
    return [(lm["cx"] + dx, lm["cy"] + dy) for dx, dy in ((-15.24, 8.25), (15.24, -8.25))]


def pod_envelopes(p):
    """v4 envelopes minus L298N, LM2596 and the 12 mm perfboard standoffs; perfboard stack raised by PERF_DZ; LM2596
    and BMS under the perfboard; v5.1 rear-face parts at the v5.2 positions; battery holder in the tray."""
    env = V4.envelopes(p)
    for k in [k for k in env if k.startswith(("l298n", "standoff_l298n", "lm2596", "standoff_lm2596", "standoff_pb_"))]:
        del env[k]
    for k in [k for k in env if k.startswith(("perfboard_7x9", "devkit_headers", "esp32_devkit_v1", "cap_1000uF", "screw_terminal"))]:
        env[k] = env[k].translate((0, 0, PERF_DZ))
    lm = P52["lm2596"]
    zf = T + P52["frame"]["floor_t"]
    env["lm2596"] = C.lm2596().translate((lm["cx"], lm["cy"], zf + lm["boss_h"]))
    env = V4.flatten(env)
    b = P52["bms"]["tray"]
    env["bms_2s"] = bx(b[0] + 1.65, b[0] + 1.65 + 46.7, b[2] + 1.7, b[2] + 1.7 + 23.0, zf, zf + 3.15)
    h, t = P52["holder"], P52["tray"]
    zh = T + t["floor_t"]
    env["battery_holder_2x18650"] = bx(h["x0"], h["x1"], -h["y"], h["y"], zh, zh + h["h"])
    x0, x1 = P52["panel"]["x0"], P52["panel"]["x0"] + P52["panel"]["t"]
    y, z = P52["conn"]
    env["connector_gx20_12"] = xcyl(10.0, x1, x1 + 25, y, z).union(xcyl(13.0, x0 - 4, x0, y, z))
    y, z = P52["jack"]
    env["dc_jack_5521"] = xcyl(5.5, x1, x1 + 15, y, z).union(xcyl(7.0, x0 - 3, x0, y, z))
    y, z = P52["fuse"]
    env["fuse_holder_5x20"] = xcyl(6.0, x1, x1 + 35, y, z).union(xcyl(8.0, x0 - 15, x0, y, z))
    y, z = P52["switch"]
    env["rocker_switch"] = bx(x1, x1 + 20, y - 10.5, y + 10.5, z - 7.4, z + 7.4).union(bx(x0 - 8, x0, y - 12, y + 12, z - 8.5, z + 8.5))
    # fasteners of the new parts (for the clearance checks)
    y, z = P52["panel"]["door_screw"]
    d0 = P52["door"]["x0"]
    env["screw_M3x10_door"] = xcyl(2.75, d0 - 3, d0, y, z).union(xcyl(1.5, d0 - 0.01, d0 + 10, y, z))
    for i, (x, y) in enumerate(P52["panel"]["foot_screws"]):
        env[f"screw_M3x10_panelfoot_{i}"] = cq.Workplane("XY").workplane(offset=P52["panel"]["foot_z1"]).center(x, y).circle(2.75).extrude(2.4)
        env[f"nut_M3_panelfoot_{i}"] = cq.Workplane("XY").workplane(offset=-2.4).center(x, y).polygon(6, 6.35).extrude(2.4)
    for i, (x, y) in enumerate(P52["frame"]["posts"]):
        env[f"screw_M3x30_frame_{i}_head"] = cq.Workplane("XY").workplane(offset=-2.4).center(x, y).circle(2.75).extrude(2.4)
        env[f"nut_M3_frame_{i}_top"] = cq.Workplane("XY").workplane(offset=P52["frame"]["post_top"] + 1.6).center(x, y).polygon(6, 6.35).extrude(2.4)
    return env


def build_pod():
    p = V4.PARAMS
    parts, _ = V4.build(p)
    plate, tip = plate_v5_2(p)
    parts["adapter_plate"] = plate
    parts["power_panel"] = power_panel()
    parts["battery_door"] = battery_door()
    parts["battery_tray"] = battery_tray()
    parts["pb_frame"] = pb_frame()
    env = pod_envelopes(p)
    return p, parts, env


# ======================================================================================= VEHICLE SIDE (D1, D2, D5)
# ---- Type A guide v5.2 (D2): wider outer wall, lock lower, bottom pockets. Groove, rails, front stop as v5.
GA = {"len": 150.0, "fw": 10.0, "h": 10.0, "half_in": 25.0, "half_out": 29.0, "bolt_off": 19.0, "slot_l": 18.0,
      "slot_w": 6.6, "pocket_w": 13.0, "pocket_l": 24.0, "pocket_d": 4.0, "lock_x": 25.0, "lock_z": -5.0,
      "lock_d": 3.4, "insert_d": 4.0, "insert_depth": 6.0, "slot_x_off": 15.0,
      "bot_pocket_y": (13.5, 25.5, 13.5, 21.5), "bot_pocket_x": ((-20.0, 18.0), (32.0, 70.0)), "bot_pocket_top": -5.5}


def guide_x():
    return V5.I["rail_x1"] - (GA["len"] - GA["fw"]), V5.I["rail_x1"] + GA["fw"]


def guide_slot_xy(side):
    x0, x1 = guide_x()
    return [(x0 + GA["slot_x_off"], side * (RAIL_Y + GA["bolt_off"])), (x1 - GA["slot_x_off"], side * (RAIL_Y + GA["bolt_off"]))]


def guide_a_tools(side):
    """Cutting tools of the bolt/insert features (guide-local z, top = 0) - used for the cut and the D2 wall check."""
    x0, x1 = guide_x()
    yc = side * RAIL_Y
    y_out = yc + side * GA["half_out"]
    tools = {}
    for i, (x, y) in enumerate(guide_slot_xy(side)):
        slot = cq.Workplane("XY").center(x, y).slot2D(GA["slot_l"], GA["slot_w"], 0).extrude(60, both=True)
        pk = cq.Workplane("XY").workplane(offset=-GA["pocket_d"]).center(x, y).slot2D(GA["pocket_l"], GA["pocket_w"], 0).extrude(GA["pocket_d"] + 1)
        tools[f"M6_slot_and_head_pocket_{i}"] = slot.union(pk)
    d = (0, -side, 0)
    lock = cq.Workplane("XY").add(cq.Solid.makeCylinder(GA["lock_d"] / 2, GA["half_out"] + 1, cq.Vector(GA["lock_x"], y_out + side, GA["lock_z"]), cq.Vector(*d)))
    pilot = cq.Workplane("XY").add(cq.Solid.makeCylinder(GA["insert_d"] / 2, GA["insert_depth"] + 1, cq.Vector(GA["lock_x"], y_out + side, GA["lock_z"]), cq.Vector(*d)))
    tools["M3_lock_and_insert_pilot"] = lock.union(pilot)
    return tools


def guide_a_local(side):
    x0, x1 = guide_x()
    yc = side * RAIL_Y
    y_out, y_in = yc + side * GA["half_out"], yc - side * GA["half_in"]
    blk = bx(x0, x1, min(y_out, y_in), max(y_out, y_in), -GA["h"], 0).edges("|Z").fillet(3)
    pts, _ = V5.profile(grow=V5.I["clear"])
    blk = blk.cut(cq.Workplane("YZ").polyline(pts).close().extrude((x1 - GA["fw"]) - x0 + 5).translate((x0 - 5, yc, 0)))
    for t in guide_a_tools(side).values():
        blk = blk.cut(t)
    o0, o1, i0, i1 = GA["bot_pocket_y"]
    for xa, xb in GA["bot_pocket_x"]:                                                   # D5 lightening pockets (bottom)
        for a, b in ((o0, o1), (-i1, -i0)):
            ya, yb = yc + side * a, yc + side * b
            blk = blk.cut(bx(xa, xb, min(ya, yb), max(ya, yb), -GA["h"] - 1, GA["bot_pocket_top"]))
    return blk


def guide_a(side):
    return guide_a_local(side).translate((0, 0, -NECK))


GUIDE_TOP = -NECK
GUIDE_BOT = -NECK - GA["h"]                       # -15: deck / bridge top


def guide_bolt_env(side):
    """M6 low-head bolts in the guide slots (head D10 x 4 in the 4 mm pocket), shank down to below the bridge nut."""
    out = {}
    for i, (x, y) in enumerate(guide_slot_xy(side)):
        head = cq.Workplane("XY").workplane(offset=GUIDE_TOP - GA["pocket_d"]).center(x, y).circle(5.0).extrude(GA["pocket_d"])
        shank = cq.Workplane("XY").workplane(offset=BR["boss_z0"] + 0.3).center(x, y).circle(3.0).extrude(GUIDE_TOP - GA["pocket_d"] - BR["boss_z0"] - 0.3 + 0.01)
        out[f"bolt_M6_guide_{'L' if side > 0 else 'R'}{i}"] = head.union(shank)
    return out


# ---- universal tube bridge (bridge frame = pod frame in the 0 deg pose)
BR = {"x0": -82.0, "x1": 132.0, "y": 105.0, "top": GUIDE_BOT, "bot": -32.0, "band_top": -24.0, "band_x": (-50.0, 100.0),
      "slot_x": (-66.0, 116.0), "slot_w": 6.6, "slot_end": 97.0, "skin": 3.0, "rim": 6.0,
      "ribs_x": (25.0,), "ribs_y": (0.0, 30.0, -30.0), "rib_w": 4.0, "rib_bot": -27.0, "window_y": (79.0, 99.0),
      "boss_r": 9.5, "boss_z0": -25.0, "bolt_d": 6.6, "hex_af": 10.4, "hex_depth": 6.5, "pose_centre": (25.0, 0.0),
      "fillet": 8.0}


def bridge_boss_sets():
    """Set A: guide bolts in the 0 deg pose (= guide slot centres). Set B: same pod points with the bridge turned +90 deg
    about (25, 0): p = (25 + yq, 25 - xq)."""
    q = guide_slot_xy(1) + guide_slot_xy(-1)
    cx, cy = BR["pose_centre"]
    a = [(x, y) for x, y in q]
    b = [(cx + (y - cy), cy - (x - cx)) for x, y in q]
    return a, b


def bridge_tools():
    t = {}
    for i, x in enumerate(BR["slot_x"]):
        t[f"saddle_slot_{i}"] = cq.Workplane("XY").center(x, 0).slot2D(2 * BR["slot_end"], BR["slot_w"], 90).extrude(80, both=True)
    a, b = bridge_boss_sets()
    for nm, pts in (("A", a), ("B", b)):
        for i, (x, y) in enumerate(pts):
            hole = cq.Workplane("XY").center(x, y).circle(BR["bolt_d"] / 2).extrude(80, both=True)
            hexp = cq.Workplane("XY").workplane(offset=BR["boss_z0"] - 1).center(x, y).polygon(6, BR["hex_af"] / math.cos(math.pi / 6)).extrude(BR["hex_depth"] + 1)
            if nm == "B":                       # pre-turned -90 deg so the flats match the nuts when the bridge is turned +90
                hexp = hexp.rotate((x, y, 0), (x, y, 1), -90)
            t[f"guide_bolt_{nm}{i}"] = hole.union(hexp)
    return t


def bridge():
    b = BR
    br = bx(b["x0"], b["x1"], -b["y"], b["y"], b["bot"], b["top"]).edges("|Z").fillet(b["fillet"])
    xa, xb = b["band_x"]
    br = br.cut(bx(b["x0"] - 1, xa, -b["y"] - 1, b["y"] + 1, b["band_top"], b["top"] + 1))      # stepped end bands
    br = br.cut(bx(xb, b["x1"] + 1, -b["y"] - 1, b["y"] + 1, b["band_top"], b["top"] + 1))
    # D5: pockets from below in the main section, leaving a 3 mm skin, a 6 mm rim and ribs
    pk = bx(xa + b["rim"], xb - b["rim"], -b["y"] + b["rim"], b["y"] - b["rim"], b["bot"] - 1, b["top"] - b["skin"])
    for x in b["ribs_x"]:
        pk = pk.cut(bx(x - b["rib_w"] / 2, x + b["rib_w"] / 2, -200, 200, -100, 100))
    for y in b["ribs_y"]:
        pk = pk.cut(bx(-200, 200, y - b["rib_w"] / 2, y + b["rib_w"] / 2, -100, 100))
    br = br.cut(pk)
    br = br.cut(bx(xa + b["rim"], xb - b["rim"], -b["y"] - 1, b["y"] + 1, b["bot"] - 1, b["rib_bot"]))   # ribs/rim 12 deep
    wy0, wy1 = b["window_y"]
    for s in (-1, 1):                                       # skin windows outside both guide footprints (0 and 90 deg)
        br = br.cut(bx(xa + b["rim"], xb - b["rim"], min(s * wy0, s * wy1), max(s * wy0, s * wy1), -100, 100))
    a, bb = bridge_boss_sets()
    for x, y in a + bb:
        br = br.union(cq.Workplane("XY").workplane(offset=b["boss_z0"]).center(x, y).circle(b["boss_r"]).extrude(b["top"] - b["skin"] - b["boss_z0"] + 0.01))
    for t in bridge_tools().values():
        br = br.cut(t)
    return br


def bridge_crossed_slots_demo():
    """Rejected layout (for the record): add a second slot pair along X (y = +-66) crossing the first one. Returns the
    number of solids - more than 1 means the slots cut the plate into separate pieces."""
    br = bridge()
    for y in (-66.0, 66.0):
        br = br.cut(cq.Workplane("XY").center(25, y).slot2D(2 * 103.0, BR["slot_w"], 0).extrude(80, both=True))
    return len(br.solids().vals())


# ---- V-saddle (from B1: 90 deg V, 1.5 mm rubber pad, M6 U-bolt legs in two side grooves). Local: tube along X,
#      saddle top z = 0, centre y = 0.
SD = {"L": 30.0, "half_w": 24.0, "H": 19.5, "cut_apex": -3.5, "pad": 1.5, "groove_r": 3.3, "leg_y": 24.0, "leg_r": 3.0}
PAD_APEX = SD["cut_apex"] - SD["pad"] * math.sqrt(2)


def v_solid(apex, x0, x1, depth=60.0):
    pts = [(0, apex), (depth, apex - depth), (-depth, apex - depth)]
    return cq.Workplane("YZ").polyline(pts).close().extrude(x1 - x0).translate((x0, 0, 0))


def saddle_tools():
    return {f"U_bolt_leg_groove_{'p' if s > 0 else 'n'}": cq.Workplane("XY").center(0, s * SD["leg_y"]).circle(SD["groove_r"]).extrude(80, both=True)
            for s in (1, -1)}


def saddle_local():
    L, hw = SD["L"], SD["half_w"]
    s = bx(-L / 2, L / 2, -hw, hw, -SD["H"], 0)
    s = s.cut(v_solid(SD["cut_apex"], -L / 2 - 1, L / 2 + 1))
    for t in saddle_tools().values():
        s = s.cut(t)
    return s


def pad_local(half):
    L = SD["L"]
    reg = bx(-L / 2, L / 2, 0 if half > 0 else -SD["half_w"], SD["half_w"] if half > 0 else 0, -SD["H"], 0)
    return v_solid(SD["cut_apex"], -L / 2, L / 2).intersect(reg).cut(v_solid(PAD_APEX, -L / 2 - 1, L / 2 + 1))


def tube_zc_local(D):
    return PAD_APEX - (D / 2) * math.sqrt(2)


def ubolt_local(D, z_top, nut_base):
    """Square-bend M6 U-bolt (ASSUMED): legs at y = +-24 from the bottom bar (0.05 mm under the tube) up to z_top,
    washer + nut on nut_base. Returns (u_bolt, washers+nuts)."""
    zc = tube_zc_local(D)
    zb = zc - D / 2 - SD["leg_r"] - 0.05
    r, ly = SD["leg_r"], SD["leg_y"]
    u = cq.Workplane("XZ").center(0, zb).circle(r).extrude(ly, both=True)
    for s in (-1, 1):
        u = u.union(cq.Workplane("XY").workplane(offset=zb).center(0, s * ly).circle(r).extrude(z_top - zb))
        u = u.union(cq.Workplane("XY").add(cq.Solid.makeSphere(r, cq.Vector(0, s * ly, zb))))
    hw = None
    for s in (-1, 1):
        w = cq.Workplane("XY").workplane(offset=nut_base).center(0, s * ly).circle(5.5).circle(3.2).extrude(1.6)
        n = cq.Workplane("XY").workplane(offset=nut_base + 1.6).center(0, s * ly).polygon(6, 10.0 / math.cos(math.pi / 6)).circle(3.05).extrude(5.2)
        hw = w.union(n) if hw is None else hw.union(w).union(n)
    return u, hw


UBOLT_PROTRUDE = 3.0                              # legs cut to <= 3 mm above the nut


def place(w, x, y, z, rot_deg=0.0):
    if rot_deg:
        w = w.rotate((0, 0, 0), (0, 0, 1), rot_deg)
    return w.translate((x, y, z))


def bridge_case(orient, D, s):
    """Vehicle adapter on two dummy tubes. orient 0: tubes along X at y = +-s/2 (bridge as built); 90: bridge turned
    +90 deg about (25, 0) -> tubes along Y at x = 25 -+ s/2. Saddles at both slot lines (4)."""
    parts, env = {}, {}
    zs = BR["bot"]
    band = BR["band_top"]
    top = band + 1.6 + 5.2 + UBOLT_PROTRUDE
    br = bridge()
    sad = saddle_local()
    for i, xl in enumerate(BR["slot_x"]):
        for j, ys in enumerate((s / 2, -s / 2)):
            k = f"{i}{j}"
            parts[f"saddle_{k}"] = place(sad, xl, ys, zs)
            for h in (1, -1):
                env[f"pad_{k}_{'p' if h > 0 else 'n'}"] = place(pad_local(h), xl, ys, zs)
            u, hw = ubolt_local(D, top - zs, band - zs)
            env[f"ubolt_{k}"] = place(u, xl, ys, zs)
            env[f"ubolt_nuts_{k}"] = place(hw, xl, ys, zs)
    for j, ys in enumerate((s / 2, -s / 2)):
        env[f"tube_{j}"] = cq.Workplane("YZ").center(ys, zs + tube_zc_local(D)).circle(D / 2 - 0.01).extrude(BR["x1"] - BR["x0"] + 120).translate((BR["x0"] - 60, 0, 0))
    parts["bridge"] = br
    if orient == 90:
        c = (BR["pose_centre"][0], BR["pose_centre"][1], 0)
        rot = lambda w: w.rotate(c, (c[0], c[1], 1), 90)  # noqa: E731
        parts = {k: rot(w) for k, w in parts.items()}
        env = {k: rot(w) for k, w in env.items()}
    for sd in (1, -1):
        parts[f"guide_A_{'L' if sd > 0 else 'R'}"] = guide_a(sd)
        env.update(guide_bolt_env(sd))
        for i, (x, y) in enumerate(guide_slot_xy(sd)):
            env[f"nut_M6_guide_{'L' if sd > 0 else 'R'}{i}"] = (cq.Workplane("XY").workplane(offset=BR["boss_z0"] + BR["hex_depth"] - 5.2)
                                                                 .center(x, y).polygon(6, 10.0 / math.cos(math.pi / 6)).circle(3.05).extrude(5.2))
    return parts, env


def deck_case():
    """Type A guides on a flat deck (dummy 10 mm board), M6 bolts through the guide slots, nuts under the deck."""
    parts, env = {}, {}
    deck = bx(-120, 150, -100, 100, GUIDE_BOT - 10, GUIDE_BOT)
    for sd in (1, -1):
        parts[f"guide_A_{'L' if sd > 0 else 'R'}"] = guide_a(sd)
        for i, (x, y) in enumerate(guide_slot_xy(sd)):
            deck = deck.cut(cq.Workplane("XY").center(x, y).circle(3.3).extrude(80, both=True))
            head = cq.Workplane("XY").workplane(offset=GUIDE_TOP - GA["pocket_d"]).center(x, y).circle(5.0).extrude(GA["pocket_d"])
            shank = cq.Workplane("XY").workplane(offset=GUIDE_BOT - 10 - 7).center(x, y).circle(3.0).extrude(GUIDE_TOP - GA["pocket_d"] - (GUIDE_BOT - 17) + 0.01)
            env[f"bolt_M6_deck_{sd}{i}"] = head.union(shank)
            env[f"nut_M6_deck_{sd}{i}"] = (cq.Workplane("XY").workplane(offset=GUIDE_BOT - 10 - 5.2).center(x, y)
                                           .polygon(6, 10.0 / math.cos(math.pi / 6)).circle(3.05).extrude(5.2))
    env["deck_dummy"] = deck
    return parts, env


# ---- aluminium flat-bar variant (2 x 30x5, length per car): guides bolted into tapped M6 holes in the bars, saddles
#      under the bars with 2 x M6 countersunk screws (flush top) + 5 mm steel bottom bar + nuts.
BAR = {"w": 30.0, "t": 5.0, "edge": 9.0, "x0_c": -35.0, "x1_c": 85.0, "guide_bolt_shift": -5.7, "leg_shift": 6.0,
       "y90_c": 55.0, "y90_guide": 49.0, "y90_leg": 61.0, "clamp_w": 20.0, "clamp_t": 5.0, "clamp_len": 60.0}


def bar_layout(orient, s):
    """Hole positions (pod frame) of each bar for tube spacing s. Returns list of bars: dict(centre line, extent, holes)."""
    bars = []
    if orient == 0:                     # bars along Y at x = -36 / 86; tubes along X at y = +-s/2
        L = s + 2 * SD["leg_y"] + 2 * BAR["edge"]
        L = max(L, 2 * (RAIL_Y + GA["bolt_off"] + BAR["edge"]))
        for xc in (BAR["x0_c"], BAR["x1_c"]):
            gx, lx = xc + BAR["guide_bolt_shift"], xc + BAR["leg_shift"]
            holes = [("M6_tapped_guide", gx, y) for y in (RAIL_Y + GA["bolt_off"], -(RAIL_Y + GA["bolt_off"]))]
            holes += [("M6_countersunk_saddle", lx, ys + d) for ys in (s / 2, -s / 2) for d in (SD["leg_y"], -SD["leg_y"])]
            bars.append({"axis": "Y", "c": xc, "from": -L / 2, "to": L / 2, "L": L, "holes": holes, "leg_line": lx})
    else:                               # bars along X at y = +-55; tubes along Y at x = 25 -+ s/2
        xs = (25 - s / 2, 25 + s / 2)
        gxs = [x for x, _ in guide_slot_xy(1)]
        lo = min(min(xs) - SD["leg_y"], min(gxs)) - BAR["edge"]
        hi = max(max(xs) + SD["leg_y"], max(gxs)) + BAR["edge"]
        for sg in (1, -1):
            holes = [("M6_tapped_guide", gx, sg * BAR["y90_guide"]) for gx in gxs]
            holes += [("M6_countersunk_saddle", x + d, sg * BAR["y90_leg"]) for x in xs for d in (SD["leg_y"], -SD["leg_y"])]
            bars.append({"axis": "X", "c": sg * BAR["y90_c"], "from": lo, "to": hi, "L": hi - lo, "holes": holes, "leg_line": sg * BAR["y90_leg"]})
    return bars


def bars_case(orient, D, s):
    parts, env = {}, {}
    zt, zb = GUIDE_BOT, GUIDE_BOT - BAR["t"]
    for i, b in enumerate(bar_layout(orient, s)):
        if b["axis"] == "Y":
            bar = bx(b["c"] - BAR["w"] / 2, b["c"] + BAR["w"] / 2, b["from"], b["to"], zb, zt)
        else:
            bar = bx(b["from"], b["to"], b["c"] - BAR["w"] / 2, b["c"] + BAR["w"] / 2, zb, zt)
        for kind, x, y in b["holes"]:
            if kind.startswith("M6_tapped"):
                bar = bar.cut(cq.Workplane("XY").center(x, y).circle(2.5).extrude(40, both=True))        # tap drill 5.0
            else:
                bar = bar.cut(cq.Workplane("XY").center(x, y).circle(3.3).extrude(40, both=True))
                bar = bar.cut(cq.Workplane("XY").add(cq.Solid.makeCone(3.3, 6.4, 3.1, cq.Vector(x, y, zt - 3.1), cq.Vector(0, 0, 1))))
        env[f"alu_bar_{i}"] = bar
    sad = saddle_local()
    xs_list = []
    bars = bar_layout(orient, s)
    if orient == 0:
        for i, b in enumerate(bars):
            for j, ys in enumerate((s / 2, -s / 2)):
                xs_list.append((f"{i}{j}", b["leg_line"], ys, 0.0))
    else:
        for i, b in enumerate(bars):
            for j, xs in enumerate((25 - s / 2, 25 + s / 2)):
                xs_list.append((f"{i}{j}", xs, b["leg_line"], 90.0))
    for k, x, y, rot in xs_list:
        parts[f"saddle_{k}"] = place(sad, x, y, zb, rot)
        for h in (1, -1):
            env[f"pad_{k}_{'p' if h > 0 else 'n'}"] = place(pad_local(h), x, y, zb, rot)
        zc = tube_zc_local(D)
        zbar_top = zc - D / 2 - 0.05
        clamp = bx(-BAR["clamp_w"] / 2, BAR["clamp_w"] / 2, -BAR["clamp_len"] / 2, BAR["clamp_len"] / 2, zbar_top - BAR["clamp_t"], zbar_top)
        hw = None
        for sg in (1, -1):
            clamp = clamp.cut(cq.Workplane("XY").center(0, sg * SD["leg_y"]).circle(3.3).extrude(80, both=True))
            sc = cq.Workplane("XY").add(cq.Solid.makeCone(3.0, 6.0, 2.9, cq.Vector(0, sg * SD["leg_y"], zt - zb - 2.9), cq.Vector(0, 0, 1)))
            sc = sc.union(cq.Workplane("XY").workplane(offset=zbar_top - BAR["clamp_t"] - 1.6 - 5.2 - 2).center(0, sg * SD["leg_y"]).circle(3.0)
                          .extrude(zt - zb - 2.9 - (zbar_top - BAR["clamp_t"] - 1.6 - 5.2 - 2) + 0.01))
            w = cq.Workplane("XY").workplane(offset=zbar_top - BAR["clamp_t"] - 1.6).center(0, sg * SD["leg_y"]).circle(5.5).circle(3.2).extrude(1.6)
            n = (cq.Workplane("XY").workplane(offset=zbar_top - BAR["clamp_t"] - 1.6 - 5.2).center(0, sg * SD["leg_y"])
                 .polygon(6, 10.0 / math.cos(math.pi / 6)).circle(3.05).extrude(5.2))
            one = sc.union(w).union(n)
            hw = one if hw is None else hw.union(one)
        env[f"clamp_bar_{k}"] = place(clamp, x, y, zb, rot)
        env[f"screws_nuts_{k}"] = place(hw, x, y, zb, rot)
    zc_g = zb + tube_zc_local(D)
    if orient == 0:
        for j, ys in enumerate((s / 2, -s / 2)):
            env[f"tube_{j}"] = cq.Workplane("YZ").center(ys, zc_g).circle(D / 2 - 0.01).extrude(400).translate((-175, 0, 0))
    else:
        for j, xs in enumerate((25 - s / 2, 25 + s / 2)):
            env[f"tube_{j}"] = cq.Workplane("XZ").center(xs, zc_g).circle(D / 2 - 0.01).extrude(200, both=True)
    for sd in (1, -1):
        parts[f"guide_A_{'L' if sd > 0 else 'R'}"] = guide_a(sd)
        pts = guide_slot_xy(sd)
        if orient == 0:
            pts = [(x + BAR["guide_bolt_shift"], y) for x, y in pts]
        for i, (x, y) in enumerate(pts):
            head = cq.Workplane("XY").workplane(offset=GUIDE_TOP - GA["pocket_d"]).center(x, y).circle(5.0).extrude(GA["pocket_d"])
            shank = cq.Workplane("XY").workplane(offset=zb + 0.3).center(x, y).circle(2.5).extrude(GUIDE_TOP - GA["pocket_d"] - zb - 0.3 + 0.01)
            env[f"bolt_M6x10_tapped_{sd}{i}"] = head.union(shank)
    return parts, env


# ======================================================================================= CHECKS
def solid_report(w, dens=PLA, bed=True):
    v = w.val()
    bb = v.BoundingBox()
    r = {"volume_cm3": round(v.Volume() / 1000, 2), "mass_100pct_g": round(v.Volume() / 1000 * dens, 1), "density_g_cm3": dens,
         "bbox_mm": [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)], "valid": v.isValid(), "solids": len(w.solids().vals())}
    if bed:
        r["fits_assumed_bed"] = V5.bed_fit(bb)
    return r


def infill_estimate_g(w, dens, infill=0.40, shell_mm=1.2):
    """Rough printed-mass estimate: shell (surface area x 1.2 mm = 3 perimeters of 0.4) solid + infill share of the rest.
    Not a slicer result."""
    v = w.val()
    V = v.Volume()
    A = v.Area()
    sh = min(V, A * shell_mm)
    return round((sh + infill * (V - sh)) / 1000 * dens, 1)


def bbox_overlap(a, b):
    return not (a.xmax < b.xmin or b.xmax < a.xmin or a.ymax < b.ymin or b.ymax < a.ymin or a.zmax < b.zmin or b.zmax < a.zmin)


def cross_hits(A, B, tol=TOL):
    """Overlap volume of every pair (a in A, b in B)."""
    hits = []
    bb = {k: w.val().BoundingBox() for k, w in B.items()}
    for na, wa in A.items():
        ba = wa.val().BoundingBox()
        for nb, wb in B.items():
            if not bbox_overlap(ba, bb[nb]):
                continue
            v = wa.val().intersect(wb.val()).Volume() / 1000.0
            if v > tol:
                hits.append((na, nb, round(v, 4)))
    return hits


def self_hits(D, tol=TOL):
    ks = list(D)
    out = []
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            a, b = D[ks[i]].val(), D[ks[j]].val()
            if not bbox_overlap(a.BoundingBox(), b.BoundingBox()):
                continue
            v = a.intersect(b).Volume() / 1000.0
            if v > tol:
                out.append((ks[i], ks[j], round(v, 4)))
    return out


def min_wall(part, tool):
    """Smallest material thickness around a feature: BRepExtrema distance from the faces the tool created (faces of the
    part lying inside the tool's bounding box) to every other face of the part that does not share an edge with them."""
    s = part.val()
    tb = tool.val().BoundingBox()
    e = 0.02

    def inside(b):
        return (b.xmin >= tb.xmin - e and b.xmax <= tb.xmax + e and b.ymin >= tb.ymin - e and b.ymax <= tb.ymax + e
                and b.zmin >= tb.zmin - e and b.zmax <= tb.zmax + e)
    faces = s.Faces()
    feat = [f for f in faces if inside(f.BoundingBox())]
    if not feat:
        return None, 0
    fedges = [ed for f in feat for ed in f.Edges()]
    fbb = cq.Compound.makeCompound(feat).BoundingBox()
    others = []
    for f in faces:
        if any(f.isSame(g) for g in feat):
            continue
        if any(ed.isSame(fe) for ed in f.Edges() for fe in fedges):
            continue
        others.append(f)
    fc = cq.Compound.makeCompound(feat)
    best = None
    for o in others:
        ob = o.BoundingBox()
        # quick skip: far faces cannot be the minimum below 10 mm
        if (ob.xmin > fbb.xmax + 10 or ob.xmax < fbb.xmin - 10 or ob.ymin > fbb.ymax + 10 or ob.ymax < fbb.ymin - 10
                or ob.zmin > fbb.zmax + 10 or ob.zmax < fbb.zmin - 10):
            continue
        d = fc.distance(o)
        best = d if best is None else min(best, d)
    return (round(best, 2) if best is not None else None), len(feat)


def fov_check(p, items):
    """Same cones as v5.1 (ASSUMED half-angles: camera 33, TF-Luna 1, HC-SR04 15 deg)."""
    lay = V4.layout(p)

    def unit(a_pitch, a_yaw=0.0):
        cp, sp = math.cos(math.radians(a_pitch)), math.sin(math.radians(a_pitch))
        return (cp * math.cos(math.radians(a_yaw)), cp * math.sin(math.radians(a_yaw)), sp)
    sensors = {"camera": ((lay["pivot_x"] + 8, 0, p["cam_h"]), unit(p["cam_tilt"]), 33.0),
               "tf_luna": ((lay["pivot_x"] + 8, 0, p["luna_h"]), unit(p["luna_tilt"]), 1.0)}
    for s, nm in ((1, "L"), (-1, "R")):
        sensors[f"hc_sr04_{nm}"] = ((p["us_x"] + 15, s * p["us_y"], T + p["us_h"]), unit(0, s * p["us_yaw"]), 15.0)
    hits = {}
    for nm, w in items.items():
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
    """Finger space on the rear face: box-to-box distance (y, z) from switch / jack outline to every other protruding
    outline (circles as their square boxes = conservative). Door = flat 3 mm plate: its top edge is listed as info."""
    outl = {"conn": ("circ", 13.0), "jack": ("circ", 7.0), "fuse": ("circ", 8.0), "switch": ("box", 12.0, 8.5)}

    def box_of(k):
        if k == "door_screw_head":
            y, z = P52["panel"]["door_screw"]
            return (y - 2.75, y + 2.75, z - 2.75, z + 2.75)
        y, z = P52[k]
        o = outl[k]
        if o[0] == "box":
            return (y - o[1], y + o[1], z - o[2], z + o[2])
        return (y - o[1], y + o[1], z - o[1], z + o[1])

    def dist(a, b):
        a0, a1, a2, a3 = box_of(a)
        b0, b1, b2, b3 = box_of(b)
        return math.hypot(max(0, max(a0, b0) - min(a1, b1)), max(0, max(a2, b2) - min(a3, b3)))
    items = ("conn", "jack", "switch", "fuse", "door_screw_head")
    res = {}
    for k in ("switch", "jack"):
        d = {o: round(dist(k, o), 1) for o in items if o != k}
        b = box_of(k)
        info = {"door_top_edge_dz": round(b[2] - P52["door"]["z1"], 1), "panel_top_edge_dz": round(P52["panel"]["z1"] - b[3], 1),
                "panel_side_edge_dy": round(P52["panel"]["y"] - max(abs(b[0]), abs(b[1])), 1)}
        res[k] = {"min_mm": min(d.values()), "to": d, "info": info, "pass_ge_15mm_to_other_items": all(v >= FINGER_MM for v in d.values())}
    return res


def slide_check(pod_parts, pod_env, vehicle_items):
    """Pod slides in from the rear: sweep every pod item that reaches below the plate bottom (rails, under-plate nuts and
    screw heads) from x = -700 to its final position (bounding-box sweep for hardware, exact profile for the rails) and
    intersect with every vehicle-side item except the guides (rails inside the grooves are checked separately)."""
    sweeps = {}
    for s in (1, -1):
        _, tip = V5.profile()
        rw, h = V5.I["root_w"], V5.I["height"]
        pts = [(-rw / 2, 0.0), (rw / 2, 0.0), (rw / 2, -NECK), (tip / 2, -NECK - h), (-tip / 2, -NECK - h), (-rw / 2, -NECK)]
        sweeps[f"rail_sweep_{'L' if s > 0 else 'R'}"] = (cq.Workplane("YZ").polyline(pts).close().extrude(V5.I["rail_x1"] + 700)
                                                        .translate((-700, s * RAIL_Y, 0)))
    for k, w in list(pod_env.items()) + list(pod_parts.items()):
        if k == "adapter_plate":
            continue
        b = w.val().BoundingBox()
        if b.zmin < -0.01:
            sweeps["sweep_" + k] = bx(-700, b.xmax, b.ymin, b.ymax, b.zmin, min(b.zmax, 0.0))
    veh = {k: w for k, w in vehicle_items.items() if not k.startswith("guide_A")}
    return cross_hits(sweeps, veh)


def seat_check(parts, env):
    """Each saddle: tube touches both pad faces (distance <= 0.05 mm; model tube is 0.01 mm under size), saddle top
    touches the bridge / bar (distance <= 0.01), clamp bottom 0.05 mm under the tube."""
    out = {}
    tubes = [w for k, w in env.items() if k.startswith("tube_")]
    for k in [k for k in parts if k.startswith("saddle_")]:
        n = k.split("_", 1)[1]
        dp = [min(env[f"pad_{n}_{h}"].val().distance(t.val()) for t in tubes) for h in ("p", "n")]
        carrier = [w for kk, w in list(parts.items()) + list(env.items()) if kk == "bridge" or kk.startswith("alu_bar")]
        dtop = min(parts[k].val().distance(c.val()) for c in carrier)
        clamp = env.get(f"ubolt_{n}") or env.get(f"clamp_bar_{n}")
        dcl = min(clamp.val().distance(t.val()) for t in tubes)
        out[k] = {"tube_to_pad_mm": [round(d, 3) for d in dp], "saddle_top_to_carrier_mm": round(dtop, 3),
                  "clamp_to_tube_mm": round(dcl, 3),
                  "seated": all(d <= 0.05 for d in dp) and dtop <= 0.01 and dcl <= 0.1}
    return out


def com_of(items):
    m = sum(a for a, _ in items)
    c = [0.0, 0.0, 0.0]
    for a, w in items:
        cc = cq.Shape.centerOfMass(w.val()) if w.val().Volume() > 0 else w.val().Center()
        for i, v in enumerate((cc.x, cc.y, cc.z)):
            c[i] += a * v
    return m, [round(v / m, 2) for v in c]


def group_shapes(env, prefix):
    ws = [w.val() for k, w in env.items() if V4.group_of(k) == prefix]
    return cq.Workplane("XY").add(cq.Compound.makeCompound(ws)) if ws else None


def spacing_range():
    leg_max = BR["slot_end"] - BR["slot_w"] / 2
    s_max = 2 * (leg_max - SD["leg_y"])
    s_min = 2 * (SD["leg_y"] + 5.5 + 0.5)           # inner washers (OD 11) of the two saddles 1 mm apart
    return round(s_min, 1), round(s_max, 1)


# ======================================================================================= MAIN
def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    p, parts, env = build_pod()
    rep = {"status": "software check of ASSUMED geometry; not measured, not FEA, not printed, not for manufacture (PRELIMINARY)",
           "cadquery": cq.__version__, "P52": P52, "GA": GA, "BR": BR, "SD": SD, "BAR": BAR, "src": V52_SRC,
           "env_sources_v5_1": V51.ENV_SRC, "interference_tol_cm3": TOL}
    print("pod built", round(time.time() - t0), flush=True)
    rep["pod_interferences_cm3"] = V4.interference(parts, env, tol_cm3=TOL)
    print("pod interference", rep["pod_interferences_cm3"], round(time.time() - t0), flush=True)
    pod_print = {n: solid_report(w, PLA) for n, w in parts.items()}
    rep["pod_parts"] = pod_print
    # ---- vehicle side parts
    vparts = {"guide_A_L": guide_a(1), "guide_A_R": guide_a(-1), "bridge": bridge(), "saddle": saddle_local()}
    rep["vehicle_parts"] = {n: solid_report(w, PETG) for n, w in vparts.items()}
    for n, w in vparts.items():
        rep["vehicle_parts"][n]["est_40pct_infill_g"] = infill_estimate_g(w, PETG)
    rep["bridge_crossed_slots_solids"] = bridge_crossed_slots_demo()
    s_min, s_max = spacing_range()
    rep["bridge_spacing_range_mm"] = {"min": s_min, "max": s_max, "both_orientations": True,
                                      "note": "max: outer U-bolt leg at the slot end (slot end centre at +-%.1f); min: inner "
                                              "washers of the two saddles 1 mm apart" % (BR["slot_end"] - BR["slot_w"] / 2)}
    # ---- D2 walls (vehicle side), measured on the solids
    walls = {}
    gl = guide_a_local(1)
    for k, t in guide_a_tools(1).items():
        walls[f"guide_A::{k}"] = min_wall(gl, t)
    brp = vparts["bridge"]
    for k, t in bridge_tools().items():
        walls[f"bridge::{k}"] = min_wall(brp, t)
    sl = vparts["saddle"]
    for k, t in saddle_tools().items():
        walls[f"saddle::{k}"] = min_wall(sl, t)
    rep["min_walls_mm_measured"] = {k: {"min_wall_mm": v[0], "feature_faces": v[1]} for k, v in walls.items()}
    rep["min_walls_pass_ge_3mm"] = all(v[0] is not None and v[0] >= 3.0 for v in walls.values())
    t_ = math.tan(math.radians(V5.I["flank_deg"]))
    gr = V5.I["root_w"] / 2 + V5.I["clear"]
    rep["min_walls_mm_formula"] = {
        "guide_A_head_pocket_to_outer_face": round(GA["half_out"] - GA["bolt_off"] - GA["pocket_w"] / 2, 2),
        "guide_A_head_pocket_to_groove_flank_perpendicular": round((GA["bolt_off"] - GA["pocket_w"] / 2 - gr) * math.cos(math.radians(30)) - GA["pocket_d"] * math.sin(math.radians(30)), 2),
        "guide_A_insert_pilot_to_top_face": round(-GA["lock_z"] - GA["insert_d"] / 2, 2),
        "guide_A_insert_pilot_to_bottom_face": round(GA["h"] + GA["lock_z"] - GA["insert_d"] / 2, 2),
        "bridge_hex_pocket_to_boss_face": round(BR["boss_r"] - BR["hex_af"] / 2 / math.cos(math.pi / 6), 2),
        "bridge_hex_pocket_ceiling_to_top": round(BR["top"] - (BR["boss_z0"] + BR["hex_depth"]), 2),
        "bridge_slot_to_band_edge": round(min(abs(BR["slot_x"][0] - BR["x0"]), abs(BR["band_x"][0] - BR["slot_x"][0])) - BR["slot_w"] / 2, 2),
        "bridge_slot_end_to_edge": round(BR["y"] - BR["slot_end"], 2),
        "saddle_groove_to_V_face_perpendicular": round((SD["leg_y"] - SD["groove_r"] - SD["H"] - SD["cut_apex"]) / math.sqrt(2), 2),
        "saddle_floor_above_V": round(-SD["cut_apex"], 2),
        "bar_hole_edge_distance": BAR["edge"] - 3.3}
    print("walls", rep["min_walls_mm_measured"], round(time.time() - t0), flush=True)
    # ---- rails in the grooves
    rep["rail_vs_groove_cm3"] = {s: round(V5.overlap(V5.rail(s * RAIL_Y)[0], guide_a(s)), 6) for s in (1, -1)}
    rep["guides_below_plate_zmax"] = round(guide_a(1).val().BoundingBox().zmax, 3)
    # ---- vehicle cases
    pod_all = dict(parts)
    pod_all.update({"ENV_" + k: w for k, w in env.items()})
    cases = {}
    D_list = (20, 35)
    mid = round((s_min + s_max) / 2, 1)
    case_defs = [("deck", "A", None, None)]
    for orient in (0, 90):
        for D in D_list:
            for s in (s_min, mid, s_max):
                case_defs.append(("bridge", orient, D, s))
    for orient in (0, 90):
        for D in D_list:
            case_defs.append(("bars", orient, D, 200.0))
    for kind, orient, D, s in case_defs:
        if kind == "deck":
            vp, ve = deck_case()
            name = "deck_typeA"
        elif kind == "bridge":
            vp, ve = bridge_case(orient, D, s)
            name = f"bridge_{orient}deg_D{D}_s{s}"
        else:
            vp, ve = bars_case(orient, D, s)
            name = f"bars_{orient}deg_D{D}_s{s}"
        veh = dict(vp, **ve)
        c = {"vehicle_internal_hits_cm3": self_hits(veh), "vehicle_vs_pod_hits_cm3": cross_hits(veh, pod_all),
             "slide_in_sweep_hits_cm3": slide_check(parts, env, veh),
             "rail_vs_groove_cm3": {s_: round(V5.overlap(V5.rail(s_ * RAIL_Y)[0], vp["guide_A_L" if s_ > 0 else "guide_A_R"]), 6) for s_ in (1, -1)}}
        if kind != "deck":
            c["seat"] = seat_check(vp, ve)
            c["all_seated"] = all(v["seated"] for v in c["seat"].values())
            tz = [w.val().BoundingBox() for k, w in ve.items() if k.startswith("tube_")][0]
            c["tube_top_z_mm"] = round(tz.zmax, 2)
            c["camera_pivot_above_tube_top_mm"] = round(p["cam_h"] - tz.zmax, 1)
            c["vehicle_items_zmax_outside_guides"] = round(max(w.val().BoundingBox().zmax for k, w in veh.items() if not k.startswith(("guide_A", "bolt_M6"))), 2)
        c["pass"] = (not c["vehicle_internal_hits_cm3"] and not c["vehicle_vs_pod_hits_cm3"] and not c["slide_in_sweep_hits_cm3"]
                     and all(v == 0 for v in c["rail_vs_groove_cm3"].values()) and c.get("all_seated", True))
        cases[name] = c
        print(name, c["pass"], c["vehicle_internal_hits_cm3"][:3], c["vehicle_vs_pod_hits_cm3"][:3], c["slide_in_sweep_hits_cm3"][:3],
              round(time.time() - t0), flush=True)
    rep["vehicle_cases"] = cases
    rep["bar_layouts_example_s200"] = {f"{o}deg": [{k: (round(v, 2) if isinstance(v, float) else v) for k, v in b.items() if k != "holes"}
                                                   | {"holes": [(h[0], round(h[1], 2), round(h[2], 2)) for h in b["holes"]]} for b in bar_layout(o, 200.0)]
                                       for o in (0, 90)}
    # ---- sensor views (new pod parts + one vehicle case)
    new_items = {k: parts[k] for k in ("power_panel", "battery_door", "battery_tray", "pb_frame")}
    new_items.update({k: env[k] for k in ("battery_holder_2x18650", "bms_2s", "connector_gx20_12", "dc_jack_5521", "fuse_holder_5x20", "rocker_switch")})
    new_items.update({k: w for k, w in env.items() if k.startswith("lm2596")})
    vp, ve = bridge_case(0, 35, s_max)
    new_items.update({"veh_" + k: w for k, w in dict(vp, **ve).items() if not k.startswith("tube_")})
    vp, ve = bridge_case(90, 35, s_max)
    new_items.update({"veh90_" + k: w for k, w in dict(vp, **ve).items() if not k.startswith("tube_")})
    rep["fov_check"] = fov_check(p, new_items)
    rep["access_check"] = access_check()
    # ---- mass and centre of mass
    printed = [(w.val().Volume() / 1000 * PLA, w) for w in parts.values()]
    comp = []
    for g, m in V51.COMP_MASS_V5.items():
        if g == "l298n":
            continue
        comp.append((m, group_shapes(env, g)))
    comp.append((2 * 46.0 + V51.ENV_SRC["battery_holder_2x18650"]["mass_g"], env["battery_holder_2x18650"]))
    for k in ("bms_2s", "rocker_switch", "fuse_holder_5x20", "dc_jack_5521", "connector_gx20_12"):
        comp.append((V51.ENV_SRC[k]["mass_g"], env[k]))
    mp, cp = com_of(printed + comp)
    vb, vbe = bridge_case(0, 35, mid)
    adapter_printed = {"bridge": vb["bridge"], "guide_A_L": vb["guide_A_L"], "guide_A_R": vb["guide_A_R"]}
    adapter_printed.update({k: w for k, w in vb.items() if k.startswith("saddle_")})
    m_ap = sum(w.val().Volume() / 1000 * PETG for w in adapter_printed.values())
    m_ap40 = sum(infill_estimate_g(w, PETG) for w in adapter_printed.values())
    hw_steel = sum(w.val().Volume() / 1000 * STEEL for k, w in vbe.items() if k.startswith(("ubolt", "bolt_M6", "nut_M6")))
    pads = sum(w.val().Volume() / 1000 * 1.5 for k, w in vbe.items() if k.startswith("pad_"))
    deck_p, deck_e = deck_case()
    rep["mass_and_com"] = {
        "pod_R11_known_items_g": round(mp, 1), "pod_com_mm": cp,
        "pod_printed_parts_100pct_PLA_g": round(sum(a for a, _ in printed), 1),
        "pod_components_g": round(sum(a for a, _ in comp), 1),
        "v5_1_pod_known_items_g": 602.0, "v5_1_pod_com_mm": [9.07, -0.95, 35.87], "v5_1_source": "hardware/cad_v5_1/out/v5_1_report.json",
        "vehicle_adapter_bridge_printed_100pct_PETG_g": round(m_ap, 1),
        "vehicle_adapter_bridge_printed_est_40pct_infill_g": round(m_ap40, 1),
        "vehicle_adapter_bridge_hardware_steel_est_g": round(hw_steel, 1), "vehicle_adapter_bridge_rubber_pads_est_g": round(pads, 1),
        "vehicle_adapter_deck_typeA_guides_100pct_PETG_g": round(sum(w.val().Volume() / 1000 * PETG for w in deck_p.values()), 1),
        "v5_1_B1_pair_100pct_PLA_g": 390.6,
        "note": ("Pod (R11) = pod printed parts at 100 % PLA (1.24 g/cm3) + components at sourced or ASSUMED masses (v5.1 "
                 "ENV_SRC/COMP_MASS_V5; cells 46 g); excludes OLED, perfboard, capacitors, terminals, fasteners, wiring (as v5.1). "
                 "Vehicle adapter (bridge case) = bridge + 2 Type A guides + 4 saddles in PETG (1.27 g/cm3 ASSUMED) at 100 % "
                 "(upper bound) and a rough 40 % infill estimate (3 x 0.4 mm shell); steel hardware = envelope volume x 7.85; "
                 "pads 1.5 g/cm3 ASSUMED. Not weighed."),
        "R11_pod_le_1kg_known_items": round(mp, 1) <= 1000.0}
    print("mass", rep["mass_and_com"], round(time.time() - t0), flush=True)
    # ---- exports
    exp = dict(parts)
    exp.update(vparts)
    for n in ("adapter_plate", "power_panel", "battery_door", "battery_tray", "pb_frame", "guide_A_L", "guide_A_R", "bridge", "saddle"):
        cq.exporters.export(exp[n], os.path.join(OUT, n + ".step"))
        cq.exporters.export(exp[n], os.path.join(OUT, n + ".stl"), tolerance=0.05, angularTolerance=0.2)
    asm = cq.Assembly(name="gp36_pod_v5_2")
    for n, w in parts.items():
        asm.add(w, name=n)
    for n, w in env.items():
        asm.add(w, name="ENV_" + n, color=cq.Color(*V4.color_of(n)) if n in V4.ROLE_OF else None)
    asm.save(os.path.join(OUT, "gp36_pod_v5_2_assembly.step"))
    for nm, (vp, ve) in (("bridge_0deg_D35_mid", bridge_case(0, 35, mid)), ("bridge_90deg_D20_mid", bridge_case(90, 20, mid)),
                         ("deck_typeA", deck_case()), ("bars_0deg_D35_s200", bars_case(0, 35, 200.0))):
        a2 = cq.Assembly(name=f"gp36_vehicle_adapter_{nm}")
        for n, w in vp.items():
            a2.add(w, name=n)
        for n, w in ve.items():
            a2.add(w, name="ENV_" + n)
        a2.save(os.path.join(OUT, f"vehicle_adapter_{nm}.step"))
    rep["exports_reopen_valid"] = {}
    for n in ("adapter_plate", "power_panel", "battery_tray", "pb_frame", "guide_A_L", "bridge", "saddle"):
        s = cq.importers.importStep(os.path.join(OUT, n + ".step"))
        rep["exports_reopen_valid"][n] = bool(s.val().isValid())
    allrep = list(rep["pod_parts"].values()) + list(rep["vehicle_parts"].values())
    ok = (not rep["pod_interferences_cm3"] and all(c["pass"] for c in cases.values())
          and all(r["valid"] and r["solids"] == 1 and r.get("fits_assumed_bed", True) for r in allrep)
          and not rep["fov_check"]["vertices_inside"] and rep["guides_below_plate_zmax"] < 0
          and all(rep["access_check"][k]["pass_ge_15mm_to_other_items"] for k in ("switch", "jack"))
          and rep["min_walls_pass_ge_3mm"] and all(rep["exports_reopen_valid"].values()))
    rep["all_checks_pass"] = ok
    rep["run_seconds"] = round(time.time() - t0)
    with open(os.path.join(OUT, "v5_2_report.json"), "w") as f:
        json.dump(rep, f, indent=1, default=str)
    bad = {n: r for n, r in list(rep["pod_parts"].items()) + list(rep["vehicle_parts"].items())
           if not (r["valid"] and r["solids"] == 1 and r.get("fits_assumed_bed", True))}
    print(json.dumps({k: rep[k] for k in ("pod_interferences_cm3", "min_walls_pass_ge_3mm", "bridge_spacing_range_mm",
                                          "bridge_crossed_slots_solids", "fov_check", "access_check", "exports_reopen_valid",
                                          "all_checks_pass")}, indent=1, default=str))
    print("BAD PARTS:", json.dumps(bad))


if __name__ == "__main__":
    main()
