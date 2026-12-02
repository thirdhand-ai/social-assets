#!/usr/bin/env python3
"""Puppet theater bed made in code: a bouncy oom-pah (tuba + snare brush), a reedy calliope tune,
and a little music-box sparkle. Acts 1 to 3 sit in a minor key and wobble; at the fix it turns major and skips.
Stereo wav at 44.1 kHz, quiet enough to talk over.  usage: music.py DUR OUT FIX_AT"""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.6
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
FIX_AT = float(sys.argv[3]) if len(sys.argv) > 3 else 12.6
BPM = 120; beat = 60 / BPM; bar = 4 * beat
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(3)
def hz(m): return 440 * 2 ** ((m - 69) / 12)

def add(sig, at, pan=0.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i]
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

def env(n, a=0.01, r=6.0):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t * r)

def tuba(f, dur=0.3, amp=0.16):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t) + 0.15 * np.sin(6 * np.pi * f * t)
    return s * env(n, 0.015, 7) * amp

def reed(f, dur=0.25, amp=0.05, wob=0.0):
    n = int(dur * SR); t = np.arange(n) / SR
    vib = 1 + (0.004 + wob) * np.sin(2 * np.pi * 6 * t)
    ph = 2 * np.pi * f * np.cumsum(vib) / SR
    s = np.sign(np.sin(ph)) * 0.5 + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(ph)
    return s * np.minimum(1, t / 0.01) * np.exp(-t * 3) * amp

def chord_pluck(f, amp=0.05):
    n = int(0.22 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * env(n, 0.004, 14) * amp

def box(f, dur=0.9, amp=0.04):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 8)
    return s * env(n, 0.002, 4.5) * amp

def brush(amp=0.03):
    n = int(0.12 * SR)
    return rng.normal(0, 1, n) * env(n, 0.002, 30) * amp

minor = ([57, 60, 64], [62, 65, 69], [52, 56, 59], [57, 60, 64]); minor_r = [45, 38, 40, 45]
major = ([60, 64, 67], [65, 69, 72], [67, 71, 74], [60, 64, 67]); major_r = [48, 41, 43, 48]
mel_min = [69, 72, 71, 69, 68, 69, 71, 64]
mel_maj = [72, 76, 79, 76, 77, 76, 74, 72]

t0 = 0.0; b = 0
while t0 < DUR:
    fix = t0 >= FIX_AT - 0.01
    ch = (major if fix else minor)[b % 4]; root = (major_r if fix else minor_r)[b % 4]
    mel = mel_maj if fix else mel_min
    for st in range(4):
        at = t0 + st * beat
        if st % 2 == 0:
            add(tuba(hz(root if st == 0 else root + 7), 0.35), at, -0.1)
        else:
            for j, m in enumerate(ch):
                add(chord_pluck(hz(m)), at + j * 0.008, 0.2)
            add(brush(), at, 0.3)
    for e in range(8):
        if not fix and e % 2 == 1: continue
        add(reed(hz(mel[(e + 2 * b) % 8]), 0.24 if fix else 0.42, 0.045, 0.0 if fix else 0.01), t0 + e * beat / 2, -0.25)
    if fix and b % 2 == 0:
        for e in (0, 3, 6):
            add(box(hz(mel[e] + 12)), t0 + e * beat / 2, 0.45)
    t0 += bar; b += 1

# a little curtain-rise "ta-da" at the fix, and a bow at the end
for j, m in enumerate((72, 76, 79, 84)):
    add(box(hz(m), 1.2, 0.06), FIX_AT + 0.05 + j * 0.07, 0.2)
for j, m in enumerate((60, 64, 67, 72)):
    add(reed(hz(m), 0.9, 0.035), DUR - 2.4 + j * 0.06, 0.0)

mix = np.stack([L, R], 1)
e = np.ones(N); fi = int(0.3 * SR); fo = int(1.2 * SR)
e[:fi] = np.linspace(0, 1, fi); e[-fo:] = np.linspace(1, 0, fo)
mix *= e[:, None]
mix = np.tanh(mix * 1.3)
mix *= 0.30 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
