% P3 - build the Simulink plant model programmatically (gp36_plant.slx) and validate it (SIMULATED).
%   Plant = battery -> L298N average model -> DC gear motors -> wheels -> vehicle mass (MATLAB Function block calling
%   gp36_deriv.m) + 3 integrators [i v s] + encoder quantisation. First-principles Simulink, not Simscape blocks:
%   the same equations are shared with the fast MATLAB engine (gp36_sim) so both can be cross-checked; Simscape
%   Electrical is installed but was not used for this plant (reason in CONTROL_MODEL_REPORT.md).
%   Validation: (1) steady speed vs analytic, (2) stopping distance vs P2 brake_model, (3) Simulink vs gp36_sim,
%   (4) energy checks (steady power balance, coast kinetic energy = friction work).
here = fileparts(mfilename('fullpath')); cd(here);
P = params('small'); p = gp36_pvec(P); %#ok<NASGU>
mdl = 'gp36_plant';
if bdIsLoaded(mdl), close_system(mdl, 0); end
new_system(mdl); open_system(mdl, 'loadonly');
set_param(mdl, 'Solver', 'ode4', 'FixedStep', '1e-4', 'StopTime', '3');
add_block('simulink/User-Defined Functions/MATLAB Function', [mdl '/plant'], 'Position', [300 100 420 220]);
rt = sfroot; ch = rt.find('-isa', 'Stateflow.EMChart', 'Path', [mdl '/plant']);
ch.Script = sprintf(['function dx = plant(x, duty, mode, Vbat, grade, p)\n' ...
    '%%#codegen\n' ...
    'dx = gp36_deriv(x, duty, mode, Vbat, grade, p);\n']);
pd = ch.find('-isa', 'Stateflow.Data', 'Name', 'p'); pd.Scope = 'Parameter';
add_block('simulink/Continuous/Integrator', [mdl '/x'], 'Position', [480 140 520 180], 'InitialCondition', 'x0');
add_block('simulink/Sources/Step', [mdl '/duty'], 'Position', [80 60 120 90], 'Time', 't_sw', 'Before', 'duty0', 'After', 'duty1');
add_block('simulink/Sources/Step', [mdl '/mode'], 'Position', [80 110 120 140], 'Time', 't_sw', 'Before', '0', 'After', 'mode1');
add_block('simulink/Sources/Constant', [mdl '/Vbat'], 'Position', [80 160 120 190], 'Value', 'Vb');
add_block('simulink/Sources/Constant', [mdl '/grade'], 'Position', [80 210 120 240], 'Value', '0');
add_block('simulink/Sinks/To Workspace', [mdl '/log_x'], 'Position', [600 140 660 170], 'VariableName', 'xlog', 'SaveFormat', 'StructureWithTime');
add_block('simulink/Signal Routing/Demux', [mdl '/dmx'], 'Position', [560 230 565 290], 'Outputs', '3');
add_block('simulink/User-Defined Functions/Fcn', [mdl '/encoder'], 'Position', [620 280 700 310], 'Expr', 'floor(u/(2*pi*rw/Nsl))');
add_block('simulink/Sinks/To Workspace', [mdl '/log_cnt'], 'Position', [740 280 800 310], 'VariableName', 'cnt', 'SaveFormat', 'Array');
add_line(mdl, 'duty/1', 'plant/2'); add_line(mdl, 'mode/1', 'plant/3'); add_line(mdl, 'Vbat/1', 'plant/4'); add_line(mdl, 'grade/1', 'plant/5');
add_line(mdl, 'plant/1', 'x/1'); add_line(mdl, 'x/1', 'plant/1', 'autorouting', 'on'); add_line(mdl, 'x/1', 'log_x/1');
add_line(mdl, 'x/1', 'dmx/1'); add_line(mdl, 'dmx/3', 'encoder/1');
add_block('simulink/Sinks/Terminator', [mdl '/t1'], 'Position', [600 220 610 230]); add_block('simulink/Sinks/Terminator', [mdl '/t2'], 'Position', [600 250 610 260]);
add_line(mdl, 'dmx/1', 't1/1'); add_line(mdl, 'dmx/2', 't2/1'); add_line(mdl, 'encoder/1', 'log_cnt/1');
save_system(mdl);
rw = P.r_w; Nsl = P.N_slots; Vb = P.V_nom; %#ok<NASGU>
res = struct();
% ---- (1) steady speed at full duty from rest
x0 = [0; 0; 0]; duty0 = P.d_max; duty1 = P.d_max; mode1 = 0; t_sw = 10; %#ok<NASGU>
so = sim(mdl, 'StopTime', '3', 'SrcWorkspace', 'current');
XS = so.get('xlog'); X = XS.signals.values; if ndims(X) == 3, X = squeeze(X)'; end; v_sl = X(end, 2); i_sl = X(end, 1);
Ff = P.n_motors * P.T_f / P.r_w + P.Crr * P.m * P.g;
i_an = Ff * P.r_w / (P.n_motors * P.k_m);
Vm = P.d_max * (P.V_nom - P.R_batt * P.n_motors * i_an * P.d_max - P.Vdrop_1A);
v_an = (Vm - P.R_m * i_an) * P.r_w / P.k_m;
eng = gp36_sim(P, struct('fsm', false, 'ctrl', 'open', 'vref', @(t) 10, 'T_end', 3, 'stop_at_obstacle', false));
res.steady = struct('v_simulink', v_sl, 'v_analytic', v_an, 'v_engine', eng.v(end), 'i_simulink', i_sl, 'i_analytic', i_an, ...
    'rel_err_sl_vs_an', abs(v_sl - v_an) / v_an, 'rel_err_eng_vs_an', abs(eng.v(end) - v_an) / v_an);
