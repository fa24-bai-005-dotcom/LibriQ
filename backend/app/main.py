from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
import logging
import threading
from contextlib import asynccontextmanager
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import joblib
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parents[1]
DB_PATH = BASE_DIR / "data" / "truthlens.db"
UPLOAD_DIR = BASE_DIR / "uploads"
MODEL_PATH = BASE_DIR / "model_artifacts" / "text_classifier.joblib"
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
ALLOWED_EXTENSIONS = {".txt", ".md", ".csv", ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aac", ".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".pdf"}

logger = logging.getLogger('truthlens')
MODEL_LOCK = threading.RLock()
_model_state = {'status': 'LOADING', 'loaded_at': None, 'error': None, 'bundle': None, 'mtime': None}

@asynccontextmanager
async def lifespan(application: FastAPI):
    init_db()
    from .advanced_services import init_advanced_db
    init_advanced_db()
    initialize_model()
    yield


app = FastAPI(title="TruthLens AI API", version="0.2.0", description="Local-first investigation backend with verified model lifecycle and database-backed analytics.", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500", "http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

class TextAnalysisRequest(BaseModel):
    text: str = Field(min_length=20, max_length=50000)
    source: Optional[str] = Field(default=None, max_length=500)
    language: str = Field(default="auto", pattern="^(auto|en)$")


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    (BASE_DIR / "data").mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (BASE_DIR / "model_artifacts").mkdir(parents=True, exist_ok=True)
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS investigations (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            input_type TEXT NOT NULL,
            source TEXT,
            original_text TEXT,
            language TEXT NOT NULL DEFAULT 'auto',
            status TEXT NOT NULL DEFAULT 'created',
            model_status TEXT NOT NULL DEFAULT 'not_trained',
            prediction_json TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS uploaded_files (
            id TEXT PRIMARY KEY,
            investigation_id TEXT NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
            original_name TEXT NOT NULL,
            stored_name TEXT NOT NULL,
            extension TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            sha256 TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS saved_evidence (
            id TEXT PRIMARY KEY,
            investigation_id TEXT NOT NULL REFERENCES investigations(id) ON DELETE CASCADE,
            title TEXT NOT NULL,
            evidence_text TEXT NOT NULL,
            source TEXT,
            created_at TEXT NOT NULL,
            UNIQUE(investigation_id)
        );
        CREATE INDEX IF NOT EXISTS idx_investigations_created ON investigations(created_at DESC);
        CREATE TABLE IF NOT EXISTS analysis_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            investigation_id TEXT NOT NULL,
            created_at TEXT NOT NULL,
            input_type TEXT NOT NULL,
            verdict TEXT,
            model_version TEXT,
            duration_ms REAL,
            success INTEGER NOT NULL DEFAULT 1,
            error_type TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_evidence_created ON saved_evidence(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_analysis_events_created ON analysis_events(created_at DESC);
        """)
        columns = {row['name'] for row in conn.execute("PRAGMA table_info(investigations)").fetchall()}
        for name, declaration in {'processing_duration_ms': 'REAL', 'model_version': 'TEXT'}.items():
            if name not in columns:
                conn.execute(f"ALTER TABLE investigations ADD COLUMN {name} {declaration}")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def row_to_dict(row: sqlite3.Row) -> dict:
    item = dict(row)
    if item.get("prediction_json"):
        item["prediction"] = json.loads(item.pop("prediction_json"))
    else:
        item.pop("prediction_json", None)
        item["prediction"] = None
    return item


@app.get("/")
def root():
    return {"name": "TruthLens AI API", "status": "running", "version": app.version, "docs": "/docs", "mode": "local-first"}


@app.get("/health")
def health():
    state = model_health()
    return {"status": "ok", "database": "sqlite",
            "text_model": "available" if state["status"] == "READY" else state["status"].lower(),
            "model": state, "media_pipeline": "optional_dependencies",
            "data_cutoff": "2026-12-13", "message": "Backend ready. Model state: " + state["status"] + "."}


def _load_bundle_from_disk():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model artifact not found: {MODEL_PATH.name}")
    bundle = joblib.load(MODEL_PATH)
    if not isinstance(bundle, dict) or "model" not in bundle:
        raise ValueError("Model artifact must contain a 'model' pipeline.")
    bundle["model"].predict(["TruthLens startup validation sample with enough words to test the classifier."])
    return bundle


def initialize_model():
    with MODEL_LOCK:
        _model_state.update(status="LOADING", error=None)
        try:
            bundle = _load_bundle_from_disk()
            _model_state.update(status="READY", bundle=bundle, mtime=MODEL_PATH.stat().st_mtime_ns,
                                loaded_at=now_iso(), error=None)
            logger.info("TruthLens model ready: %s v%s", bundle.get("model_name"), bundle.get("model_version"))
        except FileNotFoundError as exc:
            _model_state.update(status="MISSING", bundle=None, mtime=None, error=str(exc))
            logger.warning("TruthLens model missing: %s", exc)
        except Exception as exc:
            _model_state.update(status="ERROR", bundle=None, mtime=None, error=f"{type(exc).__name__}: {exc}")
            logger.exception("TruthLens model initialization failed")


def model_health():
    with MODEL_LOCK:
        if MODEL_PATH.exists():
            try:
                current_mtime = MODEL_PATH.stat().st_mtime_ns
                if _model_state.get("status") != "READY" or _model_state.get("mtime") != current_mtime:
                    old_bundle = _model_state.get("bundle")
                    try:
                        candidate = _load_bundle_from_disk()
                        _model_state.update(status="READY", bundle=candidate, mtime=current_mtime,
                                            loaded_at=now_iso(), error=None)
                    except Exception as exc:
                        if old_bundle is not None:
                            _model_state.update(status="READY", bundle=old_bundle, mtime=current_mtime,
                                error=f"Replacement rejected; previous model retained: {type(exc).__name__}")
                        else:
                            _model_state.update(status="ERROR", bundle=None, error=f"{type(exc).__name__}: {exc}")
            except OSError as exc:
                if _model_state.get("bundle") is None:
                    _model_state.update(status="ERROR", error=str(exc))
        elif _model_state.get("bundle") is None:
            _model_state.update(status="MISSING", error=f"Model artifact not found: {MODEL_PATH.name}")
        bundle = _model_state.get("bundle")
        metrics = None
        metrics_path = MODEL_PATH.parent / "text_classifier_metrics.json"
        if bundle and metrics_path.exists():
            try:
                candidate = json.loads(metrics_path.read_text(encoding="utf-8"))
                if candidate.get("model_version") == bundle.get("model_version"):
                    metrics = candidate
            except Exception:
                pass
        return {"status": _model_state["status"], "model_name": bundle.get("model_name") if bundle else None,
                "model_version": bundle.get("model_version") if bundle else None,
                "loaded_at": _model_state.get("loaded_at"), "metrics": metrics,
                "error": _model_state.get("error")}


def load_model_bundle():
    state = model_health()
    return _model_state.get("bundle") if state["status"] == "READY" else None


def predict_text(text: str):
    if not text or len(text.strip()) < 20:
        return None
    bundle = load_model_bundle()
    if not bundle:
        return None
    try:
        model = bundle["model"]
        predicted = str(model.predict([text])[0])
        probabilities = None
        uncertainty = margin = None
        if hasattr(model, "predict_proba"):
            raw = model.predict_proba([text])[0]
            probabilities = {str(label): round(float(score), 6) for label, score in zip(model.classes_, raw)}
            import math
            entropy = -sum(float(p) * math.log(max(float(p), 1e-12)) for p in raw)
            uncertainty = round(entropy / math.log(len(raw)), 6) if len(raw) > 1 else 0.0
            ordered = sorted((float(p) for p in raw), reverse=True)
            margin = round(ordered[0] - ordered[1], 6) if len(ordered) > 1 else 1.0
        return {"label": predicted, "class_probabilities": probabilities,
                "uncertainty_index": uncertainty, "top_class_margin": margin,
                "model_name": bundle.get("model_name", "unknown"), "model_version": bundle.get("model_version", "1")}
    except Exception as exc:
        logger.exception("Model inference failed")
        raise HTTPException(status_code=500, detail=f"Model inference failed: {type(exc).__name__}")


@app.post("/api/analyze/text")
def analyze_text(payload: TextAnalysisRequest):
    started = time.perf_counter()
    investigation_id = "TL-" + uuid.uuid4().hex[:10].upper()
    try:
        prediction = predict_text(payload.text)
    except Exception as exc:
        duration_ms = round((time.perf_counter() - started) * 1000, 3)
        with db() as conn:
            conn.execute("INSERT INTO analysis_events (investigation_id,created_at,input_type,duration_ms,success,error_type) VALUES (?,?,?,?,0,?)",
                         (investigation_id, now_iso(), "text", duration_ms, type(exc).__name__))
        raise
    duration_ms = round((time.perf_counter() - started) * 1000, 3)
    model_status_value = "completed" if prediction else ("model_missing" if model_health()["status"] != "READY" else "prediction_unavailable")
    title = next((line.strip() for line in payload.text.splitlines() if line.strip()), "Text investigation")[:180]
    with db() as conn:
        conn.execute("""INSERT INTO investigations
            (id,title,input_type,source,original_text,language,status,model_status,prediction_json,created_at,processing_duration_ms,model_version)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (investigation_id,title,"text",payload.source,payload.text,payload.language,
             "completed" if prediction else "prediction_unavailable",model_status_value,json.dumps(prediction) if prediction else None,
             now_iso(),duration_ms,prediction.get("model_version") if prediction else None))
        conn.execute("INSERT INTO analysis_events (investigation_id,created_at,input_type,verdict,model_version,duration_ms,success) VALUES (?,?,?,?,?,?,1)",
            (investigation_id,now_iso(),"text",prediction.get("label") if prediction else None,
             prediction.get("model_version") if prediction else None,duration_ms))
    response_status = "completed" if prediction else ("saved_waiting_for_model" if model_status_value == "model_missing" else "prediction_unavailable")
    return {"investigation_id":investigation_id,"status":response_status,
            "input_type":"text","model_status":model_status_value,"processing_duration_ms":duration_ms,"prediction":prediction,
            "notice":("No healthy trained model is available. The text was saved without a prediction." if model_status_value == "model_missing" else
                      "The model did not return a prediction for this text. The text was saved." if not prediction else
                      "Prediction generated by the locally trained model. This is a model classification, not independent fact verification.")}


@app.post("/api/uploads")
async def upload_file(file: UploadFile = File(...), language: str = Form("auto")):
    original_name = Path(file.filename or "upload").name
    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail=f"Unsupported file extension: {extension or '(none)'}")
    investigation_id = "TL-" + uuid.uuid4().hex[:10].upper()
    stored_name = uuid.uuid4().hex + extension
    destination = UPLOAD_DIR / stored_name
    digest = hashlib.sha256()
    size = 0
    try:
        with destination.open("wb") as out:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(status_code=413, detail="Maximum upload size is 20 MB in this milestone.")
                digest.update(chunk)
                out.write(chunk)
    except Exception:
        destination.unlink(missing_ok=True)
        raise
    mime = (file.content_type or "").lower()
    if extension in {".txt", ".md"}:
        input_type = "text_file"
    elif extension == ".pdf":
        input_type = "document"
    elif extension in {".png", ".jpg", ".jpeg", ".webp"}:
        input_type = "image"
    elif extension in {".wav", ".mp3", ".m4a"}:
        input_type = "audio"
    elif extension in {".mp4", ".mov", ".mkv", ".webm"}:
        input_type = "video"
    else:
        input_type = "document"
    with db() as conn:
        conn.execute("INSERT INTO investigations (id,title,input_type,language,status,model_status,created_at) VALUES (?,?,?,?,?,?,?)", (investigation_id, original_name[:180], input_type, language, "uploaded", "not_started", now_iso()))
        conn.execute("INSERT INTO uploaded_files (id,investigation_id,original_name,stored_name,extension,size_bytes,sha256,created_at) VALUES (?,?,?,?,?,?,?,?)", (uuid.uuid4().hex, investigation_id, original_name, stored_name, extension, size, digest.hexdigest(), now_iso()))
        conn.execute("INSERT INTO analysis_events (investigation_id,created_at,input_type,success) VALUES (?,?,?,1)", (investigation_id, now_iso(), input_type))
    return {"investigation_id": investigation_id, "filename": original_name, "input_type": input_type, "size_bytes": size, "sha256": digest.hexdigest(), "processing_status": "uploaded_ready_for_extraction", "analyze_endpoint": f"/api/investigations/{investigation_id}/process", "notice": "File safely stored. Run the process endpoint to extract text/frames/audio. Extraction is not an authenticity verdict."}


@app.get("/api/investigations")
def list_investigations(limit: int = 50):
    limit = max(1, min(limit, 100))
    with db() as conn:
        rows = conn.execute("SELECT * FROM investigations ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    return {"items": [row_to_dict(r) for r in rows], "count": len(rows)}


@app.get("/api/investigations/{investigation_id}")
def get_investigation(investigation_id: str):
    with db() as conn:
        row = conn.execute("SELECT * FROM investigations WHERE id = ?", (investigation_id,)).fetchone()
        files = conn.execute("SELECT original_name,extension,size_bytes,sha256,created_at FROM uploaded_files WHERE investigation_id = ?", (investigation_id,)).fetchall()
    if row is None:
        raise HTTPException(status_code=404, detail="Investigation not found")
    return {**row_to_dict(row), "files": [dict(f) for f in files]}


@app.get("/api/stats")
def stats():
    with db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM investigations").fetchone()[0]
        by_type = conn.execute("SELECT input_type,COUNT(*) AS total FROM investigations GROUP BY input_type").fetchall()
        verdicts = conn.execute("SELECT lower(json_extract(prediction_json,'$.label')) AS verdict,COUNT(*) AS total FROM investigations WHERE prediction_json IS NOT NULL GROUP BY verdict").fetchall()
        recent = conn.execute("SELECT * FROM investigations ORDER BY created_at DESC LIMIT 5").fetchall()
        daily = conn.execute("SELECT substr(created_at,1,10) AS day,COUNT(*) AS total,SUM(CASE WHEN lower(json_extract(prediction_json,'$.label'))='fake' THEN 1 ELSE 0 END) AS fake,SUM(CASE WHEN lower(json_extract(prediction_json,'$.label'))='real' THEN 1 ELSE 0 END) AS real FROM investigations GROUP BY day ORDER BY day DESC LIMIT 30").fetchall()
    return {"total_investigations":total,"by_type":{r["input_type"]:r["total"] for r in by_type},
            "verdicts":{str(r["verdict"]):r["total"] for r in verdicts if r["verdict"]},
            "daily_activity":[dict(r) for r in reversed(daily)],"recent":[row_to_dict(r) for r in recent],
            "model":model_health(),"data_source":"local SQLite database"}


@app.get("/api/analytics")
def analytics():
    with db() as conn:
        daily=conn.execute("SELECT substr(created_at,1,10) AS day,COUNT(*) AS total FROM analysis_events GROUP BY day ORDER BY day").fetchall()
        weekly=conn.execute("SELECT strftime('%Y-W%W',created_at) AS week,COUNT(*) AS total FROM analysis_events GROUP BY week ORDER BY week").fetchall()
        types=conn.execute("SELECT input_type,COUNT(*) AS total FROM analysis_events GROUP BY input_type").fetchall()
        verdicts=conn.execute("SELECT verdict,COUNT(*) AS total FROM analysis_events WHERE verdict IS NOT NULL GROUP BY verdict").fetchall()
        duration=conn.execute("SELECT COUNT(duration_ms) AS samples,AVG(duration_ms) AS average_ms,MIN(duration_ms) AS min_ms,MAX(duration_ms) AS max_ms FROM analysis_events WHERE duration_ms IS NOT NULL").fetchone()
        outcomes=conn.execute("SELECT success,COUNT(*) AS total FROM analysis_events GROUP BY success").fetchall()
    outcome_counts={str(r["success"]):r["total"] for r in outcomes}
    outcome_total=sum(outcome_counts.values())
    return {"daily_activity":[dict(r) for r in daily],"weekly_activity":[dict(r) for r in weekly],
            "content_types":{r["input_type"]:r["total"] for r in types},
            "verdicts":{str(r["verdict"]):r["total"] for r in verdicts},"processing_time":dict(duration),
            "outcomes":outcome_counts,"success_rate":(outcome_counts.get("1",0)/outcome_total) if outcome_total else None,
            "failure_rate":(outcome_counts.get("0",0)/outcome_total) if outcome_total else None,
            "data_source":"analysis_events in local SQLite","empty":len(daily)==0}


@app.post("/api/investigations/{investigation_id}/process")
def process_investigation_upload(investigation_id: str):
    """Extract supported local file content and classify extracted English text."""
    from .media_processing import process_upload

    with db() as conn:
        row = conn.execute(
            "SELECT stored_name, extension FROM uploaded_files WHERE investigation_id=? ORDER BY created_at DESC LIMIT 1",
            (investigation_id,),
        ).fetchone()
        inv = conn.execute(
            "SELECT language,input_type,title FROM investigations WHERE id=?", (investigation_id,)
        ).fetchone()
    if row is None or inv is None:
        raise HTTPException(status_code=404, detail="Investigation or uploaded file not found")

    path = UPLOAD_DIR / row["stored_name"]
    if not path.exists():
        raise HTTPException(status_code=404, detail="Stored upload is missing")

    started = time.perf_counter()
    try:
        result = process_upload(path, inv["language"] or "auto")
    except Exception as exc:
        duration_ms = round((time.perf_counter() - started) * 1000, 3)
        with db() as conn:
            conn.execute(
                "UPDATE investigations SET status=?,model_status=?,processing_duration_ms=? WHERE id=?",
                ("processing_error", "not_run", duration_ms, investigation_id),
            )
            conn.execute(
                "INSERT INTO analysis_events (investigation_id,created_at,input_type,duration_ms,success,error_type) VALUES (?,?,?,?,0,?)",
                (investigation_id, now_iso(), inv["input_type"], duration_ms, type(exc).__name__),
            )
        logger.exception("Upload processing failed for %s", investigation_id)
        raise HTTPException(status_code=500, detail=f"File processing failed: {type(exc).__name__}") from exc

    duration_ms = round((time.perf_counter() - started) * 1000, 3)
    extraction = result.get("extraction") or {}
    extracted = extraction.get("text") if isinstance(extraction, dict) else None
    if not extracted and result.get("input_type") == "video" and isinstance(extraction, dict):
        extracted = (extraction.get("audio") or {}).get("text")
    extracted = extracted.strip() if isinstance(extracted, str) else ""

    prediction = predict_text(extracted) if len(extracted) >= 20 else None
    model_ready = model_health()["status"] == "READY"
    if prediction:
        processing_status, model_status_value = "completed", "completed"
    elif not extracted:
        processing_status, model_status_value = "no_text_extracted", "not_run"
    elif len(extracted) < 20:
        processing_status, model_status_value = "text_too_short", "not_run"
    elif not model_ready:
        processing_status, model_status_value = "model_unavailable", "model_missing"
    else:
        processing_status, model_status_value = "prediction_unavailable", "prediction_unavailable"

    extraction_status = extraction.get("status", "unknown") if isinstance(extraction, dict) else "unknown"
    successful = 1 if prediction or extracted else 0
    with db() as conn:
        conn.execute(
            """UPDATE investigations SET original_text=?, status=?, model_status=?, prediction_json=?,
               processing_duration_ms=?, model_version=? WHERE id=?""",
            (
                extracted[:100000] if extracted else None,
                processing_status,
                model_status_value,
                json.dumps(prediction) if prediction else None,
                duration_ms,
                prediction.get("model_version") if prediction else None,
                investigation_id,
            ),
        )
        conn.execute(
            """INSERT INTO analysis_events
               (investigation_id,created_at,input_type,verdict,model_version,duration_ms,success,error_type)
               VALUES (?,?,?,?,?,?,?,?)""",
            (
                investigation_id, now_iso(), inv["input_type"],
                prediction.get("label") if prediction else None,
                prediction.get("model_version") if prediction else None,
                duration_ms, successful,
                None if successful else str(extraction.get("detail") or extraction_status)[:120],
            ),
        )

    return {
        "investigation_id": investigation_id,
        **result,
        "prediction": prediction,
        "model_status": model_status_value,
        "processing_status": processing_status,
        "extraction_status": extraction_status,
        "extracted_characters": len(extracted),
        "processed_at": now_iso(),
        "processing_duration_ms": duration_ms,
        "evidence_cutoff": "2026-12-13",
        "notice": (
            "Classification completed. This is a text-model prediction, not independent fact verification."
            if prediction else
            "No text was extracted. Check the extraction status and required media dependencies."
            if not extracted else
            "Text was extracted, but it was shorter than the 20-character minimum for classification."
            if len(extracted) < 20 else
            "Text was extracted, but the trained model is unavailable or did not return a prediction."
        ),
        "important_limit": "Model percentages are class probabilities, not proof that a claim is true/false or that media is authentic.",
    }

@app.get("/api/capabilities")
def capabilities():
    """Report actually available local tools, including external executables."""
    from importlib.util import find_spec
    from .media_processing import _find_executable

    tesseract_path = _find_executable("tesseract")
    ffmpeg_path = _find_executable("ffmpeg")
    ocr_packages = bool(find_spec("pytesseract") and find_spec("PIL"))
    return {
        "text_classifier": model_health()["status"] == "READY",
        "ocr": ocr_packages and bool(tesseract_path),
        "ocr_python_packages": ocr_packages,
        "tesseract": bool(tesseract_path),
        "tesseract_path": tesseract_path,
        "transcription": bool(find_spec("faster_whisper")),
        "video_frames": bool(find_spec("cv2")),
        "video_frame_ocr": ocr_packages and bool(tesseract_path) and bool(find_spec("cv2")),
        "pdf_text": bool(find_spec("fitz")),
        "pdf_ocr": bool(find_spec("fitz")) and ocr_packages and bool(tesseract_path),
        "ffmpeg": bool(ffmpeg_path),
        "ffmpeg_path": ffmpeg_path,
        "news_retrieval_configured": True,
        "research_paper_retrieval_configured": True,
        "source_registry": True,
        "pdf_reports": bool(find_spec("reportlab")),
        "accounts_and_roles": True,
        "deterministic_agent_workflow": True,
        "image_authenticity_model": False,
        "audio_authenticity_model": False,
        "video_authenticity_model": False,
        "supported_text_language": "English",
        "shap": bool(find_spec("shap")),
        "lime": bool(find_spec("lime")),
        "data_cutoff": "2026-12-13",
        "note": "Install backend/requirements-media.txt plus Tesseract OCR and FFmpeg for image, scanned-PDF, audio and video extraction. Media extraction is not authenticity detection.",
    }



@app.get("/api/evidence")
def list_saved_evidence():
    with db() as conn:
        rows = conn.execute("SELECT * FROM saved_evidence ORDER BY created_at DESC").fetchall()
    return {"items": [dict(row) for row in rows], "count": len(rows)}


@app.post("/api/evidence/{investigation_id}")
def save_evidence(investigation_id: str):
    with db() as conn:
        row = conn.execute("SELECT id,title,original_text,source FROM investigations WHERE id=?", (investigation_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Investigation not found")
        if not (row["original_text"] or "").strip():
            raise HTTPException(status_code=409, detail="This investigation has no extracted or analyzed text to save as evidence")
        evidence_id = "EV-" + uuid.uuid4().hex[:10].upper()
        conn.execute("INSERT OR IGNORE INTO saved_evidence (id,investigation_id,title,evidence_text,source,created_at) VALUES (?,?,?,?,?,?)",
                     (evidence_id, row["id"], row["title"], row["original_text"][:100000], row["source"], now_iso()))
        saved = conn.execute("SELECT * FROM saved_evidence WHERE investigation_id=?", (investigation_id,)).fetchone()
    return dict(saved)


@app.delete("/api/evidence/{evidence_id}")
def delete_saved_evidence(evidence_id: str):
    with db() as conn:
        cursor = conn.execute("DELETE FROM saved_evidence WHERE id=?", (evidence_id,))
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Saved evidence not found")
    return {"deleted": True, "id": evidence_id}


@app.get("/api/datasets")
def dataset_catalog():
    manifest_path = BASE_DIR / "datasets" / "dataset_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"datasets": []}
    raw_dir = BASE_DIR / "datasets" / "raw"
    local_files = sorted(p.name for p in raw_dir.glob("*") if p.is_file()) if raw_dir.exists() else []
    return {"manifest_version": manifest.get("manifest_version"), "data_cutoff": manifest.get("data_cutoff"),
            "datasets": manifest.get("datasets", []), "local_files": local_files,
            "note": "A dataset listed in the catalog is not necessarily downloaded, licensed for every use, or approved for training."}


@app.get("/api/notifications")
def notifications():
    caps = capabilities()
    items = []
    if not caps["text_classifier"]:
        items.append({"level": "warning", "title": "Text model not installed", "message": "Add a reviewed labelled dataset and train the local classifier."})
    for key, title, detail in [
        ("ocr", "English OCR unavailable", "Install Pillow, pytesseract and the Tesseract executable."),
        ("transcription", "Audio transcription unavailable", "Install faster-whisper to enable local CPU transcription."),
        ("video_frames", "Video frame reader unavailable", "Install opencv-python-headless."),
        ("pdf_text", "PDF extraction unavailable", "Install PyMuPDF."),
        ("ffmpeg", "FFmpeg unavailable", "Install FFmpeg and add its bin folder to PATH for video audio extraction.")]:
        if not caps[key]: items.append({"level": "info", "title": title, "message": detail})
    if not items:
        items.append({"level": "success", "title": "Local tools ready", "message": "The detected local capabilities are available."})
    return {"items": items, "count": len(items)}

@app.get("/api/model/metrics")
def model_metrics():
    state=model_health()
    metrics_path=MODEL_PATH.parent / "text_classifier_metrics.json"
    try: data=json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.exists() else None
    except Exception: data=None
    bundle=_model_state.get("bundle")
    if not data or not bundle or data.get("model_version") != bundle.get("model_version"):
        return {"status":state["status"].lower(),"model":state,"metrics":None,
                "notice":"No evaluation metrics are verified for the currently deployed model version."}
    return {"status":"available","model":state,"metrics":data}


@app.get("/api/model/status")
def model_status():
    return model_health()


from .advanced_services import router as advanced_router
app.include_router(advanced_router)
