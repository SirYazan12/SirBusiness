@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Follow the Python setup in README.md first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" -c "import fastapi,uvicorn,defusedxml,openpyxl,pydantic,pypdf,sqlite3"
if errorlevel 1 (
 echo Missing project dependencies. Follow README.md to repair the virtual environment.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" run.py open
if errorlevel 1 pause
