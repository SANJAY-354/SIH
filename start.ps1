<#
.SYNOPSIS
SIH Platform Development Launcher
Kills existing processes on ports 8000 & 5173 and restarts backend, frontend, or both.

.USAGE
.\start.ps1           # Starts BOTH backend and frontend in separate windows
.\start.ps1 backend   # Starts only backend in current window
.\start.ps1 frontend  # Starts only frontend in current window
#>
param(
    [ValidateSet("all", "both", "frontend", "backend")]
    [string]$Target = "all"
)

function Kill-Port {
    param([int]$Port)
    $killed = $false

    # Method 1: Get-NetTCPConnection
    try {
        $conns = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
        if ($conns) {
            $pids = $conns | Select-Object -ExpandProperty OwningProcess -Unique
            foreach ($p in $pids) {
                if ($p -and $p -gt 4) {
                    Write-Host "[kill-port] Terminating process on port $Port (PID: $p)..." -ForegroundColor Yellow
                    Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
                    $killed = $true
                }
            }
        }
    } catch {}

    # Method 2: netstat fallback
    $netstatLines = netstat -ano | Select-String ":$Port\s+.*LISTENING\s+(\d+)"
    foreach ($match in $netstatLines) {
        $p = [int]$match.Matches[0].Groups[1].Value
        if ($p -gt 4) {
            Write-Host "[kill-port] Terminating process on port $Port (PID: $p)..." -ForegroundColor Yellow
            taskkill /F /PID $p 2>$null
            $killed = $true
        }
    }

    if ($killed) {
        Start-Sleep -Milliseconds 800
        Write-Host "[kill-port] Port $Port freed successfully." -ForegroundColor Green
    } else {
        Write-Host "[kill-port] Port $Port is already free." -ForegroundColor Green
    }
}

# Ensure Node is discoverable
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    if (Test-Path "C:\Program Files\nodejs") {
        $env:PATH = "C:\Program Files\nodejs;$env:PATH"
    }
}

$backendDir = Join-Path $PSScriptRoot "backend"
$frontendDir = Join-Path $PSScriptRoot "frontend"

switch ($Target) {
    "backend" {
        Kill-Port 8000
        Set-Location $backendDir
        & .\start.ps1 -Port 8000
    }
    "frontend" {
        Kill-Port 5173
        Set-Location $frontendDir
        & .\start.ps1 -Port 5173
    }
    Default {
        Write-Host "=================================================" -ForegroundColor Cyan
        Write-Host "   SIH Full-Stack Dev Server Launcher            " -ForegroundColor Cyan
        Write-Host "=================================================" -ForegroundColor Cyan

        Kill-Port 8000
        Kill-Port 5173

        Write-Host ""
        Write-Host "Opening Backend (port 8000) in a new terminal..." -ForegroundColor Cyan
        Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$backendDir\start.ps1`""

        Start-Sleep -Seconds 1

        Write-Host "Opening Frontend (port 5173) in a new terminal..." -ForegroundColor Cyan
        Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$frontendDir\start.ps1`""

        Write-Host ""
        Write-Host "Both servers launched successfully!" -ForegroundColor Green
        Write-Host "Backend:  http://127.0.0.1:8000  (Docs: http://127.0.0.1:8000/docs)" -ForegroundColor White
        Write-Host "Frontend: http://127.0.0.1:5173" -ForegroundColor White
        Write-Host "=================================================" -ForegroundColor Cyan
    }
}

