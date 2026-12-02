#!/usr/bin/env python3
"""Calm drafting-room groove (electric piano chords, soft bass, light kick and shaker) made in code, plus
blueprint sound effects: pencil scribbles when lines draw, typing in the search, taps, a page swoosh,
plinks for numbered notes and timeline steps, a notification ding, a rubber-stamp thud and a CTA chime.
Usage: music.py DUR out.wav"""
import numpy as np, wave, sys, random
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.0
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11); rr = random.Random(11)
BPM = 100; beat = 60 / BPM
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i+len(sig)] += sig * (1 - pan) * 0.7; R[i:i+len(sig)] += sig * (1 + pan) * 0.7
def epiano(f, dur=1.2, amp=0.04):
    n = int(dur * SR); t = np.arange(n) / SR
    mod = np.sin(2*np.pi*f*t) * 1.2 * np.exp(-t*4)
    sig = np.sin(2*np.pi*f*t + mod) + 0.2*np.sin(2*np.pi*2*f*t)*np.exp(-t*6)
    return sig * np.exp(-t*2.2) * np.minimum(1, t/0.004) * amp
def bass(f, dur, amp=0.13):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.25*np.sin(2*np.pi*2*f*t)) * np.exp(-t*3.5) * np.minimum(1, t/0.008) * amp
def kick(amp=0.22):
    n = int(0.25 * SR); t = np.arange(n) / SR
    f = 110 * np.exp(-t*30) + 45
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*14) * amp
def noise_hit(dur, decay, amp, hp=4):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(hp)/hp, 'same')
    return no * np.exp(-t*decay) * amp
def bell(f, dur=0.8, amp=0.1):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.4*np.sin(2*np.pi*2.76*f*t)*np.exp(-t*8)) * np.exp(-t*4) * amp
chords = [(48, [64, 67, 71, 74]), (45, [60, 64, 67, 72]), (41, [60, 64, 69, 72]), (43, [62, 67, 71, 74])]
bar = 4 * beat
for b in range(int(DUR / bar) + 1):
    root, notes = chords[b % 4]; t0 = b * bar
    for e, off in enumerate((0, 1.5, 2.5)):
        for k, m in enumerate(notes):
            add(epiano(hz(m), 1.4, 0.026), t0 + off*beat + k*0.012, pan=-0.25 + 0.15*k)
    add(bass(hz(root), beat*1.6), t0); add(bass(hz(root + 7), beat*0.9), t0 + 2.5*beat)
    for e in (0, 2.5): add(kick(), t0 + e*beat)
    for e in range(8):
        add(noise_hit(0.05, 80, 0.018 if e % 2 else 0.01), t0 + e*beat/2, pan=0.35)
    add(noise_hit(0.14, 28, 0.035, 2), t0 + beat, pan=-0.2); add(noise_hit(0.14, 28, 0.035, 2), t0 + 3*beat, pan=-0.2)
def scribble(at, dur):
    for _ in range(int(dur * 30)):
        add(noise_hit(0.03, 120, 0.05, 6), at + rr.random()*dur, pan=rr.uniform(-0.3, 0.3))
def click(at, g=0.08): add(noise_hit(0.015, 300, g, 2), at)
def plink(at, m): add(bell(hz(m), 0.6, 0.08), at)
def swoosh(at):
    n = int(0.35 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); env = np.sin(np.pi * t / 0.35) * 0.05
    add(no * env, at, pan=0.2)
# scene 1: lines draw, cloud pops
scribble(0.1, 1.0); scribble(0.5, 0.6); add(bell(hz(79), 0.5, 0.06), 1.25)
# scene 2: typing in the paragraph, cloud, 11 jobs, three red X marks
for k in range(14): click(3.4 + k * 0.09, 0.04)
add(bell(hz(79), 0.5, 0.06), 4.8); plink(5.0, 84)
for k in range(3): add(bell(hz(55), 0.4, 0.06), 5.3 + k * 0.3)
# scene 3: typing the search, tap, page swoosh, back tap
for k in range(14): click(6.75 + k * 0.055, 0.06)
click(7.9, 0.12); swoosh(8.15); click(9.15, 0.12); swoosh(9.25)
# scene 4: lines drawn for the site plan, boxes appear
scribble(10.1, 1.8)
for k in range(4): plink(11.25 + k * 0.12, 76 + [0, 4, 7, 12][k])
scribble(11.9, 0.5)
# scene 5: numbered notes
for k in range(3): plink(13.7 + k * 0.7, 79 + 2 * k)
# scene 6: timeline steps, button tap, notification, stamp
for k in range(4): plink(17.0 + k * 0.28, 72 + [0, 4, 7, 12][k])
click(18.35, 0.14)
add(bell(hz(88), 0.6, 0.09), 18.7); add(bell(hz(93), 0.8, 0.09), 18.82)
add(kick(0.35), 19.1); add(noise_hit(0.12, 40, 0.12, 2), 19.1)
# scene 7: CTA chime
for k, m in enumerate((72, 76, 79, 84)): add(bell(hz(m), 1.0, 0.08), 20.9 + 0.12 * k)
mx = max(np.abs(L).max(), np.abs(R).max()); L = L/mx*0.5; R = R/mx*0.5
fade = int(0.8*SR); L[-fade:] *= np.linspace(1, 0, fade); R[-fade:] *= np.linspace(1, 0, fade)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([L, R], 1)*32767).astype(np.int16).tobytes())
print('wrote', OUT)
