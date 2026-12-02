# Reel build kit (Reels 4 to 31)
Code-rendered animated Reels: browser SVG engine (1080x1920, 30fps), Playwright screenshots, ffmpeg.
- lib/engine.js: shared art, captions, end card, timing. lib/life.js: bottom-of-frame motion and per-reel action. src/rN.js: one file per Reel.
- Setup: `cd reels/_build && npm install && npx playwright install chromium` (fonts, Playwright, browser). browser.js auto-detects Playwright and Chromium; override with env vars PLAYWRIGHT_MODULE (playwright package folder) and CHROME_PATH (browser binary).
- Frames: `node shot.js rN` (add `PNG=1` for frame-N.png files in out/rN/), then `python3 sheet.py rN` for the frame sheet and script .md (sheet.py reads the jpg frames, so run shot.js without PNG=1 first).
- Silent video: `node shot.js rN --video` -> out/rN/silent.mp4 (uses src/rN.timing.json if present: [{"dur": sec, "words": [startSec per word]}]).
- Motion check: `node motion.js` (needs lib/_rN.html, made by shot.js).
