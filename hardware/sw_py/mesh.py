# python mesh.py <part.SLDPRT> <study> <max_mm|default>   blended curvature-based mesh, units mm (CreateMesh arg 1 = 0 = mm)
import sys, time; from swlib import *
part, study, size = sys.argv[1], sys.argv[2], sys.argv[3]
app = sw(); p = app.ActiveDoc
if p is None or part.replace('.SLDPRT','').lower() not in p.GetTitle.lower(): p = open_part(app, part)
st = get_study(app, study)
if st is None: W(f"STUDY {study} NOT FOUND"); sys.exit(2)
m = st.Mesh
a, b = VARIANT(pythoncom.VT_BYREF|pythoncom.VT_R8, 0.0), VARIANT(pythoncom.VT_BYREF|pythoncom.VT_R8, 0.0)
m.GetDefaultMaxAndMinElementSize(0, a, b)
if size == "default": mx, mn = a.value, b.value
else: mx = float(size); mn = mx / 5.0
if len(sys.argv) > 4 and sys.argv[4].startswith("min="): mn = float(sys.argv[4][4:])   # explicit min element size (mm)
W(f"mesh {p.GetTitle}/{st.Name}: before nodes {m.NodeCount}; default max/min {a.value:.4f}/{b.value:.4f} mm; set blended curvature max {mx:.4f} min {mn:.4f} mm, 8 el/circle, growth 1.4, high quality")
m.Unit = 0; m.MesherType = 2; m.Quality = 1
m.MaxElementSize = mx / 1000.0; m.MinElementSize = mn / 1000.0;  # properties read back in metres (Unit=0 showed 0.00919)
m.MinElementsInCircle = 8; m.GrowthRatio = 1.4
t0 = time.time()
ec = st.CreateMesh(0, mx, mn)
st = get_study(app, study); m = st.Mesh
W(f"   CreateMesh ec={ec}, {time.time()-t0:.1f} s: nodes {m.NodeCount} elements {m.ElementCount} MaxElementSize {m.MaxElementSize} MinElementSize {m.MinElementSize} MesherType {m.MesherType} failed={m.IsMeshFailed}")
ok = (ec == 0 and m.NodeCount > 0)
if ok and len(sys.argv) > 4:
    import view; view.mesh_shot(app, app.ActiveDoc, None, sys.argv[4])
sys.exit(0 if ok else 3)
