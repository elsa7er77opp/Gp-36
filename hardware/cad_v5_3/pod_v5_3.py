"""pod_v5_3.py - PRELIMINARY pod v5.3 = v5.2 + final small fixes F1-F4 of review/plan_W10/CAD_V5_2_FINAL_REVIEW_2026-11-28.md.
Owner request: Ahmed, chat 2026-11-28 20:52; prompt review/plan_W10/PROMPT_CAD_V5_3_FINAL.md.
Imports the UNCHANGED v5.2 model (../cad_v5_2/pod_v5_2.py, which imports v4/v5/v5.1); never edits older folders.

  F1 HC-SR04 brackets: yaw base (same plate pivot/arc) + pitch carrier, 0..+15 deg in 3 deg steps, default +9.
     Sensor face moved 7 mm forward so that yaw 0..30 x pitch 0..15 clears the tower.
  F2 tower cap (2 x M3 through the upright) + optional camera lens hood (taped to the cradle front).
  F3 optional electronics cover (vent slots, two snap hooks under the perfboard).
  F4 zip-tie lugs on the tower back and the plate; strain-relief shelf under the GX20 connector.
ALL component envelopes are ASSUMED or web-sourced; nothing measured. Vehicle side is unchanged from v5.2.
Run:  %USERPROFILE%\\.venvs\\gp36_cad28\\Scripts\\python pod_v5_3.py   -> out/
"""
import json
import math
import os
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad_v5_2"))
import pod_v5_2 as P2  # noqa: E402

cq, C, V4, V5, V51 = P2.cq, P2.C, P2.V4, P2.V5, P2.V51
bx, xcyl, T, TOL, PLA, PETG = P2.bx, P2.xcyl, P2.T, P2.TOL, P2.PLA, P2.PETG
OUT = os.path.join(HERE, "out")
_V52_BUILD = P2.build_pod                         # keep the original before any monkeypatching (render script)
P = V4.PARAMS

# ---------------------------------------------------------------- F1 parameters (bracket local frame: yaw pivot at 0,0;
# z = 0 on the plate top; +X along the sensor before yaw)
US = {"pitch_default": 9.0, "pitch_min": 0.0, "pitch_max": 15.0, "pitch_step": 3.0,
      "xp": 18.0, "zp": 11.0, "lock_r": 10.0, "ear_r": 4.0, "ear_y": (8.0, 13.0), "cheek_y": (13.4, 16.4),
      "cheek_x": (3.0, 23.0), "cheek_top": 14.5, "base_x": (-13.0, 23.0), "base_y": 20.0,
      "face_x": (16.0, 20.0), "face_z": (15.2, 44.0), "face_y": 26.0, "sensor_tx": 14.2, "half_angles": (15.0, 7.5)}
CAP = {"x0": 50.0, "x1": 106.0, "roof_z": (186.0, 188.0), "y_in": 25.3, "y_out": 27.0, "skirt_z0": 169.0,
       "screw_y": 12.0, "screw_z": 174.0, "ledge_y": 21.0}
HOOD = {"x0": 10.2, "x_lens": 13.8, "z_lens": 11.25, "r_in": 8.0, "x1": 19.0, "wall": 1.5, "half_angle": 33.0}
COVER = {"xi": (-52.4, 22.4), "yi": 47.4, "wall": 1.5, "z0": 22.0, "roof_z": (46.0, 47.5), "hook_x": (-21.0, -9.0),
         "hook_z": (23.4, 24.9), "hook_in": 3.0}
TOWER_LUGS = tuple((y, z) for z in (66.0, 122.0, 158.0) for y in (17.0, -17.0))
PLATE_LUGS = ((-25.0, 53.0), (-25.0, -53.0), (0.0, 53.0), (0.0, -53.0))
SHELF = {"x1": -64.0, "y": (-43.0, -29.0), "z": (30.5, 33.0)}


# ---------------------------------------------------------------- F1 bracket
def _pitch(w, pitch):
    c = (US["xp"], 0, US["zp"])
    return w.rotate(c, (c[0], 1, c[2]), -pitch)            # positive pitch = sensor looks up


