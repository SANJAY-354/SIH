@echo off
setlocal enabledelayedexpansion

:: Add nodejs to PATH if npm is not found
where npm >nul 2>nul
if errorlevel 1 (
    if exist "C:\Program Files\nodejs" (
        set "PATH=C:\Program Files\nodejs;%PATH%"
    )
)

echo =================================================
echo    SIH Full-Stack Dev Server Launcher
echo =================================================

set TARGET=%~1
if "%TARGET%"=="" set TARGET=all

if /I "%TARGET%"=="backend" (
    call "%~dp0backend\start.bat"
    goto :eof
)

if /I "%TARGET%"=="frontend" (
    call "%~dp0frontend\start.bat"
    goto :eof
)

:: Kill Port 8000
echo Checking Port 8000...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr /R /C:":8000 "') do (
    if not "%%a"=="0" (
        echo [kill-port] Terminating Backend process (PID %%a)...
        taskkill /F /PID %%a >nul 2>&1
    )
)

:: Kill Port 5173
echo Checking Port 5173...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr /R /C:":5173 "') do (
    if not "%%a"=="0" (
        echo [kill-port] Terminating Frontend process (PID %%a)...
        taskkill /F /PID %%a >nul 2>&1
    )
)

timeout /t 1 /nobreak >nul 2>&1

echo Starting Backend in a new window...
start "SIH Backend (Port 8000)" cmd /k "%~dp0backend\start.bat"

timeout /t 1 /nobreak >nul 2>&1

echo Starting Frontend in a new window...
start "SIH Frontend (Port 5173)" cmd /k "%~dp0frontend\start.bat"

echo.
echo Both servers launched!
echo Backend:  http://127.0.0.1:8000
echo Frontend: http://127.0.0.1:5173
echo =================================================

