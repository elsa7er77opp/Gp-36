# Phase 6 design pass - faults found and fixed

Shots: `screens/before/` (first matrix) and `screens/after/` (after the fixes). Each set = 2 themes x 3 window sizes
(1366x768, 1920x1080, 1280x720 logical px) + an "empty" run (nothing connected) per theme. This laptop runs Windows
at 150 % scaling, so every shot is rendered at device pixel ratio 1.5 (a 1366x768 window = 2049x1152 px); 1280x720
logical is what a 1920x1080 screen at 150 % gives.
Honest note: the fixes were made while the "before" matrix was running. `before/*_dark_1366x768.png` was taken before
any fix; later "before" runs already contain some fixes (F2-F6). The faults were found in those shots and in the
development shots `screens/dev/*_d5..d8.png`.

| # | Screen | Fault | Fix |
|---|---|---|---|
| F1 | Live | Readout source/age text ran under the scrollbar ("130 m s", "camera" cut) | Rows are 14 px narrower when the list scrolls |
| F2 | Live, Camera | Box labels of close boxes covered each other (#9 / #10 person) | Labels are moved down until they do not overlap |
| F3 | Live, Camera | Box label cut at the right edge of the picture | Label kept inside the picture |
| F4 | Live, Replay | Hatched SIMULATED / REPLAY mark sat on the camera's own clock text (top right) | Mark moved to bottom left |
| F5 | Sensors, Replay | Time axis showed session-clock seconds (-20 s ... 0 s ... 5 s, data only on the right) | Live: seconds before now, last label "now"; replay: seconds from the session start; end labels kept inside |
| F6 | Sensors | Cursor readout rounded to 3 digits ("left 100" when the line shows 96.4) | 2 decimals below 10, 1 decimal above |
| F7 | Live | SAFE text "Nothing in the corridor." while boxes are visible in the corridor | "No hazard or object meets the WARNING or STOP rules." |
| F8 | Live | "Perception says - - STOP is latched" when there is no result | "No perception result. STOP is latched until RESUME." |
| F9 | Replay | "frame 676 of 60" (camera number shown as position) | "frame 30 of 60 (camera #637)" |
| F10 | Replay | 4 s session drawn in a 20 s window (data in a narrow strip) | Window = whole session when it is <= 20 s |
| F11 | Replay | Decision strip ran past the end of the timeline | Strip clipped and aligned to the slider groove |
| F12 | Replay | Octagon STOP frame covered the top of the picture (camera text cut) | Picture inset 16 px like the live screen |
| F13 | Camera, Replay, Sensors, Drive | Basic-style slider handle black in the light theme | One themed slider (Slider2): accent fill, ring handle, thicker ring on focus |
| F14 | Camera (light) | Address box black in the light theme | Combo box uses the theme palette |
| F15 | Camera (empty) | Empty picture said "Connect ... on the Camera page (Ctrl+3)" while on the Camera page | Page-specific empty text ("type the address on the right and press Connect") |
| F16 | Camera (empty) | Missing values: small dash with a large unit ("- fps") | Missing value = one dash in the body size, dimmed |
| F17 | Live (light) | Detach button invisible on the black picture well | Plain button with its own background |
| F18 | All | Toast "Recording saved" covered the replay controls (bottom right) | Toast at the top centre, below the top bar |
| F19 | Evidence, Tests | ">=" / "<=" set as two loose glyphs; "|error| <= 6 cm" broke across lines | Targets shown as the symbols >= / <= with no-break spaces; the tape limit now reads "absolute error <= 6 cm" (source text in PROJECT_PLAN.md unchanged) |
| F20 | Top bar at 1280 px | Sources + ages + clock pushed the window buttons off the edge | Below 1400 px the top bar hides the ages and the clock (the readouts still show source and age) |
| F21 | Live at 720 px height | Last readout row cut in half | Rows snap; a fade shows there is more below |
| F22 | Presentation | Leaving presentation (F11) maximised a normal window | Returns to the size it had before |
| F23 | All (tests) | Deleted picture items (closed detached window) still got frames -> errors | Feed list drops deleted items |
| F24 | All (exit) | QML errors at exit (controllers freed before the scene) | Scene torn down first |
| F25 | Sessions (startup) | `pages` context property shadowed by a Main.qml property -> controllers undefined | Main property renamed |
| F26 | Live | Bezel WARNING corners had no colour (id `z` collided with Item.z) | id renamed |
| F27 | Replay plots | Binding loop on the cursor (31 warnings per run) | Binding only in replay |

Contrast (AA): `evidence/contrast_check.txt` - 25 text/surface pairs from Theme.qml, all pass AA normal text
(lowest 4.75:1 light SAFE green on background).
