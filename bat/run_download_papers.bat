@echo off
rem Downloads the GP36 papers into PROJECT_FILES\02_Papers. Internet only, no GPU, no hardware. Never overwrites.
cd /d %~dp0..
title GP36 - download papers
venv\Scripts\python.exe tools\download_papers.py
echo.
echo Done. Check PROJECT_FILES\02_Papers\download_report_*.txt
pause
