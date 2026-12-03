import torch, soundfile as sf, json, sys, os
from qwen_tts import Qwen3TTSModel
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.bfloat16)
rt = open("refB.txt").read().strip()
R = json.load(open("batch_lines.json"))
only = sys.argv[1:] 
for reel, keys in R.items():
    if only and reel not in only: continue
    for key, variants in keys.items():
        for vi, (text, ntake) in enumerate(variants):
            for tk in range(ntake):
                fn = f"vo/{reel}_{key}{'abc'[vi]}_{tk+1}.wav"
                if os.path.exists(fn): continue
                w, sr = m.generate_voice_clone(text=text, language="English", ref_audio="refB.wav", ref_text=rt)
                sf.write(fn, w[0], sr); print(fn, flush=True)
print("ALL DONE", flush=True)
