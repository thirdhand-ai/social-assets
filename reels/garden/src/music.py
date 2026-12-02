#!/usr/bin/env python3
"""Sunny garden bed made in code: plucked ukulele-style strums, a little glockenspiel tune, a soft shaker and bird chirps.
Starts a bit sparse (the dry summer), fills out after the fix. Stereo wav at 44.1 kHz, quiet enough to talk over."""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.0
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
BPM = 104; beat = 60 / BPM; bar = 4 * beat
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(3)
def hz(m): return 440 * 2 ** ((m - 69) / 12)

def add(sig, at, pan=0.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i]
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

def pluck(f, dur=0.9, amp=0.12):
    """Karplus-Strong string"""
    n = int(dur * SR); p = max(2, int(SR / f))
    buf = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.497 * (buf[i % p] + buf[(i + 1) % p])
    return out * amp * np.minimum(1, np.arange(n) / 40)

def glock(f, dur=0.8, amp=0.06):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 9)
    return sig * np.exp(-t * 4.5) * np.minimum(1, t / 0.002) * amp

def bass(f, dur, amp=0.15):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.2 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 2.5) * np.minimum(1, t / 0.01) * amp

def shaker(amp=0.02):
    n = int(0.07 * SR); t = np.arange(n) / SR
    s = rng.normal(0, 1, n); s = np.diff(s, prepend=0)
    return s * np.exp(-t * 60) * amp

def chirp(amp=0.035):
    out = []
    for _ in range(rng.integers(2, 4)):
        d = rng.uniform(0.05, 0.09); n = int(d * SR); t = np.arange(n) / SR
        f0 = rng.uniform(2600, 3600)
        f = f0 + 900 * np.sin(np.pi * t / d) * (1 if rng.random() < 0.5 else -1)
        ph = 2 * np.pi * np.cumsum(f) / SR
        out.append(np.sin(ph) * np.sin(np.pi * t / d) * amp)
        out.append(np.zeros(int(0.04 * SR)))
    return np.concatenate(out)

# C - G - Am - F, strummed down-up
chords = [[60, 64, 67, 72], [59, 62, 67, 71], [57, 60, 64, 69], [57, 60, 65, 69]]
roots = [36, 43, 45, 41]
mel = [[76, 79, 81, 79, 76, 74, 72, 74], [74, 76, 79, 76, 74, 71, 67, 71], [72, 76, 79, 81, 79, 76, 72, 76], [77, 76, 74, 72, 74, 76, 77, 79]]
pattern = [0, 1, 1.5, 2.5, 3, 3.5]
t0 = 0.0; b = 0
fix_at = 12.8
while t0 < DUR:
    k = b % 4
    full = t0 >= fix_at - 0.5
    for st in pattern:
        for j, m in enumerate(chords[k]):
            add(pluck(hz(m), 0.8, 0.07 if full else 0.05), t0 + st * beat + j * 0.012, -0.3 + 0.2 * j)
    add(bass(hz(roots[k]), beat * 1.6), t0); add(bass(hz(roots[k] + 7), beat * 1.2, 0.1), t0 + 2 * beat)
    if b >= 1 and (full or b % 2 == 0):
        for e in range(8):
            if not full and e % 2: continue
            add(glock(hz(mel[k][e]), 0.7, 0.05 if full else 0.035), t0 + e * beat / 2, 0.35)
    for e in range(8):
        add(shaker(0.018 if e % 2 else 0.01), t0 + e * beat / 2, -0.5)
    t0 += bar; b += 1
for _ in range(int(DUR / 2.2)):
    add(chirp(), rng.uniform(0.5, DUR - 1.0), rng.uniform(-0.8, 0.8))

mix = np.stack([L, R], 1)
env = np.ones(N); fi = int(0.5 * SR); fo = int(1.4 * SR)
env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
mix *= env[:, None]
mix = np.tanh(mix * 1.4)
mix *= 0.30 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
