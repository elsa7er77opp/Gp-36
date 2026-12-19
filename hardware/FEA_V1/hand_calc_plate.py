"""Hand check of the adapter-plate FEA (step10 v2). Geometry from probe_plate.txt: plate 200x120x4 mm (X -100..100),
rails under it X -55..90 at Y +-20.5..39.5 (fixed in the FEA). Rear overhang behind the rail ends: X -100..-55 = 45 mm.
Edge notches 14 mm deep at X ~-45 (Y +-46..60) and two 4 mm slots near X -47 (Y +-40..44) weaken the section near the rail end.
Load (LC1, 3 g down): rest of pod 503.3 g spread on the top face (FEA 'direct' remote load) + plate sheet self-weight."""
g=9.81; t=4.0; b=120.0; A_top=22717.0
q = (0.5033*g*3)/A_top + (200*120*4*1.24e-3/1000*g*3)/(200*120)      # MPa (N/mm2) on the top face
rows=[]
for name,L,bs in (("rail end X=-55, full width 120 mm",45.0,120.0),("notch line X~-45, width 120-2x14-2x4=84 mm",55.0,84.0)):
    M = q*b*L**2/2                                                   # N.mm, cantilever overhang, whole width loaded
    s = 6*M/(bs*t**2)
    rows.append((name,L,bs,M,s))
fea={"LC1":0.9135,"LC3":1.5226}
out=["# Adapter plate hand check vs FEA (2026-11-29)","",f"q (3 g) = {q:.2e} N/mm2 on the top face","",
     "| Section | overhang L (mm) | width (mm) | M (N.mm) | sigma nominal LC1 (MPa) | LC1 FEA max (MPa) | FEA/hand |","|---|---|---|---|---|---|---|"]
for n,L,bs,M,s in rows: out.append(f"| {n} | {L:.0f} | {bs:.0f} | {M:.1f} | {s:.2f} | {fea['LC1']:.2f} | {fea['LC1']/s:.1f} |")
out+=["","LC3/LC1 FEA = %.3f (5/3 = 1.667 expected, linear)"%(fea['LC3']/fea['LC1']),
"FEA max sits at the slot/notch holes on the line near the rail ends (screenshot PL_LC1_..._02) -> nominal 0.30-0.6 MPa x hole concentration ~1.5-3 = FEA 0.91 MPa: consistent in order of magnitude, looser than the tower check (2D plate, holes).",
"LC2 (braking) gives a LOWER plate stress (0.079 MPa) because the forward moment is spread over the top face as a linear pressure that lifts the rear overhang; real mounts (battery tray, panel) may load the rear differently -> LC2 plate result is model-dependent; LC3 governs."]
open("hand_calc_plate.md","w").write("\n".join(out)+"\n"); print("\n".join(out))
