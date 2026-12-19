% gp36_v2_open - open the v2 block models ready to run in the meeting (SIMULATED).
%   Puts the parameters in the base workspace (same values as v1, params('small')), then opens both models.
%   Press Run in gp36_supervisor_v2 and double-click Scope: speed v, range to the obstacle, FSM state.
here = fileparts(mfilename('fullpath')); cd(here); addpath(fullfile(here, '..', 'control_v1'));
P = params('small'); Vb = P.V_nom;
v_safe = 0.40; v_warn = 0.20; D_obs = 2.6; t_lat = 0.3;          % case of p5_scenarios (obstacle at 2.6 m, 0.3 s latency)
Ff = P.n_motors * P.T_f / P.r_w + P.Crr * P.m * P.g;
x0 = [Ff * P.r_w / (P.n_motors * P.k_m); v_safe; 0];               % start at steady speed v_safe
duty0 = P.d_max; duty1 = P.d_max; mode1 = 0; t_sw = 10;            % plant model: full duty from t = 0
open_system('gp36_plant_v2'); open_system('gp36_supervisor_v2');
fprintf('Ready. Change v_safe, D_obs or t_lat here and press Run in gp36_supervisor_v2.\n');
