#!/usr/bin/env python3
"""Stop-motion kitchen bed made in code: pizzicato plucks, a soft marimba, and a woodblock "tick-tock" like the wall clock.
The evening scenes get sleepier (minor chords, slower tune). After the fix it turns bright and bouncy with a glockenspiel.
Stereo wav at 44.1 kHz, quiet enough to talk over.  usage: music.py DUR OUT FIX_AT"""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.5
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
FIX_AT = float(sys.argv[3]) if len(sys.argv) > 3 else 12.8
BPM = 100; beat = 60 / BPM; bar = 4 * beat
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

def pizz(f, dur=0.35, amp=0.10):
    n = int(dur * SR); p = max(2, int(SR / f))
    buf = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.49 * (buf[i % p] + buf[(i + 1) % p])
    t = np.arange(n) / SR
    return out * amp * np.exp(-t * 7) * np.minimum(1, np.arange(n) / 30)

def marimba(f, dur=0.6, amp=0.07):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 30)
    return s * np.exp(-t * 6) * np.minimum(1, t / 0.003) * amp

def glock(f, dur=0.8, amp=0.045):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 9)
    return s * np.exp(-t * 4.5) * np.minimum(1, t / 0.002) * amp

def bass(f, dur, amp=0.14):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 3) * np.minimum(1, t / 0.01) * amp

def tick(pitch=1.0, amp=0.05):
    n = int(0.05 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 1700 * pitch * t) * np.exp(-t * 120) + rng.normal(0, 0.3, n) * np.exp(-t * 300)
    return s * amp

# evening: C - Am - F - G ; late night: Am - F - Dm - E ; fix: C - G - Am - F (bouncy)
eve = ([60, 64, 67], [57, 60, 64], [53, 57, 60], [55, 59, 62]); eve_r = [36, 33, 41, 43]
late = ([57, 60, 64], [53, 57, 60], [50, 53, 57], [52, 56, 59]); late_r = [33, 41, 38, 40]
fix = ([60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]); fix_r = [36, 43, 45, 41]
mel_eve = [72, 74, 76, 79, 76, 74, 72, 69]
mel_fix = [76, 79, 81, 79, 84, 81, 79, 76]
t0 = 0.0; b = 0
while t0 < DUR:
    k = b % 4
    if t0 >= FIX_AT - 0.2:
        ch, rt, mood = fix[k], fix_r[k], 'fix'
    elif t0 >= 8.0:
        ch, rt, mood = late[k], late_r[k], 'late'
    else:
        ch, rt, mood = eve[k], eve_r[k], 'eve'
    for st in (0, 1, 2, 3):
        # the clock: tick on beats, tock on offbeats
        add(tick(1.0 if st % 2 == 0 else 0.75, 0.05 if mood != 'fix' else 0.03), t0 + st * beat, -0.4)
    add(bass(hz(rt), beat * 1.8), t0); add(bass(hz(rt + 7), beat * 1.4, 0.1), t0 + 2 * beat)
    hits = (0, 1.5, 2, 3) if mood != 'fix' else (0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5)
    for st in hits:
        for j, m in enumerate(ch):
            add(pizz(hz(m), 0.35, 0.06 if mood != 'late' else 0.045), t0 + st * beat + j * 0.01, -0.2 + 0.2 * j)
    if mood == 'eve':
        for e in range(0, 8, 2):
            add(marimba(hz(mel_eve[(e + b) % 8]), 0.6, 0.06), t0 + e * beat / 2, 0.3)
    elif mood == 'late':
        for e in (0, 3, 6):
            add(marimba(hz(mel_eve[(e + b) % 8] - 3), 0.8, 0.05), t0 + e * beat / 2, 0.3)
    else:
        for e in range(8):
            add(marimba(hz(mel_fix[e]), 0.5, 0.055), t0 + e * beat / 2, 0.3)
            if e % 2 == 0:
                add(glock(hz(mel_fix[e] + 12), 0.7), t0 + e * beat / 2, 0.5)
    t0 += bar; b += 1
# a little "ding" right when the fix starts
for j, m in enumerate((84, 88, 91)):
    add(glock(hz(m), 1.2, 0.06), FIX_AT + 0.4 + j * 0.09, 0.2)

mix = np.stack([L, R], 1)
env = np.ones(N); fi = int(0.4 * SR); fo = int(1.4 * SR)
env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
mix *= env[:, None]
mix = np.tanh(mix * 1.4)
mix *= 0.30 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
