# Local Customer Reel video build (Dec 2, 2026)
Frames from ../scene.js with word-by-word captions (scene_video.js = scene.js plus progressive caption), slow push-in, crossfades, and a jungle music bed (kalimba, pads, leaf rustle, birds) made in code, timed to ../../voiceover/lc_voiceover_v2.wav.
- rend.py renders caption states (paths point at /tmp/lc; needs `npm install` for the fonts).
- build.py reads timing.json and counts.json and writes the mp4 (24s, 1080x1920, 30fps). Re-encode with crf 23 for about 15 MB.
- Voice: Qwen3-TTS clone of Tyler (claude/voice-clone-recipe.md). voiceover/lc1.py is the first pass, lc2.py the replacement takes. Final picks: hungry a, gone c, DM a. Keep the AI label on when posting.
