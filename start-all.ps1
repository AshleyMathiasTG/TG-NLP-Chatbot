# Start PostgreSQL + backend (8002) + frontend (3003) for TG Data Chatbot.
# Run from project root:
#   powershell -ExecutionPolicy Bypass -File .\start-all.ps1
#
# Optional: -Force  kills anything already listening on 8002/3003 before starting.

param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$LogDir = Join-Path $Root "logs"
$BackendPort = 8002
$FrontendPort = 3003
$PostgresPort = 5433

function Write-Step($msg) {
    Write-Host ""
    Write-Host "==> $msg" -ForegroundColor Cyan
}

function Test-PortListening([int]$Port) {
    $c = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
    return $null -ne $c
}

function Stop-PortListeners([int]$Port, [string]$Label) {
    $procIds = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique |
        Where-Object { $_ -gt 0 }
    foreach ($procId in $procIds) {
        Write-Host "  Stopping $Label on port $Port (PID $procId)..." -ForegroundColor Yellow
        Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
    }
}

function Wait-ForPort([int]$Port, [int]$TimeoutSec = 60) {
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        if (Test-PortListening $Port) { return $true }
        Start-Sleep -Seconds 1
    }
    return $false
}

function Wait-ForHttp([string]$Url, [int]$TimeoutSec = 90) {
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        try {
            $r = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
            if ($r.StatusCode -eq 200) { return $true }
        } catch {
            # still starting
        }
        Start-Sleep -Seconds 2
    }
    return $false
}

# --- Preflight ---
if (-not (Test-Path $VenvPython)) {
    Write-Host "Missing venv. Run first: powershell -ExecutionPolicy Bypass -File .\setup.ps1" -ForegroundColor Red
    exit 1
}

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

if ($Force) {
    Write-Step "Freeing ports $BackendPort / $FrontendPort (if in use)"
    Stop-PortListeners -Port $BackendPort -Label "backend"
    Stop-PortListeners -Port $FrontendPort -Label "frontend"
    Start-Sleep -Seconds 1
}

# --- 1) PostgreSQL ---
Write-Step "Starting PostgreSQL on port $PostgresPort"
& (Join-Path $Root "start_postgres.ps1")
if (-not (Wait-ForPort $PostgresPort 45)) {
    Write-Host "PostgreSQL did not open port $PostgresPort in time." -ForegroundColor Red
    exit 1
}
Write-Host "  PostgreSQL is listening on $PostgresPort." -ForegroundColor Green

# --- 2) Backend ---
Write-Step "Starting backend on http://localhost:$BackendPort"
$backendLog = Join-Path $LogDir "backend.log"
if (Test-PortListening $BackendPort) {
    Write-Host "  Port $BackendPort already in use. Use -Force or run .\stop-all.ps1" -ForegroundColor Yellow
} else {
    $backendArgs = @(
        "-NoExit",
        "-Command",
        "Set-Location '$BackendDir'; & '$VenvPython' -m uvicorn app.main:app --host 0.0.0.0 --port $BackendPort 2>&1 | Tee-Object -FilePath '$backendLog'"
    )
    Start-Process -FilePath "powershell.exe" -ArgumentList $backendArgs -WindowStyle Minimized | Out-Null
    if (-not (Wait-ForHttp "http://localhost:$BackendPort/docs" 120)) {
        Write-Host "  Backend did not respond in time. Check $backendLog" -ForegroundColor Red
        exit 1
    }
    Write-Host "  Backend ready. Log: $backendLog" -ForegroundColor Green
}

# --- 3) Frontend ---
Write-Step "Starting frontend on http://localhost:$FrontendPort"
$frontendLog = Join-Path $LogDir "frontend.log"
if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "  node_modules missing. Run: cd frontend; npm install" -ForegroundColor Red
    exit 1
}

if (Test-PortListening $FrontendPort) {
    Write-Host "  Port $FrontendPort already in use. Use -Force or run .\stop-all.ps1" -ForegroundColor Yellow
} else {
    $env:PORT = "$FrontendPort"
    $env:BROWSER = "none"
    $env:REACT_APP_API_URL = "http://localhost:$BackendPort"
    $env:REACT_APP_API_TIMEOUT = "120000"

    $frontendCmd = "Set-Location '$FrontendDir'; `$env:PORT='$FrontendPort'; `$env:BROWSER='none'; `$env:REACT_APP_API_URL='http://localhost:$BackendPort'; `$env:REACT_APP_API_TIMEOUT='120000'; npm start 2>&1 | Tee-Object -FilePath '$frontendLog'"
    Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoExit", "-Command", $frontendCmd) -WindowStyle Normal | Out-Null
    if (-not (Wait-ForPort $FrontendPort 180)) {
        Write-Host "  Frontend did not open port $FrontendPort in time. Check $frontendLog" -ForegroundColor Yellow
    } else {
        Write-Host "  Frontend starting. Log: $frontendLog" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "All services launched." -ForegroundColor Green
Write-Host "  App:     http://localhost:$FrontendPort"
Write-Host "  API:     http://localhost:$BackendPort"
Write-Host "  API docs http://localhost:$BackendPort/docs"
Write-Host ""
Write-Host "Stop everything:  powershell -ExecutionPolicy Bypass -File .\stop-all.ps1"
