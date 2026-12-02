import base64, pathlib, json
from playwright.sync_api import sync_playwright
D = pathlib.Path('/tmp/mus')
F = [('Playfair Display', 600, 'normal', 'playfair-display/files/playfair-display-latin-600-normal'), ('Playfair Display', 800, 'normal', 'playfair-display/files/playfair-display-latin-800-normal'),
     ('Playfair Display', 600, 'italic', 'playfair-display/files/playfair-display-latin-600-italic'), ('Playfair Display', 800, 'italic', 'playfair-display/files/playfair-display-latin-800-italic'),
     ('Comic Neue', 700, 'normal', 'comic-neue/files/comic-neue-latin-700-normal')]
css = ''.join(f"@font-face{{font-family:'{a}';font-weight:{w};font-style:{s};src:url(data:font/woff2;base64,{base64.b64encode((D / f'node_modules/@fontsource/{f}.woff2').read_bytes()).decode()})}}" for a, w, s, f in F)
logo = base64.b64encode(open('/home/claude/thirdhand-ai/social-assets/tools/logos/logo-color.png', 'rb').read()).decode()
html = f"<style>{css}body{{margin:0}}</style><img id=logo src='data:image/png;base64,{logo}' style='display:none'><canvas id=c width=1080 height=1920></canvas>"
counts = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.set_content(html)
    pg.evaluate("async()=>{for(const f of ['600 40px \"Playfair Display\"','800 40px \"Playfair Display\"','italic 600 40px \"Playfair Display\"','italic 800 40px \"Playfair Display\"','700 40px \"Comic Neue\"'])await document.fonts.load(f);await document.fonts.ready;const l=document.getElementById('logo');await l.decode();window.LOGO=l}")
    pg.add_script_tag(path=str(D / 'scene.js'))
    for n in range(1, 8):
        pg.evaluate(f"()=>{{window.CAPN=0;draw({n})}}")
        cnt = pg.evaluate("()=>window.CAPCOUNT"); counts[n] = cnt
        for k in range(0, max(cnt, 0) + 1):
            d = pg.evaluate(f"()=>{{window.CAPN={k};draw({n});return document.getElementById('c').toDataURL('image/png')}}")
            (D / f'out/s{n}_{k}.png').write_bytes(base64.b64decode(d.split(',')[1]))
    print(errs, counts); b.close()
json.dump(counts, open(D / 'counts.json', 'w'))
