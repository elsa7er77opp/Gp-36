@echo off
rem Stage 62 proposal E1 (review\stage62\EXPERIMENT_PROPOSALS.md). PREPARED, NOT RUN. Start only after Ahmed approves it.
rem Training on the existing CARD add train set, one change from card_C_11n_tgt_s0: scale 0.9. VAL ONLY. NO test set is read.
rem Use --dry to check paths only (no training, no GPU).
cd /d %~dp0..
set N=card_C_11n_tgt_scale09_s0
set CFG=configs\stage62_E1_scale09.yaml
set BAD=0
for %%F in ("%CFG%" "runs\detect\v3b_C_11n_960_s0_r2\weights\best.pt" "data\road_hazards_card_add\data.yaml" "data\road_hazards_card_v4\data.yaml" "venv\Scripts\yolo.exe") do if not exist %%F (echo MISSING %%F& set BAD=1)
if "%BAD%"=="1" (echo Stopped: missing files.& if /i not "%~1"=="--dry" pause& exit /b 1)
if /i "%~1"=="--dry" (echo DRY RUN OK: paths exist, nothing started.& exit /b 0)
title GP36 Stage 62 E1: scale 0.9 training (do not close)
:wait
%SystemRoot%\System32\tasklist.exe /fi "imagename eq yolo.exe" | %SystemRoot%\System32\find.exe /i "yolo.exe" >nul && (echo another training is running, waiting... %time% & timeout /t 120 /nobreak >nul & goto wait)
if exist runs\%N%_train.done goto runval
echo [%date% %time%] START %N% >> runs\%N%_time.txt
if exist runs\detect\%N%\weights\last.pt (
  venv\Scripts\yolo detect train resume model=runs\detect\%N%\weights\last.pt >> runs\%N%_train.log 2>&1
) else (
  if exist runs\detect\%N% (echo runs\detect\%N% exists without last.pt. Stopped so nothing is overwritten.& pause& exit /b 1)
  venv\Scripts\yolo cfg=%CFG% > runs\%N%_train.log 2>&1
)
echo [%date% %time%] END %N% >> runs\%N%_time.txt
%SystemRoot%\System32\findstr.exe /c:"epochs completed in" runs\%N%_train.log >nul || (echo failed> runs\%N%_train.failed & echo %N% FAILED - see runs\%N%_train.log & pause & exit /b 1)
echo done> runs\%N%_train.done
:runval
if not exist runs\%N%_CARDVAL.txt venv\Scripts\yolo val model=runs\detect\%N%\weights\best.pt data=data\road_hazards_card_v4\data.yaml split=val imgsz=960 batch=8 save_json=True plots=False name=%N%_CARDVAL > runs\%N%_CARDVAL.txt 2>&1
echo ---------------- CARD VAL RESULT (baseline card_C_11n_tgt_s0: pothole 0.750, bump 0.726) ----------------
%SystemRoot%\System32\findstr.exe /r /c:"^ *all  " /c:"^ *pothole  " /c:"^ *speed_bump  " runs\%N%_CARDVAL.txt
echo ================  DONE %date% %time%  ================
pause
