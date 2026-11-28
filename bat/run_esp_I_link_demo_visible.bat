@echo off
rem Stage 60 (21 Nov 2026, owner request): FIRST HARDWARE LOOP. webcam -> YOLO (hazard + COCO) -> FSM (unchanged) -> Wi-Fi -> ESP32 LED.
rem ESP32 must run hardware\firmware\esp32_link_demo (LED only, never touches motor pins). Do NOT use with esp32_devkit_hub.
rem LED: solid = STOP or link lost, slow blink = SAFE (DRIVE 100), fast blink = WARNING (DRIVE 40).
rem No COM port is opened by this bat. Writes a NEW folder runs\demo_esp\esp_link_<time>\ ; nothing is overwritten.
cd /d %~dp0..
title GP36 Stage 60: camera to ESP32 (do not close)
set /p ESPIP=Type the ESP32 IP shown in Arduino Serial Monitor, then Enter: 
if "%ESPIP%"=="" (echo no IP given & pause & exit /b 1)
:wait
%SystemRoot%\System32\tasklist.exe /fi "imagename eq yolo.exe" | %SystemRoot%\System32\find.exe /i "yolo.exe" >nul && (echo another GPU job is running, waiting... %time% & timeout /t 60 /nobreak >nul & goto wait)
if not exist runs\demo_esp mkdir runs\demo_esp
echo [%date% %time%] START stage60 esp=%ESPIP% >> runs\demo_esp\stage60_time.txt
echo ---- 90 s live: walk in front of the camera / show road videos on a phone. Watch the ESP32 LED. q stops. ----
venv\Scripts\python.exe tools\demo_fsm_to_esp.py --esp-ip %ESPIP% --demo-sketch --source 0 --device 0 --seconds 90 --name esp_link > runs\demo_esp\esp_link.log 2>&1
powershell -NoProfile -Command "Get-Content runs\demo_esp\esp_link.log -Tail 45"
echo [%date% %time%] END stage60 >> runs\demo_esp\stage60_time.txt
echo Done. Result: runs\demo_esp\esp_link_*\summary.json
pause
