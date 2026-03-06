@echo off
REM Regulatory Change Monitor — One-command launcher (Windows)
REM Usage: start.bat

set API_PORT=8000
set FRONTEND_PORT=8501

echo ============================================
echo   Regulatory Change Monitor
echo ============================================
echo.

REM Check for Python
where python >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python 3 is required but not found.
    echo Install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Create venv if needed
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

REM Activate venv
call .venv\Scripts\activate.bat

REM Install dependencies if needed
python -c "import fastapi" 2>nul
if errorlevel 1 (
    echo Installing dependencies (first run only^)...
    pip install -e . --quiet
)

echo.
echo Starting services...
echo   API:      http://localhost:%API_PORT%/docs
echo   Frontend: http://localhost:%FRONTEND_PORT%
echo.
echo Press Ctrl+C or use the Shutdown button in the UI to stop.
echo.

REM Start API in background
start /B uvicorn rcm_app.main:app --host 0.0.0.0 --port %API_PORT%

REM Wait for API
timeout /t 5 /nobreak >nul

REM Start Streamlit
set RCM_API_URL=http://localhost:%API_PORT%
start /B streamlit run rcm_frontend/app.py --server.port %FRONTEND_PORT% --server.headless true --browser.gatherUsageStats false

REM Open browser
timeout /t 3 /nobreak >nul
start http://localhost:%FRONTEND_PORT%

echo Services running. Close this window to stop.
pause
