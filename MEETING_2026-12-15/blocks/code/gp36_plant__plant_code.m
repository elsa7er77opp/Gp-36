% MATLAB Function block: gp36_plant/plant
% Read with sfroot -> Stateflow.EMChart.Script from matlab/control_v1/gp36_plant.slx (read only).

function dx = plant(x, duty, mode, Vbat, grade, p)
%#codegen
dx = gp36_deriv(x, duty, mode, Vbat, grade, p);

