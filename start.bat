@echo off
setlocal
set "ROOT=%~dp0"
set "PYTHON="

if exist "%ROOT%.venv\Scripts\python.exe" set "PYTHON=%ROOT%.venv\Scripts\python.exe"
if not defined PYTHON if exist "%ROOT%backend\.venv\Scripts\python.exe" set "PYTHON=%ROOT%backend\.venv\Scripts\python.exe"
if not defined PYTHON if exist "%ROOT%backend\venv\Scripts\python.exe" set "PYTHON=%ROOT%backend\venv\Scripts\python.exe"
if not defined PYTHON (
    where python >nul 2>nul
    if errorlevel 1 (
        echo Python was not found. Create a virtual environment and install backend\requirements.txt.
        exit /b 1
    )
    set "PYTHON=python"
)

if not exist "%ROOT%frontend\node_modules" (
    echo Frontend dependencies are missing. Run: npm --prefix frontend install
    exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
    echo npm was not found. Install Node.js and npm first.
    exit /b 1
)

echo Starting Java Practice Lab backend and frontend...
start "Java Practice Lab Backend" /D "%ROOT%backend" "%PYTHON%" -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
start "Java Practice Lab Frontend" /D "%ROOT%frontend" npm run dev -- --host localhost
echo Backend: http://localhost:8000
echo Frontend: http://localhost:5173
