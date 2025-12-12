@echo off
setlocal EnableDelayedExpansion

echo ===================================================
echo      Vignan University AI Agent - Startup Script
echo ===================================================

:: Store the root directory
set "ROOT_DIR=%~dp0"
cd /d "%ROOT_DIR%"

echo.
echo [1/3] Starting Backend Server...
echo --------------------------------
:: Check for venv
if exist "backend\venv\Scripts\activate.bat" (
    echo Found virtual environment. Starting...
    start "Vu AI Backend" cmd /k "cd backend && venv\Scripts\activate && python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000"
) else (
    echo [ERROR] Backend virtual environment not found in backend\venv!
    echo Please ensure the backend environment is set up correctly.
    pause
    exit /b
)

:: Wait a moment for backend to initialize
timeout /t 5 /nobreak >nul

echo.
echo [2/3] Starting Frontend Server...
echo ---------------------------------
if exist "frontend\package.json" (
    echo Found frontend configuration. Starting...
    start "Vu AI Frontend" cmd /k "cd frontend && npm run dev"
) else (
    echo [ERROR] Frontend package.json not found!
    pause
    exit /b
)

:: Wait for frontend to spin up
timeout /t 5 /nobreak >nul

echo.
echo [3/3] Opening Application...
echo ----------------------------
echo Attempting to open http://localhost:5173...
start http://localhost:5173

echo.
echo ===================================================
echo      System Running!
echo      - Backend: http://localhost:8000
echo      - Frontend: http://localhost:5173 
echo.
echo      Do not close the pop-up terminal windows.
echo ===================================================
pause
