#!/usr/bin/env python3
"""Boss-fight bed made in code: driving synth bass, punchy kick/snare, a minor arpeggio lead,
hit thumps on each attack, rising power-up chimes, a K.O. boom and a short victory fanfare.
Usage: python3 music.py DUR out.wav. Writes 44.1 kHz stereo, quiet enough to talk over."""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.5
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)
BPM = 140; beat = 60 / BPM

O=[0, 3, 6.5, 10, 13.5, 17.5, 21, 24.5]
S=[0.0, 3.95, 7.09, 12.33, 16.98, 22.98, 28.63, 32.42]
def WT(t):
    for i in range(6,-1,-1):
        if t>=O[i]-1e-6: return S[i]+min(t-O[i], S[i+1]-S[i]-0.05)
    return t
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t * d)

def add(sig, at, pan=0.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i]
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

def bass(f, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 7))
    return np.tanh(sig * 1.2) * env(n, 0.004, 6) * amp

def lead(f, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sign(np.sin(2 * np.pi * f * t)) * 0.5 + np.sin(2 * np.pi * f * t) * 0.5
    sig = np.convolve(sig, np.ones(6) / 6, 'same')
    return sig * env(n, 0.003, 9) * amp

def kick(amp):
    n = int(0.25 * SR); t = np.arange(n) / SR
    f = 50 + 110 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 14) * amp

def snare(amp):
    n = int(0.2 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(5) / 5, 'same')
    return (no * 0.7 + np.sin(2 * np.pi * 190 * t) * 0.5) * env(n, 0.001, 22) * amp

def hat(amp):
    n = int(0.06 * SR)
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(8) / 8, 'same')
    return no * env(n, 0.001, 60) * amp

def chime(f, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.01 * t) * np.exp(-t * 5)
    return sig * env(n, 0.002, 3.0) * amp

def thump(amp):
    n = int(0.45 * SR); t = np.arange(n) / SR
    f = 40 + 200 * np.exp(-t * 18)
    no = rng.normal(0, 1, n) * np.exp(-t * 30) * 0.4
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) + no) * env(n, 0.001, 7) * amp

# A minor progression: Am F C G, one bar each
prog = [(57, [69, 72, 76]), (53, [65, 69, 72]), (48, [64, 67, 72]), (55, [67, 71, 74])]
t = 0.0; b = 0
while t < DUR:
    root, arp = prog[b % 4]
    for e in range(8):
        add(bass(hz(root - 12 + (12 if e % 2 else 0)), beat * 0.45, 0.20), t + e * beat / 2, -0.1)
        add(hat(0.05 if e % 2 else 0.03), t + e * beat / 2, 0.4)
    for q in range(4):
        add(kick(0.42), t + q * beat)
        if q % 2: add(snare(0.08), t + q * beat, 0.1)
    if b >= 1:
        pat = [0, 1, 2, 1, 0, 1, 2, 1]
        for e, k in enumerate(pat):
            add(lead(hz(arp[k]), beat * 0.4, 0.045), t + e * beat / 2, 0.3 - 0.08 * k)
    t += 4 * beat; b += 1

# attacks land
for at in (7.1, 8.1, 10.5, 11.3, 12.1):
    add(thump(0.2), WT(at))
# power-ups: rising chimes
for j, at in enumerate((14.0, 14.8, 15.6)):
    for k, m in enumerate((72, 76, 79, 84)):
        add(chime(hz(m + 2 * j), 0.9, 0.07), WT(at) + k * 0.06, -0.3 + 0.2 * k)
# boss hits + K.O.
for at in (17.9, 18.4, 18.9):
    add(thump(0.18), WT(at))
add(thump(0.34), WT(19.4)); add(thump(0.22), WT(19.45))
# victory fanfare
for k, (m, d) in enumerate(((72, 0.15), (76, 0.15), (79, 0.15), (84, 0.6))):
    add(chime(hz(m), 1.2, 0.10), WT(21.2) + k * 0.16, 0)

mix = np.stack([L, R], 1)
e = np.ones(N); fi = int(0.3 * SR); fo = int(1.6 * SR)
e[:fi] = np.linspace(0, 1, fi); e[-fo:] = np.linspace(1, 0, fo)
mix *= e[:, None]
mix = np.tanh(mix * 1.3)
mix *= 0.30 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix * 32767).astype(np.int16)
with wave.open(sys.argv[2] if len(sys.argv) > 2 else 'music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
