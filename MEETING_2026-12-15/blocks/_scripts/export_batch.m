function export_batch()
%EXPORT_BATCH  Read-only export of what is inside gp36_plant.slx / gp36_supervisor.slx (matlab/control_v1).
%   Writes only into MEETING_2026-12-15/blocks/. v1 models are loaded and closed WITHOUT saving.
%   Simulink cache goes to tempdir, so nothing is written into matlab/control_v1.
%   Run: matlab -batch "addpath('<this folder>'); export_batch"
root = 'C:\Users\ahmed\Desktop\GP36_AI';
v1   = fullfile(root, 'matlab', 'control_v1');
out  = fullfile(root, 'MEETING_2026-12-15', 'blocks');
code = fullfile(out, 'code');  if ~exist(code, 'dir'), mkdir(code); end
cache = fullfile(tempdir, 'gp36_blocks_cache'); if ~exist(cache, 'dir'), mkdir(cache); end
Simulink.fileGenControl('set', 'CacheFolder', cache, 'CodeGenFolder', cache);
addpath(v1); cd(out);
lg = fopen(fullfile(out, 'export_batch_log.txt'), 'w'); c0 = onCleanup(@() fclose(lg));
fprintf(lg, 'export_batch %s  MATLAB %s\nsource folder (read only): %s\n\n', datestr(now, 31), version, v1); %#ok<DATST,TNOW1>

models = {'gp36_plant', 'gp36_supervisor'};
for k = 1:2, load_system(fullfile(v1, [models{k} '.slx'])); end

%% block list with type and dialog parameters
for k = 1:2
    b = find_system(models{k}, 'LookUnderMasks', 'all', 'FollowLinks', 'on', 'Type', 'block');
    fprintf(lg, '=== blocks of %s (%d)\n', models{k}, numel(b));
    for j = 1:numel(b)
        fprintf(lg, '%s | BlockType=%s | SFBlockType=%s\n', b{j}, get_param(b{j}, 'BlockType'), sfType(b{j}));
        dp = get_param(b{j}, 'DialogParameters');
        if isstruct(dp)
            f = fieldnames(dp);
            for q = 1:numel(f)
                try v = get_param(b{j}, f{q}); catch, v = '?'; end
                if ischar(v) && ~isempty(v) && numel(v) < 200, fprintf(lg, '    %s = %s\n', f{q}, v); end
            end
        end
    end
    fprintf(lg, '\n');
end

%% 1a top-level pictures at 200 dpi
shot(lg, @() print('-sgp36_plant', '-dpng', '-r200', fullfile(out, '01_gp36_plant_top.png')), '01_gp36_plant_top.png');
shot(lg, @() print('-sgp36_supervisor', '-dpng', '-r200', fullfile(out, '02_gp36_supervisor_top.png')), '02_gp36_supervisor_top.png');
shot(lg, @() sfprint('gp36_supervisor/fsm', 'png', fullfile(out, '03_gp36_supervisor_fsm_sfprint.png')), '03_gp36_supervisor_fsm_sfprint.png');
shot(lg, @() print('-sgp36_supervisor/fsm', '-dpng', '-r200', fullfile(out, '03b_gp36_supervisor_fsm_print200.png')), '03b_gp36_supervisor_fsm_print200.png');

%% 1b code inside every MATLAB Function block (Stateflow.EMChart .Script)
rt = sfroot; ch = rt.find('-isa', 'Stateflow.EMChart');
fprintf(lg, '=== MATLAB Function blocks found: %d\n', numel(ch));
for c = ch(:)'
    p = c.Path; fn = [strrep(p, '/', '__') '_code.m'];
    fid = fopen(fullfile(code, fn), 'w');
    fprintf(fid, '%% MATLAB Function block: %s\n%% Read with sfroot -> Stateflow.EMChart.Script from matlab/control_v1/%s.slx (read only).\n\n%s\n', ...
        p, strtok(p, '/'), c.Script);
    fclose(fid);
    fprintf(lg, '%s -> code/%s (%d lines)\n', p, fn, numel(strsplit(c.Script, newline)));
end

for k = 1:2, close_system(models{k}, 0); end   % 0 = do NOT save
fprintf(lg, '\nclosed models without saving. DONE\n');
end

function t = sfType(b)
try t = get_param(b, 'SFBlockType'); catch, t = '-'; end
end

function shot(lg, f, name)
try
    f(); d = dir(name);
    if isempty(d), fprintf(lg, 'FAIL %s: no file\n', name);
    else, im = imfinfo(name); fprintf(lg, 'ok   %s  %dx%d px\n', name, im.Width, im.Height); end
catch e
    fprintf(lg, 'FAIL %s: %s\n', name, e.message);
end
end
