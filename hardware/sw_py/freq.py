# 2.5 tower frequency study TOWER_freq: same material (copied from LC1_bump_3g) + same fixture face (foot bottom Z 4, 1481.8 mm2), default mesh, 5 modes
import sys, time; from swlib import *
app = sw(); p = app.ActiveDoc
if "tower" not in cv(p, "GetTitle").lower(): p = open_part(app, "tower.SLDPRT")
W("################ freq start, doc " + cv(p, "GetTitle"))
cw = app.GetAddInObject("SldWorks.Simulation").CosmosWorks
sm = cw.ActiveDoc.StudyManager
names = [sm.GetStudy(i).Name for i in range(sm.StudyCount)]; W("   studies: " + ", ".join(names))
src = get_study(app, "LC1_bump_3g")
smg0 = src.SolidManager; e = L(); comp0 = call(smg0, "GetComponentAt", 0, e); e = L(); sb0 = call(comp0, "GetSolidBodyAt", 0, e)
try: mat0 = cv(sb0, "GetSolidBodyMaterial")
except Exception as ex: W("   GetSolidBodyMaterial err " + str(ex)[:80]); mat0 = cv(sb0, "GetDefaultMaterial")
props = {}
for k in ("EX", "NUXY", "GXY", "DENS", "SIGXT", "SIGYLD"):
    b = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_BOOL, False)
    props[k] = call(mat0, "GetPropertyByName2", 0, k, b)
W(f"   LC1 material {mat0.MaterialName}: {props}")
if abs(props["EX"] - 2.15e9) > 1e3 or abs(props["DENS"] - 1240) > 0.1: W("material not the expected PLA - stop"); sys.exit(2)
if "TOWER_freq" in names:
    st = get_study(app, "TOWER_freq"); W("   TOWER_freq exists - reused")
else:
    e = L(); st = sm.CreateNewStudy3("TOWER_freq", 1, 0, e); W(f"   CreateNewStudy3 TOWER_freq err={e.value}")
    st = get_study(app, "TOWER_freq")
if st is None: W("study not created - stop"); sys.exit(2)
W(f"   analysis type {st.AnalysisType} (1 = frequency)")
smg = st.SolidManager; e = L(); comp = call(smg, "GetComponentAt", 0, e); e = L(); sb = call(comp, "GetSolidBodyAt", 0, e)
mat = cv(sb, "GetDefaultMaterial"); mat.MaterialUnits = 0
for k, v in props.items(): call(mat, "SetPropertyByName", k, v, 0)
W(f"   SetSolidBodyMaterial ec={call(sb, 'SetSolidBodyMaterial', mat)}")
st = get_study(app, "TOWER_freq")
lr = st.LoadsAndRestraintsManager
if lr.Count == 0:
    fcs = cv(p.GetBodies2(0, True)[0], "GetFaces"); foot = None
    for f in fcs:
        bx = cv(f, "GetBox")
        if abs(cv(f, "GetArea")*1e6 - 1481.8) < 1.0 and abs(bx[2]-0.004) < 1e-5 and abs(bx[5]-0.004) < 1e-5: foot = f
    if foot is None: W("foot face not found - stop"); sys.exit(3)
    e = L(); rs = lr.AddRestraint(0, DArr([foot]), NOTHING, e)
    W(f"   fixture on foot bottom face {cv(foot,'GetArea')*1e6:.1f} mm2: {'OK' if rs else 'FAILED'} ec={e.value}")
st = get_study(app, "TOWER_freq")
W("   items: " + "; ".join(o.Name for o in loads(st)))
fo = st.FrequencyStudyOptions; fo.NoOfFrequencies = 5; W(f"   NoOfFrequencies {fo.NoOfFrequencies}")
m = st.Mesh; m.Unit = 0; m.MesherType = 2; m.Quality = 1
m.MaxElementSize = 0.00918609625444419; m.MinElementSize = 0.0008419035515; m.MinElementsInCircle = 8; m.GrowthRatio = 1.4
t0 = time.time(); ec = st.CreateMesh(0, 9.18609625444419, 0.8419035515)
st = get_study(app, "TOWER_freq"); m = st.Mesh
W(f"   CreateMesh ec={ec} {time.time()-t0:.1f} s: nodes {m.NodeCount} elements {m.ElementCount}")
if m.NodeCount == 0: sys.exit(4)
t0 = time.time(); ec = cv(st, "RunAnalysis"); W(f"   run ec={ec} {time.time()-t0:.1f} s")
if ec != 0: sys.exit(5)
st = get_study(app, "TOWER_freq"); res = st.Results
e = L(); fr = call(res, "GetResonantFrequencies", e); W(f"   GetResonantFrequencies ec={e.value}: {fr}")
e = L()
try: ts = call(res, "GetTimeOrFrequencyAtEachStep2", False, e); W(f"   GetTimeOrFrequencyAtEachStep2 ec={e.value}: {ts}")
except Exception as ex: W("   step freqs err " + str(ex)[:100])
W("   plots: " + str(cv(res, "GetPlotNames")))
out = FEA + r"\tower_frequency.csv"
with open(out, "w", encoding="utf-8") as f:
    f.write("mode,value_from_GetResonantFrequencies,value_from_GetTimeOrFrequencyAtEachStep2,nodes,elements,time\n")
    n = len(fr) if fr else 0
    for i in range(n):
        tv = ts[i] if ts and i < len(ts) else ""
        f.write(f"{i+1},{fr[i]},{tv},{m.NodeCount},{m.ElementCount},{datetime.datetime.now():%Y-%m-%d %H:%M}\n")
W("   wrote " + out)
e, w_ = L(), L(); W(f"   saved={p.Save3(1, e, w_)} e={e.value}")
