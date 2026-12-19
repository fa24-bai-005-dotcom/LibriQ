# LibriQ repair — hero books + recommendation section

## Fixed
- The hero carousel was empty because `renderCarousel(allBooks)` was never called after the catalogue loaded. `loadBooks()` now populates the marquee from the live catalogue.
- Reworked the “Picked for your curiosity” area into a distinct editorial “Personalized Reading Edit” section, with new heading/copy, live catalogue recommendation cards, curated shelf labels, and matching light/dark botanical styling.
- Preserved the existing recommendation endpoint, refresh button, book selection actions, book modal, and catalogue data flow.

## Validation
- `node --check` passed for app.js, shelf.js and covers.js.
- Python compileall passed.
- Browser visual verification was not available in this environment; please hard-refresh after replacing the project files.
