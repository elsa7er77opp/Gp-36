function out = gp36_sim(P, sc)
%GP36_SIM Fixed-step simulation of the 4-layer stop/speed chain (SIMULATED, not a hardware result).
%   L1 laptop FSM (range thresholds from perception/fsm.py) -> L2 speed command -> pure delay t_lat ->
%   L3 hub: wheel-speed PI (pi_step) or brake -> plant (gp36_deriv, RK4) ; L4: link loss -> hub stop after cmd_timeout.
%   sc fields (defaults below): T_end dt v0 D_obs range_bias t_lat fsm_dt v_safe v_warn brake ctrl Kp Ki est
%   vref (handle, used when sc.fsm == false) grade (handle) Vbat (handle) link_loss_t hub_stop_mode local_reflex
d = struct('T_end', 8, 'dt', 2e-4, 'v0', 0, 'D_obs', inf, 'range_bias', 0, 't_lat', 0.3, 'fsm_dt', 0.05, ...
    'fsm', true, 'v_safe', 0.5, 'v_warn', 0.25, 'brake', 'short', 'ctrl', 'pi', 'Kp', 1.0, 'Ki', 5.0, ...
    'est', 'period', 'vref', [], 'grade', @(t) 0, 'Vbat', @(t) P.V_nom, 'link_loss_t', inf, ...
    'hub_stop_mode', 'coast', 'local_reflex', false, 'reflex_dt', 0.02, 'stop_at_obstacle', true, 'duty_fn', []);
f = fieldnames(d);
for k = 1:numel(f)
    if ~isfield(sc, f{k}), sc.(f{k}) = d.(f{k}); end
end
p = gp36_pvec(P);
dt = sc.dt; N = round(sc.T_end / dt);
ds = 2 * pi * P.r_w / P.N_slots;                  % distance per encoder edge
umax = P.d_max;
% initial steady state at v0
x = [0; sc.v0; 0];
if sc.v0 > 0
    Ff = P.n_motors * P.T_f / P.r_w + P.Crr * P.m * P.g;
    x(1) = Ff * P.r_w / (P.n_motors * P.k_m);
end
I = 0;
if sc.v0 > 0 && strcmp(sc.ctrl, 'pi')          % integrator preset to the steady duty
    I = steady_duty(P, sc.v0, sc.Vbat(0));
