import torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.bfloat16)
rt = open("refB.txt").read().strip()
L = {
 "1a":"You sent the quote... Then... silence.",
 "1b":"You sent the quote. And then... silence.",
 "2a":"You meant to follow up... Then you had walls to paint.",
 "2b":"You meant to follow up... but then you had walls to paint.",
 "3":"An automatic follow-up can check in for you.",
 "4":"When they reply, it stops... and you take over.",
 "5":"Same friendly words... on the schedule you choose.",
 "6":"Want your quotes followed up?",
 "7a":"Send me a DM!",
 "7b":"Send me a DM!",
}
for k,t in L.items():
    w,sr = m.generate_voice_clone(text=t, language="English", ref_audio="refB.wav", ref_text=rt)
    sf.write(f"wx_{k}.wav", w[0], sr); print(k, flush=True)
print("ALL DONE", flush=True)
