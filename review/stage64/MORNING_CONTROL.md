# Morning report - MATLAB / Simulink / Stateflow control lane (2026-11-26)

**Done: parameter table, analytic stopping-distance model with hand check, Simulink plant (validated), discrete PI with
margins, Stateflow supervisor scenarios, sensitivity, ESP32 PI header + host test, system-ID kit.** All SIMULATED or
CALCULATED; no car, motor, flashing or serial port. Nothing here is an A2 or A5 pass.

## Done, with evidence
| Item | Status | Evidence |
|---|---|---|
| P1 parameters with sources | done | `matlab/control_v1/params.m`, `results/params_small.csv`, `params_big.csv` |
| P2 analytic + hand check | calculated | `p2_analytic.m`, `brake_model.m`, `results/p2_hand_check.txt`, `figs/p2_*.png` |
| P3 Simulink plant + validation | simulated, PASS (rule in script) | `gp36_plant.slx`, `p3_build_validate.m`, `results/p3_validation.json` |
| P4 PI design | simulated | `p4_pi_design.m`, `results/p4_pi_design.json`, `figs/p4_*.png` |
| P5 Stateflow + scenarios | simulated | `gp36_supervisor.slx`, `p5_scenarios.m`, `p5b_proposal_check.m`, `results/p5*.json`, `figs/p5_*.png` |
| P6 sensitivity | calculated | `p6_sensitivity.m`, `results/p6_sensitivity.csv`, `figs/p6_tornado.png` |
| P7 ESP32 port | compiled for ESP32 + host port test PASS (not flashed, not integrated) | `hardware/firmware/esp32_devkit_hub/speed_pi.h`, `matlab/control_v1/host_test/` |
| P8 system-ID kit | verified on simulated data | `review/stage64/SYSID_PROCEDURE.md`, `p8_sysid.m`, `results/p8_sysid.json` |
| Plan / report | written | `review/stage64/CONTROL_PLAN.md`, `review/stage64/CONTROL_MODEL_REPORT.md` |
Environment: MATLAB R2024b Update 10 with Simulink, Simscape (+Electrical), Control System Toolbox, Simulink Control
Design, System Identification Toolbox, Stateflow (`matlab/control_v1/env_ver_R2024b.txt`).

## Numbers (sources in CONTROL_MODEL_REPORT.md)
- Proposed **v_safe 0.45 m/s, v_warn 0.25 m/s**: stop 0.23-0.47 m before the obstacle (nominal) and 0.16-0.40 m
  (pessimistic) for latency 0.1-1.0 s, all brake modes (SIMULATED).
- Max speed at the STOP decision that stops within 0.40 m at t_lat 0.3 s: coast 0.895, short 1.04 m/s (CALCULATED);
  but the car only **reaches 0.552 m/s** at MAX_PWM 200 / 7.4 V with the assumed TT motors.
- **PI: Kp 0.0698, Ki 6.976, Ts 20 ms**; GM 13.4 dB, PM 62.1 deg; nonlinear step overshoot 9.0 %, settling 0.57 s; slope 5 % and
  battery 8.4 -> 6.6 V rejected (error < 0.03 mm/s after 2 s); open loop loses 8.9 % on the slope.
- Link loss -> zero speed: 0.47 s (coast) / 0.39 s (short) from 0.5 m/s (SIMULATED, A5 limit 1 s).
- Sensitivity: latency dominates stopping distance (0.053-0.213 m for 0.1-0.5 s); motor constant and battery voltage
  dominate reachable speed.

## Issues found
1. **Firmware STOP is a coast** (IN1 = IN2 = LOW, PWM 0); a fast brake needs EN high + IN1 = IN2. Short brake halves the
   braking distance (0.041 -> 0.020 m at 0.5 m/s). Changing firmware needs approval.
2. **Encoder count-per-20 ms is useless** (0.51 m/s per count at 20 slots/65 mm); use the edge period (done in speed_pi.h).
3. R10 1 m/s is not reachable with TT-class motors under MAX_PWM 200 (0.552 m/s); and two TT motors per L298N channel
   can exceed 2 A at stall.
4. No host C/C++ compiler: P7 host test is a float32 Python port + ESP32 cross-compile (backup: install MinGW/MSVC with OK).
5. Model fix during validation: drivetrain friction moved inside the tyre limit (first run disagreed by 6.4 mm).
6. Simscape blocks not used (first-principles Simulink with shared equations); possible follow-up.

## Decisions needed from Ahmed
1. Accept v_safe 0.45 / v_warn 0.25 m/s as the L2 proposal (for the small car, to be re-checked after system ID)?
2. Allow a firmware change for a real short brake on STOP and for integrating speed_pi.h (not flashed until approved)?
3. Raise MAX_PWM or change motors if R10 1 m/s must be shown?

## One next action
When the small car arrives: run SYSID_PROCEDURE.md steps 0-1 (wheels free, Ahmed's OK) and re-run `run_all.m` with the measured parameters.
