# TruthLens AI backend

The FastAPI backend uses SQLite and the included TF-IDF word/character + Logistic Regression artifact.

## Setup

From the project root, run ` .\setup_backend.ps1 ` in PowerShell. It installs core dependencies and the media Python packages from `backend/requirements-media.txt` by default. Tesseract OCR and FFmpeg are external Windows programs; verify them with ` .\check_environment.ps1 `.

Run ` .\run_backend.ps1 ` from the project root. The API listens at `http://127.0.0.1:8000`; docs are at `/docs`.

The first audio/video transcription downloads the configured faster-whisper model (`base.en` by default) and requires internet access. The model is cached for later use and reused in memory by the backend process.

## Main routes

`/health`, `/api/model/status`, `/api/model/metrics`, `/api/stats`, `/api/analytics`, `/api/capabilities`, `/api/analyze/text`, `/api/uploads`, `/api/investigations`, and `/api/investigations/{id}/process`.

File processing reports extraction status, extracted character count, classifier status and prediction independently. A missing prediction is not automatically labelled as a missing model.

## Boundaries

Text classification is not independent fact verification. OCR/transcription/frame sampling are extraction functions. The media authenticity endpoints calculate file integrity hashes only; no validated image/audio/video deepfake detector is included. The local authentication prototype is not tenant-isolated and is not production-ready for public deployment.
