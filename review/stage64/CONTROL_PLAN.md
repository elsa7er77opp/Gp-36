# GP36 control plan - speed and stop only (2026-11-26)

Scope: speed and stop of the vehicle carrying the pod. Navigation / path planning are out of scope (outline).
Status: architecture agreed in chat 2026-11-26; L3 PI exists as `hardware/firmware/esp32_devkit_hub/speed_pi.h`
(NOT integrated, NOT flashed). Everything below is a plan + simulation; nothing was run on a vehicle.

## Four layers
| Layer | Where | Input -> output | Rate | Implemented today |
|---|---|---|---|---|
| L1 decision | laptop, `perception/fsm.py` | detections + range (m) -> SAFE / WARNING / STOP; range_warn 2.0 m, range_stop 0.5 m (placeholders, unchanged) | camera frame rate (~22 FPS measured on disk images, latency_2026-11-20.md) | yes (laptop) |
| L2 speed command | laptop (proposal: `CONTROL_PANEL_PROPOSALS.md` C3 diff) | state -> v_ref: SAFE v_safe, WARNING v_warn, STOP 0 + brake | per frame | no (proposal; PWM defaults 0) |
| L3 wheel-speed loop | ESP32 hub | v_ref (m/s), encoder edges -> duty 0..MAX_PWM/255 (PI), brake mode | Ts = 20 ms (proposed) | `speed_pi.h` only (not in the .ino) |
| L4 fail-safe | hub + laptop | no command 300 ms -> STOP (LINK_LOST); laptop stale timeout (fsm.py 1.0 s); drive lease (HubLink); operator STOP screen (latched); enable loop in the connector | 300 ms / 1.0 s / 0.3 s lease | hub LINK_LOST yes; screen + tests in simulation; enable loop on paper (WIRING_v3) |

## Interfaces and signals (units)
| Signal | From -> to | Unit / format | Transport |
|---|---|---|---|
| range | TF-Luna -> hub -> laptop | cm (int) + age ms | UART 115200 -> UDP status 50 Hz |
| state | fsm.py -> L2 | enum SAFE/WARNING/STOP + reasons | in process |
| drive command | laptop -> hub | `C,<seq>,<ms>,<STOP|DRIVE>,<left>,<right>` today: left/right = PWM -255..255 | UDP 5005, 20 Hz heartbeat |
| proposed drive command | laptop -> hub | same packet; left/right reinterpreted as speed in mm/s when the L3 loop is enabled (firmware change, needs approval) | UDP |
| encoder | LM393 -> hub | edges, 20 slots/rev ASSUMED -> 10.2 mm per edge (65 mm wheel ASSUMED) | GPIO34/35 interrupt (connector pins 10/11) |
| motor | hub -> vehicle driver | PWM 1 kHz 8-bit + IN1/IN2 (IN3/IN4) | connector pins 1-6 |
| battery | divider -> GPIO36 | mV | ADC1 |

## Decisions the control study supports (details: CONTROL_MODEL_REPORT.md)
1. Brake on STOP: the present firmware writes IN1 = IN2 = LOW and PWM 0, which is a **coast** on the L298N. A short
   (fast) brake needs EN high + IN1 = IN2. Simulation shows both stop well within the 0.4 m left after the STOP
   threshold for reachable speeds; short brake halves the braking distance (0.041 -> 0.020 m at 0.5 m/s, CALCULATED).
   Firmware change = owner decision.
2. Speed estimate: use the **edge period** (micros between encoder edges), not counts per 20 ms (0.51 m/s resolution).
3. Proposed L2 speeds: **v_safe 0.45 m/s, v_warn 0.25 m/s** (SIMULATED pass with margin for latency 0.1-1.0 s, all brake
   modes, nominal and pessimistic parameters). They are below the speed reachable at MAX_PWM 200 (0.552 m/s CALCULATED).
4. Keep the hub local reflex (LOCAL_STOP_CM 50): with a 1.0 s laptop latency it is the difference between a hit and a
   0.45 m gap in simulation.
5. PI gains Kp 0.0698, Ki 6.98 at Ts 20 ms are for the ASSUMED small-car model; re-tune after system ID (SYSID_PROCEDURE.md).
