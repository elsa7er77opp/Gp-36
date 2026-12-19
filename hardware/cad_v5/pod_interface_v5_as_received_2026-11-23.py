"""pod_interface_v5.py - PRELIMINARY pod-to-car interface (dovetail rails + per-car guide blocks). 2026-11-23.

Imports the UNCHANGED v4 model (../cad_v4/pod_cad.py). Replaces only the adapter plate by plate + two integral dovetail
rails under it, and adds two car-side guide blocks (placeholder, one pair per car). ALL interface dimensions are ASSUMED
(cars not received, car CAD/holes unknown). Print: plate upside down (rails up); guides flat. Test-print a short rail piece
first to tune the clearance.
Axes as v4: X forward, Y left, Z up, origin = centre of plate bottom face. Rails and guides sit BELOW z=0.
Run: python pod_interface_v5.py  -> out/ (STEP, STL, report json)
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cad_v4"))
import cadquery as cq
import pod_cad as V4

OUT = os.path.join(HERE, "out")
I = {
    "rail_y": 30.0,                        # rail centre lines at y = +-30 (clear of plate holes; verified by interference check)
    "rail_x0": -55.0, "rail_x1": 90.0,     # rail extent along X (LM2596 slots start at x=-61)
    "root_w": 12.0, "height": 6.0, "flank_deg": 30.0,   # male dovetail: narrow at plate, wide at tip (60 deg included)
    "clear": 0.3,                          # clearance per flank, ASSUMED (tune by test print)
    "guide_len": 150.0, "guide_w": 50.0, "guide_h": 10.0, "front_wall": 10.0,
    "lock_d": 3.4, "lock_x": -35.0,        # M3 set screw through the outer wall onto the rail flank
    "slot_w": 6.6, "slot_l": 18.0, "pocket_w": 13.0, "pocket_d": 4.0,   # M6 bolt slots + head pockets (pattern unknown)
}

def profile(grow=0.0):
    r, h, f = I["root_w"], I["height"], I["flank_deg"]
    tip = r + 2 * h * math.tan(math.radians(f))
    return [(-r / 2 - grow, 0.0), (r / 2 + grow, 0.0), (tip / 2 + grow, -h - grow), (-tip / 2 - grow, -h - grow)], tip

def rail(y):
    pts, tip = profile()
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
    ys = yc + side * 17.4
    for x in (x0 + 14, x1 - 14):
        blk = blk.cut(cq.Workplane("XY").center(x, ys).slot2D(I["slot_l"], I["slot_w"], 90).extrude(60, both=True))
        blk = blk.cut(cq.Workplane("XY").workplane(offset=-I["pocket_d"]).center(x, ys)
                      .slot2D(I["slot_l"] + 6, I["pocket_w"], 90).extrude(I["pocket_d"] + 1))
    return blk

def overlap(a, b, tol=0.001):
    return a.val().intersect(b.val()).Volume() / 1000.0

def tower_section(p, tw, z):
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    slab = tw.intersect(cq.Workplane("XY").box(300, 300, 0.2).translate((0, 0, z)))
    face = slab.faces(">Z").val()
    pr = GProp_GProps(); BRepGProp.SurfaceProperties_s(face.wrapped, pr)
    m = pr.MatrixOfInertia()
    A = pr.Mass(); c = pr.CentreOfMass()
    return {"z": z, "area_mm2": round(A, 1), "centroid_x_mm": round(c.X(), 2),
            "Iyy_fore_aft_mm4": round(m.Value(2, 2), 1), "Izz_lateral_mm4": round(m.Value(3, 3), 1)}

def main():
    os.makedirs(OUT, exist_ok=True)
    p = V4.PARAMS
    parts, env = V4.build(p)
    plate, tip = plate_v5(p)
    parts["adapter_plate"] = plate
    parts["car_guide_L"], parts["car_guide_R"] = guide(+1), guide(-1)
    hits = V4.interference(parts, env, tol_cm3=0.001)
    rail_vs_guide = {s: round(overlap(rail(s * I["rail_y"])[0], parts["car_guide_L" if s > 0 else "car_guide_R"]), 4) for s in (1, -1)}
    rep = {"interface_params": I, "rail_tip_width_mm": round(tip, 2), "interferences_cm3": hits,
           "rail_vs_guide_overlap_cm3": rail_vs_guide, "parts": {}}
    for n in ("adapter_plate", "car_guide_L", "car_guide_R"):
        v = parts[n].val(); bb = v.BoundingBox()
        rep["parts"][n] = {"volume_cm3": round(v.Volume() / 1000, 1), "pla_100pct_g": round(v.Volume() / 1000 * 1.24, 1),
                           "bbox_mm": [round(bb.xlen, 1), round(bb.ylen, 1), round(bb.zlen, 1)], "valid": v.isValid(),
                           "solids": len(parts[n].solids().vals())}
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
