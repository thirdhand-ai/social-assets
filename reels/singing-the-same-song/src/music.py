#!/usr/bin/env python3
"""Karaoke backing track made in code: four-on-the-floor kick, claps, hats, a bouncy synth bass, electric-piano
chords and a simple lead line that "sings" each lyric. Sound effects: DM pings, a keyboard clatter while she types,
pops for the saved replies, an approve chime, and crowd cheers. Stereo wav at 44.1 kHz, quiet enough to talk over.
usage: music.py DUR OUT"""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.5
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
BPM = 112; beat = 60 / BPM
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11)
O=[0, 3.2, 6.8, 10.4, 13.8, 17.4, 21, 24.5]
S=[0.0, 3.29, 7.83, 13.25, 17.61, 22.9, 28.59, 33.24]
def WT(t):
    for i in range(6,-1,-1):
        if t>=O[i]-1e-6: return S[i]+min(t-O[i], S[i+1]-S[i]-0.05)
    return t
SC = S[:7] + [S[7]]
def hz(m): return 440 * 2 ** ((m - 69) / 12)

def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

def tt(d): return np.arange(int(d * SR)) / SR

def kick(a=0.22):
    t = tt(0.28); f = 130 * np.exp(-t * 20) + 42
    return a * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12)

def noise(d): return rng.uniform(-1, 1, int(d * SR))

def clap(a=0.07):
    t = tt(0.18); n = noise(0.18); n = np.diff(np.concatenate([[0], n]))
    env = np.exp(-t * 28) + 0.6 * np.exp(-((t - 0.012) * 300) ** 2)
    return a * n * env

def hat(a=0.025):
    t = tt(0.05); n = np.diff(np.concatenate([[0], noise(0.05)]))
    return a * n * np.exp(-t * 90)

def bass(f, d=0.24, a=0.11):
    t = tt(d); ph = 2 * np.pi * f * t
    saw = 2 * ((f * t) % 1) - 1
    return a * (0.6 * np.sin(ph) + 0.25 * saw) * np.minimum(1, t * 200) * np.exp(-t * 6)

def epiano(f, d=0.9, a=0.05):
    t = tt(d)
    return a * np.exp(-t * 3.5) * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 8)
                                   + 0.15 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 14))

def lead(f, d, a=0.045):
    t = tt(d); vib = 1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t * 4)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    sq = np.tanh(3 * np.sin(ph)) * 0.6 + 0.4 * np.sin(2 * ph)
    env = np.minimum(1, t * 60) * np.minimum(1, (d - t) * 30)
    return a * sq * env

def ping(a=0.08):
    t = tt(0.5)
    return a * np.exp(-t * 7) * (np.sin(2 * np.pi * 1318 * t) * (t < 0.09) + np.sin(2 * np.pi * 1760 * t) * (t >= 0.09))

def popsnd(a=0.08, f0=540):
    t = tt(0.12); f = f0 + 900 * np.exp(-t * 40)
    return a * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35)

def tick(a=0.03):
    t = tt(0.03); n = np.diff(np.concatenate([[0], noise(0.03)]))
    return a * n * np.exp(-t * 160)

def chime(f, a=0.08):
    t = tt(1.4)
    return a * np.exp(-t * 3) * (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 6))

def cheer(d=1.8, a=0.05):
    t = tt(d); n = noise(d)
    k1 = np.convolve(n, np.ones(4) / 4, 'same'); k2 = np.convolve(n, np.ones(40) / 40, 'same')
    env = np.minimum(1, t * 6) * np.exp(-t * 1.6)
    wob = 0.7 + 0.3 * np.sin(2 * np.pi * 7 * t + rng.uniform(0, 6))
    return a * (k1 - k2) * env * wob * 4

# progression: F - G - Em - Am, one bar per chord
prog = [(53, [65, 69, 72]), (55, [67, 71, 74]), (52, [64, 67, 71]), (57, [64, 69, 72])]
bar = 4 * beat
nbars = int(DUR / bar) + 1
for b in range(nbars):
    t0 = b * bar
    root, ch = prog[b % 4]
    for q in range(4):
        at = t0 + q * beat
        if at >= DUR: break
        sparse = SC[3] <= at < SC[4]          # the "typing from scratch" stretch drops the drums back
        if not sparse or q % 2 == 0: add(kick(), at)
        if q in (1, 3) and not sparse: add(clap(), at, pan=0.1)
        add(hat(), at + beat / 2, pan=0.35)
        add(bass(hz(root - 12), 0.22), at, pan=-0.05)
        add(bass(hz(root), 0.16, 0.06), at + beat * 0.5, pan=0.05)
    for k, m in enumerate(ch): add(epiano(hz(m), 1.6), t0 + 0.01 * k, pan=(k - 1) * 0.3)
    add(epiano(hz(ch[1] + 12), 0.6, 0.03), t0 + 2 * beat, pan=0.3)

# lead line that sings along with each lyric sweep (start, end, notes)
def sing(a, b, notes):
    step = (b - a) / len(notes)
    for j, m in enumerate(notes): add(lead(hz(m), step * 0.92) * 0.55, a + j * step, pan=-0.1)
sing(0.25, 0.95, [72, 72, 74, 76]); sing(0.95, 1.6, [77, 76, 74]); sing(1.6, 2.2, [72, 74, 72])
sing(S[1] + 0.35, S[1] + 1.15, [69, 72, 72, 74]); sing(S[1] + 1.15, S[1] + 1.65, [76, 74])
sing(S[2] + 0.35, S[2] + 1.25, [72, 72, 72, 74, 76, 74]); sing(S[2] + 1.25, S[2] + 2.05, [74, 74, 76, 77, 76]); sing(S[2] + 2.05, S[2] + 2.75, [79, 77, 76, 74])
sing(S[4] + 0.3, S[4] + 1.0, [72, 76, 79])
sing(S[6] + 0.35, S[6] + 1.0, [72, 74, 76, 77]); sing(S[6] + 1.0, S[6] + 1.6, [79, 77, 76, 72])

# sfx
for j in range(4): add(popsnd(0.07, 560 + 40 * j), 0.5 + 0.16 * j, pan=-0.4 + 0.27 * j)
for j in range(3): add(ping(), S[1] + 0.9 + 0.6 * j, pan=0.3)
add(popsnd(0.08, 480), S[2] + 2.6)
for j in range(36): add(tick(0.03 + 0.01 * (j % 3)), S[3] + 0.3 + 0.065 * j + 0.02 * rng.uniform(), pan=rng.uniform(-0.3, 0.3))
for j in range(4): add(popsnd(0.08, 600 + 30 * j), S[4] + 0.9 + 0.32 * j, pan=(j - 1.5) * 0.25)
add(ping(0.06), S[5] + 0.25, pan=-0.3); add(popsnd(0.07, 700), S[5] + 0.95, pan=0.3)
add(tick(0.06), S[5] + 2.2)
for k, m in enumerate([76, 79, 84]): add(chime(hz(m)), S[5] + 2.45 + 0.1 * k, pan=(k - 1) * 0.3)
add(cheer(2.0, 0.025), S[5] + 2.5)
add(cheer(2.2, 0.025), S[6] + 0.6)

fade = np.minimum(1, (DUR - np.arange(N) / SR) / 1.2)
mx = max(np.abs(L).max(), np.abs(R).max(), 1e-6)
g = 0.5 / mx
data = np.stack([L * g * fade, R * g * fade], 1)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(data, -1, 1) * 32767).astype('<i2').tobytes())
print('wrote', OUT)
