# FASTENERS - pod v5.4 vs bought (quote 6598) - 11/12/2026

Source: hardware/cad_v5_4/pod_v5_4.py (FASTENERS table), screws modelled in the CAD + holes listed in the CAD notes. Counts are from the CAD, not from a real assembly.

| Where | Qty | v5.3 | v5.4 | Note |
|---|---|---|---|---|
| cam bracket pivot + lock (tower flange -> ear) | 4 | M3x8 + insert | M3x8 self-tap | pilot 2.7 |
| LiDAR bracket pivot + lock | 4 | M3x8 + insert | M3x8 self-tap | pilot 2.7 |
| HC-SR04 carrier pitch pivot + lock (2 per side, 2 sensors) | 8 | M3x8 + insert | M3x8 self-tap | pilot 2.7 |
| HC-SR04 base yaw pivot + lock (to plate) | 4 | M3x12 + nut | M3x12 + nut | unchanged |
| tower foot to plate | 2 | M3x12 + nut | M3x12 + nut | unchanged |
| tower cap to tower | 2 | M3x12 + nut | M3x12 + nut | unchanged |
| battery door to panel | 1 | M3x10 + insert | M3x12 self-tap | pilot 2.7 x 9.5 |
| power panel feet to plate | 4 | M3x10 + nut | M3x12 + nut | M3x10 reached only the nut face (0 mm thread in the nut, calculated from v5.2 env: head on foot top z 10, shank 10, nut z -2.4..0); M3x12 gives 2 mm, M3x16 would be better |
| perfboard frame posts (plate -> post -> perfboard) | 4 | M3x30 + nut | M3x30 + nut | NOT bought |
| guide_A lock screw (PETG, into the rail) | 2 | M3 + insert | M3x8 self-tap | pilot 2.7 |
| guide_A to deck | 4 | M6 bolt + nut | M6 bolt + nut | NOT bought; length depends on the car deck |
| battery holder to tray (nut pockets) | 2 | M3 + nut | M3x8 + nut | holder holes ASSUMED |
| HC-SR04 board to carrier (4 x M2 per sensor) | 8 | M2 | M2 (or tape / zip tie) | NOT bought |

## Totals
| Item | Need | Bought | To buy |
|---|---|---|---|
| M3x8 | 20 | 10 | 10 |
| M3x12 | 13 | 10 | 3 |
| M3 nut | 18 | 20 | 0 |
| M3x30 | 4 | 0 | 4 |
| M6 bolt | 4 | 0 | 4 |
| M6 nut | 4 | 0 | 4 |
| M2 screw | 8 | 0 | 8 |

Not counted: fixing of L298N, LM2596 (2.5 mm self-tap bosses), IMU boards, ESP32 boards, OLED - check at assembly. Buy a few spares of each M3 length.
