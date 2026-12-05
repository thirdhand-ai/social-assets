#!/usr/bin/env python3
"""Upbeat TV game show bed made in code (brass stabs, bouncy bass, organ chords, drums)
plus show sound effects: a buzzer on the red X, a ding on the booking, a fanfare and applause on the win.
Writes a 44.1 kHz stereo wav. Quiet enough to talk over. Usage: music.py DUR out.wav"""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 23.6
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
BPM = 128
beat = 60 / BPM
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(9)

O=[0, 3.2, 6.6, 10, 13.4, 16.8, 20.2, 23.6]
S=[0.0, 5.49, 10.94, 15.64, 22.59, 27.96, 32.27, 35.74]
def WT(t):
    for i in range(6,-1,-1):
        if t>=O[i]-1e-6: return S[i]+min(t-O[i], S[i+1]-S[i]-0.05)
    return t
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def env_adsr(n, a=0.005, d=0.08, s=0.6, r=0.06):
    t = np.arange(n) / SR; e = np.ones(n) * s
    ai = int(a * SR); di = int(d * SR); ri = int(r * SR)
    e[:ai] = np.linspace(0, 1, max(ai, 1))
    e[ai:ai + di] = np.linspace(1, s, len(e[ai:ai + di]))
    if ri: e[-ri:] *= np.linspace(1, 0, ri)
    return e

def brass(f, dur, amp=0.1):
    n = int(dur * SR); t = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t)
    sig = sum(np.sin(2 * np.pi * f * h * t * vib) / h ** 1.1 for h in range(1, 9))
    return sig * env_adsr(n, 0.02, 0.1, 0.7, 0.05) * amp

def organ(f, dur, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2 * f * t) + 0.3 * np.sin(2 * np.pi * 3 * f * t)
    return sig * env_adsr(n, 0.01, 0.05, 0.8, 0.04) * amp

def bass(f, dur, amp=0.25):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t)
    return sig * np.exp(-t * 4) * np.minimum(1, t / 0.005) * amp

def kick(amp=0.5):
    n = int(0.25 * SR); t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14) * amp

def snare(amp=0.18):
    n = int(0.2 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(8) / 8, 'same')
    return (no * 0.8 + np.sin(2 * np.pi * 190 * t) * 0.5) * np.exp(-t * 22) * amp

def hat(amp=0.05):
    n = int(0.06 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(3) / 3, 'same')
    return no * np.exp(-t * 70) * amp

def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

# I - vi - IV - V in Bb, bouncy
chords = [[58, 62, 65], [55, 58, 62], [51, 55, 58], [53, 57, 60]]
roots = [46, 43, 39, 41]
riff = [70, None, 74, 77, None, 74, 77, 79]  # eighth notes over each bar

bar = 4 * beat
t = 0.0; b = 0
while t < DUR:
    c = chords[b % 4]; r = roots[b % 4]
    for q in range(4):
        add(kick(0.42 if q in (0, 2) else 0.0), t + q * beat)
        if q in (1, 3): add(snare(0.09), t + q * beat, 0.1)
        add(hat(), t + q * beat + beat / 2, 0.4)
        add(hat(0.03), t + q * beat, 0.4)
        add(bass(hz(r - 12 + (7 if q % 2 else 0)), beat * 0.9), t + q * beat)
    for off in (0.5, 1.5, 2.5, 3.5):  # offbeat organ stabs
        for m in c: add(organ(hz(m), beat * 0.4), t + off * beat, -0.3)
    if b % 2 == 1:
        for k, m in enumerate(riff):
            if m: add(brass(hz(m - 12 + (c[0] - 58)), beat * 0.42, 0.06), t + k * beat / 2, 0.25)
    else:
        for m in c: add(brass(hz(m), beat * 0.3, 0.05), t, 0.25)
    t += bar; b += 1

# ---- sound effects ----
def buzzer(dur=0.7, amp=0.12):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sign(np.sin(2 * np.pi * 110 * t)) * 0.6 + np.sign(np.sin(2 * np.pi * 116 * t)) * 0.4
    sig = np.convolve(sig, np.ones(12) / 12, 'same')
    return sig * env_adsr(n, 0.005, 0.05, 0.9, 0.08) * amp

def ding(amp=0.18):
    n = int(1.4 * SR); t = np.arange(n) / SR
    sig = sum(np.sin(2 * np.pi * f * t) * a * np.exp(-t * d) for f, a, d in ((1568, 1, 3), (3136, 0.4, 6), (2093, 0.6, 4)))
    return sig * np.minimum(1, t / 0.002) * amp

def applause(dur=2.6, amp=0.06):
    n = int(dur * SR); t = np.arange(n) / SR
    out = np.zeros(n)
    for _ in range(int(dur * 60)):
        i = rng.integers(0, n - 2000)
        cl = rng.normal(0, 1, 1200) * np.exp(-np.arange(1200) / SR * 300)
        out[i:i + 1200] += cl * rng.uniform(0.3, 1)
    e = np.minimum(1, t / 0.3) * np.minimum(1, (dur - t) / 0.8)
    return out * e * amp

def fanfare(at):
    for k, m in enumerate([70, 74, 77, 82]):
        add(brass(hz(m), 0.18 if k < 3 else 0.9, 0.055), at + k * 0.14, 0.0)

add(buzzer(0.5, 0.07), WT(6.6 + 1.0), 0.1)            # red X on Shop 1
for k in range(3): add(buzzer(0.2, 0.045), WT(10.0 + 0.4 + k * 0.8), 0.1)  # strikes
add(ding(0.12), WT(13.4 + 1.95), 0.2)            # booked on Shop 2
fanfare(WT(16.8 + 0.1))
add(applause(2.8, 0.03), WT(16.8 + 0.2), 0.0)

mix = np.stack([L, R], 1)
env = np.ones(N); fi = int(0.4 * SR); fo = int(1.4 * SR)
env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
mix *= env[:, None]
mix = np.tanh(mix * 1.3)
mix *= 0.32 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
