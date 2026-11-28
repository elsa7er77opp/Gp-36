# System identification procedure - for when a car arrives (2026-11-26)

Status: procedure + script verified on **SIMULATED data only** (`matlab/control_v1/p8_sysid.m`, `results/p8_sysid.json`).
Running it on a car is a hardware action: it needs Ahmed's approval (motors, COM/Wi-Fi, flashing a test build).

## 0. Before driving
- Car on blocks (wheels free) for steps 1-2, then on the floor for 3-5. Clear area >= 5 m, someone at the power switch.
- Measure: wheel diameter (calipers, 3 places), encoder slots (count), mass with pod (scale), battery voltage at rest.
- Log format (one CSV per run, hub status at 50 Hz is enough): `t_us, duty_L, duty_R, enc_count_L, enc_count_R,
  edge_period_us_L, edge_period_us_R, vbat_mv, mode` (mode: 0 drive, 1 coast, 2 short brake) + run notes
  (date, car, floor, battery). Phone video at 60 fps of a tape measure along the path for steps 3-5 (speed and
  stopping distance cross-check).

## 1. No-load speed vs duty (wheels free)
Duty 0.30, 0.45, 0.60, 0.75 for 3 s each (open loop, PWM only). Record steady edge period. Repeat at two battery levels.
## 2. Stall current (short, optional)
Only with a current meter and Ahmed's OK; 1 s maximum per test to protect the L298N (2 A per channel limit).
## 3. Floor PWM steps + coast-down
Same duty steps on the floor (straight line), then bridge off (coast) at the end. Mark the coast start on video.
## 4. Brake test
Steady at 0.3 m/s (closed loop), STOP with (a) coast, (b) short brake if the firmware supports it; measure the
stopping distance on video and from edge counts. 10 runs each.
## 5. Latency (A2 protocol, separate approval)
End-to-end frame-to-decision timing as in `ACCEPTANCE_TEST_PROTOCOLS_v2_FROZEN.md` A2.

## Identification (script `p8_sysid.m`; replace the simulated log with the real CSV)
1. Steady speed per step v_ss = a*d - b (least squares).  k_m = (V_bat - V_drop) * r_w / a.
2. Friction force from the coast **distance** (edge counts): F_f = 1/2 * m_eq * v0^2 / d_coast (the edge-period speed
   estimate times out within ~0.1 s of coast-down with 20 slots, so the slope method is not reliable).
3. R_m = b * n * k_m^2 / (r_w^2 * F_f).
4. Cross-check: tfest first-order fit on one step (gain and time constant). In simulation it overestimates tau
   (0.079 s vs 0.042 s) because of the speed-estimate lag; use it only as a sanity check.
5. Update `params.m` (new set name per car), re-run `run_all.m`, re-tune the PI, re-check v_safe / v_warn.

## Verification on simulated data (`results/p8_sysid.json`)
| Quantity | Identified | True (model) | Error |
|---|---|---|---|
| k_m (V.s/rad, output shaft) | 0.2111 | 0.2047 | +3.1 % |
| Friction force (N) | 5.073 | 5.132 | -1.2 % |
| R_m (ohm) | 4.092 | 4.000 | +2.3 % |
| tfest gain (m/s per duty) / tau (s) | 0.866 / 0.079 | 0.889 / 0.042 | -2.6 % / +86 % |
Acceptance proposal for the real data (to be approved): repeat runs agree within 5 % for k_m and F_f; predicted vs
measured stopping distance within 20 mm.
