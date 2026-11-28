@echo off
rem Stage 59 (21 Nov 2026, owner request): error analysis of the candidate hazard model on CARD VAL. VAL ONLY - the test set is not read.
rem Model: runs\detect\card_C_11n_tgt_s0\weights\best.pt at imgsz 960 (the 0.738 mAP50 new-cities model).
rem Part 1: tools\error_analysis.py -> NEW folder runs\error_analysis\tgt_s0_val* (summary.json, per_sequence.csv, per_image.csv, 16 worst examples).
rem Part 2: Ultralytics val with plots (confusion matrix, PR curves) -> runs\detect\erran_tgt_s0_CARDVAL_plots.
rem Images and examples stay on this laptop.
cd /d %~dp0..
title GP36 Stage 59: error analysis on VAL (do not close)
:wait
%SystemRoot%\System32\tasklist.exe /fi "imagename eq yolo.exe" | %SystemRoot%\System32\find.exe /i "yolo.exe" >nul && (echo another GPU job is running, waiting... %time% & timeout /t 60 /nobreak >nul & goto wait)
if not exist runs\error_analysis mkdir runs\error_analysis
echo [%date% %time%] START stage59 >> runs\error_analysis\stage59_time.txt
venv\Scripts\python.exe tools\error_analysis.py --weights runs\detect\card_C_11n_tgt_s0\weights\best.pt --imgsz 960 --out runs\error_analysis\tgt_s0_val > runs\error_analysis\tgt_s0_val.log 2>&1
powershell -NoProfile -Command "Get-Content runs\error_analysis\tgt_s0_val.log -Tail 40"
if not exist runs\erran_tgt_s0_CARDVAL_plots.txt venv\Scripts\yolo val model=runs\detect\card_C_11n_tgt_s0\weights\best.pt data=data\road_hazards_card_v4\data.yaml split=val imgsz=960 batch=8 plots=True name=erran_tgt_s0_CARDVAL_plots > runs\erran_tgt_s0_CARDVAL_plots.txt 2>&1
%SystemRoot%\System32\findstr.exe /r /c:"^ *all  " /c:"^ *pothole  " /c:"^ *speed_bump  " runs\erran_tgt_s0_CARDVAL_plots.txt
echo [%date% %time%] END stage59 >> runs\error_analysis\stage59_time.txt
echo Done.
pause
