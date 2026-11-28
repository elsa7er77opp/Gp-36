@echo off
rem Stage 55 (plan + 20 Nov 18:15 amendment in review\clean_r2\STATUS_for_claude.md): fair 3-model comparison.
rem Three runs from COCO-pretrained weights, IDENTICAL settings for all three (time-reduced recipe, owner request 20 Nov 18:09):
rem   data card_add, imgsz 640, epochs 15, patience 15, batch 8, workers 4, cache disk, seed 0, deterministic.
rem Order: YOLOv8n -> YOLO11n -> YOLOv8s. VAL ONLY (CARD v4 val at imgsz 640). NO test set is read.
rem Safe to re-run: finished runs are skipped, a crashed run is resumed from last.pt.
cd /d %~dp0..
title GP36 Stage 55: fair 3-model comparison (do not close)
:wait
%SystemRoot%\System32\tasklist.exe /fi "imagename eq yolo.exe" | %SystemRoot%\System32\find.exe /i "yolo.exe" >nul && (echo another training is running, waiting... %time% & timeout /t 120 /nobreak >nul & goto wait)
call :run card_coco_v8n_s0 weights\yolov8n.pt
call :run card_coco_11n_s0 yolo11n.pt
call :run card_coco_v8s_s0 weights\yolov8s.pt
echo.
echo ---------------- CARD VAL RESULTS (imgsz 640, 15 epochs; not directly comparable to card_C_11n_tgt_s0 at 960/35) ----------------
for %%N in (card_coco_v8n_s0 card_coco_11n_s0 card_coco_v8s_s0) do (
  echo ==== %%N
  if exist runs\%%N_CARDVAL.txt %SystemRoot%\System32\findstr.exe /r /c:"^ *all  " /c:"^ *pothole  " /c:"^ *speed_bump  " /c:"^Speed:" runs\%%N_CARDVAL.txt
  if exist runs\%%N_train.failed echo TRAINING FAILED - see runs\%%N_train.log
  if exist runs\%%N_time.txt type runs\%%N_time.txt
)
echo ================  DONE %date% %time%  ================
pause
goto :eof

:run
set N=%1
set W=%2
if exist runs\%N%_train.done goto runval
echo [%date% %time%] START %N% >> runs\%N%_time.txt
if exist runs\detect\%N%\weights\last.pt (
  venv\Scripts\yolo detect train resume model=runs\detect\%N%\weights\last.pt >> runs\%N%_train.log 2>&1
) else (
  venv\Scripts\yolo detect train model=%W% data=data\road_hazards_card_add\data.yaml name=%N% exist_ok=True epochs=15 patience=15 imgsz=640 batch=8 workers=4 cache=disk seed=0 deterministic=True plots=False > runs\%N%_train.log 2>&1
)
echo [%date% %time%] END %N% >> runs\%N%_time.txt
%SystemRoot%\System32\findstr.exe /c:"epochs completed in" runs\%N%_train.log >nul || (echo failed> runs\%N%_train.failed & echo %N% FAILED - see runs\%N%_train.log & goto :eof)
echo done> runs\%N%_train.done
:runval
if not exist runs\%N%_CARDVAL.txt venv\Scripts\yolo val model=runs\detect\%N%\weights\best.pt data=data\road_hazards_card_v4\data.yaml split=val imgsz=640 batch=8 save_json=True plots=False name=%N%_CARDVAL > runs\%N%_CARDVAL.txt 2>&1
goto :eof
