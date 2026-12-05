#!/usr/bin/env python3
"""Upbeat comic-book hero bed made in code (brassy stabs, driving bass, snare, a big hit on POW).
Writes music.wav at 44.1 kHz stereo. Quiet enough to talk over."""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 23.6
BPM = 128
beat = 60 / BPM
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(5)

O=[0, 3.2, 6.6, 10, 13.4, 16.8, 20.2, 23.6]
S=[0.0, 3.06, 8.67, 13.55, 16.94, 19.34, 24.39, 28.38]
def WT(t):
    for i in range(6,-1,-1):
        if t>=O[i]-1e-6: return S[i]+min(t-O[i], S[i+1]-S[i]-0.05)
    return t
def hz(m): return 440 * 2 ** ((m - 69) / 12)

def brass(f, dur, amp=0.1):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.zeros(n)
    for h in range(1, 9):
        sig += np.sin(2 * np.pi * f * h * t + 0.3 * np.sin(2 * np.pi * 5 * t)) / h * (1 - 0.06 * h)
    env = np.minimum(1, t / 0.03) * np.exp(-t * 2.5)
    return sig * env * amp

def bass(f, dur, amp=0.25):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * f * t) + 0.4 * np.sign(np.sin(2 * np.pi * f * t)) * 0.3
    return sig * np.exp(-t * 4) * np.minimum(1, t / 0.005) * amp

def kick(amp=0.5):
    n = int(0.25 * SR); t = np.arange(n) / SR
    f = 120 * np.exp(-t * 18) + 45
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14) * amp

def snare(amp=0.18):
    n = int(0.2 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n)
    return (no * 0.8 + np.sin(2 * np.pi * 190 * t)) * np.exp(-t * 22) * amp

def hat(amp=0.04):
    n = int(0.06 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(4) / 4, 'same')
    return no * np.exp(-t * 60) * amp

def hit(amp=0.6):
    n = int(1.4 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n)
    low = np.sin(2 * np.pi * np.cumsum(90 * np.exp(-t * 6) + 40) / SR)
    return (no * 0.5 * np.exp(-t * 5) + low * np.exp(-t * 3)) * amp

def add(sig, at, pan=0.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i]
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

# C - Ab - Bb - C (heroic major/mixolydian loop)
chords = [[60, 64, 67], [56, 60, 63], [58, 62, 65], [60, 64, 67]]
roots = [36, 32, 34, 36]
bar = 4 * beat
t = 0.0; b = 0
while t < DUR:
    c = chords[b % 4]
    for off in (0, 1.5, 2.5):
        for m in c:
            add(brass(hz(m), beat * 1.2, 0.045), t + off * beat, -0.2)
    for e in range(8):
        add(bass(hz(roots[b % 4] + (12 if e % 2 else 0)), beat * 0.45, 0.16), t + e * beat / 2, 0.0)
    for q in range(4):
        add(kick(0.32), t + q * beat)
        if q % 2: add(snare(0.07), t + q * beat, 0.1)
    for e in range(8):
        add(hat(0.03), t + e * beat / 2, 0.4)
    t += bar; b += 1

# sound-effect hits that line up with the comic SFX
for at, a in ((8.15, 0.16), (11.6, 0.12), (13.95, 0.34)):
    add(hit(a), WT(at), 0.0)

mix = np.stack([L, R], 1)
env = np.ones(N); fi = int(0.3 * SR); fo = int(1.4 * SR)
env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
mix *= env[:, None]
mix = np.tanh(mix * 1.3)
mix *= 0.32 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix * 32767).astype(np.int16)
with wave.open(sys.argv[2] if len(sys.argv) > 2 else 'music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