def us_base_local():
    x0, x1 = US["base_x"]
    b = bx(x0, x1, -US["base_y"], US["base_y"], 0, 4)
    for s in (1, -1):
        y0, y1 = US["cheek_y"]
        ch = bx(US["cheek_x"][0], US["cheek_x"][1], min(s * y0, s * y1), max(s * y0, s * y1), 3.9, US["cheek_top"])
        b = b.union(ch)
    xp, zp, r = US["xp"], US["zp"], US["lock_r"]
    holes = [P2.V4.ycyl(xp, 0, zp, 3.4)]
    a = US["pitch_min"]
    while a <= US["pitch_max"] + 1e-6:                       # lock arc: one 3.4 hole every 3 deg
        holes.append(_pitch(P2.V4.ycyl(xp - r, 0, zp, 3.4), a))
        a += US["pitch_step"]
    for h in holes:
        b = b.cut(h)
    b = V4.zcut(b, 0, 0)
    b = V4.zcut(b, -12, 0)
    return b


def us_carrier_local(pitch):
    xp, zp, r, er = US["xp"], US["zp"], US["lock_r"], US["ear_r"]
    fx0, fx1 = US["face_x"]
    fz0, fz1 = US["face_z"]
    br = bx(fx0, fx1, -US["face_y"], US["face_y"], fz0, fz1)
    for dy in (-13, 13):
        br = br.cut(cq.Workplane("YZ").center(dy, P["us_h"]).circle(8.3).extrude(40).translate((-5, 0, 0)))
    for dy in (-21.27, 21.27):
        for dz in (-9.0, 8.6):
            br = br.cut(cq.Workplane("YZ").center(dy, P["us_h"] + dz).circle(1.2).extrude(40).translate((-5, 0, 0)))
    dx = fx0 - 9.0                                           # same window / solder pocket as v4, moved with the face
    br = br.cut(bx(dx + 7, dx + 15, -6.4, 6.4, P["us_h"] + 4.2, P["us_h"] + 10.2))
    br = br.cut(bx(dx + 9.0, dx + 10.6, -5.6, 5.6, P["us_h"] - 10 - 0.5, P["us_h"] - 10 + 2.6))
    for s in (1, -1):
        y0, y1 = US["ear_y"]
        ya, yb = min(s * y0, s * y1), max(s * y0, s * y1)
        ear = bx(xp - r, xp, ya, yb, zp - er, zp + er)
        for cx in (xp - r, xp):
            ear = ear.union(cq.Workplane("XZ").center(cx, zp).circle(er).extrude((yb - ya) / 2, both=True).translate((0, (ya + yb) / 2, 0)))
        ear = ear.union(bx(fx0, fx1, ya, yb, zp, fz0 + 0.5))
        br = br.union(ear)
        for cx in (xp - r, xp):                              # M3 heat-set inserts from the outer side of each ear
            br = br.cut(cq.Workplane("XZ").center(cx, zp).circle(2.0).extrude(2.55, both=True).translate((0, s * 10.5, 0)))
    return _pitch(br, pitch)


def us_screws_local(pitch):
    """2 x M3 x 8 per side: pivot + lock, from outside through the cheek into the ear insert."""
    xp, zp, r = US["xp"], US["zp"], US["lock_r"]
    out = {}
    yo = US["cheek_y"][1]
    for s, nm in ((1, "a"), (-1, "b")):
        for k, cx in (("pivot", xp), ("lock", xp - r)):
            head = cq.Workplane("XZ").center(cx, zp).circle(2.75).extrude(1.5, both=True).translate((0, s * (yo + 1.5), 0))
            shank = cq.Workplane("XZ").center(cx, zp).circle(1.5).extrude(4.0, both=True).translate((0, s * (yo - 4.0), 0))
            sc = head.union(shank)
            out[f"{k}_{nm}"] = _pitch(sc, pitch) if k == "lock" else sc
    return out


def us_sensor_local(pitch):
    comp = C.hc_sr04().translate((US["sensor_tx"], 0, P["us_h"] - 10))
    return {role: _pitch(w, pitch) for role, w in comp.pieces.items()}, comp


def us_place(w, side, yaw):
    return w.rotate((0, 0, 0), (0, 0, 1), side * yaw).translate((P["us_x"], side * P["us_y"], T))


def us_assembly(side, yaw, pitch):
    nm = "L" if side > 0 else "R"
    parts = {f"us_base_{nm}": us_place(us_base_local(), side, yaw), f"us_carrier_{nm}": us_place(us_carrier_local(pitch), side, yaw)}
    env = {}
    pieces, comp = us_sensor_local(pitch)
    for role, w in pieces.items():
        key = f"hc_sr04_{nm}__{role.replace(':', '_')}"
        env[key] = us_place(w, side, yaw)
        V4.ROLE_OF[key] = role
    for k, w in us_screws_local(pitch).items():
        env[f"screw_M3x8_uspitch_{nm}_{k}"] = us_place(w, side, yaw)
    return parts, env


