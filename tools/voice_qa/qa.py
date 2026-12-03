import sys,numpy as np,parselmouth
from resemblyzer import VoiceEncoder,preprocess_wav
from faster_whisper import WhisperModel
enc=VoiceEncoder(); ref=enc.embed_utterance(preprocess_wav('refB.wav'))
wm=WhisperModel('tiny.en',device='cpu',compute_type='int8')
def run(f):
    sim=float(np.dot(ref,enc.embed_utterance(preprocess_wav(f))))
    s=parselmouth.Sound(f); pit=s.to_pitch_ac(time_step=0.01,pitch_floor=75,pitch_ceiling=300,voicing_threshold=0.55,octave_jump_cost=0.9); f0=pit.selected_array['frequency']; f0=f0[f0>0]
    st=12*np.log2(f0/np.median(f0)); 
    it=s.to_intensity(time_step=0.01); iv=it.values[0]; 
    segs,_=wm.transcribe(__import__('librosa').load(f,sr=16000)[0],word_timestamps=True,language='en'); ws=[w for sg in segs for w in sg.words]
    thr=np.percentile(iv,95)-30; xs=it.xs(); sil=iv<thr; runs=[];i=0
    while i<len(sil):
        if sil[i]:
            j=i
            while j<len(sil) and sil[j]: j+=1
            runs.append((round(xs[i],2),round(xs[j-1]-xs[i],2))); i=j
        else: i+=1
    lead=runs[0][1] if runs and runs[0][0]<0.05 else 0
    mid=[r for r in runs if r[0]>0.1 and r[0]+r[1]<xs[-1]-0.1 and r[1]>=0.2]
    gaps=[(ws[i].word.strip(),round(ws[i+1].start-ws[i].end,2)) for i in range(len(ws)-1) if ws[i+1].start-ws[i].end>0.15]
    # prominence per word: max intensity + pitch peak relative
    best=None;bs=-9
    pt=pit.xs()
    for w in ws:
        m=(it.xs()>=w.start)&(it.xs()<=w.end); 
        if not m.any(): continue
        e=iv[m].max()-np.median(iv)
        pm=(pt>=w.start)&(pt<=w.end); pf=pit.selected_array['frequency'][pm]; pf=pf[pf>0]
        p=12*np.log2(pf.max()/np.median(f0)) if len(pf) else 0
        sc=e/6+p/4+(w.end-w.start)*2
        if sc>bs: bs=sc;best=w.word.strip()
    return dict(mid_pauses=mid,lead_sil=round(lead,2),sim=round(sim,3),f0std_st=round(float(st.std()),2),f0range_st=round(float(np.percentile(st,95)-np.percentile(st,5)),1),dur=round(s.duration,2),stress=best,text=' '.join(w.word.strip() for w in ws))
for f in sys.argv[1:]: print(f,run(f))
