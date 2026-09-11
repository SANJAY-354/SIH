@echo off
setlocal enabledelayedexpansion

set PORT=5173
if not "%~1"=="" set PORT=%~1

:: Ensure Node is in PATH if not already found
where npm >nul 2>nul
if errorlevel 1 (
    if exist "C:\Program Files\nodejs" (
        set "PATH=C:\Program Files\nodejs;%PATH%"
    )
)

echo ========================================
echo   Starting Frontend on Port %PORT%
echo ========================================

:: Kill any process listening on the port
for /f "tokens=5" %%a in ('netstat -aon ^| findstr /R /C:":%PORT% "') do (
    if not "%%a"=="0" (
        echo Killing existing process on port %PORT% (PID %%a)...
        taskkill /F /PID %%a >nul 2>&1
    )
)

timeout /t 1 /nobreak >nul 2>&1

echo Launching Vite development server...
cd /d "%~dp0"
npm run dev -- --host 127.0.0.1 --port %PORT%

