#!/usr/bin/env python3
"""Light airport-lounge bossa bed (Rhodes chords, bass, shaker, rim) made in code, plus terminal sound effects:
a three-note PA chime, split-flap clatter when the boards change, a soft jet whoosh and a success chime.
Writes 44.1 kHz stereo wav. Usage: music.py DUR out.wav"""
import numpy as np, wave, sys, random
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 23.6
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(4); rr = random.Random(4)
BPM = 104; beat = 60 / BPM

O=[0, 3.2, 6.6, 10, 13.4, 16.8, 20.2, 23.6]
S=[0.0, 4.35, 8.46, 14.64, 19.65, 21.88, 28.63, 33.14]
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

def rhodes(f, dur, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t + 0.6*np.sin(2*np.pi*f*t)*np.exp(-t*3)) + 0.2*np.sin(2*np.pi*2*f*t)*np.exp(-t*5)
    env = np.minimum(1, t/0.005) * np.exp(-t*1.6)
    env[-int(0.05*SR):] *= np.linspace(1, 0, int(0.05*SR))
    return sig * env * amp * (1 + 0.15*np.sin(2*np.pi*5*t))

def bass(f, dur, amp=0.2):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.25*np.sin(2*np.pi*2*f*t)
    return sig * np.exp(-t*3) * np.minimum(1, t/0.01) * amp

def noise_hit(dur, decay, amp, hp=6):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(hp)/hp, 'same')
    return no * np.exp(-t*decay) * amp

def bell(f, dur, amp=0.12):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.4*np.sin(2*np.pi*2.0*f*t)*np.exp(-t*4) + 0.15*np.sin(2*np.pi*3.01*f*t)*np.exp(-t*6)
    return sig * np.exp(-t*2.2) * np.minimum(1, t/0.004) * amp

# chord loop (bossa ii-V-I-vi in F): Gm7, C9, Fmaj7, Dm7
chords = [([55, 58, 62, 65], 43), ([52, 58, 62, 64], 48), ([53, 57, 60, 64], 41), ([53, 57, 60, 62], 50)]
bar = 4 * beat
nb = int(DUR / bar) + 1
for b in range(nb):
    notes, root = chords[b % 4]; t0 = b * bar
    # bossa comping rhythm (in eighths)
    for e in (0, 3, 6, 10, 13):
        for k, m in enumerate(notes):
            add(rhodes(hz(m), beat*0.9, 0.035), t0 + e*beat/2 + k*0.004, pan=-0.2 + 0.13*k)
    for e, m in ((0, root), (3, root + 7), (4, root), (7, root + 7)):
        add(bass(hz(m), beat*0.9), t0 + e*beat/2)
    for e in range(8):
        add(noise_hit(0.08, 60, 0.03 if e % 2 else 0.018, 3), t0 + e*beat/2, pan=0.4)
    for e in (2, 5, 9, 12, 14):
        add(noise_hit(0.05, 90, 0.05, 2), t0 + (e % 8)*beat/2 + (bar/2 if e >= 8 else 0), pan=-0.3)

def chime(at, gain=1.0):
    for k, m in enumerate((72, 76, 79)):
        add(bell(hz(m), 1.6, 0.11*gain), at + k*0.28, pan=0.0)

def clatter(at, dur, density=70, gain=1.0):
    n = int(dur * density)
    for _ in range(n):
        tt = at + rr.random() * dur
        add(noise_hit(0.018, 260, 0.07*gain, 2), tt, pan=rr.uniform(-0.6, 0.6))

SCENES = S[:7]
for s in SCENES:
    clatter(s + 0.05, 0.7, 40, 0.45 if s == 0 else 0.6)
clatter(0.5, 0.9, 30, 0.4)          # cover title board
clatter(WT(10.15), 1.9, 55, 1.0)        # big delay board
clatter(WT(14.9), 0.7, 60, 1.0)         # B2 flips to DEPARTED
chime(WT(11.65), 0.45)                   # PA announcement
# jet whoosh across the departed scene
n = int(3.0*SR); t = np.arange(n)/SR
wh = rng.normal(0, 1, n); wh = np.convolve(wh, np.ones(40)/40, 'same')
add(wh * np.sin(np.pi*t/3.0)**2 * 0.3, WT(13.6), pan=0.3)
# success: button press tick + rising two-note chime
add(noise_hit(0.03, 150, 0.07, 2), WT(18.35))
add(bell(hz(79), 1.2, 0.08), WT(18.55)); add(bell(hz(84), 1.4, 0.08), WT(18.7))
chime(WT(20.3), 0.4)

mx = max(np.abs(L).max(), np.abs(R).max())
L = L / mx * 0.5; R = R / mx * 0.5
fade = int(0.8 * SR); L[-fade:] *= np.linspace(1, 0, fade); R[-fade:] *= np.linspace(1, 0, fade)
data = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())
print('wrote', OUT)
