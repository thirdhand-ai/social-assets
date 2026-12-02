#!/usr/bin/env python3
"""Third Hand AI reel: "Speak Customer" (felt hand-puppet theater).
June (customer puppet) has a leaky faucet and searches "fix leaky faucet". Pat's Plumbing (an example
business) says "comprehensive solutions", so she clicks back. Pat rewrites the site in plain words; June calls.
One SVG per pose (15 a second) -> rsvg-convert -> felt fiber grain -> ffmpeg.
Fonts (made by fonts.py) (PFred, PFredM, PNun, PNunB, PMontXB, PMontB)."""
import math, os, sys, zlib, base64, subprocess
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageFont, ImageFilter

W, H = 1080, 1920
FPS = 15
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()

SCENES = [(0.0, 3.0), (3.0, 6.2), (6.2, 9.6), (9.6, 12.6), (12.6, 18.2), (18.2, 21.8), (21.8, 24.6)]
DUR = SCENES[-1][1]
FADE = 0.3

INK = '#26213A'; CREAM = '#FFF6E4'; WHITE = '#FFFFFF'
BLUE = '#2A73D9'; GREEN = '#1A845C'; YEL = '#FFD34D'; RED = '#D8323A'; ORANGE = '#EE7B30'
VELVET = '#A81F2C'; GOLD = '#E3A83B'; WOODP = '#7A4A2E'; PANEL = '#155E48'; FLOOR = '#2B1D33'
GREY = '#8E8AA0'
TAGS = ['WEBSITE TIP', 'ACT 1', 'ACT 2', 'ACT 3', 'THE FIX', 'THE TEST', 'THE END']
BASE = 1060          # top of the playboard (puppets pop up from behind it)
TORSO = 310          # shoulder line to playboard

PAT = dict(skin='#B5754C', shirt=GREEN, over='#2F4B7C', hair='#3A2418', name='pat')
JUNE = dict(skin='#F0B48F', shirt=ORANGE, blouse='#FFF1D6', hair='#F2C14C', name='june')

# ---------------- basics ----------------
_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def fit(text, font, size, maxw):
    w = tw(text, font, size)
    assert w <= maxw, (text, round(w), maxw)
    return w

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def inout(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def back(x):
    x = clamp(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lp(p, q, k): return (lerp(p[0], q[0], k), lerp(p[1], q[1], k))

def _rgb(c): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
def shade(c, k): return '#%02x%02x%02x' % tuple(max(0, min(255, int(v * k))) for v in _rgb(c))
def tint(c, k): return '#%02x%02x%02x' % tuple(int(v + (255 - v) * k) for v in _rgb(c))

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'

# ---------------- felt toolkit ----------------
GR = set()
def fg(c):
    GR.add(c); return f'url(#g{c[1:]})'

def gdefs():
    return ''.join(f'<radialGradient id="g{c[1:]}" cx="0.4" cy="0.32" r="0.85">'
                   f'<stop offset="0" stop-color="{tint(c, 0.12)}"/><stop offset="0.6" stop-color="{c}"/>'
                   f'<stop offset="1" stop-color="{shade(c, 0.86)}"/></radialGradient>' for c in sorted(GR))

def edge(c): return shade(c, 0.74)
def stitch_col(c): return tint(c, 0.55) if sum(_rgb(c)) < 420 else shade(c, 0.62)
DASH = 'stroke-dasharray="9 7" stroke-linecap="round"'

def frect(x, y, w, h, r, c, stitch=True, sw=2.5, ins=10):
    s = f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fg(c)}" stroke="{edge(c)}" stroke-width="{sw}"/>'
    if stitch and w > 2 * ins + 10 and h > 2 * ins + 10:
        s += (f'<rect x="{x+ins:.1f}" y="{y+ins:.1f}" width="{w-2*ins:.1f}" height="{h-2*ins:.1f}" rx="{max(0, r-ins*0.7):.1f}" '
              f'fill="none" stroke="{stitch_col(c)}" stroke-width="2.6" {DASH} opacity="0.85"/>')
    return s

def fcirc(cx, cy, r, c, stitch=True, sw=2.5):
    s = f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fg(c)}" stroke="{edge(c)}" stroke-width="{sw}"/>'
    if stitch and r > 22:
        s += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r-8:.1f}" fill="none" stroke="{stitch_col(c)}" stroke-width="2.4" stroke-dasharray="7 6" opacity="0.8"/>'
    return s

def fell(cx, cy, rx, ry, c, stitch=False, sw=2.5, rot=0):
    tr = f'transform="rotate({rot:.1f} {cx:.1f} {cy:.1f})"' if rot else ''
    s = f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fg(c)}" stroke="{edge(c)}" stroke-width="{sw}" {tr}/>'
    if stitch and rx > 26 and ry > 26:
        s += f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx-9:.1f}" ry="{ry-9:.1f}" fill="none" stroke="{stitch_col(c)}" stroke-width="2.4" stroke-dasharray="7 6" opacity="0.8" {tr}/>'
    return s

def fpath(d, c, sw=2.5, stitch_at=None, k=0.9):
    s = f'<path d="{d}" fill="{fg(c)}" stroke="{edge(c)}" stroke-width="{sw}" stroke-linejoin="round"/>'
    if stitch_at:
        cx, cy = stitch_at
        s += (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({k}) translate({-cx:.1f},{-cy:.1f})">'
              f'<path d="{d}" fill="none" stroke="{stitch_col(c)}" stroke-width="{2.6/k:.1f}" {DASH} opacity="0.8"/></g>')
    return s

def _pl(pts): return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)

def sleeve(pts, c, w):
    d = _pl(pts)
    return (f'<path d="{d}" stroke="{edge(c)}" stroke-width="{w+5:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{c}" stroke-width="{w:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{tint(c,0.18)}" stroke-width="{w*0.35:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity="0.5" transform="translate(-4,-4)"/>'
            f'<path d="{d}" stroke="{stitch_col(c)}" stroke-width="2.4" fill="none" {DASH} opacity="0.7" transform="translate({w*0.28:.1f},{w*0.1:.1f})"/>')

def soft_shadow(shape, dx=8, dy=10, op=0.28):
    return f'<g transform="translate({dx},{dy})" opacity="{op}" filter="url(#soft)">{shape}</g>'

def nail(x, y): return (f'<circle cx="{x}" cy="{y}" r="8" fill="#C9CCD6" stroke="#6E7385" stroke-width="2"/>'
                        f'<circle cx="{x-2}" cy="{y-2}" r="2.5" fill="#FFFFFF" opacity="0.8"/>')

# ---------------- theater ----------------
def curtain_pts(side, t):
    sw = 8 * math.sin(t * 1.3 + (0 if side < 0 else 1.7))
    top, mid, bot = 150 + sw, 78 + sw * 0.5, 105
    return top, mid, bot

def curtain(side, t):
    top, mid, bot = curtain_pts(side, t)
    def X(x): return x if side < 0 else W - x
    d = (f'M{X(-10)},150 L{X(top)},150 Q{X(top-8)},430 {X(mid)},700 Q{X(mid+6)},880 {X(bot)},1064 L{X(-10)},1064 Z')
    g = [f'<path d="{d}" fill="{fg(VELVET)}" stroke="{edge(VELVET)}" stroke-width="3"/>']
    for f in (0.18, 0.38, 0.58, 0.78):
        a, b, c = -10 + f * (top + 10), -10 + f * (mid + 10), -10 + f * (bot + 10)
        fd = f'M{X(a)},152 Q{X(a)},430 {X(b)},700 Q{X(b)},880 {X(c)},1062'
        g.append(f'<path d="{fd}" stroke="{shade(VELVET,0.62)}" stroke-width="16" fill="none" opacity="0.45"/>')
        fd2 = f'M{X(a+14)},152 Q{X(a+14)},430 {X(b+7)},700 Q{X(b+9)},880 {X(c+10)},1062'
        g.append(f'<path d="{fd2}" stroke="{tint(VELVET,0.3)}" stroke-width="5" fill="none" opacity="0.4"/>')
    # inner hem stitch
    g.append(f'<path d="M{X(top-12)},160 Q{X(top-20)},430 {X(mid-12)},700 Q{X(mid-6)},880 {X(bot-12)},1060" stroke="{tint(VELVET,0.5)}" stroke-width="2.6" fill="none" {DASH} opacity="0.8"/>')
    # gold tie-back rope and tassel
    ty = 700
    g.append(f'<path d="M{X(-10)},{ty-10} Q{X(mid*0.5)},{ty+26} {X(mid+4)},{ty-4}" stroke="{edge(GOLD)}" stroke-width="22" fill="none" stroke-linecap="round"/>')
    g.append(f'<path d="M{X(-10)},{ty-10} Q{X(mid*0.5)},{ty+26} {X(mid+4)},{ty-4}" stroke="{GOLD}" stroke-width="16" fill="none" stroke-linecap="round"/>')
    g.append(f'<path d="M{X(-10)},{ty-10} Q{X(mid*0.5)},{ty+26} {X(mid+4)},{ty-4}" stroke="{shade(GOLD,0.7)}" stroke-width="3" fill="none" stroke-dasharray="6 8"/>')
    sway = 6 * math.sin(t * 2.2 + (0 if side < 0 else 2))
    tx = X(mid * 0.55)
    g.append(f'<g transform="rotate({sway:.1f} {tx} {ty+14})">'
             + fcirc(tx, ty + 30, 16, GOLD, False)
             + f'<path d="M{tx-15},{ty+40} L{tx-20},{ty+104} Q{tx},{ty+114} {tx+20},{ty+104} L{tx+15},{ty+40} Z" fill="{fg(GOLD)}" stroke="{edge(GOLD)}" stroke-width="2.5"/>'
             + ''.join(f'<path d="M{tx+dx},{ty+50} V{ty+104}" stroke="{shade(GOLD,0.72)}" stroke-width="2.5"/>' for dx in (-10, -3, 4, 11))
             + '</g>')
    return ''.join(g)

