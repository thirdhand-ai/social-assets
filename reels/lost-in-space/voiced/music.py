#!/usr/bin/env python3
"""Music bed for the lost-in-space reel: soft pads, a twinkly pentatonic melody and
little radio-ping chimes, made in code. This is the script that made the audio in
thirdhandai-reel-lost-in-space.mp4.

python3 music.py [seconds] [out.wav]    defaults: 22.6 music.wav"""
import sys
import numpy as np, wave
sr=44100; D=float(sys.argv[1]) if len(sys.argv) > 1 else 27.86; n=int(sr*D); t=np.arange(n)/sr
def note(m): return 440*2**((m-69)/12)
out=np.zeros(n)
# slow pad chords, 4 bars over the reel
chords=[[57,60,64,69],[53,57,60,65],[55,59,62,67],[52,55,59,64],[57,60,64,69]]
seg=D/4.5
for i,ch in enumerate(chords):
    s=int(i*seg*sr); e=min(n,int((i+1)*seg*sr+sr*1.5))
    tt=np.arange(e-s)/sr; env=np.minimum(1,tt/1.2)*np.minimum(1,(len(tt)/sr-tt)/1.2)
    for m in ch:
        f=note(m-12)
        out[s:e]+=env*(np.sin(2*np.pi*f*tt)+0.5*np.sin(2*np.pi*f*1.003*tt)+0.2*np.sin(2*np.pi*2*f*tt))*0.05
# soft twinkle arpeggio
rng=np.random.default_rng(3)
pent=[81,84,86,88,91,93]
for k in range(int(D*2.2)):
    st=0.3+k/2.2; m=pent[rng.integers(len(pent))]
    s=int(st*sr); L=int(0.9*sr); e=min(n,s+L); tt=np.arange(e-s)/sr
    out[s:e]+=np.sin(2*np.pi*note(m)*tt)*np.exp(-tt*5)*0.035
# radar ping at each scene change
for st in [0.05, 4.62, 8.37, 12.3, 16.0, 18.67, 23.63]:
    s=int(st*sr); L=int(1.2*sr); e=min(n,s+L); tt=np.arange(e-s)/sr
    out[s:e]+=np.sin(2*np.pi*1318*tt)*np.exp(-tt*6)*0.08 + np.sin(2*np.pi*1975*tt)*np.exp(-tt*9)*0.03
# fade in/out, normalize
fade=np.minimum(1,t/0.4)*np.minimum(1,(D-t)/1.2)
out*=fade; out=out/np.max(np.abs(out))*0.45
# simple stereo delay for space
l=out.copy(); r=np.zeros(n); d=int(0.23*sr); r[d:]=out[:-d]*0.8; r+=out*0.6; l[d*2:]+=out[:-d*2]*0.3
st=np.stack([l,r],1); st=st/np.max(np.abs(st))*0.5
w=wave.open(sys.argv[2] if len(sys.argv) > 2 else 'music.wav','wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((st*32767).astype('<i2').tobytes()); w.close()
