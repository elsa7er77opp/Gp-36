% gp36_transfer_function - transfer function of the GP36 car drive (motor + car), from the same equations and values
% as the Simulink plant (matlab/control_v1/gp36_deriv.m, params('small')). SIMULATED / CALCULATED, not measured.
% Put this file in matlab/control_v2_blocks (it adds ../control_v1 to the path; control_v1 is only read). Run: gp36_transfer_function
%
% Linear model (one motor equation, n motors in parallel, friction left out because it is not linear):
%   L di/dt = Vm - R i - k w ,  w = v / rw              (DC motor, constants at the gearbox output)
%   m_eq dv/dt = n k i / rw                             (car, m_eq = m (1 + 0.05))
% Laplace:  V(s)/Vm(s) = (n k / rw) / ( L m_eq s^2 + R m_eq s + n k^2 / rw^2 )
% Input duty instead of volts: Vm = duty * (Vbat - Vdrop)  ->  V(s)/D(s) = (Vbat - Vdrop) * V(s)/Vm(s)
here = fileparts(mfilename('fullpath'));
v1 = fullfile(here, '..', 'control_v1'); if exist(v1, 'dir'), addpath(v1); end
if ~exist(fullfile(here, 'tf_out'), 'dir'), mkdir(fullfile(here, 'tf_out')); end
out = fullfile(here, 'tf_out');

P = params('small');
n = P.n_motors; R = P.R_m; k = P.k_m; L = P.L_m; rw = P.r_w; meq = P.m * (1 + P.J_wheel_eq);
Vs = P.V_nom - P.Vdrop_1A;                         % 7.4 - 1.8 = 5.6 V available to the motors at duty 1

s = tf('s');
G_V = (n * k / rw) / (L * meq * s^2 + R * meq * s + n * k^2 / rw^2);    % speed [m/s] per motor volt [V]
G_D = Vs * G_V;                                                       % speed [m/s] per duty [-]
G_I = (meq * s) / (n * k / rw) * G_V;                                 % motor current [A] per volt (from m_eq dv/dt = n k i / rw)
G_1 = dcgain(G_D) / (R * meq * rw^2 / (n * k^2) * s + 1);             % first-order approximation (L = 0)

fprintf('\n=== GP36 drive transfer functions (params small, CALCULATED) ===\n');
fprintf('n = %d motors, R = %.2f ohm, k = %.4f V.s/rad, L = %.1f mH, rw = %.4f m, m_eq = %.3f kg, Vbat - Vdrop = %.1f V\n', ...
    n, R, k, 1e3 * L, rw, meq, Vs);
disp('Speed / motor voltage  G_V(s) ='); G_V %#ok<NOPRT>
disp('Speed / duty  G_D(s) ='); G_D %#ok<NOPRT>
pl = sort(pole(G_D));
fprintf('Poles: %.1f and %.1f rad/s  ->  time constants %.2f ms (electrical) and %.1f ms (mechanical)\n', pl(1), pl(2), -1e3 / pl(1), -1e3 / pl(2));
fprintf('DC gain: %.4f m/s per V, %.4f m/s per unit duty (no friction)\n', dcgain(G_V), dcgain(G_D));
fprintf('First-order approximation (L = 0): G_1(s) = %.4f / (%.4f s + 1)\n', dcgain(G_D), R * meq * rw^2 / (n * k^2));

% ---- closed loop with the firmware speed PI (Kp, Ki from results/p4_pi_gains.txt = pi_step.m / speed_pi.h)
Kp = 0.06976125544; Ki = 6.976125544; Ts = P.Ts;
C = Kp + Ki / s;
T_cl = feedback(C * G_D, 1);
Gd_z = c2d(G_D, Ts, 'zoh'); Cz = Kp + Ki * Ts * tf([1 0], [1 -1], Ts);   % discrete PI as in pi_step (forward integral)
T_clz = feedback(Cz * Gd_z, 1);
si = stepinfo(T_cl); siz = stepinfo(T_clz);
fprintf('Closed loop with PI (continuous approx.): rise %.3f s, settling %.3f s, overshoot %.1f %%\n', si.RiseTime, si.SettlingTime, si.Overshoot);
fprintf('Closed loop with PI (discrete, Ts = %.2f s): rise %.3f s, settling %.3f s, overshoot %.1f %%\n', Ts, siz.RiseTime, siz.SettlingTime, siz.Overshoot);
[gm, pm, wcg, wcp] = margin(C * G_D);
fprintf('Open loop C*G: gain margin %s dB, phase margin %.1f deg at %.1f rad/s\n', num2str(20 * log10(gm)), pm, wcp);

