#!/usr/bin/env python3
"""Convert @fontsource woff2 files to TTF with unique family names in /usr/local/share/fonts/karaoke.
Run after: npm i @fontsource/montserrat @fontsource/rubik @fontsource/yellowtail (in FONTSRC)."""
import os
from fontTools.ttLib import TTFont
SRC = os.environ.get('FONTSRC', '/tmp/claude-0/fonts-k/node_modules/@fontsource')
OUT = '/usr/local/share/fonts/karaoke'
MAP = {
    'KMontBold': 'montserrat/files/montserrat-latin-700-normal.woff2',
    'KMontXB': 'montserrat/files/montserrat-latin-800-normal.woff2',
    'KMontBlack': 'montserrat/files/montserrat-latin-900-normal.woff2',
    'KRubikBold': 'rubik/files/rubik-latin-700-normal.woff2',
    'KRubikXB': 'rubik/files/rubik-latin-800-normal.woff2',
    'KRubikBlack': 'rubik/files/rubik-latin-900-normal.woff2',
    'KTail': 'yellowtail/files/yellowtail-latin-400-normal.woff2',
}
os.makedirs(OUT, exist_ok=True)
for fam, rel in MAP.items():
    f = TTFont(os.path.join(SRC, rel)); f.flavor = None
    for rec in f['name'].names:
        if rec.nameID in (1, 4, 6, 16): rec.string = fam
        elif rec.nameID in (2, 17): rec.string = 'Regular'
    if 'OS/2' in f:
        f['OS/2'].usWeightClass = 400; f['OS/2'].fsSelection = (f['OS/2'].fsSelection & ~0b1100001) | 0b1000000
    f['head'].macStyle = 0
    f.save(os.path.join(OUT, fam + '.ttf'))
print('ok')
