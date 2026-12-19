# Prompt for Claude Code on the laptop - screenshots of the INSIDE of the GP36 Simulink blocks (2026-12-11)

Read AGENTS.md, PROJECT_STATE.md and the last 40 lines of PROJECT_LOG.md first. Rules: never delete, move or overwrite
existing files; new files only; append to PROJECT_LOG.md. Do not change anything in matlab/control_v1.

Goal: for the supervisor meeting 15/12/2026 he wants to see what is INSIDE each block of gp36_plant.slx and
gp36_supervisor.slx and what it means. Output folder: MEETING_2026-12-15/blocks/ (new).

1. In MATLAB R2024b (matlab -batch or the open session), from matlab/control_v1 (read only):
   a. Top-level pictures again at 200 dpi: print('-sgp36_plant'), print('-sgp36_supervisor'), sfprint of gp36_supervisor/fsm.
   b. The code inside each MATLAB Function block: read it with sfroot (Stateflow.EMChart .Script) for
      gp36_plant/plant, gp36_supervisor/plant, gp36_supervisor/hub and save as text files; open each one with
      open_system(block) and take a screenshot of the MATLAB Function editor window
      (use hardware/sw_macros/fullscreen_shot.ps1 or a PowerShell screen capture; mouse on the taskbar).
   c. Screenshot of gp36_deriv.m open in the MATLAB editor (whole function visible, zoom so it is readable).
   d. Dialog box of every other block (Step duty, Step mode, Integrator x, Fcn encoder, Fcn range, Transport Delay
      latency): open the block parameters dialog and screenshot it.
2. Optional but recommended: run matlab/control_v2_blocks/build_gp36_v2.m. It rebuilds the SAME equations as
   ordinary Simulink blocks (battery, L298N, motor, vehicle, hub) so the inside of "plant" is a diagram, not code,
   and compares v1 vs v2 (results/v2_validation.json, PASS if max difference < 1e-6). Fix only build errors in
   build_gp36_v2.m (save fixes as build_gp36_v2b.m, keep the original), never change the equations.
   Report the validation numbers exactly.
3. Open every PNG you made and check it is the right window, readable and not cut. Write
   MEETING_2026-12-15/blocks/SCREENS_INDEX.md (file name -> what it shows -> source file). Append one line per result
   to PROJECT_LOG.md. Stop and report if MATLAB fails twice on the same step.
