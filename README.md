<<<<<<< HEAD
# LibriQ — Intelligent Library Management & Recommendation System

A beginner-friendly full-stack starter project with a Flask/Python backend, SQLite database,
HTML/CSS/JavaScript frontend, a content-based recommendation module, and a Prolog knowledge base.

## Requirements
- Windows 10/11
- Python 3.10 or newer (Python 3.13 is suitable)
- VS Code

## Run in VS Code

1. Extract `LibriQ.zip`.
2. Open the extracted `LibriQ` folder in VS Code.
3. Open Terminal → New Terminal.
4. Create a virtual environment:

   ```powershell
   py -3.13 -m venv .venv
   ```

   If your `py` launcher does not work, use:

   ```powershell
   python -m venv .venv
   ```

5. Activate it:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use this terminal command for the current window:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   ```

6. Install packages:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

7. Start the website:

   ```powershell
   python app.py
   ```

8. Open this address in your browser:

   `http://127.0.0.1:5000`

The SQLite database `libriq.db` is created automatically and populated with clearly labelled demo records on first run.

## Included in this starter
- Book catalog search and genre filtering
- Student demo profile
- Book issue and return flow
- Borrowing limit and availability validation
- Reservations for unavailable books
- Content-based book recommendations (TF-IDF if scikit-learn is installed)
- Knowledge graph visualization
- Analytics overview
- Prolog knowledge base and example rules
- Light/dark theme toggle
- Responsive featured-book carousel: 3D desktop arrangement, swipe-friendly mobile layout, five-second autoplay, arrows, pagination, keyboard controls, and book-detail popup
- Carousel reads from the same `/api/books` catalog, so newly added books can appear automatically
- Responsive layout

## SWI-Prolog AIC372 Expert System
The original `prolog/library_knowledge.pl` demonstration is preserved. The assignment-focused expert system is implemented in separate modules under `prolog/` and is integrated additively with Flask at `/expert-system`.

Install SWI-Prolog and ensure `swipl` is available on PATH. From the LibriQ project root, run the website with `python app.py`; then open the Expert System section in the main navigation. For the terminal menu, run:

```powershell
swipl -q -s prolog/main.pl -g start
```

Or open SWI-Prolog and use:

```prolog
?- consult('prolog/main.pl').
?- start.
```

The Prolog component includes facts, Horn rules, recursive inference, inheritance, default reasoning, negation-as-failure, cut, dynamic predicates, collection predicates, explanations, file persistence, a menu interface and automated tests. See `prolog/README.md` and `documentation/AIC372_ASSIGNMENT_COMPLIANCE.md` for query examples and the assignment mapping. SWI-Prolog is required for live expert-system queries; the rest of the Flask site remains available without it.

## Notes
- This is a local academic demo, not a production library system.
- Login, payment processing, email notifications, and live institutional integrations are not included.
- Demo student and book records are sample data. Replace them with your own project data.
- Do not use real student personal data in a public deployment.

## LibriQ KRR Studio (expanded)

The homepage now includes a **KRR Studio** with 12 selectable, database-backed concept demonstrations:

1. **Facts, predicates and vocabulary** — inspect ground facts from current book records.
2. **Production rules** — availability/topic rules, working-memory explanation and conflict resolution.
3. **Frames and inheritance** — book/category frames, slots, instances and inherited properties.
4. **Default and closed-world reasoning** — default borrowability, availability exceptions and the closed-world assumption used by this local catalog.
5. **First-order logic** — bounded universal/existential demonstrations over the finite book domain.
6. **Unification, resolution and Horn clauses** — a transparent proof-trace illustration.
7. **Forward/backward chaining** — data-driven and goal-driven reasoning traces.
8. **Bayesian-style evidence weighting** — explainable matching scores; these are explicitly heuristic, not calibrated probabilities.
9. **Description logic** — TBox/ABox and subclass/subsumption examples.
10. **Answer-set-style constraints** — book selection under availability and size constraints.
11. **Situation calculus and STRIPS** — borrowing plan preview with preconditions and effects.
12. **Hybrid reasoning** — symbolic availability filtering plus metadata matching and ranking.

### Scope and academic honesty

- The KRR Studio runs the included demonstrations in Python against the live SQLite catalog. It is not a general-purpose theorem prover.
- The FOL lab supports the documented bounded examples; it does not parse arbitrary first-order logic.
- The proof trace explains unification/resolution concepts. For full SLD resolution, run `prolog/library_knowledge.pl` with SWI-Prolog.
- The answer-set module previews constraints in Python. It does not claim to invoke Clingo or enumerate stable models. Clingo can be integrated as a separate optional solver in a later iteration.
- The Bayesian-style score is an explainable heuristic, not a trained Bayesian network or calibrated probability. A proper Bayesian network needs explicit priors and conditional probability tables.
- The STRIPS screen previews a plan; it does not issue a real loan. Actual issue/return actions continue to use the existing circulation endpoints.
- The carousel keeps autoplay, arrows, dots, keyboard navigation, click-to-view and pointer/touch dragging. The hero now uses integrated, CSS-generated demo cover artwork; the catalog retains its book cover images.

### Run

From the `LibriQ` project folder, activate your virtual environment, install requirements, then run:

```powershell
python app.py
```

Open `http://127.0.0.1:5000` in your browser.


## Neuro-Symbolic Knowledge-Based Reasoner (new)

The homepage includes a dedicated Neuro-Symbolic Reasoner that demonstrates the mandatory AIC372 integration path:

