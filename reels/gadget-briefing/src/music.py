#!/usr/bin/env python3
"""Original 60s-style spy surf bed made in code: twangy plucked guitar riff in E minor (Karplus-Strong),
walking bass, kick/snare/ride, a low organ pad, plus gadget-lab sound effects: a whir on each scene change,
typewriter ticks when each file label appears, tap clicks, a phone ring, map ping and a success chime.
Quiet enough to talk over. Usage: music.py DUR out.wav"""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 23.8
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)
BPM = 138; beat = 60 / BPM
SCENE = 3.4

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i+len(sig)] += sig * (1 - pan) * 0.7; R[i:i+len(sig)] += sig * (1 + pan) * 0.7

def pluck(f, dur, amp=0.12, damp=0.996):
    n = int(dur * SR); p = max(2, int(SR / f))
    buf = rng.uniform(-1, 1, p); out = np.zeros(n)
    for i in range(n):
        out[i] = buf[i % p]
        buf[i % p] = damp * 0.5 * (buf[i % p] + buf[(i + 1) % p])
    out = np.tanh(out * 2.2) * 0.6  # a little twang/drive
    t = np.arange(n) / SR
    trem = 1 + 0.25 * np.sin(2 * np.pi * 6 * t)
    fade = np.ones(n); fade[-int(0.03*SR):] = np.linspace(1, 0, int(0.03*SR))
    return out * amp * trem * fade

def bass(f, dur, amp=0.2):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*2*f*t)
    return s * np.exp(-t*4) * np.minimum(1, t/0.008) * amp

def noise(dur, decay, amp, hp=4):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(hp)/hp, 'same')
    return no * np.exp(-t*decay) * amp

def kick(amp=0.35):
    n = int(0.25 * SR); t = np.arange(n) / SR
    f = 110 * np.exp(-t*18) + 45
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*12) * amp

def organ(m, dur, amp=0.022):
    n = int(dur * SR); t = np.arange(n) / SR
    f = hz(m)
    s = sum(np.sin(2*np.pi*f*h*t) / h for h in (1, 2, 3, 4))
    env = np.minimum(1, t/0.2) * np.minimum(1, (dur - t)/0.2)
    return s * env * amp

def bell(f, dur, amp=0.12):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.sin(2*np.pi*f*t) + 0.4*np.sin(2*np.pi*2.01*f*t)*np.exp(-t*4)
    return s * np.exp(-t*3) * np.minimum(1, t/0.004) * amp

def sweep(f0, f1, dur, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur)
    s = np.sin(2*np.pi*np.cumsum(f)/SR) + 0.3*np.sign(np.sin(2*np.pi*np.cumsum(f*2)/SR))*0.3
    return s * np.sin(np.pi * t / dur) * amp

# --- music ---
bar = 4 * beat
nb = int(DUR / bar) + 1
riff = [(0, 40), (0.5, 43), (1, 45), (1.5, 46), (2, 45), (2.5, 43), (3, 40), (3.5, 38)]   # E G A Bb A G E D
riff2 = [(0, 40), (0.5, 40), (1, 43), (1.5, 40), (2, 47), (2.5, 46), (3, 45), (3.5, 43)]
pads = [52, 52, 48, 50]  # E, E, C, D (organ roots, minor feel)
for b in range(nb):
    t0 = b * bar
    if t0 > DUR: break
    rf = riff if b % 2 == 0 else riff2
    for pos, m in rf:
        add(pluck(hz(m + 12), beat * 0.6, 0.09), t0 + pos * beat, pan=0.25)
    add(organ(pads[b % 4], bar, 0.02), t0, pan=-0.2)
    add(organ(pads[b % 4] + 3, bar, 0.014), t0, pan=-0.2)
    add(organ(pads[b % 4] + 7, bar, 0.014), t0, pan=-0.2)
    root = pads[b % 4] - 24
    for k, step in enumerate((0, 7, 12, 10)):
        add(bass(hz(root + step), beat * 0.9), t0 + k * beat)
    for k in range(4):
        add(kick(0.3 if k % 2 == 0 else 0.0), t0 + k * beat)
        if k % 2 == 1: add(noise(0.18, 22, 0.09, 3), t0 + k * beat, pan=0.1)
        for e in range(2):
            add(noise(0.05, 70, 0.025, 2), t0 + k * beat + e * beat / 2, pan=0.4)

# --- sound effects ---
for i in range(1, 7):
    add(sweep(300, 1400, 0.3, 0.04), i * SCENE - 0.15, pan=-0.3)
for i in range(6):  # typewriter ticks as each file label lands
    for k in range(5):
        add(noise(0.03, 120, 0.06, 2), i * SCENE + 0.08 + k * 0.06, pan=0.3)
# taps
for at in (2 * SCENE + 1.0, 3 * SCENE + 0.95):
    add(noise(0.04, 90, 0.12, 2), at); add(bell(1800, 0.15, 0.04), at)
# phone ring (two short rings)
ring_at = 2 * SCENE + 1.75
for r in range(2):
    n = int(0.5 * SR); t = np.arange(n) / SR
    s = (np.sin(2*np.pi*440*t) + np.sin(2*np.pi*480*t)) * (0.5 + 0.5*np.sign(np.sin(2*np.pi*20*t))) * 0.03
    s *= np.minimum(1, t/0.01) * np.minimum(1, (0.5 - t)/0.02)
    add(s, ring_at + r * 0.7)
# map ping when the pin drops
add(bell(1320, 0.6, 0.08), 3 * SCENE + 2.45); add(bell(1760, 0.6, 0.05), 3 * SCENE + 2.55)
# success chime on mission complete
for k, m in enumerate((76, 79, 83, 88)):
    add(bell(hz(m), 1.0, 0.07), 5 * SCENE + 0.6 + k * 0.12)
# CTA sting
for m in (64, 71, 76):
    add(pluck(hz(m), 1.2, 0.08, 0.998), 6 * SCENE + 0.85)

# master
mx = max(np.abs(L).max(), np.abs(R).max())
L /= mx; R /= mx; L *= 0.8; R *= 0.8
fo = int(1.2 * SR); L[-fo:] *= np.linspace(1, 0, fo); R[-fo:] *= np.linspace(1, 0, fo)
fi = int(0.05 * SR); L[:fi] *= np.linspace(0, 1, fi); R[:fi] *= np.linspace(0, 1, fi)
st = np.stack([L, R], 1)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print('wrote', OUT)
