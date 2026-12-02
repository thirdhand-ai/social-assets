#!/usr/bin/env python3
"""Soft, warm kitchen-jazz bed made in code (plucked chords, walking bass, brushes, vibes).
Writes music.wav at 44.1 kHz stereo. Quiet enough to talk over."""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 23.6
BPM = 104
beat = 60 / BPM
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(3)

def hz(m): return 440 * 2 ** ((m - 69) / 12)

def ks(f, dur, amp=0.2):
    # vectorised Karplus-Strong approximation: decaying harmonic stack
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.zeros(n)
    for h in range(1, 7):
        sig += np.sin(2 * np.pi * f * h * t) * (0.6 ** (h - 1)) * np.exp(-t * (2.2 + h * 1.4))
    att = np.minimum(1, t / 0.004)
    return sig * att * amp

def vibe(f, dur, amp=0.12):
    n = int(dur * SR); t = np.arange(n) / SR
    trem = 1 + 0.25 * np.sin(2 * np.pi * 5.2 * t)
    sig = (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 8)) * np.exp(-t * 1.6) * trem
    return sig * np.minimum(1, t / 0.006) * amp

def bass(f, dur, amp=0.32):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)
    return sig * np.exp(-t * 3.0) * np.minimum(1, t / 0.01) * amp

def brush(dur, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n)
    no = np.convolve(no, np.ones(6) / 6, 'same')
    no = no - np.convolve(no, np.ones(40) / 40, 'same')
    return no * np.exp(-t * 18) * amp

def add(sig, at, pan=0.0):
    i = int(at * SR)
    if i >= N: return
    sig = sig[:N - i]
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

# Fmaj7 - Dm7 - Gm7 - C7 (warm, sunny kitchen loop)
chords = [[53, 57, 60, 64], [50, 57, 60, 65], [55, 58, 62, 65], [48, 58, 64, 67]]
roots = [41, 38, 43, 36]
walk = [[41, 45, 48, 50], [38, 41, 45, 43], [43, 46, 50, 48], [36, 40, 43, 40]]
melody = [72, None, 69, 72, 74, None, 72, None, 70, None, 69, 67, 65, None, 67, None]

bar = 4 * beat
t = 0.0; b = 0
while t < DUR:
    c = chords[b % 4]
    # bossa-ish comp: hits on 1, 2&, 4
    for off in (0, 1.5, 3):
        for k, m in enumerate(c):
            add(ks(hz(m + 12), 1.2, 0.05), t + off * beat + k * 0.012, -0.3)
    for q in range(4):
        add(bass(hz(walk[b % 4][q] - 12 + 12), beat * 0.95, 0.22), t + q * beat, 0.0)
    for e in range(8):
        add(brush(0.18, 0.035 if e % 2 else 0.05), t + e * beat / 2 + (0.02 if e % 2 else 0), 0.35)
    if b >= 1:
        for q in range(4):
            m = melody[((b - 1) % 4) * 4 + q]
            if m: add(vibe(hz(m), 1.4, 0.07), t + q * beat, 0.25)
    t += bar; b += 1

mix = np.stack([L, R], 1)
env = np.ones(N); fi = int(0.6 * SR); fo = int(1.6 * SR)
env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
mix *= env[:, None]
mix = np.tanh(mix * 1.2)
mix *= 0.30 / (np.max(np.abs(mix)) + 1e-9)   # soft bed: peaks around -10 dBFS
pcm = (mix * 32767).astype(np.int16)
with wave.open(sys.argv[2] if len(sys.argv) > 2 else 'music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
