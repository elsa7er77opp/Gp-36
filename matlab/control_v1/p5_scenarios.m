% P5 - supervisory scenarios: obstacle ahead, FSM thresholds 2.0 / 0.5 m, latency, braking modes (SIMULATED).
%   (a) Stateflow model gp36_supervisor.slx (built programmatically) for representative runs, cross-checked with the
%       MATLAB engine gp36_sim; (b) bisection sweeps with gp36_sim for the max v_warn and v_safe per mode and latency;
%   (c) link loss -> hub STOP (300 ms) -> time to zero speed; (d) hub local reflex (firmware LOCAL_STOP_CM 50 -> coast).
here = fileparts(mfilename('fullpath')); cd(here);
P = params('small');
g = jsondecode(fileread(fullfile('results', 'p4_pi_design.json')));
Kp = g.Kp; Ki = g.Ki;
modes = {'coast', 'short', 'reverse'}; lat = [0.1 0.2 0.3 0.5 0.75 1.0];
v_reach = 0.552;                                     % P3 steady speed at MAX_PWM, 7.4 V
base = struct('ctrl', 'pi', 'Kp', Kp, 'Ki', Ki, 'est', 'period', 'dt', 5e-4);
res = struct();
% ---- (b1) max v_warn: car already in WARNING, steady at v_warn, obstacle 0.5 + v*0.8 m ahead
vw = zeros(numel(modes), numel(lat));
for a = 1:numel(modes)
    for b = 1:numel(lat)
        ok = @(v) run_ok(P, base, struct('v0', v, 'v_safe', v, 'v_warn', v, 'D_obs', 0.5 + 0.8 * v + 0.05, ...
            'brake', modes{a}, 't_lat', lat(b), 'T_end', 6));
        vw(a, b) = bisect(ok, 0.02, v_reach);
    end
end
% ---- (b2) max v_safe with v_warn = min(its max, v_safe): start 1 s before the 2.0 m threshold
vs = zeros(numel(modes), numel(lat));
for a = 1:numel(modes)
    for b = 1:numel(lat)
        ok = @(v) run_ok(P, base, struct('v0', v, 'v_safe', v, 'v_warn', min(vw(a, b), v), 'D_obs', 2.0 + v * 1.0 + 0.05, ...
            'brake', modes{a}, 't_lat', lat(b), 'T_end', 10));
        vs(a, b) = bisect(ok, 0.02, v_reach);
    end
end
res.lat = lat; res.modes = modes; res.v_reach = v_reach;
res.max_v_warn = vw; res.max_v_safe = vs;
% check the solver step on one case
c1 = gp36_sim(P, merge(base, struct('v0', 0.4, 'v_safe', 0.4, 'v_warn', 0.2, 'D_obs', 2.5, 'brake', 'short', 't_lat', 0.3, 'T_end', 10)));
c2 = gp36_sim(P, merge(base, struct('v0', 0.4, 'v_safe', 0.4, 'v_warn', 0.2, 'D_obs', 2.5, 'brake', 'short', 't_lat', 0.3, 'T_end', 10, 'dt', 2e-4)));
res.dt_check_gap_mm = 1000 * [c1.gap, c2.gap];
% ---- (a) Stateflow model, representative case, vs engine (open-loop speed feedforward in both)
[res.stateflow, sl_t, sl_v, sl_st] = run_stateflow(P, 0.40, 0.20, 2.6, 0.3);
e = gp36_sim(P, struct('fsm', true, 'ctrl', 'open', 'v0', 0.40, 'v_safe', 0.40, 'v_warn', 0.20, 'D_obs', 2.6, 'brake', 'short', ...
    't_lat', 0.3, 'T_end', 12, 'dt', 2e-4));
