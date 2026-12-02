#!/usr/bin/env python3
"""Third Hand AI reel: "The 11 PM Gift" (illustrated scrapbook).
Story: Jordan still needs a gift for Sam at 11 PM on Dec 22. Sam loves escape rooms, but the example escape room
(Lockbox Escape Rooms) only sells gift cards at its front desk, which is closed. The fix: a Gift cards button on the
site and in the bio, pick an amount, add a note, pay, and the card is emailed in seconds with a printable copy.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (see fonts.py)."""
import math, base64, os, sys, subprocess, random
from multiprocessing import Pool
from PIL import ImageFont
from people import figure, shade

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#1A1D26'; WHITE = '#FFFFFF'; GREY = '#5F5C58'; PEN = '#33261A'
KRAFT = '#D9BF94'; KRAFT2 = '#C9AA7A'; KRAFTD = '#A8875A'; CREAM = '#FFF8E8'; CREAM2 = '#F3E6C6'
FELT = '#1E4A3A'; FELT2 = '#255A47'; FELTD = '#163A2D'
BLUE = '#2A73D9'; BLUED = '#1450A8'; CTA_BG = '#1D5FC4'; CTA_BG2 = '#2468D0'
RED = '#D9443A'; REDD = '#B8322A'; GOLD = '#FFC72C'; GOLDD = '#E0A800'; GREEN = '#1A845C'; GREENL = '#2BBF7F'
PINK = '#F7C6CF'; YELN = '#FFE58A'; MINT = '#CDEBDD'; SKY = '#CFE2FA'; PURPLE = '#7B5CD6'; ORANGE = '#E87D1E'
NIGHT = '#22305A'; NIGHT2 = '#2E3F70'

SCENES = [(0.0, 3.0), (3.0, 6.4), (6.4, 9.8), (9.8, 13.2), (13.2, 16.6), (16.6, 20.0), (20.0, 23.6)]
DUR = SCENES[-1][1]
FLIP = 0.5          # page-turn length
DELAY = 0.3         # new page's animations start after the flip is mostly done
STAGE_TOP, BAND_TOP = 300, 1480