def transducer_axis(yaw, pitch, side=1):
    """Centre between the two transducer faces (world) and the unit axis. Face centre local: (sensor_tx + 13.6, 0, us_h)."""
    x, z = US["sensor_tx"] + 13.6, P["us_h"]
    a = math.radians(pitch)
    dx, dz = x - US["xp"], z - US["zp"]
    xr, zr = US["xp"] + dx * math.cos(a) - dz * math.sin(a), US["zp"] + dx * math.sin(a) + dz * math.cos(a)
    psi = math.radians(side * yaw)
    origin = (P["us_x"] + xr * math.cos(psi), side * P["us_y"] + xr * math.sin(psi), T + zr)
    axis = (math.cos(a) * math.cos(psi), math.cos(a) * math.sin(psi), math.sin(a))
    return origin, axis


def ground_table():
    """Horizontal distance from the sensor face to where the lower beam edge reaches the ground.
    h = mounting surface height above ground + sensor axis height above the mounting surface."""
    above_deck = -P2.GUIDE_BOT                                  # plate bottom 15 mm above the mounting surface (guide)
    rows = []
    v52_z = T + P["us_h"]                                       # v5.2 / v4: level sensor at 34 mm above plate bottom
    z53 = transducer_axis(15.0, US["pitch_default"])[0][2]
    z53_15 = transducer_axis(15.0, US["pitch_max"])[0][2]
    mounts = [("flat_deck", above_deck)]
    for D, top in ((20, -41.77), (35, -44.88)):                 # tube top below the plate bottom (v5_2_report vehicle_cases)
        mounts.append((f"bridge_tube_D{D}", -top))
    for mount, off in mounts:
        for hs in (100, 200, 300, 400):
            for label, z, pitch in (("v5.2_level", v52_z, 0.0), ("v5.3_default_+9", z53, US["pitch_default"]),
                                    ("v5.3_max_+15", z53_15, US["pitch_max"])):
                h = hs + off + z
                row = {"mount": mount, "surface_height_mm": hs, "config": label, "axis_height_mm": round(h, 1)}
                for ha in US["half_angles"]:
                    down = ha - pitch
                    row[f"ground_hit_m_half{ha:g}"] = round(h / math.tan(math.radians(down)) / 1000, 2) if down > 1e-9 else None
                    for d in (500, 2000):                       # what the beam can no longer see below (low obstacles)
                        row[f"lower_edge_height_mm_at_{d}mm_half{ha:g}"] = round(h - d * math.tan(math.radians(down)), 0)
                rows.append(row)
    return {"sensor_axis_above_plate_bottom_mm": {"v5.2": v52_z, "v5.3_+9": round(z53, 2), "v5.3_+15": round(z53_15, 2)},
            "plate_bottom_above_mounting_surface_mm": {"flat_deck": above_deck, "bridge_D20_tube_top": 41.77, "bridge_D35_tube_top": 44.88},
            "rows": rows, "note": "Geometry only (flat ground, level car). None = lower edge level or rising, never meets the ground. "
                                  "'surface_height' = deck or tube-top height above ground. Half-angle 15 or 7.5 deg: the "
                                  "datasheet 'measuring angle 15 deg' is ambiguous. Real echoes must be tested on the car."}


# ---------------------------------------------------------------- F2 cap + hood
def tower_cap():
    c = CAP
    z0r, z1r = c["roof_z"]
    cap = bx(c["x0"], c["x1"], -c["y_out"], c["y_out"], z0r, z1r)
    cap = cap.union(bx(c["x0"], 52.5, -c["y_out"], c["y_out"], c["skirt_z0"], z0r + 0.01))               # rear skirt
    for s in (1, -1):
        side = bx(c["x0"], 92.5, min(s * c["y_in"], s * c["y_out"]), max(s * c["y_in"], s * c["y_out"]), c["skirt_z0"], z0r + 0.01)
        ledge = bx(52.4, 92.5, min(s * c["ledge_y"], s * c["y_out"]), max(s * c["ledge_y"], s * c["y_out"]), 179.0, z0r + 0.01)
        cap = cap.union(side).union(ledge)
    for y in (-c["screw_y"], c["screw_y"]):
        cap = cap.cut(xcyl(1.7, c["x0"] - 1, 53.0, y, c["screw_z"]))
    return cap


