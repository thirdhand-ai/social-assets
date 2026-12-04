import base64, pathlib, subprocess, numpy as np
from playwright.sync_api import sync_playwright
from PIL import Image
R=pathlib.Path('/home/claude/thirdhand-ai/social-assets/reels/transit'); N=pathlib.Path('/tmp/hk/n/node_modules/@fontsource/inter/files')
css=''.join(f"@font-face{{font-family:Inter;font-weight:{w};src:url(data:font/woff2;base64,{base64.b64encode((N/f'inter-latin-{w}-normal.woff2').read_bytes()).decode()})}}" for w in (800,))
n6=pathlib.Path('/tmp/hk/n/node_modules/@fontsource/inter/files/inter-latin-600-normal.woff2')
css+=f"@font-face{{font-family:Inter;font-weight:600;src:url(data:font/woff2;base64,{base64.b64encode(n6.read_bytes()).decode()})}}"
DRAW="""(k)=>{g.setTransform(1,0,0,1,0,0); nsh(); bg();
 sh(24,12,0.25); box(60,170,960,420,K.ink,40); nsh();
 text('Need a website?',540,305,100,{color:'#fff'}); text("Here's what",540,420,100,{color:'#6cb0ff'}); text('happens.',540,530,100,{color:'#6cb0ff'});
 const X=150, ys=[740,950,1160,1370,1580];
 g.lineCap='round'; g.strokeStyle=K.grey; g.lineWidth=18; g.setLineDash([2,34]); g.beginPath(); g.moveTo(X,ys[0]); g.lineTo(X,ys[4]); g.stroke(); g.setLineDash([]);
 g.strokeStyle=K.line; g.lineWidth=24; g.beginPath(); g.moveTo(X,ys[0]); g.lineTo(X,ys[k]+0.01); g.stroke();
 STOPS.forEach((s,i)=>{const y=ys[i], on=i===k;
  sh(22,10,0.18); box(240,y-88,780,176,'#fff',30); nsh();
  if(on){g.strokeStyle=K.line; g.lineWidth=7; g.beginPath(); g.roundRect(240,y-88,780,176,30); g.stroke();}
  if(on){circ(X,y,52,K.sun); circ(X,y,39,'#fff');} else {circ(X,y,38,'#fff'); g.strokeStyle=K.line; g.lineWidth=10; g.beginPath(); g.arc(X,y,33,0,7); g.stroke();}
  text(String(i+1),X,y+13,36,{color:K.ink});
  g.save(); g.translate(350,y); g.scale(0.9,0.9); ICON[s[2]](); g.restore();
  text(s[0],460,y-4,60,{align:'left'}); text(s[1],460,y+52,34,{w:600,align:'left',color:K.greyT});
 });}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); pg=b.new_page(); err=[]; pg.on('pageerror',lambda e:err.append(str(e)))
    pg.set_content(f"<style>{css}body{{margin:0}}</style><canvas id=c width=1080 height=1920></canvas>")
    pg.evaluate("async()=>{for(const f of ['600 40px Inter','800 40px Inter'])await document.fonts.load(f)}")
    pg.add_script_tag(path=str(R/'source/video/scene.js'))
    for k in range(5):
        d=pg.evaluate(f"()=>{{({DRAW})({k});return document.getElementById('c').toDataURL('image/png')}}")
        pathlib.Path(f's{k}.png').write_bytes(base64.b64decode(d.split(',')[1]))
    print(err); b.close()
S=[Image.open(f's{k}.png').convert('RGB') for k in range(5)]
CUT=3.4560833+0.7-0.1; END=CUT+0.15; TRIM=0.6; FPS=30
def mine(t):
    k=min(4,int(max(0,t-TRIM)/0.65)); z=1+0.03*min(t/CUT,1.05); w,h=int(1080/z),int(1920/z)
    x,y=(1080-w)//2,int((1920-h)*0.4); return S[k].crop((x,y,x+w,y+h)).resize((1080,1920),Image.BILINEAR)
rd=subprocess.Popen(['ffmpeg','-v','error','-i',str(R/'video.mp4'),'-vf','scale=in_color_matrix=bt709,format=rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE)
out='/mnt/user-data/outputs/hooks/transit_newopen.mp4'
wr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-ss',str(TRIM),'-i',str(R/'video.mp4'),'-map','0:v','-map','1:a','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-crf','20','-preset','medium','-c:a','aac','-b:a','160k','-af','afade=t=in:d=0.03','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
i=0; S1=1080*1920*3
while True:
    buf=rd.stdout.read(S1)
    if len(buf)<S1: break
    t=i/FPS; i+=1
    if t<TRIM-1e-6: continue
    if t<CUT: wr.stdin.write(mine(t).tobytes())
    elif t<END:
        a=(t-CUT)/0.15; wr.stdin.write(Image.blend(mine(t),Image.frombytes('RGB',(1080,1920),buf),a).tobytes())
    else: wr.stdin.write(buf)
wr.stdin.close(); assert wr.wait()==0
for j,t in enumerate((0,2.2,3.45,4.2)):
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',out,'-frames:v','1',f'c{j}.png'],check=True)
sh=Image.new('RGB',(4*540+50,980),(60,200,60))
for j in range(4): sh.paste(Image.open(f'c{j}.png').resize((540,960)),(10+j*550,10))
sh.resize((1500,665)).save('check.jpg')
Image.open('c0.png').save('/mnt/user-data/outputs/hooks/transit_first_screen.png')
print(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',out]).decode())
