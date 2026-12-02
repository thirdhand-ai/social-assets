#!/usr/bin/env python3
"""Playful horror-trailer bed made in code: low drone, heartbeat, music-box tune, a big
hit at the "Not secure" moment, then a warm major lift for the fix. Quiet enough to talk over."""
import numpy as np, wave, sys

SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 23.6
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR)
L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(3)
FIX = 16.6   # scene 6 starts: switch to major

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def tt(n): return np.arange(n) / SR

def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N: return
    sig = sig[:N - i] * gain
    L[i:i + len(sig)] += sig * (1 - pan) / 1.4
    R[i:i + len(sig)] += sig * (1 + pan) / 1.4

def musicbox(f, dur=1.4, amp=0.09):
    n = int(dur * SR); t = tt(n)
    s = np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*f*4.02*t)*np.exp(-t*9) + 0.2*np.sin(2*np.pi*f*2*t)
    return s * np.exp(-t * 3.2) * np.minimum(1, t / 0.002) * amp

def heartbeat(amp=0.45):
    n = int(0.5 * SR); t = tt(n)
    one = lambda d: np.sin(2*np.pi*np.cumsum(48 + 40*np.exp(-(t-d).clip(0)*25))/SR) * np.exp(-(t-d).clip(0)*14) * (t >= d)
    return (one(0) + 0.7 * one(0.18)) * amp

def hit(amp=0.55):
    n = int(3.0 * SR); t = tt(n)
    s = sum(np.sin(2*np.pi*hz(m)*t + 0.6*np.sin(2*np.pi*hz(m)*0.5*t)) for m in (33, 45, 52, 57))
    no = rng.normal(0, 1, n) * np.exp(-t * 5) * 0.3
    return (s * 0.3 + no) * np.exp(-t * 1.2) * np.minimum(1, t / 0.01) * amp

def whoosh(dur=0.7, amp=0.12):
    n = int(dur * SR); t = tt(n)
    no = rng.normal(0, 1, n); no = np.convolve(no, np.ones(30) / 30, 'same')
    return no * np.sin(np.pi * t / dur) ** 2 * amp * 4

def pad(ms, dur, amp=0.035):
    n = int(dur * SR); t = tt(n)
    s = sum(np.sin(2*np.pi*hz(m)*(1+d)*t) for m in ms for d in (-0.003, 0.003))
    env = np.minimum(1, t / 0.6) * np.minimum(1, (dur - t) / 0.6)
    return s * env * amp

# drone under the scary part
n = int(FIX * SR); t = tt(n)
drone = (np.sin(2*np.pi*hz(38)*t) + 0.5*np.sin(2*np.pi*hz(45)*1.003*t)) * (0.5 + 0.5*np.sin(2*np.pi*0.25*t)) * 0.05
drone *= np.minimum(1, t / 1.0) * np.minimum(1, (FIX - t) / 0.8)
add(drone, 0.0)

# heartbeat, speeding up toward the warning, then calmer until the fix
tb = 0.2
while tb < FIX - 0.4:
    add(heartbeat(), tb, 0.0, 0.8)
    tb += 0.95 if tb < 5 else (0.7 if tb < 6.6 else 1.0)

# creepy music-box waltz in A minor
minor = [69, 72, 76, 75, 76, 72, 69, 68, 69, 71, 72, 71, 69, 64]
beat = 0.42
tm = 0.3; i = 0
while tm < FIX - 0.5:
    if not (6.5 < tm < 7.6):   # leave room for the hit
        add(musicbox(hz(minor[i % len(minor)])), tm, 0.35)
        if i % 3 == 0: add(musicbox(hz(minor[i % len(minor)] - 24), 1.6, 0.06), tm, -0.3)
    tm += beat; i += 1

add(whoosh(), 6.0, 0.0)
add(hit(), 6.65, 0.0)
add(hit(0.25), 13.6, 0.0)      # small sting for "more scares"

# the cure: warm major music box + pad
major = [72, 76, 79, 84, 79, 76, 74, 77, 81, 79, 76, 72]
chords = [[60, 64, 67], [65, 69, 72], [67, 71, 74], [60, 64, 67]]
for c in range(4):
    add(pad(chords[c], 1.9), FIX + c * 1.75, 0.0)
tm = FIX + 0.1; i = 0
while tm < DUR - 0.4:
    add(musicbox(hz(major[i % len(major)]), 1.2, 0.08), tm, 0.3)
    if i % 2 == 0: add(musicbox(hz(major[i % len(major)] - 12), 1.2, 0.05), tm, -0.3)
    tm += 0.36; i += 1

mix = np.stack([L, R], 1)
env = np.ones(N); fi = int(0.2 * SR); fo = int(1.4 * SR)
env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
mix *= env[:, None]
mix = np.tanh(mix * 1.2)
mix *= 0.32 / (np.max(np.abs(mix)) + 1e-9)
pcm = (mix * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', DUR)
