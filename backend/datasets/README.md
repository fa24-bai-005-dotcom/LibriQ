# TruthLens datasets

See `dataset_manifest.json` for source URLs, task types and acquisition status. Downloaded files belong under `datasets/raw/`; cleaned outputs under `datasets/processed/`. Keep each dataset separate and preserve original labels/source metadata.

**Do not merge LIAR, FEVER and article-level fake/real labels into one target.** FEVER is evidence verification, LIAR is a graded short-claim dataset, and ISOT is article classification. Confirm each license/terms before redistribution.

For a training CSV, create `datasets/processed/train_text.csv` with `text,label` columns from a reviewed dataset mapping, then run `python train_text_model.py datasets/processed/train_text.csv`. Do not invent labels or use unverified current headlines as training examples.
