% P4 - discrete PI wheel-speed controller for the ESP32 (SIMULATED). Writes results/p4_* and figs/p4_*.
%   Linear design model (duty -> speed, L298N average model, level ground, friction as a constant disturbance):
%     V(s)/D(s) = Ku * n*k/r_w / ((L s + R)*m_eq*s + n*k^2/r_w^2),   Ku = V_nom - Vdrop
%   discretised with ZOH at Ts, plus one sample of computation/transport delay and half a sample for the
%   edge-period speed estimate (Pade). Tuned with pidtune (Control System Toolbox) for a 6 rad/s crossover,
%   then checked on the NONLINEAR plant (gp36_sim): saturation 0..MAX_PWM/255, anti-windup, encoder quantisation,
%   5 % slope and battery 8.4 -> 6.6 V disturbances, and open-loop PWM for comparison.
here = fileparts(mfilename('fullpath')); cd(here);
P = params('small');
meq = P.m * (1 + P.J_wheel_eq); Ku = P.V_nom - P.Vdrop_1A;
s = tf('s');
G = Ku * P.n_motors * P.k_m / P.r_w / ((P.L_m * s + P.R_m) * meq * s + P.n_motors * P.k_m^2 / P.r_w^2);
Gd = c2d(G * exp(-0.5 * P.Ts * s), P.Ts, 'zoh');                       % ZOH + half-sample estimate lag
Gd = absorbDelay(Gd * tf(1, [1 0], P.Ts));                              % + 1 sample computation delay
wc = 6;
opts = pidtuneOptions('PhaseMargin', 60);
[Cpi, info] = pidtune(Gd, 'PI', wc, opts);
Kp = Cpi.Kp; Ki = Cpi.Ki;
L = Cpi * Gd;
[Gm, Pm, Wcg, Wcp] = margin(L);
T = feedback(L, 1);
si = stepinfo(T);
res = struct('Ts', P.Ts, 'Kp', Kp, 'Ki', Ki, 'target_wc_rad_s', wc, 'gain_margin_dB', 20 * log10(Gm), 'phase_margin_deg', Pm, ...
    'wcg_rad_s', Wcg, 'wcp_rad_s', Wcp, 'linear_step', si, 'plant_tau_m_s', meq * P.R_m * P.r_w^2 / (P.n_motors * P.k_m^2), ...
    'plant_dc_gain_mps_per_duty', dcgain(G));
% ---- nonlinear checks (each run SIMULATED)
vstep = 0.30;
prof = @(t) vstep * (t >= 0.2);
base = struct('fsm', false, 'ctrl', 'pi', 'Kp', Kp, 'Ki', Ki, 'vref', prof, 'T_end', 5, 'stop_at_obstacle', false);
cases = {
    'pi_ideal',   struct('est', 'ideal');
    'pi_period',  struct('est', 'period');
    'pi_count',   struct('est', 'count');
    'pi_slope5',  struct('est', 'period', 'grade', @(t) 0.05 * (t >= 2.0));
    'pi_vbat',    struct('est', 'period', 'Vbat', @(t) P.V_full - (P.V_full - P.V_low) * (t >= 2.0));
    'open_slope5', struct('ctrl', 'open', 'grade', @(t) 0.05 * (t >= 2.0));
    'open_vbat',  struct('ctrl', 'open', 'Vbat', @(t) P.V_full - (P.V_full - P.V_low) * (t >= 2.0))};
