import torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.bfloat16)
rt = open("refB.txt").read().strip()
L = {
 "1a":"So you want a new website? Here's what happens next.",
 "1b":"So, you want a new website? Here's what happens next.",
 "3a":"Then we gather your photos, services... and details.",
 "3b":"Then we gather your photos, services... and your details.",
 "6a":"Then Third Hand Care keeps it looked after.",
 "6b":"Then, Third Hand Care keeps it looked after.",
}
for k,t in L.items():
    w,sr = m.generate_voice_clone(text=t, language="English", ref_audio="refB.wav", ref_text=rt)
    sf.write(f"tr2_{k}.wav", w[0], sr); print(k, flush=True)
print("ALL DONE", flush=True)
