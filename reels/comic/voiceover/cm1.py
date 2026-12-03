import torch, soundfile as sf
from qwen_tts import Qwen3TTSModel
m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-Base", device_map="cpu", dtype=torch.bfloat16)
rt = open("refB.txt").read().strip()
L = {
 "1a":"You held Saturday for them... They never showed.",
 "1b":"You held Saturday for them... and they never showed.",
 "2":"A booking page can ask for a deposit... when they book.",
 "3":"It can ask your questions... before you ever meet.",
 "4":"And it can sync with your calendar... so times don't collide.",
 "5a":"You show up knowing who... what... and when.",
 "5b":"Now you show up knowing who, what, and when.",
 "6a":"Want a booking page like this?",
 "7a":"Send me a DM.",
 "7b":"Send me a DM!",
 "7c":"Just send me a DM.",
}
for k,t in L.items():
    w,sr = m.generate_voice_clone(text=t, language="English", ref_audio="refB.wav", ref_text=rt)
    sf.write(f"cm_{k}.wav", w[0], sr); print(k, flush=True)
print("ALL DONE", flush=True)
