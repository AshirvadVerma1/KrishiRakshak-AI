@echo off
rem For developers only (live reload). Needs Node.js 20.19+. Run start.bat once first.
cd /d "%~dp0"
start "KrishiRakshak API" cmd /k "cd backend && .venv\Scripts\python -m uvicorn app.main:app --port 8000 --reload"
cd frontend
call npm install && call npm run dev
pause
