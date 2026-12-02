import json, numpy as np, wave, subprocess
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.ndimage import uniform_filter1d, maximum_filter1d
SR=48000
TM=json.load(open('timing.json')); C=TM['cuts']; W=[[w[1] for w in r] for r in TM['words']]
N=int(round(C[-1]*30))*SR//30
rng=np.random.default_rng(7)
mus=np.zeros(N+4*SR); fx=np.zeros(N+4*SR); amb=np.zeros(N+4*SR)
at=lambda n,t: C[n-1]+t
def f(m): return 440*2**((m-69)/12)
def T(d): return np.arange(int(d*SR))/SR
def filt(x,lo=None,hi=None,o=2):
    if lo and hi: s=butter(o,[lo,hi],'bandpass',fs=SR,output='sos')
    elif lo: s=butter(o,lo,'highpass',fs=SR,output='sos')
    else: s=butter(o,hi,'lowpass',fs=SR,output='sos')
    return sosfilt(s,x)
def env(x,a=.004,r=.03):
    n=len(x); i=min(n,max(1,int(a*SR))); j=min(n,max(1,int(r*SR))); x=x.copy(); x[:i]*=np.linspace(0,1,i); x[-j:]*=np.linspace(1,0,j); return x
def noise(d): return rng.standard_normal(int(d*SR))*.33
def add(buf,t,x,g):
    i=int(max(t,0)*SR); x=x[:max(0,len(buf)-i)]; buf[i:i+len(x)]+=x*g
# instruments
def bass(m,d):
    t=T(d); fr=f(m); x=sum(a*np.sin(2*np.pi*fr*k*t+k)*np.exp(-t*(2.2+k*1.3)) for k,a in [(1,1),(2,.55),(3,.28),(4,.12),(5,.07)])
    x+=filt(noise(d),200,1400)*np.exp(-t*60)*.5; return env(x,.006,.08)
def vibes(ms,d):
    t=T(d); x=0
    for i,m in enumerate(ms):
        fr=f(m); late=int(i*.018*SR)
        y=(np.sin(2*np.pi*fr*t)+.22*np.sin(2*np.pi*fr*3.99*t)*np.exp(-t*5))*np.exp(-t*1.5)
        y=np.concatenate([np.zeros(late),y])[:len(t)]; x=x+y
    return env(x*(1+.25*np.sin(2*np.pi*4.6*t)),.008,.2)/len(ms)
def horn(m,d,scoop=.6):
    t=T(d); vib=np.sin(2*np.pi*5.4*t)*.22*np.clip((t-.25)/.35,0,1)
    fr=f(m+vib-scoop*np.exp(-t*22)); ph=2*np.pi*np.cumsum(fr)/SR
    x=sum(np.sin(k*ph)/k**.9 for k in range(1,15))
    x=filt(x,850,2300)+.25*filt(x,None,700)+filt(noise(d),1500,3500)*.18
    e=np.clip(t/.07,0,1)*(.8+.2*np.exp(-t*3)); return env(x*e,.02,min(.22,d*.5))
def brush(d,acc=1):
    t=T(d); return filt(noise(d),1800,7500)*np.sin(np.pi*np.clip(t/d,0,1))**1.5*acc
def tap(): t=T(.16); return filt(noise(.16),1500,8000)*np.exp(-t*30)
def ride():
    t=T(.5); x=sum(np.sin(2*np.pi*q*t+q) for q in (3150,4270,5630,7080,8390))*.12+filt(noise(.5),6000,None)*.5
    return env(x*np.exp(-t*9),.002,.1)
# slow swing in D minor
B=60/78; SW=B*2/3
prog=[([38,41,45,44],[53,57,60,64]),([43,46,50,49],[53,58,62,65]),([40,43,46,39],[55,58,62,64]),([45,49,43,37],[55,58,61,64])]
resolve=[([46,50,53,52],[57,62,65,69]),([45,49,52,44],[55,58,61,65])]
END=at(7,W[6][8])+.35
bar=0; t0=0.0
while t0<END-.4:
    walk,ch=prog[bar%4]
    if C[5]-1.0<=t0<C[6]-.5: walk,ch=resolve[bar%2]
    for b in range(4):
        t=t0+b*B
        if t>=END-.35: break
        tense=C[4]-.2<t<C[5]-.2
        add(mus,t,bass(walk[b] if not tense else walk[0],B*.95),.30)
        add(mus,t,brush(B*.9,1 if b%2 else .6),.07)
        if not tense:
            add(mus,t,ride(),.030)
            if b%2: add(mus,t,tap(),.075); add(mus,t+SW,ride(),.022)
    if t0+.02<END-1: add(mus,t0+(.0 if bar%2==0 else B+SW),vibes(ch,2.6),.20)
    bar+=1; t0+=4*B
