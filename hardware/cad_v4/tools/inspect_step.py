import sys, cadquery as cq
for f in sys.argv[1:]:
    try:
        s = cq.importers.importStep(f)
        v = s.val() if len(s.vals()) == 1 else cq.Compound.makeCompound(s.vals())
        bb = v.BoundingBox()
        print(f"{f.split('/')[-1]:40s} solids={len(s.solids().vals()):4d} valid={v.isValid()} "
              f"x[{bb.xmin:.1f},{bb.xmax:.1f}] y[{bb.ymin:.1f},{bb.ymax:.1f}] z[{bb.zmin:.1f},{bb.zmax:.1f}] size=({bb.xlen:.1f},{bb.ylen:.1f},{bb.zlen:.1f})")
    except Exception as e:
        print(f, "ERR", e)
