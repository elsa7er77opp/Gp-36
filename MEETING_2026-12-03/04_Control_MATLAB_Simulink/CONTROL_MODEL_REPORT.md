# GP36 control model report - stopping distance, max safe speed, PI design (2026-11-26)

**All results are SIMULATED or CALCULATED from datasheet values and ASSUMPTIONS. No vehicle, motor or battery has been
measured. Nothing here is a pass of A2 or A5.** Code: `matlab/control_v1/` (`run_all.m` reproduces everything, MATLAB
R2024b Update 10). Results: `matlab/control_v1/results/`, figures: `matlab/control_v1/figs/` (PNG + .fig).

## 1. Method
- Environment (`matlab/control_v1/env_ver_R2024b.txt`): MATLAB R2024b with Simulink, Simscape (+Electrical, Driveline,
  Multibody, Battery), Control System Toolbox, Simulink Control Design, System Identification Toolbox, Stateflow - all present.
- **P1** `params.m`: one table per vehicle with value, unit, source or ASSUMED (`results/params_small.csv`, `params_big.csv`).
- **P2** `p2_analytic.m`, `brake_model.m`: d_stop = v * t_lat + braking distance; braking modes coast / short brake /
  reverse pulse; closed-form two-phase solution (tyre-limited, then linear motor law); written hand check.
- **P3** `p3_build_validate.m` builds `gp36_plant.slx` programmatically: battery (sag) -> L298N average model (constant
  1.8 V drop) -> 4 DC gear motors -> wheels -> vehicle mass with drivetrain friction inside the tyre limit, rolling
  resistance and grade; encoder quantisation (20 edges/rev). The plant equations are in `gp36_deriv.m`, shared by the
  Simulink MATLAB Function block and the fast MATLAB engine `gp36_sim.m` (RK4). **First-principles Simulink, not Simscape
  blocks**: Simscape Electrical is installed, but one shared equation set lets the analytic model, Simulink and the sweep
  engine be cross-checked exactly; a Simscape version is a possible follow-up, not done.
- **P4** `p4_pi_design.m`: pidtune on the ZOH-discretised linear model (+1 sample delay, +0.5 sample estimate lag),
  then nonlinear checks with saturation, anti-windup, quantisation, slope and battery disturbances.
- **P5** `p5_scenarios.m`: Stateflow chart SAFE/WARNING/STOP (built programmatically, `gp36_supervisor.slx`) + transport
  delay + hub + plant for a representative case; bisection sweeps with `gp36_sim` for max v_warn / v_safe; link loss;
  hub local reflex. `p5b_proposal_check.m` checks the proposed speeds.
- **P6** `p6_sensitivity.m` tornado. **P7** `speed_pi.h` + host test. **P8** `p8_sysid.m` (simulated data only).

## 2. Parameters (small car; full table with sources in `results/params_small.csv`)
| Parameter | Value | Source |
|---|---|---|
| Motor class | TT 1:48, Adafruit 3777 measured: 250 rpm / 160 mA no-load, 1.5 A stall at 6 V | adafruit.com/product/3777 |
| R_m, k_m (output shaft), T_f | 4.0 ohm, 0.2047 V.s/rad, 0.0328 N.m | derived from the line above (3 V point gives R 2.7 ohm) |
| Motors / wiring | 4, two in parallel per L298N channel | outline (4WD); wiring ASSUMED |
| L298N | drop 1.80 V at 1 A (3.2 V max), 4.9 V max at 2 A; 2 A DC per channel | ST L298 datasheet |
| Battery | 2S, 7.4 V nom, 8.4 V full, 6.6 V low; R_cell <= 0.10 ohm | outline; Samsung ICR18650-26J spec |
| Wheel radius | 32.5 mm | ASSUMED (65 mm TT wheel) |
| Mass | car 1.0 kg ASSUMED + pod 0.602 kg (CAD v5.1 known items) = 1.602 kg | v5_1_report.json |
| Crr / mu | 0.07 / 0.6 | CasterHQ soft rubber 0.06-0.08; Engineering ToolBox rubber-dry concrete 0.6-0.85 |
| Encoder | 20 slots/rev -> 10.2 mm per edge | ASSUMED |
| MAX_PWM, Ts, LINK_LOST | 200/255, 20 ms, 300 ms | firmware config.h |
| Latency | software part p95 48.96 ms (laptop only, not end-to-end); swept 0.1-1.0 s; A2 target 0.3 s | latency_2026-11-20.md; protocols v2 |
Inconsistency noted: the TT spec sheet stall torque 0.8 kg.cm (0.078 N.m) is far below k_m*(1.5-0.16 A) = 0.274 N.m from
the ideal model; gear losses under load are not modelled. Big car: motor unknown; only a deceleration sweep (0.5-5 m/s2).

