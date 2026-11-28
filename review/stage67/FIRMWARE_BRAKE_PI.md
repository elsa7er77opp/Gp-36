# Firmware: active short brake on STOP + closed-loop wheel speed (2026-11-28)

**Status: IMPLEMENTED + TESTED IN SIMULATION / HOST ONLY. NOT FLASHED. NOT VERIFIED ON HARDWARE.**
Owner approval: Ahmed, chat 2026-11-27 22:23 (`review/plan_W10/PROMPT_FIRMWARE_BRAKE_PI.md`). Not done (not approved):
flashing, serial ports, powering hardware, changing FSM thresholds or approved configs, deleting files.

## 1. What changed
Originals kept next to each edited file as `<name>.before_2026-11-27` (the `hardware/` folder is not in git).
Full diff: `review/stage67/firmware_diff_2026-11-28.patch`.

| File | Lines +/- | Change |
|---|---|---|
| `hardware/firmware/esp32_devkit_hub/hub_logic.h` | +97 / -5 | `MotorMode` OFF / BRAKE / RUN; `hub_decide` returns BRAKE for every stop reason, OFF while `init_pending`; SPEED command parser; `HubSpeedCtl` + `hub_speed_tick` (one PI per side, stop resets both integrators) |
| `hardware/firmware/esp32_devkit_hub/esp32_devkit_hub.ino` | +45 / -8 | brake output stage; EN pins driven LOW as GPIO before PWM attach; `motorsReady` set at the end of `setup()`; encoder edge-period speed in the ISRs; PI tick every 20 ms after `hub_decide`, before `applyMotors` |
| `hardware/firmware/esp32_devkit_hub/config.h` | +15 / -0 | `BRAKE_PWM 255`, `PI_PERIOD_MS 20`, `PI_KP 0.06976f`, `PI_KI 6.976f`, wheel radius 0.0325 m and 20 slots (ASSUMED), encoder timeout 200 ms |
| `hardware/firmware/esp32_devkit_hub/speed_pi.h` | +2 / -2 | header comment; `n++` on a volatile replaced by `n = n + 1` (C++20 `-Wvolatile`). PI body unchanged (MATLAB port test re-run: PASS) |
| `hardware/laptop/hub_link.py` | +15 / -1 | additive `set_speed(left_mps, right_mps)` (clamped to +-1.0, NaN -> STOP); the drive lease now also covers SPEED. DRIVE / STOP unchanged |
| `hardware/laptop/hub_sim.py` | +95 / -3 | Python copy of the new logic (`decide_mode`, `SpeedCtl`, `pi_step`), SPEED packets, first-order wheel model (ASSUMED plant from `p4_pi_design.json`) |
| `hardware/firmware/tests/test_hub_logic.cpp` | extended | brake per stop reason, boot OFF, SPEED parsing, integrator reset, saturation, sign change |
| `hardware/tests/test_hub_brake_pi.py` | new | same vectors on the Python copy + C-statement check + UDP simulation |
| `perception/speed_targets_candidate_small_car.yaml` | new | v_safe 0.45 / v_warn 0.25 m/s as a CANDIDATE file; not read by `fsm.py`; approved configs unchanged |

Unchanged on purpose: `CMD_TIMEOUT_MS 300` (LINK_LOST), `LUNA_TIMEOUT_MS 300`, `LOCAL_STOP_CM 50`, `MAX_PWM 200`, the drive
lease logic for DRIVE, the status packet format (`S`, 19 fields), the pin map (so no new WIRING version is needed).

## 2. Design
**Brake level.** ST L298 datasheet, "Bidirectional DC motor control" table: Ven = H with C = D gives a fast motor stop, and
Ven = L gives a free-running (coast) stop. The firmware uses **EN high (`BRAKE_PWM` 255) with IN1 = IN2 = LOW** (both
low-side switches on). LOW-LOW is chosen so the safe boot state (EN low, IN low) and the brake differ only in EN.