def valance(lt, i, t):
    g = [f'<rect x="-10" y="-10" width="{W+20}" height="168" fill="{fg(VELVET)}"/>']
    for x in range(40, W, 110):
        g.append(f'<path d="M{x},0 V156" stroke="{shade(VELVET,0.62)}" stroke-width="14" opacity="0.4"/>')
    # scalloped bottom with gold fringe
    sc = ''
    for k in range(9):
        x0 = -10 + k * 125
        sc += f'M{x0},150 Q{x0+62},{214} {x0+125},150 '
    g.append(f'<path d="{sc}" fill="{fg(VELVET)}" stroke="{edge(VELVET)}" stroke-width="3"/>')
    for k in range(9):
        x0 = -10 + k * 125
        g.append(f'<path d="M{x0+8},156 Q{x0+62},{204} {x0+117},156" stroke="{GOLD}" stroke-width="7" fill="none"/>')
        g.append(f'<path d="M{x0+8},156 Q{x0+62},{204} {x0+117},156" stroke="{shade(GOLD,0.7)}" stroke-width="2.2" fill="none" stroke-dasharray="5 6"/>')
    g.append(f'<rect x="-10" y="138" width="{W+20}" height="16" fill="{fg(GOLD)}" stroke="{edge(GOLD)}" stroke-width="2"/>')
    g.append(f'<path d="M-10,146 H{W+10}" stroke="{shade(GOLD,0.7)}" stroke-width="2.4" stroke-dasharray="10 8"/>')
    # gold plaque with the act name
    text = TAGS[i]
    size = 46
    w = tw(text, 'PFred', size) + 96
    k = back((lt - 0.05) / 0.45) if i > 0 else back(lt / 0.45)
    x0, y0, h = 540 - w / 2, 36, 86
    body = (soft_shadow(f'<rect x="{x0}" y="{y0}" width="{w:.0f}" height="{h}" rx="22" fill="#000"/>', 5, 7, 0.3)
            + frect(x0, y0, w, h, 22, GOLD, True, 3, 9)
            + T(540, y0 + 61, esc(text), 'PFred', size, INK))
    g.append(f'<g transform="translate(540,{y0+h/2}) scale({k:.3f}) translate(-540,{-(y0+h/2)})">{body}</g>')
    return ''.join(g)

def spotlights(t, op=1.0):
    g = []
    for j, (x0, amp, sp) in enumerate(((330, 70, 0.9), (750, 80, 0.75))):
        x = x0 + amp * math.sin(t * sp + j * 2.1)
        g.append(f'<ellipse cx="{x:.1f}" cy="760" rx="230" ry="330" fill="url(#spot)" opacity="{0.55*op:.2f}"/>')
    return ''.join(g)

def ledge():
    g = [frect(-10, BASE, W + 20, 50, 6, WOODP, False, 3)]
    g.append(f'<path d="M-10,{BASE+10} H{W+10}" stroke="{tint(WOODP,0.35)}" stroke-width="3" opacity="0.6"/>')
    g.append(f'<rect x="-10" y="{BASE+38}" width="{W+20}" height="14" fill="{fg(GOLD)}" stroke="{edge(GOLD)}" stroke-width="2"/>')
    g.append(f'<path d="M-10,{BASE+45} H{W+10}" stroke="{shade(GOLD,0.7)}" stroke-width="2.2" stroke-dasharray="10 8"/>')
    return ''.join(g)

def booth_panel(t):
    y0, y1 = BASE + 52, 1600
    g = [f'<rect x="-10" y="{y0}" width="{W+20}" height="{y1-y0}" fill="{fg(PANEL)}"/>']
    g.append(f'<rect x="30" y="{y0+18}" width="{W-60}" height="{y1-y0-36}" rx="26" fill="none" stroke="{GOLD}" stroke-width="3" {DASH} opacity="0.9"/>')
    # footlights
    for k in range(11):
        x = 90 + k * 90
        fl = 0.75 + 0.25 * math.sin(t * 7.3 + k * 1.9) * math.sin(t * 3.1 + k)
        g.append(f'<circle cx="{x}" cy="{y0+52}" r="{30*fl:.1f}" fill="url(#bulbglow)" opacity="{0.8*fl:.2f}"/>')
        g.append(f'<rect x="{x-14}" y="{y0+56}" width="28" height="16" rx="4" fill="#9A9AA6" stroke="#5E5E6A" stroke-width="2"/>')
        g.append(f'<circle cx="{x}" cy="{y0+46}" r="13" fill="{tint(YEL,0.3*fl)}" stroke="{shade(YEL,0.75)}" stroke-width="2"/>')
        g.append(f'<circle cx="{x-4}" cy="{y0+41}" r="4" fill="#FFFFFF" opacity="0.8"/>')
    # felt garland swags with stars, swaying
    gy = 1462
    pegs = [100 + k * 880 / 6 for k in range(7)]
    for k in range(6):
        a, b = pegs[k], pegs[k + 1]
        sag = 62 + 8 * math.sin(t * 2.0 + k * 1.1)
        col = (BLUE, GOLD, GREEN, RED, BLUE, GOLD)[k]
        dd = f'M{a},{gy} Q{(a+b)/2},{gy+2*sag} {b},{gy}'
        g.append(f'<path d="{dd}" stroke="{edge(col)}" stroke-width="24" fill="none" stroke-linecap="round"/>')
        g.append(f'<path d="{dd}" stroke="{col}" stroke-width="19" fill="none" stroke-linecap="round"/>')
        g.append(f'<path d="{dd}" stroke="{stitch_col(col)}" stroke-width="2.4" fill="none" {DASH} opacity="0.8"/>')
    for k, x in enumerate(pegs):
        r = 22 + 2 * math.sin(t * 3 + k)
        rot = 10 * math.sin(t * 2 + k)
        star = ' '.join(f'{x + (r if j % 2 == 0 else r*0.45) * math.sin(math.radians(j*36+rot)):.1f},{gy + (r if j % 2 == 0 else r*0.45) * -math.cos(math.radians(j*36+rot)):.1f}' for j in range(10))
        g.append(f'<polygon points="{star}" fill="{fg(YEL)}" stroke="{edge(YEL)}" stroke-width="2.5" stroke-linejoin="round"/>')
    return ''.join(g)

