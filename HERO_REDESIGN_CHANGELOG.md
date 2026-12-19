# LibriQ Hero Redesign — Burgundy Editorial

## What changed
- Replaced the faded blush-gradient hero and autoplay 3D carousel with a rich burgundy editorial book composition.
- The hero now presents three featured books from the live `/api/books` catalogue.
- Book covers are generated using the existing LibriQ cover utility and remain connected to the existing book-detail modal.
- Removed carousel arrows, dots, orbit, carousel state, and carousel event handlers.
- Added restrained hover/focus lift interactions only; there is no autoplay or continuous animation.
- Added responsive layouts for tablet and mobile and keyboard activation for featured books.

## What was preserved
- Flask routes and backend logic were not changed.
- Database and recommendation logic were not changed.
- Existing catalogue, circulation, KRR, neuro-symbolic, analytics, and other application sections were preserved.
- Existing theme toggle and book modal behavior were preserved.

## Validation performed
- `node --check static/js/app.js` — passed.
- `python -m py_compile app.py ml/*.py tests/*.py` — passed.
- `python -m pytest -q` — 10 tests passed.

## Run
Use the same setup and start instructions in `README.md` / `Start-LibriQ.bat` as before.
