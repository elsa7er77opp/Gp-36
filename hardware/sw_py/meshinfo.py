import sys; from swlib import *
app = sw(); p = app.ActiveDoc
st = get_study(app, sys.argv[1]); m = st.Mesh
def g(n):
    try: return getattr(m, n)
    except Exception as e: return "ERR " + str(e)[:60]
s = " ".join(f"{n}={g(n)}" for n in ["Unit","MesherType","MeshType","Quality","ElementSize","Tolerance","MaxElementSize","MinElementSize","MinElementsInCircle","GrowthRatio","MeshState","NodeCount","ElementCount","AutomaticTransition","JacobianPoints"])
W(f"   meshinfo {p.GetTitle}/{st.Name}: " + s)
for u in (0, 2):
    a, b = VARIANT(pythoncom.VT_BYREF|pythoncom.VT_R8, 0.0), VARIANT(pythoncom.VT_BYREF|pythoncom.VT_R8, 0.0)
    try:
        m.GetDefaultMaxAndMinElementSize(u, a, b); W(f"   default max/min (unit {u}): {a.value} / {b.value}")
        m.GetDefaultElementSizeAndTolerance(u, a, b); W(f"   default size/tol (unit {u}): {a.value} / {b.value}")
    except Exception as e: W("   ERR " + str(e)[:100])
