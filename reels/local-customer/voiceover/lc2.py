import time, torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.bfloat16)
rt = open("refB.txt").read().strip()
v = {
 "2a":"She's hungry... She's found your website.",
 "2b":"She's so hungry. She's found your website.",
 "2c":"She's starving. She's found your website.",
 "5a":"She's gone... Straight to the next website.",
 "5b":"She is gone. Straight to the next website.",
 "5c":"She's gone! Straight to the next website.",
 "7ba":"Send me a DM.",
 "7bb":"Send me a DM!",
 "7bc":"Just send me a DM.",
}
for k,t in v.items():
    w,sr = m.generate_voice_clone(text=t, language="English", ref_audio="refB.wav", ref_text=rt)
    sf.write(f"lc2_{k}.wav", w[0], sr); print(k, flush=True)
print("ALL DONE", flush=True)
