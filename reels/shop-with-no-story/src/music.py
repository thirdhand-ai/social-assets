#!/usr/bin/env python3
"""Storybook music bed made in code: music-box waltz (3/4), soft string pad, plucked bass, page-turn swishes."""
import numpy as np, wave, sys

SR = 44100; DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 24.0; BPM = 132
beat = 60 / BPM; bar = 3 * beat
n = int(SR * DUR); out = np.zeros(n)
rng = np.random.default_rng(7)
def hz(m): return 440.0 * 2 ** ((m - 69) / 12)

def add(sig, start):
    i0 = int(start * SR)
    if i0 >= n: return
    L = min(len(sig), n - i0); out[i0:i0 + L] += sig[:L]

def musicbox(m, start, vel=0.16):
    t = np.arange(int(1.6 * SR)) / SR; f = hz(m)
    tone = np.sin(2*np.pi*f*t) + 0.45*np.sin(2*np.pi*f*2.01*t)*np.exp(-t*7) + 0.2*np.sin(2*np.pi*f*4.2*t)*np.exp(-t*14)
    add(vel * tone * np.exp(-t * 3.2) * (1 - np.exp(-t * 900)), start)

def pad(ms, start, length, vel=0.035):
    t = np.arange(int(length * SR)) / SR
    env = np.minimum(1, t / 0.5) * np.minimum(1, (length - t) / 0.6)
    sig = sum(np.sin(2*np.pi*hz(m)*t*(1 + d)) for m in ms for d in (-0.002, 0.002))
    add(vel * sig * env, start)

def pluck(m, start, vel=0.22):
    t = np.arange(int(0.9 * SR)) / SR; f = hz(m)
    add(vel * (np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*2*f*t)) * np.exp(-t * 5) * (1 - np.exp(-t * 400)), start)

def swish(start, vel=0.05):
    L = int(0.45 * SR); t = np.arange(L) / SR
    noise = rng.standard_normal(L)
    k = np.ones(30) / 30; noise = np.convolve(noise, k, 'same')  # soft low-pass
    env = np.sin(np.pi * t / 0.45) ** 2
    add(vel * 6 * noise * env, start)

# C | Am | F | G  (one bar each), melody on top
prog = [(48, [60, 64, 67]), (45, [57, 60, 64]), (41, [57, 60, 65]), (43, [55, 59, 62])]
mel = [[76, 79, 84], [76, 72, 69], [77, 72, 69], [74, 71, 67],
       [76, 79, 84], [81, 79, 76], [77, 76, 74], [72, 74, 79]]
t0 = 0.4; k = 0
while t0 < DUR:
    root, ch = prog[k % 4]
    pad(ch, t0, bar + 0.3)
    pluck(root, t0); pluck(root + 7, t0 + beat, 0.12); pluck(root + 12, t0 + 2 * beat, 0.12)
    for j, m in enumerate(mel[k % 8]):
        musicbox(m, t0 + j * beat, 0.15 if j == 0 else 0.11)
    t0 += bar; k += 1

for s in (3.2, 6.4, 9.6, 13.0, 16.2, 20.0):
    swish(s)
for j, m in enumerate([84, 88, 91, 96]):  # sparkle at "The End"
    musicbox(m, 20.2 + j * 0.12, 0.1)

out = np.tanh(out * 1.3)
out *= np.clip(np.arange(n) / (0.5 * SR), 0, 1) * np.clip((n - np.arange(n)) / (1.8 * SR), 0, 1)
out = out / np.max(np.abs(out)) * 0.35  # quiet bed, room to talk over
pcm = (out * 32767).astype(np.int16)
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.stack([pcm, pcm], 1).tobytes())