# ---------------- audience (bottom, always moving) ----------------
SEATS = [108, 324, 540, 756, 972]
def audience(t, cheer=0.0):
    g = [f'<rect x="-10" y="1600" width="{W+20}" height="{H-1600+10}" fill="url(#floorg)"/>',
         f'<rect x="-10" y="1600" width="{W+20}" height="10" fill="{shade(PANEL,0.6)}"/>']
    looks = [
        dict(skin='#8A5A3C', hair='#2A1A12', style='bun', shirt='#5B7BD5'),
        dict(skin='#F1C29E', hair='#C4472F', style='pony', shirt='#E6B23A'),
        dict(skin='#C88C63', hair='#2C6E4F', style='beanie', shirt='#D4553C', kid=True),
        dict(skin='#5C3A28', hair='#1C1210', style='afro', shirt='#3FA27A'),
        dict(skin='#E9B48C', hair='#6B4A2E', style='cap', shirt='#8C6BC9'),
    ]
    for k, x in enumerate(SEATS):
        lk = looks[k]
        kid = lk.get('kid')
        sp = 2.2 + 0.4 * k
        bob = 4 * math.sin(t * sp + k * 1.7) + cheer * 14 * abs(math.sin(t * 6.5 + k * 0.9))
        tilt = 5 * math.sin(t * 0.9 + k * 2.3) + cheer * 6 * math.sin(t * 5 + k)
        hy = (1745 if kid else 1712) - bob
        hr = 50 if kid else 58
        shw = 80 if kid else 96
        sy = hy + hr + 18
        per = []
        per.append(fpath(f'M{x-shw},{sy+90} Q{x-shw},{sy} {x-26},{sy-8} L{x+26},{sy-8} Q{x+shw},{sy} {x+shw},{sy+90} Z', lk['shirt']))
        per.append(f'<rect x="{x-20}" y="{hy+hr-14}" width="40" height="30" fill="{shade(lk["skin"],0.9)}"/>')
        hd = []
        st = lk['style']
        # ears
        hd.append(fell(x - hr + 2, hy + 8, 12, 17, lk['skin']) + fell(x + hr - 2, hy + 8, 12, 17, lk['skin']))
        if st == 'afro':
            for j in range(14):
                a = j / 14 * 2 * math.pi
                hd.append(fcirc(x + (hr - 2) * math.cos(a), hy - 4 + (hr - 2) * math.sin(a) * 0.95, 24, lk['hair'], False, 2))
            hd.append(fcirc(x, hy - 4, hr, lk['hair'], False))
        else:
            hd.append(fell(x, hy, hr, hr * 1.05, lk['hair'] if st in ('bun', 'pony') else lk['skin']))
        if st == 'bun':
            hd.append(fcirc(x, hy - hr - 6, 26, lk['hair'], False))
            hd.append(f'<path d="M{x-24},{hy-hr+10} Q{x},{hy-hr+22} {x+24},{hy-hr+10}" stroke="{GOLD}" stroke-width="7" fill="none"/>')
        if st == 'pony':
            sw = 14 * math.sin(t * 3.2 + 1)
            hd.append(f'<path d="M{x},{hy-hr+14} Q{x+34+sw},{hy-hr+40} {x+22+sw},{hy+20}" stroke="{edge(lk["hair"])}" stroke-width="30" fill="none" stroke-linecap="round"/>'
                      f'<path d="M{x},{hy-hr+14} Q{x+34+sw},{hy-hr+40} {x+22+sw},{hy+20}" stroke="{lk["hair"]}" stroke-width="25" fill="none" stroke-linecap="round"/>')
            hd.append(fcirc(x, hy - hr + 16, 10, '#5B7BD5', False, 2))
        if st == 'beanie':
            hd.append(fpath(f'M{x-hr-2},{hy+2} Q{x-hr},{hy-hr-12} {x},{hy-hr-12} Q{x+hr},{hy-hr-12} {x+hr+2},{hy+2} Z', lk['hair']))
            hd.append(frect(x - hr - 4, hy - 6, 2 * hr + 8, 20, 8, tint(lk['hair'], 0.3), False))
            pw = 8 * math.sin(t * 5 + 0.5)
            hd.append(fcirc(x + pw, hy - hr - 22, 18, '#F3E9D2', False))
        if st == 'cap':
            hd.append(fpath(f'M{x-hr-3},{hy-2} Q{x-hr},{hy-hr-8} {x},{hy-hr-8} Q{x+hr},{hy-hr-8} {x+hr+3},{hy-2} Z', '#3E5FA8'))
            hd.append(f'<rect x="{x-22}" y="{hy-14}" width="44" height="18" rx="8" fill="{lk["skin"]}" stroke="{edge("#3E5FA8")}" stroke-width="2"/>')
            hd.append(f'<path d="M{x-hr},{hy+2} H{x+hr}" stroke="{lk["hair"]}" stroke-width="10" stroke-linecap="round"/>')
        per.append(f'<g transform="rotate({tilt:.1f} {x} {hy+hr})">{"".join(hd)}</g>')
        g.append(''.join(per))
    # seat backs in front
    for k, x in enumerate(SEATS):
        g.append(frect(x - 104, 1812, 208, 140, 30, VELVET, True, 3, 12))
        g.append(f'<rect x="{x-104}" y="1812" width="208" height="12" rx="6" fill="{GOLD}" opacity="0.9"/>')
    # cheer sparkles above heads (in the gaps between seats only)
    if cheer > 0:
        for k in range(4):
            x = (SEATS[k] + SEATS[k + 1]) / 2
            s = clamp(cheer) * (0.55 + 0.45 * abs(math.sin(t * 6 + k * 1.3)))
            y = 1690
            g.append(f'<g transform="translate({x},{y}) scale({s:.2f})"><path d="M0,-24 L6,-6 L24,0 L6,6 L0,24 L-6,6 L-24,0 L-6,-6 Z" fill="{fg(YEL)}" stroke="{edge(YEL)}" stroke-width="2"/></g>')
    return ''.join(g)

# ---------------- puppets ----------------
def mitt(wx, wy, ang, c, flip=1, cuff=None):
    """felt mitten hand at wrist (wx, wy) pointing along ang (degrees)"""
    g = [f'<g transform="translate({wx:.1f},{wy:.1f}) rotate({ang:.1f})">']
    if cuff:
        g.append(f'<rect x="-12" y="-27" width="22" height="54" rx="9" fill="{fg(cuff)}" stroke="{edge(cuff)}" stroke-width="2.5"/>')
    g.append(f'<path d="M6,{-14*flip} Q14,{-40*flip} 30,{-34*flip} Q38,{-28*flip} 28,{-12*flip} Z" fill="{fg(c)}" stroke="{edge(c)}" stroke-width="2.5" stroke-linejoin="round"/>')
    g.append(f'<path d="M4,-22 Q2,-31 22,-31 L56,-27 Q78,-24 78,0 Q78,24 56,27 L22,31 Q2,31 4,22 Z" fill="{fg(c)}" stroke="{edge(c)}" stroke-width="2.5" stroke-linejoin="round"/>')
    g.append(f'<path d="M58,-9 L74,-9 M58,9 L74,9" stroke="{edge(c)}" stroke-width="2.6" stroke-linecap="round"/>')
    g.append(f'<path d="M14,-22 L54,-20 Q68,-18 68,0" stroke="{stitch_col(c)}" stroke-width="2.2" fill="none" stroke-dasharray="6 6" opacity="0.7"/>')
    g.append('</g>')
    return ''.join(g)

def phone(x, y, ang, screen=BLUE, s=1.0):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang:.1f}) scale({s})">'
            f'<rect x="-28" y="-50" width="56" height="100" rx="12" fill="#2E2A40" stroke="#17141F" stroke-width="3"/>'
            f'<rect x="-21" y="-40" width="42" height="76" rx="6" fill="{screen}"/>'
            f'<rect x="-10" y="-47" width="20" height="4" rx="2" fill="#6B6680"/></g>')

def laptop(cx, t=0.0, glow=BLUE):
    """laptop sitting on the playboard, lid facing the audience"""
    y = BASE
    g = [f'<path d="M{cx-112},{y} L{cx-96},{y-150} L{cx+96},{y-150} L{cx+112},{y} Z" fill="{fg("#C3C6D4")}" stroke="#7B7F92" stroke-width="3" stroke-linejoin="round"/>',
         f'<path d="M{cx-98},{y-10} L{cx-86},{y-140} L{cx+86},{y-140} L{cx+98},{y-10} Z" fill="none" stroke="#8D91A4" stroke-width="2.4" {DASH}/>',
         fcirc(cx, y - 78, 20, glow, False, 2),
         f'<rect x="{cx-122}" y="{y-12}" width="244" height="14" rx="5" fill="#9EA2B4" stroke="#6C7084" stroke-width="2.5"/>']
    return ''.join(g)

