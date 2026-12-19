@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Follow the Python setup in README.md first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" run.py stop
if errorlevel 1 pause
