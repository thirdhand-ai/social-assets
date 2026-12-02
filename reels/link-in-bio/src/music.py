#!/usr/bin/env python3
"""Late-night house band bed made in code: walking bass, swung ride cymbal and brushes, brass stabs on the chord changes,
a sad trombone for the dead links, a drum fill into the fix, and crowd applause on the open, the booking and the sign-off.
Stereo wav at 44.1 kHz, quiet enough to talk over. Usage: python3 music.py DUR out.wav"""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.6
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
BPM = 112; beat = 60 / BPM; bar = 4 * beat
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(5)
def hz(m): return 440 * 2 ** ((m - 69) / 12)

def add(sig, at, pan=0.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i]
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

def bass(f, dur, amp=0.2):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    return s * np.exp(-t * 3.2) * np.minimum(1, t / 0.006) * amp

def ride(amp=0.03):
    n = int(0.35 * SR); t = np.arange(n) / SR
    s = rng.normal(0, 1, n); s = s - np.convolve(s, np.ones(6) / 6, 'same')
    return (s * 0.7 + 0.3 * np.sin(2 * np.pi * 5200 * t)) * np.exp(-t * 9) * amp

def snare(amp=0.05):
    n = int(0.16 * SR); t = np.arange(n) / SR
    return (rng.normal(0, 1, n) * 0.8 + 0.4 * np.sin(2 * np.pi * 190 * t)) * np.exp(-t * 26) * amp

def kick(amp=0.14):
    n = int(0.2 * SR); t = np.arange(n) / SR
    f = 100 * np.exp(-t * 20) + 48
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14) * amp

def brass(notes, dur=0.32, amp=0.035):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for m in notes:
        f = hz(m)
        for h in range(1, 7):
            s += np.sin(2 * np.pi * f * h * t * (1 + 0.002 * h)) / h ** 1.15
    env = np.minimum(1, t / 0.025) * np.exp(-t * 4.5)
    return s * env * amp

def piano(notes, dur=0.6, amp=0.03):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for m in notes:
        f = hz(m)
        s += (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 5)
    return s * np.minimum(1, t / 0.004) * amp

def applause(dur, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for _ in range(int(dur * 260)):
        i = rng.integers(0, n - 2000); ln = rng.integers(300, 900)
        s[i:i + ln] += rng.normal(0, 1, ln) * np.exp(-np.arange(ln) / 120) * rng.uniform(0.3, 1)
    env = np.minimum(1, t / 0.25) * np.minimum(1, (dur - t) / 0.8)
    return s * env * amp

def trombone(start):
    for k, (m, d) in enumerate(((58, 0.42), (57, 0.42), (56, 0.42), (55, 1.1))):
        n = int(d * SR); t = np.arange(n) / SR
        f = hz(m) * (1 + (0.02 * np.sin(2 * np.pi * 5.5 * t) if k == 3 else 0))
        ph = 2 * np.pi * np.cumsum(f * np.ones(n)) / SR
        s = sum(np.sin(h * ph) / h for h in range(1, 8))
        env = np.minimum(1, t / 0.04) * np.minimum(1, (d - t) / 0.08)
        add(s * env * 0.05, start + sum(x[1] for x in ((58, 0.42), (57, 0.42), (56, 0.42))[:k]) , 0.1)

# ii-V-I-VI in F: Gm7 C7 Fmaj7 D7
prog = [([55, 58, 62, 65], 43), ([52, 58, 60, 64], 48), ([53, 57, 60, 64], 41), ([54, 57, 60, 62], 50)]
walk = {43: [43, 46, 50, 49], 48: [48, 52, 55, 54], 41: [41, 45, 48, 49], 50: [50, 54, 57, 44]}
SAD0, SAD1 = 10.2, 13.6
t0 = 0.0; b = 0
while t0 < DUR:
    chord, root = prog[b % 4]
    sad = SAD0 - 0.2 <= t0 < SAD1
    for k, m in enumerate(walk[root]):
        add(bass(hz(m), beat * 0.95, 0.16 if sad else 0.2), t0 + k * beat, -0.15)
    for k in range(4):
        sw = beat * 2 / 3
        add(ride(0.022 if sad else 0.03), t0 + k * beat, 0.4)
        if k % 2 == 1: add(ride(0.018), t0 + k * beat + sw, 0.4); add(snare(0.03), t0 + k * beat, -0.1)
        if k in (0, 2): add(kick(0.1 if sad else 0.13), t0 + k * beat)
    if not sad:
        add(piano(chord, 0.5, 0.022), t0 + beat * 1.66, -0.35)
        add(piano(chord, 0.5, 0.018), t0 + beat * 3.66, -0.35)
        add(brass([m + 12 for m in chord], 0.3, 0.03), t0, 0.25)
    t0 += bar; b += 1
# big band hits on the open and the sign-off
for at in (0.0, 0.36, 21.2, 21.56):
    add(brass([65, 69, 72, 77], 0.42, 0.05), at, 0.2)
add(brass([60, 65, 69, 72, 77], 1.4, 0.05), 23.0, 0.0)
# drum fill into the fix
for k in range(8): add(snare(0.06), 13.6 - 0.9 + k * 0.11, -0.2 + 0.05 * k)
trombone(10.25)
add(applause(2.6), 0.0, -0.2); add(applause(2.8, 0.045), 18.6, 0.2); add(applause(3.0, 0.05), 21.6, 0.0)
mix = np.stack([L, R], 1)
env = np.ones(N); fi = int(0.05 * SR); fo = int(1.2 * SR)
env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
mix *= env[:, None]
mix = np.tanh(mix * 1.3)
mix *= 0.30 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
