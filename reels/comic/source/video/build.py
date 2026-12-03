import json, subprocess, numpy as np, soundfile as sf
from PIL import Image
T = json.load(open('timing.json'))
LEAD=0.7
for _k,_v in list(T.items()):
    if isinstance(_v,dict): _v['start']+=LEAD; _v['end']+=LEAD
    else: T[_k]=_v+LEAD
LINES = {1:['You held *Saturday* for them.','They *never showed*.'],
 2:['A booking page can ask for','a *deposit* when they book.'],
 3:['It can ask your *questions*','before you ever meet.'],
 4:['And it can *sync* with your','calendar, so times','don\'t *collide*.'],
 5:['You show up knowing','*who*, *what*, and *when*.']}
def toks(lines):
    out=[]
    for l in lines:
        for part in l.split('*'):
            for t in part.split(' '):
                if t!='': out.append(t)
    return out
span = {n:(T[str(n)]['start'],T[str(n)]['end']) for n in range(1,6)}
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
cuts = {1:0.0, 2:T['2']['start']-0.1, 3:T['3']['start']-0.1, 4:T['4']['start']-0.1, 5:T['5']['start']-0.1, 6:T['6']['start']-0.1}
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
rng=np.random.default_rng(3)
mus=np.zeros(tot+3*SR)
def f(m): return 440*2**((m-69)/12)
def ep(freq,dur=1.2):   # soft electric-piano tone
    n=int(dur*SR); t=np.arange(n)/SR
    x=np.sin(2*np.pi*freq*t)+0.25*np.sin(2*np.pi*freq*2*t)*np.exp(-t*6)+0.08*np.sin(2*np.pi*freq*3*t)*np.exp(-t*9)
    return x*np.exp(-t*2.6)*np.minimum(1,t*120)
def pad(freq,dur):
    n=int(dur*SR); t=np.arange(n)/SR
    x=sum(np.sin(2*np.pi*freq*d*t) for d in (0.997,1.0,1.003))/3
    e=np.minimum(1,t/0.6)*np.minimum(1,(dur-t)/0.6); return x*e
def add(x,at,g=1.0):
    i=int(at*SR)
    if i<0: return
    x=x[:max(0,len(mus)-i)]; mus[i:i+len(x)]+=x*g
def chime(at,g=0.3):
    for fr,d in ((784,0.0),(1047,0.2)):
        n=int(1.4*SR); t=np.arange(n)/SR; x=np.sin(2*np.pi*fr*t)*np.exp(-t*3)*np.minimum(1,t*300); add(x,at+d,g)
def pluck(freq,dur=0.5,bright=1.0):
    n=int(dur*SR); t=np.arange(n)/SR
    x=sum(a*np.sin(2*np.pi*freq*h*t) for h,a in ((1,1),(2,.55*bright),(3,.3*bright),(4,.15*bright)))
    return x*np.exp(-t*8)*np.minimum(1,t*500)
bpm=116; beat=60/bpm
def stab(freq,dur=0.22):   # soft brassy stab
    n=int(dur*SR); t=np.arange(n)/SR
    x=sum(np.sin(2*np.pi*freq*h*t)/h for h in (1,2,3,4))
    return x*np.exp(-t*9)*np.minimum(1,t*400)
def kick():
    n=int(0.18*SR); t=np.arange(n)/SR; fr=110*np.exp(-t*25)+45
    return np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-t*18)
def snare():
    n=int(0.16*SR); t=np.arange(n)/SR; x=rng.standard_normal(n); x=x-np.convolve(x,np.ones(8)/8,'same')
    return x*np.exp(-t*28)
def pow_(at):
    n=int(0.5*SR); t=np.arange(n)/SR; x=(np.sin(2*np.pi*(180*np.exp(-t*5)+60)*t)+0.5*np.sin(2*np.pi*392*t))*np.exp(-t*7); add(x,at,0.5)
prog=[[48,64,67],[53,65,69],[55,67,71],[48,64,67]]   # C F G C
bar=0; t=0.0
while t<TOTAL+1:
    ch=prog[bar%4]
    for b in range(4):
        tt=t+b*beat
        add(pluck(f(ch[0]+(0 if b%2==0 else 7)),0.35,0.5),tt,0.8)                  # bouncy bass
        if b in (0,2): add(kick(),tt,0.6)
        if b in (1,3): add(snare(),tt,0.35)
        add(snare()*0.4,tt+beat/2,0.12)
        if b in (0,2,3):                                                          # upbeat stabs
            for m in ch[1:]: add(stab(f(m+12),0.18),tt+beat/2,0.12)
    mel=[ch[2]+12,ch[1]+12,ch[2]+12,ch[1]+19] if bar%2==0 else [ch[1]+19,ch[2]+12,ch[1]+12,ch[2]+12]
    for j,m in enumerate(mel): add(pluck(f(m),0.3,1.0),t+j*beat,0.26)
    t+=4*beat; bar+=1
for s_,c in cuts.items():
    if s_>1: pow_(max(c,0)+0.05)
mus=mus[:tot]; mus=mus/np.max(np.abs(mus))
fade=int(1.2*SR); mus[-fade:]*=np.linspace(1,0,fade); mus[:int(.3*SR)]*=np.linspace(0,1,int(.3*SR))
# duck music under voice
env=np.abs(voice); k=int(0.15*SR); env=np.convolve(env,np.ones(k)/k,'same'); duck=1-0.45*np.clip(env/0.15,0,1)
mix=voice*0.9+mus*0.10*duck
mix=mix/np.max(np.abs(mix))*0.92
sf.write('mix.wav',mix,SR)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-','-i','mix.wav',
  '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','18','-c:a','aac','-b:a','192k','-shortest',
  '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart','cm_reel2.mp4'],stdin=subprocess.PIPE)
for n in range(N):
    t=n/FPS; s=scene_at(t); fr=render(s,t)
    if s>1 and t-cuts[s]<0.15:
        a=(t-cuts[s])/0.15; prev=render(s-1,t)
        fr=Image.blend(prev,fr,a)
    p.stdin.write(fr.tobytes())
p.stdin.close(); assert p.wait()==0
print('done',N,TOTAL)
