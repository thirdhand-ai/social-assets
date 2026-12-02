#!/usr/bin/env python3
"""Courtroom-drama bed made in code: a light, playful pizzicato-and-piano suspense groove in D minor that lifts to
D major for the verdict and CTA, plus gavel knocks (synced to the video), paper/stamp thuds and a soft murmur swell.
Writes 44.1 kHz stereo wav. Usage: music.py DUR out.wav"""
import numpy as np, wave, sys, random
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.4
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7); rr = random.Random(7)
BPM = 112; beat = 60 / BPM

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i+len(sig)] += sig * (1 - pan) * 0.7; R[i:i+len(sig)] += sig * (1 + pan) * 0.7

def pizz(f, amp=0.09):
    n = int(0.5 * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.5*np.sin(2*np.pi*2*f*t)*np.exp(-t*9) + 0.2*np.sin(2*np.pi*3*f*t)*np.exp(-t*14)
    return sig * np.exp(-t*7) * np.minimum(1, t/0.003) * amp

def piano(f, dur, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*2*f*t)*np.exp(-t*3) + 0.12*np.sin(2*np.pi*3*f*t)*np.exp(-t*5)
    env = np.minimum(1, t/0.004) * np.exp(-t*2.2); env[-int(0.04*SR):] *= np.linspace(1, 0, int(0.04*SR))
    return sig * env * amp

def bass(f, dur, amp=0.18):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*2*f*t)) * np.exp(-t*3.5) * np.minimum(1, t/0.01) * amp

def thud(amp=0.5, f0=95):
    n = int(0.35 * SR); t = np.arange(n) / SR
    body = np.sin(2*np.pi*f0*t*(1 - 0.35*t)) * np.exp(-t*22)
    no = rng.normal(0, 1, n) * np.exp(-t*80) * 0.6
    return (body + no) * amp

def knock(at, gain=1.0):
    add(thud(0.55*gain, 110), at, 0.0); add(thud(0.25*gain, 210), at + 0.004, 0.1)

# progression: Dm  Bb  Gm  A7  (minor suspense), verdict section: D  G  A  D
minor = [([62, 65, 69], 38), ([62, 65, 70], 34), ([62, 67, 70], 31), ([61, 64, 67, 69], 33)]
major = [([62, 66, 69], 38), ([62, 67, 71], 31), ([61, 64, 69], 33), ([62, 66, 69], 38)]
bar = 4 * beat
LIFT = 17.4
nb = int(DUR / bar) + 1
for b in range(nb):
    t0 = b * bar
    prog = major if t0 >= LIFT - 0.05 else minor
    notes, root = prog[b % 4]
    # pizzicato walking eighths
    pat = [0, 2, 1, 2, 0, 2, 1, 2]
    for e in range(8):
        m = notes[pat[e] % len(notes)] + (12 if e in (3, 7) else 0)
        add(pizz(hz(m), 0.075), t0 + e * beat / 2, pan=0.25 if e % 2 else -0.25)
    for e, m in ((0, root), (2, root + 7), (4, root), (6, root + 5)):
        add(bass(hz(m), beat * 0.95), t0 + e * beat)
    for k, m in enumerate(notes):
        add(piano(hz(m + 12), bar * 0.95, 0.03), t0 + k * 0.01, pan=-0.1 + 0.1 * k)
    # soft brushed tick
    for e in range(8):
        n = int(0.05 * SR); tt = np.arange(n) / SR
        add(rng.normal(0, 1, n) * np.exp(-tt * 90) * (0.02 if e % 2 else 0.012), t0 + e * beat / 2, pan=0.4)

# gavel knocks (match build.py strike times: scene starts + hits)
for at in (0.55, 1.45, 2.35):
    knock(at)
for at in (17.4 + 2.25, 17.4 + 2.85):
    knock(at, 1.1)
# stamps
knock(0.55 + 0.02, 0.4)           # ON TRIAL stamp lands with first gavel
knock(10.3 + 0.9, 0.7)            # NOT IN SERVICE stamp
# paper swish on scene changes
for s in (3.3, 6.8, 10.3, 13.8, 17.4, 21.0):
    n = int(0.45 * SR); tt = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(4)/4, 'same')
    add(no * np.sin(np.pi * tt / 0.45) ** 2 * 0.05, s - 0.1, pan=rr.uniform(-0.4, 0.4))
# final bright chord
for k, m in enumerate((74, 78, 81, 86)):
    add(piano(hz(m), 3.0, 0.06), 21.0 + k * 0.05, pan=-0.2 + 0.13 * k)

mix = np.stack([L, R], 1)
fade = int(0.8 * SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
mix /= max(1e-9, np.abs(mix).max()) / 0.85
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', OUT, DUR)