def cap_screws():
    out = {}
    for i, y in enumerate((-CAP["screw_y"], CAP["screw_y"])):
        out[f"screw_M3x12_cap_{i}"] = xcyl(2.75, CAP["x0"] - 3, CAP["x0"], y, CAP["screw_z"]).union(xcyl(1.5, CAP["x0"] - 0.01, 60.5, y, CAP["screw_z"]))
        out[f"nut_M3_cap_{i}"] = (cq.Workplane("YZ").center(y, CAP["screw_z"]).polygon(6, 6.35).circle(1.55).extrude(2.4).translate((57.5, 0, 0)))
    return out


def cam_hood_local():
    """Half-ring visor over the lens, opening at least half_angle from the lens apex; back face taped to the cradle front."""
    h = HOOD
    t = math.tan(math.radians(h["half_angle"]))
    r0 = h["r_in"]
    r1 = r0 + (h["x1"] - h["x_lens"]) * t
    w = h["wall"]
    pts_o = [(h["x0"], r0 + w), (h["x_lens"], r0 + w), (h["x1"], r1 + w), (h["x1"], r1), (h["x_lens"], r0), (h["x0"], r0)]
    ring = (cq.Workplane("XZ").polyline([(x, r) for x, r in pts_o]).close()
            .revolve(360, (0, 0), (1, 0)))
    ring = ring.intersect(bx(h["x0"] - 1, h["x1"] + 1, -30, 30, 0, 30))
    return ring.translate((0, 0, h["z_lens"]))


def cam_hood(tilt=None):
    tilt = P["cam_tilt"] if tilt is None else tilt
    return cam_hood_local().rotate((0, 0, 0), (0, 1, 0), -tilt).translate((V4.layout(P)["pivot_x"], 0, P["cam_h"]))


# ---------------------------------------------------------------- F3 cover
def elec_cover():
    c = COVER
    x0, x1 = c["xi"]
    yi, w = c["yi"], c["wall"]
    zr0, zr1 = c["roof_z"]
    cv = bx(x0 - w, x1 + w, -yi - w, yi + w, c["z0"], zr1).cut(bx(x0, x1, -yi, yi, c["z0"] - 1, zr0))
    for i in range(7):                                                                       # roof vents
        x = x0 + 6 + i * 10.0
        for ys in (-24.0, 24.0):
            cv = cv.cut(bx(x, x + 3.0, ys - 16, ys + 16, zr0 - 1, zr1 + 1))
    cv = cv.cut(bx(x0 - w - 1, x0 + 1, -22, 22, c["z0"] - 1, 43.0))                          # rear: wires / USB
    cv = cv.cut(bx(x0 - w - 1, x0, -yi, yi, c["z0"] - 1, 29.0))                              # rear: clear of the battery holder
    cv = cv.cut(bx(x1 - 1, x1 + w + 1, -22, 22, c["z0"] - 1, 36.0))                          # front: sensor wires
    cv = cv.cut(bx(-46.0, 16.0, -yi - w - 1, -yi + 1, 27.0, 41.0))                           # -Y side: screw terminals
    for x in range(-40, 20, 12):                                                             # +Y side vents
        cv = cv.cut(bx(x, x + 4.0, yi - 1, yi + w + 1, 29.0, 42.0))
    hx0, hx1 = c["hook_x"]
    for s in (1, -1):                                                                        # snap hooks under the board
        a, b = s * (yi - c["hook_in"]), s * (yi + 0.01)
        cv = cv.union(bx(hx0, hx1, min(a, b), max(a, b), *c["hook_z"]))
        if s < 0:
            cv = cv.union(bx(hx0, hx1, -yi - w, -yi, c["hook_z"][0], 27.0))
    return cv


# ---------------------------------------------------------------- F4 lugs + strain relief
def tower_with_lugs(tw):
    for y, z in TOWER_LUGS:
        lug = bx(48.5, 52.6, y - 5, y + 5, z - 3, z + 3).cut(bx(50.5, 52.5, y - 2.5, y + 2.5, z - 5, z + 5))
        tw = tw.union(lug)
    for y in (-CAP["screw_y"], CAP["screw_y"]):
        tw = tw.cut(xcyl(1.7, 51.0, 59.0, y, CAP["screw_z"]))                                  # cap screw holes
    return tw


def plate_with_lugs(pl):
    for x, y in PLATE_LUGS:
        pl = pl.union(bx(x - 5, x + 5, y - 3, y + 3, T - 0.01, T + 5).cut(bx(x - 2.5, x + 2.5, y - 4, y + 4, T, T + 2.5)))
    return pl


