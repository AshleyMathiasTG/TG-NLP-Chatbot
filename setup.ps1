# =============================================================
# TG Data Chatbot — one-shot venv + dependencies + DB setup
# Run from project root: powershell -ExecutionPolicy Bypass -File .\setup.ps1
# =============================================================
$ErrorActionPreference = "Stop"

$Root = $PSScriptRoot
$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating venv at $Root\.venv ..." -ForegroundColor Cyan
    python -m venv (Join-Path $Root ".venv")
}

Write-Host "Upgrading pip..." -ForegroundColor Cyan
& $VenvPython -m pip install --upgrade pip setuptools wheel | Out-Null

Write-Host "Installing backend requirements..." -ForegroundColor Cyan
& $VenvPython -m pip install -r (Join-Path $Root "backend\requirements.txt")

Write-Host ""
Write-Host "Running PostgreSQL setup (interactive)..." -ForegroundColor Cyan
& $VenvPython (Join-Path $Root "backend\migrations\setup_postgres.py")

Write-Host ""
Write-Host "Setup complete." -ForegroundColor Green
Write-Host "To activate the venv in future sessions:"
Write-Host "  .\.venv\Scripts\Activate.ps1"
