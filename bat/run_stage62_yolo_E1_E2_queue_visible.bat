@echo off
rem Stage 62: improve the single YOLO11n hazard model. Ahmed starts this file himself. No model fusion. VAL ONLY. NO test set is read.
rem E1 = baseline recipe + scale 0.9. E2 = baseline recipe + 1,200 hazard-free crops from CARD v4 TRAIN.
rem Each run changes one thing from card_C_11n_tgt_s0. Safe to re-run: finished runs are skipped, a stopped run resumes.
rem Use --dry to check paths only (no training, no GPU).
cd /d %~dp0..
set BAD=0
for %%F in ("configs\stage62_E1_scale09.yaml" "configs\stage62_E2_bg.yaml" "runs\detect\v3b_C_11n_960_s0_r2\weights\best.pt" "data\road_hazards_card_add\data.yaml" "data\road_hazards_card_v4\data.yaml" "data\incoming_2026-11-23\card_train_bg_crops\data.yaml" "venv\Scripts\yolo.exe") do if not exist %%F (echo MISSING %%F& set BAD=1)
if "%BAD%"=="1" (echo Stopped: missing files.& if /i not "%~1"=="--dry" pause& exit /b 1)
if /i "%~1"=="--dry" (echo DRY RUN OK: paths exist, nothing started.& exit /b 0)
title GP36 Stage 62: YOLO E1 then E2 (do not close)
:wait
%SystemRoot%\System32\tasklist.exe /fi "imagename eq yolo.exe" | %SystemRoot%\System32\find.exe /i "yolo.exe" >nul && (echo another training is running, waiting... %time% & timeout /t 120 /nobreak >nul & goto wait)
call :run card_C_11n_tgt_scale09_s0 configs\stage62_E1_scale09.yaml
call :run card_C_11n_tgt_bg_s0 configs\stage62_E2_bg.yaml
echo.
echo ---------------- CARD VAL (baseline card_C_11n_tgt_s0: pothole 0.750, bump 0.726) ----------------
for %%N in (card_C_11n_tgt_scale09_s0 card_C_11n_tgt_bg_s0) do (
  echo ==== %%N
  if exist runs\%%N_CARDVAL.txt %SystemRoot%\System32\findstr.exe /r /c:"^ *all  " /c:"^ *pothole  " /c:"^ *speed_bump  " runs\%%N_CARDVAL.txt
  if exist runs\%%N_train.failed echo TRAINING FAILED - see runs\%%N_train.log
)
echo ================  DONE %date% %time%  ================
pause
goto :eof

:run
set N=%1
set C=%2
if exist runs\%N%_train.done goto runval
echo [%date% %time%] START %N% >> runs\%N%_time.txt
if exist runs\detect\%N%\weights\last.pt (
  venv\Scripts\yolo detect train resume model=runs\detect\%N%\weights\last.pt >> runs\%N%_train.log 2>&1
) else (
  if exist runs\detect\%N% (echo runs\detect\%N% exists without last.pt. Skipped so nothing is overwritten.& echo failed> runs\%N%_train.failed & goto :eof)
  venv\Scripts\yolo cfg=%C% > runs\%N%_train.log 2>&1
)
echo [%date% %time%] END %N% >> runs\%N%_time.txt
%SystemRoot%\System32\findstr.exe /c:"epochs completed in" runs\%N%_train.log >nul || (echo failed> runs\%N%_train.failed & echo %N% FAILED - see runs\%N%_train.log & goto :eof)
echo done> runs\%N%_train.done
:runval
if not exist runs\%N%_CARDVAL.txt venv\Scripts\yolo val model=runs\detect\%N%\weights\best.pt data=data\road_hazards_card_v4\data.yaml split=val imgsz=960 batch=8 save_json=True plots=False name=%N%_CARDVAL > runs\%N%_CARDVAL.txt 2>&1
goto :eof