def arm_pts(cx, ys, side, pose, t, extra=None):
    """returns shoulder, elbow, hand (wrist) points and the hand angle"""
    s = side
    sh = (cx + s * 100, ys + 24)
    if pose == 'ledge':
        el, hd = (cx + s * 140, ys + 190), (cx + s * 74, BASE - 22)
    elif pose == 'front':          # holding a phone in front of the chest
        el, hd = (cx + s * 138, ys + 176), (cx + s * 34, ys + 72)
    elif pose == 'ear':            # phone at the ear
        el, hd = (cx + s * 150, ys + 92), (cx + s * 92, ys - 66)
    elif pose == 'scratch':        # hand on the side of the head
        el, hd = (cx + s * 140, ys - 34), (cx + s * 72, ys - 152)
    elif pose == 'shrug':
        el, hd = (cx + s * 156, ys + 180), (cx + s * 188, ys + 104)
    elif pose == 'type':
        wig = 6 * math.sin(t * 16 + (0 if s < 0 else 1.6))
        el, hd = (cx + s * 142, ys + 188), (cx + s * 50, BASE - 44 + wig)
    elif pose == 'chin':           # hand at chin, thinking
        el, hd = (cx + s * 128, ys + 160), (cx + s * 20, ys - 34)
    elif pose == 'press':          # reaching up to press a sign
        el, hd = (cx + s * 150, ys + 40), (cx + s * 150, ys - 140)
    elif pose == 'wave':
        wv = 14 * math.sin(t * 9)
        el, hd = (cx + s * 178, ys + 30), (cx + s * (178 + wv), ys - 132)
    elif pose == 'hold':           # CTA: gripping the playboard edge
        el, hd = (cx + s * 196, BASE + 90), (cx + s * 156, BASE + 4)
    else:                          # 'down': resting below the playboard
        el, hd = (cx + s * 118, ys + 190), (cx + s * 112, ys + 360)
    if extra:
        el, hd = extra
    ang = math.degrees(math.atan2(hd[1] - el[1], hd[0] - el[0]))
    if pose == 'hold':
        ang = -14 if s < 0 else 194
    return sh, el, hd, ang

def head(cx, hy, spec, mood, talk, gaze, tilt):
    sk = spec['skin']
    g = []
    june = spec['name'] == 'june'
    if june:   # yarn hair behind the head
        for j in range(16):
            a = math.pi * (0.92 + 1.16 * j / 15)
            rx, ry = 104, 104
            g.append(fcirc(cx + rx * math.cos(a), hy - 6 + ry * math.sin(a), 30, spec['hair'], False, 2))
        for j in range(5):
            g.append(fcirc(cx - 92 + j * 46, hy + 54 + (j % 2) * 8, 26, spec['hair'], False, 2))
        g.append(fcirc(cx, hy - 116, 40, spec['hair'], False))
        g.append(f'<path d="M{cx-34},{hy-96} Q{cx},{hy-80} {cx+34},{hy-96}" stroke="{BLUE}" stroke-width="10" fill="none" stroke-linecap="round"/>')
    # ears
    g.append(fell(cx - 84, hy + 6, 18, 26, sk) + fell(cx + 84, hy + 6, 18, 26, sk))
    g.append(fell(cx, hy, 84, 92, sk))
    g.append(f'<ellipse cx="{cx}" cy="{hy}" rx="74" ry="82" fill="none" stroke="{stitch_col(sk)}" stroke-width="2.3" stroke-dasharray="7 6" opacity="0.6"/>')
    # cheeks
    g.append(f'<circle cx="{cx-50}" cy="{hy+30}" r="15" fill="#E8697A" opacity="0.35"/><circle cx="{cx+50}" cy="{hy+30}" r="15" fill="#E8697A" opacity="0.35"/>')
    # button eyes
    gx, gy = gaze
    for s in (-1, 1):
        ex, ey = cx + s * 32, hy - 16
        g.append(fell(ex, ey, 22, 26, '#FBF8F1', False, 2))
        bx, by = ex + gx * 6, ey + gy * 6
        g.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="14" fill="#1B1824" stroke="#000" stroke-width="2"/>')
        g.append(f'<circle cx="{bx-4:.1f}" cy="{by-1:.1f}" r="2.2" fill="#5D5870"/><circle cx="{bx+4:.1f}" cy="{by+1:.1f}" r="2.2" fill="#5D5870"/>')
        g.append(f'<circle cx="{bx-5:.1f}" cy="{by-6:.1f}" r="3.2" fill="#FFFFFF" opacity="0.85"/>')
        # brows
        if mood == 'confused':
            b = (f'M{ex-18},{ey-38} L{ex+18},{ey-46}' if s < 0 else f'M{ex-18},{ey-34} L{ex+18},{ey-30}')
        elif mood == 'sad':
            b = f'M{ex-18},{ey-34-s*-6} L{ex+18},{ey-34+s*-6}'.replace('--', '+')
            b = f'M{ex-18},{ey-34+(6 if s<0 else -6)} L{ex+18},{ey-34+(-6 if s<0 else 6)}'
        elif mood == 'happy':
            b = f'M{ex-18},{ey-36} Q{ex},{ey-46} {ex+18},{ey-36}'
        else:
            b = f'M{ex-18},{ey-38} L{ex+18},{ey-38}'
        hc = spec['hair']
        g.append(f'<path d="{b}" stroke="{shade(hc,0.8)}" stroke-width="9" stroke-linecap="round" fill="none"/>')
    # nose
    g.append(fell(cx, hy + 14, 17, 13, shade(sk, 0.88), False, 2))
    # mouth
    my = hy + 44
    o = clamp(talk)
    if o > 0.06:
        g.append(f'<path d="M{cx-34},{my} Q{cx},{my+8} {cx+34},{my} Q{cx+30},{my+14+30*o} {cx},{my+16+32*o} Q{cx-30},{my+14+30*o} {cx-34},{my} Z" fill="#5A1424" stroke="{edge(sk)}" stroke-width="2.5"/>')
        g.append(f'<ellipse cx="{cx}" cy="{my+10+28*o:.1f}" rx="{14+6*o:.1f}" ry="{4+5*o:.1f}" fill="#E5677A"/>')
    elif mood == 'sad':
        g.append(f'<path d="M{cx-26},{my+12} Q{cx},{my-4} {cx+26},{my+12}" stroke="#5A1424" stroke-width="6" fill="none" stroke-linecap="round"/>')
    elif mood == 'confused':
        g.append(f'<path d="M{cx-24},{my+6} Q{cx-8},{my-2} {cx+4},{my+6} Q{cx+16},{my+12} {cx+26},{my+2}" stroke="#5A1424" stroke-width="6" fill="none" stroke-linecap="round"/>')
    else:
        g.append(f'<path d="M{cx-32},{my} Q{cx},{my+30} {cx+32},{my}" stroke="#5A1424" stroke-width="6" fill="#5A1424" stroke-linecap="round"/>')
        g.append(f'<path d="M{cx-22},{my+4} Q{cx},{my+12} {cx+22},{my+4}" stroke="#FFFFFF" stroke-width="5" fill="none" stroke-linecap="round" opacity="0.9"/>')
    if not june:   # Pat: mustache, sideburns, work cap
        g.append(fpath(f'M{cx-36},{hy+32} Q{cx-20},{hy+18} {cx},{hy+28} Q{cx+20},{hy+18} {cx+36},{hy+32} Q{cx+20},{hy+40} {cx},{hy+34} Q{cx-20},{hy+40} {cx-36},{hy+32} Z', spec['hair'], 2))
        g.append(f'<rect x="{cx-86}" y="{hy-34}" width="20" height="46" rx="8" fill="{spec["hair"]}"/><rect x="{cx+66}" y="{hy-34}" width="20" height="46" rx="8" fill="{spec["hair"]}"/>')
        cap = spec['over']
        g.append(fpath(f'M{cx-90},{hy-30} Q{cx-90},{hy-112} {cx},{hy-112} Q{cx+90},{hy-112} {cx+90},{hy-30} Z', cap, 2.5, (cx, hy - 62), 0.86))
        g.append(fell(cx + 34, hy - 30, 84, 16, shade(cap, 0.9), False, 2.5))
        g.append(fcirc(cx, hy - 70, 18, WHITE, False, 2))
        g.append(f'<path d="M{cx},{hy-80} Q{cx+8},{hy-68} {cx},{hy-60} Q{cx-8},{hy-68} {cx},{hy-80} Z" fill="{BLUE}"/>')
        g.append(fcirc(cx, hy - 112, 9, shade(cap, 0.9), False, 2))
    else:          # June: fringe of yarn curls
        for j in range(6):
            g.append(fcirc(cx - 62 + j * 25, hy - 78 + (6 if j in (0, 5) else 0), 21, spec['hair'], False, 2))
        g.append(f'<path d="M{cx-60},{hy-78} q6,-8 12,0 M{cx-12},{hy-82} q6,-8 12,0 M{cx+38},{hy-78} q6,-8 12,0" stroke="{shade(spec["hair"],0.7)}" stroke-width="2.4" fill="none"/>')
    return f'<g transform="rotate({tilt:.1f} {cx} {hy+90})">{"".join(g)}</g>'

