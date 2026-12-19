function [P, T] = params(set)
%PARAMS GP36 control study parameter set with value, unit and source (P1).
%   [P, T] = params('small')  small lab car (4WD, TT-class DC gear motors, L298N on the car)
%   [P, T] = params('big')    big steel tube-frame car (chain drive; motor NOT identified -> illustrative only)
%   P: struct of values (SI units). T: table(name, value, unit, source) for the report.
%   Every value is either sourced (file / datasheet / web page) or tagged ASSUMED. Nothing here is measured on a car.
if nargin < 1, set = 'small'; end
rows = {};
    function add(name, value, unit, source)
        P.(name) = value;
        rows(end + 1, :) = {name, value, unit, source}; %#ok<AGROW>
    end
P = struct();
g = 9.81;
add('g', g, 'm/s^2', 'standard gravity');
% ---- battery (2S 18650, pod and small car share the class; the car battery is not identified)
add('V_full', 8.4, 'V', 'project outline / WIRING_v2: 2S, 8.4 V full');
add('V_nom', 7.4, 'V', 'project outline: 2S 7.4 V nominal');
add('V_low', 6.6, 'V', 'prompt P4 disturbance case (3.3 V per cell)');
add('R_cell', 0.100, 'ohm', 'Samsung ICR18650-26J spec v2.0: initial impedance <= 100 mOhm (AC 1 kHz); 2020 rev <= 35 mOhm');
add('R_batt', 2 * 0.100, 'ohm', '2 cells in series (upper bound from R_cell)');
% ---- L298N (ST L298 datasheet)
add('Vdrop_1A', 1.80, 'V', 'ST L298 datasheet: total drop at IL = 1 A, 1.80 V (typ; 3.2 V max)');
add('Vdrop_2A_max', 4.9, 'V', 'ST L298 datasheet: total drop at IL = 2 A, 4.9 V max');
add('I_ch_max', 2.0, 'A', 'ST L298 datasheet: DC output current per channel 2 A');
add('Vs_max', 46, 'V', 'ST L298 datasheet: supply up to 46 V');
add('pwm_hz', 1000, 'Hz', 'firmware esp32_devkit_hub.ino ledcAttach(pin, 1000, 8)');
add('MAX_PWM', 200, 'count/255', 'firmware config.h MAX_PWM 200 (bench cap)');
add('d_max', 200 / 255, '-', 'MAX_PWM / 255');
add('R_sw', 0.5, 'ohm', 'ASSUMED: equivalent switch resistance in short-brake (both low-side transistors); L298 gives only saturation voltages');
% ---- control / hub
add('Ts', 0.02, 's', 'ASSUMED controller period = firmware STATUS_PERIOD_MS 20 ms (config.h)');
add('cmd_timeout', 0.300, 's', 'firmware config.h CMD_TIMEOUT_MS 300 (LINK_LOST)');
add('hb_period', 0.050, 's', 'hardware/laptop/hub_link.py heartbeat 20 Hz');
add('t_sw_p95', 0.04896, 's', 'review/stage56_checks/latency_2026-11-20.md: detector + FSM p95 48.96 ms (laptop only, NOT end-to-end)');
add('t_A2', 0.300, 's', 'ACCEPTANCE_TEST_PROTOCOLS_v2_FROZEN.md A2: end-to-end p95 <= 300 ms (target, not measured)');
add('range_warn', 2.0, 'm', 'perception/fsm.py range_warn_m 2.0 (placeholder, unchanged)');
add('range_stop', 0.5, 'm', 'perception/fsm.py range_stop_m 0.5 (placeholder, unchanged)');
add('v_limit', 1.0, 'm/s', 'PDS R10: speed up to 1 m/s');
add('margin', 0.10, 'm', 'ASSUMED stopping margin to the obstacle (proposal)');
switch set
    case 'small'
        % TT gear motor class (Adafruit 3777, 1:48), measured by Adafruit at 6 V: 250 rpm no-load at 160 mA, stall 1.5 A.
        add('n_motors', 4, '-', 'outline: four-wheel-drive lab car (2 motors in parallel per L298N channel, ASSUMED wiring)');
        add('motor_V', 6.0, 'V', 'Adafruit 3777 rated 3-6 V');
        add('w0_6V', 250 * 2 * pi / 60, 'rad/s', 'Adafruit 3777 measurement: 250 rpm no-load at 6 V (output shaft)');
        add('I0_6V', 0.160, 'A', 'Adafruit 3777: 160 mA no-load at 6 V');
        add('Istall_6V', 1.5, 'A', 'Adafruit 3777: 1.5 A stall at 6 V');
        add('R_m', 6.0 / 1.5, 'ohm', 'derived: 6 V / 1.5 A (3 V point gives 2.7 ohm; swept)');
        add('k_m', (6.0 - 0.160 * (6.0 / 1.5)) / (250 * 2 * pi / 60), 'V.s/rad = N.m/A', 'derived at the OUTPUT shaft: (6 - 0.16*4)/26.18 (includes the 1:48 gear)');
        add('T_f', ((6.0 - 0.160 * 4) / (250 * 2 * pi / 60)) * 0.160, 'N.m', 'derived: k_m * I0 = gear + bearing friction per motor at the output shaft');
        add('L_m', 2e-3, 'H', 'ASSUMED armature inductance (not found); tau_e << tau_m so it barely matters');
        add('gear', 48, '-', 'Adafruit 3777: 1:48 (constants above are already output-shaft referred)');
        add('stall_torque_spec', 0.8 * 9.81 / 100, 'N.m', 'TT spec sheet (via Adafruit page): 0.8 kg.cm at 6 V; ideal model gives k_m*(1.5-0.16) - mismatch, see report');
        add('r_w', 0.0325, 'm', 'ASSUMED: 65 mm TT robot wheel (common size; lab car wheels not measured)');
        add('m_car', 1.0, 'kg', 'ASSUMED lab car mass (not weighed); swept 0.6-1.6');
        add('m_pod', 0.602, 'kg', 'hardware/cad_v5_1/out/v5_1_report.json known-items upper bound 602.0 g (R11 limit 1 kg)');
        add('m', 1.0 + 0.602, 'kg', 'm_car + m_pod');
        add('J_wheel_eq', 0.05, '-', 'ASSUMED: rotating inertia adds 5 % equivalent mass');
        add('Crr', 0.07, '-', 'CasterHQ rolling resistance sheet: soft rubber 70A 0.06-0.08 on polished concrete (swept 0.02-0.10)');
        add('mu', 0.6, '-', 'Engineering ToolBox: rubber on dry concrete 0.6-0.85 (lower bound used; indoor tile not found)');
        add('N_slots', 20, 'pulses/rev', 'ASSUMED: common 20-slot encoder disc for LM393 speed sensors (not delivered)');
    case 'big'
        add('n_motors', 1, '-', 'video 2026-11-23: chain drive (one motor ASSUMED)');
        add('m', 30, 'kg', 'ASSUMED steel tube-frame car + pod (not weighed); swept 15-50');
        add('r_w', 0.10, 'm', 'ASSUMED wheel radius (not measured)');
        add('Crr', 0.02, '-', 'ASSUMED (pneumatic/hard wheel range; CasterHQ lists 0.01-0.08 for casters)');
        add('mu', 0.6, '-', 'Engineering ToolBox: rubber on dry concrete 0.6-0.85 (lower bound)');
        add('a_brake_motor', 1.5, 'm/s^2', 'ASSUMED motor-limited braking deceleration (motor/driver unknown); swept 0.5-5');
        add('J_wheel_eq', 0.05, '-', 'ASSUMED');
        add('note_L298N', NaN, '-', 'L298N 2 A per channel is almost certainly insufficient for a car of this size: driver must be chosen per motor');
    otherwise
        error('unknown set %s', set);
end
T = cell2table(rows, 'VariableNames', {'name', 'value', 'unit', 'source'});
end
