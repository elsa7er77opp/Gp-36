% run_all - reproduce the whole GP36 control study (all results SIMULATED / CALCULATED, no hardware).
%   matlab -batch "cd('<GP36_AI>/matlab/control_v1'); run_all"      (about 10-15 min on the dev laptop)
%   Outputs: results/*.json|csv|mat|txt, figs/*.png|fig, gp36_plant.slx, gp36_supervisor.slx (rebuilt each run).
%   Host test of the ESP32 port: venv\Scripts\python matlab\control_v1\host_test\test_speed_pi_port.py (after p4).
here = fileparts(mfilename('fullpath')); cd(here);
p2_analytic        % P1 parameter tables + P2 analytic stopping distance + hand check
p3_build_validate  % P3 Simulink plant, validation vs P2, energy checks
p4_pi_design       % P4 discrete PI, margins, nonlinear checks, C-port test vector
p5_scenarios       % P5 Stateflow supervisor + sweeps + link loss + local reflex
p5b_proposal_check % proposed v_safe / v_warn check
p6_sensitivity     % P6 tornado
p8_sysid           % P8 system-ID procedure on simulated data
