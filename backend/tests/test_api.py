"""Fast API smoke and regression tests; all files stay inside pytest's temp dir."""
from __future__ import annotations
import hashlib
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from fastapi.testclient import TestClient
import app.main as api


def make_client(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "BASE_DIR", tmp_path)
    monkeypatch.setattr(api, "DB_PATH", tmp_path / "data" / "test.db")
    monkeypatch.setattr(api, "UPLOAD_DIR", tmp_path / "uploads")
    monkeypatch.setattr(api, "MODEL_PATH", tmp_path / "model_artifacts" / "missing.joblib")
    api.init_db()
    return TestClient(api.app)


def test_health_and_capabilities_are_structured(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as client:
        health = client.get("/health")
        caps = client.get("/api/capabilities")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"
        assert caps.status_code == 200
        payload = caps.json()
        for key in ("text_classifier", "ocr", "transcription", "video_frames", "pdf_text", "ffmpeg"):
            assert key in payload


def test_text_is_saved_without_fabricating_prediction(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as client:
        response = client.post("/api/analyze/text", json={"text": "This is a sufficiently long example article used only for an API smoke test."})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "saved_waiting_for_model"
        assert data["prediction"] is None
        case = client.get("/api/investigations/" + data["investigation_id"])
        assert case.status_code == 200
        assert case.json()["original_text"].startswith("This is a sufficiently long")


def test_short_text_is_rejected(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as client:
        response = client.post("/api/analyze/text", json={"text": "too short"})
        assert response.status_code == 422


def test_text_upload_extracts_and_records_sha256(tmp_path, monkeypatch):
    content = b"A test document with enough text to exercise extraction and case storage."
    with make_client(tmp_path, monkeypatch) as client:
        uploaded = client.post("/api/uploads", files={"file": ("sample.txt", content, "text/plain")})
        assert uploaded.status_code == 200
        info = uploaded.json()
        assert info["sha256"] == hashlib.sha256(content).hexdigest()
        processed = client.post(info["analyze_endpoint"])
        assert processed.status_code == 200
        assert processed.json()["extraction"]["text"] == content.decode()
        case = client.get("/api/investigations/" + info["investigation_id"]).json()
        assert case["original_text"] == content.decode()




def test_processing_records_no_text_as_extraction_issue_not_missing_model(tmp_path, monkeypatch):
    from app import media_processing
    monkeypatch.setattr(media_processing, "process_upload", lambda path, language: {
        "input_type": "image", "extraction": {"status": "dependency_missing", "required": "Pillow"}
    })
    with make_client(tmp_path, monkeypatch) as client:
        uploaded = client.post("/api/uploads", files={"file": ("sample.png", b"fake image bytes", "image/png")}).json()
        processed = client.post(uploaded["analyze_endpoint"])
        assert processed.status_code == 200
        data = processed.json()
        assert data["processing_status"] == "no_text_extracted"
        assert data["model_status"] == "not_run"
        assert data["extracted_characters"] == 0
        case = client.get("/api/investigations/" + uploaded["investigation_id"]).json()
        assert case["status"] == "no_text_extracted"
        assert case["model_status"] == "not_run"


def test_processing_classifies_extracted_text_and_saves_prediction(tmp_path, monkeypatch):
    from app import media_processing
    prediction = {"label": "real", "class_probabilities": {"fake": 0.1, "real": 0.9}, "model_name": "test", "model_version": "test-1"}
    monkeypatch.setattr(media_processing, "process_upload", lambda path, language: {
        "input_type": "text_file", "extraction": {"status": "completed", "text": "A sufficiently long extracted article text for classifier integration test."}
    })
    monkeypatch.setattr(api, "predict_text", lambda text: prediction)
    monkeypatch.setattr(api, "model_health", lambda: {"status": "READY"})
    with make_client(tmp_path, monkeypatch) as client:
        uploaded = client.post("/api/uploads", files={"file": ("sample.txt", b"article text", "text/plain")}).json()
        processed = client.post(uploaded["analyze_endpoint"])
        assert processed.status_code == 200
        data = processed.json()
        assert data["processing_status"] == "completed"
        assert data["model_status"] == "completed"
        assert data["prediction"]["label"] == "real"
        case = client.get("/api/investigations/" + uploaded["investigation_id"]).json()
        assert case["prediction"]["label"] == "real"


def test_unsupported_upload_is_rejected(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as client:
        response = client.post("/api/uploads", files={"file": ("payload.exe", b"no", "application/octet-stream")})
        assert response.status_code == 415


def test_missing_investigation_returns_404(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as client:
        assert client.get("/api/investigations/not-a-real-case").status_code == 404


def test_metrics_endpoint_reports_not_trained_truthfully(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as client:
        payload = client.get("/api/model/metrics").json()
        assert payload["status"] == "missing"
        assert payload["metrics"] is None


def test_saved_evidence_lifecycle(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as client:
        created = client.post("/api/analyze/text", json={"text": "A sufficiently long text record that can be pinned as saved evidence."}).json()
        saved = client.post("/api/evidence/" + created["investigation_id"])
        assert saved.status_code == 200
        evidence_id = saved.json()["id"]
        assert client.get("/api/evidence").json()["count"] == 1
        assert client.delete("/api/evidence/" + evidence_id).json()["deleted"] is True
        assert client.get("/api/evidence").json()["count"] == 0


def test_dataset_catalog_and_notifications(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as client:
        assert client.get("/api/datasets").status_code == 200
        notifications = client.get("/api/notifications")
        assert notifications.status_code == 200
        assert notifications.json()["count"] >= 1


def test_stats_and_analytics_are_database_backed_and_empty_initially(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as client:
        stats = client.get("/api/stats").json()
        analytics = client.get("/api/analytics").json()
        assert stats["total_investigations"] == 0
        assert stats["verdicts"] == {}
        assert stats["daily_activity"] == []
        assert analytics["empty"] is True
        assert analytics["content_types"] == {}


def test_analysis_creates_real_analytics_event(tmp_path, monkeypatch):
    with make_client(tmp_path, monkeypatch) as client:
        response = client.post("/api/analyze/text", json={"text":"This is a sufficiently long sample article for an analytics integration test."})
        assert response.status_code == 200
        stats = client.get("/api/stats").json()
        analytics = client.get("/api/analytics").json()
        assert stats["total_investigations"] == 1
        assert analytics["content_types"]["text"] == 1
        assert analytics["processing_time"]["samples"] == 1
