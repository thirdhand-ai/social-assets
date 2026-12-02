#!/usr/bin/env python3
"""Third Hand AI reel: "Fold Up Late Payments" (origami / folded paper).
Story: an example piano teacher's paper invoices pile up and "I'll bring a check" runs late; she spends
Sunday night chasing. The fix: text the invoice with a Pay now link, a friendly reminder goes out on its
own, and paid invoices fold into paper cranes and fly off (and land in the books).
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (OMont*, OFred*)."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people import person, shade, poly, octo, P

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#22223A'; GREY = '#5B5A66'; PAPER = '#FFFDF7'; WHITE = '#FFFFFF'
BLUE = '#2A73D9'; BLUED = '#1B4FA3'; GREEN = '#1A845C'; GREENL = '#34B37A'
CORAL = '#EF6A5A'; SUN = '#FFC94D'; TEAL = '#2BA3A0'; PLUM = '#7B5CD6'; RED = '#D93A3F'
NAVY = '#26305E'; KRAFT = '#E7C48F'

SCENES = [(0.0, 3.0), (3.0, 6.3), (6.3, 9.6), (9.6, 12.9), (12.9, 16.2), (16.2, 19.5), (19.5, 23.0)]
DUR = SCENES[-1][1]
FADE = 0.4
STAGE_TOP, FLOOR_Y, BAND_TOP = 320, 1392, 1440

WALLS = [('#FFD98A', '#F9B9C3'), ('#DDF1E6', '#CBE8D8'), ('#FFF1D6', '#FCE4BE'), ('#2E3A6E', NAVY),
         ('#E6F0FD', '#D5E5FA'), ('#EFE6FF', '#E2D5FB'), ('#3A84E6', BLUE)]
SCOL = [CORAL, TEAL, SUN, PLUM, GREEN, BLUE, BLUE]
CAPTIONS = [
    None,
    ('Meet Maya, a piano teacher. *Her invoices live on paper.*', 'note'),
    ('Paper invoices mean *waiting on checks.*', 'cal'),
    ('Sunday night goes to *chasing payments.*', 'moon'),
    ('The fix: text the invoice | *with a Pay now link.*', 'phone'),
    ('Forgot to pay? A friendly reminder *goes out on its own.*', 'bell'),
    None,
]

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def inout(x): x = clamp(x); return x * x * (3 - 2 * x)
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

def unfold(inner, x0, y0, k, axis='x'):
    """paper unfolding from one edge: scale 0 -> 1 along one axis, with a small overshoot"""
    if k <= 0: return ''
    s = back(k)
    sc = f'scale({s:.3f},1)' if axis == 'x' else f'scale(1,{s:.3f})'
    return f'<g opacity="{clamp(k*3):.3f}" transform="translate({x0:.1f},{y0:.1f}) {sc} translate({-x0:.1f},{-y0:.1f})">{inner}</g>'

def mix(a, b, k):
    ca = [int(a[i:i+2], 16) for i in (1, 3, 5)]; cb = [int(b[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(ca[j] + (cb[j] - ca[j]) * k) for j in range(3))

DEFS = ('<defs><filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="9" stdDeviation="8" flood-color="#1A1A2E" flood-opacity="0.22"/></filter>'
        '<filter id="shs" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="5" stdDeviation="4" flood-color="#1A1A2E" flood-opacity="0.2"/></filter></defs>')

# ---------------- paper pieces ----------------
def card(x, y, w, h, fill=PAPER, ear=40, shadow='sh', crease=True):
    """a paper sheet with a folded top-right corner and a soft fold shade on its right half"""
    pts = [(x, y), (x + w - ear, y), (x + w, y + ear), (x + w, y + h), (x, y + h)]
    g = f'<g filter="url(#{shadow})">{poly(pts, fill)}</g>' if shadow else poly(pts, fill)
    if crease:
        g += poly([(x + w / 2, y), (x + w - ear, y), (x + w, y + ear), (x + w, y + h), (x + w / 2, y + h)], shade(fill, 0.965))
    g += poly([(x + w - ear, y), (x + w - ear, y + ear), (x + w, y + ear)], shade(fill, 0.82))
    return g

def fold_rect(x, y, w, h, fill, shadow=None):
    """flat paper block, two facets split by a vertical crease"""
    a = poly([(x, y), (x + w / 2, y), (x + w / 2, y + h), (x, y + h)], fill)
    b = poly([(x + w / 2, y), (x + w, y), (x + w, y + h), (x + w / 2, y + h)], shade(fill, 0.9))
    g = a + b
    return f'<g filter="url(#{shadow})">{g}</g>' if shadow else g

def rrect(x, y, w, h, r, fill, extra=''):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" {extra}/>'

# ---------------- icons (48x48 box centred on x,y) ----------------
def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    sw = f'fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"'
    if kind == 'note':
        g += f'<ellipse cx="-10" cy="14" rx="11" ry="8" fill="{c}" transform="rotate(-20,-10,14)"/><path d="M0,12 V-20 L18,-14" {sw}/>'
    elif kind == 'cal':
        g += (f'<rect x="-20" y="-16" width="40" height="36" rx="6" {sw}/><path d="M-20,-4 H20" stroke="{c}" stroke-width="5"/>'
              f'<path d="M-10,-22 v10 M10,-22 v10" {sw}/>')
    elif kind == 'moon':
        g += f'<path d="M6,-20 A20,20 0 1 0 20,8 A15,15 0 1 1 6,-20 Z" fill="{c}"/>'
    elif kind == 'phone':
        g += f'<rect x="-14" y="-22" width="28" height="44" rx="6" {sw}/><path d="M-4,14 H4" {sw}/>'
    elif kind == 'bell':
        g += (f'<path d="M-16,10 Q-14,-18 0,-18 Q14,-18 16,10 Z" fill="{c}"/><rect x="-21" y="8" width="42" height="7" rx="3" fill="{c}"/>'
              f'<circle cx="0" cy="20" r="5" fill="{c}"/><circle cx="0" cy="-21" r="4" fill="{c}"/>')
    elif kind == 'check':
        g += f'<path d="M-14,0 l9,10 l19,-20" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'chat':
        g += f'<path d="M-20,-16 H20 Q24,-16 24,-12 V8 Q24,12 20,12 H-4 L-14,21 V12 H-20 Q-24,12 -24,8 V-12 Q-24,-16 -20,-16 Z" fill="{c}"/>'
    elif kind == 'tap':
        g += (f'<circle cx="0" cy="-8" r="9" {sw}/><path d="M0,-8 V18" {sw}/><path d="M-12,-22 A18,18 0 0 1 12,-22" {sw}/>')
    elif kind == 'book':
        g += (f'<path d="M-22,-16 Q-11,-22 0,-14 Q11,-22 22,-16 V18 Q11,12 0,20 Q-11,12 -22,18 Z" fill="{c}"/>'
              f'<path d="M0,-14 V20" stroke="#00000033" stroke-width="3"/>')
    return g + '</g>'

# ---------------- crane and the invoice that folds into it ----------------
def crane_tris(f):
    """paper crane facing right, about 240 wide at scale 1. f = wing lift (1 up, -0.5 down)"""
    return [
        ([(-8, -10), (28, -10), (36, -88 * f)], 2),
        ([(-30, -4), (-46, 6), (-114, -66)], 1),
        ([(30, -4), (46, 6), (104, -68)], 1),
        ([(104, -68), (95, -57), (126, -47)], 2),
        ([(-46, 4), (0, -16), (46, 4)], 0),
        ([(-46, 4), (46, 4), (0, 28)], 2),
        ([(-26, -8), (16, -8), (-6, -104 * f)], 0),
    ]

def crane_cols(c): return [c, shade(c, 0.84), shade(c, 0.68)]

def crane(x, y, s, col, t, ph=0.0, rot=0.0, flip=False, speed=7.0):
    f = 0.25 + 0.75 * math.sin(t * speed + ph)
    cols = crane_cols(col)
    inner = ''.join(poly(p, cols[tone]) for p, tone in crane_tris(f))
    fl = ' scale(-1,1)' if flip else ''
    return f'<g filter="url(#shs)" transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({s:.3f}){fl}">{inner}</g>'

FAN_TONES = [1.0, 0.97, 0.93, 0.9, 0.95, 0.985, 0.92]
def sheet_tris(w, h):
    a, b = w / 2, h / 2
    C = (0, 0); TL, TM, TR, RM, BR, BM, BL = (-a, -b), (0, -b), (a, -b), (a, 0), (a, b), (0, b), (-a, b)
    return [[C, TL, TM], [C, TM, TR], [C, TR, RM], [C, RM, BR], [C, BR, BM], [C, BM, BL], [C, BL, TL]]

def morph(k, x, y, w, h, s, col, t, paper=PAPER, rot_amt=24):
    """k=0: flat paper sheet w x h centred on x,y. k=1: paper crane at scale s. Folds through in between."""
    k = inout(k)
    cols = crane_cols(col)
    ct = crane_tris(0.25 + 0.75 * math.sin(t * 7) if k >= 1 else 0.9)
    st = sheet_tris(w, h)
    out = []
    for j, (cp, tone) in enumerate(ct):
        sp = st[j]
        pts = [(sp[v][0] + (cp[v][0] * s - sp[v][0]) * k, sp[v][1] + (cp[v][1] * s - sp[v][1]) * k) for v in range(3)]
        out.append(poly(pts, mix(shade(paper, FAN_TONES[j]), cols[tone], k)))
    rot = math.sin(k * math.pi) * rot_amt
    return f'<g filter="url(#shs)" transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f})">{"".join(out)}</g>'

def invoice_face(x, y, w, h, amount=None, sz=1.0, title='INVOICE'):
    """lines and header printed on a paper invoice centred on x,y (drawn on top of a sheet)"""
    g = []
    g.append(T(x, y - h / 2 + 52 * sz, title, 'OMontBlack', int(32 * sz), INK))
    for n in range(3):
        yy = y - h / 2 + (88 + n * 30) * sz
        g.append(rrect(x - w / 2 + 30 * sz, yy, (w - 60 * sz) * (0.9 if n % 2 else 0.7), 9 * sz, 4, '#C9C6D6'))
    if amount:
        g.append(T(x, y + h / 2 - 34 * sz, amount, 'OFred', int(44 * sz), BLUED))
    return ''.join(g)

def sheet(x, y, w, h, rot=0, paper=PAPER, amount=None, sz=1.0, shadow='shs', title='INVOICE'):
    inner = card(x - w / 2, y - h / 2, w, h, paper, ear=int(30 * sz), shadow=shadow) + invoice_face(x, y, w, h, amount, sz, title)
    return f'<g transform="rotate({rot:.1f},{x:.1f},{y:.1f})">{inner}</g>'

def sparkle(x, y, r, t, ph=0, c=SUN):
    k = 0.6 + 0.4 * math.sin(t * 5 + ph)
    rr = r * k
    return poly([(x, y - rr), (x + rr * 0.28, y - rr * 0.28), (x + rr, y), (x + rr * 0.28, y + rr * 0.28), (x, y + rr), (x - rr * 0.28, y + rr * 0.28), (x - rr, y), (x - rr * 0.28, y - rr * 0.28)], c)

def star(x, y, r, t, ph=0, c='#FFE6A0'):
    k = 0.75 + 0.25 * math.sin(t * 3 + ph)
    pts = []
    for n in range(10):
        rr = r * k * (1 if n % 2 == 0 else 0.45); a = n * math.pi / 5
        pts.append((x + rr * math.sin(a), y - rr * math.cos(a)))
    return poly(pts, c) + poly([(x, y), pts[0], pts[1], pts[2]], shade(c, 0.88))

# ---------------- top band: sky paper, ribbon title, pinwheel, crane lane ----------------
def top_band(t):
    g = [f'<rect x="0" y="0" width="{W}" height="{STAGE_TOP}" fill="#CFE3FB"/>',
         poly([(0, 0), (640, 0), (420, STAGE_TOP), (0, STAGE_TOP)], '#DCEBFD')]
    # ribbon: back tails first, then the main strip
    g.append(poly([(34, 120), (100, 120), (100, 210), (34, 210), (58, 165)], shade(CORAL, 0.78)))
    g.append(poly([(660, 120), (726, 120), (702, 165), (726, 210), (660, 210)], shade(CORAL, 0.78)))
    g.append(f'<g filter="url(#shs)">{poly([(80, 100), (680, 100), (680, 196), (80, 196)], CORAL)}</g>')
    g.append(poly([(380, 100), (680, 100), (680, 196), (380, 196)], shade(CORAL, 0.93)))
    g.append(poly([(80, 196), (100, 196), (100, 210)], shade(CORAL, 0.6)) + poly([(660, 196), (680, 196), (660, 210)], shade(CORAL, 0.6)))
    g.append(TF(380, 167, 'GET PAID FASTER', 'OFred', 60, WHITE, 540))
    # pinwheel
    cx, cy, r = 912, 128, 76
    g.append(f'<path d="M{cx},{cy} V218" stroke="#8A6A45" stroke-width="10" stroke-linecap="round"/>')
    ang = t * 160
    blades = []
    for n, c in enumerate([BLUE, SUN, GREENL, PLUM]):
        a = math.radians(n * 90)
        def rp(px, py): return (cx + px * math.cos(a) - py * math.sin(a), cy + px * math.sin(a) + py * math.cos(a))
        blades.append(poly([rp(0, 0), rp(0, -r), rp(r * 0.62, -r * 0.38)], c))
        blades.append(poly([rp(0, 0), rp(r * 0.62, -r * 0.38), rp(r * 0.22, -r * 0.08)], shade(c, 0.75)))
    g.append(f'<g filter="url(#shs)" transform="rotate({ang:.1f},{cx},{cy})">{"".join(blades)}</g>')
    g.append(octo(cx, cy, 9, WHITE))
    # crane lane under the ribbon: two cranes glide right across the full width
    for n, (col, ph) in enumerate([(SUN, 0.0), (PLUM, 1.7)]):
        span = W + 260
        x = -130 + ((t * 92 + n * span / 2) % span)
        y = 274 + 4 * math.sin(t * 2.2 + n)
        g.append(crane(x, y, 0.34, col, t, ph))
    return ''.join(g)

# ---------------- bottom band: folded paper waves and two paper boats ----------------
def wave_row(y0, amp, per, off, col):
    pts = []
    x = -per + (off % per)
    pts.append((x, H))
    while x <= W + per:
        pts.append((x, y0)); pts.append((x + per / 2, y0 - amp)); x += per
    pts.append((x, y0)); pts.append((x, H))
    tri = []
    x = -per + (off % per)
    while x <= W + per:
        tri.append(poly([(x + per / 2, y0 - amp), (x + per, y0), (x + per / 2, y0 + 26)], shade(col, 0.88)))
        x += per
    return poly(pts, col) + ''.join(tri)

def boat(x, y, s, hull, t, ph=0):
    bob = 6 * math.sin(t * 2.4 + ph); rot = 3 * math.sin(t * 1.9 + ph)
    g = [poly([(0, -170), (-74, -50), (0, -50)], PAPER), poly([(0, -170), (0, -50), (74, -50)], shade(PAPER, 0.86)),
         poly([(-136, -50), (0, -50), (0, 12), (-94, 12)], hull), poly([(0, -50), (136, -50), (94, 12), (0, 12)], shade(hull, 0.82)),
         poly([(-136, -50), (-74, -50), (-100, -28)], shade(hull, 0.7)), poly([(74, -50), (136, -50), (100, -28)], shade(hull, 0.6))]
    return f'<g filter="url(#shs)" transform="translate({x:.1f},{y+bob:.1f}) rotate({rot:.2f}) scale({s:.3f})">{"".join(g)}</g>'

def bottom_band(t):
    g = [f'<rect x="0" y="{BAND_TOP}" width="{W}" height="{H-BAND_TOP}" fill="#BFDDF7"/>']
    g.append(wave_row(1590, 30, 150, t * 46, '#8EC3F0'))
    span = W + 360
    g.append(boat(-180 + (t * 70) % span, 1612, 0.8, SUN, t))
    g.append(wave_row(1700, 30, 170, -t * 60, '#5BA3E6'))
    g.append(boat(W + 120 - (t * 52 + 600) % (W + 240), 1768, 0.56, CORAL, t, 1.3))
    g.append(wave_row(1810, 32, 190, t * 78, '#2F7FD0'))
    return ''.join(g)

# ---------------- stage pieces ----------------
def stage_bg(i):
    a, b = WALLS[i]
    g = [f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="{b}"/>',
         poly([(0, STAGE_TOP), (690, STAGE_TOP), (380, BAND_TOP), (0, BAND_TOP)], a)]
    if i not in (0, 6):
        g.append(f'<rect x="0" y="{FLOOR_Y-12}" width="{W}" height="{BAND_TOP-FLOOR_Y+12}" fill="{shade(b, 0.9)}"/>')
    return ''.join(g)

def caption(text, kind, lt, col):
    if not text: return ''
    k = pop(lt, 0.05, 0.4)
    x0, y0, w, h = 40, 346, 1000, 176
    parts = []; hl = False
    for p in text.split('*'):
        if p: parts.append((p, hl))
        hl = not hl
    size = 46; maxw = w - 188 - 64
    words = [(wd, hlb) for seg, hlb in parts for wd in seg.split(' ') if wd]
    def wrap(sz):
        lines = [[]]; cur = 0
        for wd, hlb in words:
            ww = tw(wd + ' ', 'OMontXB', sz)
            if wd == '|':
                lines.append([]); cur = 0; continue
            if cur + ww - tw(' ', 'OMontXB', sz) > maxw and lines[-1]:
                lines.append([]); cur = 0
            lines[-1].append((wd, hlb)); cur += ww
        return lines
    lines = wrap(size)
    while len(lines) > 2: size -= 2; lines = wrap(size)
    for ln in lines:
        assert tw(' '.join(w for w, _ in ln), 'OMontXB', size) <= maxw
    inner = [card(x0, y0, w, h, PAPER, ear=44),
             fold_rect(x0 + 22, y0 + 22, 136, h - 44, col),
             icon(kind, x0 + 90, y0 + h / 2, 1.5, INK if col == SUN else WHITE)]
    lh = size * 1.24
    ty = y0 + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for li, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BLUED if hlb else INK}">{esc(wd)} </tspan>' for wd, hlb in ln)
        inner.append(f'<text x="{x0+188}" y="{ty+li*lh:.1f}" font-family="OMontXB" font-size="{size}" text-anchor="start" xml:space="preserve">{spans}</text>')
    return unfold(''.join(inner), x0, y0 + h / 2, k)

def chip(x, y, w, h, text, t, fill=WHITE, tc=INK, size=34, font='OMontXB', bob=True, icn=None, icol=None):
    by = 4 * math.sin(t * 2.5) if bob else 0
    g = f'<g filter="url(#shs)">{rrect(x, y, w, h, h/2, fill)}</g>'
    if icn:
        g += f'<circle cx="{x+h/2}" cy="{y+h/2}" r="{h/2-10}" fill="{icol}"/>' + icon(icn, x + h / 2, y + h / 2, 0.7, WHITE)
        g += TF(x + h + (w - h - 30) / 2, y + h / 2 + size * 0.36, text, font, size, tc, w - h - 60)
    else:
        g += TF(x + w / 2, y + h / 2 + size * 0.36, text, font, size, tc, w - 64)
    return f'<g transform="translate(0,{by:.1f})">{g}</g>'

MAYA = dict(skin='#C98E6A', hair='#3A2418', hairstyle='bob', outfit='cardigan', top='#E2A43A', inner='#FFFFFF',
            trousers='#2E3A5C', shoes='#8C2F39')
PARENT = dict(skin='#7A4B32', hair='#1C1410', hairstyle='short', outfit='jacket', top='#2F8F6B', inner='#D9DCE3',
              trousers='#3E5F8F', shoes='#F4F4F4')

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    # title strips unfold
    k1 = pop(lt, 0.05, 0.45)
    s1 = [f'<g filter="url(#sh)">{poly([(86, 372), (994, 372), (994, 512), (86, 512)], PAPER)}</g>',
          poly([(540, 372), (994, 372), (994, 512), (540, 512)], shade(PAPER, 0.95)),
          poly([(86, 372), (126, 372), (86, 412)], shade(PAPER, 0.82)),
          TF(540, 476, 'STILL CHASING', 'OFred', 100, INK, 820)]
    g.append(f'<g transform="rotate(-2,540,442)">{unfold("".join(s1), 86, 442, k1)}</g>')
    k2 = pop(lt, 0.3, 0.45)
    s2 = [f'<g filter="url(#sh)">{poly([(130, 540), (950, 540), (950, 690), (130, 690)], BLUE)}</g>',
          poly([(540, 540), (950, 540), (950, 690), (540, 690)], shade(BLUE, 0.9)),
          poly([(910, 690), (950, 650), (950, 690)], shade(BLUE, 0.7)),
          TF(540, 656, 'PAYMENTS?', 'OFred', 118, WHITE, 740)]
    g.append(f'<g transform="rotate(2,540,615)">{unfold("".join(s2), 950, 615, k2)}</g>')
    # pile of paper invoices
    pile = [(-30, 1172, -8), (34, 1164, 6), (-12, 1156, -3), (20, 1150, 3)]
    for n, (dx, yy, r) in enumerate(pile):
        kk = pop(lt, 0.5 + n * 0.12, 0.3)
        if kk > 0:
            g.append(f'<g opacity="{clamp(kk*2):.3f}" transform="translate(0,{(1-kk)*-60:.1f})">{sheet(450 + dx, yy, 220, 280, r, sz=0.92)}</g>')
    # the top invoice lifts off the pile, folds into a crane in the air, then flies right
    kl = clamp((lt - 1.15) / 0.35)
    km = clamp((lt - 1.5) / 0.5)
    fx = clamp((lt - 2.0) / 0.6)
    if lt < 1.5:
        kk = pop(lt, 1.0, 0.3)
        if kk > 0:
            y = 1140 + (880 - 1140) * inout(kl)
            g.append(f'<g opacity="{clamp(kk*2):.3f}">{sheet(450, y, 220, 280, 0, amount="$160", sz=0.92)}</g>')
    else:
        e = inout(fx)
        x = 450 + (800 - 450) * e; y = 880 - math.sin(e * math.pi) * 30
        if fx >= 1: y += 8 * math.sin(t * 2.5)
        if km < 1:
            g.append(morph(km, x, y, 220, 280, 1.1, CORAL, t, rot_amt=8))
            if km < 0.25:
                g.append(f'<g opacity="{1-km*4:.3f}">{invoice_face(x, y, 220, 280, "$160", 0.92)}</g>')
        else:
            g.append(crane(x, y, 1.1, CORAL, t))
    k3 = pop(lt, 2.1, 0.4)
    g.append(popg(chip(250, 1352, 580, 72, 'For small business owners', t, fill=INK, tc=WHITE, size=32, bob=False), 540, 1388, k3))
    if lt > 2.0:
        g.append(sparkle(130, 800, 22, t)); g.append(sparkle(990, 760, 18, t, 2)); g.append(sparkle(150, 1060, 16, t, 4))
    return ''.join(g)

def piano(x, y):
    """folded paper upright piano, top-left at x,y, 420 wide, sits on FLOOR_Y"""
    g = []
    g.append(f'<g filter="url(#sh)">{poly([(x+20, y+40), (x+400, y+40), (x+400, y+420), (x+20, y+420)], "#34344F")}</g>')
    g.append(poly([(x+210, y+40), (x+400, y+40), (x+400, y+420), (x+210, y+420)], '#2A2A42'))
    g.append(poly([(x, y), (x+420, y), (x+400, y+40), (x+20, y+40)], '#4A4A6A'))
    # sheet music on the stand
    g.append(card(x + 140, y + 70, 140, 150, PAPER, ear=24, shadow=None))
    for n in range(3):
        yy = y + 112 + n * 30
        g.append(f'<path d="M{x+160},{yy} H{x+262}" stroke="#B8B5C6" stroke-width="3"/>')
        g.append(f'<ellipse cx="{x+180+n*30}" cy="{yy-4}" rx="7" ry="5" fill="{INK}"/>')
    # keyboard
    g.append(poly([(x, y+250), (x+420, y+250), (x+420, y+310), (x, y+310)], '#4A4A6A'))
    g.append(poly([(x+14, y+262), (x+406, y+262), (x+406, y+304), (x+14, y+304)], PAPER))
    for n in range(1, 14):
        xx = x + 14 + n * 28
        g.append(f'<path d="M{xx},{y+262} V{y+304}" stroke="#CFCCD9" stroke-width="2"/>')
        if n % 7 not in (0, 3):
            g.append(rrect(xx - 6, y + 262, 12, 24, 2, INK))
    # legs, pedals
    g.append(poly([(x+30, y+420), (x+62, y+420), (x+62, FLOOR_Y), (x+30, FLOOR_Y)], '#2A2A42'))
    g.append(poly([(x+358, y+420), (x+390, y+420), (x+390, FLOOR_Y), (x+358, FLOOR_Y)], '#2A2A42'))
    for n in range(2):
        g.append(poly([(x+180+n*40, FLOOR_Y-14), (x+206+n*40, FLOOR_Y-14), (x+202+n*40, FLOOR_Y), (x+184+n*40, FLOOR_Y)], SUN))
    return ''.join(g)

def scene2(lt, t):
    g = [piano(50, 900)]
    # side table with a growing stack of paper invoices
    tx, ty = 772, 1190
    g.append(f'<g filter="url(#shs)">{poly([(tx, ty), (tx+270, ty), (tx+256, ty+30), (tx+14, ty+30)], "#C98A57")}</g>')
    g.append(poly([(tx+30, ty+30), (tx+52, ty+30), (tx+52, FLOOR_Y), (tx+30, FLOOR_Y)], '#A9703E'))
    g.append(poly([(tx+218, ty+30), (tx+240, ty+30), (tx+240, FLOOR_Y), (tx+218, FLOOR_Y)], '#A9703E'))
    n_sheets = 9
    for n in range(n_sheets):
        at = 0.35 + n * 0.22
        kk = ease((lt - at) / 0.35)
        if kk <= 0: continue
        sy = ty - 16 - n * 17
        dx = [6, -8, 4, -5, 9, -3, 7, -9, 2][n]; r = [1.5, -2, 1, -1.5, 2.5, -1, 2, -2.5, 0.5][n]
        drop = (1 - kk) * -260
        slab = [poly([(-112, 0), (112, 0), (112, 15), (-112, 15)], PAPER), poly([(0, 0), (112, 0), (112, 15), (0, 15)], shade(PAPER, 0.92)),
                f'<path d="M-112,15 H112" stroke="#D9D4C6" stroke-width="2"/>']
        g.append(f'<g opacity="{clamp(kk*3):.3f}" transform="translate({tx+135+dx},{sy+drop:.1f}) rotate({r})">{"".join(slab)}</g>')
    # top sheet label when the stack is done
    kL = pop(lt, 2.4, 0.35)
    g.append(popg(chip(758, 920, 300, 70, '9 unpaid', t, fill=RED, tc=WHITE, size=34, bob=False), 908, 955, kL))
    g.append(person(612, FLOOR_Y, 0.8, MAYA, 'idle', t, 'worried' if lt > 2.3 else 'smile'))
    k = pop(lt, 0.2, 0.4)
    g.append(popg(chip(616, 566, 430, 76, 'Example business', t, fill=INK, tc=WHITE, size=32, icn='note', icol=TEAL), 831, 604, k))
    return ''.join(g)

def scene3(lt, t):
    g = []
    g.append(person(232, FLOOR_Y, 0.8, PARENT, 'wave' if lt < 1.6 else 'idle', t, 'talk' if lt < 1.4 else 'smile'))
    # speech bubble
    k = pop(lt, 0.15, 0.4)
    bub = [f'<g filter="url(#sh)">{poly([(380, 566), (1010, 566), (1010, 760), (470, 760), (322, 866), (410, 760), (380, 760)], PAPER)}</g>',
           poly([(695, 566), (1010, 566), (1010, 760), (695, 760)], shade(PAPER, 0.965)),
           TF(695, 646, "I'll bring a check", 'OFred', 52, INK, 560), TF(695, 714, 'next week!', 'OFred', 52, BLUED, 560)]
    g.append(popg(''.join(bub), 600, 680, k))
    # flip calendar
    cx, cy, cw, ch = 548, 818, 460, 554
    g.append(f'<g filter="url(#sh)">{poly([(cx, cy+56), (cx+cw, cy+56), (cx+cw, cy+ch), (cx, cy+ch)], shade(PAPER, 0.9))}</g>')
    weeks = [(0.0, '1'), (1.0, '2'), (1.9, '3')]
    cur = 0
    for n, (at, _) in enumerate(weeks):
        if lt >= at: cur = n
    def page(num, n_):
        p = [poly([(cx, cy+56), (cx+cw, cy+56), (cx+cw, cy+ch), (cx, cy+ch)], PAPER),
             poly([(cx+cw/2, cy+56), (cx+cw, cy+56), (cx+cw, cy+ch), (cx+cw/2, cy+ch)], shade(PAPER, 0.965)),
             T(cx + cw / 2, cy + 140, 'WEEK', 'OMontBlack', 44, GREY),
             T(cx + cw / 2, cy + 310, num, 'OFred', 190, RED if n_ == 2 else INK),
             T(cx + cw / 2, cy + 382, 'Check: not yet', 'OMontXB', 36, GREY)]
        return ''.join(p)
    g.append(page(weeks[cur][1], cur))
    # outgoing page flips up over the top hinge
    if cur > 0:
        fk = clamp((lt - weeks[cur][0]) / 0.4)
        if fk < 1:
            sy = 1 - inout(fk)
            g.append(f'<g transform="translate(0,{cy+56}) scale(1,{sy:.3f}) translate(0,{-(cy+56)})">{poly([(cx, cy+56), (cx+cw, cy+56), (cx+cw, cy+ch), (cx, cy+ch)], mix(PAPER, '#D9D2C0', 1-sy))}{poly([(cx+cw/2, cy+56), (cx+cw, cy+56), (cx+cw, cy+ch), (cx+cw/2, cy+ch)], mix(shade(PAPER, 0.965), '#CFC7B3', 1-sy))}</g>')
    # stamp on week 3
    ks = pop(lt, 2.35, 0.3)
    if ks > 0 and cur == 2:
        st = [rrect(cx + 70, cy + 420, cw - 140, 84, 14, 'none', f'stroke="{RED}" stroke-width="7"'),
              TF(cx + cw / 2, cy + 476, 'STILL UNPAID', 'OMontBlack', 42, RED, cw - 200)]
        sc = 1 + (1 - ks) * 0.6
        g.append(f'<g opacity="{ks:.3f}" transform="rotate(-6,{cx+cw/2},{cy+462}) translate({cx+cw/2},{cy+462}) scale({sc:.3f}) translate({-(cx+cw/2)},{-(cy+462)})">{"".join(st)}</g>')
    # binding strip with rings
    g.append(f'<g filter="url(#shs)">{fold_rect(cx, cy, cw, 70, RED)}</g>')
    for rx in (cx + 110, cx + cw - 110):
        g.append(octo(rx, cy + 35, 14, shade(RED, 0.55)))
    return ''.join(g)

def scene4(lt, t):
    g = []
    # stars in the open spaces
    for (sx, sy, r, ph) in [(706, 884, 20, 0), (1010, 900, 16, 1.4), (980, 1210, 14, 2.6), (690, 1200, 14, 3.3)]:
        g.append(star(sx, sy, r, t, ph))
    # kraft paper board with pinned invoices
    bx, by, bw, bh = 56, 572, 510, 800
    g.append(f'<g filter="url(#sh)">{fold_rect(bx, by, bw, bh, KRAFT)}</g>')
    spots = [(190, 760), (432, 760), (190, 1170), (432, 1170)]
    for n, (sx, sy) in enumerate(spots):
        r = [-3, 2.5, 2, -2.5][n]
        g.append(sheet(sx, sy, 200, 300, r, sz=0.92))
        ks = pop(lt, 0.5 + n * 0.32, 0.25)
        if ks > 0:
            sc = 1 + (1 - ks) * 0.7
            st = (rrect(sx - 80, sy + 14, 160, 62, 10, 'none', f'stroke="{RED}" stroke-width="6"') +
                  TF(sx, sy + 58, 'LATE', 'OMontBlack', 38, RED, 100))
            g.append(f'<g opacity="{ks:.3f}" transform="rotate({r-8},{sx},{sy+45}) translate({sx},{sy+45}) scale({sc:.3f}) translate({-sx},{-sy-45})">{st}</g>')
    # Maya on her phone, chasing
    g.append(person(850, FLOOR_Y, 0.8, MAYA, 'hold_phone', t, 'worried', glow='#9FD3FF'))
    k = pop(lt, 0.9, 0.4)
    bub = [f'<g filter="url(#sh)">{poly([(614, 566), (1040, 566), (1040, 800), (930, 800), (890, 868), (880, 800), (614, 800)], PAPER)}</g>',
           poly([(827, 566), (1040, 566), (1040, 800), (827, 800)], shade(PAPER, 0.965)),
           TF(827, 640, 'Hi! Just checking', 'OMontXB', 36, INK, 360), TF(827, 690, 'on that payment', 'OMontXB', 36, INK, 360)]
    dots = 1 + int(lt * 3) % 3
    for d in range(3):
        bub.append(octo(797 + d * 30, 748, 9, GREY if d < dots else '#D3D0DC'))
    g.append(popg(''.join(bub), 827, 683, k))
    return ''.join(g)

PX, PY, PW, PH = 66, 566, 506, 816   # big paper phone
def phone_shell():
    g = [f'<g filter="url(#sh)">{rrect(PX, PY, PW, PH, 54, "#2B2B3F")}</g>',
         f'<clipPath id="ps"><rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="54"/></clipPath>',
         f'<g clip-path="url(#ps)">{poly([(PX+PW/2, PY), (PX+PW, PY), (PX+PW, PY+PH), (PX+PW/2, PY+PH)], "#22223A")}</g>',
         rrect(PX + 22, PY + 22, PW - 44, PH - 44, 36, '#F3F6FB'),
         poly([(PX + PW / 2, PY + 22), (PX + PW - 58, PY + 22), (PX + PW - 22, PY + 58), (PX + PW - 22, PY + PH - 22), (PX + PW / 2, PY + PH - 22)], '#E9EEF6')]
    # header
    g.append(rrect(PX + 22, PY + 22, PW - 44, 112, 36, WHITE))
    g.append(rrect(PX + 22, PY + 90, PW - 44, 44, 0, WHITE))
    g.append(f'<circle cx="{PX+82}" cy="{PY+78}" r="32" fill="{TEAL}"/>' + icon('note', PX + 82, PY + 78, 0.85, WHITE))
    g.append(TF(PX + 130, PY + 70, "Maya's Piano Studio", 'OMontXB', 30, INK, PW - 44 - 130, 'start'))
    g.append(TF(PX + 130, PY + 106, 'Example', 'OMontSemi', 30, GREY, 200, 'start'))
    return ''.join(g)

def invoice_msg(y0, lt, tap_at, paid_at, lines, t):
    """incoming text bubble with an invoice card and a Pay now button; returns svg and bottom y"""
    g = []
    bx, bw = PX + 44, PW - 88
    lh = 42; bh = 36 + lh * len(lines)
    g.append(rrect(bx, y0, bw, bh, 24, WHITE))
    for n, ln in enumerate(lines):
        g.append(TF(bx + 30, y0 + 52 + n * lh, ln, 'OMontBold', 32, INK, bw - 60, 'start'))
    cy = y0 + bh + 18
    ch = 238
    g.append(rrect(bx, cy, bw, ch, 24, WHITE))
    g.append(T(bx + 30, cy + 54, '4 lessons', 'OMontXB', 32, GREY, 'start'))
    g.append(T(bx + bw - 30, cy + 58, '$160', 'OFred', 50, INK, 'end'))
    paid = lt >= paid_at
    by = cy + 100; bh2 = 104
    g.append(rrect(bx + 30, by, bw - 60, bh2, bh2 / 2, GREEN if not paid else '#126B4A'))
    if paid:
        kk = pop(lt, paid_at, 0.3)
        g.append(popg(f'<circle cx="{bx+bw/2-70}" cy="{by+bh2/2}" r="24" fill="{WHITE}"/>' + icon('check', bx + bw / 2 - 70, by + bh2 / 2, 0.8, GREEN) +
                      T(bx + bw / 2 + 24, by + bh2 / 2 + 15, 'Paid', 'OMontBlack', 44, WHITE), bx + bw / 2, by + bh2 / 2, kk))
    else:
        pulse = 1 + 0.04 * math.sin(t * 6)
        g.append(f'<g transform="translate({bx+bw/2},{by+bh2/2}) scale({pulse:.3f}) translate({-(bx+bw/2)},{-(by+bh2/2)})">' +
                 T(bx + bw / 2, by + bh2 / 2 + 16, 'Pay now', 'OMontBlack', 44, WHITE) + '</g>')
    if tap_at <= lt < paid_at + 0.3:
        rk = clamp((lt - tap_at) / 0.5)
        g.append(f'<circle cx="{bx+bw/2+90}" cy="{by+bh2/2}" r="{10+30*rk:.1f}" fill="none" stroke="{WHITE}" stroke-width="5" opacity="{1-rk:.3f}"/>')
    return ''.join(g), cy + ch

def scene5(lt, t):
    g = [phone_shell()]
    k = pop(lt, 0.2, 0.4)
    msg, _ = invoice_msg(PY + 170, lt, 1.0, 1.4, ["Hi! Here's this month's", 'lesson invoice.'], t)
    g.append(f'<g opacity="{clamp(k*2):.3f}" transform="translate(0,{(1-k)*30:.1f})">{msg}</g>')
    kt = pop(lt, 2.0, 0.35)
    if kt > 0:
        bx, bw = PX + 44, PW - 88; y0 = PY + 576
        ty = (rrect(bx, y0, bw, 120, 24, '#DFF3E8') + TF(bx + 30, y0 + 52, 'Payment received.', 'OMontBold', 32, INK, bw - 60, 'start') +
              TF(bx + 30, y0 + 94, 'Thank you!', 'OMontBold', 32, GREEN, bw - 60, 'start'))
        g.append(f'<g opacity="{clamp(kt*2):.3f}" transform="translate(0,{(1-kt)*30:.1f})">{ty}</g>')
    # parent pays on their own phone
    g.append(person(848, FLOOR_Y, 0.78, PARENT, 'hold_phone', t, 'happy' if lt > 1.4 else 'smile', glow=GREENL if lt > 1.4 else None))
    # paid receipt pops, folds into a crane and flies away to the right
    kr = pop(lt, 1.55, 0.3)
    km = clamp((lt - 1.95) / 0.55)
    fx = clamp((lt - 2.5) / 0.8)
    rx, ry = 820, 690
    if kr > 0:
        e = inout(fx)
        x = rx + (1260 - rx) * e; y = ry - 30 * math.sin(e * math.pi)
        if km <= 0:
            face = (card(rx - 120, ry - 85, 240, 170, PAPER, ear=28, shadow='shs') +
                    f'<circle cx="{rx-58}" cy="{ry}" r="34" fill="{GREEN}"/>' + icon('check', rx - 58, ry, 1.0, WHITE) +
                    T(rx + 36, ry - 6, 'PAID', 'OMontBlack', 40, GREEN) + T(rx + 36, ry + 42, '$160', 'OFred', 42, INK))
            g.append(popg(face, rx, ry, kr))
        elif km < 1:
            g.append(morph(km, x, y, 240, 170, 0.9, GREENL, t))
        else:
            g.append(crane(x, y, 0.9, GREENL, t))
    kc = pop(lt, 2.7, 0.35)
    g.append(popg(chip(640, 790, 400, 74, 'Paid in one tap', t, fill=GREEN, tc=WHITE, size=32, bob=False), 840, 827, kc))
    return ''.join(g)

def scene6(lt, t):
    g = [phone_shell()]
    k0 = pop(lt, 0.15, 0.35)
    tag = (rrect(PX + 128, PY + 150, PW - 256, 58, 29, '#DCE3EE') +
           TF(PX + PW / 2, PY + 190, '3 days later', 'OMontXB', 30, GREY, PW - 320))
    g.append(f'<g opacity="{k0:.3f}">{tag}</g>')
    k = pop(lt, 0.45, 0.4)
    msg, _ = invoice_msg(PY + 226, lt, 1.5, 1.9, ['Friendly reminder:', 'your lesson invoice', 'is still open.'], t)
    g.append(f'<g opacity="{clamp(k*2):.3f}" transform="translate(0,{(1-k)*30:.1f})">{msg}</g>')
    kA = pop(lt, 0.9, 0.35)
    g.append(popg(chip(PX + 54, PY + PH - 132, PW - 108, 74, 'Sent automatically', t, fill=BLUE, tc=WHITE, size=30, bob=False), PX + PW / 2, PY + PH - 95, kA))
    # ledger: paid invoices land in the books
    lx, ly, lw, lh = 622, 694, 412, 490
    g.append(card(lx, ly, lw, lh, PAPER, ear=40))
    g.append(fold_rect(lx, ly + 40, lw - 40, 0, PAPER))
    g.append(f'<circle cx="{lx+66}" cy="{ly+72}" r="32" fill="{PLUM}"/>' + icon('book', lx + 66, ly + 72, 0.9, WHITE))
    g.append(TF(lx + 116, ly + 86, 'Your books', 'OFred', 46, INK, lw - 116 - 64, 'start'))
    rows = [('Lessons', '$120'), ('Lessons', '$200'), ('Lessons', '$160')]
    for n, (lab, amt) in enumerate(rows):
        ry = ly + 140 + n * 110
        new = n == 2
        kk = pop(lt, 2.1, 0.4) if new else 1
        if kk <= 0: continue
        fill = '#DFF3E8' if new else '#F1EFF6'
        row = (rrect(lx + 30, ry, lw - 60, 90, 18, fill) +
               f'<circle cx="{lx+80}" cy="{ry+45}" r="24" fill="{GREEN}"/>' + icon('check', lx + 80, ry + 45, 0.72, WHITE) +
               T(lx + 118, ry + 55, lab, 'OMontXB', 30, INK, 'start') + T(lx + lw - 62, ry + 57, amt, 'OFred', 36, INK, 'end'))
        g.append(f'<g opacity="{clamp(kk*2):.3f}" transform="translate({(1-kk)*40:.1f},0)">{row}</g>') if new else g.append(row)
    kU = pop(lt, 2.5, 0.35)
    g.append(popg(chip(lx, ly + lh + 30, lw, 74, 'Books updated', t, fill=GREEN, tc=WHITE, size=32, bob=False, icn='check', icol=GREENL), lx + lw / 2, ly + lh + 67, kU))
    # a crane hovers above the ledger
    g.append(crane(828 + 26 * math.sin(t * 1.3), 616 + 6 * math.sin(t * 2.6), 0.5, SUN, t, 0.6))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    lw = 560; lh = lw * 287 / 900
    k = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{k:.3f}"><image x="{540-lw/2}" y="380" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    k2 = pop(lt, 0.25, 0.4)
    s1 = fit('Want to get paid', 'OFred', 84, 940)
    g.append(f'<g opacity="{k2:.3f}">' + T(540, 680, 'Want to get paid', 'OFred', s1, WHITE) + T(540, 774, 'in a tap?', 'OFred', s1, SUN) + '</g>')
    # three-step paper strip
    k3 = pop(lt, 0.55, 0.45)
    strip = [card(70, 830, 940, 230, PAPER, ear=40)]
    for n, (ic, lab, c) in enumerate([('chat', 'Text it', BLUE), ('tap', 'Tap to pay', GREEN), ('book', 'Books updated', PLUM)]):
        cx = 70 + 157 + n * 313
        strip.append(f'<circle cx="{cx}" cy="905" r="46" fill="{c}"/>' + (icon(ic, cx, 905, 1.1, WHITE) if ic != 'tap' else T(cx, 927, '$', 'OFred', 62, WHITE)))
        strip.append(TF(cx, 1012, lab, 'OMontXB', 32, INK, 250))
    g.append(unfold(''.join(strip), 70, 945, k3))
    k4 = pop(lt, 0.85, 0.4)
    pulse = 1 + 0.035 * math.sin(t * 5) * (lt > 1.3)
    btn = f'<g filter="url(#sh)">{rrect(260, 1108, 560, 116, 58, SUN)}</g>' + T(540, 1183, 'Send me a DM', 'OMontBlack', 50, INK)
    g.append(popg(f'<g transform="translate(540,1166) scale({pulse:.3f}) translate(-540,-1166)">{btn}</g>', 540, 1166, k4))
    k5 = pop(lt, 1.1, 0.4)
    g.append(f'<g opacity="{k5:.3f}">' + T(540, 1312, 'thirdhandai.com', 'OMontBold', 42, WHITE) + '</g>')
    g.append(crane(170 + 10 * math.sin(t * 1.5), 1330, 0.55, SUN, t, 0.3))
    g.append(crane(910 + 10 * math.sin(t * 1.5 + 1), 1322, 0.55, CORAL, t, 1.9, flip=True))
    g.append(sparkle(110, 600, 20, t)); g.append(sparkle(975, 560, 24, t, 1.7))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    lt = t - s
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
    half = FADE / 2
    a = 1.0 if i == 0 else clamp((lt - half) / half)
    if i > 0 and lt < FADE:
        p = i - 1
        ao = 1 - clamp(lt / half)
        parts.append(stage_bg(p))
        if ao > 0:
            parts.append(f'<g opacity="{ao:.3f}">{SCENE_FN[p](t - SCENES[p][0], t)}{caption(*CAPTIONS[p], 9, SCOL[p]) if CAPTIONS[p] else ""}</g>')
        parts.append(f'<g opacity="{clamp(lt / FADE):.3f}">{stage_bg(i)}</g>')
    else:
        parts.append(stage_bg(i))
    parts.append(f'<g opacity="{a:.3f}">{SCENE_FN[i](lt, t)}</g>')
    if CAPTIONS[i]: parts.append(f'<g opacity="{a:.3f}">{caption(*CAPTIONS[i], lt, SCOL[i])}</g>')
    parts.append(top_band(t))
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
