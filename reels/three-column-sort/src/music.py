#!/usr/bin/env python3
"""Light office-morning bed made in code: marimba plucks, a soft kick and shaker, little "pop" sounds when
sticky notes land, marker squeaks when columns get drawn, and a bright chime when the board clears.
Stereo wav at 44.1 kHz, quiet enough to talk over.  usage: music.py DUR OUT"""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.5
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
BPM = 108; beat = 60 / BPM; bar = 4 * beat
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)
def hz(m): return 440 * 2 ** ((m - 69) / 12)

def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

def marimba(f, dur=0.5, amp=0.12):
    t = np.arange(int(dur * SR)) / SR
    env = np.exp(-t * 9)
    return amp * env * (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 3.98 * t) * np.exp(-t * 30))

def kick(amp=0.18):
    t = np.arange(int(0.25 * SR)) / SR
    f = 120 * np.exp(-t * 18) + 45
    return amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)

def shaker(amp=0.03):
    n = int(0.08 * SR); t = np.arange(n) / SR
    s = rng.uniform(-1, 1, n); s = np.diff(np.concatenate([[0], s]))
    return amp * s * np.exp(-t * 60)

def popsnd(amp=0.10, f0=520):
    t = np.arange(int(0.12 * SR)) / SR
    f = f0 + 900 * np.exp(-t * 40)
    return amp * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35)

def squeak(dur=0.5, amp=0.025):
    n = int(dur * SR); t = np.arange(n) / SR
    s = rng.uniform(-1, 1, n)
    # crude band-pass: difference of two moving averages, wobbling like a marker stroke
    k1 = np.convolve(s, np.ones(6) / 6, 'same'); k2 = np.convolve(s, np.ones(30) / 30, 'same')
    wob = 0.6 + 0.4 * np.sin(2 * np.pi * 9 * t)
    env = np.minimum(1, t * 30) * np.minimum(1, (dur - t) * 20)
    return amp * (k1 - k2) * wob * env * 6

def chime(f, amp=0.09):
    t = np.arange(int(1.6 * SR)) / SR
    return amp * np.exp(-t * 3) * (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6))

# chord loop: C - Am - F - G, brighter voicing after the sort (from 13.5 s)
prog = [[60, 64, 67, 72], [57, 60, 64, 69], [53, 57, 60, 65], [55, 59, 62, 67]]
mel = [72, 74, 76, 79, 76, 74, 72, 67]
nb = int(DUR / beat) + 1
for b in range(nb):
    at = b * beat
    if at >= DUR: break
    ch = prog[(b // 4) % 4]
    bright = at >= 13.5
    if b % 4 == 0: add(marimba(hz(ch[0] - 12), 0.9, 0.10), at)
    add(marimba(hz(ch[(b % 3) + 1]), 0.4, 0.07), at, pan=-0.3)
    add(marimba(hz(ch[((b + 1) % 3) + 1] + (12 if bright else 0)), 0.3, 0.05), at + beat / 2, pan=0.3)
    if bright and b % 2 == 0: add(marimba(hz(mel[(b // 2) % 8]), 0.4, 0.06), at + beat / 4, pan=0.15)
    if at >= 3.0 and at < 21.0:
        if b % 2 == 0: add(kick(), at)
        add(shaker(), at + beat / 2, pan=0.4)
    # the "same list" stretch gets a sleepier feel: no shaker
# note pops
for j in range(6): add(popsnd(0.07, 600 + 40 * j), 0.05 + 0.08 * j, pan=-0.4 + 0.16 * j)
for j in range(9): add(popsnd(0.09, 560 + 30 * (j % 3)), 3.0 + 0.25 + 0.17 * j, pan=(j % 3 - 1) * 0.4)
for j in range(9): add(popsnd(0.09, 620 + 30 * (j % 3)), 13.5 + 0.3 + 0.27 * j, pan=(j % 3 - 1) * 0.4)
# marker squeaks
add(squeak(0.5), 6.5 + 0.1, 0.0)          # ticks
add(squeak(0.8), 6.5 + 1.8, 0.2)          # loop arrow
add(squeak(0.9), 6.5 + 2.2, -0.2)         # tally
add(squeak(0.6), 10.0, -0.3); add(squeak(0.6), 10.15, 0.3)   # column lines
for c in range(3): add(squeak(0.35), 10.4 + 0.3 * c, (c - 1) * 0.4)
# board clears, then the end card
for k, m in enumerate([72, 76, 79, 84]): add(chime(hz(m)), 17.5 + 1.0 + 0.12 * k, pan=(k - 1.5) * 0.3)
for k, m in enumerate([67, 72, 76]): add(chime(hz(m), 0.08), 21.0 + 0.1 * k)

fade = np.minimum(1, (DUR - np.arange(N) / SR) / 1.2)
mx = max(np.abs(L).max(), np.abs(R).max(), 1e-6)
g = 0.5 / mx
data = np.stack([L * g * fade, R * g * fade], 1)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(data, -1, 1) * 32767).astype('<i2').tobytes())
print('wrote', OUT)