## 3. Validation (P3 vs P2) - `results/p3_validation.json`
| Check | Simulink | Analytic | Engine | Result |
|---|---|---|---|---|
| Steady speed at MAX_PWM, 7.4 V | 0.55199 m/s | 0.55199 m/s | 0.55199 m/s | equal to 1e-13 |
| Power balance at steady state | 3.4963 W in | 3.4963 W copper + friction | - | closes |
| Coast distance from 0.487 m/s | 39.35 mm | 38.88 mm | 39.36 mm | +0.48 mm |
| Short-brake distance from 0.487 m/s | 19.42 mm | 19.39 mm | 19.43 mm | +0.03 mm |
| Coast energy: 1/2 m_eq v^2 vs friction work | 0.1995 J | 0.2020 J | - | 1.2 % (1 ms current decay at the switch is not in the analytic model) |
| Stateflow model vs engine (scenario, gap) | 0.4305 m | - | 0.4265 m | 3.9 mm (chart sample timing vs engine queue) |
Tolerance rule (written in the script): steady speed within 2 %, stopping distance within 5 mm -> **PASS**.
First run failed: drivetrain friction had been applied outside the tyre limit (decel up to 8.7 m/s2 > mu*g); both models
were corrected to the same physics before the pass.

## 4. Results
### 4.1 Stopping distance and max speed (P2, CALCULATED) - `figs/p2_stopping_distance.png`, `figs/p2_max_speed_vs_latency.png`
- Braking distance from 0.5 m/s: coast 0.041 m, short brake 0.020 m, reverse 0.020 m (reverse = short because both hit the
  tyre limit). Latency dominates: at t_lat 0.3 s the latency part alone is 0.150 m.
- Hand check (`results/p2_hand_check.txt`): short brake, v0 0.5 m/s, t_lat 0.3 s -> 0.02041 m braking + 0.150 m = 0.1704 m;
  `brake_model` gives 0.02041 m.
- Max speed at the STOP decision that still stops within 0.40 m (STOP at 0.5 m, margin 0.10 m), t_lat 0.3 s:
  coast 0.895, short 1.04, reverse 1.04 m/s. Big car (deceleration ASSUMED 0.5 / 1.5 / 3 / 5 m/s2): 0.50 / 0.73 / 0.89 / 1.0 m/s.
- **Reachable speed is the real limit**: at MAX_PWM 200 and 7.4 V the small car reaches 0.552 m/s (6.6 V: 0.452; 8.4 V:
  0.676 m/s, P6). R10 (1 m/s) is not reachable with TT-class motors under the bench PWM cap.

### 4.2 PI speed controller (P4, SIMULATED) - `results/p4_pi_design.json`, `figs/p4_*`
- **Kp = 0.0698, Ki = 6.976 (duty per m/s), Ts = 20 ms**, output 0..0.784, conditional-integration anti-windup.
- Linear loop: gain margin 13.4 dB at 21.1 rad/s, phase margin 62.1 deg at 6.0 rad/s; step rise 0.20 s, overshoot 4.8 %, settling 0.56 s.
- Nonlinear plant, 0 -> 0.30 m/s step: edge-period estimate - rise 0.15 s, overshoot 9.0 %, settling 0.57 s, ripple 0.5 mm/s;
  count-per-Ts estimate - ripple 32 mm/s, settling 1.80 s (unusable resolution: 0.51 m/s per count).
- Disturbances at t = 2 s (edge-period estimate): 5 % slope -> speed error after 2 s +0.01 mm/s; battery 8.4 -> 6.6 V ->
  -0.03 mm/s. Open-loop PWM for comparison: 5 % slope -> -26.7 mm/s (-8.9 %); battery drop -8.2 mm/s (the open-loop
  feed-forward was given the measured battery voltage; a fixed duty would do worse).

