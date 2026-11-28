# Tower height - analysis for the 29/11 follow-up (DRAFT, 2026-11-23, Claude chat)

Request (22/11 meeting): fix the tower height first, make the CAD final (not a sketch), then SolidWorks Simulation. Also check the design against the papers. The pod must finally fit two cars: the big lab car and the small car.
Status: working numbers, not a decision. Every number has a source; "not found" means I did not find it.

## 1. What we have now (CAD v4)
Source: hardware/cad_v4/pod_cad.py lines 30-39, out/parts_report.json.
- Tower height 175 mm, plate thickness 4 mm, camera pivot 160 mm above the plate bottom, camera tilt -15 deg (bracket arc -35 to +5 deg), TF-Luna pivot 112 mm.
- Camera height above ground H = car deck height + 4 mm + 160 mm. Deck height of both cars: not found (cars not measured).

## 2. What the papers say about mounting height
Searched the text of the 19 paper PDFs in PROJECT_FILES/02_Papers (pdftotext, words like mounted/height/above the ground).
| Paper | Found | Note |
|---|---|---|
| Strasser 2024 (09), e-scooter | front ultrasonic sensor 56 cm above ground, side sensors 50 cm; chosen from the sensor field of view and to avoid ground interference | ultrasonic, handlebar; not a camera |
| Dai 2024 (04), ground robot | LiDAR 0.412 m above ground; their RGB camera FOV 69 x 42 deg | different platform |
| Zheng 2025 (06), e-scooter camera | mount shown in Figure 1 only; text says the mount angle was adjusted; no height number | not found |
| Others | no mounting height found | not found |
So the papers give two real numbers (0.56/0.50 m and 0.412 m), both for other sensors and platforms. They are references, not a rule for our pod.

## 3. Camera geometry (my calculation, assumptions marked)
Ground seen from d_near = H / tan(tilt + v/2) to d_far = H / tan(tilt - v/2); if tilt <= v/2 the far edge reaches the horizon.
Assumption: vertical field of view v = 43 deg (Microchip INV-OV2640FF-2MP datasheet, module with 3.6 mm lens: 56 H x 43 V x 75 D deg). Other vendors list 52 (Arducam stock lens, diagonal) to 68 deg (Sunfounder, Kunkune). Our ESP32-CAM lens: not confirmed, camera not delivered. Check on delivery.
| H above ground | tilt 15 deg | tilt 25 deg | tilt 35 deg |
|---|---|---|---|
| 0.20 m | 0.27 m to horizon | 0.19 to 3.27 m | 0.13 to 0.83 m |
| 0.30 m | 0.41 m to horizon | 0.28 to 4.90 m | 0.20 to 1.25 m |
| 0.412 m | 0.56 m to horizon | 0.39 to 6.74 m | 0.27 to 1.72 m |
| 0.50 m | 0.68 m to horizon | 0.47 to 8.17 m | 0.33 to 2.08 m |
| 0.56 m | 0.76 m to horizon | 0.53 to 9.16 m | 0.37 to 2.33 m |
(computed with python from the formula above, 2 decimals.)
Reading:
- The camera cannot see the ground closer than d_near. That blind zone must be covered by the TF-Luna and the ultrasonic sensors (range requirement 0.2-3 m, PDS R4; STOP < 0.5 m, WARNING < 2.0 m, PDS R7; Project_Outline_2026-11-07b_text.md).
- At tilt 15 deg, d_near <= 0.5 m needs H <= 0.37 m (0.5 / 1.351). At tilt 25 deg it needs H <= 0.53 m (0.5 / 0.949).
- Tilt 35 deg shortens the far edge to 0.83-2.33 m, below the 3 m we want, so large tilts are only for close work.
- Engineering judgment (no source): a very low camera looks along the road at a grazing angle, which makes a pothole's depth harder to see; a higher camera has a bigger blind zone and a longer tower (more load for the FEA).

## 4. Proposal for the supervisor (not a decision)
- Working target: camera height 0.30-0.40 m above ground, tilt 15-25 deg. With the table this gives a near edge of about 0.28-0.54 m and ground view to 4.9 m or more (at 25 deg). Confirm with the real FOV and the real car decks.
- Two cars: keep ONE final tower and let the adapter plate absorb the car difference (CAD v4 already has an adapter plate with long slots because the car hole pattern is unknown). Needed deck height for the target with the current tower: 0.30-0.40 m minus 0.164 m = about 0.14-0.24 m. If a car deck is outside this, the plate height changes, not the tower.
- Fallback: if the two decks differ too much for one adapter plate, make two tower lengths with the same parts and brackets.
- Then: freeze the tower and plate dimensions, build the final CAD with drawings, and run SolidWorks Simulation (static, load sweep in g) on it.

## 5. What is needed from Ahmed / the cars (blocks the final CAD)
For BOTH cars: deck height above ground, deck size and free area, hole pattern, battery and motor position, any obstruction near the front. Ask Eng. Mostafa (design of the car) and Dr. Hossam (lab car access). Until then the v4 numbers stay provisional.
