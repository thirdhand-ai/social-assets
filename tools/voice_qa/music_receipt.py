exec(open('/tmp/music_common.py').read())
bpm=84; beat=60/bpm
prog=[[50,57,60,64],[43,53,59,64],[48,55,59,64],[45,55,59,64]]   # Dm9, G13, Cmaj9, A7-ish: smooth deadpan lounge
mel=[[72,74,76,72],[71,72,74,71],[67,72,76,74],[73,72,69,67]]
bar=0; t=0.0
while t<TOTAL+1:
    ch=prog[bar%4]; ml=mel[bar%4]
    for m in ch[1:]: add(pad(f(m+12),4*beat+0.4),t,0.13)
    for j,m in enumerate(ch): add(ep(f(m+12),1.6),t+0.02*j,0.15)
    for b in range(4):
        tt=t+b*beat
        add(pluck(f(ch[0]-12+(0 if b%2==0 else 7)),0.6,0.3),tt,0.50)
        add(hat(0.06),tt+beat*0.5,0.09)
        if b in (1,3): add(ep(f(ml[b]+12),1.0),tt+beat*0.5,0.12)
    t+=4*beat; bar+=1
for s_,c in cuts.items():
    if s_>1: bell(max(c,0),0.12,2093)
