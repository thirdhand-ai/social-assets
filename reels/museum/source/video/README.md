# Museum Reel video build (Dec 2, 2026)
Static frames from ../scene.js with word-by-word captions, slow push-in, crossfades and a quiet music bed, timed to voiceover/museum_voiceover_v4.wav.
- rend.py renders every caption state to out/s{scene}_{words}.png using scene_video.js (copy of scene.js plus a progressive caption). Paths in rend.py point at /tmp/mus and need the fonts from ../package.json (`npm install` there).
- build.py reads timing.json (line starts and word times from a transcript of the voiceover) and counts.json, makes the music, mixes it under the voice, and writes museum_reel.mp4 (27s, 1080x1920, 30fps).
- Voice made with Qwen3-TTS from Tyler's own recordings; see the project doc claude/voice-clone-recipe.md. Keep the AI label on when posting.
