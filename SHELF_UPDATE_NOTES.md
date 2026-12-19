# LibriQ genre bookcase update

## Included
- Replaced the catalogue tile renderer with a responsive genre bookcase in `static/js/shelf.js`.
- Added the bookcase styling in `static/css/shelf.css` (loaded after `style.css`).
- Moved the featured-cover palette and SVG cover generator into `static/js/covers.js`, loaded before `shelf.js` and `app.js`.
- Search and genre filtering now dim non-matching books, update the title count, and keep the issue dropdown limited to matching books.
- Each spine is a keyboard-operable button; unavailable books remain selectable for inspection but show their availability state. Filtered-out books are disabled and removed from tab order.
- Added `window.LibriQHero.openBook(book, originRect, coverDataUrl)` and `window.LibriQHero.closeBook()` as a shared entry point for the existing detail modal. The hero carousel now uses that same entry point.
- The detail modal supports Escape, outside-click close, focus trapping, and focus return to the originating book.

## Important source-archive difference
The source ZIP used for this update did **not** contain `static/js/hero.js`, `static/css/hero.css`, `#hdetail`, or the paper-sheet detail-view implementation described in the supplied task brief. It contained the hero carousel and a `#bookModal` detail view inside `app.js` / `index.html`. To avoid inventing a second detail sheet or breaking the existing hero, this update exposes the requested `window.LibriQHero` API by reusing that existing modal. The requested `originRect` is accepted and used as the animation origin. If the local project has a newer `hero.js`/`#hdetail` implementation than the source ZIP, that file was not present in the archive and has not been merged here.

## Checks
- JavaScript syntax checks passed for `covers.js`, `shelf.js`, and `app.js`.
- Python compile check passed for `app.py`.
- Existing Python tests: 10 passed (`PYTHONPATH=. python -m pytest -q`).
- A live Flask/browser visual check was not run in this environment because Flask dependencies are not installed here. Run the project locally and verify the layout at 390px, 768px, and 1440px.

## Visual theme refresh
- Updated the global palette to a warm parchment, forest-sage, espresso and antique-brass editorial library theme.
- Updated book spine palettes and the bookcase frame/boards to coordinate with the new theme.
- Retained a coordinated deep botanical dark theme.
- Corrected the clicked-book origin rectangle to pass explicit geometry to the shared detail modal.
- Added the availability indicator to the pulled-out cover book as well.
