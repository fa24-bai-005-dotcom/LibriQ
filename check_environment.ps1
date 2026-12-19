$ErrorActionPreference = 'Continue'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    Write-Host 'Virtual environment missing. Run .\setup_backend.ps1 first.' -ForegroundColor Red
    exit 1
}
$check = @'
import importlib.util
names = {'Pillow':'PIL', 'pytesseract':'pytesseract', 'faster-whisper':'faster_whisper', 'OpenCV':'cv2', 'PyMuPDF':'fitz'}
for label, module in names.items():
    print(f'{label}: {"READY" if importlib.util.find_spec(module) else "MISSING"}')
'@
& $python -c $check
$tess = Get-Command tesseract -ErrorAction SilentlyContinue
if (-not $tess -and (Test-Path "$env:ProgramFiles\Tesseract-OCR\tesseract.exe")) { $tess = Get-Item "$env:ProgramFiles\Tesseract-OCR\tesseract.exe" }
$ffmpeg = Get-Command ffmpeg -ErrorAction SilentlyContinue
Write-Host ('Tesseract executable: ' + $(if ($tess) { 'READY' } else { 'MISSING - install Tesseract OCR' }))
Write-Host ('FFmpeg executable: ' + $(if ($ffmpeg) { 'READY' } else { 'MISSING - install FFmpeg and add it to PATH' }))
Write-Host 'Whisper model weights download on first audio/video transcription.' -ForegroundColor Yellow
