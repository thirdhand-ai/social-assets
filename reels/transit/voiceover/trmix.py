import numpy as np, soundfile as sf, subprocess, sys, json
pick=dict(a.split('=') for a in sys.argv[2:]); tag=sys.argv[1]
keys=["1","2","3","4","5","6","7a","7b"]
gaps={"1":.5,"2":.5,"3":.5,"4":.5,"5":.5,"6":.55,"7a":.4,"7b":0}
files={"5":"tr_"+pick.get("5","5a")+".wav","7b":"tr_"+pick.get("7b","7ba")+".wav","1":"tr2_"+pick.get("1","1a")+".wav","3":"tr2_"+pick.get("3","3a")+".wav","6":"tr2_"+pick.get("6","6a")+".wav"}
def prep(f):
    w,sr=sf.read(f)
    if w.ndim>1:w=w.mean(1)
    i=np.where(np.abs(w)>0.01*np.abs(w).max())[0]; w=w[max(i[0]-int(.02*sr),0):i[-1]+int(.03*sr)]
    n=int(.015*sr); w[:n]*=np.linspace(0,1,n); w[-n:]*=np.linspace(1,0,n); return w,sr
out=[];t=0;T={}
for k in keys:
    w,sr=prep(files.get(k,f"tr_{k}.wav")); T[k]={"start":t,"end":t+len(w)/sr}; t+=len(w)/sr+gaps[k]; out+=[w,np.zeros(int(gaps[k]*sr))]
T["total"]=T["7b"]["end"]; json.dump(T,open(f"tr_timing_{tag}.json","w"))
a=np.concatenate(out); a=a/np.abs(a).max()*.9; sf.write(f"tr_raw_{tag}.wav",a,sr)
subprocess.run(f"ffmpeg -y -loglevel error -i tr_raw_{tag}.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 tr_voiceover_{tag}.wav && ffmpeg -y -loglevel error -i tr_voiceover_{tag}.wav -b:a 192k /mnt/user-data/outputs/tr_voiceover_{tag}.mp3",shell=True,check=True)
print(T["total"])
