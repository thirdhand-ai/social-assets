import argparse, difflib, json, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
BANNED=["maple"]; CLOSER="send me a dm!"
def run(*c): return subprocess.run(c, capture_output=True, text=True, errors="replace")
def detail(img, box):
    e=img.crop(box).convert("L").filter(ImageFilter.FIND_EDGES); w,h=e.size; e=e.crop((4,4,w-4,h-4)); return sum(e.histogram()[25:])/(e.width*e.height)
def peak_db(v,s,d):
    r=run("ffmpeg","-hide_banner","-ss",str(s),"-t",str(d),"-i",v,"-vn","-af","volumedetect","-f","null","-"); m=re.search(r"max_volume: (-?[\d.]+)",r.stderr); return float(m.group(1)) if m else None
def words(s): return re.findall(r"[a-z0-9']+", s.lower())
ap=argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("script"); ap.add_argument("--out",default="check_out"); a=ap.parse_args()
out=Path(a.out); out.mkdir(parents=True,exist_ok=True); res=[]; add=lambda s,n,t: res.append((s,n,t))
info=json.loads(run("ffprobe","-v","error","-show_streams","-show_format","-of","json",a.video).stdout)
v=next(s for s in info["streams"] if s["codec_type"]=="video"); dur=float(info["format"]["duration"]); n,d=map(int,v["avg_frame_rate"].split("/"))
add("PASS" if (v["width"],v["height"])==(1080,1920) else "FAIL","size",f'{v["width"]}x{v["height"]}')
add("PASS" if abs(n/d-30)<0.1 else "FAIL","frame rate",f"{n/d:.2f}")
add("PASS" if 10<=dur<=60 else "WARN","length",f"{dur:.1f}s")
summ=run("ffmpeg","-hide_banner","-i",a.video,"-vn","-af","ebur128=peak=true","-f","null","-").stderr.split("Summary:")[-1]
lufs=float(re.search(r"I:\s+(-?[\d.]+) LUFS",summ).group(1)); tp=float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS",summ).group(1))
add("PASS" if -17<=lufs<=-12.5 else "FAIL","loudness",f"{lufs}"); add("PASS" if tp<=-0.5 else "FAIL","true peak",f"{tp}")
first,whole=peak_db(a.video,0,0.4),peak_db(a.video,0,dur); add("FAIL" if first>whole-10 else "PASS","no burst before voice",f"{first} vs {whole}")
times=[0.0]+[t+0.5 for t in range(int(dur-0.5))]+[max(dur-0.2,0)]; frames=[]; empty=[]; seen=set()
for i,t in enumerate(times):
    p=out/f"f{i:03d}.png"; run("ffmpeg","-y","-v","error","-ss",f"{t:.3f}","-i",a.video,"-frames:v","1",str(p)); im=Image.open(p).convert("RGB"); frames.append((t,im))
    w,h=im.size; top,bot=detail(im,(0,0,w,h//2)),detail(im,(0,h//2,w,h))
    if bot<0.004 or (top>0.02 and bot<top*0.12): empty.append(round(t,1))
    if i%2==0:
        txt=run("tesseract",str(p),"-").stdout.lower(); seen|={b for b in BANNED if b in txt}
add("FAIL" if empty else "PASS","bottom half filled",str(empty)); add("FAIL" if seen else "PASS","banned on screen",",".join(seen) or "none")
script=Path(a.script).read_text().strip(); add("FAIL" if any(b in script.lower() for b in BANNED) else "PASS","banned in script","")
add("PASS" if script.splitlines()[-1].strip().lower().endswith(CLOSER) else "FAIL","closing line",script.splitlines()[-1])
try:
    from faster_whisper import WhisperModel
    wav=out/"a.wav"; run("ffmpeg","-y","-v","error","-i",a.video,"-vn","-ac","1","-ar","16000",str(wav))
    m=WhisperModel("small.en",device="cpu",compute_type="int8"); heard=" ".join(s.text for s in m.transcribe(str(wav))[0])
    ratio=difflib.SequenceMatcher(None,words(script),words(heard)).ratio(); add("PASS" if ratio>=0.95 else "FAIL","voice matches script",f"{ratio:.0%}; heard: {heard.strip()}")
except Exception as e: add("SKIP","voice matches script",type(e).__name__)
frames[0][1].save(out/"first_frame.png"); cols=8; tw,th=216,384
sheet=Image.new("RGB",(cols*tw,((len(frames)+cols-1)//cols)*th),"black")
for i,(t,im) in enumerate(frames):
    c=im.resize((tw,th)); ImageDraw.Draw(c).text((6,6),f"{t:.1f}s",fill="yellow"); sheet.paste(c,((i%cols)*tw,(i//cols)*th))
sheet.save(out/"contact_sheet.png")
rep="\n".join(f"{s:4}  {n}: {t}" for s,n,t in res); (out/"report.txt").write_text(rep+"\n"); print(rep)
for f in out.glob("f[0-9]*.png"): f.unlink()
