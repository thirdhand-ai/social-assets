#!/usr/bin/env python3
"""Playful mystic groove made in code (harp arpeggios, warm pad, plucked bass, hand drum, shaker, finger cymbals)
plus fortune teller sound effects: shimmer, typing, card flips, unrolling scroll, plinks for each item, chimes.
Usage: music.py DUR out.wav"""
import numpy as np, wave, sys, random
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.8
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7); rr = random.Random(7)
BPM = 96; beat = 60 / BPM
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i+len(sig)] += sig * (1 - pan) * 0.7; R[i:i+len(sig)] += sig * (1 + pan) * 0.7
def harp(f, dur=1.4, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*2*f*t)*np.exp(-t*5) + 0.12*np.sin(2*np.pi*3*f*t)*np.exp(-t*9)
    return sig * np.exp(-t*2.6) * np.minimum(1, t/0.003) * amp
def pad(fs, dur, amp=0.012):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = sum(np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*f*1.003*t) for f in fs)
    env = np.minimum(1, t/0.6) * np.minimum(1, (dur - t)/0.6)
    return sig * env * amp
def pluck_bass(f, dur, amp=0.12):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*2*f*t)) * np.exp(-t*4) * np.minimum(1, t/0.006) * amp
def drum(f0=180, amp=0.12, dec=18):
    n = int(0.3 * SR); t = np.arange(n) / SR
    f = f0 * np.exp(-t*8) + f0 * 0.6
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*dec) * amp
def noise_hit(dur, decay, amp, hp=4):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(hp)/hp, 'same')
    return no * np.exp(-t*decay) * amp
def bell(f, dur=0.9, amp=0.08):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*f*t) + 0.45*np.sin(2*np.pi*2.76*f*t)*np.exp(-t*7) + 0.2*np.sin(2*np.pi*5.4*f*t)*np.exp(-t*12)) * np.exp(-t*3.5) * amp
def cymbal(amp=0.05):
    n = int(1.2 * SR); t = np.arange(n) / SR
    return (np.sin(2*np.pi*2350*t) + 0.7*np.sin(2*np.pi*3170*t) + 0.5*np.sin(2*np.pi*4410*t)) * np.exp(-t*3) * amp
chords = [(38, [62, 65, 69, 74]), (34, [62, 65, 70, 74]), (31, [62, 67, 70, 74]), (33, [61, 64, 69, 73])]
bar = 4 * beat
for b in range(int(DUR / bar) + 1):
    root, notes = chords[b % 4]; t0 = b * bar
    add(pad([hz(m) for m in notes[:3]], bar + 0.4), t0, gain=1.0)
    arp = notes + [notes[2] + 12, notes[1] + 12, notes[3], notes[2]]
    for e in range(8):
        add(harp(hz(arp[e]), 1.2, 0.045), t0 + e * beat / 2, pan=-0.35 + 0.1 * e)
    add(pluck_bass(hz(root + 12), beat * 1.5), t0); add(pluck_bass(hz(root + 19), beat), t0 + 2.5 * beat)
    for e, (f0, a) in enumerate(((150, 0.13), (230, 0.06), (230, 0.07), (150, 0.1))):
        add(drum(f0, a), t0 + [0, 1.5, 2, 3][e] * beat, pan=0.1)
    for e in range(8):
        add(noise_hit(0.06, 70, 0.016 if e % 2 else 0.009), t0 + e * beat / 2, pan=0.4)
def shimmer(at, base=74):
    for k, m in enumerate([base, base + 3, base + 7, base + 10, base + 12, base + 15]):
        add(bell(hz(m), 0.8, 0.05), at + k * 0.05, pan=-0.3 + 0.12 * k)
def click(at, g=0.05): add(noise_hit(0.015, 300, g, 2), at)
def plink(at, m): add(bell(hz(m), 0.6, 0.07), at)
def flip(at):
    n = int(0.18 * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); env = np.sin(np.pi * t / 0.18) * 0.06
    add(no * env, at, pan=rr.uniform(-0.3, 0.3)); click(at + 0.16, 0.06)
def swoosh(at, dur=0.6):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = np.convolve(no, np.ones(6)/6, 'same'); env = np.sin(np.pi * t / dur) * 0.08
    add(no * env, at)
def boop(at): add(bell(hz(50), 0.5, 0.07), at)
# scene 1
add(cymbal(0.05), 0.0); shimmer(0.05); plink(0.45, 81); plink(0.85, 86); plink(1.05, 88)
# scene 2: typing, dots, mystic chime
add(cymbal(0.04), 3.0)
for k in range(30): click(3.38 + k * 0.034, 0.035)
plink(4.5, 79); shimmer(4.65, 69)
# scene 3: three flips, mixed info, two flips, clear chime
add(cymbal(0.04), 6.6)
for k in range(3): flip(6.75 + k * 0.15)
boop(7.55); flip(8.15); flip(8.25)
for k, m in enumerate((74, 78, 81, 86)): add(bell(hz(m), 1.0, 0.07), 8.72 + 0.08 * k)
# scene 4: unroll, items
add(cymbal(0.04), 10.2); swoosh(10.3, 0.8)
for k in range(5): plink(11.1 + k * 0.2, 76 + [0, 3, 7, 10, 12][k])
# scene 5: panels, row checks, ribbon
add(cymbal(0.04), 13.8); swoosh(13.85, 0.4)
for k in range(5): plink(14.72 + k * 0.25, 79 + [0, 2, 4, 7, 9][k])
add(drum(160, 0.16), 16.0); shimmer(16.05, 76)
# scene 6: reviews pop with star twinkles, ball star, answer typing
add(cymbal(0.04), 17.4)
for n in range(3):
    plink(17.5 + n * 0.3, 74)
    for s in range(5): add(bell(hz(88 + s), 0.3, 0.025), 17.7 + n * 0.3 + s * 0.06)
shimmer(19.0, 81)
for k in range(32): click(18.95 + k * 0.034, 0.03)
# scene 7
add(cymbal(0.06), 21.0)
for k, m in enumerate((74, 78, 81, 86, 90)): add(bell(hz(m), 1.2, 0.07), 21.05 + 0.1 * k)
for k in range(4): plink(21.8 + k * 0.12, 81 + 2 * k)
add(drum(150, 0.16), 22.0)
mx = max(np.abs(L).max(), np.abs(R).max()); L = L/mx*0.5; R = R/mx*0.5
fade = int(1.0*SR); L[-fade:] *= np.linspace(1, 0, fade); R[-fade:] *= np.linspace(1, 0, fade)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([L, R], 1)*32767).astype(np.int16).tobytes())
print('wrote', OUT)
