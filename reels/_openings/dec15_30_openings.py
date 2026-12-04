import base64, pathlib, subprocess, sys
from playwright.sync_api import sync_playwright
from PIL import Image
U=pathlib.Path('/mnt/user-data/uploads/Downloads'); N=pathlib.Path('/tmp/hk/n/node_modules/@fontsource'); O=pathlib.Path('/mnt/user-data/outputs/covers')
def ff(fam,pkg,w): b=base64.b64encode((N/pkg/f'files/{pkg}-latin-{w}-normal.woff2').read_bytes()).decode(); return f"@font-face{{font-family:{fam};font-weight:{w};src:url(data:font/woff2;base64,{b})}}"
css=ff('OS','oswald',700)+ff('BG','bangers',400)+ff('BC','barlow-condensed',800)+ff('CN','comic-neue',700)+ff('SE','special-elite',400)+ff('BN','bebas-neue',400)+ff('PF','playfair-display',800)
def d(x,y,w,h,st,inner=''): return f"<div style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;box-sizing:border-box;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;{st}'>{inner}</div>"
def speak():
    h=d(40,90,1000,640,"background:#ffd24a;border:8px solid #2b2840;border-radius:40px;box-shadow:0 18px 40px rgba(10,5,40,.45);font-family:BC;color:#221f38;font-size:138px;line-height:1.04;text-transform:uppercase","<div>Does your website<br><span style='color:#1c5fc4'>talk like your<br>customers?</span></div>")
    h+=d(20,1450,1040,435,"background:#fdf5e2;border-radius:34px;box-shadow:0 14px 34px rgba(10,5,40,.4)")
    h+=d(80,1480,920,60,"font-family:BC;font-size:46px;color:#6a6486","EXAMPLE")
    h+=d(80,1550,920,130,"font-family:BC;font-size:58px;color:#6a6486","<div>Your site says<div style='font-size:70px;color:#221f38;text-decoration:line-through;text-decoration-color:#d9453b;text-decoration-thickness:5px'>\"Residential plumbing solutions\"</div></div>")
    h+=d(80,1710,920,140,"font-family:BC;font-size:58px;color:#6a6486","<div>They search<div style='font-size:78px;color:#1c5fc4'>\"fix leaky faucet\"</div></div>")
    return h
def shop():
    return d(75,95,930,500,"background:#123a7c;border:8px solid #e6bd62;border-radius:30px;box-shadow:0 18px 40px rgba(0,0,0,.45);font-family:PF;color:#fff3d6;font-size:92px;line-height:1.17","<div>Does your<br>About page say<br><span style='color:#ffc94d'>who you are?</span></div>")
def extra():
    return d(30,408,1020,428,"background:#efe6cf;border-bottom:6px solid #2b241a;font-family:PF;color:#15110b;font-size:100px;line-height:1.13","<div>Are your<br><span style='color:#b8231a'>holiday hours</span><br>right online?</div>")
def science():
    h=d(310,590,740,285,"background:#fffdf4;border:7px solid #1f5fbf;border-radius:18px;font-family:CN;color:#1d2540;font-size:66px;line-height:1.2","<div>4 quick tests<br><span style='color:#1f5fbf'>2 minutes each</span></div>")
    h+=d(40,85,1000,505,"background:#1f5fbf;border:10px solid #ffc93c;border-radius:36px;box-shadow:0 18px 40px rgba(30,20,0,.35);font-family:BC;color:#fff;font-size:150px;line-height:1.04;text-transform:uppercase","<div>Is your website<br><span style='color:#ffd54a'>actually working?</span></div>").replace('font-size:150px','font-size:132px')
    h+=d(50,1300,980,215,"background:#fffdf4;border-radius:24px;box-shadow:0 12px 28px rgba(60,35,0,.3);font-family:CN;color:#1d2540;font-size:60px;line-height:1.2","<div>Try these on your site,<br><span style='color:#1f5fbf'>science fair style.</span></div>")
    return h
def real():
    return d(40,85,1000,680,"background:#173e52;border:10px solid #e8643c;border-radius:36px;box-shadow:0 18px 40px rgba(20,30,40,.35);font-family:BC;color:#fff6e3;font-size:142px;line-height:1.05;text-transform:uppercase","<div>Are stock photos<br><span style='color:#ffc24a'>keeping customers<br>away?</span></div>").replace('font-size:142px','font-size:122px')
def score():
    h=d(125,300,830,850,"background:#0d0a2c;border:6px solid #35e4ff;border-radius:36px;box-shadow:0 0 40px rgba(53,228,255,.5);font-family:BC;color:#fff;font-size:132px;line-height:1.06;text-transform:uppercase","<div>When did<br>you last<br><span style='color:#ff6fc1'>check your</span><br><span style='color:#ffe27a'>website?</span></div>")
    h+=d(118,1165,844,245,"background:#fbf7ff;border:6px solid #35e4ff;border-radius:28px;font-family:BC;font-size:58px;line-height:1.15;color:#1c1648","<div>5 quick monthly chores<br><span style='color:#cf1f7a'>keep it working.</span></div>")
    return h
