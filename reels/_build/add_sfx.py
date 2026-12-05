#!/usr/bin/env python3
"""Soft scene-change whooshes plus one closing chime. usage: add_sfx.py VIDEO TIMING.json OUT.mp4"""
import json, subprocess, sys
from pathlib import Path
video, timing, out = sys.argv[1:4]
if Path(out).resolve() == Path(video).resolve(): sys.exit("OUT must differ from VIDEO")
T = json.load(open(timing))
keys = sorted((k for k in T if k.isdigit()), key=int)
cuts = [T[k]["start"] - 0.12 for k in keys[1:]]
cues = [("whoosh", t - 0.18) for t in cuts if t - 0.18 >= 1.0]
cues.append(("chime", T[keys[-1]]["end"] + 0.05))
SRC = {
 "whoosh": "anoisesrc=color=pink:d=0.34:r=48000:a=0.5:seed=7,highpass=f=500,lowpass=f=3200,afade=t=in:d=0.2:curve=qsin,afade=t=out:st=0.2:d=0.14,volume=-10dB",
 "chime": "aevalsrc='0.25*sin(2*PI*784*t)*exp(-5*t)+0.2*sin(2*PI*1175*t)*exp(-6*t)':d=0.9:s=48000,afade=t=in:d=0.01,afade=t=out:st=0.7:d=0.2,volume=-12dB",
}
cmd = ["ffmpeg", "-y", "-v", "error", "-i", video]
fc, labels = [], []
for i, (kind, t) in enumerate(cues, 1):
    cmd += ["-f", "lavfi", "-i", SRC[kind]]
    ms = int(t * 1000)
    fc.append(f"[{i}:a]aformat=channel_layouts=stereo,adelay={ms}|{ms}[s{i}]"); labels.append(f"[s{i}]")
ch = subprocess.run(["ffprobe","-v","error","-select_streams","a:0","-show_entries","stream=channels","-of","csv=p=0",video],capture_output=True,text=True).stdout.strip()
up = "pan=stereo|c0=c0|c1=c0" if ch == "1" else "aformat=channel_layouts=stereo"
fc.append(f"[0:a]aresample=48000,{up}[base]")
fc.append(f"[base]{''.join(labels)}amix=inputs={len(cues)+1}:duration=first:normalize=0,alimiter=limit=0.84:level=false[a]")
cmd += ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "224k", "-ar", "48000", out]
subprocess.run(cmd, check=True)
