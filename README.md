# TruthLens AI — Local News Investigation Platform

TruthLens AI is a local-first misinformation investigation workspace built with FastAPI, SQLite and a static HTML/CSS/JavaScript frontend. It keeps text classification separate from independent claim verification: a model prediction is a learned label, not proof that a statement is true or false.

## Current build

- English-only text analysis, with optional OCR, audio transcription, video-frame extraction and PDF text extraction.
- Local TF-IDF word/character + Logistic Regression text classifier included at `backend/model_artifacts/text_classifier.joblib`.
- FastAPI model lifecycle with startup load, safe test prediction, `READY / LOADING / MISSING / ERROR` states, and in-memory last-known-good model retention if a replacement artifact fails validation.
- SQLite-backed overview and analytics. The regular dashboard does not generate invented case counts, headlines or chart points.
- Separate **Demo Mode**, OFF by default. It displays labelled illustrative sample records in the browser only and never inserts them into SQLite.
- Official ocean-teal palette: `#031716`, `#032F30`, `#0A7075`, `#0C969C`, `#6BA3BE`, `#274D60`.
- Original Lens robot hero and its interactions retained.
- Existing evidence research, source registry, explanations, account prototype, reports and deterministic investigation workflow retained.

## Model result currently included

The included artifact is `TF-IDF word+character Logistic Regression`, version `0.1.0`. Its saved held-out test report records **93.10% accuracy** on 1,261 test rows (6,305 total rows in that recorded evaluation). This is a dataset-specific result, not a real-world truth score. The separate model-comparison report records a different benchmark run and must not be mistaken for the deployed artifact's metrics. Metrics are shown as deployed metrics only when their model version matches the loaded artifact.

The requested 99.99% is an aspirational target, not an achieved result. The ZIP does not include the original full training CSV, so this update does not claim a newly trained or improved accuracy score. The training script deduplicates text, uses a held-out split (and group split when `source` or `event_id` is available), reports detailed metrics and validates a candidate artifact before atomic replacement.

## Requirements

- Windows 10/11; Python 3.13 recommended.
- Core packages: `backend/requirements.txt`.
- Media packages: `backend/requirements-media.txt` (installed by default). Tesseract and FFmpeg are separate Windows system prerequisites for OCR and video audio extraction.

## Setup and run (PowerShell)

Open PowerShell in the inner `TruthLens-AI` project folder:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\setup_backend.ps1
.\run_backend.ps1
```

Open a second PowerShell terminal in the same project folder:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\run_frontend.ps1
```

Open `http://127.0.0.1:5500`. API documentation: `http://127.0.0.1:8000/docs`. Backend health: `http://127.0.0.1:8000/health`.

The setup script installs the media Python dependencies by default. Tesseract and FFmpeg are separate Windows system prerequisites; run `.\check_environment.ps1` to verify them. Whisper model weights download on first transcription. No `--reload` is used by the provided backend script, so unrelated dataset and model-file changes do not repeatedly restart the service. The browser's centralized health manager checks the backend/model about every 10 seconds.

## Core API routes

- `GET /health` — API, database and detailed model health state.
- `GET /api/model/status` — model lifecycle state.
- `GET /api/model/metrics` — evaluation metrics for the deployed model version only.
- `GET /api/stats` — actual SQLite counts, verdicts, activity and recent cases.
- `GET /api/analytics` — recorded event activity, content types, measured durations and success/failure counts.
- `POST /api/analyze/text` — classify and save a text investigation.
- `POST /api/uploads` — save a supported file and create an investigation.
- `POST /api/investigations/{id}/process` — run available local extraction tools.
- `GET /api/investigations` — saved case history.

## Retrain from your own reviewed data

Prepare a documented CSV with `text,label` columns. Optional `source` or `event_id` columns enable group-aware separation. Do not use test data for training and do not duplicate articles across splits.

```powershell
cd backend
..\.venv\Scripts\python.exe train_text_model.py datasets\raw\your_reviewed_dataset.csv
cd ..
```

The candidate model is loaded and test-predicted before it atomically replaces the previous artifact. The measured metrics are written with the same model version. The previous in-memory model remains usable if candidate validation fails.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest .\backend\tests -q
```

## Boundaries

- No validated image, audio or video deepfake detector is bundled. OCR, transcription, frame extraction and file hashes are processing/integrity capabilities, not authenticity verdicts.
- Search results are leads; inspect original sources and primary evidence.
- Model probabilities are class probabilities, not probabilities that a claim is true.
- The current authentication prototype is not tenant-isolated. Do not expose it publicly without production security, HTTPS, backups and privacy review.
