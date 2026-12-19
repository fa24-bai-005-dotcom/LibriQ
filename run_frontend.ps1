$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "frontend")
Write-Host "TruthLens frontend: http://127.0.0.1:5500" -ForegroundColor Cyan
py -3.13 -m http.server 5500 --bind 127.0.0.1
