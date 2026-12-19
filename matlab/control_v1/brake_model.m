function [d, t_s, a0] = brake_model(P, v0, mode)
%BRAKE_MODEL Analytic braking distance from speed v0 (CALCULATED). mode: 'coast' | 'short' | 'reverse' | 'decel:<a>'
%   Linear motor model with constant friction: dv/dt = -v/tau - a  ->  t_s = tau*ln(1 + v0/(a*tau)),  d = tau*(v0 - a*t_s).
%   coast: tau = inf (constant deceleration a_f). If the initial deceleration exceeds mu*g the traction limit is applied
%   (closed form in two phases). Gear friction acts through the tyres (inside the mu*m*g limit), rolling resistance
%   outside it - same physics as gp36_deriv. a0 = initial deceleration actually used (m/s^2).
meq = P.m * (1 + P.J_wheel_eq);
if strncmp(mode, 'decel:', 6)
    a = str2double(mode(7:end)); a = min(a, P.mu * P.g);
    t_s = v0 / a; d = v0^2 / (2 * a); a0 = a; return
end
meq_ = meq;
adrv = P.n_motors * P.T_f / (P.r_w * meq_);                 % drivetrain friction (inside the tyre limit)
arr = P.Crr * P.m * P.g / meq_;                              % rolling resistance (outside the tyre limit)
alim = P.mu * P.m * P.g / meq_;                              % max wheel decel from tyre traction
switch mode
    case 'coast'
        tau = inf; aw = adrv;
    case 'short'
        tau = meq * (P.R_m + P.R_sw) * P.r_w^2 / (P.n_motors * P.k_m^2); aw = adrv;
    case 'reverse'
        Vr = P.d_max * max(P.V_nom - P.Vdrop_1A, 0);
        tau = meq * P.R_m * P.r_w^2 / (P.n_motors * P.k_m^2);
        aw = adrv + P.n_motors * P.k_m * Vr / (P.R_m * P.r_w * meq);
    otherwise
        error('mode');
end
a = aw + arr;                                                % total constant part when not limited
a0 = v0 / tau + aw;                                          % wheel decel demanded at the start
if a0 <= alim
    a0 = a0 + arr;
    if isinf(tau)
        t_s = v0 / a; d = v0^2 / (2 * a);
    else
        t_s = tau * log(1 + v0 / (a * tau)); d = tau * (v0 - a * t_s);
    end
else                                                         % traction-limited first, then the linear law
    amax = alim + arr; a0 = amax;
    v1 = max((alim - aw) * tau, 0);                          % speed where the motor law drops below the tyre limit
    d1 = (v0^2 - v1^2) / (2 * amax); t1 = (v0 - v1) / amax;
    t2 = tau * log(1 + v1 / (a * tau)); d2 = tau * (v1 - a * t2);
    d = d1 + d2; t_s = t1 + t2;
end
end
