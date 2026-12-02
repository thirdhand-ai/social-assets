#!/usr/bin/env python3
"""Dreamy underwater bed made in code: soft pads, a bubbly arpeggio, deep bass pulses and little bubble pops.
Writes a stereo wav at 44.1 kHz. Quiet enough to talk over. Lifts into a brighter chord near the end (the ascent)."""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 23.6
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
BPM = 92; beat = 60 / BPM; bar = 4 * beat
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11)
def hz(m): return 440 * 2 ** ((m - 69) / 12)

def add(sig, at, pan=0.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i]
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

def pad(f, dur, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = sum(np.sin(2 * np.pi * f * d * t + p) for d, p in ((1.0, 0), (1.004, 1.1), (0.996, 2.3)))
    sig += 0.3 * np.sin(2 * np.pi * f * 2.002 * t)
    env = np.minimum(1, t / 0.9) * np.minimum(1, (dur - t) / 0.9)
    return sig * env * amp * (1 + 0.15 * np.sin(2 * np.pi * 0.3 * t))

def bloop(f, dur=0.5, amp=0.08):
    n = int(dur * SR); t = np.arange(n) / SR
    ff = f * (1 + 0.06 * np.exp(-t * 30))
    ph = 2 * np.pi * np.cumsum(ff) / SR
    sig = np.sin(ph) + 0.2 * np.sin(2 * ph)
    return sig * np.exp(-t * 6) * np.minimum(1, t / 0.003) * amp

def bass(f, dur, amp=0.18):
    n = int(dur * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 2.2) * np.minimum(1, t / 0.02) * amp

def bubble(amp=0.04):
    dur = rng.uniform(0.05, 0.12); n = int(dur * SR); t = np.arange(n) / SR
    f0 = rng.uniform(500, 1100)
    ph = 2 * np.pi * np.cumsum(f0 * (1 + 3 * t / dur)) / SR
    return np.sin(ph) * np.exp(-t * 35) * amp

# Dm9 - Bbmaj7 - Fmaj7 - C(add9); last bars lift to F and Gsus
chords = [[50, 57, 60, 64, 65], [46, 53, 57, 62, 65], [41, 53, 57, 60, 64], [48, 55, 60, 62, 67]]
roots = [38, 34, 41, 36]
arp = [[62, 65, 69, 72, 69, 65, 64, 65], [62, 65, 69, 70, 69, 65, 62, 58], [60, 64, 65, 69, 72, 69, 65, 64], [62, 64, 67, 72, 74, 72, 67, 64]]
t0 = 0.0; b = 0
while t0 < DUR:
    k = b % 4
    lift = t0 > DUR - 2.6 * bar
    for m in chords[k]:
        add(pad(hz(m + (12 if lift else 0) - 12 + 12), bar + 0.9, 0.022), t0, rng.uniform(-0.4, 0.4))
    add(bass(hz(roots[k]), beat * 1.8), t0); add(bass(hz(roots[k]), beat * 1.5, 0.12), t0 + 2.5 * beat)
    if b >= 1:
        for e in range(8):
            add(bloop(hz(arp[k][e] + 12), 0.45, 0.05 if e % 2 else 0.065), t0 + e * beat / 2, 0.5 * np.sin(e))
    t0 += bar; b += 1
for _ in range(int(DUR * 2.2)):
    add(bubble(), rng.uniform(0.3, DUR - 0.5), rng.uniform(-0.8, 0.8))

mix = np.stack([L, R], 1)
# gentle low-pass for the "underwater" feel
k = 6; ker = np.ones(k) / k
mix = np.stack([np.convolve(mix[:, 0], ker, 'same'), np.convolve(mix[:, 1], ker, 'same')], 1)
env = np.ones(N); fi = int(0.8 * SR); fo = int(1.6 * SR)
env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
mix *= env[:, None]
mix = np.tanh(mix * 1.3)
mix *= 0.30 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
