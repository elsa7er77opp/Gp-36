"""pod_v5_4.py - PRELIMINARY pod v5.4 = v5.3 changed to the parts Ahmed actually ordered (Gravity Electronics quote 6598,
11/12/2026). Owner request: Ahmed, chat 2026-12-11 20:15 ("adjust the screws and the switch hole to what we have").
Imports the UNCHANGED v5.3 model (../cad_v5_3/pod_v5_3.py) and patches only these features; older folders are not written.

  K1 No heat-set inserts were bought. Every M3 insert pilot (4.0 mm) becomes a 2.7 mm pilot so an M3 machine screw cuts its
     own thread in the plastic: cam + LiDAR tilt-bracket ears, HC-SR04 carrier ears, battery-door screw boss, guide lock.
  K2 Rocker switch: bought "ON/OFF switch 2 pins 17 x 11 mm". Panel cutout 21.2 x 15.0 -> 17.2 x 11.2 (ASSUMED: the shop
     size is the body / panel-hole size; MEASURE the switch before printing power_panel).
  K3 Screw lengths mapped to the bought M3 x 8 and M3 x 12 only (see fastener table in the report); nothing else changed.
Everything else (dimensions, holes, checks) is v5.3. All component sizes are still ASSUMED; nothing measured.
Run:  python pod_v5_4.py  -> out/
"""
import json
import os
import shutil
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad_v5_3"))
import pod_v5_3 as P3  # noqa: E402

cq, V4, V5, P2 = P3.cq, P3.V4, P3.V5, P3.P2
bx, xcyl, T = P3.bx, P3.xcyl, P3.T
OUT = os.path.join(HERE, "out")
SELF_TAP_D = 2.7                     # M3 thread-forming pilot in PLA / PETG (was 4.0 heat-set insert pilot)
SWITCH_CUT = (17.2, 11.2)            # (along Y, along Z) mm, ASSUMED from the listing "17 x 11 mm" + 0.2 clearance


# ---------------------------------------------------------------- K1 tilt brackets (copy of V4.tilt_bracket, pilot only)
def tilt_bracket(p, z, tilt, module_hwd):
    mh, mw, md = module_hwd
    wall = 2.4
    inner = p["tower_wid"] - 2 * p["flange_t"]
    ear_t = 5.0
    ear_y = inner / 2 - 0.5 - ear_t / 2
    cradle = V4.box((md + wall, mw + 2 * wall, mh + 2 * wall), (6, 0, 0))
    cradle = cradle.cut(V4.box((md, mw, mh), (6 - wall / 2 - 0.01, 0, 0)))
    cradle = cradle.cut(V4.box((10, mw - 6, mh - 6), (6 + md / 2, 0, 0)))
    br = cradle
    for s in (-1, 1):
        ear = V4.box((22, ear_t, 30), (2, s * ear_y, -6))
        bridge = V4.box((md + wall, abs(ear_y) - (mw / 2 + wall) + ear_t / 2, 6),
                        (6, s * ((mw / 2 + wall) + abs(ear_y) - ear_t / 2) / 2 + s * ear_t / 4, -mh / 2 + 3))
        br = br.union(ear).union(bridge)
        for zz in (0.0, -p["lock_r"]):
            ins = cq.Workplane("XZ").center(0, zz).circle(SELF_TAP_D / 2).extrude(ear_t / 2 + 0.1, both=True).translate((0, s * ear_y, 0))
            br = br.cut(ins)
    br = br.rotate((0, 0, 0), (0, 1, 0), -tilt)
    return br.translate((V4.layout(p)["pivot_x"], 0, z))


