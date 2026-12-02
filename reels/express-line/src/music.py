#!/usr/bin/env python3
"""Upbeat transit synth-pop bed made in code (plucked arps, bass, kick, hats) plus subway sound effects:
a two-tone door chime on scene changes, a soft rail clack under the train, typing ticks, a message pop and a
success chime. Writes 44.1 kHz stereo wav. Usage: music.py DUR out.wav"""
import numpy as np, wave, sys, random
SR = 44100
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 24.5
OUT = sys.argv[2] if len(sys.argv) > 2 else 'music.wav'
N = int(DUR * SR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(11); rr = random.Random(11)
BPM = 116; beat = 60 / BPM

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N or i < 0: return
    sig = sig[:N - i] * gain
    L[i:i+len(sig)] += sig * (1 - pan) * 0.7; R[i:i+len(sig)] += sig * (1 + pan) * 0.7

def pluck(f, dur, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sign(np.sin(2*np.pi*f*t)) * 0.35 + np.sin(2*np.pi*f*t)
    sig = np.convolve(sig, np.ones(6)/6, 'same')
    return sig * np.exp(-t*9) * np.minimum(1, t/0.003) * amp

def pad(fs, dur, amp=0.02):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = sum(np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*f*1.005*t) for f in fs)
    env = np.minimum(1, t/0.3) * np.minimum(1, (dur - t)/0.3)
    return sig * env * amp

def bass(f, dur, amp=0.18):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.3*np.sin(2*np.pi*2*f*t)
    return sig * np.exp(-t*4) * np.minimum(1, t/0.01) * amp

def kick(amp=0.35):
    n = int(0.25 * SR); t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t*30)
    return np.sin(2*np.pi*np.cumsum(f)/SR) * np.exp(-t*12) * amp

def noise_hit(dur, decay, amp, hp=6):
    n = int(dur * SR); t = np.arange(n) / SR
    no = rng.normal(0, 1, n); no = no - np.convolve(no, np.ones(hp)/hp, 'same')
    return no * np.exp(-t*decay) * amp

def bell(f, dur, amp=0.12):
    n = int(dur * SR); t = np.arange(n) / SR
    sig = np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*2.0*f*t)*np.exp(-t*4) + 0.12*np.sin(2*np.pi*3.01*f*t)*np.exp(-t*6)
    return sig * np.exp(-t*2.0) * np.minimum(1, t/0.004) * amp

# I - V - vi - IV in C
chords = [([60, 64, 67], 36), ([59, 62, 67], 43), ([57, 60, 64], 45), ([57, 60, 65], 41)]
bar = 4 * beat
for b in range(int(DUR / bar) + 1):
    notes, root = chords[b % 4]; t0 = b * bar
    add(pad([hz(m) for m in notes], bar, 0.012), t0)
    arp = notes + [notes[1] + 12, notes[2]]
    for e in range(8):
        add(pluck(hz(arp[e % 5] + 12), beat * 0.45, 0.035), t0 + e * beat / 2, pan=0.3 if e % 2 else -0.3)
    for e, m in ((0, root), (3, root), (4, root + 7), (6, root + 12)):
        add(bass(hz(m), beat * 0.6), t0 + e * beat / 2)
    for q in range(4):
        add(kick(0.3), t0 + q * beat)
        add(noise_hit(0.06, 70, 0.025, 2), t0 + q * beat + beat / 2, pan=0.35)
    for q in (1, 3):
        add(noise_hit(0.14, 28, 0.06, 4), t0 + q * beat, pan=-0.1)

def door_chime(at, gain=1.0):
    add(bell(hz(76), 0.9, 0.13 * gain), at); add(bell(hz(72), 1.4, 0.13 * gain), at + 0.32)

# rail clack: a pair of soft knocks every car length (train speed 260 px/s, car period 456 px)
period = 456 / 260
k = 0.0
while k < DUR:
    add(noise_hit(0.04, 120, 0.05, 12), k + 0.3, pan=-0.2); add(noise_hit(0.04, 120, 0.045, 12), k + 0.42, pan=0.2)
    k += period
SCENES = [s * 3.5 for s in range(7)]
door_chime(0.05, 1.0)
for s in SCENES[1:]:
    door_chime(s + 0.02, 0.75)
# typing in the form (scene 4)
for f in range(3):
    st = 10.5 + 0.7 + f * 0.75
    for j in range(9):
        add(noise_hit(0.015, 300, 0.05, 2), st + j * 0.06 + rr.uniform(0, 0.015), pan=0.1)
# message pop (scene 5) and success chime (arrived)
add(bell(hz(84), 0.5, 0.1), 14.0 + 1.0); add(bell(hz(88), 0.6, 0.09), 14.0 + 1.08)
add(bell(hz(79), 1.0, 0.1), 14.0 + 1.9); add(bell(hz(84), 1.2, 0.1), 14.0 + 2.05)
add(bell(hz(79), 1.0, 0.1), 17.5 + 1.8); add(bell(hz(84), 1.2, 0.1), 17.5 + 1.95); add(bell(hz(88), 1.4, 0.09), 17.5 + 2.1)

mx = max(np.abs(L).max(), np.abs(R).max())
L = L / mx * 0.5; R = R / mx * 0.5
fade = int(0.8 * SR); L[-fade:] *= np.linspace(1, 0, fade); R[-fade:] *= np.linspace(1, 0, fade)
data = (np.stack([L, R], 1) * 32767).astype(np.int16)
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(data.tobytes())
print('wrote', OUT)
