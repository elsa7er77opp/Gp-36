% P5b - check the PROPOSED speeds v_safe = 0.45 m/s, v_warn = 0.25 m/s (SIMULATED).
%   Nominal parameters and a pessimistic corner (low friction mu 0.4, half drivetrain friction, heavy car 1.6 kg + pod,
%   battery 6.6 V, TF-Luna reading 6 cm long = datasheet accuracy bound), all latencies and braking modes,
%   obstacle first seen beyond 2.0 m. Pass = stop >= 0.10 m before the obstacle.
here = fileparts(mfilename('fullpath')); cd(here);
g = jsondecode(fileread(fullfile('results', 'p4_pi_design.json')));
lat = [0.1 0.2 0.3 0.5 0.75 1.0]; modes = {'coast', 'short', 'reverse'};
Pn = params('small');
Pw = Pn; Pw.mu = 0.4; Pw.T_f = 0.5 * Pn.T_f; Pw.m_car = 1.6; Pw.m = 1.6 + Pn.m_pod; Pw.V_nom = Pn.V_low;
cases = {'nominal', Pn, 0; 'pessimistic', Pw, 0.06};
out = struct();
for c = 1:size(cases, 1)
    P = cases{c, 2}; G = zeros(numel(modes), numel(lat));
    for a = 1:numel(modes)
        for b = 1:numel(lat)
            o = gp36_sim(P, struct('ctrl', 'pi', 'Kp', g.Kp, 'Ki', g.Ki, 'est', 'period', 'dt', 5e-4, 'v0', 0.45, 'v_safe', 0.45, ...
                'v_warn', 0.25, 'D_obs', 3.0, 'range_bias', cases{c, 3}, 'brake', modes{a}, 't_lat', lat(b), 'T_end', 12, ...
                'Vbat', @(t) P.V_nom));
            G(a, b) = o.gap;
        end
    end
    out.(cases{c, 1}) = struct('gap_m', G, 'pass', G >= Pn.margin);
end
out.lat = lat; out.modes = modes; out.proposal = struct('v_safe', 0.45, 'v_warn', 0.25);
fid = fopen(fullfile('results', 'p5b_proposal_check.json'), 'w'); fprintf(fid, '%s', jsonencode(out, 'PrettyPrint', true)); fclose(fid);
disp(jsonencode(out, 'PrettyPrint', true));