**When.**
| State | Output |
|---|---|
| Power-up until the end of `setup()` (includes the Wi-Fi wait up to 10 s) | MOTOR_OFF: EN LOW as plain GPIO first, then PWM duty 0; IN LOW |
| After `setup()`, any stop reason: CMD_STOP, LINK_LOST, LUNA_STALE, LOCAL_RANGE, BOOT (no command yet) | MOTOR_BRAKE |
| No reason, DRIVE | open-loop PWM as before (DRIVE 0,0 = coast, as before; not a stop reason) |
| No reason, SPEED | PI output (target 0 on a side = coast on that side) |

**Stop priority over the PI.** Each loop pass runs `hub_decide` -> `hub_speed_tick` -> `applyMotors`. If the decision is
not RUN in speed mode, `hub_speed_tick` resets both integrators and clears the held PWM in the same pass, so the brake is
never replaced by a PI command and the next start begins from zero.

**PI.** `speed_pi.h` gains from `matlab/control_v1/results/p4_pi_design.json`: Kp 0.06976, Ki 6.976, Ts 20 ms,
conditional-integration anti-windup, duty limits 0 .. 200/255 (MAX_PWM). One PI per side on |speed| (the LM393 gives no
direction; the sign comes from the target; a sign change resets that side). Speed from the encoder edge period
(`edge_speed_get`, 2*pi*0.0325/20 = 10.2 mm per edge, 200 ms timeout -> 0). The pair of edge times is copied with
interrupts off.

**Command (backward compatible).** New line `C,<seq>,<laptop_ms>,SPEED,<left_mps>,<right_mps>`, |v| <= 1.0 m/s (PDS R10),
NaN or out-of-range packets ignored (so they also do not refresh the 300 ms link timer). `C,...,STOP|DRIVE,<pwm>,<pwm>`
parse exactly as before. LOCAL_RANGE in SPEED mode uses the sign of the targets (reversing away stays allowed, as before).

## 3. Braking current check (CALCULATED, assumed motors)
Motor data: Adafruit 3777 TT motor, 250 rpm no-load and 160 mA at 6 V, 1.5 A stall at 6 V (`matlab/control_v1/params.m`);
k_m = (6 - 0.16 x 4) / 26.18 = 0.2047 V.s/rad at the output shaft; R_m = 6 V / 1.5 A = 4.0 ohm (3 V point gives 2.7 ohm,
used as the worst case); wheel radius 0.0325 m (ASSUMED); two motors in parallel per L298N channel (ASSUMED wiring).
At the brake start the current is I = E / (R_m/2 + R_sw), E = k_m * v / r_w.

| Speed | E per motor | Channel current, R_m 4.0 ohm (R_sw 0.5 / 0) | Worst case R_m 2.7 ohm (R_sw 0.5 / 0) |
|---|---|---|---|
| 0.45 m/s (v_safe) | 2.835 V | 1.13 / 1.42 A | 1.53 / 2.10 A |
| 0.50 m/s (prompt) | 3.150 V | **1.26 / 1.57 A** | 1.70 / 2.33 A |
| 0.552 m/s (max reachable at MAX_PWM 200) | 3.477 V | 1.39 / 1.74 A | 1.88 / 2.58 A |

L298 limits (ST L298 datasheet, absolute maximum ratings): output current per bridge 2 A DC, 2.5 A repetitive peak
(80 % on / 20 % off, t_on 10 ms), 3 A non-repetitive (100 us). R_sw 0.5 ohm is ASSUMED (`params.m`).

**Result:** with the nominal motor model the brake current stays **inside 2 A DC at every reachable speed** (max 1.74 A),
so a full brake (`BRAKE_PWM 255`) is used. Only the worst-case resistance with zero switch resistance exceeds 2 A
(2.10-2.58 A, falling as the car slows). The current is highest only at the first instant and drops with speed.
**Backup path (ready, needs no new approval to set, only a re-compile):** if system ID step 1 (`review/stage64/SYSID_PROCEDURE.md`,
stall current) gives R_m below 3.48 ohm per motor (= 2 x 3.477 V / 2 A), then either (a) set `BRAKE_PWM` < 255 - its effect
on the peak depends on the motor inductance, which is ASSUMED (2 mH), so measure; or (b) add a short coast before the
brake (the coast lowers E first; coast decel only from friction). The braking distance gain was simulated in the control lane:
0.041 m coast vs 0.020 m short brake at 0.5 m/s (`review/stage64/MORNING_CONTROL.md`).