### 4.3 Scenarios (P5, SIMULATED) - `results/p5_scenarios.json`, `results/p5b_proposal_check.json`, `figs/p5_*`
- Max v_warn / v_safe stopping >= 0.10 m before the obstacle: for t_lat 0.1-0.5 s every reachable speed (<= 0.552 m/s) passes
  in all brake modes. t_lat 0.75 s: v_warn <= 0.471 (coast) / 0.481 (short, reverse); t_lat 1.0 s: v_warn <= 0.369 / 0.378 m/s.
  (Max v_safe in the sweep is limited by reachability except coast at 0.75 s, 0.469 m/s, an interaction with the PI
  slowing from v_safe to v_warn; treat the sweep as indicative.)
- **Proposal v_safe 0.45 m/s, v_warn 0.25 m/s**: passes for t_lat 0.1-1.0 s and all three brake modes; gap 0.23-0.47 m
  (nominal) and 0.16-0.40 m (pessimistic: mu 0.4, half drivetrain friction, car 1.6 kg, battery 6.6 V, TF-Luna +6 cm).
- Link loss while driving (hub stops 300 ms after the last command): 0.3 m/s -> zero speed after 0.40 s (coast) / 0.36 s
  (short), 0.10 m travelled; 0.5 m/s -> 0.47 s / 0.39 s, 0.19 / 0.17 m. Below the A5 limit of 1 s, **simulation only**.
- Hub local reflex (firmware LOCAL_STOP_CM 50, coast): 0.5 m/s with 1.0 s laptop latency -> gap 0.45 m; the same case
  without the reflex hits the obstacle (gap -0.00003 m).

### 4.4 Sensitivity (P6, CALCULATED, v 0.40 m/s, t_lat 0.3 s) - `results/p6_sensitivity.csv`, `figs/p6_tornado.png`
| Metric (baseline) | Dominant parameters (low -> high) |
|---|---|
| Stop distance, short brake (0.133 m) | **t_lat 0.1-0.5 s: 0.053-0.213 m**; mu 0.4-0.85: 0.138-0.131; others < 3 mm |
| Stop distance, coast (0.146 m) | **t_lat: 0.066-0.226 m**; T_f x0.5-1.5: 0.163-0.139; m_car 0.6-1.6: 0.141-0.153 |
| Reachable speed at MAX_PWM (0.552 m/s) | **k_m x0.8-1.2: 0.680-0.464**; **V_bat 6.6-8.4: 0.452-0.676**; T_f: 0.609-0.495 |
**Measure first on the real car:** (1) end-to-end latency (A2 protocol), (2) motor constant and friction (no-load speed,
stall current, coast-down - SYSID_PROCEDURE.md), (3) battery voltage under load, (4) mass, (5) tyre grip on the test floor.

### 4.5 ESP32 port (P7) - `hardware/firmware/esp32_devkit_hub/speed_pi.h`
- Same equations as `pi_step.m`. Compiles for the ESP32 (xtensa-esp32-elf gcc/g++ 14.2.0 from the Arduino install,
  -Wall -Wextra -Werror, compile only). **No host C/C++ compiler is installed**, so the host test runs a line-by-line
  float32 Python port and checks that the C body has the same statements: 200 steps (99 saturated), max difference
  1.8e-7 (duty) and 1.8e-7 (integrator) vs MATLAB -> PASS (`matlab/control_v1/host_test/host_test_output.txt`).
  Backup path for a native host run: MSVC Build Tools or MinGW-w64 (needs Ahmed's OK to install).

### 4.6 System identification kit (P8, SIMULATED data only) - `review/stage64/SYSID_PROCEDURE.md`, `results/p8_sysid.json`
Physics method recovers k_m +3.1 %, friction force -1.2 %, R_m +2.3 %; tfest first-order fit 90.3 % but tau 0.079 s vs
0.042 s true (encoder estimate lag) -> use the physics method for the motor constants, tfest only as a cross-check.

## 5. Limitations
Single plant class with assumed wheel, mass, encoder and wiring; constant L298N drop; no tyre-slip dynamics (force clamp);
coast modelled as instant current decay; no Wi-Fi jitter model (pure delay); TF-Luna as an ideal range (bias case only);
FSM range thresholds only (no camera detection model); big car only as a deceleration sweep. The L298N is likely
**over its 2 A per channel at start-up/stall** with two TT motors in parallel (2 x 1.5 A stall, Adafruit) - check on the car.

## 6. What must be measured on each car
Small car: wheel diameter, encoder slots, motor wiring (parallel pairs?), no-load speed and current at 6 V, stall
current (briefly), mass with pod, coast-down distance from known speeds, short-brake distance, floor grip.
Big car: motor type and rating, driver, battery voltage, gear/chain ratio, wheel radius, mass, braking deceleration.
