@echo off
rem Stage 62 proposal E4 (review\stage62\EXPERIMENT_PROPOSALS.md). PREPARED, NOT RUN. Start only after Ahmed approves it.
rem CPU only, no training: fuses SAVED VAL predictions of two models trained on the same CARD add data, then scores on VAL.
rem Use --dry to check paths only.
cd /d %~dp0..
set A=runs\detect\card_C_11n_tgt_s0_CARDVAL\predictions.json
set B=runs\detect\card_coco_v8s_s0_CARDVAL\predictions.json
set O=runs\detect\stage62_wbf_tgt_v8s_val
set BAD=0
for %%F in ("%A%" "%B%" "tools\wbf_ensemble.py" "tools\stage62_score_preds.py" "venv\Scripts\python.exe") do if not exist %%F (echo MISSING %%F& set BAD=1)
if "%BAD%"=="1" (echo Stopped: missing files.& if /i not "%~1"=="--dry" pause& exit /b 1)
if /i "%~1"=="--dry" (echo DRY RUN OK: paths exist, nothing started.& exit /b 0)
title GP36 Stage 62 E4: WBF on saved VAL predictions
if exist %O% (echo %O% exists. Stopped so nothing is overwritten.& pause& exit /b 1)
mkdir %O%
venv\Scripts\python.exe -I tools\wbf_ensemble.py --pred %A% --pred %B% --iou 0.55 --skip 0.001 --out %O%\predictions.json || (echo WBF FAILED& pause& exit /b 1)
venv\Scripts\python.exe -B tools\stage62_score_preds.py --pred %O%\predictions.json --out %O%\score_val.json || (echo SCORING FAILED& pause& exit /b 1)
echo ================  DONE %date% %time%  ================
pause
