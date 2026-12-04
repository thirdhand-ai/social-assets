import base64, pathlib, subprocess, sys
from playwright.sync_api import sync_playwright
from PIL import Image
R=pathlib.Path('/home/claude/thirdhand-ai/social-assets/reels'); N=pathlib.Path('/tmp/hk/n/node_modules/@fontsource')
def ff(fam,pkg,w): b=base64.b64encode((N/pkg/f'files/{pkg}-latin-{w}-normal.woff2').read_bytes()).decode(); return f"@font-face{{font-family:{fam};font-weight:{w};src:url(data:font/woff2;base64,{b})}}"
css=ff('OS','oswald',700)+ff('BG','bangers',400)+ff('BC','barlow-condensed',800)+ff('CN','comic-neue',700)+ff('SE','special-elite',400)+ff('BN','bebas-neue',400)+ff('PF','playfair-display',800)
def d(x,y,w,h,st,inner=''): return f"<div style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;box-sizing:border-box;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;{st}'>{inner}</div>"

def ov(n): return R/n
def recipe(k):
    gh="background-color:#f6e6d0;background-image:repeating-linear-gradient(0deg,rgba(196,72,52,.30) 0 60px,transparent 60px 120px),repeating-linear-gradient(90deg,rgba(196,72,52,.30) 0 60px,transparent 60px 120px)"
    h=d(0,0,1080,1920,gh)
    h+=d(60,170,960,470,"background:#fffaf0;border-radius:30px;border-top:44px solid #c4342b;box-shadow:0 18px 40px rgba(60,20,10,.3);font-family:PF;color:#2b1a14;font-size:98px;line-height:1.12","<div>Need a website?<br><span style='color:#c4342b'>What do you<br>even send?</span></div>")
    rows=(('Photos','Your work, space, or team'),('Services','And prices, if you share them'),('Hours + contact','Phone, email, area you cover'),('Logo + colors','If you have them'))
    for i,(a,b_) in enumerate(rows):
        y=700+i*275; on=k>i
        tick="<span style='color:#2f8a54;font-size:90px;font-family:sans-serif'>✓</span>" if on else ''
        h+=d(60,y,960,245,"background:#fffaf0;border-radius:26px;box-shadow:0 12px 28px rgba(60,20,10,.25);flex-direction:row;justify-content:flex-start;color:#2b1a14",
          f"<div style='width:180px;font-family:PF;font-size:110px;color:#c4342b'>{i+1}</div><div style='width:620px;text-align:left'><div style='font-family:PF;font-size:70px'>{a}</div><div style='font-family:CN;font-size:44px;margin-top:6px'>{b_}</div></div><div style='width:100px;height:100px;border:6px solid #2b1a14;border-radius:16px;display:flex;align-items:center;justify-content:center'>{tick}</div>")
    return h
def receipt(k):
    h=d(0,0,1080,1920,"background:radial-gradient(circle at 50% 35%,#3d4650,#232930)")
    h+=d(60,160,960,470,"background:#0f1317;border-radius:30px;border:4px solid #59636e;font-family:SE;color:#fff;font-size:92px;line-height:1.2","<div>What does a<br>website <span style='color:#ffd23f'>actually</span><br>cost?</div>")
    h+=d(100,690,880,1150,"background:#fbfaf5;box-shadow:0 24px 60px rgba(0,0,0,.5)")
    h+=d(100,715,880,140,"font-family:SE;color:#161616;font-size:64px","<div>THIRD HAND AI<div style='font-size:36px;color:#555'>WEBSITE PRICE LIST</div></div>")
    for i,(a,p_) in enumerate((('STARTER','up to 3 pages'),('GROWTH','up to 6 pages'),('PREMIUM','up to 10 pages'))):
        y=890+i*255; hi='background:#fff2c2;' if k==i else ''
        h+=d(130,y,820,235,f"{hi}border-top:5px dashed #9a9a94;flex-direction:row;justify-content:space-between;padding:0 24px;font-family:SE;color:#161616",
          f"<div style='text-align:left'><div style='font-size:74px'>{a}</div><div style='font-size:42px;color:#555'>{p_}</div></div><div style='font-size:92px;color:#c4342b'>$???</div>")
    h+=d(130,1665,820,140,"border-top:5px dashed #9a9a94;font-family:SE;font-size:46px;color:#161616","<div>STARTING PRICES<div style='font-size:34px;color:#555'>shown in this video</div></div>")
    return h
def slow(k):
    h=d(60,170,960,570,"background:#5b3420;border:12px solid #3b2013;border-radius:22px;box-shadow:0 18px 40px rgba(40,15,0,.45);font-family:PF;color:#fff3d6;font-size:104px;line-height:1.14","<div>Is your website<br><span style='color:#ffc145'>too slow for<br>customers?</span></div>")
    pct=[8,19,27,33,36,37,37,37][k]
    h+=d(60,1270,960,540,"background:#fff3d6;border:12px solid #3b2013;border-radius:22px;box-shadow:0 18px 40px rgba(40,15,0,.45)")
    h+=d(90,1310,900,150,"font-family:PF;font-size:88px;color:#3b2013","Still loading"+'.'*(1+k%3))
    h+=d(130,1500,820,100,"border:8px solid #3b2013;border-radius:50px;overflow:hidden;align-items:flex-start;background:#fff",f"<div style='width:{pct}%;height:100%;background:#d9453b'></div>")
    h+=d(90,1630,900,140,"font-family:BC;font-size:70px;color:#3b2013;text-transform:uppercase","Your customer is waiting")
    return h
