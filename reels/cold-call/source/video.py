"""python3 video.py test 1:0.5 3:2.0 ...   |   python3 video.py scene 1 [2 ...]"""
import base64, json, sys, subprocess, pathlib, os, time
from playwright.sync_api import sync_playwright
exec(open('render.py').read().split("scenes = [int")[0].replace('D = pathlib.Path(__file__).parent', "D = pathlib.Path('/home/claude/noir')"))
TM = json.load(open(D / 'timing.json'))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); pg.set_content(html)
    pg.evaluate("async()=>{for(const f of ['Special Elite','Bebas Neue','Oswald'])await document.fonts.load('40px \"'+f+'\"');await document.fonts.ready;const l=document.getElementById('logo');await l.decode();window.LOGO=l}")
    pg.add_script_tag(path=str(D / 'scene.js')); pg.add_script_tag(path=str(D / 'anim.js')); pg.evaluate('t=>{window.TM=t}', TM)
    def shot(n, t, kind='image/jpeg'):
        d = pg.evaluate(f"()=>{{frame({n},{t});return document.getElementById('c').toDataURL('{kind}',0.93)}}")
        return base64.b64decode(d.split(',')[1])
    if sys.argv[1] == 'test':
        from PIL import Image; import io
        ims = []
        for a in sys.argv[2:]:
            n, t = a.split(':'); s = time.time(); ims.append(Image.open(io.BytesIO(shot(int(n), float(t)))).convert('RGB').resize((360, 640))); print(a, round(time.time() - s, 2))
        cols = 5; rows = (len(ims) + cols - 1) // cols
        sh = Image.new('RGB', (cols * 372 + 12, rows * 652 + 12), (230, 230, 230))
        for i, im in enumerate(ims): sh.paste(im, (12 + (i % cols) * 372, 12 + (i // cols) * 652))
        sh.save(D / 'out/test.png')
    else:
        for n in map(int, sys.argv[2:]):
            frames = round(TM['cuts'][n] * 30) - round(TM['cuts'][n - 1] * 30)
            tmp = D / f'out/s{n}.tmp.mp4'
            ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-framerate', '30', '-c:v', 'mjpeg', '-i', '-', '-vf', 'scale=in_range=full:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-color_range', 'tv', str(tmp)], stdin=subprocess.PIPE)
            for i in range(frames): ff.stdin.write(shot(n, i / 30))
            ff.stdin.close(); assert ff.wait() == 0; os.replace(tmp, D / f'out/s{n}.mp4'); print('scene', n, frames, 'frames', flush=True)
    b.close()
