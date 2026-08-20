@echo off
REM Startup script for NL-SQL Chatbot backend (Rosendin Electric / PostgreSQL).
REM Configuration is read from backend\.env.

cd /d %~dp0
set PORT=8002
if not "%1"=="" set PORT=%1

echo Starting NL-SQL Chatbot backend on port %PORT%...

if exist ..\.venv\Scripts\python.exe (
    ..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port %PORT% --reload
) else (
    python -m uvicorn app.main:app --host 0.0.0.0 --port %PORT% --reload
)
