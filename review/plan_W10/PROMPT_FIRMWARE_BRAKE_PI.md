# PROMPT — Claude Code: firmware short brake on STOP + speed_pi integration (NOT flashed)
Read AGENTS.md, PROJECT_STATE.md, last 60 lines of PROJECT_LOG.md, review/stage64/{MORNING_CONTROL.md,CONTROL_MODEL_REPORT.md,CONTROL_PLAN.md}, hardware/firmware/esp32_devkit_hub/{config.h,hub_logic.h,esp32_devkit_hub.ino,speed_pi.h}, hardware/wiring/WIRING_v3_2026-11-26.md, hardware/tests/*. Skills: ahmed-core-rules, usage-saver, systematic-debugging, verification-before-completion.

## Owner approval (Ahmed, chat 2026-11-27 22:23 "كلو تمام موافق")
APPROVED: (1) v_safe 0.45 m/s / v_warn 0.25 m/s as PROVISIONAL L2 values for the small car (re-check after system ID); (2) firmware source change: STOP = active short brake instead of coast, and integrate speed_pi.h (closed-loop wheel speed) into the hub firmware; compile for ESP32; host/unit tests. Firmware files may be edited for this purpose; keep a copy of each original file as <name>.before_2026-11-27 first.
NOT APPROVED: flashing, serial ports, powering hardware, changing laptop FSM thresholds/configs (put v_safe/v_warn only in a NEW candidate config file), deleting files.

## Requirements
- Short brake: EN high + IN1 = IN2 (state which level, per L298N datasheet) for every stop reason (CMD_STOP, LINK_LOST, LOCAL_RANGE, any other). Boot / reset / before init: safe state (EN low) until init is done, then brake. Check with a calculation that the braking current at 0.5 m/s with the assumed motor parameters stays within the L298N limit (datasheet value + source); if not, add a limited brake (PWM brake or brake after a short coast) and justify it.
- Stop has priority over the PI loop: on any stop reason the PI integrator is reset and the output is brake, never a PI command.
- PI: use speed_pi.h gains (Kp 0.0698, Ki 6.976, Ts 20 ms, anti-windup, PWM limit MAX_PWM 200), wheel speed from encoder edge period as designed; command from laptop = target speed in m/s (extend the command format only in a backward-compatible way; update hub_link.py ONLY if needed, additive, with tests).
- Keep LINK_LOST 300 ms and drive lease behaviour unchanged.
- Tests: extend hub logic unit tests (host) for brake state per stop reason, reset of the integrator, boot state, link loss -> brake; run hub_sim / existing tests (test_hub_link, test_fault_injection, test_command_lease, test_control_panel) and report exact output. ESP32 compile with the same toolchain as before; report warnings.
- Update WIRING_v3 doc notes only by a NEW version file if pin usage changes.
Deliver review/stage67/FIRMWARE_BRAKE_PI.md (diff summary, calculations with sources, test outputs, what is still unverified on hardware). Append PROJECT_LOG / PROJECT_STATE. Final reply to Ahmed in short Egyptian Arabic. Label: implemented + tested in simulation/host only; NOT verified on hardware.
