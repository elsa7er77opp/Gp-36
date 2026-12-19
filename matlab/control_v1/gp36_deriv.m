function [dx, info] = gp36_deriv(x, duty, mode, Vbat, grade, p)
%GP36_DERIV Plant derivatives (small car class): battery -> L298N (average PWM model) -> n DC gear motors -> wheels -> mass.
%   x = [i; v; s]  i: current per motor (A), v: speed (m/s), s: distance (m)
%   duty in [-1, 1] (sign = direction), mode: 0 drive, 1 coast (bridge off), 2 short brake (both low sides on)
%   p: vector from gp36_pvec(P) (MATLAB Function block friendly). Grade = road slope (rise/run, + uphill).
%   Model limits (see CONTROL_MODEL_REPORT.md): constant L298N drop, no diode/back-EMF recirculation details in coast,
%   Coulomb friction with stiction band, traction force clamped at mu*m*g (no tyre slip dynamics).
n = p(1); R = p(2); k = p(3); Tf = p(4); L = p(5); rw = p(6); m = p(7); Jeq = p(8);
Crr = p(9); mu = p(10); g = p(11); Vdrop = p(12); Rsw = p(13); Rbatt = p(14);
i = x(1); v = x(2);
w = v / rw;
if mode == 0
    Vterm = Vbat - Rbatt * n * abs(i) * abs(duty);          % battery sag (average current)
    Vm = duty * max(Vterm - Vdrop, 0);
    di = (Vm - R * i - k * w) / L;
elseif mode == 2
    di = (0 - (R + Rsw) * i - k * w) / L;                    % terminals shorted through the bridge
else
    di = -i / 1e-3;                                          % bridge off: current decays through the diodes (fast)
end
Fm = n * k * i / rw;                                         % force from the motor currents at the wheels
Fdrv = n * Tf / rw;                                          % gear/bearing friction (acts through the tyres)
Frr = Crr * m * g;                                           % rolling resistance
Flim = mu * m * g;                                           % tyre traction limit
Fg = m * g * grade / sqrt(1 + grade^2);
meq = m * (1 + Jeq);
if abs(v) < 2e-3 && abs(min(max(Fm, -Flim), Flim) - Fg) <= Fdrv + Frr
    dv = 0;                                                  % stuck (static friction band)
    if abs(v) > 0, dv = -v / 1e-3; end
    Ftrac = Fm;
else
    sv = sign(v);
    if sv == 0, sv = sign(Fm - Fg); end
    Ftrac = max(min(Fm - Fdrv * sv, Flim), -Flim);           % wheel force incl. drivetrain friction, friction-limited
    dv = (Ftrac - Fg - Frr * sv) / meq;
end
dx = [di; dv; v];
info = struct('Fm', Fm, 'Ftrac', Ftrac, 'I_channel', 2 * abs(i));   % 2 motors per L298N channel (ASSUMED wiring)
end
