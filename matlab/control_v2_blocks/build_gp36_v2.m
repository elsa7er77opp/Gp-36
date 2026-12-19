function build_gp36_v2()
%BUILD_GP36_V2 Rebuild the GP36 control models with ordinary Simulink blocks (no MATLAB Function "black box").
%   Why (supervisor meeting 8/12/2026): in v1 the plant and hub blocks only contained one line of code calling
%   gp36_deriv.m, so the model could not be understood by opening the blocks. v2 draws the SAME equations as
%   blocks, one subsystem per physical part, with every signal named and unit given:
%     Battery 2S -> L298N driver -> DC motors (electrical) -> force at the wheels -> Vehicle dynamics -> encoder
%     supervisor: distance sensor -> Stateflow FSM (copied from v1) -> Wi-Fi latency -> hub (feed-forward) -> plant
%   Parameters: the same params('small') values as v1 (matlab/control_v1/params.m), used by name (P.R_m ...).
%   Check: v1 and v2 are simulated with the same inputs; results/v2_validation.json gives the differences.
%   Output: gp36_plant_v2.slx, gp36_supervisor_v2.slx, results/*, screens/*.png (one picture per block level).
%   Run:  cd('C:\Users\ahmed\Desktop\GP36_AI\matlab\control_v2_blocks'); build_gp36_v2
%   v1 files are only read, never changed. All results are SIMULATED (nothing measured on hardware).
here = fileparts(mfilename('fullpath')); cd(here);
v1 = fullfile(here, '..', 'control_v1'); addpath(v1);
if ~exist('results', 'dir'), mkdir results; end
if ~exist('screens', 'dir'), mkdir screens; end
logf = fopen(fullfile('results', 'build_log.txt'), 'w'); cleanup = onCleanup(@() fclose(logf));
note = @(varargin) fprintf(logf, [varargin{1} '\n'], varargin{2:end});
note('build_gp36_v2 %s  MATLAB %s', datestr(now, 31), version); %#ok<DATST,TNOW1>
P = params('small'); %#ok<NASGU>

%% ---------------------------------------------------------------- 1) plant model
m1 = 'gp36_plant_v2';
if bdIsLoaded(m1), close_system(m1, 0); end
if exist([m1 '.slx'], 'file'), delete([m1 '.slx']); end
new_system(m1); load_system(m1);
set_param(m1, 'Solver', 'ode4', 'FixedStep', '1e-4', 'StopTime', '3');
B(m1, 'simulink/Sources/Step', 'duty', [40 40 90 80], 'Time', 't_sw', 'Before', 'duty0', 'After', 'duty1');
B(m1, 'simulink/Sources/Step', 'mode', [40 120 90 160], 'Time', 't_sw', 'Before', '0', 'After', 'mode1');
B(m1, 'simulink/Sources/Constant', 'Vbat', [40 200 90 240], 'Value', 'Vb');
B(m1, 'simulink/Sources/Constant', 'grade', [40 280 90 320], 'Value', '0');
plant_subsystem(m1, 'plant', [220 40 380 320]);
L(m1, 'duty/1', 'plant/1', 'duty [-]'); L(m1, 'mode/1', 'plant/2', 'mode 0 drive / 1 coast / 2 brake');
L(m1, 'Vbat/1', 'plant/3', 'Vbat [V]'); L(m1, 'grade/1', 'plant/4', 'grade [-]');
B(m1, 'simulink/Signal Routing/Mux', 'mux_x', [520 60 525 300], 'Inputs', '3');
B(m1, 'simulink/Sinks/To Workspace', 'log_x', [600 160 680 200], 'VariableName', 'xlog', 'SaveFormat', 'StructureWithTime');
L(m1, 'plant/1', 'mux_x/1', 'i [A]'); L(m1, 'plant/2', 'mux_x/2', 'v [m/s]'); L(m1, 'plant/3', 'mux_x/3', 's [m]');
L(m1, 'mux_x/1', 'log_x/1', '');
B(m1, 'simulink/Math Operations/Gain', 'encoder counts per metre', [600 330 720 370], 'Gain', 'P.N_slots/(2*pi*P.r_w)');
B(m1, 'simulink/Math Operations/Rounding Function', 'floor', [760 330 800 370], 'Operator', 'floor');
B(m1, 'simulink/Sinks/To Workspace', 'log_cnt', [840 330 900 370], 'VariableName', 'cnt', 'SaveFormat', 'Array');
L(m1, 'plant/3', 'encoder counts per metre/1', ''); L(m1, 'encoder counts per metre/1', 'floor/1', '');
L(m1, 'floor/1', 'log_cnt/1', 'encoder count [-]');
B(m1, 'simulink/Sinks/Scope', 'Scope', [600 40 640 100], 'NumInputPorts', '2');
L(m1, 'plant/2', 'Scope/1', ''); L(m1, 'plant/1', 'Scope/2', '');
arrange(m1);
save_system(m1);
note('built %s', m1);

%% ---------------------------------------------------------------- 2) supervisor model
load_system(fullfile(v1, 'gp36_supervisor.slx'));
m2 = 'gp36_supervisor_v2';
if bdIsLoaded(m2), close_system(m2, 0); end
if exist([m2 '.slx'], 'file'), delete([m2 '.slx']); end
new_system(m2); load_system(m2);
set_param(m2, 'Solver', 'ode4', 'FixedStep', '2e-4', 'StopTime', '12');
B(m2, 'simulink/Sources/Constant', 'obstacle distance D', [40 60 120 100], 'Value', 'D_obs');
B(m2, 'simulink/Math Operations/Sum', 'range = D - s', [170 60 210 100], 'Inputs', '+-', 'IconShape', 'rectangular');
add_block('gp36_supervisor/fsm', [m2 '/fsm (Stateflow)'], 'Position', [260 50 360 110]);   % same chart as v1
B(m2, 'simulink/Continuous/Transport Delay', 'Wi-Fi latency', [410 60 470 100], 'DelayTime', 't_lat', 'InitialOutput', '0', 'BufferSize', '8192');
hub_subsystem(m2, 'hub (feed-forward)', [520 50 640 150]);
B(m2, 'simulink/Sources/Constant', 'Vbat', [410 140 460 170], 'Value', 'Vb');
B(m2, 'simulink/Sources/Constant', 'grade', [520 200 560 230], 'Value', '0');
plant_subsystem(m2, 'plant', [700 50 860 240]);
L(m2, 'obstacle distance D/1', 'range = D - s/1', 'D [m]');
L(m2, 'range = D - s/1', 'fsm (Stateflow)/1', 'range r [m]');
L(m2, 'fsm (Stateflow)/1', 'Wi-Fi latency/1', 'state st (0 SAFE, 1 WARNING, 2 STOP)');
L(m2, 'Wi-Fi latency/1', 'hub (feed-forward)/1', 'st at the hub');
L(m2, 'Vbat/1', 'hub (feed-forward)/2', 'Vbat [V]');
L(m2, 'hub (feed-forward)/1', 'plant/1', 'duty [-]'); L(m2, 'hub (feed-forward)/2', 'plant/2', 'mode');
L(m2, 'Vbat/1', 'plant/3', ''); L(m2, 'grade/1', 'plant/4', 'grade');
L(m2, 'plant/3', 'range = D - s/2', 's [m]');
B(m2, 'simulink/Signal Routing/Mux', 'mux_x', [920 60 925 240], 'Inputs', '3');
B(m2, 'simulink/Sinks/To Workspace', 'log_x', [980 130 1050 160], 'VariableName', 'xl', 'SaveFormat', 'StructureWithTime');
B(m2, 'simulink/Sinks/To Workspace', 'log_state', [520 260 590 290], 'VariableName', 'stl', 'SaveFormat', 'StructureWithTime');
L(m2, 'plant/1', 'mux_x/1', 'i [A]'); L(m2, 'plant/2', 'mux_x/2', 'v [m/s]'); L(m2, 'plant/3', 'mux_x/3', '');
L(m2, 'mux_x/1', 'log_x/1', ''); L(m2, 'Wi-Fi latency/1', 'log_state/1', '');
B(m2, 'simulink/Sinks/Scope', 'Scope', [980 260 1020 330], 'NumInputPorts', '3');
L(m2, 'plant/2', 'Scope/1', ''); L(m2, 'range = D - s/1', 'Scope/2', ''); L(m2, 'Wi-Fi latency/1', 'Scope/3', '');
arrange(m2);
save_system(m2);
note('built %s', m2);

%% ---------------------------------------------------------------- 3) validation v1 vs v2 (same inputs)
res = struct('status', 'SIMULATED - v1 (MATLAB Function + gp36_deriv.m) vs v2 (blocks), same inputs, same solver');
rw = P.r_w; Nsl = P.N_slots; Vb = P.V_nom; p = gp36_pvec(P); %#ok<NASGU>
load_system(fullfile(v1, 'gp36_plant.slx'));
Ff = P.n_motors * P.T_f / P.r_w + P.Crr * P.m * P.g; i_ss = Ff * P.r_w / (P.n_motors * P.k_m);
cases = {'full_duty_from_rest', [0; 0; 0], P.d_max, P.d_max, 0, 10, 3;
         'coast_from_0p5', [i_ss; 0.5; 0], (P.R_m * i_ss + P.k_m * 0.5 / P.r_w) / (P.V_nom - P.Vdrop_1A), 0, 1, 0.5, 2;
         'short_brake_from_0p5', [i_ss; 0.5; 0], (P.R_m * i_ss + P.k_m * 0.5 / P.r_w) / (P.V_nom - P.Vdrop_1A), 0, 2, 0.5, 2};
for k = 1:size(cases, 1)
    x0 = cases{k, 2}; duty0 = cases{k, 3}; duty1 = cases{k, 4}; mode1 = cases{k, 5}; t_sw = cases{k, 6}; %#ok<NASGU>
    T = num2str(cases{k, 7});
    a = sim('gp36_plant', 'StopTime', T, 'SrcWorkspace', 'current');
    b = sim(m1, 'StopTime', T, 'SrcWorkspace', 'current');
    [Xa, ta] = xget(a, 'xlog'); [Xb, tb] = xget(b, 'xlog');
    Xb_on_a = interp1(tb, Xb, ta, 'linear', 'extrap');
    d = max(abs(Xa - Xb_on_a), [], 1);
    ca = a.get('cnt'); cb = b.get('cnt');
    res.plant.(cases{k, 1}) = struct('max_abs_diff_i_A', d(1), 'max_abs_diff_v_mps', d(2), 'max_abs_diff_s_m', d(3), ...
        'v_end_v1', Xa(end, 2), 'v_end_v2', Xb(end, 2), 's_end_v1', Xa(end, 3), 's_end_v2', Xb(end, 3), ...
        'encoder_end_v1', ca(end), 'encoder_end_v2', cb(end), 'n_steps_v1', numel(ta), 'n_steps_v2', numel(tb));
    note('plant %s: max diff i %.3g v %.3g s %.3g', cases{k, 1}, d(1), d(2), d(3));
    if k == 1, save_case_plot(ta, Xa, tb, Xb, 'v1_vs_v2_plant_full_duty.png', 'Full duty from rest'); end
    if k == 3, save_case_plot(ta, Xa, tb, Xb, 'v1_vs_v2_plant_short_brake.png', 'Short brake from 0.5 m/s at t = 0.5 s'); end
end
% supervisor: the case saved in v1 (p5_scenarios: v_safe 0.40, v_warn 0.20, D and t_lat read from the v1 file)
D_obs = sscanf(get_param('gp36_supervisor/range', 'Expr'), '%f'); t_lat = str2double(get_param('gp36_supervisor/latency', 'DelayTime'));
v_safe = 0.40; v_warn = 0.20; %#ok<NASGU>
q = [v_safe, v_warn, P.n_motors, P.k_m, P.T_f, P.R_m, P.r_w, P.Crr, P.m, P.g, P.Vdrop_1A]; %#ok<NASGU>
x0 = [i_ss; v_safe; 0]; %#ok<NASGU>
a = sim('gp36_supervisor', 'SrcWorkspace', 'current');
b = sim(m2, 'SrcWorkspace', 'current');
[Xa, ta] = xget(a, 'xl'); [Xb, tb] = xget(b, 'xl');
Xb_on_a = interp1(tb, Xb, ta, 'linear', 'extrap');
d = max(abs(Xa - Xb_on_a), [], 1);
Sa = a.get('stl'); Sb = b.get('stl');
res.supervisor = struct('D_obs_m', D_obs, 't_lat_s', t_lat, 'v_safe', v_safe, 'v_warn', v_warn, ...
    'gap_v1_m', D_obs - Xa(end, 3), 'gap_v2_m', D_obs - Xb(end, 3), 'gap_p5_json_m', 0.43046756990248936, ...
    'max_abs_diff_i_A', d(1), 'max_abs_diff_v_mps', d(2), 'max_abs_diff_s_m', d(3), ...
    't_warn_v1', first_t(Sa, 1), 't_warn_v2', first_t(Sb, 1), 't_stop_v1', first_t(Sa, 2), 't_stop_v2', first_t(Sb, 2));
save_case_plot(ta, Xa, tb, Xb, 'v1_vs_v2_supervisor.png', sprintf('Obstacle at %.1f m, latency %.1f s', D_obs, t_lat));
tol = 1e-6;
mx = max([d, cellfun(@(c) max([res.plant.(c).max_abs_diff_i_A, res.plant.(c).max_abs_diff_v_mps, res.plant.(c).max_abs_diff_s_m]), fieldnames(res.plant))']);
res.max_abs_diff_all = mx; res.tolerance = tol; res.pass = mx < tol;
res.rule = 'PASS if every max abs difference (i in A, v in m/s, s in m) between v1 and v2 is below 1e-6 (same equations, same solver)';
fid = fopen(fullfile('results', 'v2_validation.json'), 'w'); fprintf(fid, '%s', jsonencode(res, 'PrettyPrint', true)); fclose(fid);
note('validation pass %d (max diff %.3g)', res.pass, mx);

%% ---------------------------------------------------------------- 4) pictures of every level + block list
shots = {m1, '01_plant_v2_top'; [m1 '/plant'], '02_plant_inside'; [m1 '/plant/Battery 2S'], '03_battery'; ...
         [m1 '/plant/L298N driver'], '04_l298n'; [m1 '/plant/DC motors (electrical)'], '05_motor_electrical'; ...
         [m1 '/plant/Vehicle dynamics'], '06_vehicle_dynamics'; m2, '07_supervisor_v2_top'; ...
         [m2 '/hub (feed-forward)'], '08_hub_feedforward'};
for k = 1:size(shots, 1)
    try
        open_system(shots{k, 1}); drawnow;
        print(['-s' shots{k, 1}], '-dpng', '-r200', fullfile('screens', [shots{k, 2} '.png']));
        note('screen %s ok', shots{k, 2});
    catch e
        note('screen %s FAILED: %s', shots{k, 2}, e.message);
    end
end
try
    sfprint([m2 '/fsm (Stateflow)'], 'png', fullfile(here, 'screens', '09_fsm_stateflow.png')); note('screen 09 ok');
catch e
    note('screen 09 FAILED: %s', e.message);
end
fid = fopen(fullfile('results', 'v2_block_list.csv'), 'w');
fprintf(fid, 'model,path,block_type,main_parameter\n');
for mm = {m1, m2}
    bl = find_system(mm{1}, 'LookUnderMasks', 'all', 'FollowLinks', 'on', 'Type', 'Block');
    for k = 1:numel(bl)
        bt = get_param(bl{k}, 'BlockType'); par = main_param(bl{k}, bt);
        fprintf(fid, '%s,"%s",%s,"%s"\n', mm{1}, strrep(bl{k}, newline, ' '), bt, strrep(par, '"', ''''));
    end
end
fclose(fid);
save_system(m1); save_system(m2);
close_system('gp36_plant', 0); close_system('gp36_supervisor', 0);
fprintf('\nDONE. pass = %d, max difference v1 vs v2 = %.3g\nSee results\\v2_validation.json and screens\\\n', res.pass, mx);
end

% ====================================================================== plant
function plant_subsystem(parent, name, pos)
s = [parent '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', s, 'Position', pos);
Simulink.SubSystem.deleteContents(s);
B(s, 'simulink/Sources/In1', 'duty', [20 40 50 54]);
B(s, 'simulink/Sources/In1', 'mode', [20 200 50 214], 'Port', '2');
B(s, 'simulink/Sources/In1', 'Vbat', [20 100 50 114], 'Port', '3');
B(s, 'simulink/Sources/In1', 'grade', [20 300 50 314], 'Port', '4');
battery(s, 'Battery 2S', [120 60 220 140]);
l298n(s, 'L298N driver', [280 40 380 120]);
motor(s, 'DC motors (electrical)', [440 40 560 200]);
B(s, 'simulink/Math Operations/Gain', 'force at wheels n*k*i over rw', [620 100 740 140], 'Gain', 'P.n_motors*P.k_m/P.r_w');
vehicle(s, 'Vehicle dynamics', [800 100 920 200]);
B(s, 'simulink/Math Operations/Gain', 'wheel speed w = v over rw', [620 240 740 280], 'Gain', '1/P.r_w', 'Orientation', 'left');
B(s, 'simulink/Sinks/Out1', 'i', [1000 40 1030 54]);
B(s, 'simulink/Sinks/Out1', 'v', [1000 120 1030 134], 'Port', '2');
B(s, 'simulink/Sinks/Out1', 's', [1000 180 1030 194], 'Port', '3');
L(s, 'duty/1', 'Battery 2S/2', 'duty'); L(s, 'Vbat/1', 'Battery 2S/3', 'Vbat [V]');
L(s, 'Battery 2S/1', 'L298N driver/1', 'Vterm [V]'); L(s, 'duty/1', 'L298N driver/2', '');
L(s, 'L298N driver/1', 'DC motors (electrical)/1', 'Vm [V]'); L(s, 'mode/1', 'DC motors (electrical)/2', 'mode');
L(s, 'wheel speed w = v over rw/1', 'DC motors (electrical)/3', 'w [rad/s]');
L(s, 'DC motors (electrical)/1', 'force at wheels n*k*i over rw/1', 'i [A]');
L(s, 'DC motors (electrical)/1', 'Battery 2S/1', ''); L(s, 'DC motors (electrical)/1', 'i/1', '');
L(s, 'force at wheels n*k*i over rw/1', 'Vehicle dynamics/1', 'Fm [N]'); L(s, 'grade/1', 'Vehicle dynamics/2', 'grade');
L(s, 'Vehicle dynamics/1', 'wheel speed w = v over rw/1', 'v [m/s]'); L(s, 'Vehicle dynamics/1', 'v/1', '');
L(s, 'Vehicle dynamics/2', 's/1', 's [m]');
arrange(s);
annot(s, sprintf(['PLANT (small lab car): battery -> L298N -> DC gear motors -> wheels -> car mass.\n' ...
    'States: i (motor current), v (speed), s (distance). Same equations as v1 gp36_deriv.m.']));
end

function battery(parent, name, pos)
s = [parent '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', s, 'Position', pos); Simulink.SubSystem.deleteContents(s);
B(s, 'simulink/Sources/In1', 'i', [20 40 50 54]);
B(s, 'simulink/Sources/In1', 'duty', [20 100 50 114], 'Port', '2');
B(s, 'simulink/Sources/In1', 'Vbat', [20 180 50 194], 'Port', '3');
B(s, 'simulink/Math Operations/Abs', '|i|', [100 30 130 60]);
B(s, 'simulink/Math Operations/Abs', '|duty|', [100 90 130 120]);
B(s, 'simulink/Math Operations/Product', 'average current factor', [180 50 210 110]);
B(s, 'simulink/Math Operations/Gain', 'voltage drop n*Rbatt', [260 60 370 100], 'Gain', 'P.n_motors*P.R_batt');
B(s, 'simulink/Math Operations/Sum', 'Vterm = Vbat - drop', [420 100 450 160], 'Inputs', '+-', 'IconShape', 'rectangular');
B(s, 'simulink/Sinks/Out1', 'Vterm', [500 120 530 134]);
L(s, '|i|/1', 'average current factor/1', ''); L(s, '|duty|/1', 'average current factor/2', '');
L(s, 'i/1', '|i|/1', 'i [A]'); L(s, 'duty/1', '|duty|/1', 'duty');
L(s, 'average current factor/1', 'voltage drop n*Rbatt/1', '|i||duty| [A]');
L(s, 'Vbat/1', 'Vterm = Vbat - drop/1', 'Vbat [V]'); L(s, 'voltage drop n*Rbatt/1', 'Vterm = Vbat - drop/2', 'drop [V]');
L(s, 'Vterm = Vbat - drop/1', 'Vterm/1', 'Vterm [V]');
arrange(s);
annot(s, sprintf('BATTERY 2S 18650: Vterm = Vbat - Rbatt * n * |i| * |duty|\n(internal resistance sag; Rbatt = 0.2 ohm, n = 4 motors)'));
end

function l298n(parent, name, pos)
s = [parent '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', s, 'Position', pos); Simulink.SubSystem.deleteContents(s);
B(s, 'simulink/Sources/In1', 'Vterm', [20 40 50 54]);
B(s, 'simulink/Sources/In1', 'duty', [20 140 50 154], 'Port', '2');
B(s, 'simulink/Sources/Constant', 'L298N drop', [20 80 80 110], 'Value', 'P.Vdrop_1A');
B(s, 'simulink/Math Operations/Sum', 'Vterm - drop', [130 40 160 100], 'Inputs', '+-', 'IconShape', 'rectangular');
B(s, 'simulink/Sources/Constant', 'zero', [130 120 160 140], 'Value', '0');
B(s, 'simulink/Math Operations/MinMax', 'not below 0', [210 50 250 130], 'Function', 'max', 'Inputs', '2');
B(s, 'simulink/Math Operations/Product', 'PWM average Vm = duty*V', [300 60 340 160]);
B(s, 'simulink/Sinks/Out1', 'Vm', [400 100 430 114]);
L(s, 'Vterm/1', 'Vterm - drop/1', 'Vterm [V]'); L(s, 'L298N drop/1', 'Vterm - drop/2', '1.8 V');
L(s, 'Vterm - drop/1', 'not below 0/1', ''); L(s, 'zero/1', 'not below 0/2', '');
L(s, 'not below 0/1', 'PWM average Vm = duty*V/1', 'V available [V]'); L(s, 'duty/1', 'PWM average Vm = duty*V/2', 'duty');
L(s, 'PWM average Vm = duty*V/1', 'Vm/1', 'Vm [V]');
arrange(s);
annot(s, sprintf('L298N (average PWM model): Vm = duty * max(Vterm - Vdrop, 0)\nVdrop = 1.8 V (ST L298 datasheet at 1 A); sign of duty = direction'));
end

function motor(parent, name, pos)
s = [parent '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', s, 'Position', pos); Simulink.SubSystem.deleteContents(s);
B(s, 'simulink/Sources/In1', 'Vm', [20 40 50 54]);
B(s, 'simulink/Sources/In1', 'mode', [20 300 50 314], 'Port', '2');
B(s, 'simulink/Sources/In1', 'w', [20 160 50 174], 'Port', '3');
B(s, 'simulink/Math Operations/Gain', 'back-EMF k*w', [100 150 180 190], 'Gain', 'P.k_m');
B(s, 'simulink/Math Operations/Gain', 'resistance drop R*i', [100 90 180 130], 'Gain', 'P.R_m', 'Orientation', 'left');
B(s, 'simulink/Math Operations/Sum', 'drive: Vm - R*i - k*w', [240 40 270 140], 'Inputs', '+--', 'IconShape', 'rectangular');
B(s, 'simulink/Math Operations/Gain', 'drive: divide by L', [320 70 400 110], 'Gain', '1/P.L_m');
B(s, 'simulink/Math Operations/Gain', 'brake: -(R+Rsw)*i', [100 220 180 260], 'Gain', '-(P.R_m+P.R_sw)', 'Orientation', 'left');
B(s, 'simulink/Math Operations/Sum', 'brake: -(R+Rsw)i - k*w', [240 200 270 260], 'Inputs', '+-', 'IconShape', 'rectangular');
B(s, 'simulink/Math Operations/Gain', 'brake: divide by L', [320 210 400 250], 'Gain', '1/P.L_m');
B(s, 'simulink/Math Operations/Gain', 'coast: current dies in 1 ms', [320 140 400 180], 'Gain', '-1/1e-3', 'Orientation', 'left');
B(s, 'simulink/Signal Routing/Multiport Switch', 'select by mode', [460 60 500 280], 'Inputs', '3', 'DataPortOrder', 'Zero-based contiguous');
B(s, 'simulink/Continuous/Integrator', 'current i', [560 150 600 190], 'InitialCondition', 'x0(1)');
B(s, 'simulink/Sinks/Out1', 'i', [660 160 690 174]);
L(s, 'Vm/1', 'drive: Vm - R*i - k*w/1', 'Vm [V]');
L(s, 'w/1', 'back-EMF k*w/1', 'w [rad/s]');
L(s, 'back-EMF k*w/1', 'drive: Vm - R*i - k*w/3', 'k*w [V]'); L(s, 'back-EMF k*w/1', 'brake: -(R+Rsw)i - k*w/2', '');
L(s, 'resistance drop R*i/1', 'drive: Vm - R*i - k*w/2', 'R*i [V]');
L(s, 'drive: Vm - R*i - k*w/1', 'drive: divide by L/1', '');
L(s, 'brake: -(R+Rsw)*i/1', 'brake: -(R+Rsw)i - k*w/1', '');
L(s, 'brake: -(R+Rsw)i - k*w/1', 'brake: divide by L/1', '');
L(s, 'mode/1', 'select by mode/1', 'mode');
L(s, 'drive: divide by L/1', 'select by mode/2', 'di/dt drive'); L(s, 'coast: current dies in 1 ms/1', 'select by mode/3', 'di/dt coast');
L(s, 'brake: divide by L/1', 'select by mode/4', 'di/dt brake');
L(s, 'select by mode/1', 'current i/1', 'di/dt [A/s]');
L(s, 'current i/1', 'i/1', 'i [A]'); L(s, 'current i/1', 'resistance drop R*i/1', '');
L(s, 'current i/1', 'brake: -(R+Rsw)*i/1', ''); L(s, 'current i/1', 'coast: current dies in 1 ms/1', '');
arrange(s);
annot(s, sprintf(['DC GEAR MOTOR (per motor, TT 1:48 class, constants at the output shaft):\n' ...
    'mode 0 drive:  L di/dt = Vm - R i - k w\nmode 1 coast:  bridge off, current decays in about 1 ms\n' ...
    'mode 2 short brake:  L di/dt = -(R + Rsw) i - k w\nR = 4.0 ohm, k = 0.205 V.s/rad, L = 2 mH (assumed)']));
end

function vehicle(parent, name, pos)
s = [parent '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', s, 'Position', pos); Simulink.SubSystem.deleteContents(s);
B(s, 'simulink/Sources/In1', 'Fm', [20 40 50 54]);
B(s, 'simulink/Sources/In1', 'grade', [20 400 50 414], 'Port', '2');
B(s, 'simulink/User-Defined Functions/Fcn', 'sin(slope angle)', [100 390 200 420], 'Expr', 'u(1)/sqrt(1+u(1)^2)');
B(s, 'simulink/Math Operations/Gain', 'gravity force m*g*sin', [240 390 330 420], 'Gain', 'P.m*P.g');
B(s, 'simulink/Discontinuities/Saturation', 'tyre grip limit', [100 30 160 70], 'UpperLimit', 'P.mu*P.m*P.g', 'LowerLimit', '-P.mu*P.m*P.g');
B(s, 'simulink/Math Operations/Sum', 'Fm_lim - Fg', [220 30 250 70], 'Inputs', '+-', 'IconShape', 'rectangular');
B(s, 'simulink/Math Operations/Abs', '|Fm_lim - Fg|', [280 35 310 65]);
B(s, 'simulink/Sources/Constant', 'static friction Fdrv+Frr', [280 90 380 110], 'Value', 'P.n_motors*P.T_f/P.r_w + P.Crr*P.m*P.g');
B(s, 'simulink/Logic and Bit Operations/Relational Operator', 'force too small', [420 40 450 100], 'Operator', '<=');
B(s, 'simulink/Math Operations/Abs', '|v|', [280 140 310 170]);
B(s, 'simulink/Sources/Constant', 'v almost 0 (2 mm per s)', [280 180 360 200], 'Value', '2e-3');
B(s, 'simulink/Logic and Bit Operations/Relational Operator', 'standing', [420 140 450 200], 'Operator', '<');
B(s, 'simulink/Logic and Bit Operations/Logical Operator', 'stuck', [500 80 530 160], 'Operator', 'AND');
B(s, 'simulink/Math Operations/Sign', 'sign(v)', [280 240 310 270]);
B(s, 'simulink/Math Operations/Sum', 'Fm - Fg', [220 300 250 340], 'Inputs', '+-', 'IconShape', 'rectangular');
B(s, 'simulink/Math Operations/Sign', 'sign(Fm - Fg)', [280 300 310 330]);
B(s, 'simulink/Signal Routing/Switch', 'direction sv', [360 240 400 330], 'Criteria', 'u2 ~= 0');
B(s, 'simulink/Math Operations/Gain', 'drivetrain friction Fdrv*sv', [440 250 540 280], 'Gain', 'P.n_motors*P.T_f/P.r_w');
B(s, 'simulink/Math Operations/Sum', 'Fm - Fdrv*sv', [580 200 610 260], 'Inputs', '+-', 'IconShape', 'rectangular');
B(s, 'simulink/Discontinuities/Saturation', 'Ftrac grip limit', [640 210 700 250], 'UpperLimit', 'P.mu*P.m*P.g', 'LowerLimit', '-P.mu*P.m*P.g');
B(s, 'simulink/Math Operations/Gain', 'rolling resistance Frr*sv', [440 300 540 330], 'Gain', 'P.Crr*P.m*P.g');
B(s, 'simulink/Math Operations/Sum', 'net force', [740 220 770 340], 'Inputs', '+--', 'IconShape', 'rectangular');
B(s, 'simulink/Math Operations/Gain', 'divide by m_eq', [800 260 880 300], 'Gain', '1/(P.m*(1+P.J_wheel_eq))');
B(s, 'simulink/Math Operations/Gain', 'hold at 0', [580 140 660 170], 'Gain', '-1/1e-3');
B(s, 'simulink/Signal Routing/Switch', 'stuck or moving', [920 140 960 300], 'Criteria', 'u2 ~= 0');
B(s, 'simulink/Continuous/Integrator', 'speed v', [1000 200 1040 240], 'InitialCondition', 'x0(2)');
B(s, 'simulink/Continuous/Integrator', 'distance s', [1080 300 1120 340], 'InitialCondition', 'x0(3)');
B(s, 'simulink/Sinks/Out1', 'v', [1160 210 1190 224]);
B(s, 'simulink/Sinks/Out1', 's', [1160 310 1190 324], 'Port', '2');
L(s, 'Fm/1', 'tyre grip limit/1', 'Fm [N]'); L(s, 'tyre grip limit/1', 'Fm_lim - Fg/1', '');
L(s, 'grade/1', 'sin(slope angle)/1', 'grade'); L(s, 'sin(slope angle)/1', 'gravity force m*g*sin/1', '');
L(s, 'gravity force m*g*sin/1', 'Fm_lim - Fg/2', 'Fg [N]');
L(s, 'Fm_lim - Fg/1', '|Fm_lim - Fg|/1', ''); L(s, '|Fm_lim - Fg|/1', 'force too small/1', '');
L(s, 'static friction Fdrv+Frr/1', 'force too small/2', '');
L(s, '|v|/1', 'standing/1', ''); L(s, 'v almost 0 (2 mm per s)/1', 'standing/2', '');
L(s, 'force too small/1', 'stuck/1', ''); L(s, 'standing/1', 'stuck/2', '');
L(s, 'Fm/1', 'Fm - Fg/1', ''); L(s, 'gravity force m*g*sin/1', 'Fm - Fg/2', '');
L(s, 'Fm - Fg/1', 'sign(Fm - Fg)/1', '');
L(s, 'sign(v)/1', 'direction sv/1', ''); L(s, 'sign(Fm - Fg)/1', 'direction sv/3', '');
L(s, 'direction sv/1', 'drivetrain friction Fdrv*sv/1', 'sv'); L(s, 'direction sv/1', 'rolling resistance Frr*sv/1', '');
L(s, 'Fm/1', 'Fm - Fdrv*sv/1', ''); L(s, 'drivetrain friction Fdrv*sv/1', 'Fm - Fdrv*sv/2', '');
L(s, 'Fm - Fdrv*sv/1', 'Ftrac grip limit/1', ''); L(s, 'Ftrac grip limit/1', 'net force/1', 'Ftrac [N]');
L(s, 'gravity force m*g*sin/1', 'net force/2', ''); L(s, 'rolling resistance Frr*sv/1', 'net force/3', 'Frr*sv [N]');
L(s, 'net force/1', 'divide by m_eq/1', 'F net [N]');
L(s, 'hold at 0/1', 'stuck or moving/1', ''); L(s, 'stuck/1', 'stuck or moving/2', 'stuck');
L(s, 'divide by m_eq/1', 'stuck or moving/3', 'dv/dt moving');
L(s, 'stuck or moving/1', 'speed v/1', 'dv/dt [m/s2]');
L(s, 'speed v/1', 'v/1', 'v [m/s]'); L(s, 'speed v/1', 'distance s/1', '');
L(s, 'speed v/1', '|v|/1', ''); L(s, 'speed v/1', 'sign(v)/1', ''); L(s, 'speed v/1', 'direction sv/2', '');
L(s, 'speed v/1', 'hold at 0/1', '');
L(s, 'distance s/1', 's/1', 's [m]');
arrange(s);
annot(s, sprintf(['CAR LONGITUDINAL DYNAMICS:  m_eq dv/dt = Ftrac - Fg - Frr*sv ,  ds/dt = v\n' ...
    'Ftrac = Fm - Fdrv*sv limited by tyre grip mu*m*g ;  Fg = m g sin(slope)\n' ...
    'stuck (static friction): if |v| < 2 mm/s and the motor force cannot beat Fdrv + Frr, the car stays at rest\n' ...
    'm = 1.602 kg (car 1.0 assumed + pod 0.602), Crr = 0.07, mu = 0.6, m_eq = 1.05 m']));
end

% ====================================================================== hub (feed-forward, same as v1 hub)
function hub_subsystem(parent, name, pos)
s = [parent '/' name];
add_block('simulink/Ports & Subsystems/Subsystem', s, 'Position', pos); Simulink.SubSystem.deleteContents(s);
B(s, 'simulink/Sources/In1', 'st', [20 40 50 54]);
B(s, 'simulink/Sources/In1', 'Vbat', [20 260 50 274], 'Port', '2');
B(s, 'simulink/Sources/Constant', 'v_safe', [100 20 160 40], 'Value', 'v_safe');
B(s, 'simulink/Sources/Constant', 'v_warn', [100 90 160 110], 'Value', 'v_warn');
B(s, 'simulink/Signal Routing/Switch', 'speed command vref', [220 30 260 110], 'Criteria', 'u2 > Threshold', 'Threshold', '0.5');
B(s, 'simulink/Math Operations/Gain', 'back-EMF at vref k*vref over rw', [300 50 400 90], 'Gain', 'P.k_m/P.r_w');
B(s, 'simulink/Sources/Constant', 'R*i needed for friction', [300 120 400 140], 'Value', 'P.R_m*(P.n_motors*P.T_f/P.r_w + P.Crr*P.m*P.g)*P.r_w/(P.n_motors*P.k_m)');
B(s, 'simulink/Math Operations/Sum', 'Vm needed', [440 60 470 130], 'Inputs', '++', 'IconShape', 'rectangular');
B(s, 'simulink/Sources/Constant', 'L298N drop', [100 300 160 320], 'Value', 'P.Vdrop_1A');
B(s, 'simulink/Math Operations/Sum', 'Vbat - drop', [220 250 250 310], 'Inputs', '+-', 'IconShape', 'rectangular');
B(s, 'simulink/Sources/Constant', '0.1 V floor', [220 330 270 350], 'Value', '0.1');
B(s, 'simulink/Math Operations/MinMax', 'at least 0.1 V', [300 260 340 340], 'Function', 'max', 'Inputs', '2');
B(s, 'simulink/Math Operations/Product', 'duty = Vm over V', [520 120 560 280], 'Inputs', '*/');
B(s, 'simulink/Sources/Constant', 'duty 0', [520 20 560 40], 'Value', '0');
B(s, 'simulink/Signal Routing/Switch', 'STOP -> duty 0', [620 30 660 200], 'Criteria', 'u2 > Threshold', 'Threshold', '1.5');
B(s, 'simulink/Sources/Constant', 'mode 2 short brake', [520 330 600 350], 'Value', '2');
B(s, 'simulink/Sources/Constant', 'mode 0 drive', [520 400 600 420], 'Value', '0');
B(s, 'simulink/Signal Routing/Switch', 'STOP -> brake', [620 320 660 420], 'Criteria', 'u2 > Threshold', 'Threshold', '1.5');
B(s, 'simulink/Sinks/Out1', 'duty', [720 110 750 124]);
B(s, 'simulink/Sinks/Out1', 'mode', [720 360 750 374], 'Port', '2');
L(s, 'v_warn/1', 'speed command vref/1', ''); L(s, 'st/1', 'speed command vref/2', 'st'); L(s, 'v_safe/1', 'speed command vref/3', '');
L(s, 'speed command vref/1', 'back-EMF at vref k*vref over rw/1', 'vref [m/s]');
L(s, 'back-EMF at vref k*vref over rw/1', 'Vm needed/1', ''); L(s, 'R*i needed for friction/1', 'Vm needed/2', '');
L(s, 'Vbat/1', 'Vbat - drop/1', 'Vbat [V]'); L(s, 'L298N drop/1', 'Vbat - drop/2', '');
L(s, 'Vbat - drop/1', 'at least 0.1 V/1', ''); L(s, '0.1 V floor/1', 'at least 0.1 V/2', '');
L(s, 'Vm needed/1', 'duty = Vm over V/1', 'Vm [V]'); L(s, 'at least 0.1 V/1', 'duty = Vm over V/2', 'V [V]');
L(s, 'duty 0/1', 'STOP -> duty 0/1', ''); L(s, 'st/1', 'STOP -> duty 0/2', ''); L(s, 'duty = Vm over V/1', 'STOP -> duty 0/3', 'duty ff');
L(s, 'mode 2 short brake/1', 'STOP -> brake/1', ''); L(s, 'st/1', 'STOP -> brake/2', ''); L(s, 'mode 0 drive/1', 'STOP -> brake/3', '');
L(s, 'STOP -> duty 0/1', 'duty/1', 'duty'); L(s, 'STOP -> brake/1', 'mode/1', 'mode');
arrange(s);
annot(s, sprintf(['HUB (ESP32 DevKit) - model used in v1 and v2: FEED-FORWARD, no feedback.\n' ...
    'vref = v_safe (SAFE) or v_warn (WARNING); duty = (R*i_friction + k*vref/rw) / (Vbat - 1.8 V)\n' ...
    'STOP: duty 0 and short brake (mode 2). The firmware speed PI (speed_pi.h / pi_step.m) is NOT in this model.']));
