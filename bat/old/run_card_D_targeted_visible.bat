@echo off
rem Stage 45q: build the targeted extra training set, then Run 3 = C -> CARD train + extra (pol_v2 bump rows, bucko potholes),
rem SAME recipe as Run 1 (35 epochs, patience 20, imgsz 960, batch 8, seed 0, deterministic, cache disk), SAME CARD val.
rem Waits until the running training (Run 2) has finished. NO test here.
cd /d %~dp0..
title GP36 Stage 45q: targeted Run 3 (do not close)
venv\Scripts\python.exe review\card_v1\card_add_build.py || goto end
:wait
%SystemRoot%\System32\tasklist.exe /fi "imagename eq yolo.exe" | %SystemRoot%\System32\find.exe /i "yolo.exe" >nul && (echo waiting for the running training to finish... %time% & timeout /t 120 /nobreak >nul & goto wait)
if exist runs\detect\card_C_11n_tgt_s0\weights\last.pt (
  if not exist runs\card_C_11n_tgt_s0_train.done venv\Scripts\yolo detect train resume model=runs\detect\card_C_11n_tgt_s0\weights\last.pt >> runs\card_C_11n_tgt_s0_train.log 2>&1
) else (
  venv\Scripts\yolo detect train model=runs\detect\v3b_C_11n_960_s0_r2\weights\best.pt data=data\road_hazards_card_add\data.yaml name=card_C_11n_tgt_s0 epochs=35 patience=20 imgsz=960 batch=8 workers=2 cache=disk seed=0 deterministic=True plots=False > runs\card_C_11n_tgt_s0_train.log 2>&1
)
%SystemRoot%\System32\findstr.exe /c:"epochs completed in" runs\card_C_11n_tgt_s0_train.log >nul && echo done> runs\card_C_11n_tgt_s0_train.done
if exist runs\card_C_11n_tgt_s0_train.done if not exist runs\card_C_11n_tgt_s0_CARDVAL.txt venv\Scripts\yolo val model=runs\detect\card_C_11n_tgt_s0\weights\best.pt data=data\road_hazards_card_v4\data.yaml split=val imgsz=960 batch=8 save_json=True plots=False name=card_C_11n_tgt_s0_CARDVAL > runs\card_C_11n_tgt_s0_CARDVAL.txt 2>&1
echo ---------------- RESULT CARD VAL (Run 1 was pothole 0.732 / bump 0.702) ----------------
if exist runs\card_C_11n_tgt_s0_CARDVAL.txt %SystemRoot%\System32\findstr.exe /r /c:"^ *all  " /c:"^ *pothole  " /c:"^ *speed_bump  " runs\card_C_11n_tgt_s0_CARDVAL.txt
echo ================  DONE %date% %time%  ================
:end
pause
