"""pod_interface_v5.py - PRELIMINARY pod-to-car interface (dovetail rails + per-car guide blocks). 2026-11-23.

Imports the UNCHANGED v4 model (../cad_v4/pod_cad.py). Replaces only the adapter plate by plate + two integral dovetail
rails under it, and adds two car-side guide blocks (placeholder, one pair per car). ALL interface dimensions are ASSUMED
(cars not received, car CAD/holes unknown). Print: plate upside down (rails up); guides flat. Test-print a short rail piece
first to tune the clearance.
Axes as v4: X forward, Y left, Z up, origin = centre of plate bottom face. Rails and guides sit BELOW z=0.
Run: python pod_interface_v5.py  -> out/ (STEP, STL, report json)
"""
import json, math, os, sys
sys.dont_write_bytecode = True                 # keep hardware/cad_v4 untouched (no __pycache__ writes)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad_v4"))
import cadquery as cq
import components as V4_COMPONENTS
import pod_cad as V4

V4_COMPONENTS.CACHE = os.path.join(HERE, "_vendor_cache")   # never write into cad_v4/vendor_models/_cache
OUT = os.path.join(HERE, "out")
BED = (220.0, 220.0, 250.0)                    # ASSUMED printer volume
I = {
    "rail_y": 30.0,                        # rail centre lines at y = +-30 (clear of plate holes; verified by interference check)
    "rail_x0": -55.0, "rail_x1": 90.0,     # rail extent along X (LM2596 slots start at x=-61)
    "root_w": 12.0, "height": 6.0, "flank_deg": 30.0,   # male dovetail: narrow at plate, wide at tip (60 deg included)
    "clear": 0.3,                          # clearance per flank, ASSUMED (tune by test print)
    "guide_len": 150.0, "guide_w": 50.0, "guide_h": 10.0, "front_wall": 10.0,
    "lock_d": 3.4, "lock_x": 25.0,         # M3 set screw through the outer wall, between the two M6 bolts
    "slot_w": 6.6, "slot_l": 18.0, "pocket_w": 13.0, "pocket_d": 4.0,   # M6 slots along X + head pockets (pattern unknown)
    "bolt_y_offset": 17.0,                 # bolt line from the rail centre, clear of groove and outer wall
    "neck": 5.0,                           # straight rail neck: guide top sits 5 mm below the plate so the v4 M3 screws/nuts
                                           # (down to z=-4) clear the guides while the pod slides in from the rear
    "insert_d": 4.0, "insert_depth": 6.0,  # M3 heat-set insert pilot in the outer wall (size ASSUMED, check the insert sheet)
}

def profile(grow=0.0):
    """Dovetail section. With grow > 0 the flanks stay parallel to the rail flanks (constant horizontal gap = grow)."""
    r, h, f = I["root_w"], I["height"], I["flank_deg"]
    t = math.tan(math.radians(f))
    tip = r + 2 * h * t
    tip_half = tip / 2 + grow + grow * t
    return [(-r / 2 - grow, 0.0), (r / 2 + grow, 0.0), (tip_half, -h - grow), (-tip_half, -h - grow)], tip

def rail(y):
    _, tip = profile()
    r, h, s = I["root_w"], I["height"], I["neck"]
    pts = [(-r / 2, 0.0), (r / 2, 0.0), (r / 2, -s), (tip / 2, -s - h), (-tip / 2, -s - h), (-r / 2, -s)]
    return cq.Workplane("YZ").polyline(pts).close().extrude(I["rail_x1"] - I["rail_x0"]).translate((I["rail_x0"], y, 0)), tip

def plate_v5(p):
    pl = V4.adapter_plate(p)
    for s in (-1, 1):
        pl = pl.union(rail(s * I["rail_y"])[0])
    return pl, rail(0)[1]