def phrase(t,notes,g):
    for m,off,d in notes: add(mus,t+off,horn(m,d),g)
phrase(0.0,[(69,0,.20),(74,.22,.55)],.040)
phrase(at(1,W[0][11])+.45,[(72,0,.18),(69,.2,.18),(68,.4,.75)],.034)
phrase(at(4,W[3][8])+.2,[(70,0,.28),(69,.3,.28),(64,.62,.9)],.040)
phrase(C[4]+.05,[(65,0,.8),(64,.85,1.0)],.030)
phrase(at(6,W[5][1])+.2,[(69,0,.16),(70,.18,.16),(74,.36,.5)],.040)
# final sting
add(mus,END,bass(38,2.4),.34); add(mus,END,vibes([53,57,61,64,69],2.4),.34); add(mus,END,brush(1.4),.07); add(mus,END,ride(),.05)
phrase(END+.05,[(69,0,.22),(72,.24,.2),(74,.46,1.5)],.055)
# reverb on music
ir=rng.standard_normal(int(1.4*SR))*np.exp(-T(1.4)*4.2); ir=filt(ir,200,5000); ir/=np.sqrt(np.sum(ir**2))
mus=mus+.22*fftconvolve(mus,ir)[:len(mus)]
# rain and thunder
def rain(d):
    x=filt(noise(d),500,7000)*.5+filt(noise(d),None,500)*.25
    drops=np.zeros(len(x)); idx=rng.integers(0,len(x),int(d*70)); drops[idx]=rng.uniform(.5,3,len(idx))
    return env(x+filt(drops,1500,6000),.05,.6)
add(amb,0,rain(C[1]+.4),.13); add(amb,C[6]-.1,rain(C[7]-C[6]+.1),.05)
th=at(1,W[0][11]); t=T(2.2)
add(amb,th+.05,env(filt(noise(2.2),30,170,3)*np.exp(-t*1.7)*(1+.7*np.sin(2*np.pi*3.1*t)),.03,.5),.75)
# effects
def thud(t,g=.4,hi=.5):
    q=T(.35); fr=45+110*np.exp(-q*28); x=np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-q*11)
    add(fx,t,env(x,.001,.05),g); add(fx,t,env(filt(noise(.12),300,3500)*np.exp(-T(.12)*38),.001,.02),g*hi*1.6)
def stamp(t,g=.62): thud(t,g,.9); add(fx,t+.012,env(filt(noise(.2),900,6000)*np.exp(-T(.2)*24),.001,.03),g*.5)
def whoosh(t,d=.26,g=.12): add(fx,t-d,env(filt(noise(d),500,3500)*(T(d)/d)**2,.01,.02),g)
def click(t,g=.1,lo=1800,hi=7000,d=.025): add(fx,t,env(filt(noise(d),lo,hi)*np.exp(-T(d)*190),.0005,.004),g)
def ding(t,m,g=.07):
    q=T(.7); x=(np.sin(2*np.pi*f(m)*q)+.4*np.sin(2*np.pi*f(m)*2.76*q))*np.exp(-q*7); add(fx,t,env(x,.002,.05),g)
def bell(t,d,g):
    q=T(d+.25); x=sum(a*np.sin(2*np.pi*fr*q) for fr,a in [(1320,1),(1660,.8),(2140,.5),(2870,.35),(990,.4)])
    ham=np.exp(-((q*22)%1)*3.2); tail=np.where(q<d,1,np.exp(-(q-d)*14)); add(fx,t,env(x*np.where(q<d,.35+ham,1.0)*tail,.002,.03),g)
