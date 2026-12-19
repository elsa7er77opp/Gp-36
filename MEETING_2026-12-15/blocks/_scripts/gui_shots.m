function gui_shots()
%GUI_SHOTS  Screenshots of the INSIDE of the v1 blocks (MATLAB desktop session, read only).
%   Opens each MATLAB Function block, the Stateflow chart, gp36_deriv.m and the block dialogs, and captures
%   the window with shot_window.ps1. Models are closed WITHOUT saving; cache goes to tempdir.
%   Run: matlab -logfile <log> -r "addpath('<this folder>'); try, gui_shots; catch e, disp(getReport(e)); end; exit"
root = 'C:\Users\ahmed\Desktop\GP36_AI';
v1   = fullfile(root, 'matlab', 'control_v1');
out  = fullfile(root, 'MEETING_2026-12-15', 'blocks');
ps   = fullfile(out, '_scripts', 'shot_window.ps1');
cache = fullfile(tempdir, 'gp36_blocks_cache'); if ~exist(cache, 'dir'), mkdir(cache); end
Simulink.fileGenControl('set', 'CacheFolder', cache, 'CodeGenFolder', cache);
addpath(v1); cd(out);
lg = fopen(fullfile(out, 'gui_shots_log.txt'), 'w'); c0 = onCleanup(@() fclose(lg));
fprintf(lg, 'gui_shots %s  MATLAB %s\n', datestr(now, 31), version); %#ok<DATST,TNOW1>
try   % bigger code font for this session only (TemporaryValue is not saved)
    s = settings; s.matlab.fonts.codefont.Size.TemporaryValue = 16;
    fprintf(lg, 'code font size (temporary) = 16\n');
catch e, fprintf(lg, 'font size not set: %s\n', e.message);
end
load_system(fullfile(v1, 'gp36_plant.slx')); load_system(fullfile(v1, 'gp36_supervisor.slx'));

%% 1b MATLAB Function blocks (editor view of the code)
fb = {'gp36_plant/plant',      'gp36_plant',      '04_editor_gp36_plant__plant.png';
      'gp36_supervisor/plant', 'gp36_supervisor', '05_editor_gp36_supervisor__plant.png';
      'gp36_supervisor/hub',   'gp36_supervisor', '06_editor_gp36_supervisor__hub.png'};
for k = 1:size(fb, 1)
    try
        open_system(fb{k, 1}); wait(3);
        snap(lg, ps, out, fb{k, 3}, fb{k, 2}, true, k == 1);
    catch e, fprintf(lg, 'FAIL %s: %s\n', fb{k, 3}, e.message);
    end
end

%% Stateflow chart (bigger than the sfprint picture)
try
    open_system('gp36_supervisor/fsm'); wait(2);
    rt = sfroot; ch = rt.find('-isa', 'Stateflow.Chart', 'Path', 'gp36_supervisor/fsm');
    snap_prep(lg, ps, 'gp36_supervisor', true); wait(2);
    try ch.fitToView; catch e, fprintf(lg, 'fitToView: %s\n', e.message); end
    wait(2);
    snap(lg, ps, out, '07_stateflow_gp36_supervisor__fsm.png', 'gp36_supervisor', true, false);
catch e, fprintf(lg, 'FAIL fsm: %s\n', e.message);
end

%% 1c gp36_deriv.m in the MATLAB editor (editor undocked + maximized, docking restored after)
try
    f = fullfile(v1, 'gp36_deriv.m'); matlab.desktop.editor.openDocument(f); wait(3);
    desk = com.mathworks.mde.desk.MLDesktop.getInstance;
    wasDocked = desk.isGroupDocked('Editor');
    desk.setGroupDocked('Editor', false); wait(3);
    snap(lg, ps, out, '08_editor_gp36_deriv_m.png', 'gp36_deriv', true, true);
    desk.setGroupDocked('Editor', wasDocked); wait(1);
    fprintf(lg, 'editor docking restored to %d\n', wasDocked);
catch e, fprintf(lg, 'FAIL gp36_deriv editor: %s\n', e.message);
end

%% 1d block parameter dialogs
dl = {'gp36_plant/duty',          '09_dialog_gp36_plant__duty_Step.png';
      'gp36_plant/mode',          '10_dialog_gp36_plant__mode_Step.png';
      'gp36_plant/x',             '11_dialog_gp36_plant__x_Integrator.png';
      'gp36_plant/encoder',       '12_dialog_gp36_plant__encoder_Fcn.png';
      'gp36_plant/Vbat',          '13_dialog_gp36_plant__Vbat_Constant.png';
      'gp36_plant/grade',         '14_dialog_gp36_plant__grade_Constant.png';
      'gp36_supervisor/range',    '15_dialog_gp36_supervisor__range_Fcn.png';
      'gp36_supervisor/latency',  '16_dialog_gp36_supervisor__latency_TransportDelay.png';
      'gp36_supervisor/x',        '17_dialog_gp36_supervisor__x_Integrator.png';
      'gp36_supervisor/Vbat',     '18_dialog_gp36_supervisor__Vbat_Constant.png'};
for k = 1:size(dl, 1)
    try
        open_system(dl{k, 1}, 'parameter'); wait(2);
        nm = get_param(dl{k, 1}, 'Name');
        snap(lg, ps, out, dl{k, 2}, ['^Block Parameters: ' nm '$'], false, false);
        closeDialogs(lg);
    catch e, fprintf(lg, 'FAIL %s: %s\n', dl{k, 2}, e.message);
    end
end

closeDialogs(lg);
fprintf(lg, 'dirty flags before close: plant=%s supervisor=%s\n', get_param('gp36_plant', 'Dirty'), get_param('gp36_supervisor', 'Dirty'));
close_system('gp36_plant', 0); close_system('gp36_supervisor', 0);   % 0 = do NOT save
fprintf(lg, 'closed models without saving. DONE\n');
end

function wait(t)
drawnow; pause(t); drawnow;
end

function snap_prep(lg, ps, title, mx)
fl = ''; if mx, fl = ' -max'; end
[~, t] = system(sprintf('powershell -NoProfile -ExecutionPolicy Bypass -File "%s" -prep -title "%s"%s', ps, title, fl));
fprintf(lg, '  %s\n', strtrim(t));
end

function snap(lg, ps, out, name, title, mx, listTitles)
snap_prep(lg, ps, title, mx); wait(3);   % let the window repaint after maximize
ls = ''; if listTitles, ls = sprintf(' -list "%s"', fullfile(out, '_scripts', ['titles_' strrep(name, '.png', '.txt')])); end
[~, t] = system(sprintf('powershell -NoProfile -ExecutionPolicy Bypass -File "%s" -out "%s" -title "%s"%s', ps, fullfile(out, name), title, ls));
fprintf(lg, '%s: %s\n', name, strtrim(t));
end

function closeDialogs(lg)
try
    d = DAStudio.ToolRoot.getOpenDialogs;
    for k = 1:numel(d), delete(d(k)); end
    wait(1);
catch e, fprintf(lg, 'closeDialogs: %s\n', e.message);
end
end
