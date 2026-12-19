param([switch]$SkipMedia)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$pythonLauncher = Get-Command py -ErrorAction SilentlyContinue
if (-not $pythonLauncher) { throw 'Python Launcher (py.exe) was not found. Install Python 3.13 from python.org and enable the launcher.' }
$pythonVersion = '3.13'
& py -3.13 --version *> $null
if ($LASTEXITCODE -ne 0) {
    & py -3 --version
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.13 or a current Python 3 installation was not found.' }
    $pythonVersion = ''
}

if (-not (Test-Path '.venv\Scripts\python.exe')) {
    if ($pythonVersion) { & py -3.13 -m venv .venv } else { & py -3 -m venv .venv }
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the virtual environment.' }
}
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Could not upgrade pip.' }
& $python -m pip install -r .\backend\requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Core dependency installation failed.' }

if (-not $SkipMedia) {
    Write-Host 'Installing OCR, PDF, audio and video extraction packages. Whisper downloads its model on first audio/video transcription.' -ForegroundColor Cyan
    & $python -m pip install -r .\backend\requirements-media.txt
    if ($LASTEXITCODE -ne 0) { throw 'Media dependency installation failed. Re-run setup_backend.ps1 after checking the pip error.' }
}

Write-Host ''
Write-Host 'Dependency setup finished.' -ForegroundColor Green
Write-Host 'External tools are also required: Tesseract OCR and FFmpeg.' -ForegroundColor Yellow
Write-Host 'Run .\check_environment.ps1 to see which capabilities are ready.' -ForegroundColor Cyan
Write-Host 'Then run .\run_backend.ps1 and .\run_frontend.ps1 in separate PowerShell windows.' -ForegroundColor Cyan