res.stateflow.engine_gap_m = e.gap; res.stateflow.diff_mm = 1000 * (res.stateflow.gap_m - e.gap);
% ---- (c) link loss at 1.0 s while driving at v (hub stops 300 ms after the last command)
for v = [0.3 0.5]
    for hm = {'coast', 'short'}
        o = gp36_sim(P, merge(base, struct('fsm', false, 'vref', @(t) v, 'v0', v, 'link_loss_t', 1.0, 'hub_stop_mode', hm{1}, ...
            'T_end', 4, 'stop_at_obstacle', false)));
        k1 = find(o.t >= 1.0, 1);
        res.link_loss.(sprintf('v%02d_%s', round(100 * v), hm{1})) = struct('t_loss_to_zero_s', o.t_zero - 1.0, ...
            'hub_stop_after_s', o.t_stop_cmd - 1.0, 'distance_after_loss_m', o.s_final - o.s(k1));
    end
end
% ---- (d) hub local reflex (coast) with a slow laptop (t_lat 1.0 s), v = 0.5
o = gp36_sim(P, merge(base, struct('v0', 0.5, 'v_safe', 0.5, 'v_warn', 0.5, 'D_obs', 2.6, 'brake', 'short', 't_lat', 1.0, ...
    'local_reflex', true, 'T_end', 10)));
res.local_reflex = struct('gap_m', o.gap, 'hit', o.hit, 'note', 'firmware LOCAL_STOP_CM 50 sets motors 0 = coast (IN1=IN2=LOW, PWM 0)');
o2 = gp36_sim(P, merge(base, struct('v0', 0.5, 'v_safe', 0.5, 'v_warn', 0.5, 'D_obs', 2.6, 'brake', 'short', 't_lat', 1.0, 'T_end', 10)));
res.no_local_reflex_same_case = struct('gap_m', o2.gap, 'hit', o2.hit);
save(fullfile('results', 'p5_results.mat'), 'res');
fid = fopen(fullfile('results', 'p5_scenarios.json'), 'w'); fprintf(fid, '%s', jsonencode(res, 'PrettyPrint', true)); fclose(fid);
disp(jsonencode(res, 'PrettyPrint', true));
% ---- figures
fig = figure('Visible', 'off', 'Position', [100 100 950 560]); hold on; grid on
for a = 1:numel(modes)
    plot(lat, vw(a, :), '-o', 'LineWidth', 1.6, 'DisplayName', ['max v\_warn, ' modes{a}]);
    plot(lat, vs(a, :), '--s', 'LineWidth', 1.2, 'DisplayName', ['max v\_safe, ' modes{a}]);
end
yline(v_reach, 'r:', 'reachable at MAX\_PWM 200 (0.552 m/s)', 'HandleVisibility', 'off');
xline(P.t_A2, 'k--', 'A2 0.3 s', 'HandleVisibility', 'off');
xlabel('total latency frame -> hub (s)'); ylabel('speed (m/s)'); ylim([0 0.65]);
title({'Max v\_warn / v\_safe that stop >= 0.10 m before the obstacle (SIMULATED, PI + FSM 2.0/0.5 m)', 'small car, ASSUMED TT-class motors'});
legend('Location', 'southwest');
savefig(fig, fullfile('figs', 'p5_max_speeds.fig')); exportgraphics(fig, fullfile('figs', 'p5_max_speeds.png'), 'Resolution', 150); close(fig);
fig = figure('Visible', 'off', 'Position', [100 100 950 650]);
tiledlayout(3, 1, 'TileSpacing', 'compact');
nexttile; plot(e.t, e.v, 'LineWidth', 1.4); hold on; plot(sl_t, sl_v, '--', 'LineWidth', 1.2); grid on; ylabel('speed (m/s)');
legend('MATLAB engine', 'Stateflow model'); title('Obstacle at 2.6 m, v\_safe 0.40, v\_warn 0.20, t_{lat} 0.3 s, short brake (SIMULATED)');
nexttile; plot(e.t, 2.6 - e.s, 'LineWidth', 1.4); grid on; ylabel('distance to obstacle (m)'); yline([2.0 0.5 0.1], ':');
nexttile; stairs(e.t, e.state, 'LineWidth', 1.4); hold on; stairs(sl_t, sl_st, '--'); grid on; ylabel('applied state'); yticks([0 1 2]); yticklabels({'SAFE', 'WARN', 'STOP'}); xlabel('time (s)');
savefig(fig, fullfile('figs', 'p5_scenario_time.fig')); exportgraphics(fig, fullfile('figs', 'p5_scenario_time.png'), 'Resolution', 150); close(fig);

