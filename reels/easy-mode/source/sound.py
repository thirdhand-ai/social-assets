import json, numpy as np, wave, subprocess
SR=48000
TM=json.load(open('timing.json')); C=TM['cuts']; W=[[w[1] for w in r] for r in TM['words']]
N=int(round(C[-1]*30))*SR//30
rng=np.random.default_rng(3)
mus=np.zeros(N+SR); fx=np.zeros(N+SR)
def f(m): return 440*2**((m-69)/12)
def env(n,a=.004,r=.03):
    e=np.ones(n); i=max(1,int(a*SR)); j=max(1,int(r*SR)); e[:i]*=np.linspace(0,1,i)[:n]; j=min(j,n); e[-j:]*=np.linspace(1,0,j); return e
def tone(freq,dur,kind='sq',duty=.5,f1=None):
    n=int(dur*SR); fr=np.linspace(freq,f1 or freq,n); ph=np.cumsum(fr)/SR%1
    if kind=='sq': x=np.where(ph<duty,1.,-1.)-(2*duty-1)
    elif kind=='tri': x=4*np.abs(ph-.5)-1
    return x*env(n)
def noise(dur,hold=1,decay=6):
    n=int(dur*SR); x=np.repeat(rng.uniform(-1,1,n//hold+1),hold)[:n]; return x*np.exp(-np.linspace(0,decay,n))*env(n)
def add(buf,t,x,g):
    i=int(max(t,0)*SR); x=x[:len(buf)-i]; buf[i:i+len(x)]+=x*g
def section(t0,t1,bpm,chords,pattern,hat=True,lead=.05,bass=.11):
    step=60/bpm/2; k=0; t=t0
    while t<t1-.05:
        ch=chords[(k//8)%len(chords)]; d=min(step,t1-t)
        n=pattern[k%len(pattern)]
        if n is not None: add(mus,t,tone(f(ch[n%len(ch)]+12*(n//len(ch))),d*.8,'sq',.25),lead)
        if k%2==0: add(mus,t,tone(f(ch[0]-24+(7 if k%8==4 else 0)),d*1.6 if t+d*1.6<t1 else d,'tri'),bass)
        if hat and k%2==1: add(mus,t,noise(.03,2,5),.025)
        t+=step; k+=1
Cmaj=[60,64,67]; G=[55,59,62]; Am=[57,60,64]; F=[53,57,60]; E=[52,56,59]; Dm=[50,53,57]
section(0,C[1],132,[Cmaj,F,G,Cmaj],[0,1,2,3,2,1,3,None])
section(C[1],C[2],120,[Am,F],[0,None,2,None,1,None,3,2],lead=.045)
section(C[2],C[3],112,[Am,Dm,E,Am],[0,None,None,2,None,1,None,None],hat=False)
section(C[3]+.4,C[4],160,[Am,Am,F,E],[0,0,3,0,2,0,3,1],lead=.05,bass=.14)
for i,m in enumerate([67,64,60,57,55,52,48]):
    add(mus,C[4]+.75+i*.27,tone(f(m),.26 if i<6 else .8,'tri'),.15)
first=W[5][7]
section(C[5],C[6],144,[Cmaj,G,Am,F],[0,1,2,3,4,3,2,1])
section(C[6],C[7]-1.0,144,[Cmaj,F,G,Cmaj],[0,2,1,3,2,4,3,5])
for i,m in enumerate([72,76,79,84]):
    add(mus,C[7]-1.0+i*.09,tone(f(m),.6 if i==3 else .12,'sq',.25),.07)
# effects
def blip(t,a,b,g=.1,d=.06):
    add(fx,t,tone(f(a),d,'sq',.5),g); add(fx,t+d,tone(f(b),d*2,'sq',.5),g)
def hurt(t): add(fx,t,tone(420,.28,'sq',.5,90),.11)
def thud(t,g=.35): add(fx,t,tone(130,.22,'tri',f1=38),g); add(fx,t,noise(.14,12,7),g*.5)
for c in C[1:7]: add(fx,c-.12,noise(.24,6,3)*np.linspace(.2,1,int(.24*SR)),.06)
blip(W[0][3],83,88); blip(W[0][7],76,83,.08)
t=W[1][7]; add(fx,t+.32,noise(.4,24,5),.16); add(fx,t+.32,tone(600,.4,'sq',.5,70),.05); hurt(t+.5)
thud(W[2][4]+.18,.2); thud(W[2][6]+.18,.2)
t=W[2][7]; add(fx,t+.46,tone(180,.14,'sq',.125,330),.06); hurt(t+.58)
thud(C[3]+.42,.5)
for i in range(10): add(fx,C[3]+.45+i*.065,tone(f(60+i*2),.035,'sq',.5),.05)
t=W[3][2]
for k in (0,.5): add(fx,t+k,(tone(880,.18,'tri')+tone(988,.18,'tri'))/2,.07)
vm=W[3][7]; add(fx,vm-.2,tone(1000,.16,'sq',.5),.07); hurt(vm+.5)
thud(W[4][0]+.2,.3); thud(W[4][1]+.2,.45)
add(fx,C[5]+.08,tone(220,.4,'sq',.25,880),.05)
for k in range(3): blip(W[5][3]+k*.17,79,86,.07,.035)
blip(W[5][4],81,88,.07,.04); blip(W[5][6],72,79,.09,.05)
t=W[5][7]+.1; add(fx,t,noise(.04,1,4),.2)
for i,m in enumerate([72,76,79,84,88]): add(fx,t+.08+i*.07,tone(f(m),.1,'sq',.25),.08)
s=W[6][6]; blip(s,76,84,.08)
for i,m in enumerate([76,79,83,86]): add(fx,s+.35+i*.16,tone(f(m),.08,'tri'),.1)
# duck under the voice
v=np.frombuffer(wave.open('voice.wav').readframes(10**8),np.int16).astype(float)/32768
v=np.pad(v,(0,max(0,N-len(v))))[:N]
def write(name,x):
    w=wave.open(name,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x,-1,1)*32767).astype(np.int16).tobytes()); w.close()
write('voice_cut.wav',v)
subprocess.run(['ffmpeg','-v','error','-y','-i','voice_cut.wav','-af','acompressor=threshold=-22dB:ratio=3:attack=5:release=120:makeup=2,equalizer=f=3200:t=q:w=1:g=2,loudnorm=I=-15.5:TP=-2:LRA=7','-ar',str(SR),'-ac','1','voice_p.wav'],check=True)
v=np.frombuffer(wave.open('voice_p.wav').readframes(10**8),np.int16).astype(float)/32768
v=np.pad(v,(0,max(0,N-len(v))))[:N]
from scipy.ndimage import uniform_filter1d, maximum_filter1d
talk=uniform_filter1d((maximum_filter1d(uniform_filter1d(np.abs(v),960),9600)>.035).astype(float),7200)
duck=1-.45*talk
low=lambda x: np.convolve(x,np.ones(5)/5,'same')
bed=low(mus[:N])*duck*.62; sfx=low(fx[:N])*(1-.25*talk)*.8
bed[-int(.35*SR):]*=np.linspace(1,0,int(.35*SR))
mix=v+bed+sfx
rms=lambda x,m: 20*np.log10(np.sqrt(np.mean(x[m]**2))+1e-9)
on=talk>.95
print('while talking: voice %.1f dB, music %.1f, effects %.1f'%(rms(v,on),rms(bed,on),rms(sfx,on)))
write('mix_raw.wav',mix*.9)
