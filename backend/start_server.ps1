# Startup script for NL-SQL Chatbot backend (Rosendin Electric / PostgreSQL).
# All configuration lives in backend/.env — this script just launches uvicorn.

Param(
    [int]$Port = 8002
)

$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot

Write-Host "Starting NL-SQL Chatbot backend on port $Port..." -ForegroundColor Green

$venvPython = Join-Path $PSScriptRoot "..\.venv\Scripts\python.exe"
if (-Not (Test-Path $venvPython)) {
    $venvPython = "python"
}

& $venvPython -m uvicorn app.main:app --host 0.0.0.0 --port $Port --reload

Pop-Location
