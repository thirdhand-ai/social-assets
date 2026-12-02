# Reel build kit (Reels 4 to 31)
Code-rendered animated Reels: browser SVG engine (1080x1920, 30fps), Playwright screenshots, ffmpeg.
- lib/engine.js: shared art, captions, end card, timing. lib/life.js: bottom-of-frame motion and per-reel action. src/rN.js: one file per Reel.
- Setup: `cd reels/_build && npm install` (fonts). shot.js expects Playwright at /opt/npm-tools/node_modules/playwright and chrome-headless-shell at /opt/pw-browsers/...; edit those two paths at the top of shot.js on another machine.
- Frames: `node shot.js rN` (add `PNG=1` for frame-N.png files in out/rN/), then `python3 sheet.py rN` for the frame sheet and script .md (sheet.py reads the jpg frames, so run shot.js without PNG=1 first).
- Silent video: `node shot.js rN --video` -> out/rN/silent.mp4 (uses src/rN.timing.json if present: [{"dur": sec, "words": [startSec per word]}]).
- Motion check: `node motion.js` (needs lib/_rN.html, made by shot.js).
