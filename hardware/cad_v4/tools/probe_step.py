import sys, cadquery as cq
f = sys.argv[1]
s = cq.importers.importStep(f)
sol = s.solids().vals()
print(f.split('/')[-1], 'solids', len(sol))
rows = []
for i, v in enumerate(sol):
    bb = v.BoundingBox(); rows.append((v.Volume(), i, bb))
for vol, i, bb in sorted(rows, key=lambda r: -r[0])[:8]:
    print(f" #{i:3d} vol={vol:8.1f} x[{bb.xmin:6.1f},{bb.xmax:6.1f}] y[{bb.ymin:6.1f},{bb.ymax:6.1f}] z[{bb.zmin:6.1f},{bb.zmax:6.1f}]")
if len(sol) == 1 and len(sys.argv) > 2:
    v = sol[0]
    for (x0, x1, z0, z1) in [(-1, 1, 9, 11), (-1, 1, 1, 3), (-18, -16, 9, 11)]:
        cut = v.intersect(cq.Solid.makeBox(x1 - x0, 60, z1 - z0, cq.Vector(x0, -30, z0)))
        bb = cut.BoundingBox()
        print(f" slice x[{x0},{x1}] z[{z0},{z1}] -> y[{bb.ymin:.2f},{bb.ymax:.2f}]")
