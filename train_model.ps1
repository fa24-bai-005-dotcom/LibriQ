$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path '.\.venv\Scripts\python.exe')) { throw 'Virtual environment missing. Run .\setup_backend.ps1 first.' }
& .\.venv\Scripts\python.exe .\backend\train_all.py
