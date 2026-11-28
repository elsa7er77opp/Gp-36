@echo off
rem Stage 66: T1 (+ sb15 Speed-Bump) then T2 (+ HRP4K potholes and hazard-free). VAL ONLY. NO test set is read.
rem Owner approval 2026-11-26 18:48 (review/plan_W10/PROMPT_TRAINING_T1_T2.md): exactly these two runs, one visible queue.
rem One-time exception: Claude Code may start THIS file in a visible window because Ahmed is away. Nothing else.
rem Order: disk -> verify D1 -> T1 -> val T1 -> decide D2 base by the T1 accept rule -> disk -> verify D2 -> T2 -> val T2.
rem cache=false in both runs (disk addendum). Any failed step STOPS the queue. Safe to re-run: done runs skip, a stopped run resumes.
rem Use --dry to check paths only (no training, no GPU).
cd /d %~dp0..
set PY=venv\Scripts\python.exe
set TOOL=tools\stage66_t1t2_data.py
set T1=card_C_11n_tgt_sb15_s0
set T2=card_C_11n_tgt_hrp_s0
set BAD=0
for %%F in ("configs\stage66_T1_sb15.yaml" "configs\stage66_T2_hrp_onD1.yaml" "configs\stage66_T2_hrp_onBase.yaml" "configs\stage66_D1_data.yaml" "configs\stage66_D2_onD1_data.yaml" "configs\stage66_D2_onBase_data.yaml" "runs\detect\v3b_C_11n_960_s0_r2\weights\best.pt" "data\road_hazards_card_v4\data.yaml" "data\incoming_2026-11-26\sb15_clean_958x960\manifest.csv" "data\incoming_2026-11-26\hrp4k_clean_958x960\manifest.csv" "%TOOL%" "venv\Scripts\yolo.exe") do if not exist %%F (echo MISSING %%F& set BAD=1)
if "%BAD%"=="1" (echo Stopped: missing files.& if /i not "%~1"=="--dry" pause& exit /b 1)
if /i "%~1"=="--dry" (%PY% -I %TOOL% verify D1 & %PY% -I %TOOL% verify D2 & echo DRY RUN DONE: nothing trained.& exit /b 0)
title GP36 Stage 66: YOLO T1 then T2 (do not close)
:wait
%SystemRoot%\System32\tasklist.exe /fi "imagename eq yolo.exe" | %SystemRoot%\System32\find.exe /i "yolo.exe" >nul && (echo another training is running, waiting... %time% & timeout /t 120 /nobreak >nul & goto wait)

echo [%date% %time%] QUEUE START >> runs\stage66_queue_log.txt
rem ---------------- T1
call :disk
if errorlevel 1 goto stopq
%PY% -I %TOOL% verify D1 >> runs\stage66_queue_log.txt 2>&1 || (echo verify D1 FAILED& goto stopq)
call :run %T1% configs\stage66_T1_sb15.yaml
if exist runs\%T1%_train.failed goto stopq
if not exist runs\%T1%_CARDVAL.txt (echo T1 val missing& goto stopq)

rem ---------------- decide D2 base (rule written in STATUS before launch)
%PY% -I %TOOL% decide >> runs\stage66_queue_log.txt 2>&1
set DEC=%errorlevel%
if "%DEC%"=="0" (set T2CFG=configs\stage66_T2_hrp_onD1.yaml) else if "%DEC%"=="3" (set T2CFG=configs\stage66_T2_hrp_onBase.yaml) else (echo decide FAILED, code %DEC%& goto stopq)
echo [%date% %time%] T1 decision code %DEC% (0 accepted, 3 not accepted) to %T2CFG% >> runs\stage66_queue_log.txt

rem ---------------- T2
call :disk
if errorlevel 1 goto stopq
if "%DEC%"=="0" (%PY% -I %TOOL% verify D1 >> runs\stage66_queue_log.txt 2>&1 || (echo verify D1 FAILED& goto stopq))
%PY% -I %TOOL% verify D2 >> runs\stage66_queue_log.txt 2>&1 || (echo verify D2 FAILED& goto stopq)
call :run %T2% %T2CFG%
if exist runs\%T2%_train.failed goto stopq

:summary
echo.
echo ---------------- CARD VAL (baseline card_C_11n_tgt_s0: pothole 0.750, bump 0.726) ----------------
for %%N in (%T1% %T2%) do (
  echo ==== %%N
  if exist runs\%%N_CARDVAL.txt %SystemRoot%\System32\findstr.exe /r /c:"^ *all  " /c:"^ *pothole  " /c:"^ *speed_bump  " runs\%%N_CARDVAL.txt
  if exist runs\%%N_train.failed echo TRAINING FAILED - see runs\%%N_train.log
)
if exist runs\stage66_T1_decision.json type runs\stage66_T1_decision.json
echo [%date% %time%] QUEUE END >> runs\stage66_queue_log.txt
echo ================  DONE %date% %time%  ================
pause
goto :eof

:stopq
echo [%date% %time%] QUEUE STOPPED at a failed step >> runs\stage66_queue_log.txt
echo QUEUE STOPPED at a failed step. See runs\stage66_queue_log.txt and the run logs.
goto summary

:disk
%PY% -I -c "import shutil,sys; f=shutil.disk_usage('.').free/1e9; print('free GB %%.1f' %% f); sys.exit(0 if f>=20 else 1)" >> runs\stage66_queue_log.txt 2>&1
if errorlevel 1 (echo STOP: less than 20 GB free.& exit /b 1)
exit /b 0

:run
set N=%1
set C=%2
if exist runs\%N%_train.done goto runval
echo [%date% %time%] START %N% (%C%) >> runs\%N%_time.txt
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
