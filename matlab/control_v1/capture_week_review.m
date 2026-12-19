% capture_week_review - saves screenshots of the MATLAB work for the weekly review (SIMULATED results).
% Run from MATLAB:  cd('C:\Users\ahmed\Desktop\GP36_AI\matlab\control_v1'); capture_week_review
% Output: GP36_AI\UPLOAD_DRIVE_2026-11-29\4_control_MATLAB\screens\*.png
here = fileparts(mfilename('fullpath')); cd(here);
outdir = fullfile(here, '..', '..', 'UPLOAD_DRIVE_2026-11-29', '4_control_MATLAB', 'screens');
if ~exist(outdir, 'dir'), mkdir(outdir); end
ok = {}; bad = {};
% 1) Simulink plant diagram
try
    load_system('gp36_plant'); open_system('gp36_plant');
    print('-sgp36_plant', '-dpng', '-r200', fullfile(outdir, '01_simulink_plant_diagram.png')); ok{end+1} = '01 plant diagram';
catch e, bad{end+1} = ['01 plant diagram: ' e.message]; end
% 2) Stateflow supervisor (chart and top level)
try
    load_system('gp36_supervisor'); open_system('gp36_supervisor');
    print('-sgp36_supervisor', '-dpng', '-r200', fullfile(outdir, '02_stateflow_top.png')); ok{end+1} = '02 supervisor top';
catch e, bad{end+1} = ['02 supervisor top: ' e.message]; end
try
    sfprint('gp36_supervisor/fsm', 'png', fullfile(outdir, '03_stateflow_chart.png')); ok{end+1} = '03 stateflow chart';
catch e
    try
        open_system('gp36_supervisor/fsm'); print('-sgp36_supervisor/fsm', '-dpng', '-r200', fullfile(outdir, '03_stateflow_chart.png')); ok{end+1} = '03 stateflow chart (print)';
    catch e2, bad{end+1} = ['03 stateflow chart: ' e2.message]; end
end
% 3) live demos
try
    demo_plant; exportgraphics(gcf, fullfile(outdir, '04_demo_plant_brake_vs_coast.png'), 'Resolution', 150); ok{end+1} = '04 demo_plant';
catch e, bad{end+1} = ['04 demo_plant: ' e.message]; end
try
    demo_meeting(0.3); exportgraphics(gcf, fullfile(outdir, '05_demo_obstacle_latency_0p3.png'), 'Resolution', 150); ok{end+1} = '05 demo 0.3 s';
catch e, bad{end+1} = ['05 demo 0.3: ' e.message]; end
try
    demo_meeting(0.8); exportgraphics(gcf, fullfile(outdir, '06_demo_obstacle_latency_0p8.png'), 'Resolution', 150); ok{end+1} = '06 demo 0.8 s';
catch e, bad{end+1} = ['06 demo 0.8: ' e.message]; end
% 4) saved study figures
figs = {'p2_stopping_distance', 'p2_max_speed_vs_latency', 'p4_pi_step_disturbance', 'p4_loop_margins', 'p6_tornado', 'p8_sysid_test'};
for k = 1:numel(figs)
    try
        f = openfig(fullfile('figs', [figs{k} '.fig']), 'invisible');
        exportgraphics(f, fullfile(outdir, sprintf('%02d_%s.png', 6 + k, figs{k})), 'Resolution', 150); close(f); ok{end+1} = figs{k};
    catch e, bad{end+1} = [figs{k} ': ' e.message]; end
end
fprintf('\nSaved %d screenshots to %s\n', numel(ok), outdir); fprintf('  OK: %s\n', ok{:});
if ~isempty(bad), fprintf('  FAILED:\n'); fprintf('   - %s\n', bad{:}); end
