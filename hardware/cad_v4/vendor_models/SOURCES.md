# Downloaded component models (third-party, unchanged)

The files in this folder were downloaded on 2026-11-20 from public GitHub repositories. They are kept as downloaded; `components.py` moves and rotates them into the pod frame and colours them. They are **not measured**. Check each one against the delivered part.

| File | Component (sheet line) | Repository (commit) | Path in repository | Licence |
|---|---|---|---|---|
| `HC-SR04_Tinkerforge.step` | HC-SR04 (5) | github.com/Tinkerforge/kicad-libraries (0092aa9) | `3d/Sensors_Detectors/HC-SR04.step` | CERN OHL v1.1 (repository LICENSE.txt) |
| `MPU_6050_usini.step` | GY-521 / MPU6050 (6) | github.com/usini/usini_kicad_sensors (e2d03af) | `usini_sensors.pretty/MPU_6050.step` | GrabCAD model by Nicola Cugola (grabcad.com/library/mpu6050-1); GrabCAD user-submission licence as stated in the repo readme |
| `OLED_0.96_the-this-pointer.step` | OLED 0.96" SSD1306 (7) | github.com/the-this-pointer/kicad-oled-ssd1306-128x64 (3ce45da) | `library/SSD1306.3dshapes/OLED I2C 0.96 Inch Display.step` | CC BY-NC-SA 4.0 (repository README) |
| `LM2596_YAAJ.step` (from `YAAJ_DCDC_StepDown_LM2596.zip`) | LM2596 module (14) | github.com/yet-another-average-joe/KiCad-Chinese_Modules (82e7b58) | `DCDC_StepDown_LM2596/Packages3D/YAAJ_DCDC_StepDown_LM2596.zip` | **No licence stated** — use only inside this academic project; do not publish this file |

## Searched, not used
- ESP32-CAM, ESP32 DevKit V1 (30-pin), L298N module, TF-Luna: no usable STEP was reachable. GrabCAD, Printables, Thingiverse and GitLab are blocked from the work environment, and the GitHub results were either a different board, not STEP (SolidWorks/WRL only), or had no licence. These parts are modelled in detail in `components.py` from datasheet dimensions (TF-Luna: Benewake datasheet A05, Figure 1).
- Tinkerforge `c_elko_10x10.step` (capacitor is 10 mm high; the sheet part is about 17 mm) and `AKL_5_2_508_green.step` (pluggable type, not the KF301 screw terminal): not used; own models instead.
