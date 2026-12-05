#!/usr/bin/env python3
"""Vintage-station bed made in code: a bouncy ragtime-style piano over a steam-train chug (brushed noise on a
shuffle), walking bass, a steam whistle at the start and at the CTA, and a little platform bell on each scene change.
Writes 44.1 kHz stereo wav. Usage: music.py DUR out.wav"""
import numpy as np, wave, sys
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.6
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11)
BPM = 128; beat = 60 / BPM; SW = 0.62  # swing ratio for eighths

O=[0, 3.3, 6.9, 10.5, 14.1, 17.7, 21.3, 24.6]
S=[0.0, 3.05, 8.61, 12.85, 16.36, 20.99, 24.31, 29.1]
def WT(t):
    for i in range(6,-1,-1):
        if t>=O[i]-1e-6: return S[i]+min(t-O[i], S[i+1]-S[i]-0.05)
    return t
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i+len(sig)] += sig * (1 - pan) * 0.7; R[i:i+len(sig)] += sig * (1 + pan) * 0.7

def piano(f, dur, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.45*np.sin(2*np.pi*2*f*t)*np.exp(-t*4) + 0.18*np.sin(2*np.pi*3*f*t)*np.exp(-t*6) + 0.06*np.sin(2*np.pi*4.01*f*t)*np.exp(-t*8)
    env = np.minimum(1, t/0.003) * np.exp(-t*3.2); env[-int(0.03*SR):] *= np.linspace(1, 0, int(0.03*SR))
    return sig * env * amp

def bass(f, dur, amp=0.16):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*2*f*t)) * np.exp(-t*4) * np.minimum(1, t/0.008) * amp

def chug(amp):
    n = int(0.16 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(6)/6, 'same')
    return no * np.exp(-t*28) * amp

def whistle(dur, amp=0.07):
    n = int(dur * SR); t = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(2*np.pi*5.5*t)
    sig = sum(np.sin(2*np.pi*f*vib*t) for f in (hz(76), hz(80), hz(83)))
    breath = rng.normal(0, 1, n); breath = np.convolve(breath, np.ones(30)/30, 'same') * 0.6
    env = np.minimum(1, t/0.08) * np.minimum(1, (dur - t)/0.25)
    return (sig + breath) * env * amp

def bell(amp=0.06):
    n = int(1.2 * SR); t = np.arange(n) / SR
    f = hz(93)
    return (np.sin(2*np.pi*f*t) + 0.5*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*6)) * np.exp(-t*4) * amp

# F  D7  G7  C7 (ragtime turnaround), then a brighter Bb F C7 F for the result + CTA
A = [([65, 69, 72], 41), ([66, 69, 72, 74], 38), ([65, 67, 71, 74], 43), ([64, 67, 70, 72], 36)]
B = [([65, 70, 74], 46), ([65, 69, 72], 41), ([64, 67, 70, 72], 36), ([65, 69, 72, 77], 41)]
bar = 4 * beat
LIFT = S[5]
melody = [72, 74, 76, 77, 79, 77, 76, 74, 72, 69, 70, 72, 74, 72, 70, 69]
nb = int(DUR / bar) + 1
for b in range(nb):
    t0 = b * bar
    prog = B if t0 >= LIFT - 0.05 else A
    notes, root = prog[b % 4]
    # oom-pah left hand: bass on 1 and 3, chord stabs on 2 and 4
    for e, m in ((0, root), (2, root + 7)):
        add(bass(hz(m), beat * 0.9), t0 + e * beat)
    for e in (1, 3):
        for k, m in enumerate(notes):
            add(piano(hz(m), beat * 0.8, 0.028), t0 + e * beat + k * 0.004, pan=-0.15 + 0.1 * k)
    # swung right-hand melody fragments
    for e in range(8):
        if (b + e) % 3 == 2: continue
        m = melody[(b * 8 + e) % len(melody)] + (2 if prog is B else 0)
        at = t0 + (e // 2) * beat + (SW * beat if e % 2 else 0)
        add(piano(hz(m + 12), beat * 0.5, 0.032), at, pan=0.25)
    # train chug: swung eighths, accent on the beat
    for e in range(8):
        at = t0 + (e // 2) * beat + (SW * beat if e % 2 else 0)
        add(chug(0.07 if e % 2 == 0 else 0.04), at, pan=-0.3 if e % 2 else 0.3)

add(whistle(1.3, 0.035), S[6] + 0.2, 0.0)
for s in S[1:6]:
    add(bell(0.05), s, 0.2)
for k, m in enumerate((77, 81, 84, 89)):
    add(piano(hz(m), 3.0, 0.05), S[6] + k * 0.05, pan=-0.2 + 0.13 * k)

mix = np.stack([L, R], 1)
fade = int(0.9 * SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix /= max(1e-9, np.abs(mix).max()) / 0.85
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', OUT, DUR)
