# python run_case.py <tower|plate> <mesh_label> [--noshot]
# Port of step15 (hardware/sw_macros/step15_mesh_convergence.bas): check doc/study, list loads, tower: re-add cap by geometry if missing,
# apply LC2 (tower) / LC3 (plate), refuse if a load is missing, solve, read results, CSV row, screenshots, save.
import sys, time, math, csv; from swlib import *
pn, lbl = sys.argv[1], sys.argv[2].replace('.', 'p').replace(' ', '')
noshot = "--noshot" in sys.argv; nocsv = "--nocsv" in sys.argv
if pn == "tower": fn, sn, cs = "tower.SLDPRT", "LC1_bump_3g", "LC2_braking_with_cap"
else: fn, sn, cs = "adapter_plate.SLDPRT", "PLATE_all_cases", "LC3_5g_down"
app = sw(); p = app.ActiveDoc
if p is None or fn.replace('.SLDPRT','').lower() not in cv(p, "GetTitle").lower(): p = open_part(app, fn)
W(f"################ run_case start: doc {cv(p, "GetTitle")}, part {pn}, study {sn}, label {lbl}")
if fn.replace('.SLDPRT','').lower() not in cv(p, "GetTitle").lower(): W("WRONG DOC - stop"); sys.exit(2)
st = get_study(app, sn)
if st is None: W(f"STUDY {sn} NOT FOUND - stop"); sys.exit(2)
m = st.Mesh; nn, ne, esz = m.NodeCount, m.ElementCount, m.ElementSize
W(f"   {pn} / {st.Name} / label {lbl}: nodes {nn}, elements {ne}, ElementSize {esz}, MaxElementSize {m.MaxElementSize}, MinElementSize {m.MinElementSize}, MesherType {m.MesherType}")
if nn == 0: W("NO MESH - stop"); sys.exit(3)

def byname(st, key):
    for o in loads(st):
        if key.lower() in o.Name.lower(): return o
    return None
def find_cap_faces():
    bodies = p.GetBodies2(0, True); fcs = cv(bodies[0], "GetFaces")
    top = h1 = h2 = None; n = 0
    for f in fcs:
        ar = cv(f, "GetArea") * 1e6; bx = cv(f, "GetBox")
        if abs(ar - 530.0) < 2 and abs(bx[2] - 0.179) < 1e-4 and abs(bx[5] - 0.179) < 1e-4: top = f; n += 1
        if abs(ar - 53.4) < 1.0:
            cy = (bx[1] + bx[4]) / 2; cz = (bx[2] + bx[5]) / 2
            if abs(cz - 0.174) < 5e-4 and bx[0] > 0.052 and bx[3] < 0.058:
                if abs(cy + 0.012) < 5e-4: h1 = f
                if abs(cy - 0.012) < 5e-4: h2 = f
    W(f"   faces scanned {len(fcs)} (expect 178), top candidates {n}; top {'%.1f' % (cv(top,"GetArea")*1e6) if top else 'NOT FOUND'} mm2, hole A {'%.1f' % (cv(h1,"GetArea")*1e6) if h1 else 'NOT FOUND'}, hole B {'%.1f' % (cv(h2,"GetArea")*1e6) if h2 else 'NOT FOUND'}")
    return top, h1, h2
def set_remote(rl, fx, fy, fz):
    cv(rl, "RemoteLoadBeginEdit")
    rl.SetForceOrTranslationValuesEx2(True, 1, fx, 1, fy, 1, fz)
    ec = cv(rl, "RemoteLoadEndEdit")
    W(f"   remote force ({fx:.3f}, {fy:.3f}, {fz:.3f}) N, EndEdit={ec}"); return ec
def set_force(f, nm, fx, fz):
    cv(f, "ForceBeginEdit")
    f.SetForceComponentValues(1 if fx != 0 else 0, 0, 1, fx, 0.0, fz)
    ec = cv(f, "ForceEndEdit")
    W(f"   {nm} per face ({fx:.4f}, 0, {fz:.4f}) N, EndEdit={ec}"); return ec
def set_grav(g, gx, gy, gz):
    cv(g, "GravityBeginEdit")
    g.SetGravitationalAcclerationValues(gx, gy, gz)
    ec = cv(g, "GravityEndEdit")
    W(f"   gravity ({gx}, {gy}, {gz}) EndEdit={ec}"); return ec