def panel_with_shelf(pn):
    x0 = P2.P52["panel"]["x0"]
    ya, yb = SHELF["y"]
    za, zb = SHELF["z"]
    sh = bx(x0 + 2.9, SHELF["x1"], ya, yb, za, zb)
    sh = sh.cut(bx(SHELF["x1"] - 7, SHELF["x1"] - 4, ya - 1, ya + 3.5, za - 1, zb + 1))       # zip-tie side notches
    sh = sh.cut(bx(SHELF["x1"] - 7, SHELF["x1"] - 4, yb - 3.5, yb + 1, za - 1, zb + 1))
    return pn.union(sh)


# ---------------------------------------------------------------- build
def build_pod(pitch=None, yaw=None, optional=True):
    pitch = US["pitch_default"] if pitch is None else pitch
    yaw = P["us_yaw"] if yaw is None else yaw
    p, parts, env = _V52_BUILD()
    for k in [k for k in parts if k.startswith("us_bracket")]:
        del parts[k]
    for k in [k for k in env if k.startswith("hc_sr04")]:
        del env[k]
    for side in (1, -1):
        sp, se = us_assembly(side, yaw, pitch)
        parts.update(sp)
        env.update(se)
    parts["tower"] = tower_with_lugs(parts["tower"])
    parts["adapter_plate"] = plate_with_lugs(parts["adapter_plate"])
    parts["power_panel"] = panel_with_shelf(parts["power_panel"])
    parts["tower_cap"] = tower_cap()
    env.update(cap_screws())
    if optional:
        parts["cam_hood"] = cam_hood()
        parts["elec_cover"] = elec_cover()
    return p, parts, env


OPTIONAL = ("cam_hood", "elec_cover")


# ---------------------------------------------------------------- checks
def fov_check(items, yaw, pitch):
    """Vertices of the given parts inside a sensor cone (ASSUMED half-angles: camera 33, TF-Luna 1, HC-SR04 15 deg).
    Camera apex as v5.1/v5.2 (pivot + 8) and also at the modelled lens; HC-SR04 apex at the real transducer plane."""
    lay = V4.layout(P)

    def unit(ap, ay=0.0):
        cp, sp = math.cos(math.radians(ap)), math.sin(math.radians(ap))
        return (cp * math.cos(math.radians(ay)), cp * math.sin(math.radians(ay)), sp)
    a = math.radians(P["cam_tilt"])
    lx, lz = HOOD["x_lens"], HOOD["z_lens"]
    lens = (lay["pivot_x"] + lx * math.cos(a) - lz * math.sin(a), 0, P["cam_h"] + lx * math.sin(a) + lz * math.cos(a))
    sensors = {"camera": ((lay["pivot_x"] + 8, 0, P["cam_h"]), unit(P["cam_tilt"]), 33.0),
               "camera_lens": (lens, unit(P["cam_tilt"]), 33.0),
               "tf_luna": ((lay["pivot_x"] + 8, 0, P["luna_h"]), unit(P["luna_tilt"]), 1.0)}
    for s, nm in ((1, "L"), (-1, "R")):
        o, d = transducer_axis(yaw, pitch, s)
        sensors[f"hc_sr04_{nm}"] = (o, d, 15.0)
    hits = {}
    for nm, w in items.items():
        vs, _ = w.val().tessellate(0.5)
        for sn, (o, d, half) in sensors.items():
            if nm.startswith(sn + "__"):
                continue
            c = math.cos(math.radians(half))
            n = 0
            for v in vs:
                r = (v.x - o[0], v.y - o[1], v.z - o[2])
                L = math.sqrt(sum(t * t for t in r))
                if L > 0.2 and sum(q * b for q, b in zip(r, d)) / L > c + 1e-9:
                    n += 1
            if n:
                hits[f"{nm} in {sn}"] = n
    return {"cones_half_angle_deg": {k: v[2] for k, v in sensors.items()}, "vertices_inside": hits}