% power balance at steady state (per vehicle): electrical in = copper loss + friction power
Pin = P.n_motors * Vm * i_sl; Pcu = P.n_motors * P.R_m * i_sl^2; Pfr = Ff * v_sl;
res.steady.power_in_W = Pin; res.steady.power_cu_plus_fric_W = Pcu + Pfr; res.steady.power_rel_err = abs(Pin - Pcu - Pfr) / Pin;
% ---- (2) stopping from 0.5 m/s (steady), brake applied at t = 0.5 s
v0 = 0.5;
modes = {'coast', 1; 'short', 2};
for k = 1:2
    i0 = i_an; x0 = [i0; v0; 0]; %#ok<NASGU>
    Vm0 = P.R_m * i0 + P.k_m * v0 / P.r_w; duty0 = Vm0 / (P.V_nom - P.Vdrop_1A); duty1 = 0; mode1 = modes{k, 2}; t_sw = 0.5; %#ok<NASGU>
    so = sim(mdl, 'StopTime', '2', 'SrcWorkspace', 'current');
    XS = so.get('xlog'); X = XS.signals.values; if ndims(X) == 3, X = squeeze(X)'; end; tt = XS.time;
    s_sw = interp1(tt, X(:, 3), t_sw);
    d_sl = X(end, 3) - s_sw; v_sw = interp1(tt, X(:, 2), t_sw);
    d_an = brake_model(P, v_sw, modes{k, 1});                  % analytic from the actual speed at the switch
    e2 = gp36_sim(P, struct('v0', v0, 'fsm', false, 'ctrl', 'open', 'vref', @(t) v0, 'link_loss_t', t_sw - P.cmd_timeout, ...
        'hub_stop_mode', modes{k, 1}, 'T_end', 2, 'stop_at_obstacle', false));
    k_sw = find(e2.t >= t_sw, 1);
    d_eng = e2.s_final - e2.s(k_sw);
    res.(['stop_' modes{k, 1}]) = struct('v_at_switch', v_sw, 'd_simulink', d_sl, 'd_analytic', d_an, 'd_engine', d_eng, ...
        'diff_sl_an_mm', 1000 * (d_sl - d_an), 'diff_eng_an_mm', 1000 * (d_eng - d_an));
    if k == 1   % coast energy check: 1/2 m_eq v0^2 = F_f * d
        meq = P.m * (1 + P.J_wheel_eq);
        res.energy_coast = struct('KE_J', 0.5 * meq * v_sw^2, 'friction_work_J', Ff * d_sl, 'rel_err', abs(0.5 * meq * v_sw^2 - Ff * d_sl) / (0.5 * meq * v_sw^2));
    end
end
% encoder quantisation: counts at the end of the last run vs distance / (2 pi r / N)
C = so.get('cnt'); res.encoder = struct('last_count', C(end), 'expected', floor(X(end, 3) / (2 * pi * P.r_w / P.N_slots)), 'mm_per_count', 1000 * 2 * pi * P.r_w / P.N_slots);
res.tolerance_rule = 'PASS if steady speed within 2 % and stopping distance within 5 mm of the analytic model';
res.pass = res.steady.rel_err_sl_vs_an < 0.02 && abs(res.stop_coast.diff_sl_an_mm) < 5 && abs(res.stop_short.diff_sl_an_mm) < 5;
save(fullfile('results', 'p3_validation.mat'), 'res');
fid = fopen(fullfile('results', 'p3_validation.json'), 'w'); fprintf(fid, '%s', jsonencode(res, 'PrettyPrint', true)); fclose(fid);
disp(jsonencode(res, 'PrettyPrint', true));
close_system(mdl, 0);
