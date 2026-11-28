@echo off
rem Stage 45s (Ahmed, 14 Nov 22:02): after Run 3, if Run 3 is below 0.90 on CARD val for any class -> PAPER PROTOCOL:
rem random 70/20/10 split by frame (as arXiv 2605.05014), train Run P with Run 1's recipe, then val AND the paper-split test
rem ONCE (owner OK in the chat 22:02, new benchmark card_paper_split). Runs unattended: waits for the running training.
cd /d %~dp0..
title GP36 Stage 45s: paper protocol (do not close)
:wait
%SystemRoot%\System32\tasklist.exe /fi "imagename eq yolo.exe" | %SystemRoot%\System32\find.exe /i "yolo.exe" >nul && (echo waiting for the running training... %time% & timeout /t 120 /nobreak >nul & goto wait)
if not exist runs\card_C_11n_tgt_s0_CARDVAL.txt (echo waiting for the Run 3 result... %time% & timeout /t 120 /nobreak >nul & goto wait)
%SystemRoot%\System32\findstr.exe /c:"Speed:" runs\card_C_11n_tgt_s0_CARDVAL.txt >nul || (echo waiting for the Run 3 evaluation to finish... %time% & timeout /t 120 /nobreak >nul & goto wait)
venv\Scripts\python.exe review\card_v1\card_check_gate.py || (echo Run 3 reached 0.90 on both classes - paper protocol not needed & goto end)
venv\Scripts\python.exe review\card_v1\card_paper_split.py || goto end
set N=card_C_11n_paper_s0
if exist runs\detect\%N%\weights\last.pt (
  if not exist runs\%N%_train.done venv\Scripts\yolo detect train resume model=runs\detect\%N%\weights\last.pt >> runs\%N%_train.log 2>&1
) else (
  venv\Scripts\yolo detect train model=runs\detect\v3b_C_11n_960_s0_r2\weights\best.pt data=data\road_hazards_card_paper\data.yaml name=%N% epochs=35 patience=20 imgsz=960 batch=8 workers=2 cache=False seed=0 deterministic=True plots=False > runs\%N%_train.log 2>&1
)
%SystemRoot%\System32\findstr.exe /c:"epochs completed in" runs\%N%_train.log >nul && echo done> runs\%N%_train.done
if not exist runs\%N%_train.done (echo training did not finish - run this bat again to resume & goto end)
if not exist runs\%N%_PAPERVAL.txt venv\Scripts\yolo val model=runs\detect\%N%\weights\best.pt data=data\road_hazards_card_paper\data.yaml split=val imgsz=960 batch=8 save_json=True plots=False name=%N%_PAPERVAL > runs\%N%_PAPERVAL.txt 2>&1
if not exist runs\%N%_PAPERTEST.txt venv\Scripts\yolo val model=runs\detect\%N%\weights\best.pt data=data\road_hazards_card_paper\data_test.yaml split=test imgsz=960 batch=8 save_json=True plots=False name=%N%_PAPERTEST > runs\%N%_PAPERTEST.txt 2>&1
echo ---------------- PAPER PROTOCOL (paper YOLOv8: val 0.952 = pothole 0.919 / bump 0.986; test 0.935 = 0.876 / 0.994) ----------------
echo --- val ---
%SystemRoot%\System32\findstr.exe /r /c:"^ *all  " /c:"^ *pothole  " /c:"^ *speed_bump  " runs\%N%_PAPERVAL.txt
echo --- test (used once) ---
%SystemRoot%\System32\findstr.exe /r /c:"^ *all  " /c:"^ *pothole  " /c:"^ *speed_bump  " runs\%N%_PAPERTEST.txt
echo ================  DONE %date% %time%  ================
:end
pause
