# Screens of the INSIDE of the GP36 Simulink blocks - index (2026-12-11, Claude Code on the laptop)

For the supervisor meeting 15/12/2026. Meaning of every block: `../INSIDE_THE_BLOCKS.md`.
Source models (read only, unchanged - sha256 of all 61 files in `matlab/control_v1` outside `slprj` identical before/after,
no file in `matlab/control_v1` newer than the start of this work): `matlab/control_v1/gp36_plant.slx`, `gp36_supervisor.slx`, `gp36_deriv.m`.
MATLAB R2024b Update 10. Models were closed without saving (Dirty = off logged). Cache went to `%TEMP%\gp36_blocks_cache`.
All pictures are of the SIMULATION model (nothing measured on hardware).

**Show in the meeting** = files marked SHOW. Files marked "superseded" are kept only as history (first pass).

## 1. Top level (print at 200 dpi, `_scripts/export_batch.m`, log `export_batch_log.txt`)

| File | What it shows | Source | Check |
|---|---|---|---|
| `01_gp36_plant_top.png` (2014x753) | SHOW. Plant test model: Step `duty`, Step `mode`, Constant `Vbat` (Vb), Constant `grade` (0) -> MATLAB Function `plant` -> Integrator `x` (1/s, states i, v, s) -> `log_x`; Demux -> Fcn `encoder` -> `log_cnt` | gp36_plant.slx | readable, not cut |
| `02_gp36_supervisor_top.png` (2583x558) | SHOW. Closed loop: Fcn `range` (2.6 - s) -> Stateflow `fsm` -> Transport Delay `latency` -> MATLAB Function `hub` -> MATLAB Function `plant` -> Integrator `x` -> back to range | gp36_supervisor.slx | readable, not cut |
| `03_gp36_supervisor_fsm_sfprint.png` (512x139) | Stateflow chart by sfprint - too small for slides | gp36_supervisor.slx / fsm | low resolution, use 07 |
| `03b_gp36_supervisor_fsm_print200.png` (289x281) | print -s of the chart gives only the block icon, not the chart | gp36_supervisor.slx / fsm | not usable |

## 2. Code inside the MATLAB Function blocks (`code/`, read with sfroot -> Stateflow.EMChart.Script)

| File | What it is | Source |
|---|---|---|
| `code/gp36_plant__plant_code.m` | `dx = gp36_deriv(x, duty, mode, Vbat, grade, p);` (one line calls gp36_deriv.m) | gp36_plant.slx / plant |
| `code/gp36_supervisor__plant_code.m` | `dx = gp36_deriv(x, duty, mode, Vbat, 0, p);` (grade fixed 0) | gp36_supervisor.slx / plant |
| `code/gp36_supervisor__hub_code.m` | hub: feed-forward duty, vref = v_safe or v_warn, STOP -> duty 0 + mode 2 (short brake). No PI. | gp36_supervisor.slx / hub |
| `code/gp36_supervisor__fsm_transitions.txt` | Stateflow states and transitions as text (the chart drawing has overlapping labels) | gp36_supervisor.slx / fsm |

FSM (from `code/gp36_supervisor__fsm_transitions.txt`): states SAFE (st = 0), WARNING (st = 1), STOP (st = 2);
default -> SAFE; SAFE -> STOP [r < 0.5] order 1; SAFE -> WARNING [r < 2] order 2; WARNING -> STOP [r < 0.5] order 1;
WARNING -> SAFE [r >= 2] order 2. (r = range in m.)

## 3. Screenshots of the editors (`_scripts/gui_shots.m`, `gui_fix.m`, window capture `shot_window.ps1`)

