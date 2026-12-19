# Control-screen STOP: integration proposal (C3) and optional radio stop (C4) - 2026-11-26

Status: **PROPOSALS, NOT APPLIED.** `detect_stream.py`, `hardware/laptop/hub_link.py`, `perception/fsm.py` and configs are
unchanged. `tools/control_panel.py` and `tests/test_control_panel.py` exist and pass in SIMULATION only
(`hardware/cad_v5_1/out/control_panel_tests_SIMULATED.txt`). Driving a real vehicle needs Ahmed's approval.

## C3 - how detect_stream.py would call the panel (exact diff, for approval)
Design: the panel and HubLink start only when `--hub-ip` is given (default behaviour unchanged). The FSM state is mapped to
a speed command (L2 of the control plan). The PWM values default to **0** so that applying this diff alone cannot move
a vehicle; v_safe / v_warn come later from the MATLAB lane and need Ahmed's approval. STOP from the panel always wins.

```diff
--- a/detect_stream.py
+++ b/detect_stream.py
@@ imports
 from perception.types import COCO_NS, HAZARD_NS
+sys.path.insert(0, str(Path(__file__).resolve().parent / "hardware" / "laptop"))
+sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
@@ argument parser (next to the other ap.add_argument lines)
+    ap.add_argument("--hub-ip", default=None, help="ESP32 hub IP; opens the operator STOP panel (hardware use needs approval)")
+    ap.add_argument("--pwm-safe", type=int, default=0, help="PWM for SAFE (0 = no motion; value needs approval)")
+    ap.add_argument("--pwm-warn", type=int, default=0, help="PWM for WARNING (0 = no motion; value needs approval)")
+    ap.add_argument("--drive-lease-s", type=float, default=0.3)
@@ before the main loop (after `cap = open_source(args.source)`)
+    link = panel = None
+    if args.hub_ip:
+        from hub_link import HubLink
+        from control_panel import ControlPanel, start_panel_thread
+        link = HubLink(args.hub_ip, drive_lease_s=args.drive_lease_s).start()
+        panel = ControlPanel(link)                      # starts LATCHED: operator must RESUME on the screen
+        start_panel_thread(panel, "GP36 control - STOP")
+    speed = {"SAFE": args.pwm_safe, "WARNING": args.pwm_warn, "STOP": 0}
@@ in the loop, after `state, reasons = fsm.tick(now)` (dropped frame)
+                if panel:
+                    panel.command("STOP", 0, 0, state)  # no fresh frame -> no DRIVE
@@ in the loop, after `state, reasons = fsm.update(dets, now)`
+            if panel:
+                v = speed[state]
+                panel.command("DRIVE" if v > 0 else "STOP", v, v, state)
@@ finally:
     finally:
+        if panel:
+            panel.press_stop("exit")
+        if link:
+            link.close()                                # last datagram is always STOP
         cap.release()
```
Logging proposal (same approval): add `panel_result` (DRIVE / STOP / LATCHED / PANEL_STALE) to frames.csv.

Verification plan once approved: (1) run with `--source <video>` and the simulated hub (`hardware/laptop/hub_sim.py`) to
check that the panel latches and that PWM stays 0 by default; (2) A5 on hardware only after Ahmed approves hardware use.

## Measured in simulation (tests/test_control_panel.py; laptop + hub_sim over localhost UDP; NOT an A5 pass)
| Case | Two runs on 2026-11-26 |
|---|---|
| STOP press -> hub sim motors (0,0), worst of 10 presses | 63.8 ms, 26.6 ms |
| GUI frozen (no refresh) while the FSM keeps sending DRIVE -> (0,0) (gui_timeout 0.5 s) | 440.2 ms, 575.4 ms |
| Whole program dies, no last STOP -> (0,0) by drive lease 0.3 s / hub LINK_LOST 300 ms | 275.7 ms, 283.7 ms |
The STOP time is bounded by the 20 Hz HubLink heartbeat (50 ms period) plus scheduling; real Wi-Fi, firmware loop time
and motor/vehicle stopping are not included.

## C4 - optional independent radio stop (proposal only; not in the CAD)
Purpose: a stop path that does not depend on the laptop, Wi-Fi or the ESP32.
- Parts (vehicle side, per car): one 433 MHz key-fob receiver relay module, **latching/toggle mode, 12 V or 5 V coil to
  match the vehicle logic supply**, relay contact rated >= the enable-relay coil current (the loop carries only the
  coil current, not motor current), plus the matching key fob. Cost: not quoted (no shop prices checked; buying needs
  Ahmed's approval).
- Wiring: the radio relay's **NC contact in series with the enable loop** (vehicle +V -> radio NC -> pin 8 ... pin 9 ->
  enable relay coil). Fob press opens the loop -> enable relay drops -> no motor supply. Reset needs a second press
  (latching mode) - decide whether reset should instead require walking to the car.
- Risks: 433 MHz range and interference not measured; a receiver that fails "closed" does not stop the car - so it is
  an additional path, never the only one; test it as part of A5 on hardware.
- Not added to CAD or wiring unless Ahmed approves.