% ---- check against the nonlinear Simulink plant (same duty step 0.5 from rest; friction is in Simulink, not in G)
try
    load_system(fullfile(v1, 'gp36_plant.slx'));
    rwv = P.r_w; Nsl = P.N_slots; Vb = P.V_nom; p = gp36_pvec(P); x0 = [0; 0; 0]; %#ok<NASGU>
    duty0 = 0.5; duty1 = 0.5; mode1 = 0; t_sw = 10; rw = rwv; %#ok<NASGU>
    so = sim('gp36_plant', 'StopTime', '1', 'SrcWorkspace', 'current');
    S = so.get('xlog'); X = S.signals.values; if ndims(X) == 3, X = squeeze(X)'; end
    [yl, tl] = step(0.5 * G_D, 1);
    Ff = n * P.T_f / P.r_w + P.Crr * P.m * P.g; i_f = Ff * P.r_w / (n * k);
    fprintf('Duty 0.5 step: Simulink final %.3f m/s, transfer function final %.3f m/s (friction loss R*i_f*rw/k = %.3f m/s, calculated)\n', ...
        X(end, 2), yl(end), R * i_f * P.r_w / k);
    f0 = figure('Visible', 'off', 'Position', [100 100 800 450]);
    plot(S.time, X(:, 2), 'LineWidth', 2); hold on; plot(tl, yl, '--', 'LineWidth', 1.5); grid on;
    xlabel('time [s]'); ylabel('speed v [m/s]'); legend('Simulink plant (with friction)', 'transfer function G_D (no friction)', 'Location', 'southeast');
    title('Duty step 0.5 from rest - SIMULATED');
    exportgraphics(f0, fullfile(out, 'tf_vs_simulink_step.png'), 'Resolution', 150); close(f0);
    close_system('gp36_plant', 0);
catch e
    fprintf('Simulink check skipped: %s\n', e.message);
end

% ---- figures
f1 = figure('Visible', 'off', 'Position', [100 100 800 450]); step(0.5 * G_D, 0.4); grid on; title('Open loop: speed for duty 0.5 (transfer function, no friction)');
exportgraphics(f1, fullfile(out, 'tf_open_loop_step.png'), 'Resolution', 150); close(f1);
f2 = figure('Visible', 'off', 'Position', [100 100 800 600]); bode(G_D); grid on; title('Bode of G_D(s) = speed / duty');
exportgraphics(f2, fullfile(out, 'tf_bode.png'), 'Resolution', 150); close(f2);
f3 = figure('Visible', 'off', 'Position', [100 100 600 450]); pzmap(G_D); grid on; title('Poles of G_D(s)');
exportgraphics(f3, fullfile(out, 'tf_poles.png'), 'Resolution', 150); close(f3);
f4 = figure('Visible', 'off', 'Position', [100 100 800 450]); step(T_cl, T_clz, 1); grid on;
legend('PI continuous approx.', sprintf('PI discrete Ts = %.2f s', Ts), 'Location', 'southeast'); title('Closed loop speed step with the firmware PI (no friction)');
exportgraphics(f4, fullfile(out, 'tf_closed_loop_pi.png'), 'Resolution', 150); close(f4);

R_ = struct('G_V_num', G_V.Numerator{1}, 'G_V_den', G_V.Denominator{1}, 'G_D_num', G_D.Numerator{1}, 'G_D_den', G_D.Denominator{1}, ...
    'poles', pl', 'dc_gain_per_V', dcgain(G_V), 'dc_gain_per_duty', dcgain(G_D), 'Kp', Kp, 'Ki', Ki, 'Ts', Ts, ...
    'cl_cont', si, 'cl_disc', siz, 'phase_margin_deg', pm, 'status', 'CALCULATED from params(small); linear, friction not included');
fid = fopen(fullfile(out, 'tf_results.json'), 'w'); fprintf(fid, '%s', jsonencode(R_, 'PrettyPrint', true)); fclose(fid);
fprintf('Saved figures and tf_results.json in %s\n', out);
