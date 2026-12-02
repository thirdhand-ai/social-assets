#!/usr/bin/env python3
"""Third Hand AI reel: "Keep the High Score" (glowing 1980s arcade cabinet, clean vector neon, no pixel art).
Topic: a simple monthly website upkeep routine: updates, test the contact form, renewal dates,
broken links, a fresh photo. A site left alone for 2 years = GAME OVER.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (fonts.py)."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

MAG = '#FF3EA5'; CYAN = '#2EF2FF'; YEL = '#FFE14D'; LIME = '#3DFF9A'; ORANGE = '#FF8A3D'; PURP = '#9B5CFF'
RED = '#FF4D5E'; WHITE = '#FFFFFF'; INK = '#120B2E'; BLUE = '#2A73D9'; GREEN = '#1A845C'
PANEL = '#140F38'; PANEL2 = '#1C1550'; DIM = '#8E86C9'

SCENES = [(0.0, 3.0), (3.0, 6.5), (6.5, 10.0), (10.0, 13.5), (13.5, 17.0), (17.0, 21.0), (21.0, 24.5)]
DUR = SCENES[-1][1]
FADE = 0.4
STAGES = ['INSERT COIN', '2 YEARS LATER', 'LEVEL 1: UPDATES', 'LEVEL 2: TEST FORM', 'LEVEL 3: RENEWALS',
          'BONUS ROUND', 'NEW HIGH SCORE!']
STAGE_COL = [CYAN, RED, LIME, YEL, ORANGE, MAG, YEL]

# score events (global time, points); music.py uses the same times
EVENTS = [(7.4, 500), (8.0, 500), (8.6, 500), (9.2, 500), (12.3, 3000),
          (14.4, 1000), (15.0, 1000), (15.6, 1000), (18.3, 2250), (19.6, 2250)]
HI0 = 10000

# screen geometry
SX0, SX1, SY0, SY1 = 180, 900, 310, 1120
CX0, CX1 = 214, 866            # content left/right inside the screen
CAP_Y0, CAP_Y1 = 1180, 1400

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def fit(text, font, size, maxw):
    w = tw(text, font, size)
    assert w <= maxw, f'text too wide: {text!r} {w:.0f} > {maxw}'
    return w

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def lerp(a, b, k): return a + (b - a) * k
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def back(x):
    x = clamp(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def hexmix(c1, c2, k):
    a = [int(c1[i:i+2], 16) for i in (1, 3, 5)]; b = [int(c2[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(round(lerp(x, y, clamp(k)))) for x, y in zip(a, b))

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def TC(cx, cy, s, font, size, fill, maxw, anchor='middle', extra=''):
    fit(s, font, size, maxw)
    return T(cx, cy + size * 0.36, s, font, size, fill, anchor, extra)

def NT(cx, cy, s, font, size, color, maxw, anchor='middle', glow=1.0, core=None):
    """Neon text: soft glow strokes + bright fill, vertically centred on cy."""
    fit(s, font, size, maxw)
    y = cy + size * 0.36
    g = []
    if glow > 0:
        g.append(T(cx, y, s, font, size, 'none', anchor, f'stroke="{color}" stroke-width="{size*0.22:.1f}" stroke-linejoin="round" opacity="{0.16*glow:.2f}"'))
        g.append(T(cx, y, s, font, size, 'none', anchor, f'stroke="{color}" stroke-width="{size*0.09:.1f}" stroke-linejoin="round" opacity="{0.35*glow:.2f}"'))
    g.append(T(cx, y, s, font, size, core or color, anchor))
    return ''.join(g)

def popg(k, cx, cy, inner):
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k * 1.6):.2f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

def nrect(x, y, w, h, r, color, sw=5, fill='none', glow=1.0):
    """Neon outlined rounded rect: glow halo (outside) + crisp tube."""
    g = []
    if fill != 'none':
        g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}"/>')
    if glow > 0:
        g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="none" stroke="{color}" stroke-width="{sw+12}" opacity="{0.13*glow:.2f}"/>')
        g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="none" stroke="{color}" stroke-width="{sw+5}" opacity="{0.28*glow:.2f}"/>')
    g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="none" stroke="{color}" stroke-width="{sw}"/>')
    g.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="none" stroke="#FFFFFF" stroke-width="{max(1.2, sw*0.3):.1f}" opacity="0.55"/>')
    return ''.join(g)

def npath(d, color, sw=5, glow=1.0, cap='round'):
    g = []
    if glow > 0:
        g.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw+10}" stroke-linecap="{cap}" stroke-linejoin="round" opacity="{0.14*glow:.2f}"/>')
        g.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw+4}" stroke-linecap="{cap}" stroke-linejoin="round" opacity="{0.3*glow:.2f}"/>')
    g.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="{cap}" stroke-linejoin="round"/>')
    return ''.join(g)

def chip(cx, cy, text, color, size=30, font='ABungee', pad=24, h=None, solid=True, tcol=INK):
    w = tw(text, font, size) + 2 * pad; h = h or size + 26
    if solid:
        return (f'<rect x="{cx-w/2:.1f}" y="{cy-h/2:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{color}" opacity="0.25" transform="translate(0,0)" stroke="{color}" stroke-width="12" stroke-opacity="0.35"/>'
                f'<rect x="{cx-w/2:.1f}" y="{cy-h/2:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{color}"/>'
                + T(cx, cy + size * 0.36, text, font, size, tcol))
    return nrect(cx - w / 2, cy - h / 2, w, h, h / 2, color, 4) + T(cx, cy + size * 0.36, text, font, size, color)

def chip_w(text, size=30, font='ABungee', pad=24): return tw(text, font, size) + 2 * pad

# ---------------- icons (stroke icons centred on cx, cy, ~s px) ----------------
def icon(kind, cx, cy, s, color, sw=5, glow=0.7, rot=0.0):
    h = s / 2
    if kind == 'gear':
        d = []
        for k in range(8):
            a = math.radians(k * 45 + rot)
            d.append(f'M{cx+math.cos(a)*h*0.62:.1f},{cy+math.sin(a)*h*0.62:.1f} L{cx+math.cos(a)*h*0.95:.1f},{cy+math.sin(a)*h*0.95:.1f}')
        r1 = h * 0.62; r2 = h * 0.24
        return (npath(' '.join(d), color, sw + 3, glow, 'butt')
                + npath(f'M{cx-r1:.1f},{cy:.1f} a{r1:.1f},{r1:.1f} 0 1,0 {2*r1:.1f},0 a{r1:.1f},{r1:.1f} 0 1,0 {-2*r1:.1f},0', color, sw, glow)
                + npath(f'M{cx-r2:.1f},{cy:.1f} a{r2:.1f},{r2:.1f} 0 1,0 {2*r2:.1f},0 a{r2:.1f},{r2:.1f} 0 1,0 {-2*r2:.1f},0', color, sw, glow))
    if kind == 'mail':
        x0, y0, x1, y1 = cx - h, cy - h * 0.68, cx + h, cy + h * 0.68
        return npath(f'M{x0:.1f},{y0:.1f} H{x1:.1f} V{y1:.1f} H{x0:.1f} Z M{x0:.1f},{y0:.1f} L{cx:.1f},{cy+h*0.1:.1f} L{x1:.1f},{y0:.1f}', color, sw, glow)
    if kind == 'cal':
        x0, y0, x1, y1 = cx - h * 0.9, cy - h * 0.7, cx + h * 0.9, cy + h * 0.9
        d = (f'M{x0:.1f},{y0:.1f} H{x1:.1f} V{y1:.1f} H{x0:.1f} Z M{x0:.1f},{y0+h*0.45:.1f} H{x1:.1f} '
             f'M{cx-h*0.45:.1f},{y0-h*0.25:.1f} V{y0+h*0.18:.1f} M{cx+h*0.45:.1f},{y0-h*0.25:.1f} V{y0+h*0.18:.1f}')
        dots = ''.join(f'<circle cx="{cx+dx*h*0.45:.1f}" cy="{cy+h*0.22+dy*h*0.36:.1f}" r="{sw*0.75:.1f}" fill="{color}"/>' for dx in (-1, 0, 1) for dy in (0, 1))
        return npath(d, color, sw, glow) + dots
    if kind == 'link':
        r = h * 0.3
        g = f'<g transform="rotate(-45 {cx:.1f} {cy:.1f})">'
        g += npath(f'M{cx-h*0.95+r:.1f},{cy-r:.1f} H{cx-h*0.05:.1f} a{r:.1f},{r:.1f} 0 0,1 0,{2*r:.1f} H{cx-h*0.95+r:.1f} a{r:.1f},{r:.1f} 0 0,1 0,{-2*r:.1f} Z', color, sw, glow)
        g += npath(f'M{cx+h*0.05:.1f},{cy-r:.1f} H{cx+h*0.95-r:.1f} a{r:.1f},{r:.1f} 0 0,1 0,{2*r:.1f} H{cx+h*0.05:.1f} a{r:.1f},{r:.1f} 0 0,1 0,{-2*r:.1f} Z', color, sw, glow)
        g += npath(f'M{cx-h*0.35:.1f},{cy:.1f} H{cx+h*0.35:.1f}', color, sw, glow)
        return g + '</g>'
    if kind == 'photo':
        x0, y0, x1, y1 = cx - h, cy - h * 0.75, cx + h, cy + h * 0.75
        return (npath(f'M{x0:.1f},{y0:.1f} H{x1:.1f} V{y1:.1f} H{x0:.1f} Z', color, sw, glow)
                + npath(f'M{x0+h*0.15:.1f},{y1-h*0.15:.1f} L{cx-h*0.3:.1f},{cy:.1f} L{cx+h*0.05:.1f},{cy+h*0.35:.1f} L{cx+h*0.35:.1f},{cy+h*0.08:.1f} L{x1-h*0.15:.1f},{y1-h*0.15:.1f}', color, sw, glow)
                + f'<circle cx="{cx+h*0.45:.1f}" cy="{cy-h*0.35:.1f}" r="{h*0.15:.1f}" fill="{color}"/>')
    if kind == 'globe':
        r = h * 0.9
        return (npath(f'M{cx-r:.1f},{cy:.1f} a{r:.1f},{r:.1f} 0 1,0 {2*r:.1f},0 a{r:.1f},{r:.1f} 0 1,0 {-2*r:.1f},0', color, sw, glow)
                + npath(f'M{cx-r*0.42:.1f},{cy:.1f} a{r*0.42:.1f},{r:.1f} 0 1,0 {2*r*0.42:.1f},0 a{r*0.42:.1f},{r:.1f} 0 1,0 {-2*r*0.42:.1f},0', color, sw * 0.8, glow)
                + npath(f'M{cx-r:.1f},{cy:.1f} H{cx+r:.1f}', color, sw * 0.8, glow))
    if kind == 'server':
        g = ''
        for j in (-1, 1):
            y0 = cy + j * h * 0.48 - h * 0.36
            g += npath(f'M{cx-h*0.9:.1f},{y0:.1f} H{cx+h*0.9:.1f} V{y0+h*0.72:.1f} H{cx-h*0.9:.1f} Z', color, sw, glow)
            g += f'<circle cx="{cx+h*0.55:.1f}" cy="{y0+h*0.36:.1f}" r="{sw*0.9:.1f}" fill="{color}"/>'
            g += npath(f'M{cx-h*0.6:.1f},{y0+h*0.36:.1f} H{cx+h*0.1:.1f}', color, sw * 0.8, glow)
        return g
    if kind == 'puzzle':
        x0, y0 = cx - h * 0.75, cy - h * 0.55
        q = h * 1.3
        d = (f'M{x0:.1f},{y0:.1f} H{x0+q*0.36:.1f} a{h*0.17:.1f},{h*0.17:.1f} 0 1,1 {q*0.28:.1f},0 H{x0+q:.1f} '
             f'V{y0+q*0.36:.1f} a{h*0.17:.1f},{h*0.17:.1f} 0 1,1 0,{q*0.28:.1f} V{y0+q:.1f} H{x0:.1f} Z')
        return npath(d, color, sw, glow)
    if kind == 'check':
        return npath(f'M{cx-h*0.55:.1f},{cy+h*0.02:.1f} L{cx-h*0.15:.1f},{cy+h*0.42:.1f} L{cx+h*0.6:.1f},{cy-h*0.45:.1f}', color, sw, glow)
    if kind == 'x':
        return npath(f'M{cx-h*0.45:.1f},{cy-h*0.45:.1f} L{cx+h*0.45:.1f},{cy+h*0.45:.1f} M{cx+h*0.45:.1f},{cy-h*0.45:.1f} L{cx-h*0.45:.1f},{cy+h*0.45:.1f}', color, sw, glow)
    if kind == 'bell':
        return (npath(f'M{cx-h*0.65:.1f},{cy+h*0.45:.1f} H{cx+h*0.65:.1f} C{cx+h*0.45:.1f},{cy+h*0.2:.1f} {cx+h*0.55:.1f},{cy-h*0.75:.1f} {cx:.1f},{cy-h*0.75:.1f} C{cx-h*0.55:.1f},{cy-h*0.75:.1f} {cx-h*0.45:.1f},{cy+h*0.2:.1f} {cx-h*0.65:.1f},{cy+h*0.45:.1f} Z', color, sw, glow)
                + f'<circle cx="{cx:.1f}" cy="{cy+h*0.68:.1f}" r="{h*0.14:.1f}" fill="{color}"/>')
    raise ValueError(kind)

def status_dot(cx, cy, r, kind, k=1.0):
    """Filled status circle with an icon inside (check / x / bang)."""
    if k <= 0: return ''
    col = {'ok': LIME, 'bad': RED, 'warn': ORANGE}[kind]
    inner = f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r+8}" fill="{col}" opacity="0.18"/><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{col}"/>'
    if kind == 'ok':
        inner += f'<path d="M{cx-r*0.42:.1f},{cy+r*0.02:.1f} L{cx-r*0.1:.1f},{cy+r*0.34:.1f} L{cx+r*0.45:.1f},{cy-r*0.34:.1f}" stroke="{INK}" stroke-width="{r*0.2:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'bad':
        inner += f'<path d="M{cx-r*0.32:.1f},{cy-r*0.32:.1f} L{cx+r*0.32:.1f},{cy+r*0.32:.1f} M{cx+r*0.32:.1f},{cy-r*0.32:.1f} L{cx-r*0.32:.1f},{cy+r*0.32:.1f}" stroke="{INK}" stroke-width="{r*0.2:.1f}" fill="none" stroke-linecap="round"/>'
    else:
        inner += f'<path d="M{cx:.1f},{cy-r*0.45:.1f} V{cy+r*0.12:.1f}" stroke="{INK}" stroke-width="{r*0.2:.1f}" stroke-linecap="round"/><circle cx="{cx:.1f}" cy="{cy+r*0.42:.1f}" r="{r*0.11:.1f}" fill="{INK}"/>'
    return popg(k, cx, cy, inner)

# ---------------- score ----------------
def score_at(t):
    s = 0.0
    for at, pts in EVENTS:
        s += pts * ease((t - at) / 0.45)
    return int(round(s / 10.0)) * 10

def hi_at(t): return max(HI0, score_at(t))

# ---------------- room + cabinet ----------------
def room(t):
    g = ['<rect x="0" y="0" width="1080" height="1920" fill="url(#roomg)"/>']
    # rising light specks in the visible wall strips (each stays inside its strip)
    for side, x0 in ((0, 6), (1, 1026)):
        for k in range(9):
            sp = 60 + 13 * k
            y = 1900 - ((t * sp + k * 223 + side * 97) % 1880)
            x = x0 + 12 + ((k * 17 + side * 5) % 26)
            col = (MAG, CYAN, YEL)[k % 3]
            g.append(f'<circle cx="{x}" cy="{y:.1f}" r="4" fill="{col}" opacity="0.55"/>')
    return ''.join(g)

def side_band(x, t, flip):
    y0, y1, w = 60, 1872, 40
    g = [f'<rect x="{x}" y="{y0}" width="{w}" height="{y1-y0}" rx="14" fill="#0C0824"/>']
    step = 58
    n = int((y1 - y0 - 40) / step)
    for k in range(n):
        cy = y0 + 30 + k * step
        ph = (cy / 420.0 - t * 1.1 * (1 if not flip else 1)) % 1.0
        b = 0.22 + 0.78 * max(0.0, math.cos(ph * 2 * math.pi)) ** 6
        col = MAG if (k // 4) % 2 == 0 else CYAN
        d = f'M{x+9},{cy-9} L{x+w/2},{cy+7} L{x+w-9},{cy-9}'
        g.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" opacity="{b:.2f}"/>')
    g.append(f'<rect x="{x}" y="{y0}" width="{w}" height="{y1-y0}" rx="14" fill="none" stroke="#3A2C7A" stroke-width="3"/>')
    return ''.join(g)

def marquee(t):
    x0, y0, x1, y1 = 150, 52, 930, 252
    g = [f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="26" fill="url(#marqg)"/>',
         nrect(x0, y0, x1 - x0, y1 - y0, 26, CYAN, 6)]
    # chasing bulbs, inset rows
    for row, yy in enumerate((80, 224)):
        for k in range(19):
            bx = 186 + k * 39.3
            on = (int(t * 9) + (k if row == 0 else -k)) % 4 == 0
            col = YEL if on else '#5A3B8A'
            if on: g.append(f'<circle cx="{bx:.1f}" cy="{yy}" r="13" fill="{YEL}" opacity="0.25"/>')
            g.append(f'<circle cx="{bx:.1f}" cy="{yy}" r="7" fill="{col}"/>')
    fl = 1.0 if (int(t * 7) % 23) != 5 else 0.55   # rare neon flicker
    g.append(f'<g opacity="{fl:.2f}">' + NT(540, 152, 'SITE KEEPER', 'AMonoton', 82, MAG, 700, core='#FFD1EA') + '</g>')
    return ''.join(g)

def bezel():
    g = [f'<rect x="150" y="280" width="780" height="870" rx="46" fill="#07051A" stroke="#3B2B85" stroke-width="5"/>',
         f'<rect x="{SX0}" y="{SY0}" width="{SX1-SX0}" height="{SY1-SY0}" rx="58" fill="url(#crtg)"/>']
    return ''.join(g)

def screen_fx(t):
    g = [f'<g clip-path="url(#scrclip)">',
         f'<rect x="{SX0}" y="{SY0}" width="{SX1-SX0}" height="{SY1-SY0}" fill="url(#scan)" opacity="0.55"/>']
    g.append(f'<rect x="{SX0}" y="{SY0}" width="{SX1-SX0}" height="{SY1-SY0}" fill="url(#vign)"/>')
    g.append('</g>')
    g.append(f'<rect x="{SX0}" y="{SY0}" width="{SX1-SX0}" height="{SY1-SY0}" rx="58" fill="none" stroke="#000000" stroke-width="6" opacity="0.6"/>')
    return ''.join(g)

def control_panel(t):
    x0, y0, x1, y1 = 150, 1430, 930, 1660
    g = [f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="30" fill="url(#cpg)"/>',
         nrect(x0, y0, x1 - x0, y1 - y0, 30, MAG, 5, glow=0.8)]
    # joystick
    bx, by = 330, 1582
    g.append(f'<circle cx="{bx}" cy="{by}" r="58" fill="#0B0822" stroke="#4A3A99" stroke-width="5"/>')
    g.append(f'<circle cx="{bx}" cy="{by}" r="30" fill="#1D1650"/>')
    th = math.radians(20 * math.sin(t * 2.4) + 6 * math.sin(t * 5.3))
    L = 92
    tx, ty = bx + L * math.sin(th), by - L * math.cos(th)
    g.append(f'<path d="M{bx},{by} L{tx:.1f},{ty:.1f}" stroke="#C9C4E8" stroke-width="16" stroke-linecap="round"/>')
    g.append(f'<path d="M{bx},{by} L{tx:.1f},{ty:.1f}" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round" opacity="0.5"/>')
    g.append(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="38" fill="url(#ballg)"/>')
    g.append(f'<circle cx="{tx-11:.1f}" cy="{ty-12:.1f}" r="10" fill="#FFFFFF" opacity="0.55"/>')
    # player plate (text sits inside)
    g.append(f'<rect x="438" y="1478" width="104" height="54" rx="14" fill="#0B0822" stroke="{CYAN}" stroke-width="3"/>')
    g.append(TC(490, 1505, '1P', 'ABungee', 30, CYAN, 80))
    g.append(f'<rect x="438" y="1560" width="104" height="54" rx="14" fill="#0B0822" stroke="{DIM}" stroke-width="3"/>')
    g.append(TC(490, 1587, '2P', 'ABungee', 30, DIM, 80))
    # six buttons, lighting in a chase; the lit one presses down
    btns = [(625, 1508, MAG), (745, 1496, CYAN), (865, 1508, YEL), (625, 1606, LIME), (745, 1594, ORANGE), (865, 1606, PURP)]
    lit = int(t * 5) % 6; fr = (t * 5) % 1
    for j, (cx, cy, col) in enumerate(btns):
        on = j == lit
        dy = 4 if (on and fr < 0.5) else 0
        g.append(f'<circle cx="{cx}" cy="{cy+8}" r="38" fill="#05030F" opacity="0.7"/>')
        if on:
            g.append(f'<circle cx="{cx}" cy="{cy+dy}" r="44" fill="{col}" opacity="0.28"/>')
        g.append(f'<circle cx="{cx}" cy="{cy+dy}" r="36" fill="{col if on else hexmix(col, "#120B2E", 0.55)}"/>')
        g.append(f'<circle cx="{cx-10}" cy="{cy+dy-11}" r="10" fill="#FFFFFF" opacity="{0.6 if on else 0.25}"/>')
    return ''.join(g)

def led_strip(t):
    g = [f'<rect x="170" y="1680" width="740" height="34" rx="17" fill="#0B0822" stroke="#3B2B85" stroke-width="4"/>']
    cols = [MAG, CYAN, YEL, LIME]
    for k in range(19):
        cx = 192 + k * 38.6
        ph = (k * 0.12 - t * 1.6) % 1.0
        b = 0.18 + 0.82 * max(0.0, math.cos(ph * 2 * math.pi)) ** 8
        g.append(f'<circle cx="{cx:.1f}" cy="1697" r="8" fill="{cols[(k // 2) % 4]}" opacity="{b:.2f}"/>')
    return ''.join(g)

def coin_door(t):
    g = [f'<rect x="340" y="1738" width="400" height="148" rx="18" fill="url(#doorg)" stroke="#5B5680" stroke-width="4"/>']
    for j, x in enumerate((372, 572)):
        g.append(f'<rect x="{x}" y="1756" width="136" height="112" rx="12" fill="#1A1730" stroke="#77729C" stroke-width="3"/>')
        on = (int(t * 2.5) + j) % 2 == 0
        g.append(f'<rect x="{x+18}" y="1770" width="100" height="44" rx="8" fill="{RED if on else "#5A1D2A"}"/>')
        if on: g.append(f'<rect x="{x+18}" y="1770" width="100" height="44" rx="8" fill="none" stroke="{RED}" stroke-width="10" opacity="0.25"/>')
        g.append(TC(x + 68, 1792, '25¢', 'ABungee', 28, '#FFF2F4' if on else '#C98A96', 84))
        g.append(f'<rect x="{x+60}" y="1826" width="16" height="32" rx="6" fill="#05030F" stroke="#9A95C0" stroke-width="2"/>')
    # speaker grilles with an animated equalizer, bars stay inside the grille
    for gx in (172, 758):
        g.append(f'<rect x="{gx}" y="1738" width="150" height="148" rx="18" fill="#0B0822" stroke="#3B2B85" stroke-width="4"/>')
        for k in range(6):
            bx = gx + 20 + k * 20
            hgt = 20 + 90 * abs(math.sin(t * (3.1 + k * 0.7) + k * 1.3 + gx))
            col = hexmix(LIME, MAG, k / 5)
            g.append(f'<rect x="{bx}" y="{1866-hgt:.1f}" width="12" height="{hgt:.1f}" rx="5" fill="{col}" opacity="0.85"/>')
    return ''.join(g)

def cabinet(t):
    g = ['<rect x="60" y="30" width="960" height="1870" rx="34" fill="url(#cabg)"/>',
         nrect(60, 30, 960, 1870, 34, MAG, 6, glow=0.9),
         side_band(72, t, False), side_band(968, t, True),
         marquee(t), bezel(), control_panel(t), led_strip(t), coin_door(t)]
    # floor strip under the cabinet
    g.append('<rect x="0" y="1904" width="1080" height="16" fill="#05030F"/>')
    for k in range(14):
        x = ((k * 90 + t * 160) % 1260) - 90
        g.append(f'<rect x="{x:.1f}" y="1909" width="50" height="6" rx="3" fill="{CYAN}" opacity="0.6"/>')
    return ''.join(g)

# ---------------- in-screen HUD ----------------
def hud(t, i):
    g = []
    sc = score_at(t); hi = hi_at(t)
    g.append(T(CX0, 374, '1UP', 'ABungee', 30, MAG, 'start'))
    g.append(T(CX0 + 82, 374, f'{sc:06d}', 'AOrbit', 34, WHITE, 'start'))
    newhi = sc > HI0
    hcol = YEL if newhi and int(t * 6) % 2 == 0 else CYAN
    g.append(T(CX1 - 174, 374, f'{hi:06d}', 'AOrbit', 34, WHITE, 'start'))
    g.append(T(CX1 - 190, 374, 'HI', 'ABungee', 30, hcol, 'end'))
    fit(f'{sc:06d}', 'AOrbit', 34, 174); fit(f'{hi:06d}', 'AOrbit', 34, 174)
    return ''.join(g)

def stage_pill(i, lt):
    k = pop(lt, 0.05, 0.35)
    text = STAGES[i]; col = STAGE_COL[i]
    blink = 1.0
    if i == 0: blink = 0.45 + 0.55 * (1 if int(lt * 3) % 2 == 0 else 0)
    w = chip_w(text, 32)
    assert w <= CX1 - CX0, text
    return f'<g opacity="{blink:.2f}">' + popg(k, 540, 436, chip(540, 436, text, col, 32, h=62)) + '</g>'

# ---------------- caption card ----------------
def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

def caption(lines, lt, size=44, hl=MAG):
    k = pop(lt, 0.1, 0.4)
    if k <= 0: return ''
    x0, x1 = 150, 930
    g = [f'<rect x="{x0}" y="{CAP_Y0}" width="{x1-x0}" height="{CAP_Y1-CAP_Y0}" rx="30" fill="#FFF8FC"/>',
         nrect(x0, CAP_Y0, x1 - x0, CAP_Y1 - CAP_Y0, 30, CYAN, 5, glow=0.9),
         f'<rect x="{x0+16}" y="{CAP_Y0+16}" width="{x1-x0-32}" height="{CAP_Y1-CAP_Y0-32}" rx="20" fill="none" stroke="#E7DDF5" stroke-width="3"/>']
    n = len(lines); lh = size * 1.3
    cy = (CAP_Y0 + CAP_Y1) / 2
    for j, parts in enumerate(lines):
        total = sum(tw(p, 'AMontXB', size) for p, h in parts)
        assert total <= x1 - x0 - 90, f'caption too wide: {parts} {total:.0f}'
        y = cy + (j - (n - 1) / 2) * lh + size * 0.36
        spans = ''.join(f'<tspan fill="{"#D4157A" if h else INK}">{esc(p)}</tspan>' for p, h in parts)
        g.append(f'<text x="540" y="{y:.1f}" font-family="AMontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    off = 24 * (1 - k)
    return f'<g opacity="{clamp(k*1.5):.2f}" transform="translate(0,{off:.1f})">' + ''.join(g) + '</g>'

CAPTIONS = [
    [cap('5 quick monthly chores keep'), cap('your website *in the game*.')],
    [cap('Leave a site alone for 2 years:'), cap('old plugins, a dead form,'), cap('*broken links*.')],
    [cap('*Level 1:* update your site'), cap('and its plugins every month.')],
    [cap('*Level 2:* send yourself a test'), cap('message. Did it land?')],
    [cap('*Level 3:* check renewal dates'), cap('and turn on auto-renew.')],
    [cap('*Bonus:* fix broken links and'), cap('swap in a fresh photo.')],
    None,
]

# ---------------- screen scenes ----------------
def spanel(x, y, w, h, col, r=24, glow=0.7):
    return nrect(x, y, w, h, r, col, 4, fill=PANEL, glow=glow)

def scene1(lt, t):
    g = []
    k1 = pop(lt, 0.0, 0.4); k2 = pop(lt, 0.2, 0.45); k3 = pop(lt, 0.35, 0.45)
    g.append(f'<g opacity="{k1:.2f}">' + NT(540, 532, 'YOUR WEBSITE:', 'AOrbit', 40, CYAN, 600) + '</g>')
    g.append(popg(k2, 540, 630, NT(540, 630, 'KEEP THE', 'ABungee', 96, YEL, 640, core='#FFF6C2')))
    g.append(popg(k3, 540, 748, NT(540, 748, 'HIGH SCORE', 'ABungee', 96, MAG, 640, core='#FFD1EA')))
    # five chores as icon tiles, lighting in turn
    kinds = [('gear', LIME), ('mail', YEL), ('cal', ORANGE), ('link', CYAN), ('photo', MAG)]
    for j, (kd, col) in enumerate(kinds):
        kk = pop(lt, 0.55 + 0.1 * j, 0.35)
        cx = 262 + j * 139
        lit = int(lt * 3.2) % 5 == j
        inner = (nrect(cx - 52, 872 - 52, 104, 104, 22, col, 4, fill=PANEL, glow=1.0 if lit else 0.4)
                 + icon(kd, cx, 872, 52, col, 5, glow=1.0 if lit else 0.5, rot=lt * 60 if kd == 'gear' else 0))
        g.append(popg(kk, cx, 872, inner))
    kp = pop(lt, 1.1, 0.3)
    bl = 1.0 if int(lt * 2.5) % 2 == 0 else 0.25
    g.append(f'<g opacity="{kp*bl:.2f}">' + NT(540, 1010, 'PRESS START', 'ABungee', 44, WHITE, 600, glow=0.7) + '</g>')
    return ''.join(g)

GO_ROWS = [('gear', 'Plugins', '14 updates waiting', 'warn'),
           ('mail', 'Contact form', 'not sending', 'bad'),
           ('link', 'Order online', 'page not found', 'bad')]

def site_header(x, y, w, col):
    """Browser bar with three dots and an example URL."""
    g = [f'<circle cx="{x+30}" cy="{y+30}" r="8" fill="{RED}"/><circle cx="{x+56}" cy="{y+30}" r="8" fill="{YEL}"/><circle cx="{x+82}" cy="{y+30}" r="8" fill="{LIME}"/>']
    g.append(f'<rect x="{x+108}" y="{y+12}" width="{w-128}" height="36" rx="18" fill="#0B0822" stroke="{col}" stroke-width="2"/>')
    g.append(TC(x + 108 + (w - 128) / 2, y + 30, 'bluebirdbakery.com (example)', 'AMontBold', 24, DIM, w - 160))
    return ''.join(g)

def scene2(lt, t):
    g = []
    x, y, w, h = CX0 + 6, 486, CX1 - CX0 - 12, 430
    kb = pop(lt, 0.0, 0.4)
    inner = [spanel(x, y, w, h, DIM, glow=0.4), site_header(x, y, w, DIM)]
    inner.append(f'<path d="M{x},{y+62} H{x+w}" stroke="{DIM}" stroke-width="2" opacity="0.6"/>')
    rh = 84
    for j, (kd, name, state, st) in enumerate(GO_ROWS):
        ry = y + 84 + j * (rh + 14)
        kr = pop(lt, 0.45 + 0.4 * j, 0.35)
        col = ORANGE if st == 'warn' else RED
        inner.append(f'<rect x="{x+20}" y="{ry}" width="{w-40}" height="{rh}" rx="16" fill="{PANEL2}" stroke="{hexmix(DIM, col, kr)}" stroke-width="3"/>')
        inner.append(icon(kd, x + 66, ry + rh / 2, 40, hexmix(DIM, col, kr), 4, 0.3))
        inner.append(TC(x + 108, ry + 28, name, 'AMontXB', 30, WHITE, 340, 'start'))
        inner.append(TC(x + 108, ry + 60, state, 'AMontBold', 26, hexmix(DIM, col, kr), 360, 'start'))
        inner.append(status_dot(x + w - 66, ry + rh / 2, 24, st, kr))
    inner.append(TC(x + w / 2, y + h - 28, '© 2024', 'AOrbitM', 26, DIM, 200))
    g.append(f'<g opacity="{kb:.2f}">' + ''.join(inner) + '</g>')
    kg = pop(lt, 1.75, 0.45)
    fl = 1.0 if lt < 1.75 or int(lt * 5) % 3 else 0.6
    g.append(f'<g opacity="{fl:.2f}">' + popg(kg, 540, 984, NT(540, 984, 'GAME OVER', 'ABungee', 100, RED, 640, core='#FFD6DA')) + '</g>')
    kc = pop(lt, 2.3, 0.3)
    cnt = max(0, 9 - int(max(0, lt - 2.3) * 2.2))
    g.append(f'<g opacity="{kc:.2f}">' + NT(540, 1068, f'CONTINUE? {cnt}', 'AOrbit', 34, CYAN, 500, glow=0.6) + '</g>')
    return ''.join(g)

UPD_ROWS = [('Site software', '6.1 to 6.7'), ('Contact form plugin', '3.2 to 3.4'), ('Gallery plugin', '2.0 to 2.5'), ('Theme', '1.8 to 2.1')]

def scene3(lt, t):
    g = []
    x, y, w = CX0 + 6, 512, CX1 - CX0 - 12
    rh, gap = 112, 16
    kh = pop(lt, 0.0, 0.35)
    g.append(f'<g opacity="{kh:.2f}">' + icon('gear', x + 34, y + 2, 46, LIME, 5, 0.8, rot=lt * 90) +
             TC(x + 72, y + 2, 'Updates available: 4', 'AMontXB', 34, WHITE, 520, 'start') + '</g>')
    for j, (name, ver) in enumerate(UPD_ROWS):
        ry = y + 40 + j * (rh + gap)
        kr = pop(lt, 0.15 + 0.08 * j, 0.35)
        done_at = EVENTS[j][0] - SCENES[2][0]
        start = done_at - 0.75
        p = clamp((lt - start) / 0.75)
        done = lt >= done_at
        col = LIME if done else CYAN
        inner = [spanel(x, ry, w, rh, col, 20, glow=0.8 if done else 0.4)]
        inner.append(TC(x + 28, ry + 30, name, 'AMontXB', 30, WHITE, 400, 'start'))
        inner.append(TC(x + 28, ry + 61, ver, 'AOrbitM', 24, DIM, 300, 'start'))
        bx0, bw = x + 28, w - 28 - 200
        inner.append(f'<rect x="{bx0}" y="{ry+80}" width="{bw}" height="16" rx="8" fill="#0B0822" stroke="#3B2B85" stroke-width="2"/>')
        if p > 0:
            inner.append(f'<rect x="{bx0+3}" y="{ry+83}" width="{(bw-6)*p:.1f}" height="10" rx="5" fill="{col}"/>')
        if done:
            kd = pop(lt, done_at, 0.3)
            inner.append(status_dot(x + w - 150, ry + rh / 2, 28, 'ok', kd))
            inner.append(f'<g opacity="{kd:.2f}">' + TC(x + w - 62, ry + rh / 2, '+500', 'ABungee', 26, YEL, 84) + '</g>')
        elif p > 0:
            inner.append(TC(x + w - 100, ry + rh / 2, f'{int(p*100)}%', 'AOrbit', 30, CYAN, 150))
        g.append(f'<g opacity="{kr:.2f}">' + ''.join(inner) + '</g>')
    return ''.join(g)

def typed(s, k): return s[:int(round(len(s) * clamp(k)))]

def scene4(lt, t):
    g = []
    x, w = CX0 + 6, CX1 - CX0 - 12
    fy, fh = 496, 280
    kf = pop(lt, 0.0, 0.35)
    f = [spanel(x, fy, w, fh, YEL, 24, 0.7)]
    f.append(icon('mail', x + 46, fy + 42, 40, YEL, 4, 0.7))
    f.append(TC(x + 82, fy + 42, 'Contact us', 'AMontXB', 32, WHITE, 400, 'start'))
    fields = [('Name', 'Test', 0.3, 0.6), ('Message', 'Just checking!', 0.7, 1.3)]
    for j, (lab, val, a, b) in enumerate(fields):
        fy2 = fy + 74 + j * 66
        f.append(TC(x + 30, fy2 + 26, lab, 'AMontBold', 26, DIM, 150, 'start'))
        f.append(f'<rect x="{x+170}" y="{fy2}" width="{w-200}" height="52" rx="12" fill="#0B0822" stroke="#3B2B85" stroke-width="3"/>')
        s = typed(val, (lt - a) / (b - a))
        cur = '|' if a <= lt <= b + 0.3 and int(lt * 6) % 2 == 0 else ''
        if s or cur:
            f.append(TC(x + 190, fy2 + 26, s + cur, 'AMontBold', 28, WHITE, w - 240, 'start'))
    press = 1.0 if 1.55 <= lt <= 1.75 else 0.0
    sent = lt >= 1.65
    bcol = LIME if sent else YEL
    btxt = 'SENT' if sent else 'SEND'
    bwid = 190; bx = x + w - 30 - bwid; by = fy + fh - 68
    f.append(f'<g transform="translate(0,{3*press:.1f})"><rect x="{bx}" y="{by}" width="{bwid}" height="52" rx="26" fill="{bcol}"/>' + TC(bx + bwid / 2, by + 26, btxt, 'ABungee', 30, INK, bwid - 40) + '</g>')
    g.append(f'<g opacity="{kf:.2f}">' + ''.join(f) + '</g>')
    # envelope zips across the gap between the form and the inbox (never touching either)
    gy = fy + fh + 40
    if 1.7 <= lt <= 2.4:
        u = ease((lt - 1.7) / 0.6)
        ex = lerp(x + 60, x + w - 60, u)
        op = clamp(min((lt - 1.7) / 0.1, (2.4 - lt) / 0.12))
        g.append(f'<g opacity="{op:.2f}">' + icon('mail', ex, gy, 46, YEL, 4, 1.0) + '</g>')
        for q in range(1, 4):
            tx = ex - q * 34
            if tx > x + 20:
                g.append(f'<path d="M{tx-12:.1f},{gy} H{tx+6:.1f}" stroke="{YEL}" stroke-width="4" stroke-linecap="round" opacity="{0.6/q*op:.2f}"/>')
    iy, ih = fy + fh + 80, 214
    ki = pop(lt, 0.1, 0.35)
    ib = [spanel(x, iy, w, ih, CYAN, 24, 0.6)]
    ib.append(TC(x + 30, iy + 38, 'Your inbox', 'AMontXB', 32, WHITE, 300, 'start'))
    nk = pop(lt, 2.35, 0.4)
    if nk > 0:
        ry = iy + 74
        row = (f'<rect x="{x+20}" y="{ry}" width="{w-40}" height="116" rx="16" fill="{PANEL2}" stroke="{LIME}" stroke-width="3"/>'
               + icon('mail', x + 72, ry + 58, 44, LIME, 4, 0.6)
               + TC(x + 120, ry + 40, 'Website form: Test', 'AMontXB', 28, WHITE, 340, 'start')
               + TC(x + 120, ry + 78, 'Just checking!', 'AMontBold', 26, DIM, 300, 'start')
               + status_dot(x + w - 70, ry + 58, 28, 'ok', pop(lt, 2.55, 0.3)))
        ib.append(f'<g opacity="{clamp(nk*1.4):.2f}" transform="translate({30*(1-nk):.1f},0)">' + row + '</g>')
    else:
        ib.append(TC(x + w / 2, iy + 132, 'waiting...', 'AOrbitM', 28, DIM, 300))
    g.append(f'<g opacity="{ki:.2f}">' + ''.join(ib) + '</g>')
    return ''.join(g)

REN_ROWS = [('globe', 'Domain name', 'Renews in 12 days', CYAN), ('server', 'Hosting plan', 'Renews in 30 days', MAG), ('puzzle', 'Paid plugins', 'Renew in 45 days', YEL)]

def toggle(cx, cy, k):
    w, h = 108, 56
    col = hexmix('#3B2B85', LIME, k)
    kx = lerp(cx - w / 2 + h / 2, cx + w / 2 - h / 2, ease(k))
    return (f'<rect x="{cx-w/2:.1f}" y="{cy-h/2:.1f}" width="{w}" height="{h}" rx="{h/2}" fill="{col}"/>'
            f'<circle cx="{kx:.1f}" cy="{cy:.1f}" r="{h/2-7}" fill="#FFFFFF"/>')

def scene5(lt, t):
    g = []
    x, w = CX0 + 6, CX1 - CX0 - 12
    y0 = 506
    kh = pop(lt, 0.0, 0.35)
    g.append(f'<g opacity="{kh:.2f}">' + icon('cal', x + 30, y0 + 6, 40, ORANGE, 4, 0.8) +
             TC(x + 66, y0 + 6, 'Renewal dates', 'AMontXB', 34, WHITE, 400, 'start') +
             TC(x + w - 8, y0 + 6, 'AUTO-RENEW', 'ABungee', 24, LIME, 200, 'end') + '</g>')
    rh, gap = 136, 18
    for j, (kd, name, sub, col) in enumerate(REN_ROWS):
        ry = y0 + 46 + j * (rh + gap)
        kr = pop(lt, 0.15 + 0.1 * j, 0.35)
        on_at = EVENTS[5 + j][0] - SCENES[4][0]
        kt = clamp((lt - on_at + 0.25) / 0.25)
        inner = [spanel(x, ry, w, rh, col, 22, 0.5 + 0.4 * kt)]
        inner.append(f'<circle cx="{x+70}" cy="{ry+rh/2}" r="44" fill="{PANEL2}"/>')
        inner.append(icon(kd, x + 70, ry + rh / 2, 50, col, 4, 0.7))
        inner.append(TC(x + 136, ry + 46, name, 'AMontXB', 32, WHITE, 300, 'start'))
        inner.append(TC(x + 136, ry + 90, sub, 'AMontBold', 26, DIM, 300, 'start'))
        inner.append(toggle(x + w - 84, ry + rh / 2, kt))
        g.append(f'<g opacity="{kr:.2f}">' + ''.join(inner) + '</g>')
    # reminder bell rings once all three are on
    kb = pop(lt, 2.4, 0.35)
    wob = 12 * math.sin(lt * 18) * math.exp(-max(0, lt - 2.4) * 2.5) if lt > 2.4 else 0
    yb = y0 + 46 + 3 * (rh + gap) + 10
    g.append(f'<g opacity="{kb:.2f}"><g transform="rotate({wob:.1f} {x+30} {yb})">' + icon('bell', x + 30, yb, 40, YEL, 4, 0.8) + '</g>'
             + TC(x + 66, yb, 'Reminder set: 2 weeks before', 'AMontBold', 28, YEL, 540, 'start') + '</g>')
    return ''.join(g)

def cupcake(cx, cy, s, fresh):
    """Simple vector cupcake 'photo' subject; desaturated when old."""
    wrap = '#E86AA8' if fresh else '#7A7488'; wrapd = '#B8407C' if fresh else '#5C576A'
    fro = '#FFF3F8' if fresh else '#B9B4C4'; fro2 = '#FFC6DF' if fresh else '#9F9AAD'
    cher = '#FF3355' if fresh else '#8A6A72'
    g = [f'<path d="M{cx-60*s:.1f},{cy:.1f} L{cx+60*s:.1f},{cy:.1f} L{cx+44*s:.1f},{cy+78*s:.1f} L{cx-44*s:.1f},{cy+78*s:.1f} Z" fill="{wrap}"/>']
    for k in range(-2, 3):
        g.append(f'<path d="M{cx+k*22*s:.1f},{cy:.1f} L{cx+k*16*s:.1f},{cy+78*s:.1f}" stroke="{wrapd}" stroke-width="{5*s:.1f}"/>')
    g.append(f'<ellipse cx="{cx:.1f}" cy="{cy-4*s:.1f}" rx="{70*s:.1f}" ry="{26*s:.1f}" fill="{fro2}"/>')
    g.append(f'<ellipse cx="{cx:.1f}" cy="{cy-26*s:.1f}" rx="{54*s:.1f}" ry="{24*s:.1f}" fill="{fro}"/>')
    g.append(f'<ellipse cx="{cx:.1f}" cy="{cy-48*s:.1f}" rx="{34*s:.1f}" ry="{18*s:.1f}" fill="{fro2}"/>')
    g.append(f'<circle cx="{cx+4*s:.1f}" cy="{cy-70*s:.1f}" r="{13*s:.1f}" fill="{cher}"/>')
    if fresh:
        for k, (dx, dy, c) in enumerate(((-30, -20, YEL), (18, -36, CYAN), (34, -12, LIME), (-14, -44, MAG))):
            g.append(f'<rect x="{cx+dx*s:.1f}" y="{cy+dy*s:.1f}" width="{10*s:.1f}" height="{4*s:.1f}" rx="2" fill="{c}" transform="rotate({k*40} {cx+dx*s:.1f} {cy+dy*s:.1f})"/>')
    return ''.join(g)

LINKS = [('Menu', 'ok'), ('Order online', 'fix'), ('Hours', 'ok')]

def scene6(lt, t):
    g = []
    x, w = CX0 + 6, CX1 - CX0 - 12
    # link check panel
    py, ph = 500, 210
    kp = pop(lt, 0.0, 0.35)
    p = [spanel(x, py, w, ph, CYAN, 24, 0.6)]
    p.append(icon('link', x + 40, py + 40, 40, CYAN, 4, 0.7))
    p.append(TC(x + 78, py + 40, 'Link check', 'AMontXB', 32, WHITE, 300, 'start'))
    fix_at = EVENTS[8][0] - SCENES[5][0]
    cw = [chip_w(n, 26, 'AMontXB', 16) + 44 for n, _ in LINKS]
    gapc = (w - 40 - sum(cw)) / 2
    assert gapc >= 14, cw
    cx = x + 20
    scan = clamp((lt - 0.3) / 0.9)
    for j, (name, st) in enumerate(LINKS):
        cwj = cw[j]
        chk = scan * 3 > j + 0.5
        if st == 'ok' or not chk:
            col = LIME if chk else DIM; kind = 'ok' if chk else None
        else:
            col = LIME if lt >= fix_at else RED; kind = 'ok' if lt >= fix_at else 'bad'
        cy = py + 138
        p.append(f'<rect x="{cx:.1f}" y="{cy-36}" width="{cwj:.1f}" height="72" rx="36" fill="{PANEL2}" stroke="{col}" stroke-width="4"/>')
        p.append(TC(cx + 16, cy, name, 'AMontXB', 26, WHITE, cwj - 59, 'start'))
        if kind:
            p.append(status_dot(cx + cwj - 27, cy, 17, kind, 1.0))
        cx += cwj + gapc
    g.append(f'<g opacity="{kp:.2f}">' + ''.join(p) + '</g>')
    if 0 < lt - fix_at < 0.9:
        kf = pop(lt, fix_at, 0.3)
        g.append(f'<g opacity="{kf*clamp((fix_at+0.9-lt)/0.2):.2f}">' + TC(x + w - 100, py + 40, '+2250', 'ABungee', 28, YEL, 160) + '</g>')
    # photo swap panel
    fy, fh = py + ph + 22, 350
    kq = pop(lt, 0.2, 0.35)
    q = [spanel(x, fy, w, fh, MAG, 24, 0.6)]
    q.append(icon('photo', x + 40, fy + 40, 40, MAG, 4, 0.7))
    q.append(TC(x + 78, fy + 40, 'Homepage photo', 'AMontXB', 32, WHITE, 360, 'start'))
    sw_at = EVENTS[9][0] - SCENES[5][0]
    u = ease((lt - (sw_at - 0.45)) / 0.45)
    # photo window (clipped), old slides out left, new slides in from right
    wx, wy, ww, wh = x + 30, fy + 80, w - 60, fh - 110
    q.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="16" fill="#0B0822"/>')
    q.append(f'<g clip-path="url(#photoclip)">')
    for fresh, op in ((False, 1 - u), (True, u)):
        if op > 0.001:
            bgc = 'url(#freshg)' if fresh else '#4A4658'
            q.append(f'<g opacity="{op:.3f}"><rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" fill="{bgc}"/>'
                     + cupcake(wx + ww * 0.6, wy + wh / 2 + 12, 1.0, fresh)
                     + chip(wx + 24 + chip_w('THIS MONTH' if fresh else '2023', 24, 'ABungee', 18) / 2, wy + 38,
                            'THIS MONTH' if fresh else '2023', LIME if fresh else '#8E8A9C', 24, 'ABungee', 18, h=44) + '</g>')
    q.append('</g>')
    q.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="16" fill="none" stroke="{MAG}" stroke-width="3"/>')
    g.append(f'<g opacity="{kq:.2f}">' + ''.join(q) + '</g>')
    if 0 < lt - sw_at < 0.9:
        kf = pop(lt, sw_at, 0.3)
        g.append(f'<g opacity="{kf*clamp((sw_at+0.9-lt)/0.2):.2f}">' + TC(x + w - 100, fy + 40, '+2250', 'ABungee', 28, YEL, 160) + '</g>')
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    k = ease(lt / 0.5)
    lw = 560; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{512 - 16*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.3, 0.45)
    g.append(f'<g opacity="{hk:.2f}">' + TC(540, 790, 'Want a hand keeping', 'AMontXB', 50, WHITE, 640)
             + NT(540, 856, 'your site in the game?', 'AMontXB', 50, YEL, 640, glow=0.6, core='#FFF3A8') + '</g>')
    kw = pop(lt, 0.6, 0.4)
    g.append(f'<g opacity="{kw:.2f}">' + NT(540, 960, 'thirdhandai.com', 'AOrbit', 36, CYAN, 600, glow=0.6) + '</g>')
    # sparkles in the screen corners
    for j, (sx, sy, c) in enumerate(((250, 1050, MAG), (830, 1050, LIME), (250, 500, CYAN), (830, 500, YEL))):
        r = 14 * (0.55 + 0.45 * math.sin(t * 6 + j * 1.7))
        pts = ' '.join(f'{sx + (r if q % 2 == 0 else r*0.32)*math.cos(math.radians(-90+45*q)):.1f},{sy + (r if q % 2 == 0 else r*0.32)*math.sin(math.radians(-90+45*q)):.1f}' for q in range(8))
        g.append(f'<polygon points="{pts}" fill="{c}" opacity="{k:.2f}"/>')
    return ''.join(g)

def cta_button(lt, t):
    bk = pop(lt, 0.5, 0.4)
    if bk <= 0: return ''
    pul = 1 + 0.025 * math.sin(t * 5)
    fit('Send me a DM', 'AMontXB', 60, 560)
    cy = (CAP_Y0 + CAP_Y1) / 2
    return (f'<g opacity="{clamp(bk*1.5):.2f}" transform="translate(540,{cy}) scale({pul*(0.9+0.1*back(bk)):.3f})">'
            f'<rect x="-340" y="-78" width="680" height="156" rx="78" fill="{YEL}" opacity="0.25"/>'
            f'<rect x="-330" y="-70" width="660" height="140" rx="70" fill="{YEL}"/>'
            f'<rect x="-330" y="-70" width="660" height="140" rx="70" fill="none" stroke="#FFFFFF" stroke-width="4" opacity="0.7"/>'
            + T(0, 22, 'Send me a DM', 'AMontXB', 60, INK) + '</g>')

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def defs():
    d = ['<defs>',
         '<linearGradient id="roomg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1A0F3D"/><stop offset="1" stop-color="#07041A"/></linearGradient>',
         '<linearGradient id="cabg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1B1145"/><stop offset="0.5" stop-color="#2A1B66"/><stop offset="1" stop-color="#1B1145"/></linearGradient>',
         '<linearGradient id="marqg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3A1070"/><stop offset="1" stop-color="#1E0B45"/></linearGradient>',
         '<radialGradient id="crtg" cx="0.5" cy="0.45" r="0.75"><stop offset="0" stop-color="#1A1550"/><stop offset="0.7" stop-color="#0E0B30"/><stop offset="1" stop-color="#050414"/></radialGradient>',
         '<radialGradient id="vign" cx="0.5" cy="0.5" r="0.72"><stop offset="0.7" stop-color="#000000" stop-opacity="0"/><stop offset="1" stop-color="#000000" stop-opacity="0.45"/></radialGradient>',
         '<linearGradient id="cpg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#33237A"/><stop offset="1" stop-color="#1B1246"/></linearGradient>',
         '<linearGradient id="doorg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4A4566"/><stop offset="1" stop-color="#2C2844"/></linearGradient>',
         f'<radialGradient id="ballg" cx="0.38" cy="0.32" r="0.75"><stop offset="0" stop-color="#FF9BCF"/><stop offset="0.55" stop-color="{MAG}"/><stop offset="1" stop-color="#A1125E"/></radialGradient>',
         '<linearGradient id="freshg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#5B2A9C"/><stop offset="1" stop-color="#1F6FB8"/></linearGradient>',
         '<pattern id="scan" x="0" y="0" width="8" height="5" patternUnits="userSpaceOnUse"><rect x="0" y="3" width="8" height="2" fill="#000000" opacity="0.35"/></pattern>',
         f'<clipPath id="scrclip"><rect x="{SX0}" y="{SY0}" width="{SX1-SX0}" height="{SY1-SY0}" rx="58"/></clipPath>']
    x, w = CX0 + 6, CX1 - CX0 - 12
    fy = 500 + 210 + 22
    d.append(f'<clipPath id="photoclip"><rect x="{x+30}" y="{fy+80}" width="{w-60}" height="{350-110}" rx="16"/></clipPath>')
    d.append('</defs>')
    return ''.join(d)
DEFS = defs()

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS,
             room(t), cabinet(t)]
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    ao = clamp(1 - 2 * a) if prev is not None else 0.0
    ai = clamp(2 * a - 1) if prev is not None else 1.0
    parts.append('<g clip-path="url(#scrclip)">')
    parts.append(hud(t, i))
    if prev is not None and ao > 0:
        lp = t - SCENES[prev][0]
        parts.append(f'<g opacity="{ao:.3f}">{stage_pill(prev, lp)}{SCENE_FN[prev](lp, t)}</g>')
    if ai > 0:
        parts.append(f'<g opacity="{ai:.3f}">{stage_pill(i, t - s)}{SCENE_FN[i](t - s, t)}</g>')
    parts.append('</g>')
    parts.append(screen_fx(t))
    # caption card (cross-dips with the scene)
    if prev is not None and ao > 0 and CAPTIONS[prev]:
        parts.append(f'<g opacity="{ao:.3f}">{caption(CAPTIONS[prev], 10)}</g>')
    if ai > 0:
        if CAPTIONS[i]: parts.append(f'<g opacity="{ai:.3f}">{caption(CAPTIONS[i], t - s)}</g>')
        else: parts.append(f'<g opacity="{ai:.3f}">{cta_button(t - s, t)}</g>')
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    out = os.path.join(FRAMEDIR, f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return n

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        outdir = os.environ.get('STILLDIR', HERE)
        os.makedirs(outdir, exist_ok=True)
        for tt in [float(x) for x in sys.argv[2:]]:
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=frame_svg(tt).encode(), check=True)
        sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        for n in range(int(round(DUR * FPS))):
            frame_svg(n / FPS)
        print('all frames build'); sys.exit()
    os.makedirs(FRAMEDIR, exist_ok=True)
    N = int(round(DUR * FPS))
    with Pool(os.cpu_count() or 4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
