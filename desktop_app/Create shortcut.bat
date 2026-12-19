@echo off
rem Makes "GP36 Station" shortcuts on the Desktop and in the Start menu for this user (no admin rights needed).
cd /d "%~dp0"
set "EXE=%~dp0dist\GP36 Station\GP36 Station.exe"
if not exist "%EXE%" (
  echo Not found: "%EXE%"
  echo Build it first with build_exe.bat
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$w = New-Object -ComObject WScript.Shell;" ^
  "$exe = $env:EXE; $dir = Split-Path $exe;" ^
  "foreach ($f in @([Environment]::GetFolderPath('Desktop'), (Join-Path ([Environment]::GetFolderPath('Programs')) ''))) {" ^
  "  $s = $w.CreateShortcut((Join-Path $f 'GP36 Station.lnk'));" ^
  "  $s.TargetPath = $exe; $s.WorkingDirectory = $dir; $s.IconLocation = $exe + ',0';" ^
  "  $s.Description = 'GP36 Station - ground station for the GP36 pod'; $s.Save();" ^
  "  Write-Host ('Made: ' + (Join-Path $f 'GP36 Station.lnk')) }"
echo.
echo Also a demo shortcut (SIMULATED sources) on the Desktop:
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$w = New-Object -ComObject WScript.Shell; $exe = $env:EXE;" ^
  "$s = $w.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'GP36 Station (demo).lnk'));" ^
  "$s.TargetPath = $exe; $s.Arguments = '--demo'; $s.WorkingDirectory = (Split-Path $exe); $s.IconLocation = $exe + ',0'; $s.Save();" ^
  "Write-Host 'Made: GP36 Station (demo).lnk'"
pause
