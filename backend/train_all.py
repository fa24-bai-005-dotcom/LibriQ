"""One command: get the dataset (if missing) and train the text classifier.

Dataset: fake_or_real_news.csv (about 6,300 English articles, mostly 2016 US politics).
"""
import subprocess
import sys
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
URL = "https://raw.githubusercontent.com/lutzhamel/fake-news/master/data/fake_or_real_news.csv"
RAW = ROOT / "datasets" / "raw" / "fake_or_real_news.csv"
READY = ROOT / "datasets" / "processed" / "news.csv"

RAW.parent.mkdir(parents=True, exist_ok=True)
READY.parent.mkdir(parents=True, exist_ok=True)
if not RAW.exists():
    print("Downloading dataset (about 30 MB)...")
    urllib.request.urlretrieve(URL, RAW.with_suffix(".part"))
    RAW.with_suffix(".part").replace(RAW)

frame = pd.read_csv(RAW)
frame["text"] = (frame["title"].fillna("") + "\n" + frame["text"].fillna("")).str.strip()
frame[["text", "label"]].to_csv(READY, index=False)

# Benchmark baselines for the comparison page, then select and safely deploy
# the validation-best candidate with train_text_model.py.
for script in ("benchmark_models.py", "train_text_model.py"):
    subprocess.run([sys.executable, str(ROOT / script), str(READY)], check=True)
print("\nDone. Start the backend and analyze an article.")
