% P8 - system identification kit, verified on SIMULATED data only (the cars are not available).
%   Test (same as review/stage64/SYSID_PROCEDURE.md): open-loop PWM steps 0.30/0.45/0.60/0.75 (3 s each) then bridge off
%   (coast-down), logged as the hub would log it (encoder edge-period speed at Ts, duty, battery voltage).
%   Method A (physics, least squares): steady speed v_ss = a*d - b  ->  k_m = Ku*r_w/a ; coast-down slope -> friction
%   force F_f (with the weighed mass) ; R_m = b*n*k_m^2/(r_w^2*F_f).  Method B: tfest (System Identification Toolbox)
%   first-order model duty -> speed on the 0.45 -> 0.60 step.  "Truth" = params('small') used to make the data.
here = fileparts(mfilename('fullpath')); cd(here);
P = params('small');
steps = [0.30 0.45 0.60 0.75];
dfun = @(t) duty_profile(t, steps);
o = gp36_sim(P, struct('fsm', false, 'duty_fn', dfun, 'T_end', 14, 'stop_at_obstacle', false, 'dt', 2e-4));
% logged signals at the controller rate (what the hub can deliver): v_est (edge period), duty
tk = (0:P.Ts:14 - P.Ts)';
vlog = interp1(o.t, o.v_est, tk, 'previous'); dlog = arrayfun(dfun, tk);
writematrix([tk dlog vlog], fullfile('results', 'p8_simulated_log.csv'));
% ---- Method A
Ku = P.V_nom - P.Vdrop_1A;
vss = zeros(size(steps));
for k = 1:numel(steps)
    w = tk >= 3 * k - 1.0 & tk < 3 * k;                      % last second of each 3 s step
    vss(k) = mean(vlog(w));
end
ab = [steps(:) -ones(numel(steps), 1)] \ vss(:);
k_id = Ku * P.r_w / ab(1);
wc = tk >= 12.05 & tk <= 12.05 + 0.08 & vlog > 0;            % first 80 ms of coast, before the speed estimate times out
cd_t = tk(wc); cd_v = vlog(wc);
meq = P.m * (1 + P.J_wheel_eq);
if numel(cd_t) >= 3
    pc = polyfit(cd_t, cd_v, 1); a_coast = -pc(1);
else
    a_coast = nan;
end
% coast distance method (robust with a coarse estimate): F_f = 0.5*m_eq*v0^2 / d_coast, positions from edge counts
k12 = find(o.t >= 12.0, 1); v0c = o.v(k12); d_coast = o.s_final - o.s(k12);
Ff_dist = 0.5 * meq * v0c^2 / d_coast;
Ff_true = P.n_motors * P.T_f / P.r_w + P.Crr * P.m * P.g;
R_id = ab(2) * P.n_motors * k_id^2 / (P.r_w^2 * Ff_dist);
% ---- Method B: tfest on the 0.45 -> 0.60 step (deviation variables)
w = tk >= 5.5 & tk < 7.5;
u = dlog(w) - 0.45; y = vlog(w) - vss(2);
dat = iddata(y, u, P.Ts);
sysB = tfest(dat, 1, 0);
[num, den] = tfdata(sysB, 'v');
tau_B = 1 / den(end) * den(1); gain_B = num(end) / den(end);
tau_true = meq * P.R_m * P.r_w^2 / (P.n_motors * P.k_m^2);
res = struct('label', 'SIMULATED DATA ONLY - procedure check, not a vehicle result', ...
    'steady_speeds', vss, 'k_m_identified', k_id, 'k_m_true', P.k_m, 'k_m_err_pct', 100 * (k_id - P.k_m) / P.k_m, ...
    'F_f_identified_from_coast_distance_N', Ff_dist, 'F_f_true_N', Ff_true, 'F_f_err_pct', 100 * (Ff_dist - Ff_true) / Ff_true, ...
    'coast_decel_from_speed_estimate_mps2', a_coast, 'coast_decel_true_mps2', Ff_true / meq, ...
    'R_m_identified', R_id, 'R_m_true', P.R_m, 'R_m_err_pct', 100 * (R_id - P.R_m) / P.R_m, ...
    'tfest_tau_s', tau_B, 'tau_true_s', tau_true, 'tfest_gain_mps_per_duty', gain_B, 'gain_true', Ku * P.r_w / P.k_m, ...
    'tfest_fit_pct', sysB.Report.Fit.FitPercent, ...
    'notes', ['20-slot encoder: the edge-period estimate is fine at speed but times out within ~0.1 s of a coast-down, ' ...
              'so friction is identified from the coast DISTANCE (edge count) rather than the speed slope.']);
fid = fopen(fullfile('results', 'p8_sysid.json'), 'w'); fprintf(fid, '%s', jsonencode(res, 'PrettyPrint', true)); fclose(fid);
disp(jsonencode(res, 'PrettyPrint', true));
fig = figure('Visible', 'off', 'Position', [100 100 1000 520]);
yyaxis left; plot(o.t, o.v, 'LineWidth', 1.0); hold on; stairs(tk, vlog, '-', 'LineWidth', 0.8); ylabel('speed (m/s)');
yyaxis right; stairs(tk, dlog, 'LineWidth', 1.2); ylabel('duty (NaN = coast)');
grid on; xlabel('time (s)'); legend('true speed (simulated)', 'edge-period estimate at Ts', 'duty', 'Location', 'northwest');
title('System-ID test on SIMULATED data: PWM steps then coast-down');
savefig(fig, fullfile('figs', 'p8_sysid_test.fig')); exportgraphics(fig, fullfile('figs', 'p8_sysid_test.png'), 'Resolution', 150); close(fig);

function d = duty_profile(t, steps)
k = floor(t / 3) + 1;
if k <= numel(steps), d = steps(k); else, d = NaN; end
end
