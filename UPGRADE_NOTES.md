# LibriQ Complete Intelligent Upgrade — December 2026

## Hero recreation

- Replaced the hero's dynamic first-seven catalogue selection with the seven featured titles shown in the supplied reference image, in the same order.
- Added seven individual cover-face assets cropped from the user's supplied screenshot. Each cover is rendered on its own CSS hardcover object with a spine and page block.
- Kept automatic rotation, side arrows, keyboard navigation, cursor tilt/lift, click-to-open details, and mobile layout.
- The old hero carousel artwork is no longer selected; the catalogue grid retains its separate generated catalogue covers.

## Added product and academic features

- Live catalogue knowledge graph: book, genre and topic nodes plus prerequisite edges.
- Personalized learning-path demo with explicit prerequisite sequences assembled only from titles found in the current catalogue.
- What-if comparison that runs two separate neuro-symbolic queries and compares their derived book sets.
- Rule library showing the actual 25 executable Horn clauses; admins can enable or disable rules, with choices saved to `data/rule_overrides.json`.
- Neuro-symbolic reasoner respects enabled/disabled rule choices.
- Held-out model evaluation with stratified splitting, train-only TF-IDF vocabulary fitting, and accuracy / macro precision / recall / F1 / confusion matrix. If the catalogue is too small or class-imbalanced, the endpoint explains why it cannot produce meaningful metrics.
- Knowledge query examples now include unavailable books; the unavailable predicate is checked before the available predicate.
- 2026 research-paper reference and a simplified local graph-grounded reasoning direction are documented in the page and README.

## Academic integrity notes

- The current catalogue is small demo data. Evaluation numbers should not be presented as production results.
- The learning-path sequence is a transparent prerequisite-map demonstration, not a trained learning-outcome model.
- Rule management enables/disables source-defined rules; it does not create arbitrary new Horn-clause syntax from the browser.
- The research-paper feature is a simplified LibriQ-domain analogue, not a full reproduction of the paper's large multi-repository GraphRAG architecture.
- Full user authentication, role-secured authorization, PostgreSQL migration and external SWI-Prolog/Clingo integration are not added in this release.

## Verification performed

- JavaScript syntax check passed with Node.
- Python compilation passed for `app.py` and `ml/neuro_symbolic.py`.
- 10 unit tests passed for rule count, unification, forward/backward chaining, exception behaviour, enabled-rule filtering, and held-out evaluation.
- ZIP integrity check passed.
- Full Flask HTTP smoke test was not run in the packaging environment because Flask and Flask-SQLAlchemy were not installed there and network access prevented installing them. Run the supplied `requirements.txt` locally before launching the app.
