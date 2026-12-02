#!/usr/bin/env python3
"""Light 'museum gallery' bed made in code: harpsichord-style arpeggios, pizzicato bass,
a soft string pad and a bright chime when the new wing opens. Quiet enough to talk over.
Usage: python3 music.py DURATION out.wav CHIME_AT"""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.8
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
CHIME_AT = float(sys.argv[3]) if len(sys.argv) > 3 else 13.6
BPM = 104
beat = 60 / BPM
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)

def hz(m): return 440 * 2 ** ((m - 69) / 12)

def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t * d)

def harpsi(f, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = sum(np.sin(2 * np.pi * f * k * t) * (0.7 ** (k - 1)) * np.exp(-t * (3 + k * 1.6)) for k in range(1, 8))
    return sig * env(n, 0.002, 2.5) * amp

def pizz(f, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 8)
    return sig * env(n, 0.004, 7) * amp

def pad(freqs, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.12):
            sig += np.sin(2 * np.pi * f * (1 + det / 100) * t + det * 7)
    a = np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 0.6)
    return sig / (3 * len(freqs)) * a * amp

def chime(f, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 4) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 8)
    return sig * env(n, 0.002, 1.8) * amp

def add(sig, at, pan=0.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i]
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

# D - Bm - G - A, then the lift (G - A - D - D) after the chime
chords = [(50, [62, 66, 69]), (47, [59, 62, 66]), (43, [55, 59, 62]), (45, [57, 61, 64])]
chords2 = [(43, [55, 59, 62]), (45, [57, 61, 64]), (50, [62, 66, 69]), (50, [62, 66, 69])]
bar = 4 * beat
t = 0.0; b = 0
while t < DUR:
    root, tri = (chords2 if t >= CHIME_AT else chords)[b % 4]
    add(pad([hz(m) for m in tri], bar + 0.4, 0.05), t, 0.0)
    for e in range(4):
        add(pizz(hz(root if e % 2 == 0 else root + 7), beat * 0.9, 0.22), t + e * beat, -0.1)
    arp = tri + [tri[0] + 12, tri[2], tri[1]] + [tri[0] + 12, tri[1] + 12]
    for e, m in enumerate(arp):
        add(harpsi(hz(m + 12), beat * 1.2, 0.05), t + e * beat / 2, 0.3 if e % 2 else -0.2)
    t += bar; b += 1

for k, m in enumerate((86, 90, 93, 98)):
    add(chime(hz(m), 2.0, 0.07), CHIME_AT + 0.08 + k * 0.09, -0.2 + k * 0.13)

mix = np.stack([L, R], 1)
fade = int(1.2 * SR)
mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix[:int(0.05 * SR)] *= np.linspace(0, 1, int(0.05 * SR))[:, None]
mix = mix / (np.abs(mix).max() + 1e-9) * 0.5
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', OUT, DUR)
