"""Combine the commonly used ISOT Fake.csv and True.csv files into text,label CSV."""
from pathlib import Path
import argparse
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fake", default="datasets/raw/Fake.csv")
    parser.add_argument("--real", default="datasets/raw/True.csv")
    parser.add_argument("--output", default="datasets/processed/isot_text_label.csv")
    args = parser.parse_args()
    fake_path, real_path = Path(args.fake), Path(args.real)
    for path in (fake_path, real_path):
        if not path.exists():
            raise SystemExit(f"Dataset file not found: {path}. Place the original files in backend/datasets/raw/.")
    fake = pd.read_csv(fake_path)
    real = pd.read_csv(real_path)
    required = {"text"}
    for name, frame in (("Fake.csv", fake), ("True.csv", real)):
        if not required.issubset(frame.columns):
            raise SystemExit(f"{name} must contain a 'text' column; found: {list(frame.columns)}")
    def combine(frame, label):
        title = frame["title"].fillna("") if "title" in frame else ""
        body = frame["text"].fillna("")
        return pd.DataFrame({"text": (title.astype(str) + "\n" + body.astype(str)).str.strip(), "label": label})
    result = pd.concat([combine(fake, "fake"), combine(real, "real")], ignore_index=True)
    result["text"] = result["text"].astype(str).str.strip()
    result = result[result["text"].str.len() >= 20].drop_duplicates(subset=["text"])
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output, index=False)
    print(f"Prepared {len(result):,} rows: {int((result.label == 'fake').sum()):,} fake / {int((result.label == 'real').sum()):,} real")
    print(f"Saved: {output}")
    print("Reminder: preserve source/event grouping for a stronger external evaluation; a random split can overestimate generalization.")

if __name__ == "__main__":
    main()
