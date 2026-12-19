# Bought vs needed - 2026-12-11

Source: Gravity Electronics quote no. 6598, 11/12/2026 20:10 (photos quote_6598_p1/p2.jpg), total 2,248.5 EGP, 33 lines.
Ahmed (chat 20:13): "these are the things that will come". Nothing received or checked yet.
Compared with: Project doc claude/32 (shopping list) and CAD v5.1-v5.3 panel parts (pod_v5_1.py lines 38-41).

## On the quote (OK for the design)
ESP32-CAM 550, ESP32-CAM uploader 90, ESP32 30-pin 330, MPU6050 x2 300, OLED 0.96 I2C 180, L298N 85,
IR encoder sensor x2 110 + 20-slot 26 mm wheels x2 20, 18650 x2 120, 2x18650 holder 20, BMS 2S 8.4 V 3 A 45,
LM2596S 60, DC jack 5.5x2.1 5, male + female headers 20, perfboard 7x9 30, M/F + M/M jumpers 80,
red/black cable 1 m 15, 1000 uF 25 V x2 8, resistors 1k / 2.2k / 4.7k / 10k x5 each 10, micro-USB cable 60,
breadboard 830 50, M3 x 12 x10, M3 x 8 x10, M3 nuts x20 32.5.

## Differs from the design - check when the parts arrive
| Item | Design | Bought | Effect |
|---|---|---|---|
| Rocker switch | KCD1, panel cutout 21.2 x 15.0 (assumed) | ON/OFF 2-pin "17 x 11 mm" | Hole in power_panel too big -> measure; buy KCD1 or change cutout before printing power_panel |
| Fuse holder | 5x20 panel holder, hole 12.5 | inline "with wire" | Panel fuse hole unused (OK); fuse inside the pod |
| Fuse | T2A | 3 A glass (fast) | Higher limit than planned |
| BMS | 2S 5 A | 2S 3 A balance | Check motor current (stall) against 3 A |
| 18650 | 2600 mAh genuine | "UltroFire" 2600-3000 mAh, 60 EGP each | Brand often fake capacity: check weight (~45 g genuine) and voltage on arrival |
| Echo divider | 1k / 2k | 1k / 2.2k available | 5 V x 2.2/3.2 = 3.44 V (calculated) < 3.6 V ESP32 max but > 3.3 V; use 1k+4.7k top / 10k bottom = 3.18 V (calculated) |
| Screw terminals | 4 | 1 | 3 missing |

## Still missing (not on the quote)
- 2S 8.4 V charger (needed before the batteries can be charged)
- 3 x 2-pin screw terminals
- M3 heat-set inserts (brackets, us_carrier ears) - or decide to use nuts
- M6 bolts + nuts for guide_A_L/R (count from CAD)
- GX20 12-pin connector pair (LiDAR / vehicle cable; can wait)
- 22 AWG wire (only 1 m red/black bought)
- PLA ~0.5 kg (pod 457.5 g at 100 %, calculated) + small PETG for guides (142.4 g at 100 %)
- Fastener counts (M3, M6, inserts) to be confirmed from the CAD before buying
