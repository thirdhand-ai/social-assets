#!/usr/bin/env python3
"""Science fair bed made in code: bouncy marimba riff, pizzicato bass, woodblock ticks and a little
'ding' on each test result. Stereo wav at 44.1 kHz, quiet enough to talk over."""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.0
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
BPM = 118; beat = 60 / BPM; bar = 4 * beat
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)
def hz(m): return 440 * 2 ** ((m - 69) / 12)

def add(sig, at, pan=0.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i]
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

def marimba(f, dur=0.5, amp=0.08):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.25*np.sin(2*np.pi*f*4*t)*np.exp(-t*30) + 0.1*np.sin(2*np.pi*f*10*t)*np.exp(-t*60)
    return sig * np.exp(-t * 7) * np.minimum(1, t / 0.002) * amp

def pizz(f, dur=0.35, amp=0.14):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.4*np.sin(4*np.pi*f*t)*np.exp(-t*12) + 0.15*np.sin(6*np.pi*f*t)*np.exp(-t*20)
    return sig * np.exp(-t * 9) * np.minimum(1, t / 0.004) * amp

def wood(f=1800, amp=0.05):
    n = int(0.06 * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.5*np.sin(2*np.pi*f*1.5*t)) * np.exp(-t * 80) * amp

def ding(f, amp=0.07):
    n = int(1.2 * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*f*2.0*t) + 0.15*np.sin(2*np.pi*f*3.01*t)) * np.exp(-t*3) * np.minimum(1, t/0.002) * amp

# F - Dm - Bb - C
chords = [[65, 69, 72], [62, 65, 69], [58, 62, 65], [60, 64, 67]]
roots = [41, 38, 34, 36]
riff = [0, 2, 1, 2, 0, 2, 1, 2]   # chord tone index per eighth
lead = [[77, None, 76, 77, 79, None, 77, None], [74, None, 72, 74, 77, None, 74, None],
        [74, 72, 70, None, 72, 74, 77, None], [76, None, 79, None, 77, 76, 72, None]]
t0 = 0.0; b = 0
while t0 < DUR:
    k = b % 4
    for e in range(8):
        m = chords[k][riff[e]] + (12 if e in (3, 7) else 0)
        add(marimba(hz(m), 0.45, 0.06 if e % 2 == 0 else 0.045), t0 + e * beat / 2, 0.3)
    for e, m in enumerate(lead[k]):
        if m is not None and b >= 2:
            add(marimba(hz(m + 12), 0.6, 0.035), t0 + e * beat / 2, -0.35)
    for q in range(4):
        add(pizz(hz(roots[k] + (7 if q % 2 else 0) + 12), 0.4), t0 + q * beat, -0.1)
    for e in range(8):
        add(wood(1900 if e % 2 else 1500, 0.03 if e % 2 else 0.045), t0 + e * beat / 2, -0.55 + 0.1 * (e % 2))
    t0 += bar; b += 1
# result dings: tests reveal at scene start + 2.15 s; pass/fail tones, a bigger chime on the ribbon
for at, good in [(3.2 + 2.15, False), (6.6 + 2.15, False), (10.0 + 2.15, True), (13.4 + 2.15, False)]:
    if good:
        for j, m in enumerate([84, 88, 91]): add(ding(hz(m), 0.05), at + j * 0.07, 0.2)
    else:
        add(ding(hz(72), 0.05), at, 0.2); add(ding(hz(71), 0.04), at + 0.12, 0.2)
for j, m in enumerate([84, 88, 91, 96]):
    add(ding(hz(m), 0.05), 16.8 + 0.9 + j * 0.08, 0.0)

mix = np.stack([L, R], 1)
env = np.ones(N); fi = int(0.3 * SR); fo = int(1.4 * SR)
env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
mix *= env[:, None]
mix = np.tanh(mix * 1.4)
mix *= 0.30 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