def us_pose_sweep(parts, env):
    """Yaw 0/15/30 x pitch 0..15: each HC assembly against the whole pod (both sides)."""
    others_p = {k: w for k, w in parts.items() if not k.startswith(("us_base", "us_carrier"))}
    others_e = {k: w for k, w in env.items() if not k.startswith(("hc_sr04", "screw_M3x8_uspitch"))}
    rest = dict(others_p, **others_e)
    out = {}
    for yaw in (0.0, 15.0, 30.0):
        for pitch in (0.0, 3.0, 6.0, 9.0, 12.0, 15.0):
            hits = []
            for side in (1, -1):
                sp, se = us_assembly(side, yaw, pitch)
                mine = dict(sp, **se)
                own = rest
                if yaw != P["us_yaw"]:                      # yaw screws/nuts follow the yaw arc in the plate
                    own = {k: w for k, w in rest.items() if not k.startswith(("screw_M3x12_us_", "nut_M3_us_"))}
                hits += P2.cross_hits(mine, own)
                # inside one assembly: carrier / sensor against the fixed base
                inner = {k: w for k, w in mine.items() if k.startswith(("us_carrier", "hc_sr04"))}
                fixed = {k: w for k, w in mine.items() if k.startswith("us_base")}
                hits += P2.cross_hits(inner, fixed)
            out[f"yaw{yaw:g}_pitch{pitch:g}"] = hits
    return out


def cam_tilt_check(parts, env):
    """Cap and hood over the camera tilt range: rotate bracket, camera, hood and camera screws with the tilt."""
    piv = (V4.layout(P)["pivot_x"], 0, P["cam_h"])
    moving = {"cam_bracket": parts["cam_bracket"], "cam_hood": cam_hood()}
    moving.update({k: w for k, w in env.items() if k.startswith(("esp32_cam", "screw_M3x8_cam"))})
    static = {k: parts[k] for k in ("tower", "tower_cap")}
    static.update({k: w for k, w in env.items() if k.startswith(("screw_M3x12_cap", "nut_M3_cap"))})
    out = {}
    for tilt in (-35, -25, -15, -5, 5):
        mv = {k: w.rotate(piv, (piv[0], 1, piv[2]), -(tilt - P["cam_tilt"])) for k, w in moving.items()}
        hits = P2.cross_hits(mv, static)
        hits += P2.cross_hits({"cam_hood": mv["cam_hood"]}, {k: w for k, w in mv.items() if k != "cam_hood"})
        out[str(tilt)] = hits
    return out


