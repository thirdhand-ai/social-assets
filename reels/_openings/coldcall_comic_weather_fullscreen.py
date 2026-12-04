import base64, pathlib, subprocess, sys
from playwright.sync_api import sync_playwright
from PIL import Image
R=pathlib.Path('/home/claude/thirdhand-ai/social-assets/reels'); N=pathlib.Path('/tmp/hk/n/node_modules/@fontsource')
def ff(fam,pkg,w): b=base64.b64encode((N/pkg/f'files/{pkg}-latin-{w}-normal.woff2').read_bytes()).decode(); return f"@font-face{{font-family:{fam};font-weight:{w};src:url(data:font/woff2;base64,{b})}}"
css=ff('OS','oswald',700)+ff('BG','bangers',400)+ff('BC','barlow-condensed',800)+ff('CN','comic-neue',700)+ff('SE','special-elite',400)+ff('BN','bebas-neue',400)
def d(x,y,w,h,st,inner=''): return f"<div style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;box-sizing:border-box;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;{st}'>{inner}</div>"
# ---- comic
def comic(k):
    h=d(40,40,1000,480,"background:#fff;border:12px solid #111;box-shadow:16px 16px 0 #111;font-family:BG;color:#111;font-size:128px;line-height:1.05","<div>NO-SHOWS COSTING<br>YOU <span style='color:#e3262b'>SATURDAYS?</span></div>")
    h+=d(40,1270,1000,590,"background:#fff;border:12px solid #111;box-shadow:16px 16px 0 #111")
    # calendar page
    h+=d(100,1325,440,480,"background:#fff;border:9px solid #111;border-radius:24px;overflow:hidden;justify-content:flex-start;font-family:BG;color:#111",
      "<div style='width:100%;background:#e3262b;color:#fff;font-size:76px;padding:14px 0;border-bottom:9px solid #111'>SATURDAY</div><div style='font-size:170px;line-height:1;margin-top:30px'>2:00</div><div style='font-family:CN;font-size:54px;margin-top:18px'>BOOKED</div>")
    if k>=1: h+=d(130,1590,390,140,"background:#ffd23f;border:9px solid #111;transform:rotate(-11deg);font-family:BG;font-size:92px;color:#e3262b","NO SHOW!")
    h+=d(575,1340,420,450,"font-family:BG;font-size:112px;line-height:1.08;color:#111","<div>YOU HELD<br>THE SLOT.<br><span style='color:#e3262b'>THEY NEVER<br>SHOWED.</span></div>")
    return h
# ---- cold call
def cold(k):
    h=d(60,190,960,540,"background:#0d0c0b;border:5px solid #e8dfc8;font-family:OS;color:#efe6cf;font-size:132px;line-height:1.12;text-transform:uppercase","<div>Are customers<br>calling a<br><span style='color:#e0383e'>dead number?</span></div>")
    h+=d(40,1150,1000,700,"background:#14110e;border:4px solid #6d6252;box-shadow:0 20px 60px rgba(0,0,0,.7)")
    h+=d(40,1165,1000,70,"font-family:SE;font-size:40px;color:#efe6d2;letter-spacing:3px","THE EVIDENCE (EXAMPLE NUMBERS)")
    for i,(a,t,num,rot) in enumerate((('A','Your website','(352) 555-0142',-1.2),('B','Your Facebook page','(352) 555-0187',1.0),('C','Your map listing','(352) 555-0119',-0.8))):
        y=1255+i*190
        ring='border:7px solid #d62436;' if k==i+1 else 'border:7px solid #efe6d2;'
        h+=d(80,y,920,168,f"background:#efe6d2;{ring}transform:rotate({rot}deg);flex-direction:row;justify-content:flex-start;color:#16130f",
          f"<div style='width:150px;font-family:BN;font-size:130px;color:#d62436'>{a}</div><div style='text-align:left'><div style='font-family:SE;font-size:44px'>{t}</div><div style='font-family:BN;font-size:88px;line-height:1;letter-spacing:4px'>{num}</div></div>")
    return h
