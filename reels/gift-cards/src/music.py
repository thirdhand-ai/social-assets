#!/usr/bin/env python3
"""Cozy holiday groove made in code (glockenspiel melody, soft plucked chords, upright-style bass, sleigh bells,
brushed snare) plus scrapbook sound effects: page turns, pin taps, marker squeaks, typing, taps, dings and a CTA chime.
Usage: music.py DUR out.wav"""
import numpy as np, wave, sys, random
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 23.6
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(22); rr = random.Random(22)
BPM = 112; beat = 60 / BPM
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i+len(sig)] += sig * (1 - pan) * 0.7; R[i:i+len(sig)] += sig * (1 + pan) * 0.7
def glock(f, dur=1.0, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*2.76*f*t)*np.exp(-t*9) + 0.15*np.sin(2*np.pi*5.4*f*t)*np.exp(-t*14)) * np.exp(-t*3.2) * amp
def pluck(f, dur=0.6, amp=0.03):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.5*np.sin(2*np.pi*2*f*t)*np.exp(-t*10) + 0.2*np.sin(2*np.pi*3*f*t)*np.exp(-t*16)) * np.exp(-t*6) * np.minimum(1, t/0.003) * amp
def bass(f, dur, amp=0.14):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*2*f*t)) * np.exp(-t*4.5) * np.minimum(1, t/0.01) * amp
def noise_hit(dur, decay, amp, hp=4):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(hp)/hp, 'same')
    return no * np.exp(-t*decay) * amp
def jingle(amp=0.03):
    out = np.zeros(int(0.18 * SR))
    for _ in range(5):
        f = rr.uniform(5000, 9000); n = len(out); t = np.arange(n) / SR
        d = rr.uniform(0, 0.02)
        out += np.sin(2*np.pi*f*t) * np.exp(-np.maximum(t-d, 0)*40) * (t > d) * amp / 3
    return out + noise_hit(0.18, 30, amp * 0.6, 2)
def kick(amp=0.18):
    n = int(0.25 * SR); t = np.arange(n) / SR
    f = 100 * np.exp(-t*30) + 45
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*14) * amp
# I - vi - IV - V in F
chords = [(41, [65, 69, 72]), (38, [62, 65, 69]), (46, [65, 70, 74]), (48, [64, 67, 72])]
melody = [[77, None, 76, 77, 79, None, 77, None], [74, None, 72, 74, 76, None, 74, None],
          [74, 76, 77, None, 79, 81, 79, None], [77, None, 76, None, 72, None, None, None]]
bar = 4 * beat
for b in range(int(DUR / bar) + 1):
    root, notes = chords[b % 4]; t0 = b * bar
    for e in (0.5, 1.5, 2.5, 3.5):
        for k, m in enumerate(notes):
            add(pluck(hz(m), 0.5, 0.022), t0 + e*beat + k*0.008, pan=-0.3 + 0.2*k)
    add(bass(hz(root - 12), beat*1.2), t0); add(bass(hz(root - 5), beat*0.9), t0 + 2*beat)
    add(kick(), t0); add(kick(0.12), t0 + 2*beat)
    for e in range(8):
        add(jingle(0.035 if e % 2 else 0.02), t0 + e*beat/2, pan=0.4)
    for e in (1, 3): add(noise_hit(0.16, 26, 0.03, 2), t0 + e*beat, pan=-0.2)
    if b >= 1:
        for j, m in enumerate(melody[b % 4]):
            if m: add(glock(hz(m + 12), 1.0, 0.035), t0 + j*beat/2, pan=0.15)
def click(at, g=0.08): add(noise_hit(0.015, 300, g, 2), at)
def ding(at, m, g=0.08): add(glock(hz(m), 1.0, g), at)
def page_turn(at):
    n = int(0.45 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = np.convolve(no, np.ones(6)/6, 'same')
    env = np.sin(np.pi * t / 0.45) ** 2 * 0.09
    add(no * env, at, pan=-0.3)
def squeak(at, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 1800 + 300 * np.sin(2*np.pi*3*t)
    add(np.sin(2*np.pi*np.cumsum(f)/SR) * 0.012 * np.sin(np.pi*t/dur) + noise_hit(dur, 2, 0.02, 3)[:n], at)
def thud(at): add(kick(0.3), at); add(noise_hit(0.1, 40, 0.08, 2), at)
for s in (3.0, 6.4, 9.8, 13.2, 16.6, 20.0): page_turn(s - 0.05)
# scene 1: items land
for k, at in enumerate((0.1, 0.3, 0.5, 0.7)): click(at, 0.06)
# scene 2: checks and the marker circle
squeak(4.0, 0.2); squeak(4.3, 0.2); ding(4.7, 88, 0.05); squeak(5.0, 0.45)
# scene 3: oval on the screen, sign, tab closes
squeak(7.6, 0.5); click(7.2, 0.06); thud(9.15)
# scene 4: button pops, link glows, tap
ding(10.5, 84, 0.05); click(12.0, 0.14); ding(12.1, 91, 0.06)
# scene 5: amount tap, typing, pay tap, paid
click(14.05, 0.12)
for k in range(22): click(14.3 + k * 0.045, 0.04)
click(15.55, 0.14); ding(15.85, 84, 0.07); ding(15.97, 88, 0.07); ding(16.09, 91, 0.08)
# scene 6: email lands, sale notification
ding(17.0, 86, 0.06); ding(17.9, 93, 0.09); ding(18.02, 98, 0.07)
# scene 7: CTA chime
for k, m in enumerate((77, 81, 84, 89)): ding(21.0 + 0.12 * k, m, 0.08)
mx = max(np.abs(L).max(), np.abs(R).max()); L = L/mx*0.5; R = R/mx*0.5
fade = int(0.8*SR); L[-fade:] *= np.linspace(1, 0, fade); R[-fade:] *= np.linspace(1, 0, fade)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([L, R], 1)*32767).astype(np.int16).tobytes())
print('wrote', OUT)