def torso(cx, ys, spec):
    g = []
    d = (f'M{cx-58},{ys-8} Q{cx-118},{ys-6} {cx-124},{ys+46} L{cx-116},{BASE+60} L{cx+116},{BASE+60} '
         f'L{cx+124},{ys+46} Q{cx+118},{ys-6} {cx+58},{ys-8} Z')
    g.append(f'<rect x="{cx-26}" y="{ys-30}" width="52" height="40" fill="{shade(spec["skin"],0.9)}"/>')
    if spec['name'] == 'pat':
        g.append(fpath(d, spec['shirt'], 2.5))
        g.append(fpath(f'M{cx-40},{ys-10} L{cx},{ys+30} L{cx-6},{ys+44} L{cx-52},{ys+8} Z', tint(spec['shirt'], 0.15), 2))
        g.append(fpath(f'M{cx+40},{ys-10} L{cx},{ys+30} L{cx+6},{ys+44} L{cx+52},{ys+8} Z', tint(spec['shirt'], 0.15), 2))
        ov = spec['over']
        g.append(frect(cx - 76, ys + 96, 152, BASE - ys, 18, ov, True, 2.5, 10))
        for s in (-1, 1):
            g.append(f'<path d="M{cx+s*64},{ys+104} L{cx+s*86},{ys-2}" stroke="{edge(ov)}" stroke-width="28" stroke-linecap="round"/>'
                     f'<path d="M{cx+s*64},{ys+104} L{cx+s*86},{ys-2}" stroke="{ov}" stroke-width="23" stroke-linecap="round"/>')
            g.append(fcirc(cx + s * 60, ys + 112, 11, GOLD, False, 2))
        g.append(frect(cx - 40, ys + 140, 80, 58, 10, shade(ov, 0.9), True, 2, 7))
        # a felt wrench in the bib pocket
        g.append(f'<path d="M{cx+18},{ys+146} L{cx+26},{ys+110}" stroke="#A9AEBE" stroke-width="11" stroke-linecap="round"/>'
                 f'<circle cx="{cx+27}" cy="{ys+106}" r="12" fill="#A9AEBE" stroke="#70758A" stroke-width="2"/><circle cx="{cx+29}" cy="{ys+100}" r="5" fill="{shade(ov,0.9)}"/>')
    else:
        g.append(fpath(d, spec['shirt'], 2.5))
        g.append(fpath(f'M{cx-50},{ys-8} L{cx+50},{ys-8} L{cx+38},{BASE+60} L{cx-38},{BASE+60} Z', spec['blouse'], 2))
        g.append(fpath(f'M{cx-44},{ys-12} Q{cx},{ys+26} {cx+44},{ys-12} L{cx+30},{ys+8} Q{cx},{ys+40} {cx-30},{ys+8} Z', tint(BLUE, 0.15), 2))
        for k in range(3):
            g.append(fcirc(cx - 58, ys + 90 + k * 62, 9, GOLD, False, 2))
        g.append(f'<path d="M{cx-48},{ys+10} L{cx-58},{BASE+60} M{cx+48},{ys+10} L{cx+58},{BASE+60}" stroke="{shade(spec["shirt"],0.8)}" stroke-width="4"/>')
        g.append(frect(cx + 52, ys + 160, 50, 46, 8, shade(spec['shirt'], 0.92), True, 2, 6))
    return ''.join(g)

def puppet(spec, cx, t, *, pose=('ledge', 'ledge'), mood='neutral', talk=0.0, gaze=(0, 0), tilt=0.0,
           rise=1.0, bob_amp=6, props=(None, None), off=0.0, spring=True):
    """hand puppet standing behind the playboard; rise 0..1 pops it up from below"""
    bob = bob_amp * math.sin(t * 2.6 + (0 if spec['name'] == 'pat' else 1.4))
    ys = BASE - TORSO + bob + (1 - (back(rise) if spring else ease(rise))) * 420 + off
    hy = ys - 14 - 92
    g = [torso(cx, ys, spec)]
    g.append(head(cx, hy, spec, mood, talk, gaze, tilt))
    for s, ps, pr in ((-1, pose[0], props[0]), (1, pose[1], props[1])):
        sh, el, hd, ang = arm_pts(cx, ys, s, ps, t)
        sc = spec['shirt']
        cuff = tint(sc, 0.35) if spec['name'] == 'june' else shade(sc, 0.85)
        if pr == 'phone' and ps == 'ear':
            px, py = cx + s * 98, hy + 6
            g.append(phone(px, py, s * 8, BLUE))
            el, hd = (cx + s * 168, ys + 96), (cx + s * 106, hy + 70)
            g.append(sleeve([sh, el, hd], sc, 46))
            g.append(mitt(hd[0], hd[1], -90 + s * 6, spec['skin'], s, cuff))
            continue
        g.append(sleeve([sh, el, hd], sc, 46))
        if pr == 'phone':
            g.append(mitt(hd[0], hd[1], ang, spec['skin'], -s if ps in ('ear',) else s, cuff))
            px, py = hd[0] + 44 * math.cos(math.radians(ang)), hd[1] + 44 * math.sin(math.radians(ang))
            pa = ang - 90 if ps != 'ear' else ang + 90
            g.append(phone(px, py, 0 if ps == 'front' else pa * 0.15, BLUE if mood != 'sad' else GREY))
            # fingers wrap the phone
            g.append(f'<path d="M{px-30:.1f},{py+20:.1f} q-6,10 4,18 M{px+30:.1f},{py+20:.1f} q6,10 -4,18" stroke="{edge(spec["skin"])}" stroke-width="12" stroke-linecap="round" fill="none"/>'
                     f'<path d="M{px-30:.1f},{py+20:.1f} q-6,10 4,18 M{px+30:.1f},{py+20:.1f} q6,10 -4,18" stroke="{spec["skin"]}" stroke-width="8" stroke-linecap="round" fill="none"/>')
        else:
            g.append(mitt(hd[0], hd[1], ang, spec['skin'], s if hd[1] > el[1] else -s, cuff))
    return ''.join(g)

def talking(t, on=True, seed=0):
    if not on: return 0.0
    v = abs(math.sin(t * 11 + seed)) * (0.55 + 0.45 * math.sin(t * 3.7 + seed))
    return clamp(v)

# ---------------- backdrops & signs ----------------
def backdrop(c1, c2, pattern='dots', t=0.0, stars=None):
    gid = f'bd{c1[1:]}{c2[1:]}'
    g = [f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>',
         f'<rect x="0" y="150" width="{W}" height="{BASE-150+10}" fill="url(#{gid})"/>']
    if pattern == 'dots':
        for row, y in enumerate(range(240, BASE, 90)):
            for x in range(60 + (row % 2) * 45, W, 90):
                g.append(f'<circle cx="{x}" cy="{y}" r="9" fill="{tint(c1,0.3)}" opacity="0.45"/>')
    elif pattern == 'stars':
        for k, (x, y) in enumerate(stars or ()):
            s = 0.6 + 0.4 * abs(math.sin(t * 2 + k * 1.3))
            g.append(f'<g transform="translate({x},{y}) scale({s:.2f})"><path d="M0,-18 L5,-5 L18,0 L5,5 L0,18 L-5,5 L-18,0 L-5,-5 Z" fill="{YEL}" opacity="0.8"/></g>')
    elif pattern == 'stripes':
        for x in range(0, W, 80):
            g.append(f'<rect x="{x}" y="150" width="40" height="{BASE-150}" fill="{tint(c1,0.25)}" opacity="0.35"/>')
    return ''.join(g)

