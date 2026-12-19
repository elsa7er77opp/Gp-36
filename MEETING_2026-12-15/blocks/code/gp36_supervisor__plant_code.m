% MATLAB Function block: gp36_supervisor/plant
% Read with sfroot -> Stateflow.EMChart.Script from matlab/control_v1/gp36_supervisor.slx (read only).

function dx = plant(x, duty, mode, Vbat, p)
%#codegen
dx = gp36_deriv(x, duty, mode, Vbat, 0, p);

