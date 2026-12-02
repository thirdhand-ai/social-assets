import json, subprocess, numpy as np, soundfile as sf
from PIL import Image
T = json.load(open('timing.json'))
LINES = {1:['Welcome to the *Museum*','*of Old Websites*. Please',"don't touch the *pop-ups*."],
 2:['Exhibit one: *under*','*construction*. Still waiting.'],
 3:['Exhibit two: the *Flash* intro.',"It hasn't played in *years*."],
 4:['Exhibit three: the menu','you *pinch and zoom*','just to read.'],
 5:['Exhibit four: the *latest*','*news*, from *2014*.'],
 6:['Does yours belong in here?','Time for a *new one*.']}
def toks(lines):
    out=[]
    for l in lines:
        for part in l.split('*'):
            for t in part.split(' '):
                if t!='': out.append(t)
    return out
span = {1:(T['1']['words'][0][1],T['1']['end']), 2:(T['2']['words'][0][1],T['2']['end']), 3:(T['3']['words'][0][1],T['3']['end']),
        4:(T['4']['words'][0][1],T['4']['end']), 5:(T['5']['words'][0][1],T['5']['end']), 6:(T['6']['words'][0][1],T['6']['end'])}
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
vo=librosa.resample(vo.astype('float32'),orig_sr=vsr,target_sr=SR)
tot=int(TOTAL*SR); voice=np.zeros(tot); voice[:len(vo)]=vo
rng=np.random.default_rng(1)
mus=np.zeros(tot+3*SR)
def f(m): return 440*2**((m-69)/12)
def pluck(freq,dur=0.55):
    n=int(dur*SR); t=np.arange(n)/SR
    x=sum(a*np.sin(2*np.pi*freq*h*t) for h,a in ((1,1),(2,.5),(3,.28),(4,.15)))
    return x*np.exp(-t*7)*np.minimum(1,t*400)
bpm=96; beat=60/bpm
prog=[[57,60,64],[53,57,60],[55,59,62],[52,56,59]]  # Am F G E
bar=0; t=0.0
while t<TOTAL-0.5:
    ch=prog[bar%4]
    for b in range(3):
        tt=t+b*beat
        if b==0:
            x=pluck(f(ch[0]-12),.8); i=int(tt*SR); mus[i:i+len(x)]+=x*0.9
        else:
            for m in ch[1:]:
                x=pluck(f(m),.4); i=int(tt*SR); mus[i:i+len(x)]+=x*0.35
        # little melody
        mel=[ch[2]+12,ch[1]+12,ch[2]+12][b] if bar%2==0 else [ch[1]+12,ch[2]+12,ch[0]+12][b]
        x=pluck(f(mel),.35); i=int((tt+beat/2)*SR); mus[i:i+len(x)]+=x*0.3
    t+=3*beat; bar+=1
mus=mus[:tot]; mus=mus/np.max(np.abs(mus))
fade=int(1.2*SR); mus[-fade:]*=np.linspace(1,0,fade); mus[:int(.3*SR)]*=np.linspace(0,1,int(.3*SR))
# duck music under voice
env=np.abs(voice); k=int(0.15*SR); env=np.convolve(env,np.ones(k)/k,'same'); duck=1-0.45*np.clip(env/0.15,0,1)
mix=voice*0.9+mus*0.10*duck
mix=mix/np.max(np.abs(mix))*0.92
sf.write('mix.wav',mix,SR)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-','-i','mix.wav',
  '-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','18','-c:a','aac','-b:a','192k','-shortest',
  '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart','museum_reel.mp4'],stdin=subprocess.PIPE)
for n in range(N):
    t=n/FPS; s=scene_at(t); fr=render(s,t)
    if s>1 and t-cuts[s]<0.15:
        a=(t-cuts[s])/0.15; prev=render(s-1,t)
        fr=Image.blend(prev,fr,a)
    p.stdin.write(fr.tobytes())
p.stdin.close(); assert p.wait()==0
print('done',N,TOTAL)
