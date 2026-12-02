import time, torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.bfloat16)
rt = open("refB.txt").read().strip()
lines = {
 "1":"Here we observe... the local customer. In her natural habitat.",
 "2":"She's HUNGRY. She's found your website.",
 "3":"She looks for three things... what you sell... where you are... and how to reach you.",
 "4":"She can't find them. Watch closely.",
 "5":"She's GONE. Straight to the next website.",
 "6":"But put the answers up front... and she STAYS.",
 "7a":"Want your site to keep them?",
 "7b":"Send me a DM.",
}
for k,t in lines.items():
    s=time.time()
    w,sr = m.generate_voice_clone(text=t, language="English", ref_audio="refB.wav", ref_text=rt)
    sf.write(f"lc_{k}.wav", w[0], sr); print(k, round(time.time()-s), flush=True)
print("ALL DONE", flush=True)
