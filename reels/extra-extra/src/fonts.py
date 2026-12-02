#!/usr/bin/env python3
"""Fonts for this reel.

build.py calls setup() on import, so you normally never run this by hand.
It turns the @fontsource woff2 files listed in MAP into TTFs named after the
font families build.py uses (FONTDIR/<family>.ttf), and writes a fontconfig
file next to them so rsvg-convert finds them without installing anything.

Where it looks for @fontsource, in order:
  1. $FONTSRC (a folder that holds the @fontsource packages)
  2. node_modules/@fontsource next to this file, in the current folder, or in a parent folder
  3. src/.fontsource/node_modules/@fontsource, installed there with npm on first run
Where the fonts go: $FONTDIR, else src/fonts/.

python3 fonts.py            make the fonts (skips if they are already there)
python3 fonts.py --force    make them again
python3 fonts.py --install  also copy the TTFs into your user font folder
"""
import os, sys, shutil, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
FONTDIR = os.path.join(os.environ.get('FONTDIR') or os.path.join(HERE, 'fonts'), '')
FONTSOURCE_VERSION = '5.3.0'
MAP = {
    'NMontSemi': 'montserrat/files/montserrat-latin-600-normal.woff2',
    'NMontBold': 'montserrat/files/montserrat-latin-700-normal.woff2',
    'NMontXB': 'montserrat/files/montserrat-latin-800-normal.woff2',
    'NMontBlack': 'montserrat/files/montserrat-latin-900-normal.woff2',
    'NPlayBold': 'playfair-display/files/playfair-display-latin-700-normal.woff2',
    'NPlayBlack': 'playfair-display/files/playfair-display-latin-900-normal.woff2',
    'NFrak': 'unifrakturmaguntia/files/unifrakturmaguntia-latin-400-normal.woff2',
    'NOld': 'old-standard-tt/files/old-standard-tt-latin-400-normal.woff2',
    'NOldBold': 'old-standard-tt/files/old-standard-tt-latin-700-normal.woff2',
    'NOldIt': 'old-standard-tt/files/old-standard-tt-latin-400-italic.woff2',
    'NOsw': 'oswald/files/oswald-latin-700-normal.woff2',
    'NOswSemi': 'oswald/files/oswald-latin-600-normal.woff2',
}


def _packages():
    return sorted({rel.split('/')[0] for rel in MAP.values()})


def _have(src):
    return all(os.path.exists(os.path.join(src, rel)) for rel in MAP.values())


def find_source():
    cands = []
    if os.environ.get('FONTSRC'):
        cands.append(os.environ['FONTSRC'])
    for base in (HERE, os.getcwd()):
        d = base
        while True:
            cands.append(os.path.join(d, 'node_modules', '@fontsource'))
            up = os.path.dirname(d)
            if up == d:
                break
            d = up
    local = os.path.join(HERE, '.fontsource', 'node_modules', '@fontsource')
    cands.append(local)
    for c in cands:
        if _have(c):
            return c
    npm = shutil.which('npm')
    if not npm:
        sys.exit('fonts.py: no @fontsource files found and npm is not installed. Install Node.js, '
                 'or set FONTSRC to a folder holding these @fontsource packages: ' + ', '.join(_packages()))
    prefix = os.path.join(HERE, '.fontsource')
    os.makedirs(prefix, exist_ok=True)
    pkgs = [f'@fontsource/{p}@{FONTSOURCE_VERSION}' for p in _packages()]
    print('fonts.py: npm install', ' '.join(pkgs), flush=True)
    subprocess.run([npm, 'install', '--no-save', '--no-audit', '--no-fund', '--prefix', prefix] + pkgs, check=True)
    if not _have(local):
        sys.exit('fonts.py: npm finished but some font files are still missing in ' + local)
    return local


def _conf_path():
    return os.path.join(FONTDIR, 'fonts.conf')


def _ready():
    return os.path.exists(_conf_path()) and all(os.path.exists(os.path.join(FONTDIR, f + '.ttf')) for f in MAP)


def make(force=False):
    if _ready() and not force:
        return FONTDIR
    from fontTools.ttLib import TTFont
    src = find_source()
    os.makedirs(FONTDIR, exist_ok=True)
    for fam, rel in MAP.items():
        f = TTFont(os.path.join(src, rel))
        f.flavor = None
        for rec in f['name'].names:
            if rec.nameID in (1, 4, 6, 16):
                rec.string = fam
            elif rec.nameID in (2, 17):
                rec.string = 'Regular'
        if 'OS/2' in f:
            f['OS/2'].usWeightClass = 400
            f['OS/2'].fsSelection = (f['OS/2'].fsSelection & ~0b1100001) | 0b1000000
        f['head'].macStyle = 0
        f.save(os.path.join(FONTDIR, fam + '.ttf'))
    d = os.path.abspath(FONTDIR)
    includes = ''.join(f'<include ignore_missing="yes">{p}</include>' for p in (
        '/etc/fonts/fonts.conf', '/opt/homebrew/etc/fonts/fonts.conf', '/usr/local/etc/fonts/fonts.conf'))
    with open(_conf_path(), 'w') as fh:
        fh.write('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'
                 f'{includes}<dir>{d}</dir><cachedir>{os.path.join(d, ".cache")}</cachedir></fontconfig>\n')
    print('fonts.py: made', len(MAP), 'fonts in', d, flush=True)
    return FONTDIR


def setup():
    """Make the fonts if needed and point rsvg-convert (fontconfig + pango) at them. Returns FONTDIR."""
    make()
    os.environ['FONTCONFIG_FILE'] = os.path.abspath(_conf_path())
    os.environ.setdefault('PANGOCAIRO_BACKEND', 'fc')  # macOS: use fontconfig, not CoreText
    return FONTDIR


def install():
    if sys.platform == 'darwin':
        dest = os.path.expanduser('~/Library/Fonts')
    elif os.name == 'nt':
        dest = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'Windows', 'Fonts')
    else:
        dest = os.path.expanduser('~/.local/share/fonts')
    os.makedirs(dest, exist_ok=True)
    for fam in MAP:
        shutil.copy(os.path.join(FONTDIR, fam + '.ttf'), dest)
    print('fonts.py: copied', len(MAP), 'fonts to', dest)


if __name__ == '__main__':
    make(force='--force' in sys.argv)
    if '--install' in sys.argv:
        install()