end

% ====================================================================== helpers
function B(sys, lib, name, pos, varargin)
add_block(lib, [sys '/' name], 'Position', pos, varargin{:});
end

function L(sys, a, b, label)
h = add_line(sys, a, b, 'autorouting', 'smart');
if nargin > 3 && ~isempty(label), set_param(h, 'Name', label); end
end

function arrange(sys)
try, Simulink.BlockDiagram.arrangeSystem(sys); catch, end %#ok<NOCOM>
end

function annot(sys, txt)
% equation note above the blocks (after arrangeSystem, so it is not moved)
try
    bl = find_system(sys, 'SearchDepth', 1, 'Type', 'Block'); bl = bl(~strcmp(bl, sys));
    pos = cell2mat(get_param(bl, 'Position'));
    nl = numel(strfind(txt, newline)) + 1;
    a = Simulink.Annotation([sys '/note']);
    a.Text = txt; a.FontSize = 12;
    a.Position = [min(pos(:, 1)), min(pos(:, 2)) - 20 - 18 * nl, min(pos(:, 1)) + 700, min(pos(:, 2)) - 20];
catch e
    warning('annotation in %s failed: %s', sys, e.message);
end
end

function [X, t] = xget(so, name)
S = so.get(name); X = S.signals.values; if ndims(X) == 3, X = squeeze(X)'; end; t = S.time;
end

