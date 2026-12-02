#!/usr/bin/env python3
"""Third Hand AI reel: "Will AI recommend your business?" (fortune teller booth).
Story: a friendly fortune teller reads four cards for an example taco truck (Lupe's Tacos) so AI assistants
can read it clearly: matching info everywhere, plain-word answers, menu as real text, fresh reviews.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (see fonts.py)."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people_base import figure

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#1A1D26'; WHITE = '#FFFFFF'; CREAM = '#FFF3DC'; CREAM2 = '#F6E3BC'; GREY = '#6B6157'
NIGHT = '#22093A'; VEL1 = '#3A1257'; VEL2 = '#45176A'; DRAPE = '#6B1E57'; DRAPE2 = '#8A2A6E'
MAG = '#C2367A'; MAGD = '#9C2160'; GOLD = '#F2B632'; GOLDD = '#C98A12'; GOLDL = '#FFD86B'
TEAL = '#1F8A8A'; TEALL = '#2FB7AE'; TEALD = '#14605F'
BLUE = '#2A73D9'; BLUED = '#1450A8'; GREEN = '#1A845C'; GREENL = '#2BBF7F'; RED = '#E5484D'
CTA_BG = '#1B1447'; HL = '#A3245F'

SCENES = [(0.0, 3.0), (3.0, 6.6), (6.6, 10.2), (10.2, 13.8), (13.8, 17.4), (17.4, 21.0), (21.0, 24.8)]
DUR = SCENES[-1][1]
FADE = 0.4
STAGE_TOP, BAND_TOP = 300, 1440
CAP = (90, 1165, 900, 250)   # caption box x, y, w, h

CAPTIONS = [
    None,
    ('More people now ask AI *who is good near them.*', 'chat'),
    ('Make your name, area, phone and hours *match everywhere.*', 'match'),
    ('Answer real customer questions *in plain words on your site.*', 'qa'),
    ('Type your menu and services out *as real text, not just photos.*', 'text'),
    ('Keep fresh reviews coming. *More to read, better odds.*', 'star'),
    None,
]
LABELS = ['A READING FOR YOUR BUSINESS', 'THE QUESTION', 'CARD I: THE MIRROR', 'CARD II: THE SCROLL',
          'CARD III: THE MENU', 'CARD IV: THE CROWD', 'BOOK YOUR READING']

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def inout(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def back(x):
    x = clamp(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def fit(text, font, size, maxw, floor=30):
    while tw(text, font, size) > maxw and size > floor: size -= 1
    assert tw(text, font, size) <= maxw, (text, size, tw(text, font, size), maxw)
    return size

def TF(x, y, s, font, size, fill, maxw, anchor='middle', extra=''):
    return T(x, y, s, font, fit(s, font, size, maxw), fill, anchor, extra)

def popg(inner, cx, cy, k):
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k*2):.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

def fadein(inner, k, dx=0, dy=0):
    if k <= 0: return ''
    return f'<g opacity="{k:.3f}" transform="translate({(1-k)*dx:.1f},{(1-k)*dy:.1f})">{inner}</g>'

def star4(x, y, r, fill, op=1.0):
    d = f'M{x},{y-r} Q{x+r*0.18},{y-r*0.18} {x+r},{y} Q{x+r*0.18},{y+r*0.18} {x},{y+r} Q{x-r*0.18},{y+r*0.18} {x-r},{y} Q{x-r*0.18},{y-r*0.18} {x},{y-r} Z'
    return f'<path d="{d}" fill="{fill}" opacity="{op:.3f}"/>'

def star5(x, y, r, fill, stroke=INK, sw=3):
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append(f'{x + rr*math.cos(a):.1f},{y + rr*math.sin(a):.1f}')
    return f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"/>'

# ---------------- icons (about 48x48, centred) ----------------
def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    sw = 'fill="none" stroke="%s" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"' % c
    if kind == 'chat':
        g += f'<path d="M-22,-18 H22 Q26,-18 26,-14 V8 Q26,12 22,12 H-4 L-14,22 V12 H-22 Q-26,12 -26,8 V-14 Q-26,-18 -22,-18 Z" {sw}/>' \
             f'<circle cx="-11" cy="-3" r="3.5" fill="{c}"/><circle cx="0" cy="-3" r="3.5" fill="{c}"/><circle cx="11" cy="-3" r="3.5" fill="{c}"/>'
    elif kind == 'match':
        g += f'<rect x="-24" y="-18" width="18" height="36" rx="3" {sw}/><rect x="6" y="-18" width="18" height="36" rx="3" {sw}/><path d="M-3,-4 H3 M-3,4 H3" {sw}/>'
    elif kind == 'qa':
        g += f'<path d="M-24,-22 H24 V22 H-24 Z" {sw}/><path d="M-14,-10 H14 M-14,0 H8 M-14,10 H12" {sw}/>'
    elif kind == 'text':
        g += f'<path d="M-20,-20 H20 M0,-20 V22 M-9,22 H9" {sw}/>'
    elif kind == 'star':
        pts = []
        for k in range(10):
            a = -math.pi / 2 + k * math.pi / 5; rr = 24 if k % 2 == 0 else 10.5
            pts.append(f'{rr*math.cos(a):.1f},{rr*math.sin(a)+2:.1f}')
        g += f'<polygon points="{" ".join(pts)}" fill="{c}" stroke="{c}" stroke-width="3" stroke-linejoin="round"/>'
    elif kind == 'globe':
        g += f'<circle r="22" {sw}/><ellipse rx="10" ry="22" {sw}/><path d="M-22,0 H22 M-18,-11 H18 M-18,11 H18" {sw}/>'
    elif kind == 'pin':
        g += f'<path d="M0,24 C-8,12 -18,2 -18,-8 A18,18 0 0 1 18,-8 C18,2 8,12 0,24 Z" {sw}/><circle cx="0" cy="-8" r="6" fill="{c}"/>'
    elif kind == 'heart':
        g += f'<path d="M0,20 C-30,0 -26,-22 -12,-22 C-5,-22 -1,-17 0,-13 C1,-17 5,-22 12,-22 C26,-22 30,0 0,20 Z" {sw}/>'
    elif kind == 'check':
        g += f'<path d="M-14,0 l9,10 l19,-20" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'x':
        g += f'<path d="M-11,-11 L11,11 M11,-11 L-11,11" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round"/>'
    elif kind == 'eye':
        g += f'<path d="M-24,0 Q0,-22 24,0 Q0,22 -24,0 Z" {sw}/><circle r="7" fill="{c}"/>'
    elif kind == 'sparkle':
        g += star4(0, 0, 22, c) + star4(17, -15, 8, c)
    elif kind == 'photo':
        g += f'<rect x="-22" y="-18" width="44" height="36" rx="4" {sw}/><path d="M-16,12 L-4,-2 L4,6 L10,0 L16,12" {sw}/><circle cx="10" cy="-8" r="4" fill="{c}"/>'
    return g + '</g>'

# ---------------- backgrounds ----------------
STAR_CACHE = {}
STARPTS = []
_k = 0
for gy in range(340, 1420, 84):
    for gx in range(96, 1000, 92):
        _k += 1
        jx = ((_k * 37) % 41) - 20; jy = ((_k * 53) % 37) - 18
        STARPTS.append((gx + jx, gy + jy, 5 + (_k * 7) % 6, (_k * 0.77) % 6.28))

def stars(keep, t, col=GOLDL):
    g = []
    for x, y, r, ph in STARPTS:
        if x < 80 or x > 1000: continue
        bad = False
        for (a, b, c, d) in keep:
            if a - 24 - r < x < c + 24 + r and b - 24 - r < y < d + 24 + r: bad = True; break
        if bad: continue
        op = 0.25 + 0.55 * (0.5 + 0.5 * math.sin(t * 2.2 + ph))
        g.append(star4(x, y, r, col, op))
    return ''.join(g)

def drapes(t):
    g = []
    for side in (0, 1):
        sway = 3 * math.sin(t * 1.1 + side)
        if side == 0:
            d = (f'M0,{STAGE_TOP} H62 Q44,600 {30+sway:.1f},880 Q22,920 26,960 Q40,1200 58,{BAND_TOP} H0 Z')
            tie = (20, 900)
        else:
            d = (f'M{W},{STAGE_TOP} H{W-62} Q{W-44},600 {W-30-sway:.1f},880 Q{W-22},920 {W-26},960 Q{W-40},1200 {W-58},{BAND_TOP} H{W} Z')
            tie = (W - 20, 900)
        g.append(f'<path d="{d}" fill="{DRAPE}" stroke="{INK}" stroke-width="3"/>')
        xs = (14, 30) if side == 0 else (W - 14, W - 30)
        for xx in xs:
            g.append(f'<path d="M{xx},{STAGE_TOP+6} Q{xx+(4 if side==0 else -4)},700 {xx},{BAND_TOP-6}" stroke="{DRAPE2}" stroke-width="5" fill="none" opacity="0.8"/>')
        g.append(f'<rect x="{tie[0]-16}" y="{tie[1]-12}" width="32" height="24" rx="8" fill="{GOLD}" stroke="{INK}" stroke-width="3"/>')
    return ''.join(g)

def stage_bg(i, keep, t):
    if i == 6:
        return (f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="{CTA_BG}"/>' + stars(keep, t))
    g = [f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="{VEL1}"/>']
    for x in range(0, W, 120):
        g.append(f'<rect x="{x+60}" y="{STAGE_TOP}" width="60" height="{BAND_TOP-STAGE_TOP}" fill="{VEL2}"/>')
    g.append(stars(keep, t))
    g.append(drapes(t))
    return ''.join(g)

# ---------------- top band: tent valance, sign, swinging lanterns ----------------
def lantern(px, t, ph):
    ang = 7 * math.sin(t * 1.6 + ph)
    body = (f'<path d="M0,0 V58" stroke="{GOLD}" stroke-width="4"/>'
            f'<path d="M-22,58 H22 L28,70 H-28 Z" fill="{GOLDD}" stroke="{INK}" stroke-width="3"/>'
            f'<rect x="-26" y="70" width="52" height="68" rx="10" fill="{GOLDL}" stroke="{INK}" stroke-width="3"/>')
    fl = 0.75 + 0.25 * math.sin(t * 11 + ph) * math.sin(t * 7.3)
    body += f'<ellipse cx="0" cy="104" rx="{12*fl:.1f}" ry="{20*fl:.1f}" fill="#FF9F2E"/><ellipse cx="0" cy="108" rx="6" ry="10" fill="#FFF1B0"/>'
    body += (f'<path d="M-14,70 V138 M14,70 V138" stroke="{GOLDD}" stroke-width="3"/>'
             f'<path d="M-28,138 H28 L20,150 H-20 Z" fill="{GOLDD}" stroke="{INK}" stroke-width="3"/>')
    return f'<g transform="translate({px},16) rotate({ang:.2f})">{body}</g>'

def top_band(t, i, lt):
    g = [f'<rect x="0" y="0" width="{W}" height="{STAGE_TOP}" fill="{NIGHT}"/>']
    g.append(lantern(66, t, 0)); g.append(lantern(W - 66, t, 1.9))
    g.append(f'<rect x="140" y="24" width="800" height="166" rx="22" fill="{VEL1}" stroke="{GOLD}" stroke-width="5"/>')
    g.append(f'<rect x="152" y="36" width="776" height="142" rx="16" fill="none" stroke="{GOLDD}" stroke-width="2"/>')
    g.append(TF(540, 104, 'THE AI ORACLE', 'FDeco', 62, GOLD, 700))
    k = pop(lt, 0.05, 0.3) if i > 0 else 1
    g.append(f'<g opacity="{k:.3f}">' + TF(540, 156, LABELS[i], 'FCinzel', 32, CREAM, 700) + '</g>')
    for n, x in enumerate((176, 904)):
        op = 0.5 + 0.5 * math.sin(t * 3 + n * 2)
        g.append(star4(x, 104, 14, GOLDL, op))
    # valance: rope + scallops with tassels
    g.append(f'<path d="M0,206 H{W}" stroke="{GOLD}" stroke-width="6"/>')
    sc = []
    n = 9; w = W / n
    d = f'M0,210'
    for k in range(n):
        x0 = k * w; dep = 52 + 4 * math.sin(t * 2 + k)
        d += f' Q{x0 + w/2:.1f},{210 + dep*2:.1f} {x0 + w:.1f},210'
    d += ' Z'
    sc.append(f'<path d="{d}" fill="{MAG}" stroke="{INK}" stroke-width="3"/>')
    d2 = 'M0,212'
    for k in range(n):
        x0 = k * w; dep = 40 + 4 * math.sin(t * 2 + k)
        d2 += f' Q{x0 + w/2:.1f},{212 + dep*2:.1f} {x0 + w:.1f},212'
    sc.append(f'<path d="{d2}" fill="none" stroke="{GOLD}" stroke-width="4"/>')
    for k in range(n):
        x0 = k * w + w / 2; dep = 52 + 4 * math.sin(t * 2 + k)
        yb = 210 + dep
        sw = 6 * math.sin(t * 2.6 + k * 0.9)
        sc.append(f'<path d="M{x0:.1f},{yb:.1f} L{x0+sw*0.3:.1f},{yb+10:.1f}" stroke="{GOLD}" stroke-width="4"/>'
                  f'<path d="M{x0+sw*0.3-7:.1f},{yb+10:.1f} H{x0+sw*0.3+7:.1f} L{x0+sw+5:.1f},{yb+24:.1f} H{x0+sw-5:.1f} Z" fill="{GOLD}" stroke="{INK}" stroke-width="2"/>')
    g.append(''.join(sc))
    return ''.join(g)

# ---------------- bottom band: the reading table ----------------
def candle(x, t, ph):
    g = [f'<ellipse cx="{x}" cy="1652" rx="46" ry="12" fill="{GOLDD}" stroke="{INK}" stroke-width="3"/>',
         f'<rect x="{x-28}" y="1548" width="56" height="104" rx="6" fill="{CREAM}" stroke="{INK}" stroke-width="3"/>',
         f'<path d="M{x-28},1560 Q{x-18},1576 {x-14},1560 Q{x-10},1592 {x-4},1562" fill="none" stroke="#E9D3A8" stroke-width="4"/>',
         f'<path d="M{x},1548 V1534" stroke="{INK}" stroke-width="3"/>']
    fl = 0.8 + 0.2 * math.sin(t * 13 + ph) * math.sin(t * 5.1 + ph)
    sw = 3 * math.sin(t * 6 + ph)
    g.append(f'<path d="M{x},1532 Q{x-14*fl:.1f},{1514:.1f} {x+sw:.1f},{1532-46*fl:.1f} Q{x+14*fl:.1f},1514 {x},1532 Z" fill="#FF9F2E"/>')
    g.append(f'<path d="M{x},1530 Q{x-6},1520 {x+sw*0.6:.1f},{1532-24*fl:.1f} Q{x+6},1520 {x},1530 Z" fill="#FFF1B0"/>')
    return ''.join(g)

DECK_SYMS = ['sun', 'moon', 'eye', 'star']
def card_sym(kind, cx, cy, s, col):
    if kind == 'sun':
        g = f'<circle cx="{cx}" cy="{cy}" r="{16*s:.1f}" fill="{col}"/>'
        for k in range(8):
            a = k * math.pi / 4
            g += f'<path d="M{cx+24*s*math.cos(a):.1f},{cy+24*s*math.sin(a):.1f} L{cx+32*s*math.cos(a):.1f},{cy+32*s*math.sin(a):.1f}" stroke="{col}" stroke-width="{5*s:.1f}" stroke-linecap="round"/>'
        return g
    if kind == 'moon':
        return f'<path d="M{cx+6*s:.1f},{cy-28*s:.1f} A28,28 0 1 0 {cx+28*s:.1f},{cy+10*s:.1f} A22,22 0 1 1 {cx+6*s:.1f},{cy-28*s:.1f} Z" fill="{col}" transform=""/>'
    if kind == 'eye':
        return icon('eye', cx, cy, s * 1.1, col)
    return star5(cx, cy, 28 * s, col, col, 2)

def deck(x, t):
    g = []
    for k in range(4, 0, -1):
        g.append(f'<rect x="{x-56+k*3}" y="{1494-k*3}" width="112" height="160" rx="12" fill="{VEL2}" stroke="{INK}" stroke-width="3"/>')
    period = 1.6
    n = int(t // period); ph = (t % period) / period
    sym = DECK_SYMS[n % 4]
    # flip: back (0..0.25) -> narrow (0.25..0.45) -> face
    if ph < 0.3: sx = 1 - ph / 0.3; face = False
    elif ph < 0.6: sx = (ph - 0.3) / 0.3; face = True
    else: sx = 1; face = True
    if ph < 0.3: face = False
    sx = max(sx, 0.02)
    if face:
        inner = (f'<rect x="-56" y="-80" width="112" height="160" rx="12" fill="{CREAM}" stroke="{INK}" stroke-width="3"/>'
                 f'<rect x="-46" y="-70" width="92" height="140" rx="8" fill="none" stroke="{GOLDD}" stroke-width="3"/>'
                 + card_sym(sym, 0, 0, 1.0, MAG))
    else:
        inner = (f'<rect x="-56" y="-80" width="112" height="160" rx="12" fill="{MAG}" stroke="{INK}" stroke-width="3"/>'
                 f'<rect x="-46" y="-70" width="92" height="140" rx="8" fill="none" stroke="{GOLD}" stroke-width="3"/>'
                 + star4(0, 0, 26, GOLD))
    g.append(f'<g transform="translate({x},{1574}) scale({sx:.3f},1)">{inner}</g>')
    return ''.join(g)

def pendulum(x, t):
    g = [f'<rect x="{x-96}" y="1640" width="192" height="16" rx="6" fill="{GOLDD}" stroke="{INK}" stroke-width="3"/>',
         f'<rect x="{x-82}" y="1478" width="12" height="164" fill="{GOLDD}" stroke="{INK}" stroke-width="3"/>',
         f'<rect x="{x+70}" y="1478" width="12" height="164" fill="{GOLDD}" stroke="{INK}" stroke-width="3"/>',
         f'<rect x="{x-92}" y="1468" width="184" height="16" rx="6" fill="{GOLD}" stroke="{INK}" stroke-width="3"/>']
    ang = 20 * math.sin(t * 2.4)
    p = (f'<path d="M0,0 V96" stroke="{GOLDL}" stroke-width="3"/>'
         f'<path d="M0,96 L-16,118 L0,150 L16,118 Z" fill="{TEALL}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
         f'<path d="M0,100 L-6,118 L0,138" fill="none" stroke="#C8FFF8" stroke-width="3"/>')
    g.append(f'<g transform="translate({x},1484) rotate({ang:.2f})">{p}</g>')
    return ''.join(g)

def hourglass(x, t):
    k = (t % 6) / 6
    g = [f'<rect x="{x-58}" y="1474" width="116" height="14" rx="5" fill="{GOLDD}" stroke="{INK}" stroke-width="3"/>',
         f'<rect x="{x-58}" y="1640" width="116" height="14" rx="5" fill="{GOLDD}" stroke="{INK}" stroke-width="3"/>']
    glass = f'M{x-40},1488 H{x+40} Q{x+40},1530 {x+6},1564 Q{x+40},1598 {x+40},1640 H{x-40} Q{x-40},1598 {x-6},1564 Q{x-40},1530 {x-40},1488 Z'
    g.append(f'<path d="{glass}" fill="#E8F6FF" opacity="0.5" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<clipPath id="hg"><path d="{glass}"/></clipPath>')
    top = 1500 + 50 * k; bot = 1636 - 50 * k
    sand = (f'<rect x="{x-40}" y="{top:.1f}" width="80" height="{1564-top:.1f}" fill="{GOLD}"/>'
            f'<rect x="{x-40}" y="{bot:.1f}" width="80" height="{1640-bot:.1f}" fill="{GOLD}"/>'
            f'<path d="M{x},1564 V{bot:.1f}" stroke="{GOLD}" stroke-width="4"/>')
    g.append(f'<g clip-path="url(#hg)">{sand}</g>')
    g.append(f'<path d="M{x-50},1488 V1640 M{x+50},1488 V1640" stroke="{GOLDD}" stroke-width="6"/>')
    return ''.join(g)

def bottom_band(t):
    g = [f'<rect x="0" y="{BAND_TOP}" width="{W}" height="{H-BAND_TOP}" fill="{NIGHT}"/>',
         f'<rect x="0" y="{BAND_TOP}" width="{W}" height="16" fill="{GOLD}"/>',
         f'<rect x="0" y="{BAND_TOP+16}" width="{W}" height="240" fill="{MAGD}"/>']
    for x in range(0, W, 60):
        g.append(f'<rect x="{x}" y="{BAND_TOP+16}" width="30" height="240" fill="{MAG}" opacity="0.35"/>')
    g.append(candle(100, t, 0)); g.append(deck(270, t)); g.append(pendulum(540, t))
    g.append(hourglass(790, t)); g.append(candle(980, t, 2.2))
    # cloth front edge with swaying tassels
    g.append(f'<rect x="0" y="1696" width="{W}" height="14" fill="{GOLD}" stroke="{INK}" stroke-width="2"/>')
    for k in range(18):
        x = 30 + k * 60
        sw = 5 * math.sin(t * 2.8 + k * 0.7)
        g.append(f'<path d="M{x},1710 L{x+sw*0.3:.1f},1722" stroke="{GOLD}" stroke-width="4"/>'
                 f'<path d="M{x+sw*0.3-8:.1f},1722 H{x+sw*0.3+8:.1f} L{x+sw+6:.1f},1750 H{x+sw-6:.1f} Z" fill="{GOLD}" stroke="{INK}" stroke-width="2"/>')
    # embroidered strip with drifting moon phases
    g.append(f'<rect x="30" y="1780" width="1020" height="110" rx="20" fill="{VEL1}" stroke="{GOLD}" stroke-width="4"/>')
    off = (t * 40) % 130
    sym = []
    for k in range(-1, 10):
        cx = 60 + k * 130 - off + 65
        lo, hi = 30 + 30 + 22, 1050 - 30 - 22
        if cx < lo or cx > hi: continue
        op = clamp((cx - lo) / 50) * clamp((hi - cx) / 50)
        ph = k % 4
        if ph == 0: e = f'<circle cx="{cx:.1f}" cy="1835" r="22" fill="{GOLDL}"/>'
        elif ph == 1: e = f'<path d="M{cx+4:.1f},1813 A22,22 0 1 0 {cx+22:.1f},1843 A17,17 0 1 1 {cx+4:.1f},1813 Z" fill="{GOLDL}"/>'
        elif ph == 2: e = star4(cx, 1835, 22, GOLDL)
        else: e = f'<circle cx="{cx:.1f}" cy="1835" r="22" fill="none" stroke="{GOLDL}" stroke-width="4"/>'
        sym.append(f'<g opacity="{op:.3f}">{e}</g>')
    g.append(''.join(sym))
    return ''.join(g)

# ---------------- crystal ball ----------------
_bid = [0]
def ball(cx, cy, r, t, inner='', clear=0.0):
    _bid[0] += 1; cid = f'cb{_bid[0]}'
    g = [f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#4B2C8A" stroke="{INK}" stroke-width="4"/>',
         f'<clipPath id="{cid}"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r-8:.1f}"/></clipPath>']
    m = [f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#7A55C9"/>']
    dense = 1 - 0.7 * clamp(clear)
    for k, col in enumerate(('#F7C6F0', '#BFF3FF', '#FFFFFF', '#E7B7FF')):
        a = t * (0.9 + 0.25 * k) + k * 1.57
        mx = cx + r * 0.32 * math.cos(a); my = cy + r * 0.26 * math.sin(a * 1.2)
        m.append(f'<ellipse cx="{mx:.1f}" cy="{my:.1f}" rx="{r*0.62:.1f}" ry="{r*0.36:.1f}" fill="{col}" opacity="{0.3*dense:.3f}" transform="rotate({math.degrees(a)*0.6:.1f},{mx:.1f},{my:.1f})"/>')
    m.append(f'<ellipse cx="{cx-r*0.38:.1f}" cy="{cy-r*0.42:.1f}" rx="{r*0.2:.1f}" ry="{r*0.12:.1f}" fill="#FFFFFF" opacity="0.7" transform="rotate(-35,{cx-r*0.38:.1f},{cy-r*0.42:.1f})"/>')
    m.append(inner)
    g.append(f'<g clip-path="url(#{cid})">{"".join(m)}</g>')
    g.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r-6:.1f}" fill="none" stroke="#C9B6FF" stroke-width="3" opacity="0.7"/>')
    return ''.join(g)

def ball_stand(cx, top, r):
    w = r * 0.9
    return (f'<path d="M{cx-w*0.7:.1f},{top:.1f} H{cx+w*0.7:.1f} L{cx+w:.1f},{top+r*0.34:.1f} H{cx-w:.1f} Z" fill="{GOLD}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M{cx-w*0.55:.1f},{top+r*0.17:.1f} H{cx+w*0.55:.1f}" stroke="{GOLDD}" stroke-width="4"/>')

# ---------------- the fortune teller (bust behind a small draped table) ----------------
SEER = dict(skin='#B9784F', hair='#2A1712', blouse=TEAL, shawl=MAG, scarf='#F2873A')
def seer(cx, table_y, s, t, ball_inner='', clear=0.0, mood='smile', drape_h=110):
    y0 = table_y + 250 * s
    skin = SEER['skin']; sk2 = '#9E6240'; hair = SEER['hair']
    def lim(pts, color, w):
        d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
        return (f'<path d="{d}" stroke="{INK}" stroke-width="{w+8}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    b = []
    # curls behind shoulders
    b.append(f'<path d="M-50,-548 C-70,-520 -74,-470 -62,-440 Q0,-430 62,-440 C74,-470 70,-520 50,-548 Z" fill="{hair}" stroke="{INK}" stroke-width="4"/>')
    for sx in (-1, 1):
        for k in range(3):
            b.append(f'<circle cx="{sx*(56+k*2)}" cy="{-520+k*26}" r="13" fill="{hair}" stroke="{INK}" stroke-width="3"/>')
    b.append(f'<rect x="-13" y="-484" width="26" height="42" fill="{skin}" stroke="{INK}" stroke-width="4"/><rect x="-11" y="-470" width="22" height="10" fill="{sk2}"/>')
    torso = 'M-64,-452 Q-80,-448 -78,-420 L-74,-230 Q0,-222 74,-230 L78,-420 Q80,-448 64,-452 Q40,-460 18,-460 L0,-442 L-18,-460 Q-40,-460 -64,-452 Z'
    b.append(f'<path d="{torso}" fill="{SEER["blouse"]}" stroke="{INK}" stroke-width="4"/>')
    b.append(f'<path d="M-18,-460 Q0,-436 18,-460" fill="none" stroke="{TEALD}" stroke-width="5"/>')
    # shawl over shoulders with swaying fringe
    shawl = 'M-70,-450 Q-84,-424 -80,-382 L0,-322 L80,-382 Q84,-424 70,-450 Q40,-462 22,-458 L0,-420 L-22,-458 Q-40,-462 -70,-450 Z'
    b.append(f'<path d="{shawl}" fill="{SEER["shawl"]}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    b.append(f'<path d="M-62,-400 L0,-352 L62,-400" fill="none" stroke="{GOLD}" stroke-width="4"/>')
    fr = []
    for k in range(2, 9):
        f = k / 8
        for sx in (-1, 1):
            px = sx * (80 - 80 * f); py = -382 + 60 * f
            sw = 3 * math.sin(t * 3 + k * 0.8)
            fr.append(f'<path d="M{px:.1f},{py:.1f} L{px+sw:.1f},{py+14:.1f}" stroke="{GOLD}" stroke-width="3.5" stroke-linecap="round"/>')
    b.append(''.join(fr))
    # coin necklace
    for k in range(7):
        a = math.pi * (0.15 + 0.7 * k / 6)
        b.append(f'<circle cx="{-24*math.cos(a):.1f}" cy="{-454+20*math.sin(a):.1f}" r="5.5" fill="{GOLD}" stroke="{INK}" stroke-width="2"/>')
    # arms: shoulder -> elbow (out and bent) -> hand at the side of the ball
    shL, shR = (-62, -440), (62, -440)
    elL, elR = (-104, -350), (104, -350)
    hL, hR = (-120, -266), (120, -266)
    arms = lim([shL, elL, hL], SEER['blouse'], 30) + lim([shR, elR, hR], SEER['blouse'], 30)
    for el, hd in ((elL, hL), (elR, hR)):
        dx, dy = hd[0] - el[0], hd[1] - el[1]; L = math.hypot(dx, dy)
        arms += f'<path d="M{hd[0]-dx/L*24:.1f},{hd[1]-dy/L*24:.1f} L{hd[0]-dx/L*12:.1f},{hd[1]-dy/L*12:.1f}" stroke="{GOLD}" stroke-width="30"/>'
    # head
    hd = [f'<ellipse cx="-40" cy="-524" rx="8" ry="12" fill="{skin}" stroke="{INK}" stroke-width="4"/><ellipse cx="40" cy="-524" rx="8" ry="12" fill="{skin}" stroke="{INK}" stroke-width="4"/>',
          f'<ellipse cx="0" cy="-526" rx="40" ry="47" fill="{skin}" stroke="{INK}" stroke-width="4"/>']
    # headscarf with coin band and side knot
    hd.append(f'<path d="M-44,-530 C-50,-596 50,-596 44,-530 C34,-552 16,-558 0,-558 C-16,-558 -34,-552 -44,-530 Z" fill="{SEER["scarf"]}" stroke="{INK}" stroke-width="4"/>')
    hd.append(f'<path d="M-42,-546 Q0,-566 42,-546" fill="none" stroke="{GOLD}" stroke-width="5"/>')
    for k in range(5):
        xx = -28 + k * 14; yy = -553 + abs(k - 2) * 3
        hd.append(f'<circle cx="{xx}" cy="{yy+8}" r="5" fill="{GOLD}" stroke="{INK}" stroke-width="2"/>')
    hd.append(f'<path d="M38,-566 Q60,-560 56,-542 Q46,-552 38,-552 Z" fill="{SEER["scarf"]}" stroke="{INK}" stroke-width="3"/>')
    blink = ((t + cx * 0.003) % 3.6) < 0.12
    if blink:
        hd.append(f'<path d="M-22,-528 h13 M9,-528 h13" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    else:
        hd.append(f'<ellipse cx="-15" cy="-528" rx="5" ry="6.5" fill="{INK}"/><ellipse cx="15" cy="-528" rx="5" ry="6.5" fill="{INK}"/>'
                  '<circle cx="-13.5" cy="-530" r="1.8" fill="#FFFFFF"/><circle cx="16.5" cy="-530" r="1.8" fill="#FFFFFF"/>')
        hd.append(f'<path d="M-21,-534 l-5,-4 M21,-534 l5,-4" stroke="{INK}" stroke-width="3" stroke-linecap="round"/>')
    hd.append(f'<path d="M-24,-542 Q-16,-548 -7,-544 M24,-542 Q16,-548 7,-544" stroke="{hair}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
    hd.append(f'<path d="M-1,-522 Q6,-510 -2,-508" stroke="#8A5232" stroke-width="3.5" fill="none" stroke-linecap="round"/>')
    if mood == 'happy':
        hd.append(f'<path d="M-15,-496 Q0,-476 15,-496 Z" fill="#7A2E24" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/><path d="M-9,-495 h18" stroke="#FFFFFF" stroke-width="3"/>')
    elif mood == 'talk':
        o = 4 + 5 * abs(math.sin(t * 9))
        hd.append(f'<ellipse cx="0" cy="-492" rx="10" ry="{o:.1f}" fill="#7A2E24" stroke="{INK}" stroke-width="3"/>')
    else:
        hd.append(f'<path d="M-12,-497 Q0,-487 12,-497" stroke="#7A2E24" stroke-width="4" fill="none" stroke-linecap="round"/>')
    hd.append(f'<ellipse cx="-25" cy="-506" rx="7" ry="4.5" fill="#E07A5F" opacity="0.45"/><ellipse cx="25" cy="-506" rx="7" ry="4.5" fill="#E07A5F" opacity="0.45"/>')
    hd.append(f'<circle cx="-42" cy="-500" r="10" fill="none" stroke="{GOLD}" stroke-width="4"/><circle cx="42" cy="-500" r="10" fill="none" stroke="{GOLD}" stroke-width="4"/>')
    # table: top ellipse and drape with scalloped hem
    dh = drape_h
    tb = [f'<path d="M-180,-250 H180 V{-250+dh-14} Q150,{-250+dh+8} 120,{-250+dh-14} Q90,{-250+dh+8} 60,{-250+dh-14} Q30,{-250+dh+8} 0,{-250+dh-14} Q-30,{-250+dh+8} -60,{-250+dh-14} Q-90,{-250+dh+8} -120,{-250+dh-14} Q-150,{-250+dh+8} -180,{-250+dh-14} Z" fill="{MAG}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>',
          f'<path d="M-180,{-250+dh-34} H180" stroke="{GOLD}" stroke-width="5"/>',
          f'<ellipse cx="0" cy="-250" rx="180" ry="20" fill="{MAGD}" stroke="{INK}" stroke-width="4"/>']
    for k in range(-2, 3):
        tb.append(star4(k * 64, -250 + dh * 0.45, 10, GOLDL, 0.6 + 0.4 * math.sin(t * 2 + k)))
    tr = f'translate({cx:.1f},{y0:.1f}) scale({s:.3f})'
    body = f'<g transform="{tr}">{"".join(b)}{arms}{"".join(hd)}{"".join(tb)}</g>'
    # ball in screen coords so its clip/mist stay crisp
    br = 72 * s; bcx = cx; bcy = y0 + (-338) * s
    st = ball_stand(bcx, y0 - 272 * s, br)
    bl = ball(bcx, bcy, br, t, ball_inner, clear)
    hands = []
    for sx, hdp in ((-1, hL), (1, hR)):
        x, y = hdp
        hands.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="15" ry="17" fill="{skin}" stroke="{INK}" stroke-width="4"/>'
                     f'<ellipse cx="{x - sx*2:.1f}" cy="{y-17:.1f}" rx="6" ry="9" fill="{skin}" stroke="{INK}" stroke-width="3" transform="rotate({-20*sx},{x-sx*2:.1f},{y-17:.1f})"/>')
    hands = f'<g transform="{tr}">{"".join(hands)}</g>'
    return body + st + bl + hands, (bcx, bcy, br)

# ---------------- caption box ----------------
def caption(text, kind, lt):
    x, y, w, h = CAP
    k = pop(lt, 0.15, 0.35)
    if k <= 0: return ''
    words = []
    hl = False
    for part in text.split('*'):
        for wd in part.split():
            words.append((wd, hl))
        hl = not hl
    tx0 = x + 150; maxw = x + w - 34 - tx0
    font = 'FMontXB'
    def wrap(sz):
        lines = [[]]; cur = 0
        sp = tw(' ', font, sz)
        for wd, f in words:
            wl = tw(wd, font, sz)
            if lines[-1] and cur + sp + wl > maxw:
                lines.append([]); cur = 0
            cur += (sp if lines[-1] else 0) + wl
            lines[-1].append((wd, f))
        return lines
    sz = 50
    while True:
        lines = wrap(sz)
        if len(lines) <= 2 or sz <= 34: break
        sz -= 1
    assert len(lines) <= 2, text
    for ln in lines:
        assert tw(' '.join(w for w, _ in ln), font, sz) <= maxw, (text, sz)
    lh = sz * 1.3
    cy = y + h / 2
    by = cy - (len(lines) - 1) * lh / 2 + sz * 0.36
    g = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="28" fill="{CREAM}" stroke="{GOLD}" stroke-width="6"/>',
         f'<rect x="{x+12}" y="{y+12}" width="{w-24}" height="{h-24}" rx="20" fill="none" stroke="{GOLDD}" stroke-width="2"/>',
         f'<circle cx="{x+80}" cy="{cy}" r="48" fill="{VEL1}" stroke="{INK}" stroke-width="4"/>',
         icon(kind, x + 80, cy, 1.05, GOLDL)]
    for n, ln in enumerate(lines):
        sp = ''.join(f'<tspan fill="{HL if f else INK}">{esc(wd)}{" " if j < len(ln)-1 else ""}</tspan>' for j, (wd, f) in enumerate(ln))
        g.append(f'<text x="{tx0}" y="{by + n*lh:.1f}" font-family="{font}" font-size="{sz}" xml:space="preserve">{sp}</text>')
    return fadein(''.join(g), k, 0, 18)

# ---------------- people ----------------
CUSTOMER = {'skin': '#7A4B32', 'hair': '#1F1410', 'hairstyle': 'bun', 'outfit': 'jacket', 'tee': '#F2C14E',
            'jacket': BLUE, 'trousers': '#2F3A56', 'shoes': '#F4F3F1', 'sole': '#9AA0AE'}

def tarot(cx, cy, w, h, sym, face=True, label=None, col=MAG):
    if face:
        g = (f'<rect x="{cx-w/2:.1f}" y="{cy-h/2:.1f}" width="{w}" height="{h}" rx="16" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>'
             f'<rect x="{cx-w/2+12:.1f}" y="{cy-h/2+12:.1f}" width="{w-24}" height="{h-24}" rx="10" fill="none" stroke="{GOLDD}" stroke-width="3"/>'
             + card_sym(sym, cx, cy - (18 if label else 0), w / 130, col))
        if label: g += T(cx, cy + h / 2 - 34, label, 'FCinzelB', 34, col)
        return g
    return (f'<rect x="{cx-w/2:.1f}" y="{cy-h/2:.1f}" width="{w}" height="{h}" rx="16" fill="{MAG}" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="{cx-w/2+12:.1f}" y="{cy-h/2+12:.1f}" width="{w-24}" height="{h-24}" rx="10" fill="none" stroke="{GOLD}" stroke-width="3"/>'
            + star4(cx, cy, w * 0.22, GOLD))

def flipcard(cx, cy, k, back_svg, face_svg):
    """k 0..1: first half shrinks the back, second half grows the face"""
    if k <= 0: return back_svg
    if k < 0.5:
        sx = max(0.02, 1 - k * 2); inner = back_svg
    else:
        sx = max(0.02, (k - 0.5) * 2); inner = face_svg
    return f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sx:.3f},1) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

# ---------------- scenes ----------------
KEEP = [
    [(90, 340, 990, 600), (150, 620, 930, 1440), (100, 740, 280, 1010), (800, 740, 980, 1010)],
    [(90, 330, 990, 650), (140, 650, 520, 1150), (680, 640, 920, 1150), CAP[:2] + (CAP[0]+CAP[2], CAP[1]+CAP[3])],
    [(90, 340, 990, 860), (100, 870, 990, 1150), CAP[:2] + (CAP[0]+CAP[2], CAP[1]+CAP[3])],
    [(100, 330, 980, 1110), CAP[:2] + (CAP[0]+CAP[2], CAP[1]+CAP[3])],
    [(90, 340, 990, 1130), CAP[:2] + (CAP[0]+CAP[2], CAP[1]+CAP[3])],
    [(90, 340, 990, 1145), CAP[:2] + (CAP[0]+CAP[2], CAP[1]+CAP[3])],
    [(100, 330, 990, 1430)],
]

def scene1(lt, t):
    g = []
    k = pop(lt, 0.0, 0.45)
    s1 = min(fit('Will AI recommend', 'FCinzelB', 78, 880), fit('your business?', 'FCinzelB', 78, 880))
    g.append(fadein(T(540, 420, 'Will AI recommend', 'FCinzelB', s1, GOLD) + T(540, 512, 'your business?', 'FCinzelB', s1, WHITE), k, 0, -20))
    k2 = pop(lt, 0.4, 0.4)
    pill = (f'<rect x="230" y="544" width="620" height="68" rx="34" fill="{TEAL}" stroke="{INK}" stroke-width="4"/>'
            + TF(540, 590, '4 steps that help', 'FMontXB', 38, WHITE, 540))
    g.append(popg(pill, 540, 578, k2))
    inner = ''
    ka = pop(lt, 0.6, 0.4)
    if ka > 0:
        inner = f'<g opacity="{ka:.3f}">' + T(540, 1018, 'AI', 'FDeco', 58, WHITE) + '</g>'
    sv, (bx, by, br) = seer(540, 1170, 1.35, t, inner, 0.0, 'talk' if lt < 1.4 else 'smile', drape_h=176)
    g.append(sv)
    for n, (cx, sym, lab) in enumerate(((190, 'sun', 'I'), (890, 'moon', 'IV'))):
        bob = 10 * math.sin(t * 1.8 + n * 2.2)
        rot = 4 * math.sin(t * 1.3 + n) * (1 if n == 0 else -1)
        kk = pop(lt, 0.8 + 0.2 * n, 0.4)
        c = f'<g transform="translate(0,{bob:.1f}) rotate({rot:.2f},{cx},875)">{tarot(cx, 875, 150, 230, sym, True, lab)}</g>'
        g.append(popg(c, cx, 875, kk))
    return ''.join(g)

QUESTION = 'Best taco truck near me open late?'
def scene2(lt, t):
    g = []
    k = pop(lt, 0.0, 0.35)
    card = [f'<rect x="90" y="340" width="900" height="300" rx="28" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
            f'<circle cx="150" cy="394" r="30" fill="{VEL1}"/>' + icon('sparkle', 150, 396, 0.8, GOLDL),
            T(198, 406, 'AI assistant', 'FMontXB', 36, INK, 'start')]
    # user bubble types out
    n = int(len(QUESTION) * clamp((lt - 0.35) / 1.0))
    qs = 36
    qw = tw(QUESTION, 'FMontBold', qs)
    bw = qw + 64; bx = 960 - bw
    card.append(f'<rect x="{bx:.1f}" y="440" width="{bw:.1f}" height="80" rx="40" fill="{BLUE}"/>')
    card.append(T(bx + 32, 493, QUESTION[:n], 'FMontBold', qs, WHITE, 'start'))
    kb = pop(lt, 1.45, 0.3)
    if kb > 0:
        dots = ''.join(f'<circle cx="{170+k2*34}" cy="{580 - 6*max(0, math.sin(t*8 - k2))*(1):.1f}" r="10" fill="{GREY}"/>' for k2 in range(3))
        card.append(f'<g opacity="{kb:.3f}"><rect x="120" y="545" width="180" height="70" rx="35" fill="#EEE7F7"/>{dots}</g>')
    g.append(fadein(''.join(card), k, 0, -20))
    inner = ''
    kq = pop(lt, 1.6, 0.4)
    sv, _ = seer(330, 1030, 1.0, t, '', 0.0, 'smile')
    # question mark inside the ball (computed after we know the center)
    bx0, by0, br0 = 330, 1030 + 250 - 338, 72
    if kq > 0:
        inner = f'<g opacity="{kq:.3f}">' + T(bx0, by0 + 22, '?', 'FCinzelB', 64, WHITE) + '</g>'
        sv, _ = seer(330, 1030, 1.0, t, inner, 0.0, 'smile')
    g.append(sv)
    g.append(figure(800, 1140, 0.78, CUSTOMER, 'hold_phone', t, 'smile', phone_glow=True))
    return ''.join(g)

CARDS3 = [('WEBSITE', BLUE, 'globe', '5 PM to 10 PM', False),
          ('GOOGLE', GREEN, 'pin', '5 PM to 1 AM', True),
          ('SOCIAL', MAG, 'heart', 'Hours?', False)]
def info_card(cx, label, col, ic, hours, ok, top=410, h=440, w=280):
    x0 = cx - w / 2
    g = [f'<rect x="{x0}" y="{top}" width="{w}" height="{h}" rx="20" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>',
         f'<path d="M{x0},{top+20} Q{x0},{top} {x0+20},{top} H{x0+w-20} Q{x0+w},{top} {x0+w},{top+20} V{top+76} H{x0} Z" fill="{col}" stroke="{INK}" stroke-width="4"/>',
         TF(cx, top + 52, label, 'FCinzelB', 32, WHITE, w - 60),
         f'<circle cx="{cx}" cy="{top+136}" r="40" fill="{col}"/>' + icon(ic, cx, top + 136, 0.95, WHITE),
         TF(cx, top + 228, "Lupe's Tacos", 'FMontXB', 32, INK, w - 60),
         TF(cx, top + 276, 'Eastside', 'FMontSemi', 31, GREY, w - 60),
         TF(cx, top + 324, hours, 'FMontXB', 31, GREEN if ok else RED, w - 60)]
    g.append(f'<circle cx="{cx}" cy="{top+h-56}" r="30" fill="{GREEN if ok else RED}" stroke="{INK}" stroke-width="3"/>'
             + icon('check' if ok else 'x', cx, top + h - 56, 0.75, WHITE))
    return ''.join(g)

def scene3(lt, t):
    g = []
    k0 = pop(lt, 0.0, 0.35)
    g.append(fadein(TF(540, 376, "Example: Lupe's Tacos, a food truck", 'FMontBold', 32, CREAM, 880), k0))
    xs = (230, 540, 850)
    for n, (lab, col, ic, hrs, ok) in enumerate(CARDS3):
        cx = xs[n]; cy = 630
        bk = tarot(cx, cy, 280, 440, 'star', False)
        wrong = info_card(cx, lab, col, ic, hrs, ok)
        right = info_card(cx, lab, col, ic, '5 PM to 1 AM', True)
        k1 = clamp((lt - 0.15 - n * 0.15) / 0.45)
        if k1 < 1:
            g.append(flipcard(cx, cy, k1, bk, wrong))
        elif ok:
            g.append(wrong)
        else:
            k2 = clamp((lt - 1.55 - n * 0.1) / 0.45)
            g.append(flipcard(cx, cy, k2, wrong, right) if k2 < 1 else right)
    clear = clamp((lt - 2.1) / 0.5)
    inner = ''
    if clear > 0:
        inner = popg(icon('check', 540, 996, 1.8, WHITE), 540, 996, clear)
    g.append(ball_stand(540, 1098, 100))
    g.append(ball(540, 996, 100, t, inner, clear))
    kp = pop(lt, 0.9, 0.35)
    left = (f'<rect x="100" y="945" width="310" height="92" rx="20" fill="{VEL2}" stroke="{RED}" stroke-width="4"/>'
            f'<circle cx="148" cy="991" r="26" fill="{RED}"/>' + icon('x', 148, 991, 0.6, WHITE)
            + TF(188, 1002, 'Mixed info', 'FMontXB', 32, WHITE, 192, 'start'))
    g.append(popg(left, 255, 991, kp))
    on = clamp((lt - 2.1) / 0.4)
    right = (f'<g opacity="{0.35 + 0.65*on:.3f}"><rect x="670" y="945" width="310" height="92" rx="20" fill="{VEL2}" stroke="{GREENL if on > 0 else GREY}" stroke-width="4"/>'
             f'<circle cx="718" cy="991" r="26" fill="{GREEN if on > 0 else GREY}"/>' + icon('check', 718, 991, 0.6, WHITE)
             + TF(758, 1002, 'Same info', 'FMontXB', 32, WHITE, 192, 'start') + '</g>')
    g.append(popg(right, 825, 991, kp))
    return ''.join(g)

FAQ = [('Do you have vegan tacos?', 'Yes: grilled veggie and black bean.'),
       ('Where do you park on Fridays?', 'Main St lot, Eastside. 5 PM to 1 AM.'),
       ('Do you cater parties?', 'Yes, for 20 or more. Call or DM us.'),
       ('Do you take cards?', 'Yes, all cards and tap to pay.')]
def scene4(lt, t):
    g = []
    u = ease(clamp((lt - 0.1) / 0.8))
    top = 360; full = 722
    hgt = 40 + (full - 40) * u
    bot = top + hgt
    g.append(f'<rect x="140" y="{top}" width="800" height="{hgt:.1f}" fill="{CREAM2}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="160" y="{top}" width="760" height="{hgt:.1f}" fill="{CREAM}"/>')
    def rod(y):
        return (f'<rect x="120" y="{y-20:.1f}" width="840" height="40" rx="20" fill="#8A4B22" stroke="{INK}" stroke-width="4"/>'
                f'<circle cx="112" cy="{y:.1f}" r="24" fill="{GOLD}" stroke="{INK}" stroke-width="4"/><circle cx="968" cy="{y:.1f}" r="24" fill="{GOLD}" stroke="{INK}" stroke-width="4"/>')
    items = []
    items.append((top + 92, TF(540, top + 92, "Lupe's Tacos: Questions", 'FCinzelB', 40, MAGD, 680)))
    items.append((top + 120, f'<path d="M200,{top+120} H880" stroke="{GOLDD}" stroke-width="3"/>'))
    for n, (q, a) in enumerate(FAQ):
        y = top + 178 + n * 145
        blk = (f'<circle cx="214" cy="{y-11}" r="22" fill="{TEAL}"/>' + T(214, y + 1, 'Q', 'FMontBlack', 30, WHITE)
               + TF(254, y, q, 'FMontXB', 34, INK, 640, 'start')
               + TF(254, y + 52, a, 'FMontSemi', 32, TEALD, 640, 'start'))
        items.append((y + 64, blk, n))
    for it in items:
        y = it[0]; svg = it[1]
        if bot > y + 40:
            delay = 0 if len(it) == 2 else 0.2 * it[2]
            kk = pop(lt, 0.9 + delay, 0.35)
            g.append(fadein(svg, kk, -20, 0))
    g.append(rod(top)); g.append(rod(bot + 20))
    return ''.join(g)

MENU = ['Al pastor', 'Carne asada', 'Veggie and bean', 'Churros', 'Horchata']
def scene5(lt, t):
    g = []
    # left: photo only
    k1 = pop(lt, 0.05, 0.4)
    L = [f'<rect x="90" y="350" width="430" height="660" rx="24" fill="{VEL2}" stroke="{INK}" stroke-width="4"/>',
         f'<rect x="90" y="350" width="430" height="80" rx="24" fill="{RED}" stroke="{INK}" stroke-width="4"/>',
         f'<rect x="92" y="400" width="426" height="28" fill="{RED}"/>',
         TF(305, 403, 'PHOTO ONLY', 'FCinzelB', 34, WHITE, 370)]
    # chalkboard photo with unreadable squiggles
    L.append(f'<rect x="135" y="465" width="340" height="360" rx="10" fill="#8A4B22" stroke="{INK}" stroke-width="4"/>')
    L.append(f'<rect x="153" y="483" width="304" height="324" rx="6" fill="#2E3B35"/>')
    for r in range(6):
        y = 530 + r * 46
        d = f'M178,{y}'
        for s in range(10):
            d += f' q12,{-12 if s % 2 else 12} 24,0'
        L.append(f'<path d="{d}" fill="none" stroke="#DDE6DF" stroke-width="5" opacity="0.8"/>')
    blur = 0.5 + 0.5 * math.sin(t * 2)
    L.append(f'<rect x="153" y="483" width="304" height="324" rx="6" fill="#2E3B35" opacity="{0.25 + 0.15*blur:.3f}"/>')
    L.append(f'<circle cx="150" cy="890" r="26" fill="{RED}"/>' + icon('photo', 150, 890, 0.6, WHITE))
    L.append(TF(188, 902, 'AI sees: a picture', 'FMontXB', 32, WHITE, 300, 'start'))
    L.append(TF(305, 962, 'Items stay hidden', 'FMontSemi', 30, '#E7D6F5', 370))
    g.append(fadein(''.join(L), k1, -20, 0))
    # right: typed menu, rows light up one by one
    k2 = pop(lt, 0.35, 0.4)
    R = [f'<rect x="560" y="350" width="430" height="660" rx="24" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>',
         f'<rect x="560" y="350" width="430" height="80" rx="24" fill="{GREEN}" stroke="{INK}" stroke-width="4"/>',
         f'<rect x="562" y="400" width="426" height="28" fill="{GREEN}"/>',
         TF(775, 403, 'TYPED MENU', 'FCinzelB', 34, WHITE, 370)]
    for n, item in enumerate(MENU):
        y = 470 + n * 74
        kk = clamp((lt - 0.9 - n * 0.25) / 0.25)
        if kk > 0:
            R.append(f'<rect x="588" y="{y}" width="374" height="60" rx="14" fill="#D9F2E5" opacity="{kk:.3f}"/>')
            R.append(popg(f'<circle cx="622" cy="{y+30}" r="18" fill="{GREEN}"/>' + icon('check', 622, y + 30, 0.5, WHITE), 622, y + 30, kk))
        R.append(TF(654, y + 41, item, 'FMontXB', 31, INK, 278, 'start'))
    R.append(f'<circle cx="620" cy="890" r="26" fill="{GREEN}"/>' + icon('eye', 620, 890, 0.62, WHITE))
    R.append(TF(658, 902, 'AI reads it all', 'FMontXB', 32, INK, 300, 'start'))
    R.append(TF(775, 962, 'Same for services', 'FMontSemi', 30, GREY, 370))
    g.append(fadein(''.join(R), k2, 20, 0))
    k3 = pop(lt, 2.2, 0.4)
    rib = (f'<path d="M150,1030 H930 L900,1076 L930,1122 H150 L180,1076 Z" fill="{GOLD}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
           + TF(540, 1089, 'Keep the photo. Add the text.', 'FMontXB', 36, INK, 640))
    g.append(popg(rib, 540, 1076, k3))
    return ''.join(g)

REVIEWS = [('Fast, friendly, open late.', TEAL), ('Best al pastor around.', BLUE), ('Loved the veggie tacos.', MAG)]
ANSWER = ["Lupe's Tacos on the Eastside is open till 1 AM,", 'and recent reviews mention fast service.']
def scene6(lt, t):
    g = []
    for n, (txt, col) in enumerate(REVIEWS):
        y = 350 + n * 170
        kk = pop(lt, 0.1 + n * 0.3, 0.35)
        c = [f'<rect x="90" y="{y}" width="500" height="150" rx="22" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>',
             f'<circle cx="148" cy="{y+52}" r="28" fill="{col}"/>' + T(148, y + 63, 'ABC'[n], 'FMontBlack', 30, WHITE)]
        for s in range(5):
            ks = clamp((lt - 0.3 - n * 0.3 - s * 0.06) / 0.2)
            c.append(popg(star5(210 + s * 46, y + 52, 19, GOLD), 210 + s * 46, y + 52, ks) if ks > 0 else star5(210 + s * 46, y + 52, 19, '#EDE6F2', '#C9C0D6', 3))
        c.append(TF(120, y + 118, txt, 'FMontBold', 32, INK, 440, 'start'))
        g.append(popg(''.join(c), 340, y + 75, kk))
    heart = ''
    kh = pop(lt, 1.6, 0.35)
    bcx, bcy = 790, 760 + 250 * 0.95 - 338 * 0.95
    if kh > 0:
        heart = popg(star5(bcx, bcy + 4, 34, GOLDL, GOLDD, 3), bcx, bcy, kh)
    sv, _ = seer(790, 760, 0.95, t, heart, clamp((lt - 1.6) / 0.5), 'happy' if lt > 1.6 else 'smile', drape_h=110)
    g.append(sv)
    # AI answer card
    ka = pop(lt, 1.2, 0.35)
    a = [f'<rect x="90" y="890" width="900" height="252" rx="26" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
         f'<circle cx="146" cy="940" r="28" fill="{VEL1}"/>' + icon('sparkle', 146, 942, 0.72, GOLDL),
         T(190, 952, 'AI assistant', 'FMontXB', 34, INK, 'start')]
    nchars = sum(len(s) for s in ANSWER)
    shown = int(nchars * clamp((lt - 1.5) / 1.1))
    for n, line in enumerate(ANSWER):
        part = line[:max(0, shown)]; shown -= len(line)
        sz = min(fit(ANSWER[0], 'FMontBold', 34, 830), fit(ANSWER[1], 'FMontBold', 34, 830))
        a.append(T(124, 1010 + n * 48, part, 'FMontBold', sz, INK, 'start'))
    a.append(T(124, 1112, 'Example answer. Not a guarantee.', 'FMontSemi', 30, GREY, 'start'))
    g.append(fadein(''.join(a), ka, 0, 20))
    return ''.join(g)

LOGO = None
CHECKS = [('Matching info', 0, 0), ('Plain answers', 1, 0), ('Menu as text', 0, 1), ('Review requests', 1, 1)]
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    lw = 520; lh = lw * 287 / 900
    k = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{k:.3f}"><image x="{540-lw/2}" y="350" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    k2 = pop(lt, 0.25, 0.4)
    s1 = min(fit('Want AI to read your', 'FCinzelB', 60, 900), fit('business right?', 'FCinzelB', 60, 900))
    g.append(f'<g opacity="{k2:.3f}">' + T(540, 600, 'Want AI to read your', 'FCinzelB', s1, WHITE) +
             T(540, 676, 'business right?', 'FCinzelB', s1, GOLD) + '</g>')
    k3 = pop(lt, 0.55, 0.45)
    card = [f'<rect x="120" y="726" width="840" height="276" rx="26" fill="{CREAM}" stroke="{GOLD}" stroke-width="6"/>',
            TF(540, 790, 'YOUR FOUR CARDS, SET UP', 'FCinzelB', 36, MAGD, 760)]
    for n, (lab, col, row) in enumerate(CHECKS):
        cx = 160 + col * 370; cy = 862 + row * 80
        kc = pop(lt, 0.8 + n * 0.12, 0.3)
        card.append(f'<circle cx="{cx+24}" cy="{cy}" r="26" fill="{GREEN if kc >= 1 else "#E6DCC8"}" stroke="{INK}" stroke-width="3"/>')
        if kc > 0: card.append(popg(icon('check', cx + 24, cy, 0.72, WHITE), cx + 24, cy, kc))
        card.append(TF(cx + 66, cy + 12, lab, 'FMontBold', 34, INK, 930 - (cx + 66) if col else 300, 'start'))
    g.append(popg(''.join(card), 540, 864, k3))
    k4 = pop(lt, 1.0, 0.4)
    pulse = 1 + 0.035 * math.sin(t * 5) * (lt > 1.4)
    btn = (f'<rect x="270" y="1046" width="540" height="112" rx="56" fill="{GOLD}" stroke="{INK}" stroke-width="5"/>' +
           T(540, 1119, 'Send me a DM', 'FMontBlack', 48, INK))
    g.append(popg(f'<g transform="translate(540,1102) scale({pulse:.3f}) translate(-540,-1102)">{btn}</g>', 540, 1102, k4))
    k5 = pop(lt, 1.2, 0.4)
    g.append(f'<g opacity="{k5:.3f}">' + T(540, 1234, 'thirdhandai.com', 'FMontBold', 42, WHITE) + '</g>')
    syms = ['sun', 'moon', 'eye', 'star']
    for n in range(4):
        cx = 270 + n * 180
        bob = 6 * math.sin(t * 2 + n * 1.3)
        kk = pop(lt, 1.3 + n * 0.1, 0.35)
        c = f'<g transform="translate(0,{bob:.1f})">{tarot(cx, 1342, 96, 140, syms[n], True, None)}</g>'
        g.append(popg(c, cx, 1342, kk))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def scene_all(i, lt, t):
    out = SCENE_FN[i](lt, t)
    if CAPTIONS[i]: out += caption(*CAPTIONS[i], lt)
    return out

def frame_svg(t):
    _bid[0] = 0
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    lt = t - s
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    half = FADE / 2
    a = 1.0 if i == 0 else clamp((lt - half) / half)
    if i > 0 and lt < FADE:
        p = i - 1
        ao = 1 - clamp(lt / half)
        parts.append(stage_bg(p, KEEP[p], t))
        if ao > 0:
            parts.append(f'<g opacity="{ao:.3f}">{scene_all(p, t - SCENES[p][0], t)}</g>')
        parts.append(f'<g opacity="{clamp(lt / FADE):.3f}">{stage_bg(i, KEEP[i], t)}</g>')
    else:
        parts.append(stage_bg(i, KEEP[i], t))
    if a > 0: parts.append(f'<g opacity="{a:.3f}">{scene_all(i, lt, t)}</g>')
    parts.append(top_band(t, i, lt))
    parts.append(bottom_band(t))
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    out = os.path.join(FRAMEDIR, f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return n

if __name__ == '__main__':
    os.makedirs(FRAMEDIR, exist_ok=True)
    N = int(round(DUR * FPS))
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        for n in range(N): frame_svg(n / FPS)
        print('check ok'); sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        outdir = os.environ.get('STILLDIR', HERE)
        for tt in [float(x) for x in sys.argv[2:]]:
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=frame_svg(tt).encode(), check=True)
        sys.exit()
    with Pool(os.cpu_count() or 4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
