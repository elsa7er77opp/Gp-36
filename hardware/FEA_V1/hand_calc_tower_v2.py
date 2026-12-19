"""v2 (2026-12-03): same hand calculation WITH the tower cap 16.1 g at COM (71.4, 0, 182.8) mm, compared with the step13 FEA (with cap).
Hand calculation (beam theory) of the GP36 tower, to check the SolidWorks FEA (step7).
Geometry from probe1.txt (SolidWorks face list of tower.SLDPRT, mm, Z up):
  foot plate X25-55 Y+-25 Z4-9; back wall X52.5-57.5 Y+-25 Z9-179; side flanges X57.5-92.5, 4 mm (Y+-21..25), Z9-179;
  gussets X40-52.5, 4 mm, triangle (40,9)-(52.5,9)-(52.5,64); flange bottoms at Z9 are FREE (face P118), so the
  only path into the foot at Z=9 is: back-wall strip X52.5-55 (2.5x50) + 2 gussets (12.5x4).
Loads: tower 120.0 g (SW mass, = v5_3_report.json), camera 22.2 g at (82.5,160), TF-Luna 20.3 g at (82.5,112).
Material: PLA Z-direction strength 32.4 MPa (same as FEA). No stress-concentration factor applied."""
g = 9.81
# --- tower centroid from simple solids (volume mm3, x, z)
parts = {"foot": (30*50*5 - 2*3.1416*1.7**2*5, 40.0, 6.5),
         "back wall (minus 2 windows)": (5*50*170 - 13*5*5 - 24*28*5, 55.0, 94.0),
         "2 flanges": (2*35*4*170, 75.0, 94.0),
         "2 gussets": (2*0.5*12.5*55*4, (40+52.5+52.5)/3, (9+9+64)/3)}
V = sum(p[0] for p in parts.values())
xc = sum(p[0]*p[1] for p in parts.values())/V
zc = sum(p[0]*p[2] for p in parts.values())/V
# --- critical section at Z = 9 (joint to the foot)
A1, x1, b1, t1 = 2.5*50, 53.75, 50, 2.5          # back-wall strip over the foot
A2, x2 = 2*12.5*4, 46.25                          # gussets (4 mm thick, 12.5 mm long in X)
A = A1 + A2
xs = (A1*x1 + A2*x2)/A
I = (b1*t1**3/12 + A1*(x1-xs)**2) + (2*4*12.5**3/12 + A2*(x2-xs)**2)
c = max(55-xs, xs-40)
loads = [("tower", 0.1200, xc, zc), ("camera", 0.0222, 82.5, 160.0), ("TF-Luna", 0.0203, 82.5, 112.0), ("tower cap", 0.0161, 71.4, 182.8)]
fea = {"LC1 bump 3g down": (0, -3, 0.2527), "LC2 braking 1g fwd + 1g down": (1, -1, 0.5838), "LC3 severe 5g down": (0, -5, 0.4211)}  # results_summary.csv rows after --- step13
out = []
out.append("# Tower hand calculation v2 (WITH tower cap 16.1 g) vs SolidWorks FEA step13 (2026-12-03)\n")
out.append(f"Volume from simple solids: {V/1000:.2f} cm3 (SolidWorks: 96.81 cm3) -> mass {V*1.24e-3:.1f} g (SolidWorks / CAD report: 120.0 g)")
out.append(f"Tower centroid (estimate): x = {xc:.1f} mm, z = {zc:.1f} mm\n")
out.append(f"Critical section Z = 9 mm: A = {A:.0f} mm2, neutral axis x = {xs:.2f} mm, I = {I:.0f} mm4, c = {c:.2f} mm\n")
out.append("Formula: M = sum(Fx*(z-9)) + sum(Fz*(x-xs));  sigma = N/A + M*c/I\n")
out.append("| Case | M (N.mm) | N (N) | sigma hand (MPa) | sigma FEA (MPa) | FEA / hand | FOS hand | FOS FEA |")
out.append("|---|---|---|---|---|---|---|---|")
for name,(ax,az,sf) in fea.items():
    M = sum(m*g*ax*(z-9) + m*g*(-az)*(x-xs) for _,m,x,z in loads)
    N = sum(m*g*(-az) for _,m,_,_ in loads)
    s = N/A + M*c/I
    out.append(f"| {name} | {M:.1f} | {N:.2f} | {s:.3f} | {sf:.3f} | {sf/s:.2f} | {32.4/s:.0f} | {32.4/sf:.0f} |")
out.append("\nNotes: beam theory gives the NOMINAL stress at the joint; FEA also includes the sharp-corner concentration, so FEA >= hand is expected.")
out.append("Not covered by either: printed-part strength (infill, layer adhesion), heat/creep of PLA (~55-60 C), vibration fatigue, bolts/threads (tower cap now included as a point mass at its COM, load path not modelled in the hand calc).")
open("hand_calc_tower_v2.md","w").write("\n".join(out)+"\n")
print("\n".join(out))