# ---- weather
SUN="<svg width=90 height=90 viewBox='-50 -50 100 100'><g stroke='#ffd23f' stroke-width=8 stroke-linecap=round>"+''.join(f"<line x1=0 y1=-32 x2=0 y2=-44 transform='rotate({a})'/>" for a in range(0,360,45))+"</g><circle r=23 fill='#ffd23f'/></svg>"
def cl(c,fog=False): return f"<svg width=110 height=90 viewBox='0 0 110 90'><g fill='{c}'><circle cx=35 cy=42 r=20 /><circle cx=60 cy=30 r=27 /><circle cx=83 cy=45 r=18 /><rect x=33 y=40 width=52 height=23 /></g>"+("<g stroke='#d8e2f5' stroke-width=6 stroke-linecap=round><line x1=25 y1=73 x2=85 y2=73 /><line x1=38 y1=86 x2=72 y2=86 /></g>" if fog else '')+"</svg>"
def weather(k):
    h=d(0,150,1080,1770,"background:linear-gradient(#2368cc,#0a2a67)")
    h+=d(40,180,1000,500,"background:linear-gradient(#12336f,#081c46);border-radius:36px;border-top:18px solid #e0302a;font-family:BC;color:#fff;font-size:140px;line-height:1.02;text-transform:uppercase","<div>Sent a quote...<br><span style='color:#ffd23f'>and heard<br>nothing?</span></div>")
    h+=d(40,720,1000,1130,"background:rgba(8,28,76,.92);border-radius:34px;border:3px solid rgba(255,255,255,.2)")
    h+=d(40,720,1000,100,"background:#17316f;border-radius:34px 34px 0 0;font-family:BC;font-size:58px;color:#fff","7-DAY FORECAST")
    rows=[('MON',SUN,'Quote sent','✓'),('TUE',cl('#e8eef8'),'Silence','0 replies'),('WED',cl('#c4cfe4',True),'Silence','0 replies'),('THU',cl('#e8eef8'),'Still quiet','0 replies'),('FRI',cl('#c4cfe4',True),'Silence','0 replies'),('SAT',cl('#e8eef8'),'Silence','0 replies'),('SUN',cl('#c4cfe4',True),'Still quiet','0 replies')]
    for i,(day,ic,lab,val) in enumerate(rows):
        y=835+i*144
        hi='background:rgba(255,210,63,.16);' if i==k else ''
        col='#ffd23f' if i==0 else '#fff'
        v="<span style='display:inline-flex;width:76px;height:76px;border-radius:38px;background:#31c26b;align-items:center;justify-content:center;font-family:sans-serif;font-size:50px'>✓</span>" if i==0 else val
        h+=d(60,y,960,136,f"{hi}border-bottom:2px solid rgba(255,255,255,.14);border-radius:14px;flex-direction:row;justify-content:flex-start;font-family:BC;color:#fff;font-size:62px",
          f"<div style='width:170px;text-align:left;padding-left:22px'>{day}</div><div style='width:140px;display:flex;justify-content:center'>{ic}</div><div style='width:360px;text-align:left;padding-left:26px;color:{col}'>{lab}</div><div style='width:270px;text-align:right;padding-right:10px;font-size:52px'>{v}</div>")
    return h
# name: (fn, cut_orig, trim, state_fn(t_new))
cfg={'comic':(comic,2.815458+0.6,0.6,lambda t:int(t>=0.9),2),
     'cold-call':(cold,4.766667,0.2,lambda t:0 if t<1.2 else min(3,1+int((t-1.2)/1.0)),4),
     'weather':(weather,3.311625+0.6,0.6,lambda t:min(6,int(t/0.4)),7)}
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); pg=b.new_page(viewport={'width':1080,'height':1920})
    for n,(fn,cut,tr,st,K) in cfg.items():
        for k in range(K):
            pg.set_content(f"<style>{css}body{{margin:0;background:transparent;width:1080px;height:1920px;overflow:hidden}}</style>{fn(k)}"); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(250)
            pg.screenshot(path=f'{n}-{k}.png',omit_background=True)
    b.close()
for n,(fn,cut,tr,st,K) in cfg.items():
    S=[Image.open(f'{n}-{k}.png').convert('RGBA') for k in range(K)]
    src=str(R/n/'video.mp4'); out=f'/mnt/user-data/outputs/hooks/{n}_newopen.mp4'
    rd=subprocess.Popen(['ffmpeg','-v','error','-i',src,'-vf','scale=in_color_matrix=bt709,format=rgb24','-r','30','-f','rawvideo','-'],stdout=subprocess.PIPE)
    wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-ss',str(tr),'-i',src,'-map','0:v','-map','1:a','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','21','-preset','medium','-c:a','aac','-b:a','160k','-af','afade=t=in:d=0.03','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    i=0
    while True:
        buf=rd.stdout.read(1080*1920*3)
        if len(buf)<1080*1920*3: break
        t=i/30; i+=1
        if t<tr-1e-6: continue
        if t<cut+0.15:
            fr=Image.frombytes('RGB',(1080,1920),buf).convert('RGBA')
            ov=S[st(t-tr)]
            if t>=cut:
                a=1-(t-cut)/0.15; ov=ov.copy(); ov.putalpha(ov.getchannel('A').point(lambda v:int(v*a)))
            fr.alpha_composite(ov); wr.stdin.write(fr.convert('RGB').tobytes())
        else: wr.stdin.write(buf)
    wr.stdin.close(); assert wr.wait()==0
    for j,t in enumerate((0,cut-tr-0.3,cut-tr+0.5)): subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',out,'-frames:v','1',f'{n}-c{j}.png'],check=True)
    Image.open(f'{n}-c0.png').save(f'/mnt/user-data/outputs/hooks/{n}_first_screen.png')
    print(n,subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',out]).decode())
W=Image.new('RGB',(3*540+40,3*960+40),(60,200,60))
for r,n in enumerate(cfg):
    for j in range(3): W.paste(Image.open(f'{n}-c{j}.png').resize((540,960)),(10+j*550,10+r*970))
W.resize((1000,1750)).save('check.jpg')
a=Image.new('RGB',(3*540+40,980),(255,255,255))
for j,n in enumerate(('cold-call','comic','weather')): a.paste(Image.open(f'{n}-c0.png').resize((540,960)),(10+j*550,10))
a.save('/mnt/user-data/outputs/hooks/three_first_screens.jpg',quality=90)