def tray_pull_check(parts, env):
    moving = {"battery_tray": parts["battery_tray"], "holder": env["battery_holder_2x18650"]}
    static = {k: parts[k] for k in ("power_panel", "adapter_plate", "pb_frame")}
    hits = []
    for dx in range(0, 61, 10):
        hits += [(dx,) + h for h in P2.cross_hits({k: w.translate((-dx, 0, 0)) for k, w in moving.items()}, static)]
    return hits


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    p, parts, env = build_pod()
    rep = {"status": "software check of ASSUMED geometry; not measured, not FEA, not printed, not for manufacture (PRELIMINARY)",
           "cadquery": cq.__version__, "US": US, "CAP": CAP, "HOOD": HOOD, "COVER": COVER, "TOWER_LUGS": TOWER_LUGS,
           "PLATE_LUGS": PLATE_LUGS, "SHELF": SHELF, "interference_tol_cm3": TOL, "optional_parts": OPTIONAL}
    rep["pod_interferences_cm3"] = V4.interference(parts, env, tol_cm3=TOL)
    print("pod interference", rep["pod_interferences_cm3"], round(time.time() - t0), flush=True)
    rep["pod_parts"] = {n: P2.solid_report(w, PLA) for n, w in parts.items()}
    rep["us_pose_sweep_hits_cm3"] = us_pose_sweep(parts, env)
    print("us sweep", {k: v[:2] for k, v in rep["us_pose_sweep_hits_cm3"].items() if v}, round(time.time() - t0), flush=True)
    rep["cam_tilt_sweep_hits_cm3"] = cam_tilt_check(parts, env)
    print("cam tilt", rep["cam_tilt_sweep_hits_cm3"], round(time.time() - t0), flush=True)
    rep["battery_tray_pull_hits_cm3"] = tray_pull_check(parts, env)
    rep["ground_table"] = ground_table()
    # ---- vehicle side (unchanged v5.2 parts, re-checked against the v5.3 pod)
    vparts = {"guide_A_L": P2.guide_a(1), "guide_A_R": P2.guide_a(-1), "bridge": P2.bridge(), "saddle": P2.saddle_local()}
    rep["vehicle_parts"] = {n: P2.solid_report(w, PETG) for n, w in vparts.items()}
    walls = {}
    gl = P2.guide_a_local(1)
    for k, t in P2.guide_a_tools(1).items():
        walls[f"guide_A::{k}"] = P2.min_wall(gl, t)
    for k, t in P2.bridge_tools().items():
        walls[f"bridge::{k}"] = P2.min_wall(vparts["bridge"], t)
    for k, t in P2.saddle_tools().items():
        walls[f"saddle::{k}"] = P2.min_wall(vparts["saddle"], t)
    rep["min_walls_mm_measured"] = {k: {"min_wall_mm": v[0], "feature_faces": v[1]} for k, v in walls.items()}
    rep["min_walls_pass_ge_3mm"] = all(v[0] is not None and v[0] >= 3.0 for v in walls.values())
    s_min, s_max = P2.spacing_range()
    mid = round((s_min + s_max) / 2, 1)
    rep["bridge_spacing_range_mm"] = {"min": s_min, "max": s_max}
    defs = [("deck", "A", None, None)]
    defs += [("bridge", o, D, s) for o in (0, 90) for D in (20, 35) for s in (s_min, mid, s_max)]
    defs += [("bars", o, D, 200.0) for o in (0, 90) for D in (20, 35)]
    pod_all = dict(parts, **{"ENV_" + k: w for k, w in env.items()})
    cases = {}
    for kind, o, D, s in defs:
        if kind == "deck":
            vp, ve = P2.deck_case()
            name = "deck_typeA"
        else:
            vp, ve = (P2.bridge_case if kind == "bridge" else P2.bars_case)(o, D, s)
            name = f"{kind}_{o}deg_D{D}_s{s}"
        veh = dict(vp, **ve)
        c = {"vehicle_internal_hits_cm3": P2.self_hits(veh), "vehicle_vs_pod_hits_cm3": P2.cross_hits(veh, pod_all),
             "slide_in_sweep_hits_cm3": P2.slide_check(parts, env, veh),
             "rail_vs_groove_cm3": {q: round(V5.overlap(V5.rail(q * P2.RAIL_Y)[0], vp["guide_A_L" if q > 0 else "guide_A_R"]), 6) for q in (1, -1)}}
        if kind != "deck":
            c["all_seated"] = all(v["seated"] for v in P2.seat_check(vp, ve).values())
        c["pass"] = (not c["vehicle_internal_hits_cm3"] and not c["vehicle_vs_pod_hits_cm3"] and not c["slide_in_sweep_hits_cm3"]
                     and all(v == 0 for v in c["rail_vs_groove_cm3"].values()) and c.get("all_seated", True))
        cases[name] = c
        print(name, c["pass"], round(time.time() - t0), flush=True)
    rep["vehicle_cases"] = cases
    # ---- FOV, access
    new = {k: parts[k] for k in ("tower", "adapter_plate", "power_panel", "tower_cap", "cam_hood", "elec_cover", "battery_door",
                                 "battery_tray", "pb_frame", "us_base_L", "us_base_R", "us_carrier_L", "us_carrier_R")}
    new.update({k: w for k, w in env.items() if k.startswith(("screw_M3x12_cap", "nut_M3_cap", "screw_M3x8_uspitch", "connector_gx20",
                                                              "dc_jack", "fuse_holder", "rocker", "battery_holder"))})
    vp, ve = P2.bridge_case(0, 35, s_max)
    new.update({"veh_" + k: w for k, w in dict(vp, **ve).items() if not k.startswith("tube_")})
    rep["fov_check"] = fov_check(new, P["us_yaw"], US["pitch_default"])
    rep["access_check"] = P2.access_check()
    print("fov", rep["fov_check"]["vertices_inside"], flush=True)
    # ---- mass and CoM
    def mass(ps, es):
        items = [(w.val().Volume() / 1000 * PLA, w) for w in ps.values()]
        for g, m in V51.COMP_MASS_V5.items():
            if g != "l298n":
                items.append((m, P2.group_shapes(es, g)))
        items.append((2 * 46.0 + V51.ENV_SRC["battery_holder_2x18650"]["mass_g"], es["battery_holder_2x18650"]))
        for k in ("bms_2s", "rocker_switch", "fuse_holder_5x20", "dc_jack_5521", "connector_gx20_12"):
            items.append((V51.ENV_SRC[k]["mass_g"], es[k]))
        return P2.com_of(items)
    m_all, c_all = mass(parts, env)
    m_base, c_base = mass({k: w for k, w in parts.items() if k not in OPTIONAL}, env)
    v52 = json.load(open(os.path.join(HERE, "..", "cad_v5_2", "out", "v5_2_report.json")))["mass_and_com"]
    rep["mass_and_com"] = {"pod_standard_g": round(m_base, 1), "pod_standard_com_mm": c_base,
                           "pod_with_options_g": round(m_all, 1), "pod_with_options_com_mm": c_all,
                           "optional_parts_100pct_PLA_g": {k: rep["pod_parts"][k]["mass_100pct_g"] for k in OPTIONAL},
                           "tower_cap_100pct_PLA_g": rep["pod_parts"]["tower_cap"]["mass_100pct_g"],
                           "v5_2_pod_g": v52["pod_R11_known_items_g"], "v5_2_com_mm": v52["pod_com_mm"],
                           "vehicle_adapter_unchanged_from_v5_2": {k: v for k, v in v52.items() if k.startswith("vehicle_adapter")},
                           "R11_pod_le_1kg_known_items": m_all <= 1000.0,
                           "note": "Same method and exclusions as v5.2 (printed parts 100 % PLA, sourced/ASSUMED component masses; "
                                   "fasteners, wiring, OLED, perfboard, capacitors, terminals excluded). Not weighed."}
    # ---- exports
    exp = dict(parts, **vparts)
    exp["us_base"] = us_base_local()
    exp["us_carrier"] = us_carrier_local(0.0)
    exp["cam_hood"] = cam_hood_local()
    names = ("adapter_plate", "tower", "power_panel", "battery_door", "battery_tray", "pb_frame", "tower_cap", "cam_hood",
             "elec_cover", "us_base", "us_carrier", "guide_A_L", "guide_A_R", "bridge", "saddle")
    for n in names:
        cq.exporters.export(exp[n], os.path.join(OUT, n + ".step"))
        cq.exporters.export(exp[n], os.path.join(OUT, n + ".stl"), tolerance=0.05, angularTolerance=0.2)

    def save(name, ps, es, prefix="ENV_"):
        a = cq.Assembly(name=name.split(".")[0])
        for n, w in ps.items():
            a.add(w, name=n)
        for n, w in es.items():
            a.add(w, name=prefix + n, color=cq.Color(*V4.color_of(n)) if n in V4.ROLE_OF else None)
        a.save(os.path.join(OUT, name))
    save("gp36_pod_v5_3_assembly.step", parts, env)
    for nm, (vp, ve) in (("bridge_0deg_D35_mid", P2.bridge_case(0, 35, mid)), ("bridge_90deg_D20_mid", P2.bridge_case(90, 20, mid)),
                         ("deck_typeA", P2.deck_case()), ("bars_0deg_D35_s200", P2.bars_case(0, 35, 200.0))):
        save(f"vehicle_adapter_{nm}.step", vp, ve)
    rep["exports_reopen_valid"] = {n: bool(cq.importers.importStep(os.path.join(OUT, n + ".step")).val().isValid()) for n in names}
    allrep = list(rep["pod_parts"].values()) + list(rep["vehicle_parts"].values())
    rep["all_checks_pass"] = bool(
        not rep["pod_interferences_cm3"] and not any(rep["us_pose_sweep_hits_cm3"].values())
        and not any(rep["cam_tilt_sweep_hits_cm3"].values()) and not rep["battery_tray_pull_hits_cm3"]
        and all(c["pass"] for c in cases.values())
        and all(r["valid"] and r["solids"] == 1 and r.get("fits_assumed_bed", True) for r in allrep)
        and not rep["fov_check"]["vertices_inside"] and rep["min_walls_pass_ge_3mm"]
        and all(rep["access_check"][k]["pass_ge_15mm_to_other_items"] for k in ("switch", "jack"))
        and all(rep["exports_reopen_valid"].values()))
    rep["vehicle_case_count"] = len(cases)
    rep["run_seconds"] = round(time.time() - t0)
    with open(os.path.join(OUT, "v5_3_report.json"), "w") as f:
        json.dump(rep, f, indent=1, default=str)
    bad = {n: r for n, r in list(rep["pod_parts"].items()) + list(rep["vehicle_parts"].items())
           if not (r["valid"] and r["solids"] == 1 and r.get("fits_assumed_bed", True))}
    print(json.dumps({k: rep[k] for k in ("battery_tray_pull_hits_cm3", "min_walls_pass_ge_3mm", "access_check", "mass_and_com",
                                          "exports_reopen_valid", "vehicle_case_count", "all_checks_pass")}, indent=1, default=str))
    print("BAD PARTS:", json.dumps(bad))


if __name__ == "__main__":
    main()
