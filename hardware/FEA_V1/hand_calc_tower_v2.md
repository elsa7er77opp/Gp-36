# Tower hand calculation v2 (WITH tower cap 16.1 g) vs SolidWorks FEA step13 (2026-12-03)

Volume from simple solids: 96.57 cm3 (SolidWorks: 96.81 cm3) -> mass 119.8 g (SolidWorks / CAD report: 120.0 g)
Tower centroid (estimate): x = 63.5 mm, z = 85.4 mm

Critical section Z = 9 mm: A = 225 mm2, neutral axis x = 50.42 mm, I = 4492 mm4, c = 10.42 mm

Formula: M = sum(Fx*(z-9)) + sum(Fz*(x-xs));  sigma = N/A + M*c/I

| Case | M (N.mm) | N (N) | sigma hand (MPa) | sigma FEA (MPa) | FEA / hand | FOS hand | FOS FEA |
|---|---|---|---|---|---|---|---|
| LC1 bump 3g down | 96.3 | 5.26 | 0.247 | 0.253 | 1.02 | 131 | 128 |
| LC2 braking 1g fwd + 1g down | 202.9 | 1.75 | 0.478 | 0.584 | 1.22 | 68 | 55 |
| LC3 severe 5g down | 160.6 | 8.76 | 0.411 | 0.421 | 1.02 | 79 | 77 |

Notes: beam theory gives the NOMINAL stress at the joint; FEA also includes the sharp-corner concentration, so FEA >= hand is expected.
Not covered by either: printed-part strength (infill, layer adhesion), heat/creep of PLA (~55-60 C), vibration fatigue, bolts/threads (tower cap now included as a point mass at its COM, load path not modelled in the hand calc).