1. **Deep Learning:** a two-hidden-layer feed-forward MLP (48 and 24 hidden units) is trained in NumPy using backpropagation and softmax classification. Scikit-learn TF-IDF converts each live book's title, author, genre and description into numeric input features.
2. **Neural-to-symbolic conversion:** each model output is asserted into the knowledge base as `predicted_genre(BookId, Genre, Confidence)`.
3. **Knowledge representation:** the engine creates ground predicates for books, copy counts, availability, and reader interests.
4. **Logical knowledge base:** `ml/neuro_symbolic.py` contains 25 executable Horn-clause rules for availability, category evidence, interest matching, eligibility, recommendation, confidence and unavailable-book exceptions.
5. **Inference:** forward chaining computes a fixed-point closure; backward chaining performs goal-directed Horn-clause proof with variable unification and substitutions shared across rule-body goals.
6. **Explainability:** the interface shows model details, symbolic facts, derived recommendations, and a reasoning trace listing matched facts and applied rules.
7. **Query processing:** enter a topic such as `Recommend books about artificial intelligence` and select forward or backward chaining.

### Important research limitations

- The current training set is the live LibriQ demo catalog, which is small and self-labelled by the catalog's genre field. It is a working integration prototype, not a robustly validated research dataset. Add a larger independently labelled book dataset and report train/validation/test results before making performance claims.
- The MLP is a compact neural classifier implemented with NumPy; it is not a pretrained transformer or a large-scale deep network.
- The system demonstrates neural predictions as evidence for symbolic inference. The predicted class and confidence should be evaluated and calibrated on held-out data in the final research implementation.
- The 25 rules are executable Horn clauses in the Python inference engine. The inference trace is generated by the engine, not hard-coded example text.
- This upgrade does not by itself fulfil the separate requirement to select and implement a qualifying 2026 IEEE, Elsevier or Springer impact-factor journal paper. That paper must still be selected, verified and approved by the instructor, and the implementation should be aligned with its core method.

### Run the new module

No new package is required beyond the existing `requirements.txt` (NumPy and scikit-learn are already included). Start the Flask app as usual:

```powershell
python app.py
```

Open `http://127.0.0.1:5000`, scroll to **The neuro-symbolic reasoner**, enter a topic, and run either inference strategy.


## Expanded product features (December 2026)

- Reference-inspired blush-pink editorial hero with seven fixed featured hardcover books, individual illustrated covers, perspective depth, automatic rotation, pointer tilt/lift, keyboard controls, and book detail modal.
- Personalized learning-path demo based on an explicit prerequisite map and titles available in the catalogue.
- What-if scenario comparison using the existing neuro-symbolic reasoning pipeline.
- Knowledge rule inspection endpoint and UI. The rules are source-controlled and inspected read-only in this release; dynamic rule editing is not claimed.
- Held-out model evaluation endpoint. It reports metrics only when the current catalogue can support a stratified split; otherwise it explains the data requirement. Metrics on the small demo catalogue are illustrative only.
- Research direction: Benfenati & Rinaldi (2026), “Ontology-guided neuro-symbolic GraphRAG for grounded query answering,” Neural Computing and Applications, DOI 10.1007/s00521-026-12495-0. LibriQ implements a simplified local catalogue analogue, not the complete paper system.

### New API routes

- `GET /api/rules` — inspect executable Horn clauses.
- `POST /api/model/evaluation` — attempt a held-out evaluation.
- `POST /api/what-if` — compare two reader-interest scenarios.
- `POST /api/learning-path` — build a catalogue-grounded reading sequence.

The seven hero books are drawn from existing catalogue records. Their hero cover faces are cropped from the user-provided reference screenshot so the displayed seven covers match that reference. The catalogue thumbnails elsewhere remain separate.


### Selected 2026 research paper

Benfenati, D. & Rinaldi, A. M. (2026). “Ontology-guided neuro-symbolic GraphRAG for grounded query answering.” *Neural Computing and Applications* (Springer). Published online 10 October 2026. DOI: https://doi.org/10.1007/s00521-026-12495-0.

The paper describes a modular architecture in which an ontology-driven knowledge graph and rule-based inference provide structured, traceable evidence to a neural-language subsystem. LibriQ uses a deliberately smaller, local analogue: catalogue metadata, topic/book relationships, symbolic rule evaluation and evidence-style reasoning output. It does not reproduce the paper's large-scale multi-repository GraphRAG system or claim its reported results.

Impact-factor note: a journal-metrics source lists a JCR impact factor of 4.5 for 2023. This is the year of the metric, not the paper's publication year; verify the latest available Clarivate Journal Citation Reports value through the university before final submission. Journal-metrics reference: https://www.iit.comillas.edu/publicacion/info_revista/en/651/Neural_Computing_and_Applications

See `UPGRADE_NOTES.md` for the full list of changes, verification performed, and features intentionally not claimed in this release.


### AIC372 assignment implementation

The new SWI-Prolog Expert System is a separate additive website page at `/expert-system`. It has its own template, stylesheet and JavaScript; the existing homepage sections and animations are preserved. Install SWI-Prolog to enable the live Prolog endpoints and terminal expert-system menu. Run `run_tests_report.` in SWI-Prolog and include the observed output in the final assignment report. The implementation checklist and evidence placeholders are in `documentation/AIC372_ASSIGNMENT_COMPLIANCE.md`.
=======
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
>>>>>>> a51255a23010745d156d4a9175d6700788ea8ffe
