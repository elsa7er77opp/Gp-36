function [u, I] = pi_step(I, r, y, Kp, Ki, Ts, umin, umax)
%PI_STEP Discrete PI with output saturation and conditional-integration anti-windup.
%   Same equations as hardware/firmware/esp32_devkit_hub/speed_pi.h (speed_pi_step) - keep them identical.
e = r - y;
Ic = I + Ki * Ts * e;
u = Kp * e + Ic;
if u > umax
    u = umax;
    if e > 0, Ic = I; end
elseif u < umin
    u = umin;
    if e < 0, Ic = I; end
end
I = Ic;
end
