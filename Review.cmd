@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if "%~1"=="" (
  ".\venv\Scripts\python.exe" -B -m scripts.p2_review --open
) else (
  ".\venv\Scripts\python.exe" -B -m scripts.p2_review --open -- "%~f1"
)
if errorlevel 1 pause
