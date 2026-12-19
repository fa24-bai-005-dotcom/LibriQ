# TruthLens AI upgrade notes

## Implemented

- Applied the requested six-colour ocean/teal theme across the dashboard, charts, controls, workspaces and Lens robot gradients. The original robot SVG geometry, robot.js interactions and page navigation remain in place.
- Replaced the prior synthetic overview/analytics JavaScript with SQLite/API-backed views. The normal experience no longer generates random counts, headlines, topic rankings, weekday charts, heatmaps or latency values.
- Added an OFF-by-default Demo Mode. Sample cases and charts are created in frontend memory only, marked with a visible DEMO MODE indicator, and are never submitted to the API or stored in SQLite.
- Overview KPIs now use actual investigation counts, saved fake/real predictions and evaluation metrics tied to the currently deployed model version.
- Added `analysis_events`, safe additive investigation-column migrations, `/api/analytics`, and `/api/model/status`. Existing routes `/api/stats`, `/api/investigations`, `/api/model/metrics` and `/health` remain available with extended response data.
- Captured event type, timestamp, prediction verdict, model version, measured duration and operation outcome. Daily/weekly activity, content mix, processing duration and success/failure rates are calculated from SQLite records.
- Added model startup loading, load-time test prediction, `READY / LOADING / MISSING / ERROR` states, model identity/version/loaded-at/error reporting, in-memory caching, file-change detection and last-known-good in-memory fallback when a changed artifact fails validation.
- Added a centralized browser model-health manager in `core-api.js`, refreshed every 10 seconds and shared through a browser event. The dashboard and model laboratory consume the same manager.
- Reworked training to compare Logistic Regression, Multinomial Naive Bayes, Linear SVM and SGD Modified Huber on validation data, select by validation macro-F1, and evaluate once on untouched test data. It reports accuracy, precision, recall, F1, confusion matrix and false-positive/false-negative rates. It deduplicates article text and uses source/event group splits when such columns exist.
- Candidate model artifacts are deserialized and test-predicted before atomic replacement. Benchmark-only runs no longer overwrite the deployed model.
- Updated PowerShell launch scripts, README, start guide and backend documentation. Removed the stale `index.html.tmp` file.

## Current deployed model facts

- Artifact: `backend/model_artifacts/text_classifier.joblib`
- Name: TF-IDF word+character Logistic Regression
- Version: `0.1.0`
- Saved held-out accuracy: **93.1007%**
- Macro F1: **93.0990%**
- Test rows: **1,261** (of 6,305 rows in the recorded evaluation)
- Confusion matrix, labels `[fake, real]`: `[[597, 33], [54, 577]]`
- False-positive rate: **5.24%**; false-negative rate: **8.56%**

The comparison JSON contains a separate benchmark run with a different split/model. It is not displayed as the deployed model's accuracy. The 99.99% target has not been reached and is not hardcoded. The original full training CSV is not included in this ZIP, so no fresh training claim is made.

## Validation performed

- `pytest -q backend/tests`: **20 passed**.
- `node --check` on dashboard, API, workspace, robot and effects JavaScript files: passed.
- `py_compile` on backend app, training, benchmark and dataset orchestration scripts: passed.
- API smoke test using the included artifact: model reached `READY`, matching metrics were returned, a text analysis returned a model prediction, and `/api/stats` plus `/api/analytics` reflected the saved event.

The smoke-test container had scikit-learn 1.8.0 while the included artifact was created with scikit-learn 1.6.1, so that container emitted sklearn version warnings even though prediction succeeded. `backend/requirements.txt` pins 1.6.1 to match the artifact; install the project's requirements in the local virtual environment before running it.

## Remaining limitations

- The app is locally available while the backend process is running; this update does not create a public 24/7 hosted service.
- No retraining on a new full dataset was possible because the source training CSV is not present in the uploaded ZIP.
- The 99.99% accuracy aspiration is not achieved; real performance must be measured on a new, independent dataset before making stronger claims.
- No validated image/audio/video deepfake detector is included. Existing OCR, transcription, frame extraction and PDF extraction remain dependent on optional packages/system tools.
- Automated backend and syntax checks were performed, but a full interactive browser/device end-to-end visual test was not available in this environment.
- The existing local account prototype is not tenant-isolated and should not be exposed publicly without production security work.
