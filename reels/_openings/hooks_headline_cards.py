import base64, pathlib, subprocess
from playwright.sync_api import sync_playwright
from PIL import Image
R=pathlib.Path('/home/claude/thirdhand-ai/social-assets/reels'); N=pathlib.Path('/tmp/hk/n/node_modules/@fontsource')
def ff(fam,pkg,w): b=base64.b64encode((N/pkg/f'files/{pkg}-latin-{w}-normal.woff2').read_bytes()).decode(); return f"@font-face{{font-family:{fam};font-weight:{w};src:url(data:font/woff2;base64,{b})}}"
css=ff('PF','playfair-display',800)+ff('OS','oswald',700)+ff('IN','inter',800)+ff('BG','bangers',400)+ff('BC','barlow-condensed',800)
# name: (trim, box(x,y,w,h), style, inner)
H={
'museum':(0.0,(60,170,960,620),"background:#f6edd9;border:22px solid #d6ab4f;outline:6px solid #8c641f;font-family:PF;color:#241512;font-size:104px;line-height:1.08","Is your website<br>a <span style='color:#8a2033'>museum<br>piece?</span>"),
'local-customer':(0.6,(60,170,960,560),"background:#f6edd9;border-radius:14px;transform:rotate(-1.5deg);font-family:PF;color:#1f4a2c;font-size:108px;line-height:1.08","Why do<br>customers <span style='color:#d9603f'>leave<br>your website?</span>"),
'cold-call':(0.2,(60,190,960,540),"background:#0d0c0b;border:5px solid #e8dfc8;font-family:OS;color:#efe6cf;font-size:132px;line-height:1.12;text-transform:uppercase","Are customers<br>calling a<br><span style='color:#e0383e'>dead number?</span>"),
'transit':(0.6,(40,100,1000,390),"background:#16202c;border-radius:34px;font-family:IN;color:#fff;font-size:90px;line-height:1.13","Need a website?<br><span style='color:#6cb0ff'>Here's what<br>happens.</span>"),
'comic':(0.6,(40,40,1000,480),"background:#fff;border:12px solid #111;box-shadow:16px 16px 0 #111;font-family:BG;color:#111;font-size:128px;line-height:1.05","NO-SHOWS COSTING<br>YOU <span style='color:#e3262b'>SATURDAYS?</span>"),
'weather':(0.6,(40,210,1000,1070),"background:linear-gradient(#12336f,#081c46);border-radius:36px;border-top:18px solid #e0302a;font-family:BC;color:#fff;font-size:170px;line-height:1.04;text-transform:uppercase","Sent a<br>quote...<br><span style='color:#ffd23f'>and heard<br>nothing?</span>"),
}
out=pathlib.Path('/mnt/user-data/outputs/hooks'); out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); pg=b.new_page(viewport={'width':1080,'height':1920})
    for n,(tr,(x,y,w,h),st,inner) in H.items():
        pg.set_content(f"<style>{css}body{{margin:0;background:transparent}}</style><div id=c style='position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;box-sizing:border-box;display:flex;align-items:center;justify-content:center;text-align:center;{st}'><div id=t>{inner}</div></div>")
        pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
        fit=pg.evaluate("()=>[t.scrollWidth,t.scrollHeight,c.clientWidth,c.clientHeight]"); print(n,fit)
        png=f'/tmp/hk/{n}-card.png'; pg.screenshot(path=png,omit_background=True)
        v=str(out/f'{n}_newopen.mp4')
        subprocess.run(['ffmpeg','-v','error','-y','-ss',str(tr),'-i',str(R/n/'video.mp4'),'-loop','1','-framerate','30','-i',png,'-filter_complex','[1:v]format=rgba,fade=t=out:st=2.0:d=0.25:alpha=1[c];[0:v][c]overlay=0:0:eof_action=pass:shortest=1[v]','-map','[v]','-map','0:a','-c:v','libx264','-crf','21','-preset','medium','-pix_fmt','yuv420p','-af','afade=t=in:d=0.03','-c:a','aac','-b:a','160k','-movflags','+faststart',v],check=True)
        d=subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',v]).decode().strip()
        for t,tag in ((0,'a'),(2.6,'b')): subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',v,'-frames:v','1',f'/tmp/hk/{n}-{tag}.png'],check=True)
        print(d)
    b.close()
sh=Image.new('RGB',(6*360+70,2*640+30),(0,200,0))
for i,n in enumerate(H):
    for j,t in enumerate('ab'): sh.paste(Image.open(f'/tmp/hk/{n}-{t}.png').resize((360,640)),(10+i*370,10+j*650))
sh.resize((1450,848)).save('/mnt/user-data/outputs/hooks/new_openings.jpg',quality=90)
