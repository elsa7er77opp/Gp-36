@echo off
rem Builds desktop_app\dist\GP36 Station\ (folder build). Needs desktop_app\.venv (made for this program).
cd /d "%~dp0"
".venv\Scripts\pyinstaller.exe" --noconfirm --distpath dist --workpath build build_tools\gp36_station.spec
echo.
echo Done. Start: dist\GP36 Station\GP36 Station.exe   (or run "Create shortcut.bat")
pause
