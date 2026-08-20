# Stop PostgreSQL + backend (8002) + frontend (3003).
# Run from project root:
#   powershell -ExecutionPolicy Bypass -File .\stop-all.ps1

$ErrorActionPreference = "Continue"
$Root = $PSScriptRoot
$BackendPort = 8002
$FrontendPort = 3003
$PgData = "C:\Users\AshleyMathias\PostgresPortable\data"
$PgCtl = "C:\Users\AshleyMathias\PostgresPortable\pgsql\bin\pg_ctl.exe"

function Stop-PortListeners([int]$Port, [string]$Label) {
    $procIds = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique |
        Where-Object { $_ -gt 0 }
    foreach ($procId in $procIds) {
        Write-Host "Stopping $Label on port $Port (PID $procId)..." -ForegroundColor Yellow
        Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "Stopping frontend (port $FrontendPort)..." -ForegroundColor Cyan
Stop-PortListeners -Port $FrontendPort -Label "frontend"

Write-Host "Stopping backend (port $BackendPort)..." -ForegroundColor Cyan
Stop-PortListeners -Port $BackendPort -Label "backend"

if (Test-Path $PgCtl) {
    Write-Host "Stopping PostgreSQL..." -ForegroundColor Cyan
    & $PgCtl -D $PgData stop 2>&1 | Out-Null
    Write-Host "PostgreSQL stopped." -ForegroundColor Green
} else {
    Write-Host "PostgreSQL portable install not found; skipped." -ForegroundColor Yellow
}

Write-Host "Done." -ForegroundColor Green
