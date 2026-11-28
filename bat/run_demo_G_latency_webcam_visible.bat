@echo off
rem Stage 58 (21 Nov 2026, owner request): live demo + camera-to-decision latency. LAPTOP ONLY - no ESP32, no COM port, no FSM change.
rem Config: perception\config_card_candidate_laptop.yaml (hazard card_C_11n_tgt_s0 at 960 + COCO yolo11n at 640). config.yaml is not changed.
rem Part 1: latency on a clip built from CARD VAL images (real road images, every 7th frame). VAL only, the test set is not read.
rem Part 2: live webcam demo, 600 frames, window open (press q to stop early). The annotated video stays on this laptop.
rem Every run writes a NEW folder runs\stream\<name>_<time>\ (frames.csv, summary.json with p50/p95/p99). Nothing is overwritten.
cd /d %~dp0..
title GP36 Stage 58: demo + latency (do not close)
:wait
%SystemRoot%\System32\tasklist.exe /fi "imagename eq yolo.exe" | %SystemRoot%\System32\find.exe /i "yolo.exe" >nul && (echo another GPU job is running, waiting... %time% & timeout /t 60 /nobreak >nul & goto wait)
if not exist runs\demo mkdir runs\demo
echo [%date% %time%] START stage58 >> runs\demo\stage58_time.txt
echo ---- Part 1: building the validation clip (once) ----
if not exist runs\demo\val_clip.mp4 venv\Scripts\python.exe tools\make_val_clip.py --data data\road_hazards_card_v4 --out runs\demo\val_clip.mp4 --every 7
echo ---- Part 1: latency on the validation clip (no window) ----
venv\Scripts\python.exe detect_stream.py --source runs\demo\val_clip.mp4 --name latency_valclip --config perception\config_card_candidate_laptop.yaml --device 0 --no-show > runs\demo\latency_valclip.log 2>&1
powershell -NoProfile -Command "Get-Content runs\demo\latency_valclip.log -Tail 45"
echo.
echo ---- Part 2: LIVE WEBCAM demo - point the camera at the room / a phone showing road videos. Press q to stop. ----
pause
venv\Scripts\python.exe detect_stream.py --source 0 --name webcam_demo --config perception\config_card_candidate_laptop.yaml --device 0 --max-frames 600 --save-video > runs\demo\webcam_demo.log 2>&1
powershell -NoProfile -Command "Get-Content runs\demo\webcam_demo.log -Tail 45"
echo [%date% %time%] END stage58 >> runs\demo\stage58_time.txt
echo Done. Results: runs\stream\latency_valclip_*\summary.json and runs\stream\webcam_demo_*\summary.json
pause
