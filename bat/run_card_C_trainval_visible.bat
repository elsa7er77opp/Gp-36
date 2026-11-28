@echo off
rem Stage 45o (PREPARED, run only after Ahmed's OK): Run 3 = C -> CARD train + val places (11 places), C's recipe but 12 epochs
rem (Run 1 val peaked at epoch 9 and fell after it). The model kept is LAST.pt (no selection on val: val is inside training).
rem NO test here. The test is run once, separately, with Ahmed's OK.
cd /d %~dp0..
title GP36 Stage 45o: Run 3 train+val (do not close)
%SystemRoot%\System32\tasklist.exe /fi "imagename eq yolo.exe" | %SystemRoot%\System32\find.exe /i "yolo.exe" >nul && (echo a training or eval is running - wait for it & goto end)
if exist runs\detect\card_C_11n_trval_e12\weights\last.pt (echo already trained & goto end)
venv\Scripts\yolo detect train model=runs\detect\v3b_C_11n_960_s0_r2\weights\best.pt data=data\road_hazards_card_v4\data_trainval.yaml name=card_C_11n_trval_e12 epochs=12 patience=12 imgsz=960 batch=8 workers=2 cache=disk seed=0 deterministic=True plots=False > runs\card_C_11n_trval_e12_train.log 2>&1
echo ================  DONE %date% %time%  ================
:end
pause