def space(k):
    h=d(60,210,960,500,"background:#0b1033;border:5px solid #5ce1e6;border-radius:30px;font-family:BC;color:#fff3d6;font-size:128px;line-height:1.06;text-transform:uppercase","<div>Who's reading<br><span style='color:#ffc145'>your contact<br>form?</span></div>")
    h+=d(60,1260,960,580,"background:#f4f1ea;border-radius:34px;box-shadow:0 18px 50px rgba(0,0,0,.5)")
    h+=d(110,1290,860,70,"align-items:flex-start;font-family:BC;font-size:56px;color:#232849","CONTACT FORM (EXAMPLE)")
    h+=d(110,1385,860,150,"background:#fff;border:4px solid #c9c4de;border-radius:18px;align-items:flex-start;padding-left:30px;font-family:CN;font-size:58px;color:#232849","\"Can I get a quote?\"")
    h+=d(110,1560,860,100,"background:#1a845c;border-radius:50px;font-family:BC;font-size:54px;color:#fff","SENT 9:14 PM ✓")
    h+=d(110,1690,860,110,"font-family:BC;font-size:64px;color:#ff5a5f","REPLY: waiting"+'.'*(1+k%3))
    return h
def missed(k):
    h=d(50,250,980,470,"background:#0e2350;border-top:20px solid #e63946;border-radius:30px;box-shadow:0 16px 36px rgba(0,0,0,.35);font-family:BC;color:#fff;font-size:136px;line-height:1.05;text-transform:uppercase","<div>Missing calls<br><span style='color:#ffd23f'>after 5 PM?</span></div>")
    n=min(3,k+1)
    h+=d(50,1335,980,228,"background:#fff8e7;border-left:28px solid #e63946;border-radius:22px;box-shadow:0 12px 30px rgba(0,0,0,.3);font-family:BC;color:#1b1f33",
      f"<div style='font-size:86px;color:#e63946'>{n} MISSED CALL{'S' if n>1 else ''}</div><div style='font-size:52px'>"+['5:58 PM','5:58 PM · 6:12 PM','5:58 PM · 6:12 PM · 7:40 PM'][n-1]+" (example)</div>")
    return h
cfg={'recipe-card':(recipe,3.264,0.6,lambda t:min(4,int(t/0.5)),5,'video.mp4',0.15),
     'price-receipt':(receipt,4.208,0.6,lambda t:min(2,int(t/1.2)),3,'video.mp4',0.15),
     'slowest-site':(slow,5.93,0.6,lambda t:min(7,int(t/0.65)),8,'voiced/video.mp4',0.35),
     'lost-in-space':(space,4.62,0.6,lambda t:int(t/0.5)%3,3,'voiced/video.mp4',0.35),
     'missed-call-forecast':(missed,4.9,0.6,lambda t:min(2,int(t/1.3)),3,'voiced/video.mp4',0.35)}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); pg=b.new_page(viewport={'width':1080,'height':1920})
    for n,(fn,cut,tr,st,K,rel,fd) in cfg.items():
        for k in range(K):
            pg.set_content(f"<style>{css}body{{margin:0;background:transparent;width:1080px;height:1920px;overflow:hidden}}</style>{fn(k)}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(250)
            pg.screenshot(path=f'{n}-{k}.png',omit_background=True)
    b.close()
for n,(fn,cut,tr,st,K,rel,fd) in cfg.items():
    S=[Image.open(f'{n}-{k}.png').convert('RGBA') for k in range(K)]
    src=str(R/n/rel); out=f'/mnt/user-data/outputs/hooks/{n}_newopen.mp4'
    rd=subprocess.Popen(['ffmpeg','-v','error','-i',src,'-vf','scale=in_color_matrix=bt709,format=rgb24','-r','30','-f','rawvideo','-'],stdout=subprocess.PIPE)
    wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-ss',str(tr),'-i',src,'-map','0:v','-map','1:a','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','21','-preset','medium','-c:a','aac','-b:a','160k','-af','afade=t=in:d=0.03,apad','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    i=0
    while True:
        buf=rd.stdout.read(1080*1920*3)
        if len(buf)<1080*1920*3: break
        t=i/30; i+=1
        if t<tr-1e-6: continue
        if t<cut+fd:
            fr=Image.frombytes('RGB',(1080,1920),buf).convert('RGBA')
            ov=S[st(t-tr)]
            if t>=cut:
                a=1-(t-cut)/fd; ov=ov.copy(); ov.putalpha(ov.getchannel('A').point(lambda v:int(v*a)))
            fr.alpha_composite(ov); wr.stdin.write(fr.convert('RGB').tobytes())
        else: wr.stdin.write(buf)
    wr.stdin.close(); assert wr.wait()==0
    for j,t in enumerate((0,cut-tr-0.3,cut-tr+0.8)): subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',out,'-frames:v','1',f'{n}-c{j}.png'],check=True)
    Image.open(f'{n}-c0.png').save(f'/mnt/user-data/outputs/hooks/{n}_first_screen.png')
    print(n,subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',out]).decode())

names=list(cfg)
W=Image.new('RGB',(5*370+10,3*650+10),(60,200,60))
for i,n in enumerate(names):
    for j in range(3): W.paste(Image.open(f'{n}-c{j}.png').resize((360,640)),(10+i*370,10+j*650))
W.resize((1500,1590)).save('check.jpg')
a=Image.new('RGB',(5*420+60,760),(255,255,255))
for i,n in enumerate(names): a.paste(Image.open(f'{n}-c0.png').resize((420,747)),(10+i*430,7))
a.resize((1800,650)).save('/mnt/user-data/outputs/hooks/next_five_first_screens.jpg',quality=90)
