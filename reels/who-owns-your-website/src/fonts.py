#!/usr/bin/env python3
"""Convert @fontsource woff2 files to TTF with unique family names in /usr/local/share/fonts/board.
Run after: npm i @fontsource/montserrat @fontsource/titan-one @fontsource/patrick-hand (in FONTSRC)."""
import os, sys
from fontTools.ttLib import TTFont
SRC = os.environ.get('FONTSRC', '/tmp/claude-0/fonts/node_modules/@fontsource')
OUT = '/usr/local/share/fonts/board'
MAP = {
    'GMontSemi': 'montserrat/files/montserrat-latin-600-normal.woff2',
    'GMontBold': 'montserrat/files/montserrat-latin-700-normal.woff2',
    'GMontXB': 'montserrat/files/montserrat-latin-800-normal.woff2',
    'GMontBlack': 'montserrat/files/montserrat-latin-900-normal.woff2',
    'GTitan': 'titan-one/files/titan-one-latin-400-normal.woff2',
    'GHand': 'patrick-hand/files/patrick-hand-latin-400-normal.woff2',
}
os.makedirs(OUT, exist_ok=True)
for fam, rel in MAP.items():
    f = TTFont(os.path.join(SRC, rel)); f.flavor = None
    for rec in f['name'].names:
        if rec.nameID in (1, 4, 6, 16): rec.string = fam
        elif rec.nameID == 2: rec.string = 'Regular'
        elif rec.nameID == 17: rec.string = 'Regular'
    if 'OS/2' in f: f['OS/2'].usWeightClass = 400; f['OS/2'].fsSelection = (f['OS/2'].fsSelection & ~0b1100001) | 0b1000000
    f['head'].macStyle = 0
    f.save(os.path.join(OUT, fam + '.ttf'))
print('ok')