def guide(side):
    L, W, H, fw = I["guide_len"], I["guide_w"], I["guide_h"], I["front_wall"]
    gl = L - fw
    x_front_inner = I["rail_x1"]                 # rail front face touches the groove end wall
    x0, x1 = x_front_inner - gl, x_front_inner + fw
    yc = side * I["rail_y"]
    blk = cq.Workplane("XY").box(x1 - x0, W, H).translate(((x0 + x1) / 2, yc, -H / 2)).edges("|Z").fillet(3)
    pts, _ = profile(grow=I["clear"])
    groove = cq.Workplane("YZ").polyline(pts).close().extrude(gl + 5).translate((x0 - 5, yc, 0))
    blk = blk.cut(groove)
    zl = -I["height"] / 2
    outer = yc + side * W / 2
    d = (0, -side, 0)
    cyl = cq.Solid.makeCylinder(I["lock_d"] / 2, W / 2 + 1, cq.Vector(I["lock_x"], outer + side * 1, zl), cq.Vector(*d))
    blk = blk.cut(cq.Workplane("XY").add(cyl))
    pilot = cq.Solid.makeCylinder(I["insert_d"] / 2, I["insert_depth"] + 1, cq.Vector(I["lock_x"], outer + side * 1, zl), cq.Vector(*d))
    blk = blk.cut(cq.Workplane("XY").add(pilot))
    ys = yc + side * I["bolt_y_offset"]
    for x in (x0 + 14, x1 - 14):
        blk = blk.cut(cq.Workplane("XY").center(x, ys).slot2D(I["slot_l"], I["slot_w"], 0).extrude(60, both=True))
        blk = blk.cut(cq.Workplane("XY").workplane(offset=-I["pocket_d"]).center(x, ys)
                      .slot2D(I["slot_l"] + 6, I["pocket_w"], 0).extrude(I["pocket_d"] + 1))
    return blk.translate((0, 0, -I["neck"]))

def overlap(a, b, tol=0.001):
    return a.val().intersect(b.val()).Volume() / 1000.0

def tower_section(p, tw, z):
    """Section properties about the section centroid. Iyy = int(x^2) resists fore-aft bending, Ixx = int(y^2) lateral."""
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    slab = tw.intersect(cq.Workplane("XY").box(300, 300, 0.2).translate((0, 0, z)))
    faces = slab.faces(">Z").vals()
    pr = GProp_GProps()
    for face in faces:
        one = GProp_GProps(); BRepGProp.SurfaceProperties_s(face.wrapped, one); pr.Add(one)
    m = pr.MatrixOfInertia()
    A = pr.Mass(); c = pr.CentreOfMass()
    bb = slab.val().BoundingBox()
    return {"z": z, "faces": len(faces), "area_mm2": round(A, 1), "centroid_x_mm": round(c.X(), 2),
            "Iyy_fore_aft_mm4": round(m.Value(2, 2), 1), "Ixx_lateral_mm4": round(m.Value(1, 1), 1),
            "Izz_polar_mm4": round(m.Value(3, 3), 1), "c_fore_aft_mm": round(max(bb.xmax - c.X(), c.X() - bb.xmin), 2),
            "c_lateral_mm": round(max(bb.ymax - c.Y(), c.Y() - bb.ymin), 2)}

def inside(wp, x, y, z):
    return any(s.isInside(cq.Vector(x, y, z), 1e-4) for s in wp.solids().vals())

def geometry_checks(parts):
    """Point probes on the built solids. Each entry must be True."""
    out = {}
    h, c = I["height"], I["clear"]
    t = math.tan(math.radians(I["flank_deg"]))
    x1 = I["rail_x1"] + I["front_wall"]
    x0 = I["rail_x1"] - (I["guide_len"] - I["front_wall"])
    for side, n in ((1, "car_guide_L"), (-1, "car_guide_R")):
        g, yc = parts[n].translate((0, 0, I["neck"])), side * I["rail_y"]   # probes use guide-local z (top = 0)
        hw = lambda z: I["root_w"] / 2 + c + z * t             # groove half-width at depth z
        ys = yc + side * I["bolt_y_offset"]
        out[n] = {
            "groove_open_at_centre": not inside(g, 20, yc, -3),
            "groove_open_at_rear": not inside(g, x0 + 0.5, yc, -3),
            "front_stop_closed": inside(g, I["rail_x1"] + I["front_wall"] / 2, yc, -3),
            "groove_flank_material_present": inside(g, 20, yc + side * (hw(3) + 0.5), -3),
            "lock_hole_open_in_wall": not inside(g, I["lock_x"], yc + side * (I["guide_w"] / 2 - 2), zl_lock()),
            "lock_hole_reaches_groove": not inside(g, I["lock_x"], yc + side * (hw(3) + 0.5), zl_lock()),
            "m6_slots_through": all(not inside(g, x, ys, -8) for x in (x0 + 14, x1 - 14)),
            "m6_slots_along_x": all(not inside(g, x + I["slot_l"] / 2 - 1, ys, -8) and inside(g, x, ys + side * (I["slot_w"] / 2 + 0.5), -8)
                                    for x in (x0 + 14, x1 - 14)),
            "outer_wall_intact_at_pockets": all(inside(g, x, yc + side * (I["guide_w"] / 2 - 0.5), -2) for x in (x0 + 14, x1 - 14)),
            "groove_wall_intact_at_pockets": all(inside(g, x, yc + side * (hw(2) + 0.5), -2) for x in (x0 + 14, x1 - 14)),
            "guide_top_at_neck_depth": abs(parts[n].val().BoundingBox().zmax + I["neck"]) <= 1e-6,
            "insert_pilot_open": not inside(g, I["lock_x"], yc + side * (I["guide_w"] / 2 - 0.5), zl_lock() + I["lock_d"] / 2 + 0.15),
        }
    pw = I["pocket_w"] / 2
    out["min_wall_mm"] = {"pocket_to_outer_wall": round(I["guide_w"] / 2 - I["bolt_y_offset"] - pw, 3),
                          "pocket_to_groove_at_pocket_floor": round(I["bolt_y_offset"] - pw - (I["root_w"] / 2 + c + I["pocket_d"] * t), 3),
                          "slot_to_groove_at_bottom": round(I["bolt_y_offset"] - I["slot_w"] / 2 - (I["root_w"] / 2 + c + (h + c) * t), 3),
                          "floor_under_groove": round(I["guide_h"] - h - c, 3)}
    pts, tip = profile(grow=c)
    out["flank_gap_horizontal_mm"] = {"root": round(pts[1][0] - I["root_w"] / 2, 3),
                                      "rail_tip": round((I["root_w"] / 2 + c + h * t) - tip / 2, 3)}
    return out

