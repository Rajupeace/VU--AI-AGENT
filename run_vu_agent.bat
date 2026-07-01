@echo off
setlocal EnableDelayedExpansion

echo ===================================================
echo      Vignan University AI Agent - Startup Script
echo ===================================================

:: Store the root directory
set "ROOT_DIR=%~dp0"
cd /d "%ROOT_DIR%"

echo.
echo [1/2] Starting Backend Server...
echo --------------------------------
start "Vu AI Backend" cmd /k "cd backend && uv run python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000"

timeout /t 5 /nobreak >nul

echo.
echo [2/2] Starting Frontend Server...
echo --------------------------------
start "Vu AI Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo ===================================================
echo      Services starting in new windows...
echo      - Backend:   http://localhost:8000
echo      - Frontend:  http://localhost:5173
echo      - API Docs:  http://localhost:8000/docs
echo ===================================================
echo.
pause