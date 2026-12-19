@echo off
title GP36 disk report (read only - deletes nothing)
echo Measuring disk usage. This only READS sizes and writes one report file. It can take 10-30 minutes.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0disk_report_2026-12-18.ps1"
pause
