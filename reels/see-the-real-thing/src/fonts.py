#!/usr/bin/env python3
"""Convert @fontsource woff2 files to TTF with unique family names in /usr/local/share/fonts/travel.
Run after: npm i @fontsource/montserrat @fontsource/abril-fatface @fontsource/bebas-neue @fontsource/limelight (in FONTSRC)."""
import os
from fontTools.ttLib import TTFont
SRC = os.environ.get('FONTSRC', '/tmp/claude-0/fonts/node_modules/@fontsource')
OUT = '/usr/local/share/fonts/travel'
MAP = {
    'VMontSemi': 'montserrat/files/montserrat-latin-600-normal.woff2',
    'VMontBold': 'montserrat/files/montserrat-latin-700-normal.woff2',
    'VMontXB': 'montserrat/files/montserrat-latin-800-normal.woff2',
    'VMontBlack': 'montserrat/files/montserrat-latin-900-normal.woff2',
    'VAbril': 'abril-fatface/files/abril-fatface-latin-400-normal.woff2',
    'VBebas': 'bebas-neue/files/bebas-neue-latin-400-normal.woff2',
    'VDeco': 'limelight/files/limelight-latin-400-normal.woff2',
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