fig = figure('Visible', 'off', 'Position', [100 100 1100 700]);
tl = tiledlayout(2, 1, 'TileSpacing', 'compact');
nexttile; hold on; grid on
for c = 1:size(cases, 1)
    sc = base; f = fieldnames(cases{c, 2});
    for k = 1:numel(f), sc.(f{k}) = cases{c, 2}.(f{k}); end
    o = gp36_sim(P, sc);
    w = o.t >= 1.2 & o.t < 2.0; w2 = o.t >= 4.0;
    st = stepinfo(o.v(o.t >= 0.2 & o.t < 2.0), o.t(o.t >= 0.2 & o.t < 2.0) - 0.2, vstep);
    res.(cases{c, 1}) = struct('mean_v_1p2_2s', mean(o.v(w)), 'ripple_pp_1p2_2s', max(o.v(w)) - min(o.v(w)), ...
        'mean_v_4_5s', mean(o.v(w2)), 'err_after_disturbance', mean(o.v(w2)) - vstep, 'rise_s', st.RiseTime, ...
        'overshoot_pct', st.Overshoot, 'settling_s', st.SettlingTime, 'duty_max', max(o.duty));
    if any(strcmp(cases{c, 1}, {'pi_period', 'pi_count', 'pi_slope5', 'pi_vbat', 'open_slope5', 'open_vbat', 'pi_ideal'}))
        plot(o.t, o.v, 'LineWidth', 1.2, 'DisplayName', strrep(cases{c, 1}, '_', ' '));
    end
end
yline(vstep, 'k:', 'HandleVisibility', 'off'); xline(2.0, 'k--', 'disturbance at 2 s', 'HandleVisibility', 'off');
ylabel('speed (m/s)'); title(sprintf('PI Kp = %.3f, Ki = %.3f, Ts = %.0f ms (SIMULATED, nonlinear plant, 20-slot encoder)', Kp, Ki, 1000 * P.Ts));
legend('Location', 'southeast');
nexttile; hold on; grid on
sc = base; sc.est = 'period'; sc.grade = @(t) 0.05 * (t >= 2.0); o = gp36_sim(P, sc);
plot(o.t, o.duty, 'LineWidth', 1.2, 'DisplayName', 'duty, PI, 5 % slope'); yline(P.d_max, 'r:', 'MAX\_PWM 200/255', 'HandleVisibility', 'off');
plot(o.t, o.v_est, 'LineWidth', 0.8, 'DisplayName', 'speed estimate (edge period)');
xlabel('time (s)'); ylabel('duty / estimate'); legend('Location', 'southeast');
savefig(fig, fullfile('figs', 'p4_pi_step_disturbance.fig')); exportgraphics(fig, fullfile('figs', 'p4_pi_step_disturbance.png'), 'Resolution', 150); close(fig);
% Bode with margins
fig = figure('Visible', 'off', 'Position', [100 100 800 600]); margin(L); grid on
title(sprintf('Open loop C*G_d: GM %.1f dB at %.1f rad/s, PM %.1f deg at %.1f rad/s', 20 * log10(Gm), Wcg, Pm, Wcp));
savefig(fig, fullfile('figs', 'p4_loop_margins.fig')); exportgraphics(fig, fullfile('figs', 'p4_loop_margins.png'), 'Resolution', 150); close(fig);
% speed estimate resolution
ds = 2 * pi * P.r_w / P.N_slots;
res.encoder = struct('mm_per_edge', 1000 * ds, 'count_estimator_resolution_mps_at_Ts', ds / P.Ts, ...
    'period_estimator_note', 'edge-period estimate: resolution set by the timer (micros), but update rate = edge rate (0.3 m/s -> 29 edges/s)');
res.max_speed_at_MAX_PWM_7p4V = 0.552;   % P3 steady result (results/p3_validation.json)
% the test vector for the C port: same PI on a fixed input sequence
rng(1); yv = 0.3 + 0.05 * randn(200, 1); rv = 0.3 * ones(200, 1); rv(100:end) = 0.15;
I = 0; U = zeros(200, 1); IV = zeros(200, 1);
for k = 1:200, [U(k), I] = pi_step(I, rv(k), yv(k), Kp, Ki, P.Ts, 0, P.d_max); IV(k) = I; end
writematrix([rv yv U IV], fullfile('results', 'p4_pi_test_vector.csv'));
fid = fopen(fullfile('results', 'p4_pi_gains.txt'), 'w'); fprintf(fid, '%.10g\n%.10g\n%.10g\n%.10g\n%.10g\n', Kp, Ki, P.Ts, 0, P.d_max); fclose(fid);
fid = fopen(fullfile('results', 'p4_pi_design.json'), 'w'); fprintf(fid, '%s', jsonencode(res, 'PrettyPrint', true)); fclose(fid);
disp(jsonencode(res, 'PrettyPrint', true));
