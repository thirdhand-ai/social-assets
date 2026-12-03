# Voice take QA (Third Hand AI Reels)

Scores voice takes before Tyler picks. Never auto-picks between two good takes; it rejects bad ones and flags close calls.

Setup (venv with torch, librosa, faster-whisper):
- `pip install resemblyzer praat-parselmouth`
- `git clone --depth 1 --branch v1.2.0 https://github.com/tarepan/SpeechMOS.git` (UTMOS; load with torch.hub source="local"; weights come from its GitHub release)

Scripts:
- `mos.py take.wav ...`: UTMOS naturalness 1 to 5.
- `qa.py take.wav ...`: speaker similarity to refB.wav, pitch variation (semitones), pauses from silence, rough stressed word, Whisper transcript. qa.py needs refB.wav (Tyler's reference clip) next to it; the clip is NOT stored in this public repo.

Thresholds (starting values): reject UTMOS < 3.3, similarity < 0.75, or transcript mismatch. Flag lines where the top two UTMOS are within 0.15 as "Tyler's call".

Known results (Weather Reel): all takes scored UTMOS 3.6 to 3.8 and similarity 0.79 to 0.90. Tyler's picks (1b, 7b) were the more expressive takes and scored lower on similarity, so these scores filter bad takes, not rank good ones. The silence-based pause check finds the 1b "waiting pause" (0.55s); Whisper word gaps miss it.