def secure():
    h=d(40,110,1000,690,"background:#f6f3ea;border:10px solid #8fdc4a;border-radius:36px;box-shadow:0 18px 50px rgba(0,0,0,.55)")
    h+=d(90,160,900,120,"background:#fff;border:4px solid #c9c4d8;border-radius:60px;flex-direction:row;font-family:BC;font-size:52px;color:#33304a","<span style='color:#d4302a;font-size:58px'>▲&nbsp;Not secure</span><span style='color:#aaa'>&nbsp;&nbsp;|&nbsp;&nbsp;</span>yourbusiness.com")
    h+=d(60,310,960,460,"font-family:BC;color:#1d1832;font-size:122px;line-height:1.06;text-transform:uppercase","<div>Does your<br>website say<br><span style='color:#d4302a'>\"Not secure\"?</span></div>")
    h+=d(50,1440,980,245,"background:#07060d;border:4px solid #6d6685;border-radius:22px;font-family:BC;font-size:66px;line-height:1.2;color:#fff","<div>That warning can<br><span style='color:#9be85a'>scare customers away.</span></div>")
    return h
# name: (overlay, source, overlay end in source seconds, lead trim, fade)
cfg={'speak-customer':(speak,'speak-customer_reel_v3',4.33,0.4,0.27),
 'shop-with-no-story':(shop,'shop-with-no-story_reel_v3',3.28,0.3,0.17),
 'extra-extra':(extra,'extra-extra_reel_v13',5.17,0.0,0.33),
 'sciencefair':(science,'sciencefair_reel_v5',5.73,0.4,0.33),
 'see-the-real-thing':(real,'see-the-real-thing_reel_v3',6.17,0.0,0.3),
 'keep-the-high-score':(score,'keep-the-high-score_reel_v1',4.27,0.2,0.3),
 'not-secure':(secure,'not-secure_reel_v2',6.30,0.0,0.35)}
only=sys.argv[1:] or list(cfg)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); pg=b.new_page(viewport={'width':1080,'height':1920})
    for n in only:
        pg.set_content(f"<style>{css}body{{margin:0;background:transparent;width:1080px;height:1920px;overflow:hidden}}</style>{cfg[n][0]()}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
        pg.screenshot(path=f'{n}.png',omit_background=True)
    b.close()
for n in only:
    fn,f,cut,tr,fd=cfg[n]; ov=Image.open(f'{n}.png').convert('RGBA'); src=str(U/(f+'.mp4')); out=str(O/f'{n}_newopen.mp4')
    rd=subprocess.Popen(['ffmpeg','-v','error','-i',src,'-vf','scale=in_color_matrix=bt709,format=rgb24','-r','30','-f','rawvideo','-'],stdout=subprocess.PIPE)
    wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-ss',str(tr),'-i',src,'-map','0:v','-map','1:a','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','21','-preset','medium','-c:a','aac','-b:a','160k','-af','afade=t=in:d=0.03,apad','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    i=0
    while True:
        buf=rd.stdout.read(1080*1920*3)
        if len(buf)<1080*1920*3: break
        t=i/30; i+=1
        if t<tr-1e-6: continue
        if t<cut+fd:
            fr=Image.frombytes('RGB',(1080,1920),buf).convert('RGBA'); o=ov
            if t>=cut:
                a=1-(t-cut)/fd; o=ov.copy(); o.putalpha(o.getchannel('A').point(lambda v:int(v*a)))
            fr.alpha_composite(o); wr.stdin.write(fr.convert('RGB').tobytes())
        else: wr.stdin.write(buf)
    wr.stdin.close(); assert wr.wait()==0
    for j,t in enumerate((0,cut-tr-0.2,cut-tr+fd/2,cut-tr+fd+0.2)): subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',out,'-frames:v','1',f'{n}-c{j}.png'],check=True)
    Image.open(f'{n}-c0.png').convert('RGB').save(O/f'{n}_cover.jpg',quality=93)
    print(n,subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',out]).decode().strip(),flush=True)
names=list(cfg)
if all(pathlib.Path(f'{n}-c0.png').exists() for n in names):
    W=Image.new('RGB',(7*310+10,4*545+10),(40,200,60))
    for i,n in enumerate(names):
        for j in range(4): W.paste(Image.open(f'{n}-c{j}.png').resize((300,533)),(10+i*310,10+j*545))
    W.save('check.jpg',quality=85)
    A=Image.new('RGB',(4*370+10,2*650+10),'white')
    for i,n in enumerate(names): A.paste(Image.open(f'{n}-c0.png').resize((360,640)),(10+(i%4)*370,10+(i//4)*650))
    A.save(O/'seven_new_openings.jpg',quality=90)
