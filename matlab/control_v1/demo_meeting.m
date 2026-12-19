function demo_meeting(t_lat, v_safe)
%DEMO_MEETING Live demo for the supervisor meeting (SIMULATED, not a hardware result).
%   demo_meeting            -> latency 0.3 s, v_safe 0.45 m/s
%   demo_meeting(0.8)       -> try a slower system (latency 0.8 s)
%   demo_meeting(0.3, 0.55) -> try a faster car
% Car drives towards an obstacle 3 m ahead. FSM: WARNING below 2.0 m, STOP below 0.5 m (perception/fsm.py).
% Compares short brake (new firmware) with coast (old firmware). Uses gp36_sim (same engine as P5).
if nargin < 1, t_lat = 0.3; end
if nargin < 2, v_safe = 0.45; end
here = fileparts(mfilename('fullpath')); cd(here);
P = params('small');
g = jsondecode(fileread(fullfile('results', 'p4_pi_design.json')));
base = struct('ctrl', 'pi', 'Kp', g.Kp, 'Ki', g.Ki, 'est', 'period', 'dt', 5e-4, 'T_end', 10, ...
    'v0', v_safe, 'D_obs', 3.0, 'v_safe', v_safe, 'v_warn', 0.25, 't_lat', t_lat);
modes = {'short', 'coast'}; col = {[0 0.45 0.74], [0.85 0.33 0.1]};
figure('Name', 'GP36 stop demo (SIMULATED)', 'Color', 'w', 'Position', [100 100 1100 700]);
for k = 1:2
    sc = base; sc.brake = modes{k};
    o = gp36_sim(P, sc);
    gap = sc.D_obs - o.s;
    subplot(3,1,1); hold on; plot(o.t, o.v, 'Color', col{k}, 'LineWidth', 2);
    subplot(3,1,2); hold on; plot(o.t, gap, 'Color', col{k}, 'LineWidth', 2);
    subplot(3,1,3); hold on; stairs(o.t, o.state, 'Color', col{k}, 'LineWidth', 2);
    fprintf('%-6s brake: stops %.3f m before the obstacle (hit = %d)\n', modes{k}, o.gap, o.hit);
end
subplot(3,1,1); ylabel('speed (m/s)'); grid on; legend('short brake (new)', 'coast (old)', 'Location', 'best');
title(sprintf('Obstacle 3 m ahead, latency %.2f s, v_{safe} %.2f m/s, v_{warn} 0.25 m/s  (SIMULATED)', t_lat, v_safe));
subplot(3,1,2); ylabel('distance to obstacle (m)'); grid on; yline(2.0, '--', 'WARNING 2.0 m'); yline(0.5, '--', 'STOP 0.5 m'); yline(0, 'k-');
subplot(3,1,3); ylabel('FSM state'); yticks([0 1 2]); yticklabels({'SAFE', 'WARNING', 'STOP'}); ylim([-0.2 2.2]); grid on; xlabel('time (s)');
end
