% P2 - analytic stopping distance vs speed vs latency (CALCULATED, not measured). Writes figs/ and results/p2_*.
here = fileparts(mfilename('fullpath')); cd(here);
if ~exist('figs', 'dir'), mkdir figs; end
if ~exist('results', 'dir'), mkdir results; end
[P, T] = params('small'); writetable(T, fullfile('results', 'params_small.csv'));
[Pb, Tb] = params('big');  writetable(Tb, fullfile('results', 'params_big.csv'));
modes = {'coast', 'short', 'reverse'};
v = 0.05:0.05:1.0; lat = [0.1 0.2 0.3 0.5 0.75 1.0];
R = struct();
for k = 1:numel(modes)
    for j = 1:numel(v)
        [db(j), tb(j), a0(j)] = brake_model(P, v(j), modes{k}); %#ok<SAGROW>
    end
    R.(modes{k}).d_brake = db; R.(modes{k}).t_brake = tb; R.(modes{k}).a0 = a0;
end
% ---- hand check, written out (short brake, v0 = 0.5 m/s, t_lat = 0.3 s)
meq = P.m * (1 + P.J_wheel_eq);
tau = meq * (P.R_m + P.R_sw) * P.r_w^2 / (P.n_motors * P.k_m^2);
adrv = P.n_motors * P.T_f / (P.r_w * meq); arr = P.Crr * P.m * P.g / meq; alim = P.mu * P.m * P.g / meq;
af = adrv + arr;
v1 = max((alim - adrv) * tau, 0); amax = alim + arr;
d1 = (0.5^2 - v1^2) / (2 * amax); t2 = tau * log(1 + v1 / (af * tau)); d2 = tau * (v1 - af * t2);
hc = sprintf(['HAND CHECK (short brake, v0 = 0.5 m/s, t_lat = 0.3 s), all inputs from params(''small''):\n' ...
    '  m_eq = m*(1+J) = %.3f*(1+%.2f) = %.4f kg\n' ...
    '  tau = m_eq*(R_m+R_sw)*r_w^2/(n*k^2) = %.4f*(%.2f+%.2f)*%.4f^2/(%d*%.4f^2) = %.4f s\n' ...
    '  drivetrain friction a_drv = n*T_f/(r_w*m_eq) = %d*%.5f/(%.4f*%.4f) = %.4f m/s^2 (acts through the tyres)\n' ...
    '  rolling resistance a_rr = Crr*m*g/m_eq = %.2f*%.3f*%.2f/%.4f = %.4f m/s^2\n' ...
    '  tyre limit a_lim = mu*m*g/m_eq = %.2f*%.3f*%.2f/%.4f = %.4f m/s^2\n' ...
    '  wheel decel demanded at v0: v0/tau + a_drv = %.3f > a_lim -> phase 1 traction-limited, decel a_lim + a_rr = %.4f\n' ...
    '  phase 1 ends at v1 = (a_lim - a_drv)*tau = (%.4f - %.4f)*%.4f = %.4f m/s\n' ...
    '    d1 = (v0^2 - v1^2)/(2*(a_lim + a_rr)) = (0.25 - %.5f)/%.4f = %.5f m\n' ...
    '  phase 2 (dv/dt = -v/tau - a, a = a_drv + a_rr = %.4f): t2 = tau*ln(1 + v1/(a*tau)) = %.4f*ln(1 + %.4f/%.5f) = %.5f s\n' ...
    '    d2 = tau*(v1 - a*t2) = %.4f*(%.4f - %.4f*%.5f) = %.5f m\n' ...
    '  d_brake = d1 + d2 = %.5f m ; d_latency = v0*t_lat = 0.150 m ; total = %.4f m\n' ...
    '  brake_model() gives %.5f m (must match d_brake)\n'], ...
    P.m, P.J_wheel_eq, meq, meq, P.R_m, P.R_sw, P.r_w, P.n_motors, P.k_m, tau, ...
    P.n_motors, P.T_f, P.r_w, meq, adrv, P.Crr, P.m, P.g, meq, arr, P.mu, P.m, P.g, meq, alim, ...
    0.5 / tau + adrv, amax, alim, adrv, tau, v1, v1^2, 2 * amax, d1, af, tau, v1, af * tau, t2, tau, v1, af, t2, d2, ...
    d1 + d2, 0.15 + d1 + d2, brake_model(P, 0.5, 'short'));
