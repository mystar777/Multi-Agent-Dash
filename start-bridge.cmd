@echo off
setlocal
cd /d "%~dp0"
if not exist bridge.json (
  echo bridge.json not found. Copy bridge.example.json to bridge.json and fill in the token and agents.
  pause
  exit /b 1
)
where py >nul 2>&1
if errorlevel 1 (python -X utf8 moa_bridge.py %*) else (py -3 -X utf8 moa_bridge.py %*)
if errorlevel 1 pause
