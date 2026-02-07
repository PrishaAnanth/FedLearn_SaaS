@echo off
REM Federated Learning SaaS Platform - Windows Launcher

setlocal enabledelayedexpansion

REM Get the directory where this script is located
set SCRIPT_DIR=%~dp0

REM Check if virtual environment exists
if not exist "%SCRIPT_DIR%.venv" (
    echo [ERROR] Virtual environment not found at %SCRIPT_DIR%.venv
    echo.
    echo Please set up the Python environment first:
    echo   python -m venv .venv
    echo   .venv\Scripts\activate
    echo   pip install Flask Flask-CORS numpy
    echo.
    pause
    exit /b 1
)

REM Activate virtual environment
call "%SCRIPT_DIR%.venv\Scripts\activate.bat"

REM Run the platform
echo.
echo ============================================================
echo FEDERATED LEARNING SAAS PLATFORM
echo ============================================================
echo.
echo Starting server on http://localhost:8001
echo.

python "%SCRIPT_DIR%run_platform.py"

REM If we reach here, server was stopped
echo.
echo Server stopped.
pause
