import numpy as np, soundfile as sf, subprocess, sys, json
tag=sys.argv[1]; pick=dict(a.split('=') for a in sys.argv[2:])
keys=["1","2","3","4","5","6","7"]
gaps={"1":.5,"2":.5,"3":.5,"4":.5,"5":.55,"6":.4,"7":0}
def f(k): return "cm_"+k+pick.get(k,{"1":"1a","2":"2","3":"3","4":"4","5":"5a","6":"6a","7":"7a"}[k])[len(k):]+".wav" if False else "cm_"+pick.get(k,{"1":"1a","2":"2","3":"3","4":"4","5":"5a","6":"6a","7":"7a"}[k])+".wav"
def prep(fn):
    w,sr=sf.read(fn)
    if w.ndim>1:w=w.mean(1)
    i=np.where(np.abs(w)>0.01*np.abs(w).max())[0]; w=w[max(i[0]-int(.02*sr),0):i[-1]+int(.03*sr)]
    n=int(.015*sr); w[:n]*=np.linspace(0,1,n); w[-n:]*=np.linspace(1,0,n); return w,sr
out=[];t=0;T={}
for k in keys:
    w,sr=prep(f(k)); T[k]={"start":t,"end":t+len(w)/sr}; t+=len(w)/sr+gaps[k]; out+=[w,np.zeros(int(gaps[k]*sr))]
T["total"]=T["7"]["end"]; json.dump(T,open(f"cm_timing_{tag}.json","w"))
a=np.concatenate(out); a=a/np.abs(a).max()*.9; sf.write(f"cm_raw_{tag}.wav",a,sr)
subprocess.run(f"ffmpeg -y -loglevel error -i cm_raw_{tag}.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 cm_voiceover_{tag}.wav && ffmpeg -y -loglevel error -i cm_voiceover_{tag}.wav -b:a 192k /mnt/user-data/outputs/cm_voiceover_{tag}.mp3",shell=True,check=True)
print(T["total"])
