"""Mechanics-only test using generated toy rows; never shipped as a project model."""
import json
import shutil
import subprocess
import sys
from pathlib import Path
import pandas as pd


def test_training_script_creates_model_and_heldout_metrics(tmp_path):
    backend = Path(__file__).resolve().parents[1]
    sandbox = tmp_path / "backend"
    sandbox.mkdir()
    shutil.copy2(backend / "train_text_model.py", sandbox / "train_text_model.py")
    rows = []
    for i in range(60):
        label = "real" if i % 2 == 0 else "fake"
        cue = "verified public record confirmed official statement" if label == "real" else "fabricated rumor false claim misleading hoax"
        rows.append({"text": f"Sample article {i} reports {cue} with additional distinct context number {i}.", "label": label})
    csv_path = tmp_path / "toy_training_only.csv"
    pd.DataFrame(rows).to_csv(csv_path, index=False)
    run = subprocess.run([sys.executable, str(sandbox / "train_text_model.py"), str(csv_path), "--test-size", "0.25"], capture_output=True, text=True, timeout=90)
    assert run.returncode == 0, run.stderr
    artifact = sandbox / "model_artifacts" / "text_classifier.joblib"
    metrics_path = sandbox / "model_artifacts" / "text_classifier_metrics.json"
    assert artifact.exists()
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    assert metrics["train_samples"] == 45
    assert metrics["test_samples"] == 15
    assert 0 <= metrics["accuracy"] <= 1
