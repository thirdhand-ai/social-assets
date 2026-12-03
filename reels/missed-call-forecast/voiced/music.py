#!/usr/bin/env python3
"""Soft 'local forecast' smooth-jazz bed made in code: electric piano chords, round bass, brushed hats."""
import numpy as np, wave, sys

SR = 44100; DUR = 28.85; BPM = 96
beat = 60 / BPM
n = int(SR * DUR)
out = np.zeros(n)
rng = np.random.default_rng(3)

def note(f): return 440.0 * 2 ** ((f - 69) / 12)

def epiano(freq, start, length, vel=0.18):
    i0 = int(start * SR); L = int(length * SR)
    if i0 >= n: return
    L = min(L, n - i0)
    t = np.arange(L) / SR
    mod = np.sin(2 * np.pi * freq * 14 * t) * 0.9 * np.exp(-t * 6)
    tone = np.sin(2 * np.pi * freq * t + mod) + 0.25 * np.sin(2 * np.pi * freq * 2 * t)
    env = np.exp(-t * 1.4) * (1 - np.exp(-t * 200))
    trem = 1 + 0.12 * np.sin(2 * np.pi * 4.5 * t)
    out[i0:i0 + L] += vel * tone * env * trem

def bass(freq, start, length, vel=0.3):
    i0 = int(start * SR); L = min(int(length * SR), n - i0)
    if L <= 0: return
    t = np.arange(L) / SR
    tone = np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2 * t)
    env = np.exp(-t * 2.2) * (1 - np.exp(-t * 300))
    out[i0:i0 + L] += vel * tone * env

def hat(start, vel=0.035):
    i0 = int(start * SR); L = min(int(0.12 * SR), n - i0)
    if L <= 0: return
    t = np.arange(L) / SR
    noise = rng.standard_normal(L)
    noise = np.diff(np.concatenate([[0], noise]))  # crude high-pass
    out[i0:i0 + L] += vel * noise * np.exp(-t * 35)

# Fmaj7 | Em7 | Dm7 | G9sus  (two bars each, repeated)
prog = [([53, 57, 60, 64], 41), ([52, 55, 59, 62], 40), ([50, 53, 57, 60], 38), ([55, 60, 62, 65], 43)]
bar = 4 * beat
t0 = 0.0; k = 0
while t0 < DUR:
    chord, root = prog[k % 4]
    for rep in (0, 1):
        s = t0 + rep * bar
        if s >= DUR: break
        for j, m in enumerate(chord):
            epiano(note(m + 12), s + j * 0.012, bar * 0.95)
        epiano(note(chord[-1] + 12), s + 2.5 * beat, beat * 1.2, 0.08)
        bass(note(root), s, beat * 1.6)
        bass(note(root + 7), s + 2 * beat, beat * 1.2, 0.22)
        bass(note(root + 12), s + 3.5 * beat, beat * 0.5, 0.15)
        for b in range(8):
            hat(s + b * beat / 2 + (0.04 if b % 2 else 0), 0.03 if b % 2 else 0.045)
    t0 += 2 * bar; k += 1

# little "forecast chime" at the CTA
for j, m in enumerate([72, 76, 79, 84]):
    epiano(note(m), 19.4 + j * 0.11, 2.0, 0.12)

out = np.tanh(out * 1.2)
fade_in = np.clip(np.arange(n) / (0.6 * SR), 0, 1)
fade_out = np.clip((n - np.arange(n)) / (1.8 * SR), 0, 1)
out *= fade_in * fade_out
out = out / np.max(np.abs(out)) * 0.35  # quiet bed, room to talk over
pcm = (out * 32767).astype(np.int16)
stereo = np.stack([pcm, pcm], axis=1)
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(stereo.tobytes())
