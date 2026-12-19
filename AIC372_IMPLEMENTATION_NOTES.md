# AIC372 KRR implementation notes

This implementation adds a standalone SWI-Prolog expert-system component without replacing LibriQ's existing recommendation, catalogue, hero, bookshelf, or animation code.

## New website entry
The original navigation receives one additive link to `/expert-system`. The new page uses its own template, `static/css/expert-system.css` (all selectors scoped under `.expert-page`), and `static/js/expert-system.js`.

## Verification status
- Python syntax: verify with `python -m py_compile app.py`.
- Existing Python unit tests: run `pytest -q` from the project root after installing `requirements.txt`.
- Prolog unit tests: run `swipl -q -s prolog/main.pl -g run_tests_report -t halt`.
- Interactive console: run `swipl -q -s prolog/main.pl -g start`.
- Website live reasoning requires SWI-Prolog installed and `swipl` available on PATH.

The website reports SWI-Prolog as unavailable if the executable is missing; it does not fake a successful inference result.
