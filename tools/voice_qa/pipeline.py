import sys, json, glob, os, re, difflib, numpy as np, soundfile as sf, librosa, torch, subprocess, parselmouth
from resemblyzer import VoiceEncoder, preprocess_wav
from faster_whisper import WhisperModel
R = json.load(open("batch_lines.json"))
SCENEMAP = {"recipe-card": {"1":1,"2":2,"3":3,"4":4,"5":5,"6":6,"7":6},
            "price-receipt": {"1":1,"2":2,"3":3,"4":4,"5":5,"6":6,"7":6}}
for r in ("lost-in-space","slowest-site","missed-call-forecast","one-page-per-service","gift-cards","pay-link","shop-with-no-story","speak-customer"):
    SCENEMAP[r] = {"1":1,"2":2,"3":3,"4":4,"5":5,"6":6,"7":7,"8":7}
LEAD = 0.7
enc = VoiceEncoder(); ref = enc.embed_utterance(preprocess_wav('refB.wav'))
wm = WhisperModel('tiny.en', device='cpu', compute_type='int8')
mos = torch.hub.load("/tmp/work/SpeechMOS", "utmos22_strong", source="local", trust_repo=True)
NUM={'one':'1','two':'2','three':'3','four':'4','five':'5','six':'6','seven':'7','eight':'8','nine':'9','ten':'10'}
def norm(s):
    s = s.lower().replace(',', '').replace('$', '')
    for k, v in (('fifteen hundred','1500'),('nine hundred','900'),('five hundred','500')): s = s.replace(k, v)
    s = s.replace(' dollars', '')
    return [NUM.get(w, w) for w in re.findall(r"[a-z0-9']+", s)]
def score(fn, text):
    w, sr = librosa.load(fn, sr=None, mono=True)
    u = float(mos(torch.from_numpy(w).unsqueeze(0), sr))
    sim = float(np.dot(ref, enc.embed_utterance(preprocess_wav(fn))))
    segs, _ = wm.transcribe(librosa.resample(w, orig_sr=sr, target_sr=16000), language='en')
    hyp = ' '.join(s.text for s in segs)
    a, b = norm(text), norm(hyp)
    ratio = difflib.SequenceMatcher(None, a, b).ratio()
    snd = parselmouth.Sound(fn); it = snd.to_intensity(time_step=0.01); iv = it.values[0]; xs = it.xs()
    sil = iv < np.percentile(iv, 95) - 30; runs = []; i = 0
    while i < len(sil):
        if sil[i]:
            j = i
            while j < len(sil) and sil[j]: j += 1
            if xs[i] > 0.1 and xs[j-1] < xs[-1] - 0.1 and xs[j-1]-xs[i] >= 0.2: runs.append(round(xs[j-1]-xs[i], 2))
            i = j
        else: i += 1
    return dict(utmos=round(u,3), sim=round(sim,3), match=round(ratio,3), hyp=hyp.strip(), pauses=runs, dur=round(snd.duration,2))
def run_reel(reel):
    out = {}
    for key, variants in R[reel].items():
        cands = []
        for vi, (text, n) in enumerate(variants):
            for tk in range(n):
                fn = f"vo/{reel}_{key}{'abc'[vi]}_{tk+1}.wav"
                if not os.path.exists(fn): continue
                s = score(fn, text); s.update(file=fn, text=text, variant='abc'[vi]); cands.append(s)
        for c in cands:
            c['ok'] = c['utmos'] >= 3.3 and c['sim'] >= 0.75 and c['match'] >= 0.8
            c['rank'] = c['utmos'] + (0.1 if c['variant']=='a' else 0)
        good = sorted([c for c in cands if c['ok']], key=lambda c: -c['rank'])
        pool = good or sorted(cands, key=lambda c: -c['rank'])
        out[key] = dict(cands=cands, pick=pool[0]['file'], flag=('no take passed QA' if not good else ('close call' if len(good) > 1 and good[0]['rank']-good[1]['rank'] < 0.15 and good[0]['variant']!=good[1]['variant'] else '')),
                        alt=(next((c['file'] for c in pool[1:] if c['variant']!=pool[0]['variant']), pool[1]['file'] if len(pool)>1 else None)))
    json.dump(out, open(f"qa_{reel}.json","w"), indent=1)
    return out
def mix(reel, qa, picks=None, tag="v1", gaps=(0.5, 0.22)):
    sm = SCENEMAP[reel]; keys = sorted(qa, key=int); parts = []; t = LEAD; T = {}; sr0 = None
    segs = [np.zeros(int(LEAD*24000))]
    for idx, k in enumerate(keys):
        fn = (picks or {}).get(k) or qa[k]['pick']
        w, sr = sf.read(fn); w = w.mean(1) if w.ndim > 1 else w; sr0 = sr
        i = np.where(np.abs(w) > 0.01*np.abs(w).max())[0]; w = w[max(i[0]-int(.02*sr),0):i[-1]+int(.03*sr)]
        n = int(.015*sr); w = w.copy(); w[:n] *= np.linspace(0,1,n); w[-n:] *= np.linspace(1,0,n)
        T[k] = dict(start=t, end=t+len(w)/sr, scene=sm[k]); segs.append(w); t += len(w)/sr
        nxt = keys[idx+1] if idx+1 < len(keys) else None
        g = 0 if nxt is None else (gaps[0] if sm[nxt] != sm[k] else gaps[1])
        segs.append(np.zeros(int(g*sr))); t += g
    segs[0] = np.zeros(int(LEAD*sr0))
    a = np.concatenate(segs); a = a/np.abs(a).max()*.9
    sf.write(f"vo/{reel}_raw_{tag}.wav", a, sr0)
    subprocess.run(f"ffmpeg -y -loglevel error -i vo/{reel}_raw_{tag}.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 vo/{reel}_voiceover_{tag}.wav", shell=True, check=True)
    T["total"] = T[keys[-1]]["end"]
    json.dump(T, open(f"vo/{reel}_timing_{tag}.json","w"))
    return T
if __name__ == "__main__":
    for reel in sys.argv[1:]:
        qa = run_reel(reel); T = mix(reel, qa)
        print(reel, round(T["total"],2), {k: (v['flag'] or 'ok') for k,v in qa.items()}, flush=True)