def board(x, y, w, h, c, k=1.0, rot=0.0, nails=True):
    cx, cy = x + w / 2, y + h / 2
    sh = soft_shadow(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="26" fill="#000"/>', 8, 12, 0.3)
    body = sh + frect(x, y, w, h, 26, c, True, 3, 12)
    if nails:
        body += nail(x + 30, y + 30) + nail(x + w - 30, y + 30)
    return f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({rot:.2f}) scale({k:.3f}) translate({-cx:.1f},{-cy:.1f})">', body

def browser(x, y, w, h, tab, k=1.0, rot=0.0):
    open_, body = board(x, y, w, h, CREAM, k, rot, nails=False)
    body += f'<path d="M{x+3},{y+74} H{x+w-3}" stroke="{edge(CREAM)}" stroke-width="3"/>'
    body += f'<rect x="{x+3}" y="{y+3}" width="{w-6}" height="70" rx="23" fill="{tint(BLUE,0.75)}"/>'
    body += f'<rect x="{x+3}" y="{y+40}" width="{w-6}" height="33" fill="{tint(BLUE,0.75)}"/>'
    for j, c in enumerate((RED, YEL, GREEN)):
        body += f'<circle cx="{x+34+j*30}" cy="{y+38}" r="10" fill="{c}" stroke="{edge(c)}" stroke-width="2"/>'
    fit(tab, 'PNun', 30, w - 160)
    body += T(x + 132, y + 49, esc(tab), 'PNun', 30, INK, 'start')
    return open_, body

def bubble_q(x, y, s, c=BLUE):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.2f})">' + fcirc(0, 0, 40, WHITE, True)
            + T(0, 20, '?', 'PFred', 58, c) + '</g>')

# ---------------- caption ----------------
def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

CAPTIONS = [
    ['Write your site', '*the way customers talk.*'],
    ["June's faucet won't quit.", '*She searches "fix leaky faucet."*'],
    ["Pat's site says", '*"comprehensive solutions."*'],
    ['No faucets. No leaks.', '*So she clicks back.*'],
    ['Say what you do', '*the way customers ask for it.*'],
    ['Tip: read it out loud.', '*Would a customer say it?*'],
]
CAP_SIZE = 46
CAP_X, CAP_W = 80, 920
def caption(i, lt):
    lines = [cap(s) for s in CAPTIONS[i]]
    lh = 62
    for ln in lines:
        wl = sum(tw(s, 'PNun', CAP_SIZE) for s, _ in ln)
        assert wl <= CAP_W - 80, (ln, wl)
    bh = 62 + lh * len(lines)
    o = ease((lt - 0.1) / 0.4)
    y0 = 1232 + 20 * (1 - o)
    txt = []
    for j, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BLUE if hl else INK}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 74 + j*lh:.1f}" font-family="PNun" font-size="{CAP_SIZE}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    body = (soft_shadow(f'<rect x="{CAP_X}" y="{y0:.1f}" width="{CAP_W}" height="{bh}" rx="30" fill="#000"/>', 6, 9, 0.35)
            + frect(CAP_X, y0, CAP_W, bh, 30, CREAM, True, 3, 11) + ''.join(txt))
    return f'<g opacity="{o:.2f}">{body}</g>'

# ---------------- scenes ----------------
def stage(lt, t, i, back_svg, actors_svg, spot=1.0):
    return ''.join([back_svg, spotlights(t, spot), actors_svg, curtain(-1, t), curtain(1, t), ledge(), booth_panel(t), valance(lt, i, t)])

def scene1(lt, t):
    bd = backdrop('#3B2E78', '#6A4FA8', 'stars', t, ((195, 330), (890, 320), (540, 540), (195, 565)))
    k = back((lt - 0.1) / 0.5)
    op, body = board(240, 230, 600, 226, YEL, k, -1.5 + 1.5 * math.sin(t * 1.6))
    for s, sz in (('Does your website', 56), ('speak customer?', 66)):
        fit(s, 'PFred', sz, 600 - 70)
    body += T(540, 322, 'Does your website', 'PFred', 56, INK) + T(540, 406, 'speak customer?', 'PFred', 66, BLUE)
    bd += op + body + '</g>'
    a = puppet(PAT, 300, t, pose=('ledge', 'shrug'), mood='happy', talk=talking(t, lt > 0.6 and lt < 2.4), gaze=(0.6, 0), tilt=4 * math.sin(t * 2), rise=lt / 0.6)
    b = puppet(JUNE, 770, t, pose=('scratch', 'ledge'), mood='confused', gaze=(-0.6, -0.3), tilt=-6, rise=(lt - 0.2) / 0.6)
    return stage(lt, t, 0, bd, a + b)

KITCHEN_WALL = '#F6D98A'
def scene2(lt, t):
    bd = backdrop(KITCHEN_WALL, '#EFC46D', 'none', t)
    # felt tile splashback
    bd += frect(196, 636, 328, 242, 16, '#CFE6F1', True, 2.5, 10)
    for fx, fy in ((236, 680), (484, 680), (236, 744), (484, 744)):
        bd += f'<circle cx="{fx}" cy="{fy}" r="9" fill="#8FC3DE"/><circle cx="{fx}" cy="{fy}" r="3.5" fill="#FFFFFF"/>'
    # window
    bd += frect(196, 250, 320, 300, 20, WHITE, False, 4)
    bd += f'<rect x="212" y="266" width="288" height="268" rx="12" fill="#9ED3F2"/>'
    cx = 268 + 8 * math.sin(t * 0.8)
    bd += fell(cx, 322, 38, 18, WHITE, False, 2) + fell(cx + 30, 310, 24, 15, WHITE, False, 2)
    bd += f'<path d="M356,266 V534 M212,400 H500" stroke="{WHITE}" stroke-width="10"/>'
    # sink counter with a dripping faucet
    bd += frect(180, 878, 360, 70, 12, '#D1D5E0', False, 3)
    bd += frect(230, 890, 260, 34, 12, '#9EA6B9', False, 2)
    bd += f'<path d="M300,880 V820 Q300,792 330,792 H392 Q414,792 414,816 V828" stroke="#7E869A" stroke-width="22" fill="none" stroke-linecap="round"/>'
    bd += f'<path d="M300,880 V820 Q300,792 330,792 H392 Q414,792 414,816 V828" stroke="#B8BFCF" stroke-width="15" fill="none" stroke-linecap="round"/>'
    bd += f'<rect x="284" y="856" width="32" height="22" rx="6" fill="#B8BFCF" stroke="#7E869A" stroke-width="2.5"/>'
    ph = (t * 1.6) % 1
    dy = 842 + 20 * ease(ph * 1.2)
    op_ = 1 - clamp((ph - 0.6) / 0.3)
    bd += f'<path d="M414,{dy-12:.1f} Q423,{dy:.1f} 414,{dy+7:.1f} Q405,{dy:.1f} 414,{dy-12:.1f} Z" fill="#4BA3E3" stroke="#2C7CBF" stroke-width="2" opacity="{op_:.2f}"/>'
    # search bar sign, typing
    q = 'fix leaky faucet'
    n = int(clamp((lt - 0.7) / 1.2) * len(q) + 0.001)
    k = back((lt - 0.4) / 0.45)
    op, body = board(566, 250, 300, 150, WHITE, k, 0, nails=False)
    fit(q, 'PNun', 32, 236)
    body += f'<circle cx="605" cy="294" r="14" fill="none" stroke="{BLUE}" stroke-width="6"/><path d="M615,304 L628,317" stroke="{BLUE}" stroke-width="7" stroke-linecap="round"/>'
    body += T(650, 306, 'Search', 'PNunB', 30, GREY, 'start')
    body += f'<rect x="584" y="330" width="264" height="54" rx="27" fill="{tint(BLUE,0.85)}"/>'
    shown = q[:n]
    if shown:
        body += T(598, 367, esc(shown), 'PNun', 32, INK, 'start')
    cur_x = 598 + (tw(shown, 'PNun', 32) if shown else 0) + 4
    if int(t * 3) % 2 == 0 and n < len(q):
        body += f'<rect x="{cur_x:.1f}" y="340" width="4" height="34" fill="{BLUE}"/>'
    bd += op + body + '</g>'
    a = puppet(JUNE, 760, t, pose=('front', 'ledge'), props=('phone', None), mood='neutral', talk=talking(t, 1.8 < lt < 3.0, 2),
               gaze=(-0.2, 0.7), tilt=-4, rise=1.0)
    return stage(lt, t, 1, bd, a)

