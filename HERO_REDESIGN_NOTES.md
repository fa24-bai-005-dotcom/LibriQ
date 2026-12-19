LibriQ Hero Redesign
====================

Updated the homepage hero to use a centered 3D book fan sourced from the live
Flask catalogue.

Changes:
- Replaced the continuously scrolling marquee with a seven-book centered fan.
- Each book is positioned from its offset relative to the active book using
  horizontal translation, Y rotation, scale, and center-prioritized z-index.
- Added 3D page-block and spine side faces, plus individual contact shadows.
- Added a blush radial-gradient hero background and an elliptical pedestal.
- Set the hero to fill at least the viewport below the navigation bar.
- Restyled the navigation as a translucent, blurred blush bar with burgundy text.
- Kept previous/next navigation, click-to-open book details, and the existing
  catalogue, borrowing, recommendation, and backend functionality.
- Kept a responsive fan layout for smaller screens and reduced-motion support.

Validation performed:
- JavaScript syntax check (`node --check static/js/app.js`) passed.
- Python syntax check (`python -m py_compile app.py`) passed.
- Browser rendering was not verified in this environment because a Chromium
  executable was unavailable. Please run the app locally to confirm final layout.
