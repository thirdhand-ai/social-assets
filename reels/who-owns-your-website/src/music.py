#!/usr/bin/env python3
"""Playful board-game bed (marimba, plucked bass, shaker) made in code, plus game sound effects:
dice rattles, pawn hop plinks, a 'wah-wah' on each bad square, a slide-down for Back to START,
check chimes on the safe square and a small win fanfare. Usage: music.py DUR out.wav"""
import numpy as np, wave, sys, random
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.0
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7); rr = random.Random(7)
BPM = 116; beat = 60 / BPM
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i+len(sig)] += sig * (1 - pan) * 0.7; R[i:i+len(sig)] += sig * (1 + pan) * 0.7
def marimba(f, dur=0.5, amp=0.06):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*4*f*t)*np.exp(-t*30) + 0.1*np.sin(2*np.pi*10*f*t)*np.exp(-t*60)
    return sig * np.exp(-t*7) * np.minimum(1, t/0.002) * amp
def bass(f, dur, amp=0.16):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*2*f*t)) * np.exp(-t*5) * np.minimum(1, t/0.005) * amp
def noise_hit(dur, decay, amp, hp=4):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(hp)/hp, 'same')
    return no * np.exp(-t*decay) * amp
def tone(f0, f1, dur, amp=0.1, wav='sq'):
    n = int(dur * SR); t = np.arange(n) / SR
    f = np.linspace(f0, f1, n); ph = 2*np.pi*np.cumsum(f)/SR
    sig = np.sign(np.sin(ph))*0.5 + np.sin(ph)*0.5 if wav == 'sq' else np.sin(ph)
    env = np.minimum(1, t/0.01) * np.minimum(1, (dur - t)/0.05)
    return sig * env * amp
# C - Am - F - G
chords = [(60, [60, 64, 67, 72]), (57, [57, 60, 64, 69]), (53, [57, 60, 65, 69]), (55, [55, 59, 62, 67])]
bar = 4 * beat
for b in range(int(DUR / bar) + 1):
    root, notes = chords[b % 4]; t0 = b * bar
    pat = [0, 2, 1, 3, 2, 1, 3, 2]
    for e in range(8):
        add(marimba(hz(notes[pat[e]] + 12), 0.4, 0.05), t0 + e*beat/2, pan=-0.3 + 0.08*e)
    for e in (0, 3, 4, 6):
        add(bass(hz(root - 24 + (7 if e == 6 else 0)), beat*0.8), t0 + e*beat/2)
    for e in range(8):
        add(noise_hit(0.06, 70, 0.025 if e % 2 else 0.014), t0 + e*beat/2, pan=0.4)
    add(noise_hit(0.12, 30, 0.05, 2), t0 + beat, pan=-0.2); add(noise_hit(0.12, 30, 0.05, 2), t0 + 3*beat, pan=-0.2)
def rattle(at, dur=0.6, gain=1.0):
    for _ in range(int(dur * 40)):
        add(noise_hit(0.02, 220, 0.09*gain, 2), at + rr.random()*dur, pan=rr.uniform(-0.4, 0.4))
    add(noise_hit(0.05, 90, 0.18*gain, 3), at + dur)
def plink(at, m=84): add(marimba(hz(m), 0.3, 0.12), at)
def wah(at):
    add(tone(hz(55), hz(54), 0.28, 0.05), at); add(tone(hz(53), hz(49), 0.5, 0.05), at + 0.32)
SC = [0.0, 3.2, 6.6, 10.0, 13.4, 16.8, 20.4]
ROLLS = [(0, 0), (0, 2), (2, 5), (5, 7), (7, 9), (0, 6), (6, 11)]
add(noise_hit(0.05, 90, 0.18, 3), 1.25); add(noise_hit(0.05, 90, 0.16, 3), 1.4)   # cover dice land
for i in range(1, 7):
    s = SC[i]; rattle(s, 0.6)
    a, b = ROLLS[i]
    for n in range(1, b - a + 1): plink(s + 0.7 + n*0.2, 79 + 2*n)
for i in (1, 2, 3, 4): wah(SC[i] + 1.3)
add(tone(hz(84), hz(48), 0.7, 0.05, 'sin'), SC[4] + 0.7 + 0.4 + 0.6)          # slide back to START
for k in range(4): add(marimba(hz(76 + [0, 4, 7, 12][k]), 0.6, 0.12), SC[5] + 0.5 + 0.45*k)
for k, m in enumerate((72, 76, 79, 84)): add(marimba(hz(m), 0.8, 0.12), SC[6] + 0.55 + 0.12*k)
mx = max(np.abs(L).max(), np.abs(R).max()); L = L/mx*0.5; R = R/mx*0.5
fade = int(0.8*SR); L[-fade:] *= np.linspace(1, 0, fade); R[-fade:] *= np.linspace(1, 0, fade)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([L, R], 1)*32767).astype(np.int16).tobytes())
print('wrote', OUT)