PAT_SITE_BG = ('#CFE3F7', '#A9C8EC')
def scene3(lt, t):
    bd = backdrop(*PAT_SITE_BG, 'dots', t)
    k = back((lt - 0.05) / 0.45)
    op, body = browser(196, 240, 420, 740, "Pat's Plumbing", k)
    lines = [('Comprehensive', 'PFred', 46, BLUE, 168), ('solutions.', 'PFred', 46, BLUE, 222),
             ('Synergistic service', 'PNun', 32, INK, 312), ('offerings for every', 'PNun', 32, INK, 356),
             ('fluid-based need.', 'PNun', 32, INK, 400),
             ('Full-spectrum', 'PNun', 32, INK, 480), ('pipe paradigms.', 'PNun', 32, INK, 524)]
    for j, (s, f, sz, c, yy) in enumerate(lines):
        fit(s, f, sz, 420 - 66)
        o = pop(lt, 0.4 + 0.12 * j, 0.3)
        body += f'<g opacity="{o:.2f}">' + T(232, 240 + yy, esc(s), f, sz, c, 'start') + '</g>'
    bo = pop(lt, 1.4, 0.3)
    fit('Learn more', 'PNun', 32, 220)
    body += f'<g opacity="{bo:.2f}">' + frect(232, 830, 240, 76, 38, GREEN, False, 2.5) + T(352, 880, 'Learn more', 'PNun', 32, WHITE) + '</g>'
    bd += op + body + '</g>'
    a = puppet(JUNE, 798, t, pose=('scratch', 'front'), props=(None, 'phone'), mood='confused', gaze=(-0.7, -0.2),
               tilt=-6 + 3 * math.sin(t * 3), rise=1.0)
    q = ''
    for j, (qx, qy, sc) in enumerate(((726, 340, 0.8), (818, 290, 1.0), (884, 398, 0.72))):
        s = pop(lt, 1.0 + 0.3 * j, 0.3) * (1 + 0.08 * math.sin(t * 5 + j))
        if s > 0: q += bubble_q(qx, qy, s * sc)
    return stage(lt, t, 2, bd, a + q)

def scene4(lt, t):
    bd = backdrop('#F4C7B8', '#E79F8C', 'stripes', t)
    # back-button sign above June
    k = back((lt - 0.2) / 0.45)
    press = 1 - 0.08 * clamp(1 - abs(lt - 1.5) / 0.25)
    op, body = board(624, 250, 280, 190, WHITE, k * press, 0, nails=True)
    body += fcirc(700, 345, 46, BLUE, False, 2.5)
    body += f'<path d="M724,345 H680 M698,325 L678,345 L698,365" stroke="{WHITE}" stroke-width="10" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    fit('Back', 'PFred', 48, 110)
    body += T(810, 362, 'Back', 'PFred', 48, INK)
    if lt > 1.35:
        r = 30 + 60 * clamp((lt - 1.35) / 0.5)
        body += f'<circle cx="700" cy="345" r="{r:.1f}" fill="none" stroke="{BLUE}" stroke-width="4" opacity="{1-clamp((lt-1.35)/0.5):.2f}"/>'
    bd += op + body + '</g>'
    # Pat's thought bubble, dots waiting
    tb = pop(lt, 0.5, 0.4)
    if tb > 0:
        g = f'<g opacity="{tb:.2f}">'
        g += fcirc(372, 480, 12, WHITE, False, 2) + fcirc(392, 440, 18, WHITE, False, 2)
        g += fell(330, 340, 120, 78, WHITE, True)
        for j in range(3):
            on = 1 if int(t * 4 + j) % 3 == 0 else 0.35
            g += f'<circle cx="{290+j*40}" cy="340" r="12" fill="{GREY}" opacity="{on}"/>'
        bd += g + '</g>'
    a = puppet(PAT, 290, t, pose=('ledge', 'ledge'), mood='sad', gaze=(0, 0.7), tilt=5, rise=1.0)
    a += laptop(290)
    b = puppet(JUNE, 770, t, pose=('ledge', 'front'), props=(None, 'phone'), mood='neutral', gaze=(0.3, 0.8), tilt=4, rise=1.0)
    return stage(lt, t, 3, bd, a + b)

TIPS = [('chat', 'Say it the way', 'they ask it'), ('wrench', 'Name the problems', 'you solve'),
        ('search', 'Use words people', 'type into Google'), ('scissors', 'Keep sentences', 'short')]
def tip_icon(kind, cx, cy):
    if kind == 'chat':
        return (f'<path d="M{cx-22},{cy-16} H{cx+22} Q{cx+28},{cy-16} {cx+28},{cy-10} V{cy+8} Q{cx+28},{cy+14} {cx+22},{cy+14} H{cx-4} L{cx-16},{cy+26} V{cy+14} H{cx-22} Q{cx-28},{cy+14} {cx-28},{cy+8} V{cy-10} Q{cx-28},{cy-16} {cx-22},{cy-16} Z" fill="{WHITE}"/>'
                f'<circle cx="{cx-12}" cy="{cy-1}" r="4" fill="{BLUE}"/><circle cx="{cx}" cy="{cy-1}" r="4" fill="{BLUE}"/><circle cx="{cx+12}" cy="{cy-1}" r="4" fill="{BLUE}"/>')
    if kind == 'wrench':
        return (f'<path d="M{cx-18},{cy+18} L{cx+8},{cy-8}" stroke="{WHITE}" stroke-width="11" stroke-linecap="round"/>'
                f'<circle cx="{cx+12}" cy="{cy-12}" r="13" fill="{WHITE}"/><circle cx="{cx+17}" cy="{cy-17}" r="6" fill="{GREEN}"/>')
    if kind == 'search':
        return (f'<circle cx="{cx-5}" cy="{cy-5}" r="15" fill="none" stroke="{WHITE}" stroke-width="7"/>'
                f'<path d="M{cx+6},{cy+6} L{cx+20},{cy+20}" stroke="{WHITE}" stroke-width="8" stroke-linecap="round"/>')
    return (f'<circle cx="{cx-12}" cy="{cy+13}" r="8" fill="none" stroke="{WHITE}" stroke-width="5"/><circle cx="{cx+12}" cy="{cy+13}" r="8" fill="none" stroke="{WHITE}" stroke-width="5"/>'
            f'<path d="M{cx-7},{cy+6} L{cx+14},{cy-22} M{cx+7},{cy+6} L{cx-14},{cy-22}" stroke="{WHITE}" stroke-width="5" stroke-linecap="round"/>')

