exec(open('/tmp/music_common.py').read())
bpm=100; beat=60/bpm
prog=[[48,55,64,67],[45,52,60,64],[41,48,57,65],[43,50,59,62]]   # C, Am, F, G (open voicings)
arp=[[0,1,2,3,2,1,2,1],[0,1,2,3,2,1,2,1],[0,1,2,3,2,1,2,3],[0,1,2,3,2,1,0,1]]
bar=0; t=0.0
while t<TOTAL+1:
    ch=prog[bar%4]
    for m in ch[1:]: add(pad(f(m+12),4*beat+0.4),t,0.10)
    for i,ix in enumerate(arp[bar%4]):
        add(pluck(f(ch[ix]+12),0.7,0.8),t+i*beat/2,0.30 if i%4 else 0.38)
    add(pluck(f(ch[0]-12),0.9,0.3),t,0.40); add(pluck(f(ch[0]-5),0.9,0.3),t+2*beat,0.30)
    for b in range(8): add(hat(0.04),t+b*beat/2+(beat/4 if b%2 else 0),0.05)
    t+=4*beat; bar+=1
for s_,c in cuts.items():
    if s_>1: bell(max(c,0),0.14,1319)