| File | What it shows | Source | Check |
|---|---|---|---|
| `04_editor_gp36_plant__plant.png` | SHOW. MATLAB Function editor of gp36_plant/plant (3 code lines) | gp36_plant.slx | right window, readable |
| `05_editor_gp36_supervisor__plant.png` | SHOW. MATLAB Function editor of gp36_supervisor/plant | gp36_supervisor.slx | right window, readable |
| `06_editor_gp36_supervisor__hub.png` | SHOW. MATLAB Function editor of gp36_supervisor/hub (7 code lines) | gp36_supervisor.slx | right window, readable |
| `07_stateflow_gp36_supervisor__fsm.png` | SHOW. Stateflow editor, chart fsm at 200 % | gp36_supervisor.slx | readable; transition labels overlap in the model itself -> read with the FSM text above |
| `08_editor_gp36_deriv_m.png` | gp36_deriv.m at font 16 - only lines 1-30 of 39 | control_v1/gp36_deriv.m | superseded (cut), use 08b |
| `08b_editor_gp36_deriv_m_full.png` | SHOW. gp36_deriv.m, all 39 lines (font 12): battery sag, L298N, motor 3 modes, forces, stiction, grip limit | control_v1/gp36_deriv.m | whole function visible, readable |

Code font size was changed only with `TemporaryValue` (not saved). The editor was undocked for the shot and re-docked (logged).
Small text at the top-right corner of the big screenshots ("FPS / GPU / CPU / LAT") is an overlay of another program on the laptop, not MATLAB.

## 4. Block parameter dialogs

Second pass (`b` files): model variables put in the base workspace first, exactly as `demo_plant.m` lines 5-7 (+ mode1 = 2):
t_sw = 1.5, duty0 = 0.784314, duty1 = 0, mode1 = 2, Vb = 7.4, rw = 0.0325, Nsl = 20 (values from `gui_fix_log.txt`).
The dialogs show the variable NAMES; the values above are what demo_plant.m uses.

| File | Block | Shows | Check |
|---|---|---|---|
| `09b_dialog_gp36_plant__duty_Step.png` | gp36_plant/duty (Step) | SHOW. Step time t_sw, initial duty0, final duty1 | OK |
| `10b_dialog_gp36_plant__mode_Step.png` | gp36_plant/mode (Step) | SHOW. Step time t_sw, initial 0 (drive), final mode1 | OK |
| `11b_dialog_gp36_plant__x_Integrator.png` | gp36_plant/x (Integrator) | SHOW. Initial condition x0 (states [i; v; s]) | OK |
| `12b_dialog_gp36_plant__encoder_Fcn.png` | gp36_plant/encoder (Fcn) | SHOW. floor(u/(2*pi*rw/Nsl)) = slot count from distance | OK |
| `13b_dialog_gp36_plant__Vbat_Constant.png` | gp36_plant/Vbat (Constant) | SHOW. Vb | OK |
| `14b_dialog_gp36_plant__grade_Constant.png` | gp36_plant/grade (Constant) | SHOW. 0 (flat floor) | OK |
| `15b_dialog_gp36_supervisor__range_Fcn.png` | gp36_supervisor/range (Fcn) | SHOW. 2.6 - u(1) = obstacle at 2.6 m minus distance s | OK |
| `16b_dialog_gp36_supervisor__latency_TransportDelay.png` | gp36_supervisor/latency (Transport Delay) | SHOW. Time delay 0.3 s (Wi-Fi), buffer 1024 | OK |
| `17b_dialog_gp36_supervisor__x_Integrator.png` | gp36_supervisor/x (Integrator) | SHOW. Initial condition x0 | OK |
| `18b_dialog_gp36_supervisor__Vbat_Constant.png` | gp36_supervisor/Vbat (Constant) | SHOW. 7.4 V | OK |
| `09_...` to `18_...` (no `b`) | same blocks, first pass | superseded: variables were not defined, red "undefined" marks (seen in 09, 10, 11; 13-18 of the first pass were not opened) | do not use |

Not shot: Demux `dmx`, Terminators `t1`/`t2`, To Workspace `log_x`/`log_cnt`/`lst`/`lx` (signal routing / logging only; listed with all parameters in `export_batch_log.txt`).

## 5. v2 = the same equations drawn as ordinary blocks (`matlab/control_v2_blocks/build_gp36_v2.m`, run 2026-12-11 21:12, unchanged script, no build fix needed)

