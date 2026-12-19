import sys; from swlib import *
app = sw()
W("probe: SW revision " + str(app.RevisionNumber))
p = open_part(app, sys.argv[1])
st = get_study(app, sys.argv[2])
m = st.Mesh
W(f"   study {st.Name}: nodes {m.NodeCount} elements {m.ElementCount} size {m.ElementSize}")
W("   items: " + "; ".join(o.Name for o in loads(st)))
