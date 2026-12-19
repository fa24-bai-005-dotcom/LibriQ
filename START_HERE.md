# Start TruthLens AI

The ZIP includes a locally trained text model at `backend\model_artifacts\text_classifier.joblib`. Its saved evaluation is 93.10% accuracy on its recorded held-out split; this is not a guarantee of real-world misinformation detection. The aspirational 99.99% target has not been achieved or hardcoded.

## 1. Open the project

Extract the ZIP and open the inner `TruthLens-AI` folder in VS Code.

## 2. Install once (PowerShell)

From the inner `TruthLens-AI` project folder:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\setup_backend.ps1
```

This creates `.venv` and installs the core backend plus OCR, PDF, audio and video Python packages. Whisper model weights are downloaded the first time audio/video transcription runs, so the first transcription requires internet access and can take longer. Later runs use the cached model.

Tesseract OCR and FFmpeg are separate Windows programs. Tesseract can be installed at `C:\Program Files\Tesseract-OCR\tesseract.exe` or added to PATH. FFmpeg must be on PATH. Your prior environment reported both executables installed. Check current readiness with:

```powershell
.\check_environment.ps1
```

For text-only installation, run ` .\setup_backend.ps1 -SkipMedia ` instead.

## 3. Start backend — Terminal 1

```powershell
.\run_backend.ps1
```

Health: `http://127.0.0.1:8000/health` · API docs: `http://127.0.0.1:8000/docs`.

## 4. Start frontend — Terminal 2

```powershell
.\run_frontend.ps1
```

Open `http://127.0.0.1:5500`.

## 5. Dashboard and Demo Mode

Demo Mode is OFF by default. OFF shows only SQLite investigation records and evaluation metrics tied to the deployed model version. ON shows clearly labelled sample records held only in the browser; they are not written to the database. Switching OFF returns to the real database view.

## 6. Test each input type

- Text: paste an English article or upload TXT/MD/CSV.
- Image: upload a readable screenshot; OCR extracts English words.
- Audio: upload an English voice note. The first run downloads the Whisper `base.en` model weights.
- Video: samples up to 12 frames for OCR and attempts audio extraction/transcription through FFmpeg and Whisper.
- PDF: extracts its text layer and attempts English OCR on sparse/scanned pages.

A file can be processed successfully without yielding enough readable text for classification. The backend reports extraction status, extracted character count, model status and prediction separately.

## 7. Train a new model (optional)

Prepare a reviewed CSV containing `text,label`; include `source` or `event_id` where possible for group-aware splitting. Then:

```powershell
cd backend
..\.venv\Scripts\python.exe train_text_model.py datasets\raw\your_reviewed_dataset.csv
cd ..
```

The training script validates a candidate model before replacing the deployed model atomically. Report measured metrics honestly; do not force or claim 99.99% accuracy.

## 8. Run tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest .\backend\tests -q
```

## Important limitations

The text model classifies extracted English words; it does not establish factual truth. No validated image/audio/video deepfake detector is bundled. OCR, transcription, sampled frames and SHA-256 hashes are extraction/integrity capabilities, not authenticity verdicts. News retrieval results are leads and need source review. The local authentication prototype is not tenant-isolated and should not be exposed publicly without production security work.