function t = first_t(S, val)
v = S.signals.values(:); k = find(v == val, 1); if isempty(k), t = NaN; else, t = S.time(k); end
end

function par = main_param(b, bt)
names = {'Gain', 'Value', 'Expr', 'Operator', 'Criteria', 'Threshold', 'InitialCondition', 'UpperLimit', 'Inputs', 'DelayTime', 'Function'};
par = '';
for k = 1:numel(names)
    try, v = get_param(b, names{k}); if ischar(v) && ~isempty(v), par = [par names{k} '=' v '; ']; end, catch, end %#ok<NOCOM,AGROW>
end
if ~isempty(par), par = par(1:end - 2); end
if ~any(strcmp(bt, {'Gain', 'Constant', 'Fcn', 'Sum', 'RelationalOperator', 'Logic', 'Switch', 'Integrator', 'Saturate', ...
        'MinMax', 'TransportDelay', 'MultiPortSwitch', 'Rounding', 'Product'})), par = ''; end
end

function save_case_plot(ta, Xa, tb, Xb, file, ttl)
f = figure('Visible', 'off', 'Position', [100 100 900 600]);
lab = {'motor current i [A]', 'speed v [m/s]', 'distance s [m]'};
for k = 1:3
    subplot(3, 1, k); plot(ta, Xa(:, k), 'LineWidth', 2.5, 'Color', [0.75 0.75 0.75]); hold on;
    plot(tb, Xb(:, k), '--', 'LineWidth', 1.2, 'Color', [0 0.3 0.7]); grid on; ylabel(lab{k});
    if k == 1, title([ttl ' - v1 (grey) and v2 blocks (blue dashed), SIMULATED']); end
end
xlabel('time [s]');
exportgraphics(f, fullfile('screens', file), 'Resolution', 150); close(f);
end
