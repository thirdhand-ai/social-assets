#!/usr/bin/env python3
"""Light kalimba-and-pad bed made in code, plus paper sounds: page swishes, folding crinkles,
crane wing flaps, stamp thumps, tap clicks and a paid chime. Usage: music.py DUR out.wav"""
import numpy as np, wave, sys
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 23.0
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11)
BPM = 96; beat = 60 / BPM
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i+len(sig)] += sig * (1 - pan) * 0.7; R[i:i+len(sig)] += sig * (1 + pan) * 0.7
def kalimba(f, dur=0.9, amp=0.06):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.25*np.sin(2*np.pi*5.4*f*t)*np.exp(-t*40) + 0.12*np.sin(2*np.pi*2*f*t)*np.exp(-t*8)
    return sig * np.exp(-t*4.5) * np.minimum(1, t/0.002) * amp
def pad(fs, dur, amp=0.02):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = sum(np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*f*1.003*t) for f in fs)
    env = np.minimum(1, t/0.6) * np.minimum(1, (dur - t)/0.6)
    return sig * env * amp
def bass(f, dur, amp=0.12):
    n = int(dur * SR); t = np.arange(n) / SR
    return np.sin(2*np.pi*f*t) * np.exp(-t*3) * np.minimum(1, t/0.01) * amp
def noise(dur, amp, decay=20, smooth=1):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n)
    if smooth > 1: no = np.convolve(no, np.ones(smooth)/smooth, 'same')
    return no * np.exp(-t*decay) * amp
def swish(at, dur=0.35, amp=0.05, pan=0.0):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(6)/6, 'same')
    env = np.sin(np.pi * t / dur) ** 2
    add(no * env * amp, at, pan)
def crinkle(at, dur=0.5, amp=0.05):
    for k in range(int(dur * 30)):
        add(noise(0.015, amp * rng.uniform(0.4, 1), 260), at + rng.uniform(0, dur), pan=rng.uniform(-0.4, 0.4))
def flap(at, n=3, amp=0.04):
    for k in range(n): swish(at + k * 0.14, 0.12, amp, 0.3)
def thump(at, amp=0.25):
    add(noise(0.12, amp, 35, 20), at); add(bass(hz(40), 0.25, 0.2), at)
def click(at): add(noise(0.02, 0.12, 300, 2), at)
def chime(at, root=84):
    for k, m in enumerate((root, root + 4, root + 7, root + 12)):
        add(kalimba(hz(m), 1.0, 0.07), at + k * 0.07, pan=-0.2 + 0.13 * k)
def boop(at, m=60): add(kalimba(hz(m), 0.5, 0.1), at)

# bed: C - Am - F - G, kalimba eighths in pentatonic, soft pad and bass
chords = [(48, [60, 64, 67]), (45, [57, 60, 64]), (41, [57, 60, 65]), (43, [55, 59, 62])]
mel = [72, 76, 79, 76, 74, 72, 69, 72]
bar = 4 * beat
for b in range(int(DUR / bar) + 1):
    root, notes = chords[b % 4]; t0 = b * bar
    add(pad([hz(m) for m in notes], bar + 0.4, 0.012), t0)
    add(bass(hz(root), beat * 1.8), t0); add(bass(hz(root + 7), beat * 1.6, 0.08), t0 + 2 * beat)
    for e in range(8):
        m = mel[(e + b * 3) % 8]
        if e in (3, 7) and b % 2: continue
        add(kalimba(hz(m), 0.8, 0.035), t0 + e * beat / 2, pan=-0.35 + 0.1 * e)
    for e in range(8):
        add(noise(0.05, 0.012 if e % 2 else 0.007, 80, 1), t0 + e * beat / 2, pan=0.4)

# cover
swish(0.05, 0.4); swish(0.3, 0.4, pan=0.2)
for n in range(4): add(noise(0.05, 0.05, 60, 4), 0.5 + n * 0.12 + 0.3)
swish(1.15, 0.35, 0.05); crinkle(1.5, 0.5); flap(2.0, 4); chime(2.1, 79)
# scene 2: invoices stack up
for n in range(9): add(noise(0.04, 0.05, 70, 5), 3.0 + 0.35 + n * 0.22 + 0.3, pan=0.3)
boop(5.4, 57); boop(5.55, 55)
# scene 3: calendar flips, stamp
swish(6.3 + 1.0, 0.3, 0.07); swish(6.3 + 1.9, 0.3, 0.07); thump(6.3 + 2.35)
# scene 4: stamps, typing
for n in range(4): thump(9.6 + 0.5 + n * 0.32, 0.18)
for n in range(10): click(9.6 + 1.3 + n * 0.13)
# scene 5: tap, paid, fold, fly
click(12.9 + 1.0); chime(12.9 + 1.4); add(kalimba(hz(88), 0.6, 0.06), 12.9 + 1.55)
crinkle(12.9 + 1.95, 0.5); flap(12.9 + 2.5, 5); boop(12.9 + 2.7, 72)
# scene 6: reminder, tap, paid, books
boop(16.2 + 0.45, 76); boop(16.2 + 0.9, 79); click(16.2 + 1.5); chime(16.2 + 1.9)
add(kalimba(hz(84), 0.5, 0.06), 16.2 + 2.1); boop(16.2 + 2.5, 72)
# CTA
for k, m in enumerate((72, 76, 79, 84, 88)): add(kalimba(hz(m), 1.2, 0.08), 19.5 + 0.1 + k * 0.12)
swish(19.5 + 0.55, 0.4)

mx = max(np.abs(L).max(), np.abs(R).max()); L = L/mx*0.5; R = R/mx*0.5
fade = int(0.9*SR); L[-fade:] *= np.linspace(1, 0, fade); R[-fade:] *= np.linspace(1, 0, fade)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([L, R], 1)*32767).astype(np.int16).tobytes())
print('wrote', OUT)
