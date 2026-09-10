@echo off
setlocal enabledelayedexpansion

set PORT=8000
if not "%~1"=="" set PORT=%~1

echo ========================================
echo   Starting Backend on Port %PORT%
echo ========================================

:: Kill any process listening on the port
for /f "tokens=5" %%a in ('netstat -aon ^| findstr /R /C:":%PORT% "') do (
    if not "%%a"=="0" (
        echo Killing existing process on port %PORT% (PID %%a)...
        taskkill /F /PID %%a >nul 2>&1
    )
)

timeout /t 1 /nobreak >nul 2>&1

cd /d "%~dp0"
set "PYTHON_EXE=.venv\Scripts\python.exe"
if not exist "%PYTHON_EXE%" set "PYTHON_EXE=python"

echo Launching FastAPI backend on http://127.0.0.1:%PORT%...
"%PYTHON_EXE%" -m uvicorn app.main:app --host 127.0.0.1 --port %PORT% --reload

