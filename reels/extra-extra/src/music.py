#!/usr/bin/env python3
"""Ragtime-style honky-tonk piano bed made in code, plus newspaper sound effects:
a printing-press chug under the cover, paper whooshes on the spinning editions, typewriter clacks and bells,
a rubber-stamp thump on "THEY DON'T MATCH" and a bright shop-bell at the fix.
Writes 44.1 kHz stereo wav. Usage: music.py DUR out.wav"""
import numpy as np, wave, sys, random
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 23.6
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11); rr = random.Random(11)
BPM = 112; beat = 60 / BPM

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i+len(sig)] += sig * (1 - pan) * 0.7; R[i:i+len(sig)] += sig * (1 + pan) * 0.7

def piano(f, dur, amp=0.05):
    """slightly detuned double string for an old upright feel"""
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.zeros(n)
    for det in (1.0, 1.004):
        ff = f * det
        sig += np.sin(2*np.pi*ff*t) + 0.45*np.sin(2*np.pi*2*ff*t)*np.exp(-t*3) + 0.2*np.sin(2*np.pi*3*ff*t)*np.exp(-t*6)
    env = np.minimum(1, t/0.003) * np.exp(-t*3.2)
    env[-int(0.03*SR):] *= np.linspace(1, 0, int(0.03*SR))
    return sig * env * amp

def noise_hit(dur, decay, amp, hp=4):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(hp)/hp, 'same')
    return no * np.exp(-t*decay) * amp

def bell(f, dur, amp=0.1):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.5*np.sin(2*np.pi*2.76*f*t)*np.exp(-t*5) + 0.25*np.sin(2*np.pi*5.4*f*t)*np.exp(-t*8)
    return sig * np.exp(-t*2.8) * np.minimum(1, t/0.002) * amp

# stride piano: bass note on 1 and 3, chord on 2 and 4, a simple melody on top
prog = [(48, [64, 67, 72]), (43, [62, 65, 71]), (45, [64, 69, 72]), (41, [65, 69, 72]),
        (48, [64, 67, 72]), (50, [65, 69, 74]), (43, [62, 65, 71]), (48, [64, 67, 72])]
mel = [76, 79, 81, 79, 76, 74, 72, 74, 76, 76, 74, 72, 74, 71, 67, 71]
bar = 4 * beat
nb = int(DUR / bar) + 1
for b in range(nb):
    root, chord = prog[b % len(prog)]; t0 = b * bar
    sad = 1.0
    for q in range(4):
        tq = t0 + q * beat
        if q % 2 == 0:
            add(piano(hz(root - (0 if q == 0 else -7 + 7)), beat*0.9, 0.06), tq, pan=-0.25)
        else:
            for k, m in enumerate(chord):
                add(piano(hz(m - 12), beat*0.5, 0.03), tq + k*0.003, pan=0.1)
    for e in range(4):
        m = mel[(b * 4 + e) % len(mel)]
        sw = 0.06 if e % 2 else 0.0
        add(piano(hz(m), beat*0.8, 0.032), t0 + e * beat + sw, pan=0.25)
    for e in range(8):
        add(noise_hit(0.05, 70, 0.014 if e % 2 else 0.009, 2), t0 + e*beat/2, pan=0.45)

def typewriter(at, n, gap=0.075, gain=1.0):
    for k in range(n):
        add(noise_hit(0.03, 180, 0.09*gain, 2), at + k*gap + rr.uniform(-0.01, 0.01), pan=rr.uniform(-0.3, 0.3))
    add(bell(hz(96), 0.8, 0.08*gain), at + n*gap + 0.05, pan=0.3)

def whoosh(at, dur=0.8, gain=1.0):
    n = int(dur*SR); t = np.arange(n)/SR
    wh = rng.normal(0, 1, n); wh = np.convolve(wh, np.ones(30)/30, 'same')
    add(wh * np.sin(np.pi*t/dur)**2 * 0.4 * gain, at, pan=0.0)

def thump(at, gain=1.0):
    n = int(0.35*SR); t = np.arange(n)/SR
    sig = np.sin(2*np.pi*(90 - 40*t)*t) * np.exp(-t*14) * 0.5 + noise_hit(0.35, 40, 0.12, 6)[:n]
    add(sig * gain, at)

# printing press chug under the cover
for k in range(10):
    add(noise_hit(0.12, 30, 0.05, 8), 0.05 + k * beat/2, pan=-0.2)
whoosh(0.1, 0.9, 1.0)          # cover edition spins in
typewriter(3.35, 10)           # checks the hours
typewriter(10.2, 6, 0.09, 0.8) # door sign
for k in range(2):
    add(noise_hit(0.08, 50, 0.08, 3), 14.35 + k*0.3)   # red pencil circles
thump(15.1, 1.0)               # THEY DON'T MATCH stamp
whoosh(16.95, 0.85, 1.0)       # special edition spins in
for k, m in enumerate((84, 88, 91)):
    add(bell(hz(m), 1.4, 0.09), 17.85 + k*0.18, pan=0.1)   # shop bell, door open
for k, m in enumerate((79, 84, 88, 91)):
    add(bell(hz(m), 1.6, 0.08), 21.1 + k*0.12, pan=-0.1)  # CTA sparkle

mix = np.stack([L, R], 1)
mix *= 0.85 / (np.abs(mix).max() + 1e-9)
fade = int(0.6*SR); mix[-fade:] *= np.linspace(1, 0, fade)[:, None]
pcm = (mix * 32767).astype('<i2')
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('wrote', OUT)