CAPTIONS = [
    None,
    ('Dec 22, 11 PM. *Jordan still needs a gift for Sam.*', 'moon', NIGHT2),
    ("Lockbox's site says *gift cards at the front desk only.*", 'lock', RED),
    ('The fix: a *Gift cards button* on your site and bio.', 'gift', GREEN),
    ('Pick an amount, *add a note,* and pay.', 'pen', PURPLE),
    ("It's *emailed in seconds,* with a printable copy.", 'mail', BLUE),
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
def inout(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def fit(text, font, size, maxw, floor=30):
    while tw(text, font, size) > maxw and size > floor: size -= 1
    assert tw(text, font, size) <= maxw, (text, size, tw(text, font, size), maxw)
    return size

def TF(x, y, s, font, size, fill, maxw, anchor='middle', extra=''):
    return T(x, y, s, font, fit(s, font, size, maxw), fill, anchor, extra)

def popg(inner, cx, cy, k):
    """fade + gentle grow from 92% (no overshoot, so nothing grows past its spot)"""
    if k <= 0: return ''
    s = 0.92 + 0.08 * k
    return f'<g opacity="{clamp(k*1.6):.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

def fadein(inner, k, dx=0, dy=0):
    if k <= 0: return ''
    return f'<g opacity="{k:.3f}" transform="translate({(1-k)*dx:.1f},{(1-k)*dy:.1f})">{inner}</g>'

def rot(inner, cx, cy, a):
    return f'<g transform="rotate({a:.2f},{cx:.1f},{cy:.1f})">{inner}</g>'

# ---------------- icons (about 48x48, centred) ----------------
def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    sw = 'fill="none" stroke="%s" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"' % c
    if kind == 'moon':
        g += f'<path d="M6,-20 A20,20 0 1 0 20,8 A15,15 0 1 1 6,-20 Z" fill="{c}"/>'
    elif kind == 'lock':
        g += f'<rect x="-17" y="-4" width="34" height="28" rx="5" fill="{c}"/><path d="M-10,-4 V-12 A10,10 0 0 1 10,-12 V-4" {sw}/>'
    elif kind == 'gift':
        g += (f'<rect x="-20" y="-6" width="40" height="28" rx="3" {sw}/><rect x="-23" y="-15" width="46" height="10" rx="3" {sw}/>'
              f'<path d="M0,-15 V22" {sw}/><path d="M0,-15 C-4,-26 -18,-26 -14,-17 C-12,-14 -6,-15 0,-15 C6,-15 12,-14 14,-17 C18,-26 4,-26 0,-15" {sw}/>')
    elif kind == 'pen':
        g += f'<path d="M-18,18 L-14,6 L10,-18 L18,-10 L-6,14 Z" {sw}/><path d="M5,-13 L13,-5" {sw}/>'
    elif kind == 'mail':
        g += f'<rect x="-22" y="-15" width="44" height="32" rx="4" {sw}/><path d="M-20,-12 L0,4 L20,-12" {sw}/>'
    elif kind == 'check':
        g += f'<path d="M-14,0 l9,10 l19,-20" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'x':
        g += f'<path d="M-11,-11 L11,11 M11,-11 L-11,11" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round"/>'
    elif kind == 'bell':
        g += f'<path d="M-15,10 V-2 A15,15 0 0 1 15,-2 V10 L20,15 H-20 Z" fill="{c}"/><circle cx="0" cy="20" r="5" fill="{c}"/>'
    elif kind == 'key':
        g += f'<circle cx="-10" cy="0" r="10" {sw}/><path d="M0,0 H22 M14,0 V8 M20,0 V6" {sw}/>'
    elif kind == 'star':
        pts = ' '.join(f'{20*math.cos(math.radians(-90+36*j))*(1 if j%2==0 else 0.45):.1f},{20*math.sin(math.radians(-90+36*j))*(1 if j%2==0 else 0.45):.1f}' for j in range(10))
        g += f'<polygon points="{pts}" fill="{c}"/>'
    elif kind == 'snow':
        for a in (0, 60, 120):
            g += f'<g transform="rotate({a})"><path d="M0,-20 V20 M-6,-14 L0,-8 L6,-14 M-6,14 L0,8 L6,14" {sw}/></g>'
    elif kind == 'heart':
        g += f'<path d="M0,18 C-26,0 -20,-20 -8,-18 C-3,-17 0,-12 0,-9 C0,-12 3,-17 8,-18 C20,-20 26,0 0,18 Z" fill="{c}"/>'
    elif kind == 'ticket':
        g += f'<path d="M-22,-13 H22 V-5 A5,5 0 0 0 22,5 V13 H-22 V5 A5,5 0 0 0 -22,-5 Z" {sw}/><path d="M6,-9 V9" stroke="{c}" stroke-width="3" stroke-dasharray="3 3"/>'
    elif kind == 'link':
        g += (f'<path d="M-4,4 L4,-4" {sw}/><path d="M-2,-8 L4,-14 A7,7 0 0 1 14,-4 L8,2" {sw}/>'
              f'<path d="M2,8 L-4,14 A7,7 0 0 1 -14,4 L-8,-2" {sw}/>')
    elif kind == 'print':
        g += (f'<rect x="-22" y="-6" width="44" height="22" rx="4" {sw}/><path d="M-12,-6 V-20 H12 V-6" {sw}/>'
              f'<path d="M-12,10 V22 H12 V10" {sw}/>')
    elif kind == 'hand':    # pointing hand cursor, fingertip at 0,0
        g += (f'<path d="M-6,4 V-22 A6,6 0 0 1 6,-22 V0 L6,-6 A6,6 0 0 1 18,-6 V2 A6,6 0 0 1 30,2 V8 A6,6 0 0 1 40,10 V30 Q40,52 18,52 H6 Q-8,52 -16,38 L-28,18 A7,7 0 0 1 -16,10 Z"'
              f' fill="{WHITE}" stroke="{INK}" stroke-width="4" stroke-linejoin="round" transform="translate(0,22)"/>')
    return g + '</g>'

# ---------------- paper bits ----------------
rng = random.Random(7)
FIBERS = []
for _ in range(420):
    x = rng.uniform(20, W - 20); y = rng.uniform(STAGE_TOP + 20, BAND_TOP - 20)
    a = rng.uniform(0, math.pi); L = rng.uniform(8, 26)
    FIBERS.append((x, y, x + L * math.cos(a), y + L * math.sin(a), rng.choice([KRAFT2, '#E6D0A8', KRAFTD])))
_fib = None
def fibers():
    global _fib
    if _fib is None:
        _fib = ''.join(f'<path d="M{a:.0f},{b:.0f} L{c:.0f},{d:.0f}" stroke="{col}" stroke-width="2" opacity="0.55"/>' for a, b, c, d, col in FIBERS)
    return _fib

def stage_bg(i):
    if i == 6:
        g = [f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="{CTA_BG}"/>']
        for y in range(STAGE_TOP + 30, BAND_TOP, 46):
            g.append(f'<path d="M0,{y} H{W}" stroke="{CTA_BG2}" stroke-width="3"/>')
        g.append(f'<rect x="18" y="{STAGE_TOP+18}" width="{W-36}" height="{BAND_TOP-STAGE_TOP-36}" rx="10" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-dasharray="14 10" opacity="0.55"/>')
        return ''.join(g)
    return (f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="{KRAFT}"/>' + fibers() +
            f'<rect x="16" y="{STAGE_TOP+16}" width="{W-32}" height="{BAND_TOP-STAGE_TOP-32}" rx="10" fill="none" stroke="{KRAFTD}" stroke-width="3" stroke-dasharray="14 10"/>')

def shadow(x, y, w, h, rx=10, o=0.22):
    return f'<rect x="{x+8}" y="{y+10}" width="{w}" height="{h}" rx="{rx}" fill="#000000" opacity="{o}"/>'

def pin(x, y, col=RED):
    return (f'<ellipse cx="{x+5}" cy="{y+9}" rx="13" ry="7" fill="#000000" opacity="0.25"/>'
            f'<circle cx="{x}" cy="{y}" r="15" fill="{col}" stroke="{INK}" stroke-width="3"/>'
            f'<circle cx="{x-5}" cy="{y-5}" r="5" fill="#FFFFFF" opacity="0.7"/>')

def stitch(x, y, w, h, col, rx=10, inset=14):
    return f'<rect x="{x+inset}" y="{y+inset}" width="{w-2*inset}" height="{h-2*inset}" rx="{rx}" fill="none" stroke="{col}" stroke-width="3" stroke-dasharray="12 9"/>'

def card(x, y, w, h, fill, rx=10, sh=True, stroke=INK):
    return (shadow(x, y, w, h, rx) if sh else '') + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="4"/>'

def sticky(x, y, w, h, col):
    fold = 34
    return (shadow(x, y, w, h, 2) +
            f'<path d="M{x},{y} H{x+w} V{y+h-fold} L{x+w-fold},{y+h} H{x} Z" fill="{col}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M{x+w},{y+h-fold} L{x+w-fold},{y+h-fold} L{x+w-fold},{y+h} Z" fill="{shade(col,0.82)}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')

def tape_strip(x, y, w, h, base, stripe, a=0):
    """washi tape with zigzag ends, drawn as its own piece (never laid across another object's edge)"""
    z = 10; n = max(2, int(h // 16))
    left = ' '.join(f'L{x + (z if j % 2 else 0)},{y + h - j*h/n:.1f}' for j in range(n + 1))
    right = ' '.join(f'L{x + w - (z if j % 2 else 0)},{y + j*h/n:.1f}' for j in range(n + 1))
    d = f'M{x},{y} {right} {left} Z'
    cid = f'tp{int(x)}{int(y)}'
    stripes = ''.join(f'<path d="M{x+sx},{y+h+4} L{x+sx+h},{y-4}" stroke="{stripe}" stroke-width="12" opacity="0.35"/>' for sx in range(-h, int(w) + h, 34))
    return (f'<g transform="rotate({a},{x+w/2},{y+h/2})"><clipPath id="{cid}"><path d="{d}"/></clipPath>'
            f'<path d="{d}" fill="{base}" stroke="{shade(base,0.75)}" stroke-width="2"/><g clip-path="url(#{cid})">{stripes}</g></g>')

def polaroid(x, y, w, h, photo_fn, label, lt, t, cid, label_size=44, mb=104, mt=46):
    m = 22
    px, py, pw, ph = x + m, y + mt, w - 2 * m, h - mt - mb
    g = [shadow(x, y, w, h, 6), f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#FCFBF7" stroke="{INK}" stroke-width="4"/>',
         f'<clipPath id="{cid}"><rect x="{px}" y="{py}" width="{pw}" height="{ph}"/></clipPath>',
         f'<g clip-path="url(#{cid})">{photo_fn(px, py, pw, ph, lt, t)}</g>',
         f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="none" stroke="{INK}" stroke-width="3"/>']
    if label:
        g.append(TF(x + w / 2, py + ph + mb / 2 + label_size * 0.36, label, 'SCav', label_size, PEN, w - 2 * m - 20))
    return ''.join(g)

def check_mark(x, y, k, col=GREEN, s=1.0):
    if k <= 0: return ''
    pts = [(-14, 0), (-5, 10), (14, -10)]
    L1 = math.dist(pts[0], pts[1]); L2 = math.dist(pts[1], pts[2]); left = (L1 + L2) * clamp(k)
    d = f'M{pts[0][0]},{pts[0][1]}'
    f1 = min(1, left / L1); d += f' L{pts[0][0]+(pts[1][0]-pts[0][0])*f1:.1f},{pts[0][1]+(pts[1][1]-pts[0][1])*f1:.1f}'
    if left > L1:
        f2 = (left - L1) / L2; d += f' L{pts[1][0]+(pts[2][0]-pts[1][0])*f2:.1f},{pts[1][1]+(pts[2][1]-pts[1][1])*f2:.1f}'
    return f'<g transform="translate({x},{y}) scale({s})"><path d="{d}" fill="none" stroke="{col}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></g>'

def oval_draw(cx, cy, rx, ry, k, col=RED, sw=6):
    if k <= 0: return ''
    k = clamp(k)
    a0 = -150; a1 = a0 + 370 * k
    pts = []
    for j in range(61):
        a = math.radians(a0 + (a1 - a0) * j / 60)
        r = 1 + 0.03 * math.sin(a * 3)
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    d = 'M' + ' L'.join(f'{px:.1f},{py:.1f}' for px, py in pts)
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-linecap="round"/>'

# ---------------- top band: felt, twinkling string lights, tape title, page sticker ----------------
BULB_COLS = [RED, GOLD, '#4FC3F7', GREENL, '#F48FB1']
def wire_y(x, t):
    span = 540; u = (x % span) / span
    sag = 38 + 4 * math.sin(t * 1.3)
    return 26 + 4 * math.sin(x / span * math.pi * 2 + t) * 0 + sag * 4 * u * (1 - u)

def top_band(t, i, lt):
    g = [f'<rect x="0" y="0" width="{W}" height="{STAGE_TOP}" fill="{FELT}"/>']
    for x in range(0, W, 18):
        g.append(f'<path d="M{x},0 V{STAGE_TOP}" stroke="{FELT2}" stroke-width="2" opacity="0.35"/>')
    pts = [(x, wire_y(x, t)) for x in range(-20, W + 21, 10)]
    g.append('<path d="M' + ' L'.join(f'{x},{y:.1f}' for x, y in pts) + '" fill="none" stroke="#0E241B" stroke-width="5"/>')
    for n, x in enumerate(range(45, W, 90)):
        y = wire_y(x, t)
        sway = 7 * math.sin(t * 2.0 + n * 0.9)
        col = BULB_COLS[n % 5]
        on = 0.5 + 0.5 * math.sin(t * 4.0 + n * 1.7)
        glow = f'<ellipse cx="0" cy="30" rx="{20+8*on:.1f}" ry="{26+8*on:.1f}" fill="{col}" opacity="{0.18+0.3*on:.3f}"/>'
        bulb = (f'<rect x="-8" y="0" width="16" height="14" rx="3" fill="#2B3A33" stroke="#0E241B" stroke-width="2"/>'
                f'<path d="M-11,14 Q-14,34 0,46 Q14,34 11,14 Z" fill="{col}" stroke="{shade(col,0.6)}" stroke-width="2"/>'
                f'<ellipse cx="-4" cy="24" rx="3" ry="6" fill="#FFFFFF" opacity="{0.35+0.45*on:.3f}"/>')
        g.append(f'<g transform="translate({x},{y:.1f}) rotate({sway:.2f})">{glow}{bulb}</g>')
    # title on a strip of washi tape (sits on the felt by itself)
    g.append(tape_strip(36, 140, 780, 128, CREAM, RED))
    g.append(TF(426, 228, 'THE 11 PM GIFT', 'SMark', 76, PEN, 680))
    # page counter sticker
    cx, cy = 944, 204
    wob = 3 * math.sin(t * 1.8)
    st = (f'<circle cx="{cx}" cy="{cy}" r="66" fill="{CREAM}" stroke="{RED}" stroke-width="6"/>'
          f'<circle cx="{cx}" cy="{cy}" r="54" fill="none" stroke="{RED}" stroke-width="2" stroke-dasharray="6 6"/>'
          + T(cx, cy - 14, 'PAGE', 'SMontXB', 30, RED) + T(cx, cy + 34, f'{i+1}/7', 'SMontBlack', 44, PEN))
    g.append(rot(st, cx, cy, wob))
    return ''.join(g)

# ---------------- bottom band: felt, scrolling sticker strip, rubber stamp, hopping gift boxes ----------------
STICKERS = [('gift', RED), ('key', GOLDD), ('snow', BLUE), ('heart', '#E0537A'), ('ticket', GREEN), ('star', ORANGE), ('lock', PURPLE)]
def gift_box(cx, base, w, h, col, ribbon, hop, tilt):
    g = [f'<rect x="{cx-w/2}" y="{base-h}" width="{w}" height="{h}" rx="6" fill="{col}" stroke="{INK}" stroke-width="4"/>',
         f'<rect x="{cx-9}" y="{base-h+2}" width="18" height="{h-4}" fill="{ribbon}"/>']
    lw, lh = w + 16, 30
    ly = base - h - lh - 4 - hop
    lid = (f'<rect x="{cx-lw/2}" y="{ly:.1f}" width="{lw}" height="{lh}" rx="6" fill="{shade(col,1.12)}" stroke="{INK}" stroke-width="4"/>'
           f'<rect x="{cx-9}" y="{ly+2:.1f}" width="18" height="{lh-4}" fill="{ribbon}"/>'
           f'<path d="M{cx},{ly:.1f} C{cx-8},{ly-26:.1f} {cx-38},{ly-26:.1f} {cx-30},{ly-8:.1f} C{cx-26},{ly-2:.1f} {cx-10},{ly-2:.1f} {cx},{ly:.1f}'
           f' C{cx+10},{ly-2:.1f} {cx+26},{ly-2:.1f} {cx+30},{ly-8:.1f} C{cx+38},{ly-26:.1f} {cx+8},{ly-26:.1f} {cx},{ly:.1f} Z" fill="{ribbon}" stroke="{INK}" stroke-width="3"/>')
    g.append(rot(lid, cx, ly + lh, tilt))
    return ''.join(g)

def rubber_stamp(cx, by, s=1.0):
    """by = bottom of the rubber; total height 96"""
    return (f'<g transform="translate({cx:.1f},{by:.1f}) scale({s:.3f})">'
            f'<rect x="-80" y="-18" width="160" height="18" rx="3" fill="{RED}" stroke="{INK}" stroke-width="3"/>'
            f'<rect x="-86" y="-40" width="172" height="24" rx="5" fill="#B9874E" stroke="{INK}" stroke-width="3"/>'
            f'<rect x="-14" y="-72" width="28" height="34" fill="#9C6B37" stroke="{INK}" stroke-width="3"/>'
            f'<ellipse cx="0" cy="-80" rx="30" ry="16" fill="#B9874E" stroke="{INK}" stroke-width="3"/></g>')

def bottom_band(t):
    g = [f'<rect x="0" y="{BAND_TOP}" width="{W}" height="{H-BAND_TOP}" fill="{FELT}"/>']
    for x in range(0, W, 18):
        g.append(f'<path d="M{x},{BAND_TOP} V{H}" stroke="{FELT2}" stroke-width="2" opacity="0.35"/>')
    g.append(f'<rect x="0" y="{BAND_TOP}" width="{W}" height="6" fill="{FELTD}"/>')
    # sticker strip: cream ribbon window, stickers scroll left inside it
    sx0, sy0, sw_, sh_ = 30, 1510, 1020, 168
    g.append(f'<rect x="{sx0}" y="{sy0}" width="{sw_}" height="{sh_}" rx="16" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<clipPath id="strip"><rect x="{sx0+10}" y="{sy0+10}" width="{sw_-20}" height="{sh_-20}" rx="10"/></clipPath>')
    sp = 170; off = (t * 90) % (sp * len(STICKERS))
    st = []
    for n in range(-1, 9):
        idx = n + int(t * 90 // (sp * len(STICKERS))) * 0
        x = sx0 + 100 + n * sp - (t * 90) % sp
        k = (n + int(t * 90 // sp)) % len(STICKERS)
        kind, col = STICKERS[k]
        a = 8 * math.sin(t * 2.4 + k)
        edge = min(x - (sx0 + 10), (sx0 + sw_ - 10) - x)
        op = clamp((edge - 62) / 50)
        if op <= 0: continue
        st.append(f'<g opacity="{op:.3f}" transform="rotate({a:.2f},{x:.1f},{sy0+sh_/2})"><circle cx="{x:.1f}" cy="{sy0+sh_/2}" r="58" fill="#FFFFFF" stroke="{INK}" stroke-width="3"/>'
                  f'<circle cx="{x:.1f}" cy="{sy0+sh_/2}" r="47" fill="{col}"/>{icon(kind, x, sy0+sh_/2, 1.2, WHITE)}</g>')
    g.append(f'<g clip-path="url(#strip)">{"".join(st)}</g>')
    # gift tag with a rubber stamp working on it
    tx, ty, tw_, th = 40, 1706, 460, 190
    tag = (f'M{tx+40},{ty} H{tx+tw_} V{ty+th} H{tx+40} L{tx},{ty+th-50} V{ty+50} Z')
    g.append(f'<path d="{tag}" transform="translate(8,10)" fill="#000000" opacity="0.25"/>')
    g.append(f'<path d="{tag}" fill="{CREAM2}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    g.append(f'<circle cx="{tx+46}" cy="{ty+th/2}" r="14" fill="{FELT}" stroke="{INK}" stroke-width="3"/>')
    msg = 'Happy holidays!'
    fs = 52
    mw = tw(msg, "SCav", fs); mx0 = tx + 96; my = ty + 130
    per = 3.4; p = (t % per) / per
    if p < 0.65: rv = inout(p / 0.65); fade = 1.0
    elif p < 0.85: rv = 1.0; fade = 1.0
    else: rv = 1.0; fade = 1 - (p - 0.85) / 0.15
    g.append(f'<clipPath id="wr"><rect x="{mx0-4}" y="{my-60}" width="{(mw+8)*rv:.1f}" height="80"/></clipPath>')
    g.append(f'<g clip-path="url(#wr)" opacity="{fade:.3f}">' + T(mx0, my, msg, 'SCav', fs, PEN, 'start') + '</g>')
    g.append(f'<path d="M{mx0},{my+22} H{mx0+mw}" stroke="{KRAFTD}" stroke-width="3" stroke-dasharray="4 8"/>')
    if p < 0.65: px_ = mx0 + mw * rv
    elif p < 0.85: px_ = mx0 + mw
    else: px_ = mx0 + mw - mw * inout((p - 0.85) / 0.15)
    py_ = my - 14 + (5 * math.sin(t * 22) if p < 0.65 else 0)
    L = 66; ang = math.radians(-62)
    ex, ey = px_ + L * math.cos(ang), py_ + L * math.sin(ang)
    g.append(f'<path d="M{px_+6:.1f},{py_-10:.1f} L{ex:.1f},{ey:.1f}" stroke="{INK}" stroke-width="22" stroke-linecap="round"/>'
             f'<path d="M{px_+6:.1f},{py_-10:.1f} L{ex:.1f},{ey:.1f}" stroke="{BLUE}" stroke-width="15" stroke-linecap="round"/>'
             f'<path d="M{px_:.1f},{py_:.1f} L{px_-1:.1f},{py_-19:.1f} L{px_+14:.1f},{py_-12:.1f} Z" fill="#E8C49A" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
             f'<circle cx="{px_:.1f}" cy="{py_:.1f}" r="3" fill="{INK}"/>')
    # three gift boxes taking turns to pop their lids
    boxes = [(620, 140, 104, RED, GOLD), (800, 150, 124, BLUE, '#FFFFFF'), (975, 126, 96, GOLD, RED)]
    for n, (cx, w, h, col, rib) in enumerate(boxes):
        ph = ((t - n * 0.55) % 1.8) / 1.8
        hop = 34 * math.sin(math.pi * clamp(ph / 0.35)) if ph < 0.35 else 0
        tilt = (-8 if n % 2 else 8) * math.sin(math.pi * clamp(ph / 0.35)) if ph < 0.35 else 0
        g.append(f'<ellipse cx="{cx}" cy="{1892}" rx="{w/2+10}" ry="8" fill="#000000" opacity="0.25"/>')
        g.append(gift_box(cx, 1888, w, h, col, rib, hop, tilt))
    return ''.join(g)

# ---------------- caption card ----------------
def caption(text, kind, col, lt):
    if not text: return ''
    k = pop(lt, 0.0, 0.4)
    x0, y0, w, h = 40, 334, 1000, 180
    parts = []; hl = False
    for p in text.split('*'):
        if p: parts.append((p, hl))
        hl = not hl
    size = 46; maxw = w - 214
    words = [(wd, hlb) for seg, hlb in parts for wd in seg.split(' ') if wd]
    def wrap(sz):
        lines = [[]]; cur = 0
        for wd, hlb in words:
            ww = tw(wd + ' ', 'SMontXB', sz)
            if cur + ww - tw(' ', 'SMontXB', sz) > maxw and lines[-1]:
                lines.append([]); cur = 0
            lines[-1].append((wd, hlb)); cur += ww
        return lines
    lines = wrap(size)
    while len(lines) > 2: size -= 2; lines = wrap(size)
    assert size >= 40, (text, size)
    for ln in lines:
        assert tw(' '.join(w for w, _ in ln), 'SMontXB', size) <= maxw
    inner = [card(x0, y0, w, h, '#FFFDF7', 8),
             f'<rect x="{x0+20}" y="{y0+20}" width="140" height="{h-40}" rx="10" fill="{col}"/>',
             icon(kind, x0 + 90, y0 + h / 2, 1.6, WHITE)]
    lh = size * 1.24
    ty = y0 + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for li, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BLUED if hlb else INK}">{esc(wd)} </tspan>' for wd, hlb in ln)
        inner.append(f'<text x="{x0+190}" y="{ty+li*lh:.1f}" font-family="SMontXB" font-size="{size}" text-anchor="start" xml:space="preserve">{spans}</text>')
    return fadein(''.join(inner), k, 0, -24)

# ---------------- people ----------------
JORDAN = dict(skin='#C68A5E', hair='#2B1B14', hairstyle='bun', outfit='jacket', tee='#F2EEE4', jacket='#C0392B',
              trousers='#34495E', shoes='#3A2A22', earrings=True)

# ---------------- photo contents ----------------
def snowfall(px, py, pw, ph, t, n=26, seed=3):
    r = random.Random(seed); g = []
    for j in range(n):
        x0 = r.uniform(0, pw); sp = r.uniform(40, 80); rr_ = r.uniform(3, 6); ph0 = r.uniform(0, ph)
        y = py + (ph0 + t * sp) % ph
        x = px + x0 + 8 * math.sin(t * 1.5 + j)
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rr_:.1f}" fill="#FFFFFF" opacity="0.85"/>')
    return ''.join(g)

def photo_clock(px, py, pw, ph, lt, t):
    g = [f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="{NIGHT}"/>']
    # window with snow, on the left
    wx, wy, ww, wh = px + 30, py + 34, 170, 220
    g.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" fill="#13204A" stroke="#C9B48A" stroke-width="10"/>')
    g.append(f'<clipPath id="win1"><rect x="{wx+5}" y="{wy+5}" width="{ww-10}" height="{wh-10}"/></clipPath>')
    g.append(f'<g clip-path="url(#win1)"><circle cx="{wx+120}" cy="{wy+60}" r="26" fill="#FFF4C2"/>{snowfall(wx, wy, ww, wh, t, 14, 5)}</g>')
    g.append(f'<path d="M{wx+ww/2},{wy+5} V{wy+wh-5} M{wx+5},{wy+wh/2} H{wx+ww-5}" stroke="#C9B48A" stroke-width="6"/>')
    # wall clock reading 11:04
    cx, cy, r = px + pw - 130, py + 150, 96
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r+10}" fill="#B9874E" stroke="{INK}" stroke-width="4"/><circle cx="{cx}" cy="{cy}" r="{r}" fill="{CREAM}" stroke="{INK}" stroke-width="3"/>')
    for j in range(12):
        a = math.radians(j * 30 - 90)
        L = 14 if j % 3 == 0 else 8
        g.append(f'<path d="M{cx+(r-6)*math.cos(a):.1f},{cy+(r-6)*math.sin(a):.1f} L{cx+(r-6-L)*math.cos(a):.1f},{cy+(r-6-L)*math.sin(a):.1f}" stroke="{INK}" stroke-width="{4 if j%3==0 else 2}"/>')
    sec = (4 * 60 + t * 6) % 60
    ah = math.radians((11 + 4 / 60) * 30 - 90); am = math.radians((4 + sec / 60) * 6 - 90); asec = math.radians(sec * 6 - 90)
    g.append(f'<path d="M{cx},{cy} L{cx+48*math.cos(ah):.1f},{cy+48*math.sin(ah):.1f}" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>')
    g.append(f'<path d="M{cx},{cy} L{cx+72*math.cos(am):.1f},{cy+72*math.sin(am):.1f}" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    g.append(f'<path d="M{cx},{cy} L{cx+78*math.cos(asec):.1f},{cy+78*math.sin(asec):.1f}" stroke="{RED}" stroke-width="2.5"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="7" fill="{RED}"/>')
    # side table with a glowing phone and a lamp
    tyy = py + ph - 90
    g.append(f'<rect x="{px}" y="{tyy}" width="{pw}" height="90" fill="#3A2A22"/><rect x="{px}" y="{tyy}" width="{pw}" height="10" fill="#5A4130"/>')
    g.append(f'<rect x="{px+60}" y="{tyy-26}" width="84" height="22" rx="5" fill="{INK}"/>')
    gl = 0.35 + 0.25 * math.sin(t * 3)
    g.append(f'<ellipse cx="{px+102}" cy="{tyy-36}" rx="70" ry="24" fill="#8FD8FF" opacity="{gl:.3f}"/>')
    g.append(f'<rect x="{px+66}" y="{tyy-22}" width="72" height="14" rx="3" fill="#8FD8FF"/>')
    mx = px + pw - 150
    g.append(f'<path d="M{mx-34},{tyy-70} H{mx+34} L{mx+30},{tyy-4} H{mx-30} Z" fill="{RED}" stroke="{INK}" stroke-width="3"/>'
             f'<path d="M{mx+32},{tyy-58} q30,6 2,40" fill="none" stroke="{INK}" stroke-width="6"/>')
    for j in range(3):
        ph_ = (t * 0.6 + j / 3) % 1
        sy_ = tyy - 82 - 40 * ph_
        g.append(f'<path d="M{mx-14+j*14},{sy_:.1f} q-6,-8 0,-16" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round" opacity="{0.6*math.sin(math.pi*ph_):.3f}"/>')
    return ''.join(g)

def photo_living(px, py, pw, ph, lt, t):
    g = [f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="#4A3F6B"/>']
    for x in range(int(px), int(px + pw), 46):
        g.append(f'<path d="M{x},{py} V{py+ph}" stroke="#54497A" stroke-width="14"/>')
    floor = py + ph - 110
    g.append(f'<rect x="{px}" y="{floor}" width="{pw}" height="110" fill="#7A5236"/><rect x="{px}" y="{floor}" width="{pw}" height="12" fill="#5C3D28"/>')
    # window
    wx, wy, ww, wh = px + 34, py + 50, 170, 230
    g.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" fill="#13204A" stroke="#E8DCC2" stroke-width="10"/>')
    g.append(f'<clipPath id="win2"><rect x="{wx+5}" y="{wy+5}" width="{ww-10}" height="{wh-10}"/></clipPath>')
    g.append(f'<g clip-path="url(#win2)"><circle cx="{wx+50}" cy="{wy+56}" r="24" fill="#FFF4C2"/>{snowfall(wx, wy, ww, wh, t, 14, 9)}</g>')
    g.append(f'<path d="M{wx+ww/2},{wy+5} V{wy+wh-5} M{wx+5},{wy+wh/2} H{wx+ww-5}" stroke="#E8DCC2" stroke-width="6"/>')
    # small decorated tree on the right
    trx, trb = px + pw - 104, floor + 30
    g.append(f'<rect x="{trx-14}" y="{trb-44}" width="28" height="44" fill="#6B4226"/>')
    g.append(f'<rect x="{trx-36}" y="{trb-26}" width="72" height="34" rx="4" fill="#B8322A" stroke="{INK}" stroke-width="3"/>')
    for k, (yb, hw) in enumerate(((trb - 40, 84), (trb - 110, 68), (trb - 176, 50))):
        g.append(f'<path d="M{trx-hw},{yb} L{trx},{yb-110} L{trx+hw},{yb} Z" fill="#1F7A4D" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    for k, (ox, oy) in enumerate(((-40, -70), (30, -90), (-18, -150), (22, -200), (-10, -240), (44, -46))):
        on = 0.5 + 0.5 * math.sin(t * 4 + k * 1.3)
        c = BULB_COLS[k % 5]
        g.append(f'<circle cx="{trx+ox}" cy="{trb+oy}" r="8" fill="{c}" opacity="{0.6+0.4*on:.3f}"/>')
    g.append(icon('star', trx, trb - 296, 1.0, GOLD))
    # Jordan, centred, holding the phone
    g.append(figure(px + pw / 2 - 20, floor + 62, 0.9, JORDAN, 'hold_phone', t, 'worried', phone_glow=True))
    return ''.join(g)

def photo_jordan_small(mood, sc=0.5, fl=60):
    def fn(px, py, pw, ph, lt, t):
        g = [f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="#4A3F6B"/>']
        for x in range(int(px), int(px + pw), 40):
            g.append(f'<path d="M{x},{py} V{py+ph}" stroke="#54497A" stroke-width="12"/>')
        floor = py + ph - fl
        g.append(f'<rect x="{px}" y="{floor}" width="{pw}" height="{fl}" fill="#7A5236"/><rect x="{px}" y="{floor}" width="{pw}" height="8" fill="#5C3D28"/>')
        lx = px + pw - 64
        g.append(f'<ellipse cx="{lx}" cy="{floor-150}" rx="70" ry="54" fill="#FFD27A" opacity="0.16"/>')
        g.append(f'<path d="M{lx-34},{floor-130} L{lx-22},{floor-176} H{lx+22} L{lx+34},{floor-130} Z" fill="#F4B860" stroke="{INK}" stroke-width="3"/>')
        g.append(f'<rect x="{lx-4}" y="{floor-130}" width="8" height="118" fill="#B9874E"/><rect x="{lx-26}" y="{floor-16}" width="52" height="14" rx="5" fill="#B9874E" stroke="{INK}" stroke-width="2"/>')
        g.append(figure(px + pw / 2 - 40, floor + 34 * sc / 0.5, sc, JORDAN, 'hold_phone', t, mood, phone_glow=(mood == 'happy')))
        return ''.join(g)
    return fn

# ---------------- phone mockup ----------------
PX, PY, PW, PH = 70, 556, 460, 880
SX, SY, SW, SH = PX + 20, PY + 64, PW - 40, PH - 124
def phone_frame(screen):
    return (shadow(PX, PY, PW, PH, 54, 0.28) +
            f'<rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="54" fill="{INK}"/>'
            f'<rect x="{PX+190}" y="{PY+26}" width="80" height="14" rx="7" fill="#3A3D48"/>'
            f'<clipPath id="scr"><rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" rx="14"/></clipPath>'
            f'<rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" rx="14" fill="#FFFFFF"/>'
            f'<g clip-path="url(#scr)">{screen}</g>'
            f'<rect x="{PX+170}" y="{PY+PH-38}" width="120" height="10" rx="5" fill="#3A3D48"/>')

def padlock_logo(cx, cy, s=1.0, c=PURPLE):
    return (f'<g transform="translate({cx},{cy}) scale({s})"><circle r="30" fill="{c}"/>'
            f'<rect x="-14" y="-4" width="28" height="22" rx="4" fill="#FFFFFF"/><path d="M-8,-4 V-10 A8,8 0 0 1 8,-10 V-4" fill="none" stroke="#FFFFFF" stroke-width="5"/>'
            f'<circle cx="0" cy="5" r="3.5" fill="{c}"/><rect x="-1.5" y="6" width="3" height="7" fill="{c}"/></g>')

def site_header():
    return (f'<rect x="{SX}" y="{SY}" width="{SW}" height="118" fill="#F4F0FA"/>' + padlock_logo(SX + 52, SY + 59) +
            T(SX + 98, SY + 52, 'Lockbox Escape', 'SMontXB', 32, INK, 'start') + T(SX + 98, SY + 92, 'Rooms (example)', 'SMontSemi', 30, GREY, 'start') +
            f'<path d="M{SX},{SY+118} H{SX+SW}" stroke="#DDD6EA" stroke-width="3"/>')

def site_hero(y):
    return (f'<rect x="{SX+20}" y="{y}" width="{SW-40}" height="200" rx="12" fill="#2D2350"/>'
            + T(SX + SW / 2, y + 62, 'Can you get out', 'SMontBlack', 36, WHITE) + T(SX + SW / 2, y + 106, 'in 60 minutes?', 'SMontBlack', 36, GOLD)
            + f'<rect x="{SX+90}" y="{y+128}" width="{SW-180}" height="52" rx="26" fill="{BLUE}"/>' + T(SX + SW / 2, y + 164, 'Book a room', 'SMontXB', 30, WHITE))

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    k1 = pop(lt, 0.05, 0.4)
    pol = polaroid(66, 360, 500, 560, photo_clock, 'Dec 22, 11:04 PM', lt, t, 'p1')
    g.append(popg(rot(pol + pin(316, 383), 316, 640, -3), 316, 640, k1))
    # ticket stub
    k2 = pop(lt, 0.25, 0.35)
    tx, ty, tw_, th = 612, 392, 400, 216
    stub = (shadow(tx, ty, tw_, th, 8) +
            f'<path d="M{tx},{ty} H{tx+tw_} V{ty+th/2-22} A22,22 0 0 0 {tx+tw_},{ty+th/2+22} V{ty+th} H{tx} V{ty+th/2+22} A22,22 0 0 0 {tx},{ty+th/2-22} Z" fill="{GOLD}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M{tx+300},{ty+16} V{ty+th-16}" stroke="{INK}" stroke-width="3" stroke-dasharray="8 8"/>'
            + T(tx + 160, ty + 74, 'ADMIT ONE', 'SMontBlack', 40, INK) + T(tx + 160, ty + 128, 'escape room', 'SType', 32, INK)
            + T(tx + 160, ty + 178, 'for Sam?', 'SCav', 44, REDD)
            + f'<g transform="rotate(-90,{tx+350},{ty+th/2})">' + T(tx + 350, ty + th / 2 + 12, 'No. 1122', 'SType', 30, INK) + '</g>')
    g.append(popg(rot(stub, tx + tw_ / 2, ty + th / 2, 4), tx + tw_ / 2, ty + th / 2, k2))
    # gift tag
    k3 = pop(lt, 0.45, 0.35)
    gx, gy, gw, gh = 640, 680, 360, 220
    tag = f'M{gx+50},{gy} H{gx+gw} V{gy+gh} H{gx+50} L{gx},{gy+gh-60} V{gy+60} Z'
    tg = (f'<path d="{tag}" transform="translate(8,10)" fill="#000000" opacity="0.22"/><path d="{tag}" fill="{CREAM}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
          f'<circle cx="{gx+48}" cy="{gy+gh/2}" r="14" fill="{KRAFT}" stroke="{INK}" stroke-width="3"/>'
          + T(gx + 214, gy + 92, 'To: Sam', 'SCav', 52, PEN) + T(gx + 214, gy + 166, 'From: ???', 'SCav', 52, PEN))
    g.append(popg(rot(tg, gx + gw / 2, gy + gh / 2, -4), gx + gw / 2, gy + gh / 2, k3))
    # headline card
    k4 = pop(lt, 0.15, 0.45)
    cx0, cy0, cw, chh = 56, 964, 968, 470
    hc = [card(cx0, cy0, cw, chh, CREAM, 14), stitch(cx0, cy0, cw, chh, KRAFTD, 8, 16), pin(cx0 + 60, cy0 + 50), pin(cx0 + cw - 60, cy0 + 50, BLUE)]
    hc.append(T(540, cy0 + 150, "IT'S 11 PM.", 'SMark', 104, REDD))
    s = min(fit('Can someone still', 'SMontBlack', 70, 860), fit('buy a gift from you?', 'SMontBlack', 70, 860))
    hc.append(T(540, cy0 + 262, 'Can someone still', 'SMontBlack', s, INK))
    hc.append(T(540, cy0 + 348, 'buy a gift from you?', 'SMontBlack', s, BLUED))
    hc.append(T(540, cy0 + 420, 'a last-minute gift card story', 'SType', 34, GREY))
    g.append(popg(''.join(hc), 540, cy0 + chh / 2, k4))
    return ''.join(g)

def scene2(lt, t):
    g = []
    k1 = pop(lt, 0.15, 0.4)
    pol = polaroid(60, 556, 600, 876, photo_living, 'Jordan, still shopping', lt, t, 'p2', 46)
    g.append(popg(rot(pol + pin(360, 579), 360, 990, -2), 360, 990, k1))
    # gift list sticky
    k2 = pop(lt, 0.35, 0.35)
    sx, sy, sw_, sh_ = 704, 572, 320, 420
    st = [sticky(sx, sy, sw_, sh_, YELN), pin(sx + sw_ / 2, sy + 28, GREEN),
          T(sx + sw_ / 2, sy + 98, 'GIFT LIST', 'SMontBlack', 38, PEN)]
    rows = [('Mom', True, 0.7), ('Dad', True, 1.0), ('Sam', False, 0)]
    for n, (nm, done, at) in enumerate(rows):
        yy = sy + 182 + n * 78
        st.append(T(sx + 46, yy, nm, 'SCav', 56, PEN, 'start'))
        if done:
            st.append(check_mark(sx + 210, yy - 16, (lt - at) / 0.25, GREEN, 1.3))
        else:
            q = pop(lt, 1.4, 0.3)
            st.append(f'<g opacity="{q:.3f}">' + T(sx + 206, yy, '???', 'SCav', 56, REDD) + '</g>')
            st.append(oval_draw(sx + 106, yy - 18, 74, 38, (lt - 1.7) / 0.5, REDD, 5))
    g.append(popg(rot(''.join(st), sx + sw_ / 2, sy + sh_ / 2, 3), sx + sw_ / 2, sy + sh_ / 2, k2))
    # note about Sam
    k3 = pop(lt, 2.0, 0.35)
    nx, ny, nw, nh = 708, 1040, 316, 230
    nt = (card(nx, ny, nw, nh, PINK, 8) + pin(nx + nw / 2, ny + 30, PURPLE)
          + T(nx + nw / 2, ny + 112, 'Sam loves', 'SCav', 52, PEN) + T(nx + nw / 2, ny + 168, 'escape rooms!', 'SCav', 52, PEN)
          + icon('key', nx + nw / 2, ny + 204, 0.9, REDD))
    g.append(popg(rot(nt, nx + nw / 2, ny + nh / 2, -3), nx + nw / 2, ny + nh / 2, k3))
    # calendar page
    k4 = pop(lt, 0.6, 0.35)
    cx0, cy0 = 760, 1310
    cal = (card(cx0, cy0, 210, 128, '#FFFFFF', 8) + f'<rect x="{cx0}" y="{cy0}" width="210" height="44" rx="8" fill="{RED}" stroke="{INK}" stroke-width="4"/>'
           + T(cx0 + 105, cy0 + 34, 'DEC', 'SMontBlack', 32, WHITE) + T(cx0 + 105, cy0 + 114, '22', 'SMontBlack', 62, INK))
    g.append(popg(cal, cx0 + 105, cy0 + 64, k4))
    return ''.join(g)

def scene3(lt, t):
    g = []
    closed = lt > 2.45
    scr = [site_header(), site_hero(SY + 146)]
    by = SY + 390
    scr.append(icon('gift', SX + SW / 2, by + 50, 1.0, PURPLE))
    scr.append(T(SX + SW / 2, by + 108, 'Gift cards:', 'SMontBlack', 34, INK))
    scr.append(T(SX + SW / 2, by + 150, 'front desk only', 'SMontBold', 32, INK))
    scr.append(oval_draw(SX + SW / 2, by + 98, 176, 100, (lt - 0.9) / 0.6, REDD, 6))
    scr.append(T(SX + SW / 2, by + 280, 'Open 10 AM to 10 PM', 'SMontSemi', 30, GREY))
    if closed:
        kc = pop(lt, 2.45, 0.3)
        scr.append(f'<rect x="{SX}" y="{SY}" width="{SW}" height="{SH}" fill="#2A2D38" opacity="{0.97*kc:.3f}"/>')
        scr.append(popg(f'<circle cx="{SX+SW/2}" cy="{SY+SH/2-40}" r="70" fill="{REDD}"/>' + icon('x', SX + SW / 2, SY + SH / 2 - 40, 2.2, WHITE)
                        + T(SX + SW / 2, SY + SH / 2 + 90, 'Tab closed', 'SMontBlack', 44, WHITE), SX + SW / 2, SY + SH / 2, kc))
    k1 = pop(lt, 0.15, 0.4)
    g.append(popg(phone_frame(''.join(scr)), PX + PW / 2, PY + PH / 2, k1))
    # swinging closed sign
    k2 = pop(lt, 0.5, 0.35)
    cx0, cy0, cw, chh = 590, 578, 430, 270
    sw = 2.2 * math.sin(t * 2.2)
    sign = (card(cx0, cy0, cw, chh, RED, 16) + stitch(cx0, cy0, cw, chh, '#FFFFFF', 10, 14) + pin(cx0 + cw / 2, cy0 + 40, GOLD)
            + T(cx0 + cw / 2, cy0 + 120, 'FRONT DESK', 'SMontBlack', 44, WHITE) + T(cx0 + cw / 2, cy0 + 172, 'CLOSED', 'SMontBlack', 44, WHITE)
            + T(cx0 + cw / 2, cy0 + 226, 'opens at 10 AM', 'SMontBold', 32, '#FFE3DE'))
    g.append(popg(rot(sign, cx0 + cw / 2, cy0 + 40, sw), cx0 + cw / 2, cy0 + chh / 2, k2))
    # Jordan polaroid
    k3 = pop(lt, 1.3, 0.35)
    mood = 'annoyed' if lt < 2.4 else 'worried'
    pol = polaroid(612, 906, 400, 500, photo_jordan_small(mood), "Guess it's a candle...", lt, t, 'p3', 40, 96)
    g.append(popg(rot(pol + pin(812, 929, BLUE), 812, 1156, 3), 812, 1156, k3))
    return ''.join(g)

def scene4(lt, t):
    g = []
    scr = [site_header()]
    # gift cards button right under the header, pulsing
    by = SY + 150
    tap = 1.9
    pulse = 1 + 0.03 * math.sin(t * 6) * (lt > 0.8)
    if tap < lt < tap + 0.18: pulse = 0.95
    btn = (f'<rect x="{SX+40}" y="{by}" width="{SW-80}" height="104" rx="52" fill="{GOLD}" stroke="{INK}" stroke-width="4"/>'
           + T(SX + 76, by + 66, 'Gift cards', 'SMontBlack', 40, INK, 'start'))
    if lt > tap:
        q = clamp((lt - tap) / 0.4)
        btn += f'<circle cx="{SX+330}" cy="{by+44}" r="{8+20*q:.1f}" fill="#FFFFFF" opacity="{0.6*(1-q):.3f}"/>'
    kb = pop(lt, 0.4, 0.35)
    scr.append(popg(f'<g transform="translate({SX+SW/2},{by+52}) scale({pulse:.3f}) translate({-SX-SW/2},{-by-52})">{btn}</g>', SX + SW / 2, by + 52, kb))
    scr.append(T(SX + SW / 2, by + 150, 'Sent by email, 24/7', 'SMontSemi', 30, GREY))
    scr.append(site_hero(SY + 340))
    scr.append(f'<rect x="{SX+40}" y="{SY+580}" width="{SW-80}" height="128" rx="12" fill="#F4F0FA"/>'
               + T(SX + SW / 2, SY + 632, 'Rooms for 2 to 6', 'SMontBold', 32, INK) + T(SX + SW / 2, SY + 676, 'players', 'SMontBold', 32, INK))
    k1 = pop(lt, 0.15, 0.4)
    ph = phone_frame(''.join(scr))
    kh = pop(lt, 1.3, 0.3)
    if kh > 0:
        press = 0.9 if tap < lt < tap + 0.18 else 1.0
        hx, hy = SX + 330, by + 22
        ph += f'<g opacity="{kh:.3f}" transform="translate({hx},{hy}) scale({press}) translate({-hx},{-hy})">{icon("hand", hx, hy, 0.85)}</g>'
    g.append(popg(ph, PX + PW / 2, PY + PH / 2, k1))
    # profile / bio card
    k2 = pop(lt, 0.7, 0.35)
    bx, by2, bw, bh = 578, 578, 446, 420
    bio = [card(bx, by2, bw, bh, '#FFFFFF', 18), padlock_logo(bx + 74, by2 + 82, 1.4),
           T(bx + 134, by2 + 76, 'lockboxescape', 'SMontXB', 32, INK, 'start'), T(bx + 134, by2 + 114, '(example)', 'SMontSemi', 30, GREY, 'start'),
           T(bx + 34, by2 + 196, 'Puzzle rooms for 2 to 6', 'SMontSemi', 30, INK, 'start'),
           T(bx + 34, by2 + 238, 'players. Link below!', 'SMontSemi', 30, INK, 'start')]
    gl = 0.5 + 0.5 * math.sin(t * 5)
    lk = pop(lt, 1.1, 0.3)
    pill = (f'<rect x="{bx+34}" y="{by2+284}" width="{bw-68}" height="96" rx="48" fill="{SKY}" stroke="{BLUED}" stroke-width="{3+3*gl*lk:.1f}"/>'
            + icon('link', bx + 94, by2 + 332, 1.0, BLUED) + T(bx + 132, by2 + 344, 'Gift cards', 'SMontBlack', 36, BLUED, 'start'))
    bio.append(pill)
    g.append(popg(''.join(bio), bx + bw / 2, by2 + bh / 2, k2))
    # sticky: works at 11 PM
    k3 = pop(lt, 1.7, 0.35)
    sx, sy, sw_, sh_ = 616, 1056, 380, 300
    st = (sticky(sx, sy, sw_, sh_, MINT) + pin(sx + sw_ / 2, sy + 30, RED)
          + T(sx + sw_ / 2, sy + 122, 'Works at 11 PM.', 'SCav', 54, PEN) + T(sx + sw_ / 2, sy + 186, 'No front desk', 'SCav', 54, PEN)
          + T(sx + sw_ / 2, sy + 248, 'needed.', 'SCav', 54, PEN))
    g.append(popg(rot(st, sx + sw_ / 2, sy + sh_ / 2, -3), sx + sw_ / 2, sy + sh_ / 2, k3))
    return ''.join(g)

NOTE = ['Merry Christmas!', "Bet you can't", 'get out. -J']
def scene5(lt, t):
    g = []
    scr = [f'<rect x="{SX}" y="{SY}" width="{SW}" height="96" fill="#F4F0FA"/>' + padlock_logo(SX + 50, SY + 48, 0.85)
           + T(SX + 92, SY + 60, 'Gift card', 'SMontBlack', 36, INK, 'start') + f'<path d="M{SX},{SY+96} H{SX+SW}" stroke="#DDD6EA" stroke-width="3"/>']
    scr.append(T(SX + 34, SY + 150, 'Amount', 'SMontBold', 30, GREY, 'start'))
    pick = lt > 0.55
    for n, amt in enumerate(('$25', '$50', '$100')):
        cx = SX + 34 + n * 124
        sel = pick and amt == '$50'
        scr.append(f'<rect x="{cx}" y="{SY+172}" width="108" height="72" rx="14" fill="{BLUE if sel else "#FFFFFF"}" stroke="{BLUED if sel else "#C9C4D6"}" stroke-width="3"/>'
                   + T(cx + 54, SY + 220, amt, 'SMontBlack', 32, WHITE if sel else INK))
    scr.append(T(SX + 34, SY + 300, 'To', 'SMontBold', 30, GREY, 'start'))
    scr.append(f'<rect x="{SX+34}" y="{SY+318}" width="{SW-68}" height="64" rx="10" fill="#FFFFFF" stroke="#C9C4D6" stroke-width="3"/>'
               + T(SX + 54, SY + 362, 'Sam', 'SMontBold', 32, INK, 'start'))
    scr.append(T(SX + 34, SY + 432, 'Note', 'SMontBold', 30, GREY, 'start'))
    scr.append(f'<rect x="{SX+34}" y="{SY+450}" width="{SW-68}" height="160" rx="10" fill="#FFFFFF" stroke="{BLUE if 0.7 < lt < 1.9 else "#C9C4D6"}" stroke-width="3"/>')
    full = ' / '.join(NOTE)
    nchar = int(clamp((lt - 0.8) / 1.0) * len(full))
    typed = full[:nchar]
    lines = typed.split(' / ')
    for n, ln in enumerate(lines):
        scr.append(T(SX + 54, SY + 494 + n * 40, ln, 'SMontSemi', 30, INK, 'start'))
    if 0.7 < lt < 1.9 and int(t * 4) % 2 == 0:
        cx = SX + 54 + tw(lines[-1], 'SMontSemi', 30) + 3
        scr.append(f'<rect x="{cx:.1f}" y="{SY+470+(len(lines)-1)*40}" width="3" height="32" fill="{BLUE}"/>')
    tap = 2.05
    pressed = tap < lt < tap + 0.18
    paid = lt > tap + 0.3
    bcol = GREEN if paid else GOLD
    btn = (f'<rect x="{SX+34}" y="{SY+640}" width="{SW-68}" height="92" rx="46" fill="{bcol}" stroke="{INK}" stroke-width="4"/>'
           + (T(SX + SW / 2 + 22, SY + 700, 'Paid', 'SMontBlack', 38, WHITE) + icon('check', SX + SW / 2 - 60, SY + 686, 1.0, WHITE)
              if paid else T(SX + SW / 2, SY + 700, 'Buy for $50', 'SMontBlack', 38, INK)))
    sc = 0.95 if pressed else 1.0
    scr.append(f'<g transform="translate({SX+SW/2},{SY+686}) scale({sc}) translate({-SX-SW/2},{-SY-686})">{btn}</g>')
    k1 = pop(lt, 0.15, 0.4)
    ph = phone_frame(''.join(scr))
    if 1.6 < lt < 2.6:
        kh = pop(lt, 1.6, 0.25) * (1 - clamp((lt - 2.35) / 0.25))
        hx, hy = SX + SW / 2 + 120, SY + 694
        ph += f'<g opacity="{kh:.3f}" transform="translate({hx},{hy}) scale({0.9 if pressed else 1}) translate({-hx},{-hy})">{icon("hand", hx, hy, 0.85)}</g>'
    if 0.25 < lt < 0.8:
        kh = pop(lt, 0.25, 0.2) * (1 - clamp((lt - 0.65) / 0.15))
        hx, hy = SX + 34 + 124 + 70, SY + 216
        ph += f'<g opacity="{kh:.3f}">{icon("hand", hx, hy, 0.85)}</g>'
    g.append(popg(ph, PX + PW / 2, PY + PH / 2, k1))
    # handwritten gift tag on the right
    k2 = pop(lt, 0.3, 0.35)
    gx, gy, gw, gh = 588, 584, 430, 350
    tag = f'M{gx},{gy+60} L{gx+60},{gy} H{gx+gw-60} L{gx+gw},{gy+60} V{gy+gh} H{gx} Z'
    tg = [f'<path d="{tag}" transform="translate(8,10)" fill="#000000" opacity="0.22"/><path d="{tag}" fill="{CREAM}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>',
          f'<circle cx="{gx+gw/2}" cy="{gy+46}" r="15" fill="{KRAFT}" stroke="{INK}" stroke-width="3"/>',
          T(gx + gw / 2, gy + 114, 'To: Sam', 'SCav', 48, REDD)]
    for n, ln in enumerate(NOTE):
        kk = clamp((lt - 0.8 - n * 0.34) / 0.34)
        if kk <= 0: continue
        cid = f'nl{n}'
        lw = tw(ln, 'SCav', 48)
        x0 = gx + gw / 2 - lw / 2
        tg.append(f'<clipPath id="{cid}"><rect x="{x0-4:.1f}" y="{gy+134+n*60}" width="{(lw+8)*kk:.1f}" height="64"/></clipPath>'
                  f'<g clip-path="url(#{cid})">' + T(gx + gw / 2, gy + 180 + n * 60, ln, 'SCav', 48, PEN) + '</g>')
    g.append(popg(rot(''.join(tg), gx + gw / 2, gy + gh / 2, 3), gx + gw / 2, gy + gh / 2, k2))
    # happy Jordan polaroid
    k3 = pop(lt, 2.4, 0.35)
    pol = polaroid(612, 972, 400, 466, photo_jordan_small('happy', 0.46, 56), 'Gift: sorted.', lt, t, 'p5', 40, 92)
    g.append(popg(rot(pol + pin(812, 995, GREEN), 812, 1205, -3), 812, 1205, k3))
    # before the polaroid lands, a $50 chip sits there
    if lt < 2.3:
        kc = pop(lt, 0.6, 0.3) * (1 - clamp((lt - 2.05) / 0.25))
        g.append(popg(card(700, 1110, 224, 160, GOLD, 16) + T(812, 1212, '$50', 'SMontBlack', 64, INK), 812, 1190, kc))
    return ''.join(g)

def scene6(lt, t):
    g = []
    # email card
    k1 = pop(lt, 0.1, 0.35)
    ex, ey, ew, eh = 56, 566, 470, 340
    em = [card(ex, ey, ew, eh, '#FFFFFF', 18), f'<rect x="{ex+22}" y="{ey+22}" width="{ew-44}" height="64" rx="12" fill="{SKY}"/>',
          icon('mail', ex + 64, ey + 54, 0.9, BLUED), T(ex + 104, ey + 66, 'Inbox', 'SMontBlack', 32, BLUED, 'start'),
          T(ex + ew - 40, ey + 66, '11:07 PM', 'SMontBold', 30, BLUED, 'end'),
          TF(ex + 34, ey + 142, 'Your Lockbox gift card', 'SMontXB', 32, INK, ew - 68, 'start'),
          T(ex + 34, ey + 188, 'To Sam, from Jordan', 'SMontSemi', 30, GREY, 'start')]
    kp = pop(lt, 0.6, 0.3)
    em.append(popg(f'<rect x="{ex+34}" y="{ey+222}" width="{ew-68}" height="84" rx="42" fill="{GOLD}" stroke="{INK}" stroke-width="3"/>'
                   + icon('print', ex + 92, ey + 264, 0.9, INK) + T(ex + 128, ey + 276, 'Print your copy', 'SMontBlack', 32, INK, 'start'), ex + ew / 2, ey + 264, kp))
    g.append(popg(''.join(em), ex + ew / 2, ey + eh / 2, k1))
    # owner's notification
    k2 = pop(lt, 1.0, 0.35)
    nx, ny, nw, nh = 562, 566, 462, 340
    nt = [card(nx, ny, nw, nh, '#FFFFFF', 18), f'<circle cx="{nx+70}" cy="{ny+78}" r="40" fill="{GREEN}"/>', icon('bell', nx + 70, ny + 76, 1.0, WHITE),
          T(nx + 128, ny + 72, 'New sale', 'SMontBlack', 36, INK, 'start'), T(nx + 128, ny + 112, '11:07 PM', 'SMontBold', 30, GREY, 'start'),
          T(nx + 40, ny + 186, '$50 gift card', 'SMontXB', 36, GREEN, 'start'),
          T(nx + 40, ny + 238, 'Lockbox Escape Rooms', 'SMontSemi', 30, GREY, 'start'),
          T(nx + 40, ny + 280, '(example)', 'SMontSemi', 30, GREY, 'start')]
    sh = 3 * math.sin(t * 24) * (1 - clamp((lt - 1.0) / 0.6)) if lt > 1.0 else 0
    g.append(popg(f'<g transform="translate({sh:.2f},0)">{"".join(nt)}</g>', nx + nw / 2, ny + nh / 2, k2))
    # the printable gift card
    k3 = pop(lt, 0.4, 0.45)
    gx, gy, gw, gh = 84, 958, 912, 380
    gc = [card(gx, gy, gw, gh, '#2D2350', 26), stitch(gx, gy, gw, gh, GOLD, 18, 16)]
    gc.append(padlock_logo(gx + 96, gy + 96, 1.5, PURPLE))
    gc.append(T(gx + 166, gy + 88, 'LOCKBOX ESCAPE ROOMS', 'SMontBlack', 34, WHITE, 'start'))
    gc.append(T(gx + 166, gy + 130, 'gift card (example)', 'SMontSemi', 30, '#CFC6EA', 'start'))
    gc.append(T(gx + 64, gy + 250, '$50', 'SMontBlack', 110, GOLD, 'start'))
    gc.append(T(gx + 420, gy + 220, 'To: Sam', 'SCav', 50, WHITE, 'start'))
    gc.append(T(gx + 420, gy + 280, 'From: Jordan', 'SCav', 50, WHITE, 'start'))
    gc.append(f'<rect x="{gx+64}" y="{gy+290}" width="300" height="56" rx="10" fill="#FFFFFF"/>' + T(gx + 214, gy + 328, 'CODE LBX-4821', 'SType', 30, INK))
    sp = []
    for n, (ox, oy) in enumerate(((gx + gw - 70, gy + 64), (gx + gw - 140, gy + 150), (gx + gw - 60, gy + 220))):
        sk = 0.5 + 0.5 * math.sin(t * 5 + n * 2)
        sp.append(f'<g opacity="{0.35+0.65*sk:.3f}">' + icon('star', ox, oy, 0.6 + 0.3 * sk, GOLD) + '</g>')
    gc.append(''.join(sp))
    g.append(popg(''.join(gc), gx + gw / 2, gy + gh / 2, k3))
    # handwritten note on the page
    k4 = pop(lt, 1.8, 0.4)
    g.append(fadein(T(540, 1408, 'Sold at 11:07 PM. The desk was closed.', 'SCav', fit('Sold at 11:07 PM. The desk was closed.', 'SCav', 54, 940), PEN), k4, 0, 12))
    return ''.join(g)

LOGO = None
CHECKS = ['A Gift cards button', 'Pick an amount', 'Add a note', 'Emailed right away', 'Printable copy']
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    lw = 520; lh = lw * 287 / 900
    k = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{k:.3f}"><image x="{540-lw/2}" y="352" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    k2 = pop(lt, 0.25, 0.4)
    s1 = min(fit('Want gift cards on', 'SMontBlack', 64, 940), fit('your site before', 'SMontBlack', 64, 940), fit('the holiday rush?', 'SMontBlack', 64, 940))
    g.append(fadein(T(540, 594, 'Want gift cards on', 'SMontBlack', s1, WHITE) + T(540, 670, 'your site before', 'SMontBlack', s1, WHITE) +
                    T(540, 746, 'the holiday rush?', 'SMontBlack', s1, GOLD), k2, 0, 16))
    k3 = pop(lt, 0.55, 0.45)
    cx0, cy0, cw, chh = 150, 794, 780, 412
    cd = [card(cx0, cy0, cw, chh, CREAM, 16), stitch(cx0, cy0, cw, chh, KRAFTD, 10, 14), pin(cx0 + 50, cy0 + 44), pin(cx0 + cw - 50, cy0 + 44, GOLD),
          T(540, cy0 + 70, 'YOUR GIFT CARD SETUP', 'SMontBlack', 32, BLUED)]
    for n, lab in enumerate(CHECKS):
        yy = cy0 + 128 + n * 54
        kc = pop(lt, 0.8 + n * 0.13, 0.3)
        cd.append(f'<rect x="{cx0+80}" y="{yy-22}" width="44" height="44" rx="8" fill="#FFFFFF" stroke="{INK}" stroke-width="3"/>')
        cd.append(check_mark(cx0 + 102, yy, kc, GREEN, 1.0))
        cd.append(T(cx0 + 150, yy + 12, lab, 'SMontBold', 34, INK, 'start'))
    g.append(popg(''.join(cd), 540, cy0 + chh / 2, k3))
    k4 = pop(lt, 1.0, 0.4)
    pulse = 1 + 0.035 * math.sin(t * 5) * (lt > 1.4)
    btn = (f'<rect x="270" y="1242" width="540" height="110" rx="55" fill="{GOLD}" stroke="{INK}" stroke-width="5"/>' +
           T(540, 1314, 'Send me a DM', 'SMontBlack', 48, INK))
    g.append(popg(f'<g transform="translate(540,1297) scale({pulse:.3f}) translate(-540,-1297)">{btn}</g>', 540, 1297, k4))
    k5 = pop(lt, 1.2, 0.4)
    g.append(f'<g opacity="{k5:.3f}">' + T(540, 1414, 'thirdhandai.com', 'SMontBold', 40, WHITE) + '</g>')
    # snowflakes drifting in the open space beside the headline
    for n, (x, y) in enumerate([(84, 470), (996, 470), (70, 1300), (1010, 1300)]):
        a = t * 40 + n * 30; o = 0.55 + 0.45 * math.sin(t * 3 + n)
        g.append(f'<g opacity="{o:.3f}" transform="rotate({a:.1f},{x},{y})">{icon("snow", x, y, 0.9, WHITE)}</g>')
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def scene_all(i, lt, t):
    out = SCENE_FN[i](lt, t)
    if CAPTIONS[i]: out += caption(*CAPTIONS[i], lt)
    return out

def page(i, lt, t):
    return stage_bg(i) + scene_all(i, lt, t)

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    lt = t - s
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             f'<clipPath id="stage"><rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}"/></clipPath>']
    slt = lt if i == 0 else lt - DELAY
    if i > 0 and lt < FLIP:
        p = i - 1
        k = inout(lt / FLIP)
        parts.append(f'<g clip-path="url(#stage)">{page(i, slt, t)}')
        # shadow cast by the turning page
        parts.append(f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="#000000" opacity="{0.35*(1-k):.3f}"/>')
        sx = max(0.001, math.cos(k * math.pi / 2))
        old = page(p, SCENES[p][1] - SCENES[p][0], t)
        parts.append(f'<g transform="scale({sx:.4f},1)">{old}<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="#000000" opacity="{0.4*k:.3f}"/></g>')
        parts.append(f'<rect x="{W*sx-4:.1f}" y="{STAGE_TOP}" width="8" height="{BAND_TOP-STAGE_TOP}" fill="#FFFFFF" opacity="{0.5*(1-k):.3f}"/></g>')
    else:
        parts.append(f'<g clip-path="url(#stage)">{page(i, slt, t)}</g>')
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
