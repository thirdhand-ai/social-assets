#!/usr/bin/env python3
"""Convert @fontsource woff2 files to TTF with unique family names in /usr/local/share/fonts/recipe.
Run after: npm i @fontsource/montserrat @fontsource/caveat @fontsource/kalam @fontsource/fredoka (in FONTSRC)."""
import os
from fontTools.ttLib import TTFont
SRC = os.environ.get('FONTSRC', '/tmp/claude-0/fonts/node_modules/@fontsource')
OUT = '/usr/local/share/fonts/recipe'
MAP = {
    'RMontSemi': 'montserrat/files/montserrat-latin-600-normal.woff2',
    'RMontBold': 'montserrat/files/montserrat-latin-700-normal.woff2',
    'RMontXB': 'montserrat/files/montserrat-latin-800-normal.woff2',
    'RCaveat': 'caveat/files/caveat-latin-700-normal.woff2',
    'RKalam': 'kalam/files/kalam-latin-700-normal.woff2',
    'RFred': 'fredoka/files/fredoka-latin-700-normal.woff2',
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