## 4. Test outputs (exact output in `review/stage67/test_outputs_2026-11-28.txt`)
| Test | Result |
|---|---|
| `hardware.tests.test_hub_brake_pi` (new) | Ran 13 tests, OK |
| `hardware.tests.test_hub_link` | Ran 10 tests, OK |
| `hardware.tests.test_fault_injection` | Ran 8 tests, OK |
| `hardware.tests.test_command_lease` | Ran 5 tests, OK |
| `tests.test_control_panel` | Ran 10 tests, OK |
| `matlab/control_v1/host_test/test_speed_pi_port.py` (after the speed_pi.h edit) | PASS |
| `hardware/firmware/tests/test_hub_logic.cpp`, xtensa-esp32-elf-g++ 14.2.0 -std=c++17 -Wall -Wextra -Werror -O2 -c | compiles, exit 0; **NOT executed** (no host C/C++ compiler) |

Simulation numbers (hub_sim over localhost UDP, `simulation, not a physical pass`): SPEED 0.45 m/s target -> simulated
wheel 0.450 m/s, PWM 129 after 1.5 s; `set_stop` -> sim brake 47.0 ms; unrefreshed SPEED (lease 0.3 s) -> brake 328.0 ms;
heartbeat stopped -> brake 297.0 ms with LINK_LOST. These are laptop timings of a Python simulator, not hub timings.

## 5. ESP32 compile (`review/stage67/compile_esp32_2026-11-28.txt`)
arduino-cli bundled with Arduino IDE, core esp32:esp32 3.3.12, FQBN esp32:esp32:esp32, `--warnings all`.
- TEST_MODE 0: exit 0; 946,063 bytes flash (72 %), 51,244 bytes RAM (15 %). Fresh build warnings: only the existing
  `#warning secrets.h not found` (placeholder Wi-Fi). Three `-Wvolatile` warnings and one unused-function warning from the
  first build were fixed (two of them, `encCount[i]++`, were already in the original file).
- TEST_MODE 6 (bench motor path): exit 0; warnings are unused functions/variables of the normal hub in bench mode
  (existing pattern; new among them: `wheelSpeeds`, `lastPiMs`).
- **Limit:** the Adafruit GFX / SSD1306 libraries are not installed, so the sketch was compiled against compile-check
  STUB headers for the display only (`scratchpad/stub_libs`, not in the project). This proves our code compiles against the
  real ESP32 core; it is not a flashable build. Backup: install both libraries in the Arduino IDE Library Manager
  (download, needs Ahmed's OK) and recompile.

## 6. Still unverified on hardware
1. Brake actually stops faster than coast on the real L298N module and motors (SYSID / A5 bench test, wheels off the ground, approval).
2. Real brake current per channel (needs measured R_m or a current probe); motor inductance; L298N module heating.
3. EN pins at power-up before `setup()` runs: ESP32 GPIO25/14 are inputs at reset - the 10 k pull-downs on ENA/ENB on the
   vehicle side (WIRING_v3 section 3) are what keeps the motors off; check they exist on each car.
4. With the enable loop open (pod unplugged) or the driver supply cut, the motors can only coast - the brake needs the
   driver powered.
5. Encoder: slot count, wheel radius, edge noise / debouncing of the LM393 output, and a measured speed at low speed (one edge
   per 10.2 mm: at 0.1 m/s about 10 edges/s, the estimate updates slowly).
6. PI gains are for the ASSUMED plant; re-tune after system ID. Wi-Fi jitter and real loop timing are not modelled.
7. Host C++ run of `test_hub_logic.cpp` (backup: add the Visual Studio 2026 "Desktop development with C++" workload, or MinGW-w64,
   with Ahmed's OK; then `cl /std:c++17 /EHsc /I..\esp32_devkit_hub test_hub_logic.cpp`).
