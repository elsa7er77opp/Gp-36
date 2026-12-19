% demo_plant - live run of the Simulink plant gp36_plant.slx for the meeting (SIMULATED, assumed TT motors).
% The car starts from rest at full PWM (MAX_PWM 200), then at t = 1.5 s the STOP comes:
% short brake (new firmware) vs coast (old firmware). Run:  demo_plant
cd(fileparts(mfilename('fullpath')));
P = params('small'); p = gp36_pvec(P);
rw = P.r_w; Nsl = P.N_slots; Vb = P.V_nom;
x0 = [0; 0; 0]; duty0 = P.d_max; duty1 = 0; t_sw = 1.5;
open_system('gp36_plant');
figure('Name', 'gp36_plant demo (SIMULATED)', 'Color', 'w', 'Position', [100 100 1000 600]);
names = {'coast (old firmware)', 'short brake (new firmware)'}; codes = [1 2];
for k = 1:2
    mode1 = codes(k);
    so = sim('gp36_plant', 'StopTime', '3');
    XS = so.get('xlog'); X = XS.signals.values; if ndims(X) == 3, X = squeeze(X)'; end; t = XS.time;
    subplot(2,1,1); hold on; plot(t, X(:,2), 'LineWidth', 2);
    subplot(2,1,2); hold on; plot(t, X(:,3), 'LineWidth', 2);
    s_sw = interp1(t, X(:,3), t_sw);
    fprintf('%-28s top speed %.3f m/s, braking distance after STOP %.3f m\n', names{k}, max(X(:,2)), X(end,3) - s_sw);
end
subplot(2,1,1); ylabel('speed (m/s)'); grid on; xline(t_sw, '--', 'STOP'); legend(names, 'Location', 'best');
title('Simulink plant: battery -> L298N -> DC motors -> wheels -> car mass (SIMULATED, assumed motors)');
subplot(2,1,2); ylabel('distance travelled (m)'); xlabel('time (s)'); grid on; xline(t_sw, '--', 'STOP');
