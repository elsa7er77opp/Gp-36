% P6 - sensitivity (tornado) of the stopping distance and of the reachable speed (CALCULATED from the P2/P3 models).
%   Metric A: total stopping distance at v = 0.40 m/s, t_lat = 0.3 s, short brake (v*t_lat + brake_model)
%   Metric B: same with coast (current firmware STOP = PWM 0, IN1 = IN2 = LOW)
%   Metric C: steady speed reachable at MAX_PWM 200/255 on level ground (analytic steady state, as P3)
here = fileparts(mfilename('fullpath')); cd(here);
P0 = params('small');
names = {'m_car (kg)', 'Crr', 'mu', 'R_m (ohm)', 'k_m (x)', 'T_f (x)', 't_lat (s)', 'R_sw (ohm)', 'V_bat (V)'};
lo  = {0.6, 0.02, 0.40, 2.73, 0.8, 0.5, 0.10, 0.2, 6.6};
hi  = {1.6, 0.10, 0.85, 4.00, 1.2, 1.5, 0.50, 1.0, 8.4};
src = {'ASSUMED range', 'CasterHQ 0.01-0.08 (+ wider)', 'Eng. ToolBox 0.6-0.85, 0.4 for dusty tile ASSUMED', ...
       'Adafruit 3 V / 6 V stall points', '+-20 % ASSUMED', '+-50 % ASSUMED', 'A2 target region', 'ASSUMED', 'V_low .. V_full'};
v = 0.40; tl = 0.3;
base = [metricA(P0, v, tl), metricB(P0, v, tl), metricC(P0)];
out = zeros(numel(names), 6);
for k = 1:numel(names)
    for h = 1:2
        P = P0; t = tl;
        val = lo{k}; if h == 2, val = hi{k}; end
        switch k
            case 1, P.m_car = val; P.m = val + P.m_pod;
            case 2, P.Crr = val;
            case 3, P.mu = val;
            case 4, P.R_m = val;
            case 5, P.k_m = P0.k_m * val; P.T_f = P0.T_f * val;      % k changes the friction torque estimate too (T_f = k*I0)
            case 6, P.T_f = P0.T_f * val;
            case 7, t = val;
            case 8, P.R_sw = val;
            case 9, P.V_nom = val;
        end
        out(k, (h - 1) * 3 + (1:3)) = [metricA(P, v, t), metricB(P, v, t), metricC(P)];
    end
end
T = table(names', cell2mat(lo)', cell2mat(hi)', out(:, 1), out(:, 4), out(:, 2), out(:, 5), out(:, 3), out(:, 6), src', ...
    'VariableNames', {'parameter', 'low', 'high', 'dStop_short_low', 'dStop_short_high', 'dStop_coast_low', 'dStop_coast_high', ...
    'vReach_low', 'vReach_high', 'range_source'});
writetable(T, fullfile('results', 'p6_sensitivity.csv'));
fprintf('baseline: d_stop short %.4f m, coast %.4f m, v_reach %.4f m/s\n', base);
disp(T(:, 1:9));
labels = {'stop distance, short brake (m)', 'stop distance, coast (m)', 'reachable speed at MAX\_PWM (m/s)'};
fig = figure('Visible', 'off', 'Position', [100 100 1300 520]);
tiledlayout(1, 3, 'TileSpacing', 'compact');
for mtr = 1:3
    nexttile; hold on; grid on
    lowv = out(:, mtr); highv = out(:, 3 + mtr);
    [~, ord] = sort(abs(highv - lowv), 'ascend');
    for j = 1:numel(ord)
        k = ord(j);
        barh(j, lowv(k) - base(mtr), 'BaseValue', 0, 'FaceColor', [0.30 0.50 0.80]);
        barh(j, highv(k) - base(mtr), 'BaseValue', 0, 'FaceColor', [0.85 0.45 0.30]);
    end
    yticks(1:numel(ord)); yticklabels(names(ord)); xline(0, 'k');
    xlabel(sprintf('change from baseline %.3f', base(mtr))); title(labels{mtr});
end
sgtitle('Sensitivity (blue = low value, orange = high value); v = 0.40 m/s, t_{lat} = 0.3 s - CALCULATED');
savefig(fig, fullfile('figs', 'p6_tornado.fig')); exportgraphics(fig, fullfile('figs', 'p6_tornado.png'), 'Resolution', 150); close(fig);
save(fullfile('results', 'p6_results.mat'), 'T', 'base');

function d = metricA(P, v, t)
d = v * t + brake_model(P, v, 'short');
end

function d = metricB(P, v, t)
d = v * t + brake_model(P, v, 'coast');
end

function v = metricC(P)
Ff = P.n_motors * P.T_f / P.r_w + P.Crr * P.m * P.g;
i = Ff * P.r_w / (P.n_motors * P.k_m);
Vm = P.d_max * (P.V_nom - P.R_batt * P.n_motors * i * P.d_max - P.Vdrop_1A);
v = max((Vm - P.R_m * i) * P.r_w / P.k_m, 0);
end