def scene5(lt, t):
    bd = backdrop('#D8EFDF', '#B5DEC2', 'dots', t)
    k = back((lt - 0.05) / 0.45)
    op, body = board(232, 230, 616, 250, WHITE, k, 0, nails=True)
    old = 'Comprehensive solutions.'
    fit(old, 'PNun', 36, 616 - 80)
    ow = tw(old, 'PNun', 36)
    body += T(540, 300, old, 'PNun', 36, GREY)
    sk = clamp((lt - 0.6) / 0.5)
    if sk > 0:
        body += f'<path d="M{540-ow/2-6:.1f},288 L{540-ow/2-6+(ow+12)*sk:.1f},288" stroke="{RED}" stroke-width="7" stroke-linecap="round"/>'
    no = pop(lt, 1.1, 0.4)
    for s in ('Leaky faucet?', 'We fix that.'):
        fit(s, 'PFred', 54, 616 - 80)
    body += f'<g opacity="{no:.2f}" transform="translate(0,{12*(1-no):.1f})">' + T(540, 378, 'Leaky faucet?', 'PFred', 54, BLUE) + T(540, 444, 'We fix that.', 'PFred', 54, GREEN) + '</g>'
    bd += op + body + '</g>'
    cols = [BLUE, GREEN, ORANGE, '#7A5BC7']
    for j, (kind, l1, l2) in enumerate(TIPS):
        ck = back((lt - (1.7 + 0.55 * j)) / 0.4)
        if ck <= 0: continue
        x, y, w, h = 470, 548 + j * 120, 426, 104
        fit(l1, 'PNun', 32, w - 120); fit(l2, 'PNun', 32, w - 120)
        cx, cy = x + w / 2, y + h / 2
        c = (f'<g transform="translate({cx},{cy}) scale({ck:.3f}) translate({-cx},{-cy})">'
             + soft_shadow(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="#000"/>', 5, 7, 0.25)
             + frect(x, y, w, h, 22, CREAM, True, 2.5, 8)
             + fcirc(x + 56, cy, 36, cols[j], False, 2.5) + tip_icon(kind, x + 56, cy)
             + T(x + 108, y + 46, esc(l1), 'PNun', 32, INK, 'start') + T(x + 108, y + 84, esc(l2), 'PNun', 32, cols[j] if j != 2 else shade(ORANGE, 0.85), 'start')
             + '</g>')
        bd += c
    a = puppet(PAT, 262, t, pose=('type', 'type'), mood='happy' if lt > 1.2 else 'neutral', talk=talking(t, 2.0 < lt < 5.0, 1),
               gaze=(0.2, 0.8), tilt=3 * math.sin(t * 2.5), rise=1.0)
    a += laptop(262, t, GREEN)
    return stage(lt, t, 4, bd, a)

def scene6(lt, t):
    bd = backdrop('#CDE0FA', '#A6C3EE', 'stripes', t)
    k = back((lt - 0.05) / 0.45)
    op, body = browser(250, 224, 580, 240, "Pat's Plumbing", k)
    for s in ('Leaky faucet?', 'We fix that.'):
        fit(s, 'PFred', 52, 580 - 80)
    body += T(540, 356, 'Leaky faucet?', 'PFred', 52, BLUE) + T(540, 424, 'We fix that.', 'PFred', 52, GREEN)
    bd += op + body + '</g>'
    ring = lt > 0.8
    a = puppet(PAT, 290, t, pose=('ear', 'ledge'), props=('phone', None), mood='happy', talk=talking(t, lt > 1.2, 0.5),
               gaze=(0.6, 0), tilt=4, rise=1.0)
    b = puppet(JUNE, 780, t, pose=('ledge', 'ear'), props=(None, 'phone'), mood='happy', talk=talking(t, lt > 0.6, 2.2),
               gaze=(-0.6, 0), tilt=-4, rise=1.0)
    w = ''
    if ring:
        for j in range(3):
            ph = ((t * 1.6) + j / 3) % 1
            w += f'<path d="M{540-40-ph*60:.1f},{700-30-ph*20:.1f} Q{540-60-ph*70:.1f},{700:.1f} {540-40-ph*60:.1f},{700+30+ph*20:.1f}" stroke="{BLUE}" stroke-width="6" fill="none" stroke-linecap="round" opacity="{1-ph:.2f}"/>'
            w += f'<path d="M{540+40+ph*60:.1f},{700-30-ph*20:.1f} Q{540+60+ph*70:.1f},{700:.1f} {540+40+ph*60:.1f},{700+30+ph*20:.1f}" stroke="{GREEN}" stroke-width="6" fill="none" stroke-linecap="round" opacity="{1-ph:.2f}"/>'
        w += fcirc(540, 700, 34, WHITE, False, 2.5)
        w += f'<path d="M527,684 Q522,700 532,714 L540,708 Q536,700 538,692 Z M534,682 L544,676 L550,690 L541,694 Z M534,716 L544,710 L552,722 L542,728 Z" fill="{GREEN}"/>'
    return stage(lt, t, 5, bd, a + b + w)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    bd = backdrop(BLUE, shade(BLUE, 0.85), 'stars', t, ((205, 330), (875, 330), (205, 560), (875, 560), (540, 905)))
    k = ease(lt / 0.5)
    lw = 560; lh = lw * 287 / 900
    bd += f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{246 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>'
    hk = pop(lt, 0.25, 0.45)
    for s in ('Make your site', 'speak customer.'):
        fit(s, 'PFred', 82, 660)
    st = f'stroke="{shade(BLUE,0.6)}" stroke-width="9" paint-order="stroke"'
    bd += f'<g opacity="{hk:.2f}">' + T(540, 576, 'Make your site', 'PFred', 82, WHITE, extra=st) + T(540, 670, 'speak customer.', 'PFred', 82, YEL, extra=st) + '</g>'
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    fit('Send me a DM', 'PMontXB', 52, 560 - 80)
    btn = (f'<rect x="-280" y="-58" width="560" height="116" rx="58" fill="#0B2A5C" opacity="0.35" transform="translate(7,9)" filter="url(#soft)"/>'
           + frect(-280, -58, 560, 116, 58, YEL, True, 3, 10) + T(0, 18, 'Send me a DM', 'PMontXB', 52, INK))
    bd += f'<g opacity="{bk:.2f}" transform="translate(540,772) scale({pul*(0.9+0.1*bk):.3f})">{btn}</g>'
    a = puppet(PAT, 310, t, pose=('down', 'down'), mood='happy', gaze=(0.3, -0.4), tilt=8 * math.sin(t * 3), rise=(lt - 0.6) / 0.6, off=340, bob_amp=6, spring=False)
    b = puppet(JUNE, 770, t, pose=('down', 'down'), mood='happy', gaze=(-0.3, -0.4), tilt=-8 * math.sin(t * 3 + 1), rise=(lt - 0.75) / 0.6, off=340, bob_amp=6, spring=False)
    body = stage(lt, t, 6, bd, a + b, 0.6)
    # booth panel carries the web address in a cream box
    uk = pop(lt, 0.7, 0.4)
    fit('thirdhandai.com', 'PMontB', 48, 560 - 80)
    body += (f'<g opacity="{uk:.2f}">' + soft_shadow('<rect x="260" y="1252" width="560" height="112" rx="30" fill="#000"/>', 6, 9, 0.35)
             + frect(260, 1252, 560, 112, 30, CREAM, True, 3, 10) + T(540, 1325, 'thirdhandai.com', 'PMontB', 48, BLUE) + '</g>')
    return body

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def draw_scene(i, lt, t):
    body = SCENE_FN[i](lt, t)
    if i < 6:
        body += caption(i, lt)
    body += audience(t, cheer=clamp((lt - 0.4) / 0.5) if i == 6 else 0.0)
    return body

STATIC_DEFS = ('<filter id="soft" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="7"/></filter>'
               '<radialGradient id="spot"><stop offset="0" stop-color="#FFF6D0" stop-opacity="0.5"/><stop offset="0.6" stop-color="#FFF6D0" stop-opacity="0.15"/><stop offset="1" stop-color="#FFF6D0" stop-opacity="0"/></radialGradient>'
               '<radialGradient id="bulbglow"><stop offset="0" stop-color="#FFE9A0" stop-opacity="0.9"/><stop offset="1" stop-color="#FFE9A0" stop-opacity="0"/></radialGradient>'
               f'<linearGradient id="floorg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{FLOOR}"/><stop offset="1" stop-color="#1A1222"/></linearGradient>')

def frame_svg(n):
    t = n / FPS
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s - 1e-9)
    s, e = SCENES[i]
    parts = []
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    if i > 0 and a < 1:
        parts.append(draw_scene(i - 1, t - SCENES[i - 1][0], t))
    parts.append(f'<g opacity="{a:.3f}">{draw_scene(i, t - s, t)}</g>')
    body = ''.join(parts)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs>{STATIC_DEFS}{gdefs()}</defs>{body}</svg>')

# ---------------- felt fiber grain ----------------
_GRAIN = None
def grain():
    global _GRAIN
    if _GRAIN is None:
        rng = np.random.default_rng(5)
        fine = rng.normal(0, 1, (H, W)).astype(np.float32)
        img = Image.fromarray(((fine * 40) + 128).clip(0, 255).astype(np.uint8))
        fib = np.asarray(img.filter(ImageFilter.BoxBlur(1)), dtype=np.float32)
        fib = (fib - 128) / 40
        mott = np.array(Image.fromarray(((rng.normal(0, 1, (H // 10, W // 10)) * 40) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(5)), dtype=np.float32)
        mott = (mott - 128) / 40
        _GRAIN = (0.5 + fine * 0.022 + fib * 0.03 + mott * 0.018).astype(np.float32)[..., None]
    return _GRAIN

def feltify(path):
    im = np.asarray(Image.open(path).convert('RGB'), dtype=np.float32) / 255
    B = grain()
    out = (1 - 2 * B) * im * im + 2 * B * im
    Image.fromarray((out.clip(0, 1) * 255 + 0.5).astype(np.uint8)).save(path)

def render_to(n, out):
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(n).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode()[:2000])
    feltify(out)

FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))
def render(n):
    render_to(n, os.path.join(FRAMEDIR, f'f{n:04d}.png'))
    return n

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        outdir = os.environ.get('STILLDIR', HERE)
        os.makedirs(outdir, exist_ok=True)
        for tt in sys.argv[2:]:
            n = int(round(float(tt) * FPS))
            render_to(n, os.path.join(outdir, f'still_{float(tt):05.2f}.png'))
        sys.exit()
    os.makedirs(FRAMEDIR, exist_ok=True)
    N = int(round(DUR * FPS))
    with Pool(os.cpu_count() or 4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=4)):
            if k % 50 == 0: print(k, '/', N, flush=True)
    print('done', N)