W("   items: " + "; ".join(o.Name for o in loads(st)))
ecs = []
if pn == "tower":
    if byname(st, "Remote") is None:
        W("   cap load MISSING -> re-adding by geometry (step13 logic)")
        top, h1, h2 = find_cap_faces()
        if not (top and h1 and h2): W("cap faces not found - stop (not solved)"); sys.exit(4)
        ec = L(); rl = st.LoadsAndRestraintsManager.AddRemoteLoad(0, DArr([top, h1, h2]), 0, 71.4, 0.0, 182.8, ec)
        W(f"   cap remote load {'OK' if rl else 'FAILED'} ec={ec.value}")
        if rl is None: sys.exit(4)
        x, y, z = [VARIANT(pythoncom.VT_BYREF|pythoncom.VT_R8, 0.0) for _ in range(3)]
        rl.GetLocationValues(x, y, z); W(f"   cap location read back {x.value}, {y.value}, {z.value} mm")
        if max(abs(x.value-71.4), abs(y.value), abs(z.value-182.8)) > 0.01: W("cap location wrong - stop"); sys.exit(4)
        W("   items now: " + "; ".join(o.Name for o in loads(st)))
    forces = [o for o in loads(st) if o.Name.startswith("Force")]
    g, rl = byname(st, "Gravity"), byname(st, "Remote")
    W(f"   loads: gravity {g.Name if g else 'MISSING'}, camera {forces[0].Name if len(forces)>0 else 'MISSING'}, TF-Luna {forces[1].Name if len(forces)>1 else 'MISSING'}, cap {rl.Name if rl else 'MISSING'}")
    if g is None or len(forces) != 2 or rl is None: W("loads incomplete - stop (not solved)"); sys.exit(4)
    ax, az = 1.0, -1.0
    ecs.append(set_grav(g, 9.81*ax, 0.0, 9.81*az))
    ecs.append(set_force(forces[0], "camera", MCAM*9.81*ax/2, MCAM*9.81*az/2))
    ecs.append(set_force(forces[1], "TF-Luna", MLUN*9.81*ax/2, MLUN*9.81*az/2))
    ecs.append(set_remote(rl, MCAP*9.81*ax, 0.0, MCAP*9.81*az))
else:
    g, rl = byname(st, "Gravity"), byname(st, "Remote")
    W(f"   plate loads: gravity {g.Name if g else 'MISSING'}, remote {rl.Name if rl else 'MISSING'}")
    if g is None or rl is None: W("loads incomplete - stop (not solved)"); sys.exit(4)
    ecs.append(set_grav(g, 0.0, 0.0, -49.05))
    ecs.append(set_remote(rl, 0.0, 0.0, -0.5033*9.81*5))
if any(e != 0 for e in ecs): W("a load edit failed - stop (not solved)"); sys.exit(4)

p = app.ActiveDoc; st = get_study(app, sn)   # re-acquire (objects disconnect after edits / view changes)
W(f"   before solve: doc {cv(p, "GetTitle")}, study {st.Name}, items " + "; ".join(o.Name for o in loads(st)))
W("   solver start"); t0 = time.time()
ec = cv(st, "RunAnalysis")
dt = time.time() - t0
W(f"   run ec={ec}, {dt:.1f} s")
if ec != 0: sys.exit(5)
p = app.ActiveDoc; st = get_study(app, sn); res = st.Results
e1 = L(); v = res.GetMinMaxStress(9, 0, 0, NOTHING, 3, e1); vm = v[3]
e2 = L(); d = res.GetMinMaxDisplacement(3, 1, NOTHING, 0, e2); ures = d[3]
W(f"   RESULT {pn} {cs} mesh {lbl} ({nn} nodes): vonMises max {vm} MPa | FOS {32.4/vm:.1f} | URES max {ures} mm (ec {e1.value},{e2.value})")
# lesson 6: reject a result identical to another case / part / mesh
prev = []
for fpath in (CSV_MC, FEA + r"\results_summary.csv", FEA + r"\plate_results.csv"):
    for row in open(fpath, encoding="utf-8").read().splitlines()[1:]:
        c = row.split(",")
        for tok in c:
            try:
                if abs(float(tok) - vm) < 1e-12: prev.append((fpath.split("\\")[-1], row[:80]))
            except ValueError: pass
flag = ""
same = [r for r in prev if not (r[0] == "mesh_convergence.csv" and r[1].startswith(f"{pn},{cs},{lbl},"))
        and not (pn == "tower" and lbl == "default" and r[0] == "results_summary.csv" and r[1].startswith("CAPv2_LC2"))
        and not (pn == "tower" and lbl == "default_check" and (r[1].startswith("tower,LC2_braking_with_cap,default,") or r[1].startswith("CAPv2_LC2")))
        and not (pn == "plate" and lbl == "default" and r[0] == "plate_results.csv" and r[1].startswith("PL_LC3"))]
if same: flag = "IDENTICAL_TO_OTHER"; W(f"   WARNING result identical to: {same} -> row flagged INVALID")
if nocsv: W(f"   (--nocsv: reproduction run, no CSV row)")
else:
  with open(CSV_MC, "a", encoding="utf-8") as f:
    f.write(f"{pn},{cs},{lbl},{nn},{ne},{esz},{vm},{32.4/vm:.1f},{ures},{dt:.1f},{datetime.datetime.now():%Y-%m-%d %H:%M}\n")
    if flag: f.write(f"--- row above ({pn} {lbl}) INVALID: identical result to {same[0]}\n")
e, w_ = L(), L(); ok = p.Save3(1, e, w_); W(f"   {pn} saved={ok} e={e.value} w={w_.value}")
if not noshot:
    import view
    for plot, nm in (("Quality1", "01_mesh"), ("Stress1", "02_stress"), ("Displacement1", "03_displacement")):
        p = app.ActiveDoc; res = get_study(app, sn).Results
        view.plot_shot(app, p, res, plot, f"MC_{pn}_{lbl}_{nm}")
p = app.ActiveDoc
W(f"   SUMMARY|{pn}|{lbl}|{nn}|{ne}|{vm}|{ures}|{flag or 'OK'}")
sys.exit(6 if flag else 0)