r=W[0]
for a,b in [(0.02,.42),(r[4],r[4]+.5),(r[6]+.1,r[7]+.45)]: bell(a,b-a,.040)
# typewriter, one key per letter as it appears
caps=[['Case file: a *customer*','tried to call you.','The trail went *cold*.'],['Exhibit A: your *website*.','One phone number.'],['Exhibit B: your','*Facebook page*.','A *different* one.'],['Exhibit C: your *map listing*.','A number you *dropped*','last year.'],['So which one','did they *dial*?'],['Case closed: pick *one*','number and update it','*everywhere*.'],['Got a case','like this?','Send me a DM.']]
for n in range(6):
    words=' '.join(caps[n]).replace('*','').split(); assert len(words)==len(W[n])
    for i,wd in enumerate(words):
        for j in range(len(wd)):
            tt=at(n+1,W[n][i])-.04+j*.026+rng.uniform(-.004,.004); k=rng.uniform(.6,1)
            click(tt,.085*k); add(fx,tt,env(np.sin(2*np.pi*rng.uniform(220,300)*T(.03))*np.exp(-T(.03)*130),.001,.005),.03*k)
for c in C[1:7]:
    for k in range(9): click(c-.17+k*.036,.07+.008*k,900,5000,.03)
# scene 2
l=at(2,W[1][2])-.12; whoosh(l); thud(l,.42); thud(at(2,W[1][1])+.13,.16,.3)
# scene 3
l=at(3,W[2][3]); whoosh(l); thud(l,.4); thud(at(3,W[2][1])+.13,.16,.3)
click(l+.18,.2,1200,5000,.04); whoosh(l+.53,.35,.06); click(l+.53,.24,1200,5000,.04)
# scene 4
l=at(4,W[3][3]); whoosh(l); thud(l,.4); thud(at(4,W[3][1])+.13,.16,.3); click(at(4,W[3][4])+.35,.22,1200,5000,.04)
s=at(4,W[3][8])+.14; whoosh(s,.18,.14); stamp(s,.62)
# scene 5
for q in (.24,.34,.44): thud(C[4]+q,.2,.35)
click(C[4]+.16,.3,700,3500,.06); thud(C[4]+.5,.3,.7)
q=T(C[5]-C[4]-.75); add(fx,C[4]+.65,env((np.sin(2*np.pi*350*q)+np.sin(2*np.pi*440*q))/2,.1,.15),.028)
for i,m in zip((1,2,3,5),(74,77,80,86)):
    s=at(5,W[4][i])+.12; q=T(.5); add(fx,s,env(sum(np.sin(2*np.pi*f(m)*k*q)/k**1.5 for k in (1,2,3))*np.exp(-q*12),.002,.05),.07)
# scene 6
stamp(at(6,W[5][1])+.14,.72)
for i,s in enumerate([at(6,W[5][3]),at(6,W[5][6])+.25,at(6,W[5][8])+.25]): ding(s+.08,[81,85,88][i],.08); click(s+.08,.1)
for i in (6,8):
    for k in range(7): click(at(6,W[5][i])+k*.033,.12,2500,8000)
# scene 7
for i,g in ((0,.18),(3,.18),(5,.2)): thud(at(7,W[6][i])+.13,g,.25)
# mix
def write(name,x):
    w=wave.open(name,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x,-1,1)*32767).astype(np.int16).tobytes()); w.close()
def read(name): v=np.frombuffer(wave.open(name).readframes(10**8),np.int16).astype(float)/32768; return np.pad(v,(0,max(0,N-len(v))))[:N]
subprocess.run(['ffmpeg','-v','error','-y','-i','voice.wav','-af','acompressor=threshold=-22dB:ratio=3:attack=5:release=120:makeup=2,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3200:t=q:w=1:g=2,loudnorm=I=-15.5:TP=-2:LRA=7','-ar',str(SR),'-ac','1','voice_p.wav'],check=True)
v=read('voice_p.wav')
talk=uniform_filter1d((maximum_filter1d(uniform_filter1d(np.abs(v),960),9600)>.035).astype(float),7200)
mus,fx,amb=mus[:N],fx[:N],amb[:N]
rms=lambda x,m: 20*np.log10(np.sqrt(np.mean(x[m]**2))+1e-9)
on=talk>.95
vl=rms(v,on)
mus*=10**((vl-15-rms(mus,on))/20)
bed=mus*(1+.45*(1-talk))+amb*(1-.35*talk)
sfx=fx*(1-.3*talk)*.85
bed[-int(.6*SR):]*=np.linspace(1,0,int(.6*SR))
mix=v+bed+sfx
print('while talking: voice %.1f dB, bed %.1f, effects %.1f'%(vl,rms(bed,on),rms(sfx,on)), ' sfx peak %.2f mix peak %.2f'%(np.abs(sfx).max(),np.abs(mix).max()))
write('mix_raw.wav',mix*.9)
