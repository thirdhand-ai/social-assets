"""Render still frames of the noir reel with a headless browser.  python3 render.py [scene ...]"""
import base64, sys, pathlib
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

D = pathlib.Path(__file__).parent
b64 = lambda p: base64.b64encode(pathlib.Path(p).read_bytes()).decode()
F = D / 'node_modules/@fontsource'
faces = [('Special Elite', F / 'special-elite/files/special-elite-latin-400-normal.woff2', 400),
         ('Bebas Neue', F / 'bebas-neue/files/bebas-neue-latin-400-normal.woff2', 400),
         ('Oswald', F / 'oswald/files/oswald-latin-600-normal.woff2', 400)]
css = ''.join(f"@font-face{{font-family:'{n}';src:url(data:font/woff2;base64,{b64(p)});font-weight:{w}}}" for n, p, w in faces)
logo = b64('/home/claude/social-assets/tools/logos/logo-white.png')
html = f"""<html><head><style>{css}body{{margin:0}}</style></head><body><canvas id=c width=1080 height=1920></canvas>
<img id=logo src="data:image/png;base64,{logo}" style="display:none"></body></html>"""
scenes = [int(a) for a in sys.argv[1:]] or list(range(1, 8))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.set_content(html)
    pg.evaluate("async()=>{for(const f of ['Special Elite','Bebas Neue','Oswald'])await document.fonts.load('40px \"'+f+'\"');await document.fonts.ready;const l=document.getElementById('logo');await l.decode();window.LOGO=l}")
    pg.add_script_tag(path=str(D / 'scene.js'))
    for n in scenes:
        data = pg.evaluate(f"()=>{{draw({n},0.4);return document.getElementById('c').toDataURL('image/png')}}")
        (D / f'out/cold-call-frame-{n}.png').write_bytes(base64.b64decode(data.split(',')[1]))
    b.close()
    if errs: print(errs)
if len(scenes) == 7:
    sheet = Image.new('RGB', (4 * 540 + 5 * 24, 2 * 960 + 3 * 24), (238, 238, 238))
    for i in range(7):
        im = Image.open(D / f'out/cold-call-frame-{i+1}.png').convert('RGB').resize((540, 960), Image.LANCZOS)
        r, c = divmod(i, 4); off = 282 if r == 1 else 0
        sheet.paste(im, (24 + c * 564 + off, 24 + r * 984))
    sheet.save(D / 'out/cold-call-all-frames.png')
print('ok', scenes)
