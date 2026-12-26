@echo off
rem Story 7.7: the one launcher. Clocks you in and opens the app.
rem The first run also puts a "Wasatch Patient Census" icon on your desktop.
title Wasatch Patient Census
set "GITBASH=%ProgramFiles%\Git\bin\bash.exe"
if not exist "%GITBASH%" set "GITBASH=%LocalAppData%\Programs\Git\bin\bash.exe"
if not exist "%GITBASH%" (
  echo Git Bash not found. Install Git for Windows, then try again.
  pause
  exit /b 1
)
set "LAUNCHER=%~f0"
set "APPICON=%~dp0assets\wasatch.ico"
powershell.exe -NoProfile -Command "$p = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Wasatch Patient Census.lnk'; if (-not (Test-Path $p)) { $s = (New-Object -ComObject WScript.Shell).CreateShortcut($p); $s.TargetPath = $env:LAUNCHER; $s.WorkingDirectory = Split-Path $env:LAUNCHER; $s.IconLocation = $env:APPICON; $s.WindowStyle = 7; $s.Save(); Write-Host 'Added a Wasatch Patient Census icon to your desktop.' }"
"%GITBASH%" "%~dp0scripts/clock_in.sh" --launch
if errorlevel 1 pause
