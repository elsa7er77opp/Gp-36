import sys, cadquery as cq
f = sys.argv[1]; s = cq.importers.importStep(f)
sol = sorted(s.solids().vals(), key=lambda v: -v.Volume())[0]   # largest solid = PCB
bb = sol.BoundingBox(); print(f.split('/')[-1], f"PCB x[{bb.xmin:.2f},{bb.xmax:.2f}] y[{bb.ymin:.2f},{bb.ymax:.2f}] z[{bb.zmin:.2f},{bb.zmax:.2f}]")
seen = set()
for e in sol.Edges():
    if e.geomType() == "CIRCLE":
        r = round(e.radius(), 2); c = e.arcCenter()
        key = (round(c.x, 1), round(c.y, 1), r)
        if key not in seen and r >= 0.8:
            seen.add(key); print(f"  hole r={r} at ({c.x:.2f},{c.y:.2f}) z={c.z:.2f}")
