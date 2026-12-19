# Adapter plate hand check vs FEA (2026-11-29)

q (3 g) = 7.98e-04 N/mm2 on the top face

| Section | overhang L (mm) | width (mm) | M (N.mm) | sigma nominal LC1 (MPa) | LC1 FEA max (MPa) | FEA/hand |
|---|---|---|---|---|---|---|
| rail end X=-55, full width 120 mm | 45 | 120 | 97.0 | 0.30 | 0.91 | 3.0 |
| notch line X~-45, width 120-2x14-2x4=84 mm | 55 | 84 | 144.8 | 0.65 | 0.91 | 1.4 |

LC3/LC1 FEA = 1.667 (5/3 = 1.667 expected, linear)
FEA max sits at the slot/notch holes on the line near the rail ends (screenshot PL_LC1_..._02) -> nominal 0.30-0.6 MPa x hole concentration ~1.5-3 = FEA 0.91 MPa: consistent in order of magnitude, looser than the tower check (2D plate, holes).
LC2 (braking) gives a LOWER plate stress (0.079 MPa) because the forward moment is spread over the top face as a linear pressure that lifts the rear overhang; real mounts (battery tray, panel) may load the rear differently -> LC2 plate result is model-dependent; LC3 governs.
