#!/usr/bin/env python3
"""Jaunty 1930s travel bed (stride piano oom-pah, walking bass, brushed snare, train chug) made in code, plus effects:
train whistle, paper flaps on poster changes, rubber-stamp thunks, check dings and a closing chime. Usage: music.py DUR out.wav"""
import numpy as np, wave, sys
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.2
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11)
BPM = 132; beat = 60 / BPM
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i+len(sig)] += sig * (1 - pan) * 0.7; R[i:i+len(sig)] += sig * (1 + pan) * 0.7
def piano(f, dur, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.5*np.sin(2*np.pi*2*f*t)*np.exp(-t*6) + 0.25*np.sin(2*np.pi*3*f*t)*np.exp(-t*9)
    env = np.minimum(1, t/0.003) * np.exp(-t*3.2)
    env[-int(0.03*SR):] *= np.linspace(1, 0, int(0.03*SR))
    return sig * env * amp
def noise_hit(dur, decay, amp, hp=6):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(hp)/hp, 'same')
    return no * np.exp(-t*decay) * amp
def bell(f, dur, amp=0.12):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.4*np.sin(2*np.pi*2.0*f*t)*np.exp(-t*4) + 0.15*np.sin(2*np.pi*3.01*f*t)*np.exp(-t*6)
    return sig * np.exp(-t*2.5) * np.minimum(1, t/0.004) * amp
# I - VI7 - II7 - V7 in C (ragtime turnaround), stride: bass on 1 and 3, chord on 2 and 4
prog = [(36, [60, 64, 67]), (33, [61, 64, 67, 69]), (38, [60, 62, 66, 69]), (31, [59, 62, 65, 67])]
melody = [76, 79, 81, 79, 76, 74, 72, 74, 76, 74, 72, 69, 71, 72, 74, 76]
bar = 4 * beat
for b in range(int(DUR / bar) + 1):
    root, ch = prog[b % 4]; t0 = b * bar
    for q in range(4):
        tt = t0 + q * beat
        if q % 2 == 0: add(piano(hz(root + (7 if q == 2 else 0)), beat*0.9, 0.09), tt, -0.2)
        else:
            for k, m in enumerate(ch): add(piano(hz(m), beat*0.7, 0.03), tt + k*0.003, 0.15)
        add(noise_hit(0.12, 30, 0.02, 3), tt + beat/2, 0.4)   # brushed snare
    for e in range(2):  # light melody, two notes per bar
        m = melody[(b*2 + e) % len(melody)]
        add(piano(hz(m), beat*1.6, 0.035), t0 + e*2*beat + beat*0.5, 0.0)
# train chug under everything (soft)
for k in range(int(DUR / (beat/2))):
    add(noise_hit(0.09, 45, 0.025 if k % 2 else 0.04, 8), k*beat/2, -0.4)
def whistle(at, dur=1.1, gain=1.0):
    n = int(dur*SR); t = np.arange(n)/SR
    env = np.minimum(1, t/0.08) * np.minimum(1, (dur - t)/0.25)
    sig = sum(np.sin(2*np.pi*f*t*(1+0.004*np.sin(2*np.pi*6*t))) for f in (587, 740, 880)) / 3
    sig += 0.15*rng.normal(0, 1, n)*0.3
    add(sig*env*0.13*gain, at, 0.2)
def flap(at):
    add(noise_hit(0.15, 28, 0.08, 4), at, 0.0)
def thunk(at):
    n = int(0.25*SR); t = np.arange(n)/SR
    add(np.sin(2*np.pi*90*t)*np.exp(-t*22)*0.35 + noise_hit(0.25, 40, 0.06, 3)[:n], at)
whistle(0.05, 1.2)
for s in [3.3, 6.9, 10.3, 13.7, 17.1, 20.9]: flap(s + 0.02)
thunk(3.3 + 1.3); thunk(3.3 + 2.1)
for j in range(5): add(bell(hz(84 + [0, 2, 4, 5, 7][j]), 0.8, 0.09), 17.1 + 0.45 + j*0.42, 0.1)
for k, m in enumerate((72, 76, 79, 84)): add(bell(hz(m), 1.5, 0.1), 21.0 + k*0.14)
whistle(22.6, 0.9, 0.7)
mx = max(np.abs(L).max(), np.abs(R).max()); L = L/mx*0.5; R = R/mx*0.5
fade = int(0.8*SR); L[-fade:] *= np.linspace(1, 0, fade); R[-fade:] *= np.linspace(1, 0, fade)
data = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())
print('wrote', OUT)
