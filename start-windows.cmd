@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto venv
where py >nul 2>&1
if errorlevel 1 goto python
py -3 -X utf8 launcher.py %*
goto end
:venv
".venv\Scripts\python.exe" -X utf8 launcher.py %*
goto end
:python
python -X utf8 launcher.py %*
:end
if errorlevel 1 pause