# ---------------------------------------------------------------- K1 HC-SR04 carrier (copy of P3.us_carrier_local, pilot only)
def us_carrier_local(pitch):
    US, P = P3.US, P3.P
    xp, zp, r, er = US["xp"], US["zp"], US["lock_r"], US["ear_r"]
    fx0, fx1 = US["face_x"]
    fz0, fz1 = US["face_z"]
    br = bx(fx0, fx1, -US["face_y"], US["face_y"], fz0, fz1)
    for dy in (-13, 13):
        br = br.cut(cq.Workplane("YZ").center(dy, P["us_h"]).circle(8.3).extrude(40).translate((-5, 0, 0)))
    for dy in (-21.27, 21.27):
        for dz in (-9.0, 8.6):
            br = br.cut(cq.Workplane("YZ").center(dy, P["us_h"] + dz).circle(1.2).extrude(40).translate((-5, 0, 0)))
    dx = fx0 - 9.0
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
        for cx in (xp - r, xp):
            br = br.cut(cq.Workplane("XZ").center(cx, zp).circle(SELF_TAP_D / 2).extrude(2.55, both=True).translate((0, s * 10.5, 0)))
    return P3._pitch(br, pitch)


# ---------------------------------------------------------------- K1 + K2 power panel (copy of P2.power_panel)
def face_cut(y, z, kind, x0):
    if kind == "switch":
        return bx(x0 - 1, x0 + 4, y - SWITCH_CUT[0] / 2, y + SWITCH_CUT[0] / 2, z - SWITCH_CUT[1] / 2, z + SWITCH_CUT[1] / 2)
    d = {"conn": 20.2, "jack": 11.0, "fuse": 12.5}[kind]
    return xcyl(d / 2, x0 - 1, x0 + 4, y, z)


def power_panel():
    P52 = P2.P52
    pn = P52["panel"]
    x0, x1 = pn["x0"], pn["x0"] + pn["t"]
    p = bx(x0, x1, -pn["y"], pn["y"], T, pn["z1"]).edges("|X").fillet(3)
    p = p.cut(bx(x0 - 1, x1 + 1, -pn["open_y"], pn["open_y"], T - 1, pn["open_z1"]))
    fy0, fy1 = pn["foot_y"]
    for s in (-1, 1):
        foot = bx(x1, pn["foot_x1"], min(s * fy0, s * fy1), max(s * fy0, s * fy1), T, pn["foot_z1"])
        lip = bx(x1, pn["foot_x1"], min(s * pn["lip_y0"], s * fy0), max(s * pn["lip_y0"], s * fy0), *pn["lip_z"])
        gus = bx(x1, x1 + 8, min(s * 47.0, s * 50.0), max(s * 47.0, s * 50.0), pn["foot_z1"], 70.0)
        p = p.union(foot).union(lip).union(gus)
    p = p.union(bx(x1, x1 + 8, 13.5, 16.5, pn["open_z1"], 65.0))
    for (y, z) in (pn["door_screw"], pn["door_pin"]):
        p = p.union(xcyl(pn["boss_r"], x1 - 0.5, x1 + 6, y, z))
    y, z = pn["door_screw"]
    p = p.cut(xcyl(SELF_TAP_D / 2, x0 - 1, x1 + 6.5, y, z))          # was 4.0 x 7 insert pilot; now 2.7 x 9.5 for M3 x 12
    y, z = pn["door_pin"]
    p = p.cut(xcyl(2.2, x0 - 1, x1 + 3, y, z))
    for k in ("conn", "jack", "switch", "fuse"):
        p = p.cut(face_cut(*P52[k], k, x0))
    for x, y in pn["foot_screws"]:
        p = V4.zcut(p, x, y, 3.4)
    return p


def apply():
    V4.tilt_bracket = tilt_bracket
    P3.us_carrier_local = us_carrier_local
    P2.face_cut = face_cut
    P2.power_panel = power_panel
    P2.GA["insert_d"] = SELF_TAP_D
    V5.I["insert_d"] = SELF_TAP_D
    P3.OUT = OUT