function s = merge(a, b)
s = a; f = fieldnames(b);
for k = 1:numel(f), s.(f{k}) = b.(f{k}); end
end

function y = run_ok(P, base, sc)
o = gp36_sim(P, merge(base, sc));
y = ~o.hit && o.gap >= P.margin;
end

function v = bisect(ok, lo, hi)
if ~ok(lo), v = 0; return, end
if ok(hi), v = hi; return, end
for k = 1:9
    m = (lo + hi) / 2;
    if ok(m), lo = m; else, hi = m; end
end
v = lo;
end

function [r, t, v, st] = run_stateflow(P, v_safe, v_warn, D, t_lat)
mdl = 'gp36_supervisor';
if bdIsLoaded(mdl), close_system(mdl, 0); end
new_system(mdl); open_system(mdl, 'loadonly');
set_param(mdl, 'Solver', 'ode4', 'FixedStep', '2e-4', 'StopTime', '12');
rt = sfroot;
add_block('sflib/Chart', [mdl '/fsm'], 'Position', [250 80 350 160]);
ch = rt.find('-isa', 'Stateflow.Chart', 'Path', [mdl '/fsm']);
ch.ActionLanguage = 'MATLAB'; ch.ChartUpdate = 'DISCRETE'; ch.SampleTime = '0.05';
di = Stateflow.Data(ch); di.Name = 'r'; di.Scope = 'Input';
do = Stateflow.Data(ch); do.Name = 'st'; do.Scope = 'Output';
s0 = Stateflow.State(ch); s0.Position = [40 40 120 60]; s0.LabelString = sprintf('SAFE\nentry: st = 0;');
s1 = Stateflow.State(ch); s1.Position = [220 40 120 60]; s1.LabelString = sprintf('WARNING\nentry: st = 1;');
s2 = Stateflow.State(ch); s2.Position = [400 40 120 60]; s2.LabelString = sprintf('STOP\nentry: st = 2;');
t0 = Stateflow.Transition(ch); t0.Destination = s0; t0.DestinationOClock = 9; t0.SourceEndpoint = [20 70]; t0.MidPoint = [30 70];
tr = {s0, s1, sprintf('[r < %g]', P.range_warn); s1, s2, sprintf('[r < %g]', P.range_stop); s0, s2, sprintf('[r < %g]', P.range_stop); ...
      s1, s0, sprintf('[r >= %g]', P.range_warn)};
for k = 1:size(tr, 1)
    t = Stateflow.Transition(ch); t.Source = tr{k, 1}; t.Destination = tr{k, 2}; t.LabelString = tr{k, 3};
    if k == 3, t.ExecutionOrder = 1; end
end
add_block('simulink/User-Defined Functions/Fcn', [mdl '/range'], 'Position', [100 100 180 130], 'Expr', sprintf('%g - u(1)', D));
add_block('simulink/Continuous/Transport Delay', [mdl '/latency'], 'Position', [400 100 460 130], 'DelayTime', num2str(t_lat), 'InitialOutput', '0');
add_block('simulink/User-Defined Functions/MATLAB Function', [mdl '/hub'], 'Position', [500 90 600 170]);
hub = rt.find('-isa', 'Stateflow.EMChart', 'Path', [mdl '/hub']);
hub.Script = sprintf(['function [duty, mode] = hub(st, Vb, q)\n%%#codegen\n' ...
    '%% q = [v_safe v_warn n k Tf R rw Crr m g Vdrop] ; feed-forward speed command, short brake on STOP\n' ...
    'vref = q(1); if st > 0.5, vref = q(2); end\n' ...
    'Ff = q(3)*q(5)/q(7) + q(8)*q(9)*q(10); i = Ff*q(7)/(q(3)*q(4)); Vm = q(6)*i + q(4)*vref/q(7);\n' ...
    'duty = Vm/max(Vb - q(11), 0.1); mode = 0;\n' ...
    'if st > 1.5, duty = 0; mode = 2; end\n']);
