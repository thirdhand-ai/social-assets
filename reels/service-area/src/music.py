#!/usr/bin/env python3
"""Cozy kitchen bed (plucked ukulele, upright bass, brushed snare, soft vibes) made in code, plus sound effects:
message pops on the cover, pen ticks for each town, a pin drop and a whoosh for the radius, little van beeps
for arrival times, card slides for the zones, phone taps for typing, and an oven-timer ding on the CTA.
Usage: music.py DUR out.wav"""
import numpy as np, wave, sys, random
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.0
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(3); rr = random.Random(3)
BPM = 104; beat = 60 / BPM
O=[0, 3.4, 6.8, 10.2, 13.6, 17, 20.6, 24]
S=[0.0, 2.95, 8.15, 12.61, 15.66, 20.13, 24.64, 28.73]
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
def pluck(f, dur=0.6, amp=0.08):
    n = int(dur * SR); p = int(SR / f)
    buf = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = 0.5 * (buf[i % p] + buf[(i + 1) % p]) * 0.994
    return out * amp
_pl = {}
def pl(m, dur=0.6, amp=0.08):
    k = (m, dur)
    if k not in _pl: _pl[k] = pluck(hz(m), dur, 1.0)
    return _pl[k] * amp
def bass(f, dur, amp=0.18):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.25*np.sin(2*np.pi*2*f*t)) * np.exp(-t*4) * np.minimum(1, t/0.01) * amp
def vib(f, dur=1.0, amp=0.04):
    n = int(dur * SR); t = np.arange(n) / SR
    return np.sin(2*np.pi*f*t) * (1 + 0.3*np.sin(2*np.pi*5*t)) * np.exp(-t*3) * np.minimum(1, t/0.004) * amp
def noise(dur, decay, amp, hp=4):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(hp)/hp, 'same')
    return no * np.exp(-t*decay) * amp
def sine(f0, f1, dur, amp):
    n = int(dur * SR); t = np.arange(n) / SR
    f = np.linspace(f0, f1, n); ph = 2*np.pi*np.cumsum(f)/SR
    return np.sin(ph) * np.minimum(1, t/0.005) * np.exp(-t*6) * amp
# F - Dm - Bb - C, swung eighths
chords = [(53, [65, 69, 72, 77]), (50, [62, 65, 69, 74]), (46, [62, 65, 70, 74]), (48, [64, 67, 72, 76])]
bar = 4 * beat
for b in range(int(DUR / bar) + 1):
    root, notes = chords[b % 4]; t0 = b * bar
    for e in range(8):
        sw = (e % 2) * beat * 0.16
        nt = notes[[0, 2, 1, 3, 2, 1, 3, 2][e]]
        add(pl(nt, 0.5, 0.07 if e % 2 else 0.09), t0 + e*beat/2 + sw, pan=-0.25)
    for e, off in ((0, 0), (2, 7), (4, 12), (6, 7)):
        add(bass(hz(root - 12 + off), beat*0.9), t0 + e*beat/2)
    for e in range(8):
        sw = (e % 2) * beat * 0.16
        add(noise(0.09, 35, 0.012, 2), t0 + e*beat/2 + sw, pan=0.35)
    add(noise(0.18, 18, 0.03, 2), t0 + beat, pan=0.1); add(noise(0.18, 18, 0.03, 2), t0 + 3*beat, pan=0.1)
    if b % 2 == 0: add(vib(hz(notes[-1] + 12), 1.4, 0.03), t0 + 2*beat, pan=0.3)
def popfx(at): add(sine(500, 900, 0.12, 0.12), at)
def tick(at):
    add(noise(0.05, 60, 0.06, 6), at, pan=0.2); add(noise(0.08, 50, 0.05, 6), at + 0.08, pan=0.2)
def ding(at, m=91, amp=0.12):
    add(vib(hz(m), 1.6, amp), at); add(vib(hz(m + 12), 1.2, amp * 0.4), at)
SC = S[:7]
for at in (0.9, 1.45, 2.0): popfx(at)                       # cover message pops
for k in range(6): tick(SC[1] + 0.55 + k * 0.28 + 0.2)       # town ticks
add(sine(1200, 300, 0.4, 0.12), SC[2] + 0.2); add(noise(0.1, 40, 0.1, 3), SC[2] + 0.6)   # pin drop
add(noise(0.9, 3, 0.03, 2), SC[2] + 0.7, pan=-0.3)            # radius whoosh
for k in range(5): popfx(SC[2] + 1.0 + k * 0.18)
for k in range(3): add(sine(880, 880, 0.08, 0.06), SC[3] + 0.4 + k*0.45); add(sine(880, 880, 0.08, 0.06), SC[3] + 0.52 + k*0.45)
for k in range(3): add(noise(0.25, 12, 0.03, 2), SC[4] + 0.3 + k * 0.45, pan=0.2)
for s0 in (0.3, 0.8):
    for c in range(17): add(noise(0.02, 200, 0.03, 8), SC[5] + s0 + c * 0.9 / 17, pan=-0.2 if s0 < 0.5 else 0.2)
popfx(SC[5] + 1.4); popfx(SC[5] + 1.9)
ding(SC[6] + 0.05)
for k, m in enumerate((77, 81, 84, 89)): add(pl(m, 0.8, 0.12), SC[6] + 0.9 + 0.2*k)
mx = max(np.abs(L).max(), np.abs(R).max()); L = L/mx*0.5; R = R/mx*0.5
fade = int(0.8*SR); L[-fade:] *= np.linspace(1, 0, fade); R[-fade:] *= np.linspace(1, 0, fade)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([L, R], 1)*32767).astype(np.int16).tobytes())
print('wrote', OUT)
