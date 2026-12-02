#!/usr/bin/env python3
"""Arcade synthwave bed made in code: pulsing bass, gated pads, square-wave arpeggio, a coin-in blip,
score pings on every point event, a sad descending GAME OVER, level-start chimes and a high-score fanfare.
Usage: python3 music.py DUR out.wav. 44.1 kHz stereo, quiet enough to talk over."""
import numpy as np, wave, sys
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.5
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11)
BPM = 116; beat = 60 / BPM
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t * d)
def add(sig, at, pan=0.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i]
    L[i:i+len(sig)] += sig * (1 - pan) / 1.4; R[i:i+len(sig)] += sig * (1 + pan) / 1.4
def saw(f, dur, amp, d=5):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = sum(np.sin(2*np.pi*f*k*t) / k for k in range(1, 8))
    return sig * env(n, 0.004, d) * amp
def sq(f, dur, amp, d=10):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sign(np.sin(2*np.pi*f*t)); sig = np.convolve(sig, np.ones(5)/5, 'same')
    return sig * env(n, 0.002, d) * amp
def pad(fs, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = sum(np.sin(2*np.pi*f*t) + 0.5*np.sin(2*np.pi*f*1.005*t) for f in fs)
    e = np.minimum(1, t/0.3) * np.minimum(1, (dur - t)/0.3)
    return sig * e * amp
def kick(amp):
    n = int(0.25*SR); t = np.arange(n)/SR; f = 48 + 120*np.exp(-t*28)
    return np.sin(2*np.pi*np.cumsum(f)/SR) * env(n, 0.001, 12) * amp
def snare(amp):
    n = int(0.22*SR); no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(5)/5, 'same')
    return no * env(n, 0.001, 18) * amp
def hat(amp):
    n = int(0.05*SR); no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(8)/8, 'same')
    return no * env(n, 0.001, 70) * amp
def blip(f0, f1, dur, amp):
    n = int(dur*SR); t = np.arange(n)/SR; f = np.linspace(f0, f1, n)
    return np.sign(np.sin(2*np.pi*np.cumsum(f)/SR)) * env(n, 0.001, 8) * amp

prog = [(45, [57, 60, 64]), (41, [53, 57, 60]), (48, [55, 60, 64]), (43, [55, 59, 62])]  # Am F C G
t = 0.0; b = 0
while t < DUR:
    root, ch = prog[b % 4]
    add(pad([hz(m) for m in ch], 4*beat, 0.018), t)
    for e in range(8):
        add(saw(hz(root), beat*0.45, 0.07, 7), t + e*beat/2, -0.1)
        add(hat(0.04 if e % 2 else 0.025), t + e*beat/2, 0.4)
    for q in range(4):
        add(kick(0.36), t + q*beat)
        if q % 2: add(snare(0.12), t + q*beat, 0.1)
    if b >= 1:
        for e, k in enumerate([0, 1, 2, 1, 2, 0, 1, 2]):
            add(sq(hz(ch[k] + 12), beat*0.4, 0.035), t + e*beat/2, 0.25 - 0.1*k)
    t += 4*beat; b += 1

add(blip(900, 1800, 0.12, 0.08), 0.15); add(blip(1200, 2400, 0.12, 0.08), 0.3)   # coin in
for k, m in enumerate((72, 69, 65, 62, 57)):                                         # game over
    add(sq(hz(m), 0.32, 0.09, 4), 4.75 + k*0.2)
for at in (6.55, 10.05, 13.55, 17.05):                                               # level start
    for k, m in enumerate((72, 76, 79)): add(sq(hz(m), 0.2, 0.06, 9), at + k*0.07)
for at in (7.4, 8.0, 8.6, 9.2, 12.3, 14.4, 15.0, 15.6, 18.3, 19.6):                  # score pings
    add(blip(1500, 1500, 0.08, 0.06), at); add(blip(2000, 2000, 0.1, 0.06), at + 0.07)
add(blip(500, 1500, 0.25, 0.06), 11.65)                                              # envelope whoosh
for k, m in enumerate((72, 76, 79, 84, 79, 84)):                                     # high score fanfare
    add(sq(hz(m), 0.5 if k == 5 else 0.16, 0.08, 4 if k == 5 else 8), 21.1 + k*0.14)

mix = np.stack([L, R], 1)
e = np.ones(N); fi = int(0.2*SR); fo = int(1.6*SR)
e[:fi] = np.linspace(0, 1, fi); e[-fo:] = np.linspace(1, 0, fo)
mix *= e[:, None]; mix = np.tanh(mix*1.3); mix *= 0.30 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix*32767).astype(np.int16)
with wave.open(sys.argv[2] if len(sys.argv) > 2 else 'music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
