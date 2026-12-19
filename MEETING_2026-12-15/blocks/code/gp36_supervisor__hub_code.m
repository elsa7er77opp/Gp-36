% MATLAB Function block: gp36_supervisor/hub
% Read with sfroot -> Stateflow.EMChart.Script from matlab/control_v1/gp36_supervisor.slx (read only).

function [duty, mode] = hub(st, Vb, q)
%#codegen
% q = [v_safe v_warn n k Tf R rw Crr m g Vdrop] ; feed-forward speed command, short brake on STOP
vref = q(1); if st > 0.5, vref = q(2); end
Ff = q(3)*q(5)/q(7) + q(8)*q(9)*q(10); i = Ff*q(7)/(q(3)*q(4)); Vm = q(6)*i + q(4)*vref/q(7);
duty = Vm/max(Vb - q(11), 0.1); mode = 0;
if st > 1.5, duty = 0; mode = 2; end

