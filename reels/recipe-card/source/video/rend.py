import base64, pathlib, json
from playwright.sync_api import sync_playwright
D = pathlib.Path('/tmp/rc')
F = [('Playfair Display', 700, 'normal', 'playfair-display/files/playfair-display-latin-700-normal'), ('Playfair Display', 800, 'normal', 'playfair-display/files/playfair-display-latin-900-normal'), ('Playfair Display', 900, 'normal', 'playfair-display/files/playfair-display-latin-900-normal'), ('Caveat', 700, 'normal', 'caveat/files/caveat-latin-700-normal')]
css = ''.join(f"@font-face{{font-family:'{a}';font-weight:{w};font-style:{s};src:url(data:font/woff2;base64,{base64.b64encode((D / f'node_modules/@fontsource/{f}.woff2').read_bytes()).decode()})}}" for a, w, s, f in F)
logo = base64.b64encode(open('/home/claude/social-assets/tools/logos/logo-color.png', 'rb').read()).decode()
html = f"<style>{css}body{{margin:0}}</style><img id=logo src='data:image/png;base64,{logo}' style='display:none'><canvas id=c width=1080 height=1920></canvas>"
counts = {}; lines = {}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); pg.set_content(html)
    pg.evaluate("async()=>{for(const f of ['700 40px Playfair Display','800 40px Playfair Display','900 40px Playfair Display','700 40px Caveat'])await document.fonts.load(f);await document.fonts.ready;const l=document.getElementById('logo');await l.decode();window.LOGO=l}")
    pg.add_script_tag(path=str(D / 'scene.js'))
    for n in range(1, 7):
        pg.evaluate(f"()=>{{window.HIDE0={'true' if n==1 else 'false'};window.CAPN=0;window.CAPCOUNT=0;draw({n})}}")
        cnt = pg.evaluate("()=>window.CAPCOUNT"); counts[n] = cnt; lines[n] = pg.evaluate("()=>window.CAPLINES||null")
        for k in range(0, max(cnt, 0) + 1):
            d = pg.evaluate(f"()=>{{window.HIDE0={'true' if n==1 else 'false'};window.CAPN={k};draw({n});return document.getElementById('c').toDataURL('image/png')}}")
            (D / f'out/s{n}_{k}.png').write_bytes(base64.b64decode(d.split(',')[1]))
    print(errs, counts); b.close()
json.dump(counts, open(D / 'counts.json', 'w')); json.dump(lines, open(D / 'lines.json', 'w'))
