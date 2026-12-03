import torch,librosa,sys
p=torch.hub.load("SpeechMOS","utmos22_strong",source="local",trust_repo=True)
for f in sys.argv[1:]:
    w,sr=librosa.load(f,sr=None,mono=True)
    print(f, round(float(p(torch.from_numpy(w).unsqueeze(0),sr)),3))
