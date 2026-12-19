@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" -m tools.recovery
if errorlevel 1 echo Backup failed. Check the database and available disk space.
pause

