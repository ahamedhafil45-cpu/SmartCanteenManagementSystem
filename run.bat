@echo off
REM One-click setup + start (Windows). Needs Python 3.10+ and the existing MySQL schema.
cd /d "%~dp0"
if not exist venv ( python -m venv venv )
call venv\Scripts\activate
pip install -q -r backend\requirements.txt
if errorlevel 1 ( echo Dependency installation failed. & pause & exit /b 1 )
if not exist backend\.env (
  copy backend\.env.example backend\.env >nul
  echo Created backend\.env. Edit MYSQL_PASSWORD, then run this file again.
  notepad backend\.env
  pause
  exit /b
)
cd backend
python init_db.py --check
if errorlevel 1 ( pause & exit /b 1 )
python app.py
pause
