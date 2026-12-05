#!/usr/bin/env python3
"""Upbeat 80s synth bed made in code (saw bass arpeggio, gated drums, poly-synth chords, bell lead).
Writes a 44.1 kHz stereo wav. Quiet enough to talk over."""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 23.6
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
BPM = 118
beat = 60 / BPM
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)

def hz(m): return 440 * 2 ** ((m - 69) / 12)

def saw(f, n, detune=0.0):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for h in range(1, 12):
        out += np.sin(2 * np.pi * f * (1 + detune) * h * t) / h
    return out

def lowpass(x, k=0.15):
    y = np.zeros_like(x); acc = 0.0
    for i in range(len(x)):
        acc += k * (x[i] - acc); y[i] = acc
    return y

def bassnote(f, dur, amp=0.25):
    n = int(dur * SR); t = np.arange(n) / SR
    s = saw(f, n) * np.exp(-t * 6) * np.minimum(1, t / 0.003)
    return lowpass(s, 0.12) * amp

def pad(fs, dur, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(saw(f, n, d) for f in fs for d in (-0.004, 0.004))
    env = np.minimum(1, t / 0.08) * np.exp(-t * 0.9)
    return lowpass(s, 0.06) * env * amp

def bell(f, dur, amp=0.08):
    n = int(dur * SR); t = np.arange(n) / SR
    mod = np.sin(2 * np.pi * f * 3.5 * t) * 2.0 * np.exp(-t * 4)
    return np.sin(2 * np.pi * f * t + mod) * np.exp(-t * 3) * np.minimum(1, t / 0.002) * amp

def kick(amp=0.5):
    n = int(0.25 * SR); t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12) * amp

def snare(amp=0.18):
    n = int(0.3 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n)
    gate = (t < 0.18).astype(float)   # gated 80s snare
    return (no * 0.8 + np.sin(2 * np.pi * 190 * t) * 0.5) * np.exp(-t * 6) * gate * amp

def hat(amp=0.04):
    n = int(0.05 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(4) / 4, 'same')
    return no * np.exp(-t * 80) * amp

def add(sig, at, pan=0.0):
    i = int(at * SR)
    if i >= N: return
    sig = sig[:N - i]
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

# Am - F - C - G
chords = [[57, 60, 64], [53, 57, 60], [55, 60, 64], [55, 59, 62]]
roots = [45, 41, 48, 43]
lead = [76, 74, 72, 74, 72, 69, 67, 69]
bar = 4 * beat
t = 0.0; b = 0
while t < DUR:
    c = chords[b % 4]; r = roots[b % 4]
    add(pad([hz(m) for m in c], bar * 1.05), t, 0.0)
    for e in range(8):
        add(bassnote(hz(r - 12 + (12 if e % 2 else 0)), beat / 2 * 0.95), t + e * beat / 2)
        add(hat(), t + e * beat / 2 + beat / 4, 0.4)
    for q in range(4):
        if q in (0, 2): add(kick(), t + q * beat)
        if q in (1, 3) and b >= 1: add(snare(0.1), t + q * beat, -0.1)
    if b >= 2:
        for k in range(2):
            add(bell(hz(lead[((b - 2) % 4) * 2 + k]), 1.2), t + k * 2 * beat, 0.3)
    t += bar; b += 1

mix = np.stack([L, R], 1)
env = np.ones(N); fi = int(0.3 * SR); fo = int(1.6 * SR)
env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
mix *= env[:, None]
mix = np.tanh(mix * 1.3)
mix *= 0.30 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
