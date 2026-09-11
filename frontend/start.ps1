<#
.SYNOPSIS
Kills any existing process occupying port 5173 (or specified port) and starts the Vite frontend.
#>
param(
    [int]$Port = 5173
)

# Ensure Node.js and npm are in PATH if installed in standard location
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    if (Test-Path "C:\Program Files\nodejs") {
        $env:PATH = "C:\Program Files\nodejs;$env:PATH"
    }
}

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Starting Frontend on Port $Port       " -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# 1. Kill via Get-NetTCPConnection
$killed = $false
try {
    $connections = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
    if ($connections) {
        $pids = $connections | Select-Object -ExpandProperty OwningProcess -Unique
        foreach ($p in $pids) {
            if ($p -and $p -gt 4) {
                Write-Host "Killing process on port $Port (PID: $p)..." -ForegroundColor Yellow
                Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
                $killed = $true
            }
        }
    }
} catch {}

# 2. Fallback check via netstat
$netstatLines = netstat -ano | Select-String ":$Port\s+.*LISTENING\s+(\d+)"
foreach ($match in $netstatLines) {
    $p = [int]$match.Matches[0].Groups[1].Value
    if ($p -gt 4) {
        Write-Host "Killing process on port $Port (PID: $p)..." -ForegroundColor Yellow
        taskkill /F /PID $p 2>$null
        $killed = $true
    }
}

if ($killed) {
    Write-Host "Waiting 1 second for port to be released..." -ForegroundColor Gray
    Start-Sleep -Seconds 1
} else {
    Write-Host "Port $Port is free." -ForegroundColor Green
}

Set-Location -Path $PSScriptRoot
Write-Host "Launching Vite dev server on http://localhost:$Port..." -ForegroundColor Green
npm run dev -- --host 127.0.0.1 --port $Port

