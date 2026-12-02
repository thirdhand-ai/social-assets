import base64, sys, pathlib
from playwright.sync_api import sync_playwright
from PIL import Image
D = pathlib.Path('/home/claude/museum')
F = [('Playfair Display', 600, 'normal', 'playfair-display/files/playfair-display-latin-600-normal'), ('Playfair Display', 800, 'normal', 'playfair-display/files/playfair-display-latin-800-normal'),
     ('Playfair Display', 600, 'italic', 'playfair-display/files/playfair-display-latin-600-italic'), ('Playfair Display', 800, 'italic', 'playfair-display/files/playfair-display-latin-800-italic'),
     ('Comic Neue', 700, 'normal', 'comic-neue/files/comic-neue-latin-700-normal')]
css = ''.join(f"@font-face{{font-family:'{a}';font-weight:{w};font-style:{s};src:url(data:font/woff2;base64,{base64.b64encode((D / f'node_modules/@fontsource/{f}.woff2').read_bytes()).decode()})}}" for a, w, s, f in F)
logo = base64.b64encode(open('/home/claude/social-assets/tools/logos/logo-color.png', 'rb').read()).decode()
html = f"<style>{css}body{{margin:0}}</style><img id=logo src='data:image/png;base64,{logo}' style='display:none'><canvas id=c width=1080 height=1920></canvas>"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.set_content(html)
    pg.evaluate("async()=>{for(const f of ['600 40px \"Playfair Display\"','800 40px \"Playfair Display\"','italic 600 40px \"Playfair Display\"','italic 800 40px \"Playfair Display\"','700 40px \"Comic Neue\"'])await document.fonts.load(f);await document.fonts.ready;const l=document.getElementById('logo');await l.decode();window.LOGO=l}")
    pg.add_script_tag(path=str(D / 'scene.js'))
    for n in ([int(a) for a in sys.argv[1:]] or range(1, 8)):
        d = pg.evaluate(f"()=>{{draw({n});return document.getElementById('c').toDataURL('image/png')}}")
        (D / f'out/museum-frame-{n}.png').write_bytes(base64.b64decode(d.split(',')[1]))
    print(errs); b.close()
fs = [D / f'out/museum-frame-{n}.png' for n in range(1, 8)]
if all(f.exists() for f in fs):
    sh = Image.new('RGB', (4 * 560 + 20, 2 * 980 + 20), (236, 236, 236))
    for i, f in enumerate(fs): sh.paste(Image.open(f).resize((540, 960), Image.LANCZOS), (20 + (i % 4) * 560, 20 + (i // 4) * 980))
    sh.save(D / 'out/museum-all-frames.png')
    for a, ns in (('a', [1, 2, 3, 4]), ('b', [5, 6, 7])):
        s2 = Image.new('RGB', (len(ns) * 750 + 10, 1336), (0, 255, 0))
        for i, n in enumerate(ns): s2.paste(Image.open(fs[n - 1]).resize((740, 1316), Image.LANCZOS), (10 + i * 750, 10))
        s2.save(D / f'out/look-{a}.png')
