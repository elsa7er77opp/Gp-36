function gui_fix()
%GUI_FIX  Second pass after checking the gui_shots pictures (new file names, first-pass files kept):
%   - gp36_deriv.m: first shot (08) showed only lines 1-30 of 39 at font 16 -> font 12 (temporary), 08b.
%   - block dialogs: first shots (09-18) showed red "undefined variable" marks because the model variables were
%     not in the base workspace -> define them first exactly as demo_plant.m lines 5-7 (+ mode1 = 2), shots 09b-18b.
%   - Stateflow transitions of gp36_supervisor/fsm written as text (labels overlap in the chart drawing).
%   Read only: models closed WITHOUT saving; cache in tempdir.
root = 'C:\Users\ahmed\Desktop\GP36_AI';
v1   = fullfile(root, 'matlab', 'control_v1');
out  = fullfile(root, 'MEETING_2026-12-15', 'blocks');
ps   = fullfile(out, '_scripts', 'shot_window.ps1');
cache = fullfile(tempdir, 'gp36_blocks_cache'); if ~exist(cache, 'dir'), mkdir(cache); end
Simulink.fileGenControl('set', 'CacheFolder', cache, 'CodeGenFolder', cache);
addpath(v1); cd(out);
lg = fopen(fullfile(out, 'gui_fix_log.txt'), 'w'); c0 = onCleanup(@() fclose(lg));
fprintf(lg, 'gui_fix %s  MATLAB %s\n', datestr(now, 31), version); %#ok<DATST,TNOW1>
try
    s = settings; s.matlab.fonts.codefont.Size.TemporaryValue = 12;
    fprintf(lg, 'code font size (temporary) = 12\n');
catch e, fprintf(lg, 'font size not set: %s\n', e.message);
end
% variables used in the block dialogs, same as demo_plant.m lines 5-7 (mode1 = 2 = short brake, as in demo_plant)
evalin('base', ['P = params(''small''); p = gp36_pvec(P); rw = P.r_w; Nsl = P.N_slots; Vb = P.V_nom; ' ...
                'x0 = [0; 0; 0]; duty0 = P.d_max; duty1 = 0; t_sw = 1.5; mode1 = 2;']);
fprintf(lg, 'base workspace: t_sw=%g duty0=%g duty1=%g mode1=%g Vb=%g rw=%g Nsl=%g\n', evalin('base', 't_sw'), ...
    evalin('base', 'duty0'), evalin('base', 'duty1'), evalin('base', 'mode1'), evalin('base', 'Vb'), evalin('base', 'rw'), evalin('base', 'Nsl'));
load_system(fullfile(v1, 'gp36_plant.slx')); load_system(fullfile(v1, 'gp36_supervisor.slx'));

%% Stateflow transitions as text
try
    rt = sfroot; tr = rt.find('-isa', 'Stateflow.Transition');
    fid = fopen(fullfile(out, 'code', 'gp36_supervisor__fsm_transitions.txt'), 'w');
    fprintf(fid, 'Stateflow chart gp36_supervisor/fsm - read with sfroot from matlab/control_v1/gp36_supervisor.slx (read only)\n\n');
    st = rt.find('-isa', 'Stateflow.State');
    for k = 1:numel(st), fprintf(fid, 'state %-8s : %s\n', st(k).Name, strrep(st(k).LabelString, newline, ' | ')); end
    fprintf(fid, '\n');
    for k = 1:numel(tr)
        if isempty(tr(k).Source), src = '(default)'; else, src = tr(k).Source.Name; end
        fprintf(fid, 'transition %-9s -> %-8s label %-10s execution order %d\n', src, tr(k).Destination.Name, ...
            tr(k).LabelString, tr(k).ExecutionOrder);
    end
    fclose(fid); fprintf(lg, 'fsm transitions: %d, states: %d\n', numel(tr), numel(st));
catch e, fprintf(lg, 'FAIL fsm transitions: %s\n', e.message);
end

%% gp36_deriv.m, whole file
try
    f = fullfile(v1, 'gp36_deriv.m'); matlab.desktop.editor.openDocument(f); wait(3);
    desk = com.mathworks.mde.desk.MLDesktop.getInstance;
    wasDocked = desk.isGroupDocked('Editor');
    desk.setGroupDocked('Editor', false); wait(3);
    snap(lg, ps, '08b_editor_gp36_deriv_m_full.png', 'gp36_deriv', true);
    desk.setGroupDocked('Editor', wasDocked); wait(1);
    fprintf(lg, 'editor docking restored to %d\n', wasDocked);
catch e, fprintf(lg, 'FAIL gp36_deriv editor: %s\n', e.message);
end

%% block dialogs again, with the variables defined
dl = {'gp36_plant/duty',          '09b_dialog_gp36_plant__duty_Step.png';
      'gp36_plant/mode',          '10b_dialog_gp36_plant__mode_Step.png';
      'gp36_plant/x',             '11b_dialog_gp36_plant__x_Integrator.png';
      'gp36_plant/encoder',       '12b_dialog_gp36_plant__encoder_Fcn.png';
      'gp36_plant/Vbat',          '13b_dialog_gp36_plant__Vbat_Constant.png';
      'gp36_plant/grade',         '14b_dialog_gp36_plant__grade_Constant.png';
      'gp36_supervisor/range',    '15b_dialog_gp36_supervisor__range_Fcn.png';
      'gp36_supervisor/latency',  '16b_dialog_gp36_supervisor__latency_TransportDelay.png';
      'gp36_supervisor/x',        '17b_dialog_gp36_supervisor__x_Integrator.png';
      'gp36_supervisor/Vbat',     '18b_dialog_gp36_supervisor__Vbat_Constant.png'};
for k = 1:size(dl, 1)
    try
        open_system(dl{k, 1}, 'parameter'); wait(2);
        nm = get_param(dl{k, 1}, 'Name');
        snap(lg, ps, dl{k, 2}, ['^Block Parameters: ' nm '$'], false);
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

function snap(lg, ps, name, title, mx)
fl = ''; if mx, fl = ' -max'; end
[~, t] = system(sprintf('powershell -NoProfile -ExecutionPolicy Bypass -File "%s" -prep -title "%s"%s', ps, title, fl));
fprintf(lg, '  %s\n', strtrim(t)); wait(3);
[~, t] = system(sprintf('powershell -NoProfile -ExecutionPolicy Bypass -File "%s" -out "%s" -title "%s"', ps, fullfile(pwd, name), title));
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
