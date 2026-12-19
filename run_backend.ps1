$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { throw "Backend virtual environment not found. Run .\setup_backend.ps1 first." }
& $python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --log-level info