fprintf('%s', hc);
fid = fopen(fullfile('results', 'p2_hand_check.txt'), 'w'); fprintf(fid, '%s', hc); fclose(fid);
% ---- Fig 1: stopping distance vs speed, per latency (short brake solid, coast dashed)
fig = figure('Visible', 'off', 'Position', [100 100 900 560]); hold on; grid on
cols = lines(numel(lat));
for j = 1:numel(lat)
    plot(v, v * lat(j) + R.short.d_brake, '-', 'Color', cols(j, :), 'LineWidth', 1.6, 'DisplayName', sprintf('t_{lat} %.2f s, short brake', lat(j)));
    plot(v, v * lat(j) + R.coast.d_brake, '--', 'Color', cols(j, :), 'LineWidth', 1.0, 'HandleVisibility', 'off');
end
yline(P.range_stop - P.margin, 'k:', 'range\_stop - margin = 0.40 m', 'LineWidth', 1.2, 'HandleVisibility', 'off');
yline(P.range_warn, 'k-.', 'range\_warn 2.0 m', 'HandleVisibility', 'off');
xlabel('speed at the STOP decision (m/s)'); ylabel('stopping distance (m)');
title({'Small car: stopping distance = v t_{lat} + braking distance (CALCULATED)', 'solid: short brake, dashed: coast; A2 target t_{lat} = 0.3 s'});
legend('Location', 'northwest'); ylim([0 3]);
savefig(fig, fullfile('figs', 'p2_stopping_distance.fig')); exportgraphics(fig, fullfile('figs', 'p2_stopping_distance.png'), 'Resolution', 150); close(fig);
% ---- max speed that stops within the 0.4 m left after the STOP threshold, vs latency, per mode
latf = 0.1:0.05:1.0; vmax = zeros(numel(modes), numel(latf));
for k = 1:numel(modes)
    for j = 1:numel(latf)
        vmax(k, j) = fzero_speed(@(vv) vv * latf(j) + brake_model(P, vv, modes{k}) - (P.range_stop - P.margin));
    end
end
% big car: deceleration-limited only (motor unknown): a = 0.5 .. 5 m/s^2, detection at range_warn 2.0 m (no speed step)
abig = [0.5 1.5 3 5]; vbig = zeros(numel(abig), numel(latf));
for k = 1:numel(abig)
    for j = 1:numel(latf)
        vbig(k, j) = fzero_speed(@(vv) vv * latf(j) + brake_model(Pb, vv, sprintf('decel:%g', abig(k))) - (P.range_stop - P.margin));
    end
end
fig = figure('Visible', 'off', 'Position', [100 100 900 560]); hold on; grid on
for k = 1:numel(modes), plot(latf, vmax(k, :), 'LineWidth', 1.8, 'DisplayName', ['small car, ' modes{k}]); end
for k = 1:numel(abig), plot(latf, vbig(k, :), ':', 'LineWidth', 1.2, 'DisplayName', sprintf('big car, a = %.1f m/s^2 (ASSUMED)', abig(k))); end
xline(P.t_A2, 'k--', 'A2 target 0.3 s', 'HandleVisibility', 'off'); yline(P.v_limit, 'k-.', 'R10 1 m/s', 'HandleVisibility', 'off');
xlabel('total latency frame -> brake (s)'); ylabel('max speed at the STOP decision (m/s)');
title({'Max speed that still stops within 0.40 m (STOP at 0.5 m, margin 0.10 m) - CALCULATED', 'big car: motor unknown, deceleration assumed'});
legend('Location', 'northeast'); ylim([0 1.2]);
savefig(fig, fullfile('figs', 'p2_max_speed_vs_latency.fig')); exportgraphics(fig, fullfile('figs', 'p2_max_speed_vs_latency.png'), 'Resolution', 150); close(fig);
R.v = v; R.lat = lat; R.latf = latf; R.vmax = vmax; R.modes = modes; R.abig = abig; R.vbig = vbig;
i03 = find(abs(latf - 0.3) < 1e-9);
R.vmax_at_0p3 = vmax(:, i03)'; R.vbig_at_0p3 = vbig(:, i03)';
save(fullfile('results', 'p2_results.mat'), 'R');
fprintf('vmax at t_lat 0.3 s (coast/short/reverse): %s m/s\n', mat2str(R.vmax_at_0p3, 3));
fprintf('big car vmax at 0.3 s for a = %s: %s m/s\n', mat2str(abig), mat2str(R.vbig_at_0p3, 3));
fprintf('braking distance at 0.5 m/s (coast/short/reverse): %.3f %.3f %.3f m\n', brake_model(P, 0.5, 'coast'), brake_model(P, 0.5, 'short'), brake_model(P, 0.5, 'reverse'));
fprintf('short-brake tau = %.4f s, a_f = %.4f m/s^2\n', tau, af);

function v = fzero_speed(fun)
if fun(0.01) > 0, v = 0; return, end
if fun(2.0) < 0, v = 2.0; return, end
v = fzero(fun, [0.01 2.0]);
end

function o = ternary(c, a, b)
if c, o = a; else, o = b; end
end
