import json, subprocess, numpy as np, soundfile as sf
from PIL import Image
T = json.load(open('timing.json'))
LEAD=0.7
for _k,_v in list(T.items()):
    if isinstance(_v,dict): _v['start']+=LEAD; _v['end']+=LEAD
    else: T[_k]=_v+LEAD
LINES = {1:['Here we observe the','*local customer* in her','natural habitat.'],
 2:["She's *hungry*. She's",'found *your website*.'],
 3:['She looks for three things:','*what* you sell, *where* you','are, and *how* to reach you.'],
 4:["She can't *find* them.",'Watch closely.'],
 5:["She's *gone*. Straight to",'the *next* website.'],
 6:['But put the answers *up*','*front*, and she *stays*.']}
def toks(lines):
    out=[]
    for l in lines:
        for part in l.split('*'):
            for t in part.split(' '):
                if t!='': out.append(t)
    return out
span = {n:(T[str(n)]['start'],T[str(n)]['end']) for n in range(1,7)}
counts = {int(k):v for k,v in json.load(open('counts.json')).items()}
wt = {}   # scene -> list of reveal times (state k shown from wt[k-1])
for s,lines in LINES.items():
    tk = toks(lines); assert len(tk)==counts[s],(s,len(tk),counts[s])
    a,b = span[s]; b-=0.08
    real=[i for i,t in enumerate(tk) if any(c.isalnum() for c in t)]
    w=np.array([len(tk[i].strip('.,:')) +1.5 for i in real],float); cum=np.concatenate([[0],np.cumsum(w)])/w.sum()
    times=[None]*len(tk)
    for j,i in enumerate(real): times[i]=a+(b-a)*cum[j]
    for i in range(len(tk)):
        if times[i] is None: times[i]=times[i-1]
    wt[s]=times
cuts = {1:0.0, 2:T['2']['start']-0.1, 3:T['3']['start']-0.1, 4:T['4']['start']-0.1, 5:T['5']['start']-0.1, 6:T['6']['start']-0.1, 7:T['7a']['start']-0.1}
TOTAL = T['total']+1.0
FPS=30; N=int(TOTAL*FPS)
cache={}
def img(s,k):
    key=(s,k)
    if key not in cache:
        cache[key]=Image.open(f'out/s{s}_{k}.png').convert('RGB')
    return cache[key]
def scene_at(t):
    return max(s for s in cuts if cuts[s]<=t+1e-9)
def render(s,t):
    k=0
    if s in wt: k=sum(1 for x in wt[s] if t>=x-0.02)
    im=img(s,k)
    p=(t-cuts[s])/(( [cuts[x] for x in sorted(cuts)]+[TOTAL])[s]-cuts[s])
    z=1+0.04*min(max(p,0),1.3)
    w,h=int(1080/z),int(1920/z); x0=(1080-w)//2; y0=int((1920-h)*0.4)
    return im.crop((x0,y0,x0+w,y0+h)).resize((1080,1920),Image.BILINEAR)
# audio: music + voice
SR=48000
vo,vsr=sf.read('vo.wav'); 
if vo.ndim>1: vo=vo.mean(1)
import librosa
vo=librosa.resample(vo.astype('float32'),orig_sr=vsr,target_sr=SR); vo=np.concatenate([np.zeros(int(LEAD*SR)),vo])
tot=int(TOTAL*SR); voice=np.zeros(tot); voice[:len(vo)]=vo
rng=np.random.default_rng(7)
mus=np.zeros(tot+3*SR)
def f(m): return 440*2**((m-69)/12)
def kal(freq,dur=1.2):   # kalimba / marimba-like tine
    n=int(dur*SR); t=np.arange(n)/SR
    x=np.sin(2*np.pi*freq*t)*np.exp(-t*3.2)+0.35*np.sin(2*np.pi*freq*4.0*t)*np.exp(-t*14)+0.12*np.sin(2*np.pi*freq*2*t)*np.exp(-t*6)
    return x*np.minimum(1,t*600)
def pad(freq,dur):
    n=int(dur*SR); t=np.arange(n)/SR
    x=sum(np.sin(2*np.pi*freq*h*t+p)*a for h,a,p in ((1,1,0),(2,.3,1),(1.004,.7,2),(3,.1,3)))
    env=np.minimum(1,t/1.2)*np.minimum(1,(dur-t)/1.2); return x*env
def add(x,at,g=1.0):
    i=int(at*SR); x=x[:max(0,len(mus)-i)]; mus[i:i+len(x)]+=x*g
bpm=76; beat=60/bpm
roots=[48,45,41,43]            # C Am F G (low)
chords=[[60,64,67],[57,60,64],[53,57,60],[55,59,62]]
penta=[72,74,76,79,81,84]
bar=0; t=0.0
while t<TOTAL+1:
    ch=chords[bar%4]
    for m in [roots[bar%4]]+ch: add(pad(f(m),4*beat+0.6),t,0.22 if m==roots[bar%4] else 0.12)
    # gentle kalimba arpeggio, eighth notes with rests
    for j in range(8):
        if rng.random()<0.72:
            m=ch[j%3]+12 if j%2==0 else penta[rng.integers(0,len(penta))]
            add(kal(f(m),1.1),t+j*beat/2,0.30+0.12*rng.random())
    t+=4*beat; bar+=1
# rustle (wind through leaves): filtered noise with slow swell
nz=rng.standard_normal(tot+3*SR); k=60; nz=np.convolve(nz,np.ones(k)/k,'same')
sw=0.5+0.5*np.sin(2*np.pi*np.arange(len(nz))/SR/6.5); mus+=nz*sw*0.9
# birds: quick rising chirps, a few per phrase
def chirp(f0,f1,dur=0.16):
    n=int(dur*SR); t=np.arange(n)/SR; fr=f0+(f1-f0)*t/dur; ph=2*np.pi*np.cumsum(fr)/SR
    return np.sin(ph)*np.sin(np.pi*t/dur)**2
for at in [1.6,6.2,11.0,13.4,19.3]:
    for q in range(3): add(chirp(2600+rng.integers(-200,200),3600+rng.integers(-300,300)),at+q*0.22,0.10)
mus=mus[:tot]; mus=mus/np.max(np.abs(mus))
fade=int(1.2*SR); mus[-fade:]*=np.linspace(1,0,fade); mus[:int(.3*SR)]*=np.linspace(0,1,int(.3*SR))
# duck music under voice
env=np.abs(voice); k=int(0.15*SR); env=np.convolve(env,np.ones(k)/k,'same'); duck=1-0.45*np.clip(env/0.15,0,1)
mix=voice*0.9+mus*0.10*duck
mix=mix/np.max(np.abs(mix))*0.92
sf.write('mix.wav',mix,SR)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-','-i','mix.wav',
  '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','18','-c:a','aac','-b:a','192k','-shortest',
  '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart','lc_reel4.mp4'],stdin=subprocess.PIPE)
for n in range(N):
    t=n/FPS; s=scene_at(t); fr=render(s,t)
    if s>1 and t-cuts[s]<0.15:
        a=(t-cuts[s])/0.15; prev=render(s-1,t)
        fr=Image.blend(prev,fr,a)
    p.stdin.write(fr.tobytes())
p.stdin.close(); assert p.wait()==0
print('done',N,TOTAL)