qd = hub.find('-isa', 'Stateflow.Data', 'Name', 'q'); qd.Scope = 'Parameter';
add_block('simulink/Sources/Constant', [mdl '/Vbat'], 'Position', [400 160 440 190], 'Value', num2str(P.V_nom));
add_block('simulink/User-Defined Functions/MATLAB Function', [mdl '/plant'], 'Position', [660 90 780 210]);
pl = rt.find('-isa', 'Stateflow.EMChart', 'Path', [mdl '/plant']);
pl.Script = sprintf('function dx = plant(x, duty, mode, Vbat, p)\n%%#codegen\ndx = gp36_deriv(x, duty, mode, Vbat, 0, p);\n');
pd = pl.find('-isa', 'Stateflow.Data', 'Name', 'p'); pd.Scope = 'Parameter';
add_block('simulink/Continuous/Integrator', [mdl '/x'], 'Position', [820 130 860 170], 'InitialCondition', 'x0');
add_block('simulink/Signal Routing/Demux', [mdl '/dmx'], 'Position', [900 120 905 180], 'Outputs', '3');
add_block('simulink/Sinks/To Workspace', [mdl '/lx'], 'Position', [960 60 1010 90], 'VariableName', 'xl', 'SaveFormat', 'StructureWithTime');
add_block('simulink/Sinks/To Workspace', [mdl '/lst'], 'Position', [460 30 510 60], 'VariableName', 'stl', 'SaveFormat', 'StructureWithTime');
add_block('simulink/Sinks/Terminator', [mdl '/t1'], 'Position', [940 120 950 130]); add_block('simulink/Sinks/Terminator', [mdl '/t2'], 'Position', [940 140 950 150]);
add_line(mdl, 'range/1', 'fsm/1'); add_line(mdl, 'fsm/1', 'latency/1'); add_line(mdl, 'latency/1', 'hub/1'); add_line(mdl, 'Vbat/1', 'hub/2');
add_line(mdl, 'hub/1', 'plant/2'); add_line(mdl, 'hub/2', 'plant/3'); add_line(mdl, 'Vbat/1', 'plant/4');
add_line(mdl, 'plant/1', 'x/1'); add_line(mdl, 'x/1', 'plant/1', 'autorouting', 'on'); add_line(mdl, 'x/1', 'dmx/1'); add_line(mdl, 'x/1', 'lx/1');
add_line(mdl, 'dmx/3', 'range/1', 'autorouting', 'on'); add_line(mdl, 'dmx/1', 't1/1'); add_line(mdl, 'dmx/2', 't2/1'); add_line(mdl, 'latency/1', 'lst/1');
save_system(mdl);
q = [v_safe, v_warn, P.n_motors, P.k_m, P.T_f, P.R_m, P.r_w, P.Crr, P.m, P.g, P.Vdrop_1A]; %#ok<NASGU>
p = gp36_pvec(P); %#ok<NASGU>
Ff = P.n_motors * P.T_f / P.r_w + P.Crr * P.m * P.g; x0 = [Ff * P.r_w / (P.n_motors * P.k_m); v_safe; 0]; %#ok<NASGU>
so = sim(mdl, 'SrcWorkspace', 'current');
XS = so.get('xl'); X = XS.signals.values; if ndims(X) == 3, X = squeeze(X)'; end
S = so.get('stl'); sv = S.signals.values(:);
t = XS.time; v = X(:, 2); st = interp1(S.time, sv, t, 'previous', 'extrap');
r = struct('gap_m', D - X(end, 3), 'final_speed', X(end, 2), 'model', [mdl '.slx'], 'case', sprintf('v_safe %.2f v_warn %.2f D %.1f t_lat %.1f short brake, feed-forward speed', v_safe, v_warn, D, t_lat));
close_system(mdl, 0);
end