# ---------------------------------------------------------------- K3 fastener table (from the modelled screws + listed holes)
BOUGHT = {"M3x8": 10, "M3x12": 10, "M3 nut": 20, "M3x10": 0, "M3x30": 0, "M6 bolt": 0, "M6 nut": 0, "M2 screw": 0}
FASTENERS = [
    # where, qty, v5.3 fastener, v5.4 fastener, note
    ("cam bracket pivot + lock (tower flange -> ear)", 4, "M3x8 + insert", "M3x8 self-tap", "pilot 2.7"),
    ("LiDAR bracket pivot + lock", 4, "M3x8 + insert", "M3x8 self-tap", "pilot 2.7"),
    ("HC-SR04 carrier pitch pivot + lock (2 per side, 2 sensors)", 8, "M3x8 + insert", "M3x8 self-tap", "pilot 2.7"),
    ("HC-SR04 base yaw pivot + lock (to plate)", 4, "M3x12 + nut", "M3x12 + nut", "unchanged"),
    ("tower foot to plate", 2, "M3x12 + nut", "M3x12 + nut", "unchanged"),
    ("tower cap to tower", 2, "M3x12 + nut", "M3x12 + nut", "unchanged"),
    ("battery door to panel", 1, "M3x10 + insert", "M3x12 self-tap", "pilot 2.7 x 9.5"),
    ("power panel feet to plate", 4, "M3x10 + nut", "M3x12 + nut", "M3x10 reached only the nut face (0 mm thread in the nut, "
     "calculated from v5.2 env: head on foot top z 10, shank 10, nut z -2.4..0); M3x12 gives 2 mm, M3x16 would be better"),
    ("perfboard frame posts (plate -> post -> perfboard)", 4, "M3x30 + nut", "M3x30 + nut", "NOT bought"),
    ("guide_A lock screw (PETG, into the rail)", 2, "M3 + insert", "M3x8 self-tap", "pilot 2.7"),
    ("guide_A to deck", 4, "M6 bolt + nut", "M6 bolt + nut", "NOT bought; length depends on the car deck"),
    ("battery holder to tray (nut pockets)", 2, "M3 + nut", "M3x8 + nut", "holder holes ASSUMED"),
    ("HC-SR04 board to carrier (4 x M2 per sensor)", 8, "M2", "M2 (or tape / zip tie)", "NOT bought"),
]


def fastener_table():
    need = {}
    for _, q, _, f, _ in FASTENERS:
        k = ("M3x8" if f.startswith("M3x8") else "M3x12" if f.startswith("M3x12") else "M3x30" if f.startswith("M3x30")
             else "M6 bolt" if f.startswith("M6") else "M2 screw" if f.startswith("M2") else f)
        need[k] = need.get(k, 0) + q
        if "+ nut" in f:
            nk = "M6 nut" if f.startswith("M6") else "M3 nut"
            need[nk] = need.get(nk, 0) + q
    return {k: {"need": v, "bought": BOUGHT.get(k, 0), "to_buy": max(0, v - BOUGHT.get(k, 0))} for k, v in need.items()}


if __name__ == "__main__":
    apply()
    os.makedirs(OUT, exist_ok=True)
    P3.main()
    src = os.path.join(OUT, "v5_3_report.json")          # P3.main writes this name; keep the v5.4 copy only
    rep = json.load(open(src))
    rep["status"] = "v5.4 = v5.3 + K1 self-tap pilots, K2 switch cutout, K3 fastener map; ASSUMED geometry, not measured, not printed"
    rep["v5_4_changes"] = {"SELF_TAP_D_mm": SELF_TAP_D, "SWITCH_CUT_mm": SWITCH_CUT,
                           "fasteners": [dict(zip(("where", "qty", "v5_3", "v5_4", "note"), f)) for f in FASTENERS],
                           "fastener_totals": fastener_table()}
    # print pose of the tilt brackets and IMU plates (not exported by v5.3)
    saved = {k: V4.PARAMS[k] for k in ("cam_tilt", "luna_tilt")}
    V4.PARAMS.update({"cam_tilt": 0.0, "luna_tilt": 0.0})
    _, p0, _ = P3.build_pod(optional=False)
    V4.PARAMS.update(saved)
    for n in ("cam_bracket", "luna_bracket", "imu_plate_L", "imu_plate_R"):
        w = p0[n]
        bb = w.val().BoundingBox()
        w = w.translate((-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))
        cq.exporters.export(w, os.path.join(OUT, n + ".step"))
        cq.exporters.export(w, os.path.join(OUT, n + ".stl"), tolerance=0.05, angularTolerance=0.2)
    with open(os.path.join(OUT, "v5_4_report.json"), "w") as f:
        json.dump(rep, f, indent=1, default=str)
    os.remove(src)
    print(json.dumps(rep["v5_4_changes"]["fastener_totals"], indent=1))
    print("all_checks_pass", rep.get("all_checks_pass"))
