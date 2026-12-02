#!/usr/bin/env python3
"""Third Hand AI reel: "Extra! Extra! Local man drives 20 minutes to closed shop" (old-timey newspaper).
Story: holiday hours never got updated online, so a customer drives to a locked door; the fix is matching
hours, phone and address everywhere, checked before every holiday, plus a quick way to text first.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (NMont*, NPlay*, NFrak, NOld*, NOsw*)."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people import figure

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

PAPER = '#EFE6D2'; PAPER2 = '#E3D7BC'; CARD = '#FBF7EC'; INK = '#24211C'; INK2 = '#4A443B'
SEPIA = '#7A6650'; RED = '#C8322B'; BLUE = '#2A73D9'; BLUED = '#1450A8'; GREEN = '#1A845C'
YEL = '#FFC72C'; GREY = '#5F5C58'; DESK = '#3B342C'

SCENES = [(0.0, 3.2), (3.2, 6.6), (6.6, 10.0), (10.0, 13.4), (13.4, 16.8), (16.8, 20.2), (20.2, 23.6)]
DUR = SCENES[-1][1]
FADE = 0.35
MID_T, MID_B = 300, 1450           # middle (page) region
PX0, PY0, PX1, PY1 = 60, 548, 1020, 1200   # illustration panel on story pages
SPIN = {0, 5}                      # scenes that spin in like a fresh edition

TIMES = ['LATE EDITION', '4:05 PM', '4:12 PM', '4:32 PM', '4:40 PM', 'NEXT HOLIDAY', 'TODAY']
SHOUTS = ['Extra! Extra!', 'Read all about it!', 'Man hits the road!', 'Shop closed!', "Hours don't match!", 'Doors open!', 'Send a DM!']
KICKERS = [None, ('LOCAL NEWS', 'PAGE 2'), ('ON THE ROAD', 'PAGE 3'), ('AT THE SCENE', 'PAGE 4'),
           ('INVESTIGATION', 'PAGE 5'), ('SPECIAL EDITION', 'NOW IN COLOR'), None]
HEADS = [None, 'HOLIDAY MONDAY:|HE CHECKS THE HOURS', '20-MINUTE DRIVE FOR ONE COFFEE', 'DOOR LOCKED. SIGN SAYS CLOSED.',
         "THE HOURS DON'T MATCH ANYWHERE", 'CUSTOMERS ARRIVE TO OPEN DOORS', None]
CAPTIONS = [None,
            ('He looked it up. Site and Google *both said open.*', 'search'),
            ('So he drove 20 minutes *across town.*', 'car'),
            ('*Closed for the holiday.* Nobody updated the hours online.', 'lock'),
            ('Social said closed. *Site and Google never got the memo.*', 'cross'),
            ('Same hours *everywhere,* checked before every holiday.', 'check'),
            None]

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def back(x):
    x = clamp(x); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def fit(text, font, size, maxw, floor=30):
    while tw(text, font, size) > maxw and size > floor: size -= 1
    assert tw(text, font, size) <= maxw, (text, size, tw(text, font, size), maxw)
    return size

def popg(inner, cx, cy, k):
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k*2):.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

DEFS = ('<defs>'
        '<filter id="sep" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" '
        'values="0.36 0.62 0.16 0 0.02  0.31 0.56 0.14 0 0.01  0.24 0.44 0.11 0 0  0 0 0 1 0"/></filter>'
        f'<pattern id="ht" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="7" cy="7" r="2.4" fill="{INK}" opacity="0.13"/></pattern>'
        f'<pattern id="ht2" width="10" height="10" patternUnits="userSpaceOnUse"><circle cx="5" cy="5" r="1.8" fill="{INK}" opacity="0.18"/></pattern>'
        '<linearGradient id="tfade" x1="0" x2="1" y1="0" y2="0">'
        '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="0.08" stop-color="#fff" stop-opacity="1"/>'
        '<stop offset="0.92" stop-color="#fff" stop-opacity="1"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        '<mask id="tmask" maskUnits="userSpaceOnUse" x="0" y="256" width="1080" height="40"><rect x="24" y="256" width="1032" height="40" fill="url(#tfade)"/></mask>'
        '<clipPath id="tclip"><rect x="0" y="256" width="1080" height="40"/></clipPath>'
        '</defs>')

# ---------------- paper texture (fixed) ----------------
_rnd = random.Random(7)
SPECKS = ''.join(f'<circle cx="{_rnd.uniform(0, W):.0f}" cy="{_rnd.uniform(0, H):.0f}" r="{_rnd.uniform(0.8, 2.2):.1f}" fill="{INK}" opacity="{_rnd.uniform(0.04, 0.1):.2f}"/>' for _ in range(260))

# ---------------- icons (about 48x48, centred) ----------------
def icon(kind, x, y, s=1.0, c=CARD, rot=0):
    g = f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot}) scale({s:.3f})">'
    sw = 5
    if kind == 'search':
        g += (f'<circle cx="-5" cy="-5" r="14" fill="none" stroke="{c}" stroke-width="{sw}"/>'
              f'<path d="M5,5 L18,18" stroke="{c}" stroke-width="7" stroke-linecap="round"/>')
    elif kind == 'globe':
        g += (f'<circle r="19" fill="none" stroke="{c}" stroke-width="4"/><ellipse rx="8" ry="19" fill="none" stroke="{c}" stroke-width="4"/>'
              f'<path d="M-19,0 H19" stroke="{c}" stroke-width="4"/>')
    elif kind == 'chat':
        g += (f'<path d="M-20,-15 H20 Q24,-15 24,-11 V9 Q24,13 20,13 H-4 L-14,22 V13 H-20 Q-24,13 -24,9 V-11 Q-24,-15 -20,-15 Z" fill="{c}"/>')
    elif kind == 'car':
        g += (f'<path d="M-22,6 V-2 L-14,-14 H12 L20,-2 V6 Z" fill="{c}"/>'
              f'<circle cx="-12" cy="9" r="6" fill="{c}"/><circle cx="12" cy="9" r="6" fill="{c}"/>')
    elif kind == 'lock':
        g += (f'<path d="M-11,-4 V-12 A11,11 0 0 1 11,-12 V-4" fill="none" stroke="{c}" stroke-width="{sw}"/>'
              f'<rect x="-18" y="-6" width="36" height="28" rx="5" fill="{c}"/>')
    elif kind == 'cross':
        g += f'<path d="M-14,-14 L14,14 M14,-14 L-14,14" stroke="{c}" stroke-width="7" stroke-linecap="round"/>'
    elif kind == 'check':
        g += f'<path d="M-15,0 l10,11 l20,-22" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'heart':
        g += f'<path d="M0,16 C-26,-2 -16,-22 0,-10 C16,-22 26,-2 0,16 Z" fill="{c}"/>'
    elif kind == 'house':
        g += f'<path d="M-20,-2 L0,-20 L20,-2 V18 H-20 Z" fill="{c}"/><rect x="-5" y="4" width="10" height="14" fill="{INK}"/>'
    elif kind == 'cupicon':
        g += (f'<path d="M-15,-14 H15 L11,18 H-11 Z" fill="{c}"/><rect x="-18" y="-20" width="36" height="7" rx="3" fill="{c}"/>')
    return g + '</g>'

def starburst(cx, cy, ro, ri, n, fill, rot=0):
    pts = []
    for k in range(2 * n):
        a = math.pi * k / n + math.radians(rot)
        r = ro if k % 2 == 0 else ri
        pts.append(f'{cx + r*math.cos(a):.1f},{cy + r*math.sin(a):.1f}')
    return f'<polygon points="{" ".join(pts)}" fill="{fill}"/>'

# ---------------- top: masthead ----------------
TICKER = ('LATEST: CHECK YOUR HOURS BEFORE EVERY HOLIDAY  ✦  SAME HOURS, PHONE AND ADDRESS ON YOUR SITE, GOOGLE AND SOCIALS  ✦  '
          'CUSTOMERS DRIVE TO WHAT THEY READ ONLINE  ✦  ')

def top_band(t, i):
    g = [f'<rect x="0" y="0" width="{W}" height="{MID_T}" fill="{PAPER}"/>',
         f'<path d="M40,22 H1040" stroke="{INK}" stroke-width="2"/>']
    # left ear: weather with a turning sun
    g.append(f'<rect x="40" y="36" width="190" height="158" rx="6" fill="{CARD}" stroke="{INK}" stroke-width="3"/>')
    g.append(T(135, 76, 'WEATHER', 'NOsw', 30, INK, extra='letter-spacing="2"'))
    rot = (t * 40) % 360
    rays = ''.join(f'<path d="M0,-28 L0,-40" stroke="{INK}" stroke-width="5" stroke-linecap="round" transform="rotate({rot + k*45:.1f})"/>' for k in range(8))
    g.append(f'<g transform="translate(135,134)">{rays}<circle r="19" fill="{YEL}" stroke="{INK}" stroke-width="3"/></g>')
    # right ear: EXTRA starburst
    g.append(f'<rect x="850" y="36" width="190" height="158" rx="6" fill="{CARD}" stroke="{INK}" stroke-width="3"/>')
    sc = 1 + 0.05 * math.sin(t * 5)
    g.append(f'<g transform="translate(945,115) scale({sc:.3f}) translate(-945,-115)">{starburst(945, 115, 62, 50, 14, RED, rot=t*12)}'
             + T(945, 126, 'EXTRA', 'NOsw', fit('EXTRA', 'NOsw', 32, 78), CARD) + '</g>')
    # masthead
    ms = fit('The Daily Customer', 'NFrak', 84, 580)
    g.append(T(540, 130, 'The Daily Customer', 'NFrak', ms, INK))
    g.append(T(540, 180, 'All the news your customers need', 'NOldIt', fit('All the news your customers need', 'NOldIt', 30, 560), INK2))
    g.append(f'<path d="M40,206 H1040" stroke="{INK}" stroke-width="5"/><path d="M40,213 H1040" stroke="{INK}" stroke-width="1.5"/>')
    g.append(T(40, 244, 'VOL. XII, NO. 7', 'NOld', 30, INK, 'start'))
    g.append(T(540, 244, 'HOLIDAY MONDAY', 'NOldBold', 30, INK))
    g.append(T(1040, 244, TIMES[i], 'NOswSemi', 30, RED if i == 0 else INK, 'end'))
    # ticker bar with faded ends
    g.append(f'<rect x="0" y="256" width="{W}" height="40" fill="{INK}"/>')
    tl = tw(TICKER, 'NOswSemi', 30)
    off = -((t * 120) % tl)
    txt = ''.join(T(off + k * tl, 287, TICKER, 'NOswSemi', 30, CARD, 'start') for k in range(3))
    g.append(f'<g clip-path="url(#tclip)"><g mask="url(#tmask)">{txt}</g></g>')
    return ''.join(g)

# ---------------- bottom: the street outside ----------------
BRICKS = []
for r in range(8):
    y = 1462 + r * 22
    BRICKS.append(f'<path d="M0,{y} H{W}" stroke="#B8986F" stroke-width="2"/>')
    for k in range(12):
        x = k * 96 + (48 if r % 2 else 0)
        BRICKS.append(f'<path d="M{x},{y} V{y+22}" stroke="#B8986F" stroke-width="2"/>')
BRICKS = ''.join(BRICKS)
SLABS = ''.join(f'<path d="M{x},1646 V1770" stroke="#C4B89F" stroke-width="3"/>' for x in range(120, W, 150))

NEWSBOY = dict(skin='#C98E66', hair='#3A2418', hairstyle='flatcap', capc='#5B5348', outfit='vest', shirt='#F4F1EA',
               vest='#6B4A33', trousers='#5E6470', shoes='#3B2A20', bag='#8C6A44')

def wheel(x, y, r, t, dirn):
    a = (t * 360 * dirn) % 360
    sp = ''.join(f'<path d="M0,0 L0,{-r+5}" stroke="#9A9284" stroke-width="3" transform="rotate({a + k*60:.1f})"/>' for k in range(6))
    return f'<g transform="translate({x:.1f},{y:.1f})"><circle r="{r}" fill="#1E1B17"/><circle r="{r-6}" fill="#3A352E"/>{sp}<circle r="5" fill="#C8BFAE"/></g>'

def oldcar(x, t):
    y = 1890
    g = (f'<path d="M{x-120},{y-22} V{y-52} Q{x-118},{y-62} {x-100},{y-62} L{x-58},{y-64} L{x-34},{y-104} H{x+44} L{x+66},{y-64} '
         f'L{x+108},{y-60} Q{x+124},{y-56} {x+124},{y-36} V{y-22} Z" fill="#2F5D88" stroke="#1E1B17" stroke-width="4" stroke-linejoin="round"/>'
         f'<path d="M{x-26},{y-96} H{x+2} V{y-66} H{x-46} Z" fill="#CFE3EE"/><path d="M{x+10},{y-96} H{x+38} L{x+56},{y-66} H{x+10} Z" fill="#CFE3EE"/>'
         f'<rect x="{x+112}" y="{y-58}" width="12" height="12" rx="3" fill="{YEL}"/>'
         f'<path d="M{x-120},{y-30} H{x+124}" stroke="#1E1B17" stroke-width="3"/>')
    return g + wheel(x - 70, y - 18, 24, t, 1) + wheel(x + 74, y - 18, 24, t, 1)

def van(x, t):
    y = 1890
    body = (f'<path d="M{x-150},{y-24} V{y-112} Q{x-150},{y-120} {x-142},{y-120} H{x+60} V{y-24} Z" fill="#A9382F" stroke="#1E1B17" stroke-width="4"/>'
            f'<path d="M{x+60},{y-24} V{y-96} H{x+108} L{x+138},{y-62} V{y-24} Z" fill="#A9382F" stroke="#1E1B17" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M{x+70},{y-88} H{x+104} L{x+126},{y-64} H{x+70} Z" fill="#CFE3EE"/>'
            f'<rect x="{x-138}" y="{y-106}" width="186" height="64" rx="6" fill="{CARD}"/>'
            + T(x - 45, y - 82, 'THE DAILY', 'NOsw', fit('THE DAILY', 'NOsw', 26, 160, floor=20), INK)
            + T(x - 45, y - 52, 'CUSTOMER', 'NOsw', fit('CUSTOMER', 'NOsw', 26, 160, floor=20), INK))
    return body + wheel(x - 98, y - 18, 24, t, -1) + wheel(x + 92, y - 18, 24, t, -1)

def bubble(text, lt):
    x0, y0, x1, y1 = 300, 1478, 652, 1590
    k = pop(lt, 0.1, 0.3)
    size = fit(text, 'NPlayBlack', 40, x1 - x0 - 50)
    inner = (f'<path d="M{x0+24},{y0} H{x1-24} Q{x1},{y0} {x1},{y0+24} V{y1-24} Q{x1},{y1} {x1-24},{y1} H{x0+60} L{x0-30},{y1+6} L{x0+24},{y1-28} '
             f'Q{x0},{y1-32} {x0},{y1-56} V{y0+24} Q{x0},{y0} {x0+24},{y0} Z" fill="{CARD}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
             + T((x0 + x1) / 2, (y0 + y1) / 2 + size * 0.34, text, 'NPlayBlack', size, INK))
    return popg(inner, (x0 + x1) / 2, (y0 + y1) / 2, k)

def bottom_band(t, i, lt):
    g = [f'<rect x="0" y="{MID_B}" width="{W}" height="{H-MID_B}" fill="#C9AE8A"/>', BRICKS,
         f'<rect x="0" y="{MID_B}" width="{W}" height="8" fill="{INK}"/>',
         f'<rect x="0" y="1640" width="{W}" height="132" fill="#DCD2BE"/>', SLABS,
         f'<rect x="0" y="1640" width="{W}" height="6" fill="#B5A88E"/>',
         f'<rect x="0" y="1772" width="{W}" height="16" fill="#B3A68D"/>',
         f'<rect x="0" y="1788" width="{W}" height="{H-1788}" fill="#57504A"/>']
    # wall clock
    mins = (t * 60) % 360; hrs = (t * 5) % 360
    g.append(f'<g transform="translate(735,1548)"><circle r="46" fill="{CARD}" stroke="{INK}" stroke-width="5"/>'
             + ''.join(f'<path d="M0,-38 V-31" stroke="{INK}" stroke-width="3" transform="rotate({k*30})"/>' for k in range(12))
             + f'<path d="M0,0 V-30" stroke="{INK}" stroke-width="4" stroke-linecap="round" transform="rotate({mins:.1f})"/>'
             f'<path d="M0,0 V-20" stroke="{RED}" stroke-width="5" stroke-linecap="round" transform="rotate({hrs:.1f})"/><circle r="5" fill="{INK}"/></g>')
    # newsstand kiosk
    g.append(f'<rect x="872" y="1472" width="128" height="40" rx="4" fill="{INK}"/>' + T(936, 1503, 'NEWS', 'NOsw', 30, CARD, extra='letter-spacing="3"'))
    stripes = ''.join(f'<rect x="{830 + k*30}" y="1516" width="30" height="40" fill="{RED if k % 2 == 0 else CARD}"/>' for k in range(7))
    scal = ''.join(f'<circle cx="{845 + k*30}" cy="1556" r="15" fill="{RED if k % 2 == 0 else CARD}"/>' for k in range(7))
    g.append(f'<g>{stripes}{scal}</g><path d="M828,1516 H1042" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="840" y="1580" width="190" height="186" fill="#7A5A3E" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="852" y="1594" width="166" height="70" fill="#5E4430"/>')
    for k, yy in enumerate((1606, 1622, 1638)):
        g.append(f'<rect x="{866 + k*6}" y="{yy}" width="{130 - k*12}" height="14" rx="2" fill="{CARD}" stroke="#8A8274" stroke-width="2"/>')
    g.append(f'<rect x="852" y="1680" width="166" height="72" rx="4" fill="#8C6A48" stroke="#5E4430" stroke-width="3"/>')
    g.append(T(935, 1728, '1 CENT', 'NOsw', 30, CARD, extra='letter-spacing="2"'))
    # newsboy and his shout
    g.append(figure(150, 1762, 0.48, NEWSBOY, 'paper', t, mood='happy'))
    g.append(bubble(SHOUTS[i], lt))
    # traffic: one vehicle on the road at a time
    c = t % 7.0
    if c < 3.4:
        x = -260 + (c / 3.4) * 1600
        g.append(f'<g transform="translate({x:.1f},1910) scale(0.92) translate({-x:.1f},-1890)">{oldcar(x, t)}</g>')
    elif c >= 3.5:
        x = 1400 - ((c - 3.5) / 3.5) * 1720
        g.append(f'<g transform="translate({x:.1f},1910) scale(0.92) translate({-x:.1f},-1890)">{van(x, t)}</g>')
    return ''.join(g)

# ---------------- shared page bits ----------------
def wrap(text, font, size, maxw):
    words = text.split(); lines = []; cur = ''
    for w in words:
        test = (cur + ' ' + w).strip()
        if tw(test, font, size) <= maxw: cur = test
        else: lines.append(cur); cur = w
    lines.append(cur)
    return lines

def head_block(i):
    kl, kr = KICKERS[i]
    g = [T(60, 352, kl, 'NOsw', 30, RED, 'start', 'letter-spacing="2"'), T(1020, 352, kr, 'NOswSemi', 30, INK2, 'end', 'letter-spacing="1"'),
         f'<path d="M60,366 H1020" stroke="{INK}" stroke-width="2"/>']
    text = HEADS[i]
    size = 66
    words = text.split()
    if '|' in text:
        lines = text.split('|')
        while max(tw(l, 'NPlayBlack', size) for l in lines) > 960: size -= 2
        words = []
    while words:
        best = None
        for k in range(1, len(words)):
            a, b = ' '.join(words[:k]), ' '.join(words[k:])
            m = max(tw(a, 'NPlayBlack', size), tw(b, 'NPlayBlack', size))
            if m <= 960 and (best is None or m < best[0]): best = (m, [a, b])
        if best: lines = best[1]; break
        size -= 2
    for k, ln in enumerate(lines):
        assert tw(ln, 'NPlayBlack', size) <= 960
        g.append(T(540, 434 + k * 74, ln, 'NPlayBlack', size, INK))
    g.append(f'<path d="M60,524 H1020" stroke="{INK}" stroke-width="4"/><path d="M60,531 H1020" stroke="{INK}" stroke-width="1.5"/>')
    return ''.join(g)

def panel(inner, bg=PAPER2, sepia=True):
    clip = f'<clipPath id="pc"><rect x="{PX0+3}" y="{PY0+3}" width="{PX1-PX0-6}" height="{PY1-PY0-6}"/></clipPath>'
    body = inner if not sepia else f'<g filter="url(#sep)">{inner}</g>'
    return (clip + f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" fill="{bg}"/>'
            f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" fill="url(#ht)"/>'
            f'<g clip-path="url(#pc)">{body}</g>'
            f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" fill="none" stroke="{INK}" stroke-width="5"/>')

def caption(text, ic, lt, start=0.15):
    k = pop(lt, start, 0.35)
    if k <= 0: return ''
    x0, y0, x1, y1 = 60, 1232, 1020, 1420
    words = []; hl = False
    for tok in text.replace('*', ' * ').split():
        if tok == '*': hl = not hl; continue
        words.append((tok, hl))
    size = 42
    def fnt(h): return 'NPlayBlack' if h else 'NPlayBold'
    maxw = x1 - 40 - 196
    while True:
        lines = [[]]; cw = 0
        for w, h in words:
            ww = tw(w + ' ', fnt(h), size)
            if cw + tw(w, fnt(h), size) > maxw and lines[-1]:
                lines.append([]); cw = 0
            lines[-1].append((w, h)); cw += ww
        if len(lines) <= 2: break
        size -= 1
    assert size >= 30
    out = [f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="{CARD}" stroke="{INK}" stroke-width="4"/>',
           f'<rect x="{x0+12}" y="{y0+12}" width="{x1-x0-24}" height="{y1-y0-24}" fill="none" stroke="{INK2}" stroke-width="2" stroke-dasharray="10 8"/>',
           f'<circle cx="128" cy="{(y0+y1)/2}" r="42" fill="{INK}"/>', icon(ic, 128, (y0 + y1) / 2, 1.05, CARD)]
    base = (y0 + y1) / 2 + (size * 0.36) - (len(lines) - 1) * size * 0.66
    for n, ln in enumerate(lines):
        span = ''.join(f'<tspan font-family="{fnt(h)}" fill="{BLUE if h else INK}">{esc(w)} </tspan>' for w, h in ln)
        lw = sum(tw(w + ' ', fnt(h), size) for w, h in ln)
        assert lw - tw(' ', 'NPlayBold', size) <= maxw + 2, (ln, lw)
        out.append(f'<text xml:space="preserve" x="196" y="{base + n*size*1.32:.1f}" font-size="{size}">{span}</text>')
    dy = (1 - k) * 30
    return f'<g opacity="{k:.3f}" transform="translate(0,{dy:.1f})">{"".join(out)}</g>'

CUSTOMER = dict(skin='#E2AE88', hair='#4B3426', hairstyle='short', outfit='cardigan', top='#E9E4D8', cardigan='#3F6E8C',
                jeans='#2F4366', shoes='#FFFFFF', cupc='#FFFFFF', lid='#3A342C', sleeve='#B07A4A')

def awning(x0, x1, y, h, c1, c2, n):
    w = (x1 - x0) / n
    g = ''.join(f'<rect x="{x0 + k*w:.1f}" y="{y}" width="{w:.1f}" height="{h}" fill="{c1 if k % 2 == 0 else c2}"/>' for k in range(n))
    g += ''.join(f'<path d="M{x0 + k*w:.1f},{y+h} A{w/2:.1f},{w/2.6:.1f} 0 0 0 {x0 + (k+1)*w:.1f},{y+h} Z" fill="{c1 if k % 2 == 0 else c2}"/>' for k in range(n))
    return g + f'<path d="M{x0},{y} H{x1}" stroke="{INK}" stroke-width="4"/>'

def hanging_sign(cx, top, w, h, lines, rot, fill, ink):
    """sign hung from a nail at (cx, top-40); lines = [(text, font, size)]"""
    out = [f'<circle cx="{cx}" cy="{top-40}" r="5" fill="{INK}"/>']
    inner = (f'<path d="M{cx},{top-40} L{cx-w/2+16},{top} M{cx},{top-40} L{cx+w/2-16},{top}" stroke="{INK}" stroke-width="3"/>'
             f'<rect x="{cx-w/2}" y="{top}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{INK}" stroke-width="4"/>')
    n = len(lines); yy = top + 18
    total = sum(s for _, _, s in lines) * 1.15
    yy = top + (h - total) / 2
    for text, font, size in lines:
        assert tw(text, font, size) <= w - 36, (text, size)
        yy += size * 1.15
        inner += T(cx, yy - size * 0.22, text, font, size, ink)
    out.append(f'<g transform="rotate({rot:.2f},{cx},{top-40})">{inner}</g>')
    return ''.join(out)

# ---------------- scene 1: cover (spins in) ----------------
def page1(lt, t):
    g = [f'<rect x="0" y="{MID_T}" width="{W}" height="{MID_B-MID_T}" fill="{PAPER}"/>', SPECKS_MID,
         f'<rect x="60" y="326" width="960" height="78" fill="{RED}"/>',
         T(540, 384, 'EXTRA! EXTRA!', 'NOsw', fit('EXTRA! EXTRA!', 'NOsw', 54, 900), CARD, extra='letter-spacing="6"')]
    hl = ['LOCAL MAN DRIVES', '20 MINUTES TO', 'CLOSED SHOP']
    hs = min(fit(l, 'NPlayBlack', 98, 940) for l in hl)
    for k, l in enumerate(hl):
        g.append(T(540, 504 + k * 98, l, 'NPlayBlack', hs, INK))
    d1 = 'Website said open. Google said open.'; d2 = 'The door said otherwise.'
    ds = min(fit(d1, 'NOldIt', 40, 920), fit(d2, 'NOldIt', 40, 920))
    g.append(T(540, 766, d1, 'NOldIt', ds, INK2)); g.append(T(540, 814, d2, 'NOldIt', ds, INK2))
    g.append(f'<path d="M60,840 H1020" stroke="{INK}" stroke-width="2"/>')
    # illustration: the shop front with the man outside
    X0, Y0, X1, Y1 = 60, 860, 1020, 1424
    ill = [f'<rect x="{X0}" y="{Y0}" width="{X1-X0}" height="{Y1-Y0}" fill="#D9CBAA"/>',
           f'<rect x="{X0}" y="{Y0}" width="{X1-X0}" height="{Y1-Y0}" fill="url(#ht)"/>',
           f'<rect x="{X0}" y="1384" width="{X1-X0}" height="40" fill="#BFAE8C"/>',
           # facade
           f'<rect x="96" y="884" width="612" height="500" fill="#9C6B4E"/>',
           f'<rect x="126" y="902" width="552" height="96" rx="6" fill="#2E2A24"/>',
           T(402, 948, 'CORNER COFFEE CO.', 'NPlayBlack', fit('CORNER COFFEE CO.', 'NPlayBlack', 42, 500), '#F3E7C9'),
           T(402, 984, '(example)', 'NOldIt', 30, '#F3E7C9'),
           awning(110, 694, 1010, 36, '#E9DFC8', '#5C7F6A', 12),
           # window with the regular hours decal
           f'<rect x="126" y="1092" width="270" height="250" fill="#3C4A52" stroke="#2E2A24" stroke-width="8"/>',
           T(261, 1186, 'OPEN DAILY', 'NOsw', fit('OPEN DAILY', 'NOsw', 40, 220), '#F3E7C9', extra='letter-spacing="2"'),
           T(261, 1240, '8 TO 6', 'NPlayBlack', fit('8 TO 6', 'NPlayBlack', 48, 220), '#F3E7C9'),
           # door
           f'<rect x="440" y="1084" width="232" height="300" fill="#4E3A2C" stroke="#2E2A24" stroke-width="8"/>',
           f'<rect x="466" y="1108" width="180" height="170" fill="#3C4A52"/>',
           f'<circle cx="644" cy="1330" r="9" fill="#D9B860"/>']
    sw = 2.2 * math.sin(t * 2.4)
    ill.append(hanging_sign(556, 1170, 150, 70, [('CLOSED', 'NOsw', fit('CLOSED', 'NOsw', 36, 108))], sw, '#F3E7C9', RED))
    ill.append(figure(850, 1386, 0.92, CUSTOMER, 'lowered', t, mood='worried'))
    g.append(f'<g filter="url(#sep)">{"".join(ill)}</g>')
    g.append(f'<rect x="{X0}" y="{Y0}" width="{X1-X0}" height="{Y1-Y0}" fill="none" stroke="{INK}" stroke-width="5"/>')
    return ''.join(g)

# ---------------- scene 2: checks the hours ----------------
def listing_card(x, y, label, ic, k):
    w, h = 520, 230
    inner = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{CARD}" stroke="{INK}" stroke-width="4"/>',
             f'<path d="M{x+2},{y+66} H{x+w-2}" stroke="{INK}" stroke-width="2"/>',
             icon(ic, x + 42, y + 34, 0.82, INK), T(x + 76, y + 46, label, 'NOsw', 30, INK, 'start', 'letter-spacing="2"'),
             T(x + 28, y + 114, 'Corner Coffee Co.', 'NPlayBlack', fit('Corner Coffee Co.', 'NPlayBlack', 40, w - 56), INK, 'start'),
             T(x + 28, y + 150, '(example)', 'NOldIt', 30, GREY, 'start'),
             f'<circle cx="{x+44}" cy="{y+192}" r="12" fill="{GREEN}"/>',
             T(x + 68, y + 203, 'Open Monday, 8 to 6', 'NMontBold', fit('Open Monday, 8 to 6', 'NMontBold', 30, w - 96), GREEN, 'start')]
    return popg(''.join(inner), x + w / 2, y + h / 2, k)

def scene2(lt, t):
    ill = [f'<rect x="{PX0}" y="1150" width="{PX1-PX0}" height="50" fill="#BFAE8C"/>',
           figure(275, 1158, 0.92, CUSTOMER, 'look', t)]
    g = [head_block(1), panel(''.join(ill))]
    # wall calendar: it's a holiday
    g.append(f'<rect x="86" y="584" width="140" height="122" rx="8" fill="{CARD}" stroke="{INK}" stroke-width="4"/>'
             f'<path d="M88,628 V594 Q88,586 96,586 H216 Q224,586 224,594 V628 Z" fill="{RED}"/>'
             + T(156, 618, 'HOLIDAY', 'NOsw', fit('HOLIDAY', 'NOsw', 30, 110), CARD)
             + T(156, 684, 'MON', 'NPlayBlack', fit('MON', 'NPlayBlack', 46, 100), INK))
    g.append(listing_card(470, 586, 'SEARCH LISTING', 'search', pop(lt, 0.3)))
    g.append(listing_card(470, 856, 'WEBSITE', 'globe', pop(lt, 0.85)))
    return ''.join(g)

# ---------------- scene 3: the drive (map) ----------------
VX = [330, 610, 870]; HY = [760, 1000]; SW = 44
COLS = [(PX0 + 22, VX[0] - SW/2), (VX[0] + SW/2, VX[1] - SW/2), (VX[1] + SW/2, VX[2] - SW/2), (VX[2] + SW/2, PX1 - 22)]
ROWS_ = [(PY0 + 22, HY[0] - SW/2), (HY[0] + SW/2, HY[1] - SW/2), (HY[1] + SW/2, PY1 - 22)]
ROUTE = [(330, 1150), (330, 1000), (610, 1000), (610, 760), (870, 760), (870, 660)]

def route_point(d):
    segs = list(zip(ROUTE, ROUTE[1:]))
    for (a, b) in segs:
        L = math.hypot(b[0]-a[0], b[1]-a[1])
        if d <= L:
            f = d / L
            return a[0] + (b[0]-a[0]) * f, a[1] + (b[1]-a[1]) * f, math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
        d -= L
    a, b = segs[-1]
    return b[0], b[1], math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))

ROUTE_LEN = sum(math.hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(ROUTE, ROUTE[1:]))

def scene3(lt, t):
    ill = [f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" fill="{PAPER}"/>']
    rr = random.Random(3)
    for ci, (cx0, cx1) in enumerate(COLS):
        for ri, (ry0, ry1) in enumerate(ROWS_):
            ill.append(f'<rect x="{cx0+6:.0f}" y="{ry0+6:.0f}" width="{cx1-cx0-12:.0f}" height="{ry1-ry0-12:.0f}" rx="12" fill="#CDBE9C"/>')
            ill.append(f'<rect x="{cx0+6:.0f}" y="{ry0+6:.0f}" width="{cx1-cx0-12:.0f}" height="{ry1-ry0-12:.0f}" rx="12" fill="url(#ht2)"/>')
            if (ci, ri) in ((0, 0), (0, 2), (3, 0)): continue
            # rooftops inside the block
            bw = (cx1 - cx0 - 48) / 2; bh = (ry1 - ry0 - 48) / 2
            for a in range(2):
                for b in range(2):
                    if rr.random() < 0.8:
                        ill.append(f'<rect x="{cx0 + 18 + a*(bw+12):.0f}" y="{ry0 + 18 + b*(bh+12):.0f}" width="{bw:.0f}" height="{bh:.0f}" rx="5" fill="#B5A37E"/>')
    # drive-time card on the top-left block
    mins = int(round(20 * clamp((lt - 0.3) / 2.5)))
    cx0, cx1 = COLS[0]; ry0, ry1 = ROWS_[0]
    ill.append(f'<rect x="{cx0+16:.0f}" y="{ry0+16:.0f}" width="{cx1-cx0-32:.0f}" height="{ry1-ry0-32:.0f}" rx="8" fill="{CARD}" stroke="{INK}" stroke-width="3"/>')
    ccx = (cx0 + cx1) / 2
    ill.append(T(ccx, ry0 + 66, 'DRIVE TIME', 'NOsw', fit('DRIVE TIME', 'NOsw', 30, cx1 - cx0 - 60), INK, extra='letter-spacing="1"'))
    ill.append(T(ccx, ry0 + 124, f'{mins} MIN', 'NPlayBlack', fit('20 MIN', 'NPlayBlack', 50, cx1 - cx0 - 60), RED))
    # home and shop markers inside their blocks
    hx0, hx1 = COLS[0]; hy0, hy1 = ROWS_[2]
    ill.append(icon('house', (hx0 + hx1) / 2, (hy0 + hy1) / 2 - 18, 1.5, INK2) + T((hx0 + hx1) / 2, (hy0 + hy1) / 2 + 44, 'HOME', 'NOsw', 30, INK, extra='letter-spacing="2"'))
    sx0, sx1 = COLS[3]; sy0, sy1 = ROWS_[0]
    ill.append(icon('cupicon', (sx0 + sx1) / 2, (sy0 + sy1) / 2 - 20, 1.3, RED) + T((sx0 + sx1) / 2, (sy0 + sy1) / 2 + 40, 'SHOP', 'NOsw', 30, INK, extra='letter-spacing="1"'))
    # route trail and the car
    d = ROUTE_LEN * ease(clamp((lt - 0.3) / 2.5)) * 0.999
    pts = ' '.join(f'{x},{y}' for x, y in ROUTE)
    ill.append(f'<polyline points="{pts}" fill="none" stroke="{RED}" stroke-width="6" stroke-dasharray="14 12" stroke-linecap="round" '
               f'stroke-linejoin="round" pathLength="{ROUTE_LEN:.1f}" stroke-dashoffset="0" opacity="0.25"/>')
    if d > 1:
        ill.append(f'<polyline points="{pts}" fill="none" stroke="{RED}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" '
                   f'stroke-dasharray="{d:.1f} {ROUTE_LEN*2:.1f}"/>')
    x, y, ang = route_point(d)
    car = (f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang+90:.1f})">'
           f'<rect x="-15" y="-26" width="30" height="52" rx="9" fill="#2F5D88" stroke="{INK}" stroke-width="3"/>'
           f'<rect x="-10" y="-16" width="20" height="12" rx="3" fill="#CFE3EE"/><rect x="-10" y="8" width="20" height="9" rx="3" fill="#CFE3EE"/></g>')
    ill.append(car)
    return head_block(2) + panel(''.join(ill), bg=PAPER, sepia=False)

# ---------------- scene 4: locked door ----------------
def scene4(lt, t):
    ill = [f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" fill="#B98A68"/>',
           f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" fill="url(#ht)"/>',
           f'<rect x="{PX0}" y="1164" width="{PX1-PX0}" height="40" fill="#BFAE8C"/>',
           f'<rect x="130" y="590" width="400" height="574" fill="#4E3A2C" stroke="#2E2A24" stroke-width="10"/>',
           f'<rect x="168" y="628" width="324" height="330" fill="#3C4A52"/>',
           f'<rect x="168" y="990" width="324" height="140" fill="#5E4636"/>',
           f'<circle cx="480" cy="1060" r="14" fill="#D9B860"/>']
    # padlock on the lower door panel
    ill.append(icon('lock', 330, 1060, 1.6, '#D9B860'))
    sw = 1.8 * math.sin(t * 2.2)
    ill.append(hanging_sign(330, 720, 250, 200, [('CLOSED', 'NOsw', 60), ('for the holiday', 'NOldIt', 34), ('Back Tuesday', 'NOldIt', 30)], sw, '#F3E7C9', INK))
    ill.append(figure(760, 1170, 0.95, CUSTOMER, 'lowered', t, mood='annoyed'))
    k = pop(lt, 0.6, 0.35)
    tb = (f'<circle cx="868" cy="716" r="9" fill="{CARD}" stroke="{INK}" stroke-width="3"/>'
          f'<circle cx="890" cy="686" r="13" fill="{CARD}" stroke="{INK}" stroke-width="3"/>'
          f'<ellipse cx="946" cy="630" rx="52" ry="44" fill="{CARD}" stroke="{INK}" stroke-width="4"/>'
          + T(946, 652, '?', 'NPlayBlack', 60, INK))
    ill.append(popg(tb, 900, 680, k))
    return head_block(3) + panel(''.join(ill))

# ---------------- scene 5: three sources, three answers ----------------
def scene5(lt, t):
    g = [head_block(4)]
    ill = [f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" fill="{PAPER2}"/>']
    g.append(panel('', bg=PAPER2, sepia=False))
    cards = [(88, 'WEBSITE', 'globe', '8 TO 6', 'said open', False), (400, 'GOOGLE', 'search', '8 TO 6', 'said open', False),
             (712, 'SOCIAL', 'chat', 'CLOSED', 'the real hours', True)]
    for n, (x, lab, ic, hrs, sub, ok) in enumerate(cards):
        k = pop(lt, 0.15 + n * 0.25)
        w = 280; cx = x + w / 2
        inner = [f'<rect x="{x}" y="584" width="{w}" height="396" rx="10" fill="{CARD}" stroke="{INK}" stroke-width="4"/>',
                 f'<path d="M{x+2},648 H{x+w-2}" stroke="{INK}" stroke-width="3"/>',
                 f'<path d="M{x+10},584 H{x+w-10} Q{x+w-2},584 {x+w-2},594 V646 H{x+2} V594 Q{x+2},584 {x+10},584 Z" fill="{INK}"/>',
                 icon(ic, x + 44, 616, 0.72, CARD),
                 T(cx + 18, 628, lab, 'NOsw', fit(lab, 'NOsw', 32, w - 110), CARD, extra='letter-spacing="2"'),
                 T(cx, 702, 'Holiday Monday', 'NOldIt', 30, INK2),
                 T(cx, 800, hrs, 'NPlayBlack', fit(hrs, 'NPlayBlack', 56, w - 70), GREEN if ok else INK),
                 T(cx, 878, sub, 'NMontBold', fit(sub, 'NMontBold', 30, w - 40), GREEN if ok else RED)]
        if ok:
            inner.append(f'<circle cx="{cx}" cy="932" r="28" fill="{GREEN}"/>' + icon('check', cx, 932, 0.8, CARD))
        else:
            inner.append(f'<circle cx="{cx}" cy="932" r="28" fill="{RED}"/>' + icon('cross', cx, 932, 0.75, CARD))
        g.append(popg(''.join(inner), cx, 782, k))
        if not ok:
            # red pencil circle drawn around the wrong hours
            p = clamp((lt - 0.9 - n * 0.3) / 0.45)
            if p > 0:
                L = 2 * math.pi * math.sqrt((112**2 + 46**2) / 2)
                g.append(f'<ellipse cx="{cx}" cy="782" rx="112" ry="46" fill="none" stroke="{RED}" stroke-width="6" '
                         f'stroke-dasharray="{L*p:.1f} {L:.1f}" transform="rotate(-4,{cx},782)"/>')
    # stamp
    k = clamp((lt - 1.7) / 0.22)
    if k > 0:
        s = 1.22 - 0.22 * ease(k)
        st = (f'<rect x="200" y="1030" width="680" height="112" rx="10" fill="none" stroke="{RED}" stroke-width="7"/>'
              f'<rect x="214" y="1044" width="652" height="84" rx="6" fill="none" stroke="{RED}" stroke-width="3"/>'
              + T(540, 1107, "THEY DON'T MATCH", 'NOsw', fit("THEY DON'T MATCH", 'NOsw', 58, 600), RED, extra='letter-spacing="4"'))
        g.append(f'<g opacity="{min(1, k*2):.2f}" transform="translate(540,1086) scale({s:.3f}) rotate(-3) translate(-540,-1086)">{st}</g>')
    return ''.join(g)

# ---------------- scene 6: matching everywhere, doors open (spins in, in colour) ----------------
def page6(lt, t):
    g = [f'<rect x="0" y="{MID_T}" width="{W}" height="{MID_B-MID_T}" fill="{PAPER}"/>', SPECKS_MID, head_block(5)]
    ill = [f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" fill="#F3E3C3"/>',
           f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" fill="url(#ht)"/>',
           f'<rect x="{PX0}" y="1158" width="{PX1-PX0}" height="46" fill="#C9B48E"/>',
           # open door with warm light inside
           f'<rect x="96" y="660" width="236" height="498" fill="{BLUED}" stroke="{INK}" stroke-width="8"/>',
           f'<rect x="112" y="676" width="204" height="482" fill="#FFD98A"/>',
           f'<path d="M112,676 L170,700 V1134 L112,1158 Z" fill="{BLUE}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>',
           f'<rect x="120" y="586" width="190" height="58" rx="8" fill="{GREEN}" stroke="{INK}" stroke-width="4"/>',
           T(215, 628, 'OPEN', 'NOsw', 40, CARD, extra='letter-spacing="4"'),
           figure(462, 1166, 0.9, CUSTOMER, 'cup', t, mood='happy')]
    g.append(panel(''.join(ill), sepia=False))
    rows = [('Website', 'globe'), ('Google', 'search'), ('Social', 'chat')]
    for n, (lab, ic) in enumerate(rows):
        y = 588 + n * 128
        k = pop(lt, 1.0 + n * 0.25)
        inner = (f'<rect x="604" y="{y}" width="392" height="112" rx="12" fill="{CARD}" stroke="{INK}" stroke-width="4"/>'
                 f'<circle cx="656" cy="{y+56}" r="30" fill="{GREEN}"/>' + icon('check', 656, y + 56, 0.75, CARD)
                 + T(708, y + 48, lab, 'NMontBlack', 32, INK, 'start')
                 + T(708, y + 90, 'Holiday: 9 to 2', 'NMontSemi', fit('Holiday: 9 to 2', 'NMontSemi', 30, 270), GREEN, 'start'))
        g.append(popg(inner, 800, y + 56, k))
    k = pop(lt, 1.85)
    pulse = 1 + 0.03 * math.sin(t * 5) * (lt > 2.2)
    pill = (f'<rect x="604" y="984" width="392" height="96" rx="48" fill="{BLUE}" stroke="{INK}" stroke-width="4"/>'
            + icon('chat', 662, 1032, 0.95, CARD)
            + T(830, 1044, 'Text us first', 'NMontBlack', fit('Text us first', 'NMontBlack', 36, 250), CARD))
    g.append(popg(f'<g transform="translate(800,1032) scale({pulse:.3f}) translate(-800,-1032)">{pill}</g>', 800, 1032, k))
    return ''.join(g)

# ---------------- scene 7: CTA ----------------
LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = [f'<rect x="0" y="{MID_T}" width="{W}" height="{MID_B-MID_T}" fill="{BLUE}"/>']
    lw = 500; lh = lw * 287 / 900
    k = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{k:.3f}"><image x="{540-lw/2}" y="334" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    s1 = fit('Keep your hours', 'NMontBlack', 76, 960)
    k2 = pop(lt, 0.25, 0.4)
    sub1 = "I keep your site's info up to date,"; sub2 = 'so customers show up to open doors.'
    ss = min(fit(sub1, 'NMontSemi', 36, 940), fit(sub2, 'NMontSemi', 36, 940))
    g.append(f'<g opacity="{k2:.3f}">' + T(540, 584, 'Keep your hours', 'NMontBlack', s1, CARD) + T(540, 666, 'honest.', 'NMontBlack', s1, YEL)
             + T(540, 730, sub1, 'NMontSemi', ss, CARD) + T(540, 776, sub2, 'NMontSemi', ss, CARD) + '</g>')
    # newspaper clipping: tip of the day
    k3 = pop(lt, 0.55, 0.45)
    tip = [f'<rect x="120" y="820" width="840" height="300" fill="{PAPER}" stroke="{INK}" stroke-width="5"/>',
           f'<rect x="134" y="834" width="812" height="272" fill="none" stroke="{INK2}" stroke-width="2" stroke-dasharray="10 8"/>',
           T(540, 892, 'TIP OF THE DAY', 'NOsw', 40, RED, extra='letter-spacing="4"'),
           f'<path d="M200,914 H880" stroke="{INK}" stroke-width="2"/>']
    tl = ['Check your hours before every holiday.', 'Keep them the same on your site,', 'Google and socials.']
    ts = min(fit(l, 'NOldBold', 38, 760) for l in tl)
    for n, l in enumerate(tl):
        tip.append(T(540, 972 + n * 50, l, 'NOldBold', ts, INK))
    g.append(popg(''.join(tip), 540, 970, k3))
    k4 = pop(lt, 0.85, 0.4)
    pulse = 1 + 0.035 * math.sin(t * 5) * (lt > 1.3)
    btn = (f'<rect x="270" y="1170" width="540" height="110" rx="55" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
           + T(540, 1242, 'Send me a DM', 'NMontBlack', 48, INK))
    g.append(popg(f'<g transform="translate(540,1225) scale({pulse:.3f}) translate(-540,-1225)">{btn}</g>', 540, 1225, k4))
    k5 = pop(lt, 1.1, 0.4)
    g.append(f'<g opacity="{k5:.3f}">' + T(540, 1370, 'thirdhandai.com', 'NMontBold', 42, CARD) + '</g>')
    return ''.join(g)

SPECKS_MID = ''.join(s + '/>' for s in SPECKS.split('/>') if s and MID_T + 4 < float(s.split('cy="')[1].split('"')[0]) < MID_B - 4)

def plain_page(fn):
    def f(lt, t):
        return f'<rect x="0" y="{MID_T}" width="{W}" height="{MID_B-MID_T}" fill="{PAPER}"/>' + SPECKS_MID + fn(lt, t)
    return f

SCENE_FN = [page1, plain_page(scene2), plain_page(scene3), plain_page(scene4), plain_page(scene5), page6, scene7]

def spin(content, k):
    """the classic spinning-newspaper reveal, kept fully inside the middle region"""
    if k <= 0: return ''
    e = ease(k)
    th = math.radians(720 * (1 - e))
    c, s_ = abs(math.cos(th)), abs(math.sin(th))
    hw, hh = W / 2, (MID_B - MID_T) / 2
    bound = min(hw / (hw * c + hh * s_), hh / (hw * s_ + hh * c))
    sc = min(0.04 + 0.96 * e, bound)
    cy = (MID_T + MID_B) / 2
    return (f'<g transform="translate(540,{cy}) rotate({math.degrees(th):.2f}) scale({sc:.4f}) translate(-540,{-cy})">'
            f'{content}<rect x="0" y="{MID_T}" width="{W}" height="{MID_B-MID_T}" fill="none" stroke="{INK}" stroke-width="{3/sc:.1f}"/></g>')

SPIN_DELAY, SPIN_DUR = 0.15, 0.75

def mid(i, lt, t):
    """middle region for scene i (no caption)"""
    if i in SPIN:
        k = clamp((lt - SPIN_DELAY) / SPIN_DUR)
        if k >= 1: return SCENE_FN[i](lt, t)
        return f'<rect x="0" y="{MID_T}" width="{W}" height="{MID_B-MID_T}" fill="{DESK}"/>' + spin(SCENE_FN[i](lt, t), k)
    return SCENE_FN[i](lt, t)

def cap(i, lt):
    if not CAPTIONS[i]: return ''
    st = SPIN_DELAY + SPIN_DUR + 0.1 if i in SPIN else 0.15
    return caption(*CAPTIONS[i], lt, st)

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    lt = t - s
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS,
             f'<rect x="0" y="0" width="{W}" height="{H}" fill="{PAPER}"/>']
    if i in SPIN:
        parts.append(mid(i, lt, t))
        if i > 0 and lt < SPIN_DELAY:
            a = lt / SPIN_DELAY
            pl = t - SCENES[i-1][0]
            parts.append(f'<g opacity="{1-a:.3f}">{mid(i-1, pl, t)}{cap(i-1, pl)}</g>')
    else:
        a = min(1.0, lt / FADE)
        if a < 1:
            pl = t - SCENES[i-1][0]
            parts.append(mid(i-1, pl, t) + f'<g opacity="{1-a:.3f}">{cap(i-1, pl)}</g>')
            parts.append(f'<g opacity="{a:.3f}">{mid(i, lt, t)}</g>')
        else:
            parts.append(mid(i, lt, t))
    parts.append(cap(i, lt))
    parts.append(top_band(t, i))
    parts.append(bottom_band(t, i, lt))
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
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        outdir = os.environ.get('STILLDIR', HERE)
        for tt in [float(x) for x in sys.argv[2:]]:
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=frame_svg(tt).encode(), check=True)
        sys.exit()
    N = int(round(DUR * FPS))
    with Pool(os.cpu_count() or 4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
