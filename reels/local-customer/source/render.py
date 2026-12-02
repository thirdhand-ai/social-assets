import base64, sys, pathlib
from playwright.sync_api import sync_playwright
D = pathlib.Path('/home/claude/field')
css = ''
for fam, w, f in [('Fraunces', 600, 'fraunces/files/fraunces-latin-600-normal'), ('Fraunces', 900, 'fraunces/files/fraunces-latin-900-normal'), ('Caveat', 700, 'caveat/files/caveat-latin-700-normal')]:
    b = base64.b64encode((D / f'node_modules/@fontsource/{f}.woff2').read_bytes()).decode()
    css += f"@font-face{{font-family:'{fam}';font-weight:{w};src:url(data:font/woff2;base64,{b})}}"
logo = base64.b64encode(open('/home/claude/social-assets/tools/logos/logo-color.png', 'rb').read()).decode()
html = f"<style>{css}body{{margin:0}}</style><img id=logo src='data:image/png;base64,{logo}' style='display:none'><canvas id=c width=1080 height=1920></canvas>"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.set_content(html)
    pg.evaluate("async()=>{for(const f of ['600 40px Fraunces','900 40px Fraunces','700 40px Caveat'])await document.fonts.load(f);await document.fonts.ready;const l=document.getElementById('logo');await l.decode();window.LOGO=l}")
    pg.add_script_tag(path=str(D / 'scene.js'))
    for n in ([int(a) for a in sys.argv[1:]] or range(1, 8)):
        d = pg.evaluate(f"()=>{{draw({n});return document.getElementById('c').toDataURL('image/png')}}")
        (D / f'out/local-customer-frame-{n}.png').write_bytes(base64.b64decode(d.split(',')[1]))
    print(errs); b.close()
from PIL import Image
fs = [D / f'out/local-customer-frame-{n}.png' for n in range(1, 8)]
if all(f.exists() for f in fs):
    sh = Image.new('RGB', (4 * 560 + 20, 2 * 980 + 20), (236, 236, 236))
    for i, f in enumerate(fs): sh.paste(Image.open(f).resize((540, 960), Image.LANCZOS), (20 + (i % 4) * 560, 20 + (i // 4) * 980))
    sh.save(D / 'out/local-customer-all-frames.png')
