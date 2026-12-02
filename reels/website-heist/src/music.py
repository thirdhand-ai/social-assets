#!/usr/bin/env python3
"""Cool heist-movie bed made in code: walking minor spy bass, muted guitar stabs, brushed hats,
finger snaps, a low organ pad, and a bright chime when the vault opens.
Writes a 44.1 kHz stereo wav. Quiet enough to talk over."""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.5
OPEN_AT = float(sys.argv[3]) if len(sys.argv) > 3 else 19.2
BPM = 116
beat = 60 / BPM
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11)

def hz(m): return 440 * 2 ** ((m - 69) / 12)

def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t * d)

def pluck_bass(f, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 6) + 0.2 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 10)
    return sig * env(n, 0.006, 4.0) * amp

def guitar(f, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.zeros(n)
    for h in range(1, 6):
        sig += np.sin(2 * np.pi * f * h * t) * (0.55 ** (h - 1))
    return np.tanh(sig * 1.4) * env(n, 0.003, 14) * amp

def organ(f, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    vib = 1 + 0.003 * np.sin(2 * np.pi * 5.5 * t)
    sig = sum(np.sin(2 * np.pi * f * k * vib * t) * w for k, w in ((1, 1), (2, 0.5), (3, 0.25), (4, 0.12)))
    a = np.minimum(1, t / 0.25) * np.minimum(1, (dur - t) / 0.3)
    return sig * a * amp

def hat(dur, amp):
    n = int(dur * SR)
    no = rng.normal(0, 1, n)
    no = no - np.convolve(no, np.ones(8) / 8, 'same')
    return no * env(n, 0.001, 45) * amp

def snap(amp):
    n = int(0.12 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n)
    no = no - np.convolve(no, np.ones(4) / 4, 'same')
    return (no * 0.8 + np.sin(2 * np.pi * 1800 * t) * 0.4) * env(n, 0.0008, 60) * amp

def chime(f, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t * 4) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 8)
    return sig * env(n, 0.002, 2.2) * amp

def add(sig, at, pan=0.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i]
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

# E minor spy riff over two bars, then a lift to A minor
riff = [40, None, 43, 45, 46, 45, 43, None]          # E G A Bb A G (eighths)
riff2 = [45, None, 48, 50, 51, 50, 48, None]          # same shape up a fourth
pads = [[52, 55, 59, 62], [52, 55, 59, 62], [57, 60, 64, 67], [52, 55, 59, 66]]
bar = 4 * beat
t = 0.0; b = 0
while t < DUR:
    shape = riff2 if b % 4 == 2 else riff
    for e, m in enumerate(shape):
        if m is not None:
            add(pluck_bass(hz(m), beat * 0.48, 0.30), t + e * beat / 2, -0.05)
    # muted guitar stabs on the off-beats of 2 and 4
    for off in (1.5, 3.5):
        for k, m in enumerate(pads[b % 4][:3]):
            add(guitar(hz(m + 12), 0.22, 0.045), t + off * beat + k * 0.008, 0.35)
    for e in range(8):
        add(hat(0.08, 0.05 if e % 2 else 0.032), t + e * beat / 2 + (0.03 if e % 2 else 0), 0.45)
    for q in (1, 3):
        add(snap(0.10), t + q * beat, -0.4)
    if b >= 1:
        for k, m in enumerate(pads[b % 4]):
            add(organ(hz(m - 12), bar * 0.98, 0.018), t, -0.2 + 0.13 * k)
    t += bar; b += 1

# the vault opens: rising major chime
for k, m in enumerate((76, 79, 83, 88)):
    add(chime(hz(m), 1.8, 0.09), OPEN_AT + k * 0.09, -0.3 + 0.2 * k)

mix = np.stack([L, R], 1)
e = np.ones(N); fi = int(0.5 * SR); fo = int(1.6 * SR)
e[:fi] = np.linspace(0, 1, fi); e[-fo:] = np.linspace(1, 0, fo)
mix *= e[:, None]
mix = np.tanh(mix * 1.3)
mix *= 0.30 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix * 32767).astype(np.int16)
with wave.open(sys.argv[2] if len(sys.argv) > 2 else 'music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
