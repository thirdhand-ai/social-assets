import torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.bfloat16)
rt = open("refB.txt").read().strip()
L = {
 "1":"You want a new website... Here's what happens next.",
 "2":"First... discovery. I learn your business, and what you actually need.",
 "3":"Then... we gather your photos... services... and details.",
 "4":"I design and build it... and you tell me what to change.",
 "5a":"We launch!",
 "5b":"We launch.",
 "6":"Then Third Hand Care... keeps it looked after.",
 "7a":"Ready for stop one?",
 "7ba":"Send me a DM.",
 "7bb":"Send me a DM!",
 "7bc":"Just send me a DM.",
}
for k,t in L.items():
    w,sr = m.generate_voice_clone(text=t, language="English", ref_audio="refB.wav", ref_text=rt)
    sf.write(f"tr_{k}.wav", w[0], sr); print(k, flush=True)
print("ALL DONE", flush=True)
