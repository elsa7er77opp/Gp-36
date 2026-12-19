# GP36 bench wiring - added on 17/12/2026

Base: hardware/bench_tests/as_built_2026-12-14/WIRING_AS_BUILT_2026-12-14.md (unchanged). This file lists only what was added after it.
Source: holes given step by step in the chat, connected by Ahmed, confirmed by the function test (the photos do not show every hole).

## Encoders: 2 x LM393 slotted IR module ("MH-Sensor-Series", pins VCC GND D0 A0), M/F jumpers
| Pin | LEFT encoder | RIGHT encoder |
|---|---|---|
| VCC | 3V3 rail red (+), next to column a | 3V3 rail red (+) |
| GND | 3V3-rail blue (-) | 3V3-rail blue (-) |
| D0 | i12 (D34) | i11 (D35) |
| A0 | not connected | not connected |

## Test (TESTED, qualitative, 17/12, USB power, sketch test03_all_sensors, now on the DevKit)
- Left: switch LED goes off with paper in the slot; count 23, stable at rest (Q3, Q4, Q5).
- Right: count 6 after moving paper in the right slot (5 slow passes were asked), left stayed 0 (Q7). At rest 0 (Q6).
- Not done: 20 counts per turn with the 20-slot disc, bounce check, speed.

## MPU6050 (GY-521), address 0x68 = LEFT position (added 19:19), M/F jumpers
| Pin | to |
|---|---|
| VCC | 3V3 rail red (+) |
| GND | 3V3-rail blue (-) |
| SCL | c14 (D22) |
| SDA | c11 (D21) |
| AD0 | 3V3-rail blue (-) -> 0x68 |
| XDA, XCL, INT | not connected |

This is the second module of the two bought. The first one is set aside (solder bridge, VCC-GND beep).
0x69 (RIGHT) is missing: free holes d14 (SCL), d11 (SDA), AD0 -> 3V3 rail red.
Test (TESTED, qualitative, test03): flat on the breadboard a = -0.07 / 0.14 / 1.01 to 1.02 g, total 1.02 to 1.03 g (calculated), about 1 g as expected (Q12, Q13).
Not done: tilt test, gyro check, calibration.

## MPU6050 (GY-521), address 0x69 = RIGHT position (working since 19:51, third module), M/F jumpers
| Pin | to |
|---|---|
| VCC | 3V3 rail red (+) |
| GND | 3V3-rail blue (-) |
| SCL | d14 (D22) (e14 was also allowed) |
| SDA | d11 (D21) (e11 was also allowed) |
| AD0 | 3V3 rail red (+) -> 0x69 |
| XDA, XCL, INT | not connected |

Fault found on the way: 0x69 gave wrong values (X and Z exactly 0.00, total 0.26 to 0.52 g); gone after Ahmed re-soldered the pins.
Test (TESTED, qualitative, Q18): 0x68 = 0.78 / 0.02 / 0.69 (1.04 g), 0x69 = -0.35 / 0.24 / 0.87 (0.97 g), both at the same time (totals calculated).
Not done: calibration, gyro check, long run / shake test.