Validation (`matlab/control_v2_blocks/results/v2_validation.json`, SIMULATED, v1 vs v2 same inputs, same solver; rule PASS if every max abs difference < 1e-6):

| Case | max abs diff i [A] | v [m/s] | s [m] | end values v1 / v2 |
|---|---|---|---|---|
| plant full duty from rest | 2.2204460492503131e-16 | 1.1102230246251565e-16 | 2.1175823681357508e-22 | s 1.6195753545207139 / 1.6195753545207139 m, encoder 158 / 158 |
| plant coast from 0.5 m/s | 1.1102230246251565e-16 | 5.5511151231257827e-17 | 5.5511151231257827e-17 | s 0.28347780573295805 / 0.28347780573295811 m, encoder 27 / 27 |
| plant short brake from 0.5 m/s | 1.1102230246251565e-16 | 5.5511151231257827e-17 | 2.7755575615628914e-17 | s 0.26354494264071543 / 0.26354494264071543 m, encoder 25 / 25 |
| supervisor (obstacle 2.6 m, latency 0.3 s, v_safe 0.4, v_warn 0.2) | 1.3877787807814457e-16 | 5.5511151231257827e-17 | 4.4408920985006262e-16 | gap 0.43046756990248936 / 0.43046756990248891 m (p5 json 0.43046756990248936); t_warn 1.85 / 1.85 s; t_stop 9.15 / 9.15 s |

max_abs_diff_all = 4.4408920985006262e-16, tolerance 1e-6, **pass = true**.
Build warnings (stdout `matlab/control_v2_blocks/build_run1_stdout.txt`): 3x "Automated layout might not improve upon original layout";
"buffer for 'gp36_supervisor/latency' was too small ... temporarily increased to 2048" (simulation-time only, the v1 file was not changed).

Pictures in `matlab/control_v2_blocks/screens/` (print 200 dpi by the build script; all opened and checked):

| File | What it shows | Check |
|---|---|---|
| `01_plant_v2_top.png` | v2 plant test model (same inputs as v1) | OK |
| `02_plant_inside.png` | SHOW. Inside "plant": Battery 2S -> L298N driver -> DC motors (electrical) -> force n*k*i/rw -> Vehicle dynamics, w = v/rw feedback | OK |
| `03_battery.png` | Vterm = Vbat - Rbatt*n*abs(i)*abs(duty) | OK |
| `04_l298n.png` | Vm = duty*max(Vterm - Vdrop, 0), Vdrop 1.8 V | OK |
| `05_motor_electrical.png` | SHOW. L di/dt for drive / coast / short brake, switch by mode | OK |
| `06_vehicle_dynamics.png` (5000x1475) | SHOW. Forces, grip limit, stiction band, speed and distance integrators | OK, very wide - zoom in on the slide |
| `07_supervisor_v2_top.png` | v2 closed loop: range -> fsm -> Wi-Fi latency -> hub -> plant | readable; cosmetic: the signal labels after "Wi-Fi latency" overlap ("state st (0 SAFE...)" over "st at the hub") and "s [m]" overlaps the port name |
| `08_hub_feedforward.png` | SHOW. hub as blocks: vref switch, back-EMF + friction voltage, duty = Vm/(Vbat - drop), STOP -> duty 0 + mode 2. Note on it: firmware PI is NOT in this model | OK |
| `09_fsm_stateflow.png` (512x139) | same chart, sfprint | low resolution, use blocks/07 |
| `v1_vs_v2_plant_full_duty.png`, `v1_vs_v2_plant_short_brake.png`, `v1_vs_v2_supervisor.png` | v1 (grey) and v2 (blue dashed) curves of i, v, s - on top of each other | OK |

## Reproduce
```
matlab -batch "addpath('MEETING_2026-12-15/blocks/_scripts'); export_batch"
matlab -r "addpath('MEETING_2026-12-15/blocks/_scripts'); gui_shots; exit"      (desktop needed for window shots)
matlab -r "addpath('MEETING_2026-12-15/blocks/_scripts'); gui_fix; exit"
matlab -batch "cd('matlab/control_v2_blocks'); build_gp36_v2"
```
