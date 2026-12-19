# Prompt for Claude Code - GP36 transfer function in MATLAB (2026-12-12)

Read AGENTS.md, PROJECT_STATE.md and the last 40 lines of PROJECT_LOG.md first. New files only; never change matlab/control_v1.

1. Save the attached gp36_transfer_function.m as matlab/control_v2_blocks/gp36_transfer_function.m (new file).
2. Run it in MATLAB R2024b from that folder (needs Control System Toolbox: tf, step, bode, margin, c2d).
3. Copy the full Command Window output into matlab/control_v2_blocks/tf_out/console.txt.
4. Open every PNG in tf_out/ and check it is readable and correct (axes, legend, title). Check the printed numbers
   against these hand values (CALCULATED in Claude chat from params small):
   G_V(s) = 25.198 / (0.0033642 s^2 + 6.7284 s + 158.74); poles -1976.1 and -23.88 rad/s (0.51 ms, 41.9 ms);
   DC gain 0.1587 m/s per V, 0.8889 m/s per unit duty. Report any difference.
5. Append one line to PROJECT_LOG.md with the results and file paths. Stop and report if MATLAB fails twice.
