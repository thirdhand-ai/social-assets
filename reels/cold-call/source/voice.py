import json, numpy as np, subprocess, wave
SR=48000
raw=subprocess.run(['ffmpeg','-v','error','-i','/mnt/user-data/uploads/ef3d6db0-NW_13th_St_8.m4a','-af','highpass=f=75,afftdn=nr=10:nf=-50','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout
a=np.frombuffer(raw,np.float32).copy()
L=[[(1.795,2.451),(3.142,4.577),(5.178,6.429)],
   [(7.265,7.932),(8.238,8.870),(9.431,10.224)],
   [(10.859,11.555),(11.921,12.886),(13.238,13.825)],
   [(14.553,15.269),(15.910,16.802),(17.311,19.233)],
   [(20.059,21.517)],
   [(22.439,23.112),(23.838,25.985)],
   [(26.932,28.064),(28.517,29.331)]]
counts=[12,7,8,11,6,9,9]
PRE,POST=0.07,0.14
INNER=0.38; LINE=0.60; LEAD=0.35; TAIL=2.0
words=json.load(open('/home/claude/asr/words_cold.json'))['8']; assert len(words)==sum(counts)
room=a[int(.45*SR):int(1.15*SR)]
def bed(n): return np.tile(np.concatenate([room,room[::-1]]),n//(2*len(room))+2)[:n].copy()
out=bed(int(40*SR)); pos=LEAD; segs=[]; scenes=[]
for li,runs in enumerate(L):
    scenes.append(pos)
    for ri,(s,e) in enumerate(runs):
        i0,i1=int((s-PRE)*SR),int((e+POST)*SR); c=a[i0:i1].copy(); f=int(.025*SR); ramp=np.linspace(0,1,f)
        d=int((pos-PRE)*SR); c0=out[d:d+len(c)].copy(); env=np.ones(len(c)); env[:f]=ramp; env[-f:]=ramp[::-1]
        out[d:d+len(c)]=c*env+c0*(1-env); segs.append((s,e,pos,li))
        pos+=(e-s)+(INNER if ri<len(runs)-1 else LINE)
end=pos-LINE+TAIL; out=out[:int(end*SR)]
cuts=[0]+[round((s-0.28)*30)/30 for s in scenes[1:]]+[round(end*30)/30]
k=0; W=[]
for li,n in enumerate(counts):
    row=[]; prev=cuts[li]
    for w,s,e,p in words[k:k+n]:
        runs=L[li]; t=s
        if not any(r[0]-.06<=t<=r[1] for r in runs):
            nxt=[r[0] for r in runs if r[0]>=t]; t=nxt[0] if nxt else t
        c=[g for g in segs if g[3]==li]; b=min(c,key=lambda g:max(g[0]-t,0,t-g[1]))
        t=max(b[2]+min(max(t-b[0],0),b[1]-b[0]),prev); prev=t+.03; row.append([w,round(t-cuts[li],3)])
    W.append(row); k+=n
json.dump({'cuts':cuts,'words':W,'segs':segs},open('/home/claude/noir/timing.json','w'))
w=wave.open('/home/claude/noir/voice.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(out,-1,1)*32767).astype(np.int16).tobytes()); w.close()
print('end',round(end,2),'cuts',[round(c,2) for c in cuts])
for i,r in enumerate(W): print(i+1,' '.join(f'{x}@{t:.2f}' for x,t in r))
