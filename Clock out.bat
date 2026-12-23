@echo off
rem Story 7.4: double-click to end a practice shift. Runs scripts/clock_out.sh in Git Bash.
title Patient Census: clock out
set "GITBASH=%ProgramFiles%\Git\bin\bash.exe"
if not exist "%GITBASH%" set "GITBASH=%LocalAppData%\Programs\Git\bin\bash.exe"
if not exist "%GITBASH%" (
  echo Git Bash not found. Install Git for Windows, then try again.
  pause
  exit /b 1
)
"%GITBASH%" "%~dp0scripts/clock_out.sh"
echo.
pause
