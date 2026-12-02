#!/usr/bin/env python3
"""Convert @fontsource woff2 files to TTF with unique family names in /usr/local/share/fonts/sb.
Run after: npm i @fontsource/montserrat @fontsource/caveat @fontsource/special-elite @fontsource/permanent-marker (in FONTSRC)."""
import os
from fontTools.ttLib import TTFont
SRC = os.environ.get('FONTSRC', '/tmp/claude-0/fonts/node_modules/@fontsource')
OUT = '/usr/local/share/fonts/sb'
MAP = {
    'SMontSemi': 'montserrat/files/montserrat-latin-600-normal.woff2',
    'SMontBold': 'montserrat/files/montserrat-latin-700-normal.woff2',
    'SMontXB': 'montserrat/files/montserrat-latin-800-normal.woff2',
    'SMontBlack': 'montserrat/files/montserrat-latin-900-normal.woff2',
    'SCav': 'caveat/files/caveat-latin-700-normal.woff2',
    'SType': 'special-elite/files/special-elite-latin-400-normal.woff2',
    'SMark': 'permanent-marker/files/permanent-marker-latin-400-normal.woff2',
}
os.makedirs(OUT, exist_ok=True)
for fam, rel in MAP.items():
    f = TTFont(os.path.join(SRC, rel)); f.flavor = None
    for rec in f['name'].names:
        if rec.nameID in (1, 4, 6, 16): rec.string = fam
        elif rec.nameID in (2, 17): rec.string = 'Regular'
    if 'OS/2' in f: f['OS/2'].usWeightClass = 400; f['OS/2'].fsSelection = (f['OS/2'].fsSelection & ~0b1100001) | 0b1000000
    f['head'].macStyle = 0
    f.save(os.path.join(OUT, fam + '.ttf'))
print('ok')
