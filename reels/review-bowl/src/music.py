#!/usr/bin/env python3
"""Game-night bed made in code: marching drumline groove, brassy synth stabs, stadium organ riff at the comeback."""
import numpy as np, wave, sys

SR = 44100; DUR = 23.4; BPM = 118
beat = 60 / BPM
n = int(SR * DUR)
out = np.zeros(n)
rng = np.random.default_rng(9)

def note(m): return 440.0 * 2 ** ((m - 69) / 12)

def add(sig, start):
    i0 = int(start * SR)
    if i0 >= n: return
    L = min(len(sig), n - i0)
    out[i0:i0 + L] += sig[:L]

def kick(start, vel=0.5):
    t = np.arange(int(0.25 * SR)) / SR
    f = 110 * np.exp(-t * 18) + 45
    add(vel * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 10), start)

def snare(start, vel=0.22):
    t = np.arange(int(0.18 * SR)) / SR
    noise = rng.standard_normal(len(t))
    add(vel * (0.7 * noise + 0.5 * np.sin(2 * np.pi * 190 * t)) * np.exp(-t * 22), start)

def tom(start, f=140, vel=0.25):
    t = np.arange(int(0.2 * SR)) / SR
    add(vel * np.sin(2 * np.pi * f * t * (1 - 0.2 * t)) * np.exp(-t * 14), start)

def brass(m_list, start, length, vel=0.07):
    t = np.arange(int(length * SR)) / SR
    sig = np.zeros(len(t))
    for m in m_list:
        f = note(m)
        saw = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 9))
        sig += saw
    env = (1 - np.exp(-t * 40)) * np.exp(-t * 3.5)
    add(vel * sig * env, start)

def organ(m, start, length, vel=0.09):
    t = np.arange(int(length * SR)) / SR
    f = note(m)
    sig = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 2 * f * t) + 0.3 * np.sin(2 * np.pi * 3 * f * t)
    env = (1 - np.exp(-t * 80)) * np.clip((length - t) * 30, 0, 1)
    add(vel * sig * env, start)

# drumline groove (4/4): kick on 1 and 3, snare on 2 and 4, roll fills
b = 0.0; bar = 0
while b < DUR:
    for k in range(4):
        s = b + k * beat
        if k in (0, 2): kick(s)
        if k in (1, 3): snare(s)
        snare(s + beat / 2, 0.08)
    if bar % 4 == 3:
        for j in range(6):
            snare(b + 3 * beat + j * beat / 6, 0.12)
    b += 4 * beat; bar += 1

# brassy stabs: Bb - Eb - F progression, two hits per bar
prog = [[58, 62, 65], [63, 67, 70], [65, 69, 72], [63, 67, 70]]
b = 0.0; k = 0
while b < 16.0:
    ch = prog[k % 4]
    brass(ch, b, beat * 0.6)
    brass(ch, b + 2.5 * beat, beat * 0.5, 0.05)
    b += 4 * beat; k += 1

# comeback: stadium organ "charge" riff, then big brass hit at the CTA
riff = [(67, 0.5), (72, 0.5), (76, 0.5), (79, 1.0), (76, 0.5), (79, 1.5)]
s = 16.2
for m, d in riff:
    organ(m, s, d * beat * 0.95)
    s += d * beat
for j in range(3):
    tom(16.2 + j * beat / 3, 120 + j * 30)
brass([58, 65, 70, 74], 19.6, 2.4, 0.08)
kick(19.6, 0.6)

out = np.tanh(out * 1.3)
fade_in = np.clip(np.arange(n) / (0.3 * SR), 0, 1)
fade_out = np.clip((n - np.arange(n)) / (1.6 * SR), 0, 1)
out *= fade_in * fade_out
out = out / np.max(np.abs(out)) * 0.38
pcm = (out * 32767).astype(np.int16)
stereo = np.stack([pcm, pcm], axis=1)
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'music.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(stereo.tobytes())