end
state_q = zeros(0, 2);                          % [apply_time, state] ; 0 SAFE 1 WARNING 2 STOP
applied = 0; if ~sc.fsm, applied = -1; end
next_fsm = 0; next_ctrl = 0; next_reflex = 0;
duty = 0; mode = 0; vref = 0;
if sc.v0 > 0, duty = I; end
last_edge = []; cnt = floor(x(3) / ds); cnt_ctrl = cnt; v_est = sc.v0;
hub_stopped = false; reflex = false; braking = false; rev_done = false;
log = zeros(ceil(N / 10) + 1, 9); li = 0;
t_stop_cmd = nan; t_zero = nan;
for n = 0:N
    t = n * dt;
    % ---- L1: laptop FSM samples the range every fsm_dt, decision applied after t_lat
    if sc.fsm && t >= next_fsm - 1e-12
        r = sc.D_obs - x(3) + sc.range_bias;
        st = 0;
        if r < P.range_stop, st = 2; elseif r < P.range_warn, st = 1; end
        if t + sc.t_lat < sc.link_loss_t                                  % nothing arrives after the link is lost
            state_q(end + 1, :) = [t + sc.t_lat, st]; %#ok<AGROW>
        end
        next_fsm = next_fsm + sc.fsm_dt;
    end
    while ~isempty(state_q) && state_q(1, 1) <= t + 1e-12
        if state_q(1, 2) == 2 && applied ~= 2 && isnan(t_stop_cmd), t_stop_cmd = t; end
        if applied ~= 2, applied = state_q(1, 2); end                    % STOP latches
        state_q(1, :) = [];
    end
    % ---- L4: link loss -> hub stops after cmd_timeout without commands
    if t >= sc.link_loss_t + P.cmd_timeout && ~hub_stopped          % last command received at link_loss_t
        hub_stopped = true; if isnan(t_stop_cmd), t_stop_cmd = t; end
    end
    % ---- hub local reflex (firmware LOCAL_STOP_CM 50 while driving): motors 0 (= coast in current firmware)
    if sc.local_reflex && t >= next_reflex - 1e-12
        if sc.D_obs - x(3) + sc.range_bias < 0.5 && x(2) > 0, reflex = true; if isnan(t_stop_cmd), t_stop_cmd = t; end, end
        next_reflex = next_reflex + sc.reflex_dt;
    end
    % ---- encoder edges
    c = floor(x(3) / ds);
    if c ~= cnt
        last_edge = [last_edge(max(1, end - 1):end), t]; %#ok<AGROW>
        cnt = c;
    end
    % ---- L3: controller tick
    if t >= next_ctrl - 1e-12
        if strcmp(sc.est, 'ideal')
            v_est = x(2);
        elseif strcmp(sc.est, 'period')
            if numel(last_edge) >= 2 && t - last_edge(end) < 0.2
                v_est = ds / (last_edge(end) - last_edge(end - 1));
            else
                v_est = 0;
            end
        else
            v_est = (cnt - cnt_ctrl) * ds / P.Ts; cnt_ctrl = cnt;
        end
        stopnow = hub_stopped || reflex || applied == 2;
        if stopnow
            if hub_stopped || reflex
                bm = sc.hub_stop_mode;
            else
                bm = sc.brake;
            end
            braking = true;
            switch bm
                case 'coast', mode = 1; duty = 0;
                case 'short', mode = 2; duty = 0;
                case 'reverse'
                    if ~rev_done && x(2) > 0.01
                        mode = 0; duty = -umax;
                    else
                        rev_done = true; mode = 2; duty = 0;
                    end
            end
            I = 0; vref = 0;
        else
            if sc.fsm
                vref = sc.v_safe; if applied == 1, vref = sc.v_warn; end
            else
                if isempty(sc.duty_fn), vref = sc.vref(t); end
            end
            mode = 0;
            if ~isempty(sc.duty_fn)                  % system-ID tests: duty profile; NaN = bridge off (coast)
                duty = sc.duty_fn(t);
                if isnan(duty), duty = 0; mode = 1; end
            elseif strcmp(sc.ctrl, 'pi')
                [duty, I] = pi_step(I, vref, v_est, sc.Kp, sc.Ki, P.Ts, 0, umax);
            else
                duty = min(umax, steady_duty(P, vref, sc.Vbat(t)));
            end
        end
        next_ctrl = next_ctrl + P.Ts;
    end
    if braking && isnan(t_zero) && abs(x(2)) < 1e-3, t_zero = t; end
    if mod(n, 10) == 0
        li = li + 1; log(li, :) = [t, x(1), x(2), x(3), duty, mode, applied, v_est, vref];
    end
    if sc.stop_at_obstacle && x(3) >= sc.D_obs, break; end
    if braking && ~isnan(t_zero) && t - t_zero > 0.2, break; end
    % ---- RK4 step of the plant
    Vb = sc.Vbat(t); gr = sc.grade(t);
    k1 = gp36_deriv(x, duty, mode, Vb, gr, p);
    k2 = gp36_deriv(x + dt / 2 * k1, duty, mode, Vb, gr, p);
    k3 = gp36_deriv(x + dt / 2 * k2, duty, mode, Vb, gr, p);
    k4 = gp36_deriv(x + dt * k3, duty, mode, Vb, gr, p);
    xn = x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4);
    if mode ~= 0 && sign(xn(2)) ~= sign(x(2)) && x(2) ~= 0, xn(2) = 0; end   % brakes and friction never reverse the car
    if mode == 0 && duty < 0 && x(2) > 0 && xn(2) < 0, xn(2) = 0; end
    x = xn;
end
log = log(1:li, :);
out.t = log(:, 1); out.i = log(:, 2); out.v = log(:, 3); out.s = log(:, 4); out.duty = log(:, 5);
out.mode = log(:, 6); out.state = log(:, 7); out.v_est = log(:, 8); out.vref = log(:, 9);
out.s_final = x(3); out.v_final = x(2);
out.gap = sc.D_obs - x(3);
out.hit = x(3) >= sc.D_obs;
out.t_stop_cmd = t_stop_cmd; out.t_zero = t_zero;
out.I_channel_peak = 2 * max(abs(out.i));
end

function d = steady_duty(P, v, Vb)
%STEADY_DUTY Open-loop duty that holds speed v on level ground (feedforward / integrator preset).
Ff = P.n_motors * P.T_f / P.r_w + P.Crr * P.m * P.g;
i = Ff * P.r_w / (P.n_motors * P.k_m);
Vm = P.R_m * i + P.k_m * v / P.r_w;
d = Vm / max(Vb - P.Vdrop_1A, 0.1);
end