def zl_lock():
    return -I["height"] / 2

def bed_fit(bb):
    a, b = sorted((bb.xlen, bb.ylen), reverse=True), sorted(BED[:2], reverse=True)
    return a[0] <= b[0] and a[1] <= b[1] and bb.zlen <= BED[2]

def build_all():
    p = V4.PARAMS
    parts, env = V4.build(p)
    plate, tip = plate_v5(p)
    parts["adapter_plate"] = plate
    parts["car_guide_L"], parts["car_guide_R"] = guide(+1), guide(-1)
    return p, parts, env, tip

def main():
    os.makedirs(OUT, exist_ok=True)
    p, parts, env, tip = build_all()
    hits = V4.interference(parts, env, tol_cm3=0.001)
    rail_vs_guide = {s: round(overlap(rail(s * I["rail_y"])[0], parts["car_guide_L" if s > 0 else "car_guide_R"]), 6) for s in (1, -1)}
    rep = {"status": "software check of ASSUMED geometry; not measured, not FEA, not for manufacture",
           "cadquery": cq.__version__, "interface_params": I, "rail_tip_width_mm": round(tip, 2), "interference_tol_cm3": 0.001,
           "interferences_cm3": hits, "rail_vs_guide_overlap_cm3": rail_vs_guide, "assumed_bed_mm": BED,
           "geometry_checks": geometry_checks(parts), "parts": {}}
    low = min(w.val().BoundingBox().zmin for k, w in list(parts.items()) + [("c_" + k, v) for k, v in env.items()]
              if k != "adapter_plate" and not k.startswith("car_guide"))
    rep["slide_clearance"] = {"lowest_pod_hardware_z_mm": round(low, 3), "guide_top_z_mm": -I["neck"],
                              "vertical_gap_mm": round(low + I["neck"], 3),
                              "note": "gap > 0 means no pod hardware can hit the guides anywhere along the slide"}
    rep["camera_height_above_deck_mm"] = {"formula": "guide_h + neck + cam_h", "value": I["guide_h"] + I["neck"] + p["cam_h"]}
    for n in parts:
        v = parts[n].val(); bb = v.BoundingBox()
        rep["parts"][n] = {"volume_cm3": round(v.Volume() / 1000, 2), "pla_100pct_g": round(v.Volume() / 1000 * 1.24, 1),
                           "bbox_mm": [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)], "valid": v.isValid(),
                           "solids": len(parts[n].solids().vals()), "fits_assumed_bed": bed_fit(bb)}
    for n in ("adapter_plate", "car_guide_L", "car_guide_R"):
        cq.exporters.export(parts[n], os.path.join(OUT, n + ".step"))
        cq.exporters.export(parts[n], os.path.join(OUT, n + ".stl"), tolerance=0.05, angularTolerance=0.2)
    rep["tower_sections"] = [tower_section(p, parts["tower"], z) for z in (40.0, 80.0, 130.0, 150.0)]
    asm = cq.Assembly(name="gp36_pod_v5_interface")
    for n, w in parts.items():
        asm.add(w, name=n)
    asm.save(os.path.join(OUT, "gp36_pod_v5_parts_assembly.step"))
    json.dump(rep, open(os.path.join(OUT, "v5_report.json"), "w"), indent=1)
    print(json.dumps(rep, indent=1))

if __name__ == "__main__":
    main()
