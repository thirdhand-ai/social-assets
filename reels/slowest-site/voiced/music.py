#!/usr/bin/env python3
"""Soft Wild West music bed made in code: plucked guitar, bass, clip-clop, whistle.
Minor (Andalusian) through the problem, major lift for the fix and end card."""
import numpy as np, wave, sys

SR = 44100
DUR = 24.05
BPM = 84
BEAT = 60 / BPM
N = int(SR * DUR)
out = np.zeros(N)

def hz(note):
    names = {'C': -9, 'C#': -8, 'D': -7, 'D#': -6, 'E': -5, 'F': -4, 'F#': -3, 'G': -2, 'G#': -1, 'A': 0, 'A#': 1, 'B': 2}
    n, o = note[:-1], int(note[-1])
    return 440 * 2 ** ((names[n] + 12 * (o - 4)) / 12)

def add(sig, t0, gain):
    i = int(t0 * SR)
    if i >= N: return
    j = min(N, i + len(sig))
    out[i:j] += sig[:j - i] * gain

def pluck(f, dur=1.4, bright=1.0):
    t = np.arange(int(SR * dur)) / SR
    s = np.zeros_like(t)
    for h in range(1, 9):
        s += (1 / h ** (1.3 / bright)) * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (2.2 + h * 1.4))
    att = np.minimum(1, t / 0.004)
    return s * att

def bass(f, dur=0.9):
    t = np.arange(int(SR * dur)) / SR
    return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 3.2) * np.minimum(1, t / 0.01)

def block(f, dur=0.09):
    t = np.arange(int(SR * dur)) / SR
    return np.sin(2 * np.pi * f * t) * np.exp(-t * 60)

rng = np.random.default_rng(5)
def shaker(dur=0.06):
    n = rng.standard_normal(int(SR * dur))
    n = np.diff(n, prepend=0)  # crude high-pass
    t = np.arange(len(n)) / SR
    return n * np.exp(-t * 70)

def whistle(f, dur):
    t = np.arange(int(SR * dur)) / SR
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / 0.4)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    env = np.minimum(1, t / 0.08) * np.minimum(1, (dur - t) / 0.25)
    return (np.sin(ph) + 0.08 * np.sin(2 * ph)) * env

MINOR = [('A2', ['A3', 'C4', 'E4', 'A4']), ('G2', ['G3', 'B3', 'D4', 'G4']), ('F2', ['F3', 'A3', 'C4', 'F4']), ('E2', ['E3', 'G#3', 'B3', 'E4'])]
MAJOR = [('A2', ['A3', 'C#4', 'E4', 'A4']), ('D2', ['D3', 'F#3', 'A3', 'D4']), ('E2', ['E3', 'G#3', 'B3', 'E4']), ('A2', ['A3', 'C#4', 'E4', 'A4'])]
FIX_T = 15.8

# chords: 2 beats each
t = 0.0; k = 0
while t < DUR - 0.5:
    prog = MINOR if t < FIX_T - 0.01 else MAJOR
    if t >= FIX_T and k < 100: k = 100  # restart major progression at the fix
    root, tones = prog[k % 4]
    add(bass(hz(root)), t, 0.35)
    add(bass(hz(root)), t + BEAT, 0.22)
    pat = [0, 2, 1, 3, 2, 1]
    for e in range(4):  # eighth-note arpeggio
        nt = tones[pat[e % len(pat)]]
        add(pluck(hz(nt), bright=1.0 if prog is MINOR else 1.3), t + e * BEAT / 2, 0.16)
    t += 2 * BEAT; k += 1

# clip-clop horse trot + shaker on eighths
tt = 0.0; e = 0
while tt < DUR - 0.4:
    add(block(820 if e % 2 == 0 else 640), tt, 0.10)
    add(shaker(), tt + BEAT / 4, 0.025)
    tt += BEAT / 2; e += 1

# sparse whistle melody (time, note, beats)
MEL = [(1.0, 'E5', 2), (2.45, 'A5', 3), (5.0, 'G5', 1), (5.72, 'F5', 1), (6.43, 'E5', 3),
       (9.3, 'C5', 2), (10.73, 'D5', 1), (11.45, 'E5', 3), (13.6, 'B4', 2), (15.0, 'E5', 1),
       (16.0, 'C#5', 1), (16.72, 'E5', 1), (17.43, 'A5', 3), (19.6, 'F#5', 2), (21.0, 'E5', 1), (21.4, 'A5', 2)]
for t0, n, b in MEL:
    add(whistle(hz(n), b * BEAT * 0.95), t0, 0.09)

# master: fade in/out, normalize soft
tv = np.arange(N) / SR
out *= np.minimum(1, tv / 0.6) * np.minimum(1, (DUR - tv) / 1.6)
out = np.tanh(out * 1.4)
out *= 0.32 / np.max(np.abs(out))
pcm = (np.stack([out, out], axis=1) * 32767).astype('<i2')
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
