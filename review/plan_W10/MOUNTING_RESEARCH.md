# Mounting research - camera height/angle and acrylic interlocking joints (2026-11-23, Claude chat)

Owner decision (23/11): tower and camera heights are our own responsibility (the supervisor did not set them). The two cars have not arrived, so numbers stay provisional. Idea from Ahmed: interlocking (tab and slot) joints with slots cut in acrylic. Idea only, not decided.

## Camera height and angle (web, 2026-11-23)
- Pothole sensing: camera height and viewing angle matter as much as the model (IntechOpen chapter, intechopen.com/online-first/1261303).
- Height and pitch change object size in the image and therefore recall (arXiv 2604.17046, roadside bike/pedestrian system, heights 1.5-7.5 m: principle only, not our scale).
- Ground geometry: ground ray from a camera at height h with pitch; included angle with the ground = FOV/2 + pitch (US patent 10475197 formula); same as TOWER_HEIGHT_ANALYSIS.md.
- Higher mounting enlarges the near blind zone because of the finite vertical field of view (arXiv 2605.24777, LiDAR, same geometry).
- Forward camera pitch moves with road unevenness and must be compensated (Jahoda et al. 2025, cmp.felk.cvut.cz). Pitch set wrong shifts the detection range: too high misses far targets, too low gives false alarms; camera must be strongly fixed, unobstructed, no roll (Blaxtair installation guide, doc.blaxtair.com). => lockable angle, rigid mount.

## Acrylic tab-and-slot (web)
- Slot always slightly larger than the tab; slip fit adds about 0.010 in (0.25 mm) to tab width and thickness (SendCutSend). Slot height = tab thickness + positive thickness tolerance + 2 x cut tolerance (SendCutSend FAQ, sheet metal; same idea).
- Kerf depends on machine, material and focus: about 0.007 in (UPenn MEAM lab), 0.005-0.010 in on thin acrylic (Pololu), 0.1-1.0 mm range (Proleantech). => measure kerf on OUR lab cutter with a test comb before the final part (CMU 16-223 tab/slot size test, Fab Academy Rwanda).
- Sharp slot corners crack acrylic; round them; T-slot with a captive nut is the engineering joint (Ponoko). Laser-cut PMMA has uncertain stress concentrations (Solent Univ., IOS Press ATDE220587).
- Cast acrylic cuts cleaner; extruded can bubble or craze and crack near laser-cut edges/solvent (ud-machine, sawmillcreek forum). Extruded has closer thickness tolerance (Interstate Plastics).
- Strength: cast acrylic about 75 MPa tensile (Wikipedia "Cast acrylic"); vendor sheet: 10,000 psi yield, elongation at break 4.2-4.5 % (Interstate Plastics spec sheet) -> brittle. Use the datasheet of the actual sheet in SolidWorks Simulation, not a default.
- Acrylic has better UV and scratch resistance, polycarbonate is tougher (Xometry forum, weak source) = fallback if cracking.

## Suggested direction (judgment, not decided)
- Car-specific part = adapter plate with slotted bolt holes (car hole patterns unknown). Tower to plate: tab-and-slot to locate + M3 bolt / T-slot nut to clamp. Rounded slot ends. Camera tilt: keep the arc but lock it with a screw at a tested angle.
- Fallbacks: if tabs crack -> larger radii, thicker sheet, or polycarbonate; if kerf fit is poor -> bolt joint only with 3D-printed locating pins.
- Needed before final: sheet thickness available, who cuts it and with which machine (kerf test), the two cars' measurements.

---
## Addendum 2026-11-23 — PLA pod on possibly-acrylic car (research notes, not decisions)
Idea B (alternative to acrylic tab-and-slot): pod base is a printed part that BOLTS to the car deck through oversized/slotted holes with washers ("floating fasteners"), M3 heat-set inserts in the printed part, steel screws in the acrylic side (through holes, not threaded). Optional dovetail/quick-release plate + M3 set-screw lock so ONE pod swaps between the big lab car and the small car (needs only an adapter plate per car).
Sources (web, not yet verified by us): qidi3d ASA-outdoor guide (dark parts in sun reach +20-30 C over ambient; keep >=20 C margin between HDT and service temp; floating fasteners); sovol3d PLA/PETG/ASA outdoor comparison (PLA softens in warm conditions, dark colours); makerworld dovetail mounts with M3 set-screw lock and 90-degree twist-lock tilt (15 deg steps); accu-components/formlabs/digikey on heat-set inserts (M3 pilot hole ~4.0 mm for 4.4 mm insert; reusable threads).
Papers (local texts): Strasser2024 shows a 3D-printed ultrasonic sensor holder on an e-scooter; AkhaviZadegan2024 DELTA mounts the system on damping/vibration-isolation; Dai2024 notes sensor bracket height affects LiDAR ground visibility; Shen2025 mentions vibration-absorbing brackets.
Recommendation (proposal only): prototype in PLA indoors; final pod in PETG or ASA if used in sun; confirm laser cutter / acrylic thickness and car hole pattern with Eng. Mostafa first. All dimensions stay assumed until measured.
