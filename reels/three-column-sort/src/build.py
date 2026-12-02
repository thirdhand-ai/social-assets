#!/usr/bin/env python3
"""Third Hand AI reel: "The 3-column sort" (sticky-note whiteboard).
A made-up mobile dog groomer rewrites the same sticky notes every week. Then the notes get sorted into
AI can draft it / Automate it / Only you, and the board clears down to the work that needs the owner.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts: made by fonts.py."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from people import figure

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#1E2233'; WHITE = '#FFFFFF'; BLUE = '#2A73D9'; BLUED = '#1D5BB5'; GREEN = '#1A845C'; GREENL = '#2BB37D'
PURP = '#7A4FD6'; RED = '#E5484D'; GOLD = '#FFC72C'; WALL = '#E8F0FC'; WALL2 = '#D6E4F8'
FLOOR = '#D9A66B'; FLOOR2 = '#C58F55'; ALU = '#C7CCD6'; ALU2 = '#9EA5B3'; BOARD = '#FBFCFE'
YELN = '#FFE45C'; PINK = '#FF9EC0'; MINT = '#8EE6B0'; SKY = '#8FD0FF'; ORNG = '#FFB55E'

SCENES = [(0.0, 3.0), (3.0, 6.5), (6.5, 10.0), (10.0, 13.5), (13.5, 17.5), (17.5, 21.0), (21.0, 24.5)]
DUR = SCENES[-1][1]
FADE = 0.4
LABELS = ['MONDAY', 'MONDAY, 8 AM', None, 'THE SORT', 'SORTING', 'CLEARED', 'YOUR TURN']

BX0, BY0, BX1, BY1 = 40, 240, 1040, 1120      # board outer
FR = 22                                        # frame thickness
IX0, IY0, IX1, IY1 = BX0 + FR, BY0 + FR, BX1 - FR, BY1 - FR
COLX = [IX0 + (IX1 - IX0) * (k + 0.5) / 3 for k in range(3)]
DIVX = [IX0 + (IX1 - IX0) * k / 3 for k in (1, 2)]
CAP_Y0, CAP_Y1 = 1140, 1320
FEET = 1806
TICK_Y = 1846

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
def easeio(x): x = clamp(x); return x * x * (3 - 2 * x)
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

def popg(k, cx, cy, inner):
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k * 1.6):.2f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

def draw_path(d, color, width, k, length, extra=''):
    """Marker stroke that draws on as k goes 0 -> 1."""
    if k <= 0: return ''
    off = length * (1 - clamp(k))
    return (f'<path d="{d}" stroke="{color}" stroke-width="{width}" fill="none" stroke-linecap="round" stroke-linejoin="round" '
            f'stroke-dasharray="{length:.0f}" stroke-dashoffset="{off:.1f}" {extra}/>')

# ---------------- icons (48x48 box centred on 0,0) ----------------
def icon(kind, x, y, s=1.0, c=INK, w=5):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round">'
    if kind == 'bell':
        g += ('<path d="M-16,10 C-16,-6 -14,-18 0,-18 C14,-18 16,-6 16,10 L20,16 L-20,16 Z"/>'
              '<path d="M-5,21 Q0,26 5,21"/><path d="M0,-18 V-23"/>')
    elif kind == 'chat':
        g += '<path d="M-20,-16 H20 Q24,-16 24,-12 V8 Q24,12 20,12 H-2 L-12,21 L-11,12 H-20 Q-24,12 -24,8 V-12 Q-24,-16 -20,-16 Z"/><path d="M-11,-2 h0.1 M0,-2 h0.1 M11,-2 h0.1" stroke-width="7"/>'
    elif kind == 'dollar':
        g += '<circle cx="0" cy="0" r="22"/><path d="M8,-9 Q4,-13 -2,-12 Q-10,-11 -9,-5 Q-8,0 0,1 Q9,2 9,7 Q9,13 0,13 Q-6,13 -10,9"/><path d="M0,-18 V-13 M0,13 V18"/>'
    elif kind == 'camera':
        g += '<rect x="-22" y="-14" width="44" height="32" rx="7"/><path d="M-9,-14 L-5,-21 H5 L9,-14"/><circle cx="0" cy="2" r="9"/>'
    elif kind == 'star':
        pts = ' '.join(f'{22*math.cos(math.radians(-90+36*k))*(1 if k%2==0 else 0.45):.1f},{22*math.sin(math.radians(-90+36*k))*(1 if k%2==0 else 0.45)+2:.1f}' for k in range(10))
        g += f'<polygon points="{pts}"/>'
    elif kind == 'mail':
        g += '<rect x="-22" y="-15" width="44" height="30" rx="5"/><path d="M-20,-12 L0,3 L20,-12"/>'
    elif kind == 'check':
        g += '<path d="M-14,0 l9,10 l19,-20"/>'
    elif kind == 'pencil':
        g += '<path d="M-16,16 L-14,6 L10,-18 L18,-10 L-6,14 Z"/><path d="M5,-13 L13,-5"/>'
    elif kind == 'loop':
        g += '<path d="M16,-6 A17,17 0 1 0 14,10"/><path d="M18,-18 L17,-5 L5,-7"/>'
    elif kind == 'heart':
        g += '<path d="M0,18 C-26,2 -24,-18 -10,-18 C-4,-18 -1,-13 0,-10 C1,-13 4,-18 10,-18 C24,-18 26,2 0,18 Z"/>'
    elif kind == 'paw':
        g += ('<ellipse cx="0" cy="8" rx="11" ry="9"/><circle cx="-14" cy="-6" r="5"/><circle cx="-5" cy="-15" r="5"/>'
              '<circle cx="5" cy="-15" r="5"/><circle cx="14" cy="-6" r="5"/>')
    return g + '</g>'

# ---------------- sticky notes ----------------
NOTES = {
    # key: (lines, color, column)  column 0 = AI can draft it, 1 = Automate it, 2 = Only you
    'A': (['Send', 'appointment', 'reminders'], YELN, 1),
    'B': (['Answer', '"are you', 'open?" texts'], SKY, 1),
    'C': (['Chase', 'unpaid', 'invoices'], MINT, 1),
    'D': (['Write the', 'Instagram', 'post'], PINK, 0),
    'E': (['Ask happy', 'clients for', 'reviews'], ORNG, 0),
    'F': (['Draft the', 'monthly', 'email'], SKY, 0),
    'G': (["Groom", "today's dogs"], MINT, 2),
    'H': (['Call the', 'upset client'], YELN, 2),
    'I': (['Set new', 'prices'], PINK, 2),
}
GRID_ORDER = ['A', 'D', 'G', 'B', 'H', 'E', 'I', 'C', 'F']
GRID_COLORS = {'A': YELN, 'D': PINK, 'G': MINT, 'B': SKY, 'H': YELN, 'E': ORNG, 'I': PINK, 'C': MINT, 'F': SKY}
ROTS = [-2.5, 2.0, -1.5, 1.5, -2.0, 2.5, 2.0, -1.0, -2.5]

def note(cx, cy, w, h, color, lines, rot=0.0, size=36, font='WKalam', check=0.0, icon_kind=None, lh=None):
    lh = lh or size * 1.15
    g = [f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({rot:.2f})">',
         f'<rect x="{-w/2+5:.1f}" y="{-h/2+8:.1f}" width="{w-6:.1f}" height="{h-6:.1f}" rx="4" fill="#000000" opacity="0.16"/>',
         f'<path d="M{-w/2:.1f},{-h/2:.1f} H{w/2:.1f} V{h/2-18:.1f} Q{w/2-4:.1f},{h/2-4:.1f} {w/2-22:.1f},{h/2:.1f} H{-w/2:.1f} Z" fill="{color}" stroke="{hexmix(color, INK, 0.25)}" stroke-width="2.5"/>',
         f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w:.1f}" height="{h*0.16:.1f}" fill="{hexmix(color, INK, 0.08)}"/>']
    if icon_kind:
        g.append(icon(icon_kind, 0, 6, 1.55, INK, 4.5))
    else:
        n = len(lines)
        y0 = 6 - (n - 1) * lh / 2
        for j, ln in enumerate(lines):
            fit(ln, font, size, w - 34)
            g.append(T(0, y0 + j * lh + size * 0.34, ln, font, size, INK))
    if check > 0:
        # small marker tick inside the note's coloured top strip, clear of the writing
        d = f'M{w/2-52:.1f},{-h/2+16:.1f} l8,8 l17,-19'
        g.append(draw_path(d, GREEN, 7, check, 40))
    g.append('</g>')
    return ''.join(g)

def grid_pos(j):
    r, c = divmod(j, 3)
    return COLX[c], 488 + r * 236

def sorted_pos(key):
    col = NOTES[key][2]
    row = [k for k in 'DEFABCGHI' if NOTES[k][2] == col].index(key)
    return COLX[col], 528 + row * 206

# ---------------- background: wall, board, top band, floor ----------------
def bunting(t):
    g = ['<path d="M190,28 Q540,70 890,28" stroke="#8A7A66" stroke-width="4" fill="none"/>']
    cols = [BLUE, GOLD, GREENL, RED, PURP, BLUE, GOLD, GREENL]
    for k in range(8):
        u = (k + 0.5) / 8
        x = lerp(190, 890, u); y = 28 + 42 * 4 * u * (1 - u) * 1.0
        sw = 5 * math.sin(t * 2.6 + k * 0.9)
        g.append(f'<g transform="translate({x:.1f},{y:.1f}) rotate({sw:.2f})"><path d="M-24,0 L24,0 L0,44 Z" fill="{cols[k]}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/></g>')
    return ''.join(g)

def clock(t):
    cx, cy, r = 112, 140, 64
    g = [f'<circle cx="{cx}" cy="{cy+6}" r="{r}" fill="#000000" opacity="0.15"/>',
         f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{WHITE}" stroke="{INK}" stroke-width="7"/>']
    for k in range(12):
        a = math.radians(k * 30)
        g.append(f'<line x1="{cx+48*math.sin(a):.1f}" y1="{cy-48*math.cos(a):.1f}" x2="{cx+55*math.sin(a):.1f}" y2="{cy-55*math.cos(a):.1f}" stroke="{INK}" stroke-width="{4 if k%3 else 6}" stroke-linecap="round"/>')
    hr = math.radians(240 + t * 6); mn = math.radians(t * 48)
    sec = math.radians(math.floor(t * 2) * 12)
    g.append(f'<line x1="{cx}" y1="{cy}" x2="{cx+26*math.sin(hr):.1f}" y2="{cy-26*math.cos(hr):.1f}" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>')
    g.append(f'<line x1="{cx}" y1="{cy}" x2="{cx+40*math.sin(mn):.1f}" y2="{cy-40*math.cos(mn):.1f}" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    g.append(f'<line x1="{cx}" y1="{cy}" x2="{cx+44*math.sin(sec):.1f}" y2="{cy-44*math.cos(sec):.1f}" stroke="{RED}" stroke-width="3" stroke-linecap="round"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="6" fill="{RED}"/>')
    return ''.join(g)

def week_at(t):
    return 12 if t < SCENES[2][0] + 1.9 else 13

def calendar(t):
    x, y, w, h = 902, 76, 136, 134
    wk = week_at(t)
    flip_at = SCENES[2][0] + 1.9
    g = [f'<rect x="{x}" y="{y+6}" width="{w}" height="{h}" rx="12" fill="#000000" opacity="0.15"/>',
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>',
         f'<path d="M{x+3},{y+40} V{y+12} Q{x+3},{y+3} {x+12},{y+3} H{x+w-12} Q{x+w-3},{y+3} {x+w-3},{y+12} V{y+40} Z" fill="{RED}"/>',
         f'<line x1="{x}" y1="{y+40}" x2="{x+w}" y2="{y+40}" stroke="{INK}" stroke-width="5"/>',
         TC(x + w/2, y + 22, 'WEEK', 'WMontXB', 24, WHITE, w - 20),
         TC(x + w/2, y + 88, str(wk), 'WMontBlack', 58, INK, w - 20)]
    # page flip: old page peels upward
    fk = (t - flip_at) / 0.5
    if 0 < fk < 1:
        sy = 1 - easeio(fk)
        g.append(f'<g transform="translate(0,{y+40}) scale(1,{sy:.3f}) translate(0,{-(y+40)})">'
                 f'<rect x="{x+3}" y="{y+40}" width="{w-6}" height="{h-43}" fill="{WHITE}"/>'
                 + TC(x + w/2, y + 88, '12', 'WMontBlack', 58, INK, w - 20) + '</g>')
    return ''.join(g)

def label_pill(t, i, a):
    txt = LABELS[i]
    if txt is None:
        txt = 'FRIDAY' if t - SCENES[i][0] < 1.9 else 'NEXT MONDAY'
    w = tw(txt, 'WMarker', 44) + 70
    fit(txt, 'WMarker', 44, 600)
    return (f'<g opacity="{a:.3f}"><rect x="{540-w/2:.1f}" y="{122+6}" width="{w:.1f}" height="76" rx="38" fill="#000000" opacity="0.15"/>'
            f'<rect x="{540-w/2:.1f}" y="122" width="{w:.1f}" height="76" rx="38" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>'
            + T(540, 176, txt, 'WMarker', 44, BLUE) + '</g>')

def board(t, blue=0.0):
    surf = hexmix(BOARD, BLUE, blue)
    g = [f'<rect x="{BX0}" y="{BY0+12}" width="{BX1-BX0}" height="{BY1-BY0}" rx="18" fill="#000000" opacity="0.16"/>',
         f'<rect x="{BX0}" y="{BY0}" width="{BX1-BX0}" height="{BY1-BY0}" rx="18" fill="url(#alu)" stroke="{INK}" stroke-width="5"/>',
         f'<rect x="{IX0}" y="{IY0}" width="{IX1-IX0}" height="{IY1-IY0}" rx="6" fill="{surf}" stroke="{ALU2}" stroke-width="3"/>']
    if blue < 1:
        # glare that slides across the glass
        gx = IX0 + ((t * 120) % 1600) - 300
        g.append(f'<clipPath id="bclip"><rect x="{IX0}" y="{IY0}" width="{IX1-IX0}" height="{IY1-IY0}" rx="6"/></clipPath>'
                 f'<g clip-path="url(#bclip)" opacity="{0.35*(1-blue):.2f}"><path d="M{gx:.1f},{IY0} l90,0 l-260,{IY1-IY0} l-90,0 Z" fill="#FFFFFF"/></g>')
    return ''.join(g)

def floor(t):
    g = [f'<rect x="0" y="1590" width="{W}" height="{TICK_Y-1590}" fill="{FLOOR}"/>',
         f'<rect x="0" y="1576" width="{W}" height="18" fill="#FFFFFF" stroke="{INK}" stroke-width="3"/>']
    for k in range(1, 5):
        y = 1594 + k * 50
        g.append(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{FLOOR2}" stroke-width="3"/>')
        for j in range(6):
            x = (j * 220 + (k % 2) * 110) % W
            g.append(f'<line x1="{x}" y1="{y-50}" x2="{x}" y2="{y}" stroke="{FLOOR2}" stroke-width="3"/>')
    return ''.join(g)

TICK_ICONS = ['bell', 'chat', 'dollar', 'camera', 'star', 'mail', 'paw', 'heart']
TICK_COLS = [YELN, SKY, MINT, PINK, ORNG, SKY, MINT, YELN]
def ticker(t, done):
    """Bottom strip of little sticky notes sliding left; after the sort they carry green checks."""
    g = [f'<rect x="0" y="{TICK_Y}" width="{W}" height="{H-TICK_Y}" fill="{INK}"/>']
    pitch = 150; speed = 70
    off = (t * speed) % (pitch * len(TICK_ICONS))
    for k in range(len(TICK_ICONS) * 2):
        x = k * pitch - off + 40
        if x < -80 or x > W + 80: continue
        j = k % len(TICK_ICONS)
        rot = 3 * math.sin(t * 2 + k)
        col = TICK_COLS[j]
        inner = icon('check', 0, 0, 1.2, GREEN, 6) if done else icon(TICK_ICONS[j], 0, 0, 0.95, INK, 4.5)
        g.append(f'<g transform="translate({x:.1f},{TICK_Y+38}) rotate({rot:.2f})">'
                 f'<rect x="-44" y="-26" width="88" height="56" rx="4" fill="{col if not done else MINT}"/>{inner}</g>')
    return ''.join(g)

# ---------------- the dog and the side table ----------------
def dog(x, y, s, t, happy=True):
    fur = '#E2B07A'; fur2 = '#C48A52'; cream = '#F6E2C4'
    tilt = 4 * math.sin(t * 1.7)
    wag = 26 * math.sin(t * (14 if happy else 5))
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">',
         '<ellipse cx="0" cy="2" rx="96" ry="12" fill="#000000" opacity="0.22"/>',
         f'<g transform="translate(58,-48) rotate({-30+wag:.1f})"><path d="M0,0 Q30,-28 22,-70" stroke="{INK}" stroke-width="26" fill="none" stroke-linecap="round"/>'
         f'<path d="M0,0 Q30,-28 22,-70" stroke="{fur2}" stroke-width="18" fill="none" stroke-linecap="round"/></g>',
         f'<ellipse cx="0" cy="-86" rx="74" ry="88" fill="{fur}" stroke="{INK}" stroke-width="5"/>',
         f'<ellipse cx="0" cy="-92" rx="34" ry="52" fill="{cream}"/>']
    for sx in (-1, 1):
        g.append(f'<rect x="{sx*30-17:.1f}" y="-84" width="34" height="80" rx="16" fill="{fur}" stroke="{INK}" stroke-width="5"/>'
                 f'<ellipse cx="{sx*30:.1f}" cy="-6" rx="24" ry="12" fill="{cream}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<g transform="translate(0,-170) rotate({tilt:.2f})">')
    g.append(f'<rect x="-40" y="16" width="80" height="18" rx="8" fill="{RED}" stroke="{INK}" stroke-width="4"/>'
             f'<circle cx="0" cy="42" r="9" fill="{GOLD}" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<ellipse cx="0" cy="-44" rx="60" ry="54" fill="{fur}" stroke="{INK}" stroke-width="5"/>')
    flap = 4 * math.sin(t * 3)
    for sx in (-1, 1):
        g.append(f'<g transform="translate({sx*52},-70) rotate({sx*(18+flap):.1f})"><ellipse cx="0" cy="32" rx="20" ry="40" fill="{fur2}" stroke="{INK}" stroke-width="5"/></g>')
    g.append(f'<ellipse cx="0" cy="-22" rx="30" ry="22" fill="{cream}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<ellipse cx="0" cy="-34" rx="11" ry="8" fill="{INK}"/>')
    blink = (t % 3.7) < 0.12
    if blink:
        g.append(f'<path d="M-28,-58 h14 M14,-58 h14" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    else:
        g.append(f'<circle cx="-21" cy="-58" r="7" fill="{INK}"/><circle cx="21" cy="-58" r="7" fill="{INK}"/>'
                 '<circle cx="-19" cy="-60" r="2.2" fill="#FFFFFF"/><circle cx="23" cy="-60" r="2.2" fill="#FFFFFF"/>')
    if happy:
        g.append(f'<path d="M-12,-18 Q0,-8 12,-18" stroke="{INK}" stroke-width="4" fill="none" stroke-linecap="round"/>'
                 f'<path d="M-7,-14 Q-8,4 0,4 Q8,4 7,-14 Z" fill="#F07A8A" stroke="{INK}" stroke-width="3"/>')
    else:
        g.append(f'<path d="M-10,-14 Q0,-20 10,-14" stroke="{INK}" stroke-width="4" fill="none" stroke-linecap="round"/>')
    g.append('</g></g>')
    return ''.join(g)

def side_table(t):
    x0, x1, top = 770, 1010, 1660
    g = [f'<ellipse cx="{(x0+x1)/2}" cy="{FEET+4}" rx="120" ry="12" fill="#000000" opacity="0.2"/>']
    for lx in (x0 + 26, x1 - 26):
        g.append(f'<rect x="{lx-9}" y="{top+20}" width="18" height="{FEET-top-20}" rx="6" fill="#8A5A34" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="{x0}" y="{top}" width="{x1-x0}" height="26" rx="8" fill="#B8794C" stroke="{INK}" stroke-width="5"/>')
    # phone on a little stand
    px = 890
    g.append(f'<path d="M{px-46},{top} L{px-30},{top-24} L{px+30},{top-24} L{px+46},{top} Z" fill="{ALU2}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    g.append(f'<rect x="{px-36}" y="{top-150}" width="72" height="128" rx="12" fill="{INK}"/>'
             f'<rect x="{px-29}" y="{top-141}" width="58" height="104" rx="6" fill="#BFE3FF"/>')
    # mug
    mx = 810
    g.append(f'<rect x="{mx-26}" y="{top-58}" width="52" height="58" rx="8" fill="{BLUE}" stroke="{INK}" stroke-width="4"/>'
             f'<path d="M{mx+26},{top-46} q20,0 20,16 q0,16 -20,16" stroke="{INK}" stroke-width="5" fill="none"/>')
    for k in range(2):
        st = (t * 0.8 + k * 0.5) % 1
        g.append(f'<path d="M{mx-8+k*16},{top-66-st*40:.1f} q8,-10 0,-20" stroke="#9AA4B5" stroke-width="4" fill="none" stroke-linecap="round" opacity="{(1-st)*0.8:.2f}"/>')
    return ''.join(g)

def phone_bubble(t, kind, k):
    """Message bubble floating above the phone (well clear of the phone and the caption)."""
    if k <= 0: return ''
    bob = 5 * math.sin(t * 3)
    cx, cy = 870, 1410 + bob
    if kind == 'ask':
        txt = '"Are you open today?"'; fill = WHITE; col = INK
    else:
        txt = 'Auto-reply sent'; fill = GREENL; col = WHITE
    w = tw(txt, 'WMontBold', 32) + 56 + (44 if kind != 'ask' else 0)
    x0 = min(cx - w / 2, W - 30 - w)
    inner = (f'<rect x="{x0:.1f}" y="{cy-40:.1f}" width="{w:.1f}" height="80" rx="40" fill="{fill}" stroke="{INK}" stroke-width="5"/>'
             f'<path d="M{cx-12:.1f},{cy+38:.1f} L{cx+6:.1f},{cy+64:.1f} L{cx+14:.1f},{cy+38:.1f}" fill="{fill}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
             f'<rect x="{cx-14:.1f}" y="{cy+30:.1f}" width="30" height="8" fill="{fill}"/>')
    if kind == 'ask':
        inner += T(x0 + w / 2, cy + 11, txt, 'WMontBold', 32, col)
    else:
        inner += icon('check', x0 + 46, cy, 0.9, WHITE, 6) + T(x0 + 70, cy + 11, txt, 'WMontBold', 32, col, anchor='start')
    return popg(k, cx, cy, inner)

# ---------------- captions ----------------
def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

def caption(lines, k, size=44, hl=BLUE):
    if k <= 0: return ''
    font = 'WMontXB'
    n = len(lines); lh = size * 1.22
    g = [f'<g opacity="{clamp(k*1.4):.2f}" transform="translate(0,{18*(1-ease(k)):.1f})">',
         f'<rect x="60" y="{CAP_Y0+8}" width="960" height="{CAP_Y1-CAP_Y0}" rx="28" fill="#000000" opacity="0.18"/>',
         f'<rect x="60" y="{CAP_Y0}" width="960" height="{CAP_Y1-CAP_Y0}" rx="28" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>']
    cy = (CAP_Y0 + CAP_Y1) / 2
    y0 = cy - (n - 1) * lh / 2
    for j, ln in enumerate(lines):
        segs = cap(ln)
        tot = sum(tw(s, font, size) for s, _ in segs)
        assert tot <= 900, (ln, tot)
        x = 540 - tot / 2
        spans = ''.join(f'<tspan fill="{hl if h else INK}">{esc(s)}</tspan>' for s, h in segs)
        g.append(f'<text x="{x:.1f}" y="{y0 + j*lh + size*0.36:.1f}" font-family="{font}" font-size="{size}" xml:space="preserve">{spans}</text>')
    g.append('</g>')
    return ''.join(g)

# ---------------- people ----------------
ROSA = dict(skin='#A8693F', hair='#2A1A12', hairstyle='bun', outfit='smock', smock=GREEN, trousers='#2F3E5C',
            shoes='#F1EEE6', sole='#B8B2A6', earrings=True)

def floor_people(t, pose, mood, happy_dog=True):
    return figure(230, FEET, 0.74, ROSA, pose, t, mood=mood) + dog(555, FEET, 0.95, t, happy_dog)

# ---------------- scenes ----------------
COVER_NOTES = [('bell', YELN), ('chat', SKY), ('dollar', MINT), ('camera', PINK), ('star', ORNG), ('mail', SKY)]

def scene1(lt, t):
    g = []
    for j, (ic, col) in enumerate(COVER_NOTES):
        r, c = divmod(j, 3)
        cx = COLX[c]; cy = 410 + r * 560
        k = pop(lt, 0.05 + 0.08 * j, 0.4)
        rot = [-3, 2, -2, 2, -3, 3][j] + 1.2 * math.sin(t * 2 + j)
        g.append(popg(k, cx, cy, note(cx, cy, 220, 150, col, [], rot, icon_kind=ic)))
    hk = pop(lt, 0.25, 0.45)
    fit('Your week runs', 'WMarker', 84, 900); fit('on sticky notes?', 'WMarker', 84, 900)
    g.append(f'<g opacity="{hk:.2f}" transform="translate(0,{14*(1-hk):.1f})">'
             + T(540, 622, 'Your week runs', 'WMarker', 84, INK) + T(540, 724, 'on sticky notes?', 'WMarker', 84, INK) + '</g>')
    uk = clamp((lt - 0.7) / 0.5)
    g.append(draw_path('M282,752 Q540,770 806,746', BLUE, 10, uk, 540))
    sk = pop(lt, 1.0, 0.4)
    fit('Try the 3-column sort', 'WKalam', 54, 860)
    g.append(f'<g opacity="{sk:.2f}">' + T(540, 830, 'Try the 3-column sort', 'WKalam', 54, GREEN) + '</g>')
    g.append(caption(['One whiteboard exercise', 'for a *lighter week.*'], pop(lt, 0.4, 0.4)))
    g.append(floor_people(t, 'point', 'happy'))
    g.append(side_table(t))
    return ''.join(g)

def header_this_week(k):
    if k <= 0: return ''
    fit('THIS WEEK', 'WMarker', 54, 520); fit('(example business)', 'WHand', 34, 380)
    return (f'<g opacity="{k:.2f}">' + T(IX0 + 34, 330, 'THIS WEEK', 'WMarker', 54, INK, anchor='start')
            + T(IX1 - 34, 326, '(example business)', 'WHand', 34, '#5A6478', anchor='end')
            + draw_path(f'M{IX0+34},346 L{IX0+34+tw("THIS WEEK","WMarker",54)},344', RED, 7, k, 330) + '</g>')

def scene2(lt, t):
    g = [header_this_week(pop(lt, 0.0, 0.4))]
    for j, key in enumerate(GRID_ORDER):
        cx, cy = grid_pos(j)
        k = pop(lt, 0.25 + 0.17 * j, 0.32)
        g.append(popg(k, cx, cy, note(cx, cy, 270, 190, GRID_COLORS[key], NOTES[key][0], ROTS[j])))
    g.append(caption(['Every Monday, the same', '*sticky notes* go back up.'], pop(lt, 0.3, 0.4)))
    g.append(floor_people(t, 'point', 'smile', happy_dog=True))
    g.append(side_table(t) + phone_bubble(t, 'ask', pop(lt, 1.6, 0.4)))
    return ''.join(g)

def tally(x, y, n, k):
    g = []
    for m in range(n):
        grp, idx = divmod(m, 5)
        if idx == 4:
            gx = x + grp * 196
            d = f'M{gx-14},{y+52} L{gx+148},{y-8}'
            g.append(draw_path(d, RED, 9, clamp(k * n - m), 175))
        else:
            gx = x + grp * 196 + idx * 34
            d = f'M{gx+4},{y-12} L{gx},{y+66}'
            g.append(draw_path(d, INK, 9, clamp(k * n - m), 80))
    return ''.join(g)

def scene3(lt, t):
    g = []
    # 0-1.0: ticks on each note, 1.0-1.7: notes come down, 1.8+: the loop
    out = ease((lt - 1.0) / 0.6)
    if out < 1:
        g.append(f'<g opacity="{1-out:.3f}">' + header_this_week(1.0) + '</g>')
        for j, key in enumerate(GRID_ORDER):
            cx, cy = grid_pos(j)
            o = ease((lt - 1.0 - 0.05 * j) / 0.4)
            if o >= 1: continue
            ck = clamp((lt - 0.08 * j) / 0.25)
            s = 1 - 0.6 * o
            g.append(f'<g opacity="{1-o:.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">'
                     + note(cx, cy, 270, 190, GRID_COLORS[key], NOTES[key][0], ROTS[j], check=ck) + '</g>')
    lk = clamp((lt - 1.8) / 0.8)
    if lk > 0:
        cx, cy, r = 540, 520, 175
        a0, a1 = math.radians(-60), math.radians(-60 + 300 * lk)
        d = f'M{cx+r*math.cos(a0):.1f},{cy+r*math.sin(a0):.1f} A{r},{r} 0 {1 if 300*lk > 180 else 0} 1 {cx+r*math.cos(a1):.1f},{cy+r*math.sin(a1):.1f}'
        g.append(f'<path d="{d}" stroke="{BLUE}" stroke-width="16" fill="none" stroke-linecap="round"/>')
        if lk >= 1:
            ex, ey = cx + r * math.cos(a1), cy + r * math.sin(a1)
            ta = a1 + math.pi / 2
            p1 = (ex + 36 * math.cos(ta - 2.6), ey + 36 * math.sin(ta - 2.6)); p2 = (ex + 36 * math.cos(ta + 2.6), ey + 36 * math.sin(ta + 2.6))
            g.append(f'<path d="M{p1[0]:.1f},{p1[1]:.1f} L{ex:.1f},{ey:.1f} L{p2[0]:.1f},{p2[1]:.1f}" stroke="{BLUE}" stroke-width="16" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
        wk = pop(lt, 2.1, 0.4)
        fit('SAME', 'WMarker', 76, 280); fit('LIST', 'WMarker', 76, 280)
        g.append(f'<g opacity="{wk:.2f}">' + T(cx, cy - 8, 'SAME', 'WMarker', 76, INK) + T(cx, cy + 80, 'LIST', 'WMarker', 76, INK) + '</g>')
        tk = clamp((lt - 2.2) / 1.0)
        g.append(tally(326, 840, 13, tk))
        fk = pop(lt, 2.6, 0.4)
        fit('13 weeks in a row', 'WKalam', 46, 800)
        g.append(f'<g opacity="{fk:.2f}">' + T(540, 1010, '13 weeks in a row', 'WKalam', 46, RED) + '</g>')
    g.append(caption(['Done by hand Friday.', '*Back on the board* Monday.'], pop(lt, 0.3, 0.4)))
    tired = 'worried' if lt > 1.6 else 'smile'
    g.append(floor_people(t, 'shrug' if lt > 1.6 else 'idle', tired, happy_dog=lt < 1.6))
    g.append(side_table(t) + phone_bubble(t, 'ask', 1.0))
    return ''.join(g)

HEAD = [('AI CAN DRAFT IT', PURP, 'pencil', ['needs words,', 'you approve']),
        ('AUTOMATE IT', BLUE, 'loop', ['repeats on', 'a schedule']),
        ('ONLY YOU', GREEN, 'heart', ['needs your', 'judgment'])]

def columns(lt, draw_from=0.0, head_k=None, hints=False):
    g = []
    for d, x in enumerate(DIVX):
        k = clamp((lt - draw_from - 0.15 * d) / 0.6)
        g.append(draw_path(f'M{x:.1f},{IY0+30} L{x+3:.1f},{IY1-30}', INK, 7, k, IY1 - IY0 - 60))
    for c, (txt, col, ic, hint) in enumerate(HEAD):
        k = head_k if head_k is not None else pop(lt, draw_from + 0.4 + 0.3 * c, 0.4)
        if k <= 0: continue
        cx = COLX[c]
        fit(txt, 'WMarker', 31, 290)
        w = tw(txt, 'WMarker', 31)
        g.append(f'<g opacity="{clamp(k*1.5):.2f}">' + T(cx, 340, txt, 'WMarker', 31, col)
                 + draw_path(f'M{cx-w/2:.1f},360 L{cx+w/2:.1f},356', col, 7, k, w + 4) + '</g>')
        if hints:
            hk = pop(lt, draw_from + 0.9 + 0.3 * c, 0.4)
            inner = (f'<circle cx="{cx:.1f}" cy="560" r="78" fill="{hexmix(col, WHITE, 0.86)}" stroke="{col}" stroke-width="7"/>'
                     + icon(ic, cx, 560, 2.2, col, 4.5))
            g.append(popg(hk, cx, 560, inner))
            for j, ln in enumerate(hint):
                fit(ln, 'WHand', 42, 280)
                g.append(f'<g opacity="{hk:.2f}">' + T(cx, 730 + j * 52, ln, 'WHand', 42, INK) + '</g>')
            ak = clamp((lt - draw_from - 1.4 - 0.2 * c) / 0.4)
            g.append(draw_path(f'M{cx:.1f},836 L{cx:.1f},950 M{cx-22:.1f},926 L{cx:.1f},952 L{cx+22:.1f},926', col, 8, ak, 190))
            ck = pop(lt, draw_from + 1.7 + 0.2 * c, 0.35)
            fit('your notes', 'WKalam', 36, 260)
            g.append(popg(ck, cx, 1010, f'<rect x="{cx-120:.1f}" y="980" width="240" height="64" rx="8" fill="none" stroke="{col}" stroke-width="5" stroke-dasharray="14 10"/>'
                          + T(cx, 1024, 'your notes', 'WKalam', 36, col)))
    return ''.join(g)

def scene4(lt, t):
    g = [columns(lt, 0.0, hints=True)]
    g.append(caption(['Try this: split the board', 'into *3 columns.*'], pop(lt, 0.3, 0.4)))
    g.append(floor_people(t, 'point', 'happy'))
    g.append(side_table(t) + phone_bubble(t, 'ask', 1.0))
    return ''.join(g)

def scene5(lt, t):
    g = [columns(lt, -5, head_k=1.0)]
    order = ['A', 'D', 'B', 'G', 'E', 'C', 'F', 'H', 'I']
    for j, key in enumerate(order):
        cx, cy = sorted_pos(key)
        lines, col, c = NOTES[key]
        k = pop(lt, 0.3 + 0.27 * j, 0.32)
        rot = [-2, 1.5, -1.5][(c + j) % 3]
        g.append(popg(k, cx, cy, note(cx, cy, 262, 180, col, lines, rot, size=34)))
    g.append(caption(['Repeats on a schedule? *Automate it.*', 'Needs words? *AI drafts it*,', 'you approve.'], pop(lt, 0.3, 0.4), size=42))
    g.append(floor_people(t, 'point', 'smile'))
    g.append(side_table(t) + phone_bubble(t, 'done', pop(lt, 1.2, 0.4)))
    return ''.join(g)

def scene6(lt, t):
    g = [columns(lt, -5, head_k=1.0)]
    for key in 'DEFABCGHI':
        cx, cy = sorted_pos(key)
        lines, col, c = NOTES[key]
        rot = [-2, 1.5, -1.5][(c + 'DEFABCGHI'.index(key)) % 3]
        if c == 2:
            g.append(note(cx, cy, 262, 180, col, lines, rot, size=34))
        else:
            o = ease((lt - 0.2 - 0.1 * 'DEFABC'.index(key)) / 0.45)
            if o < 1:
                s = 1 - 0.5 * o
                g.append(f'<g opacity="{1-o:.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">'
                         + note(cx, cy, 262, 180, col, lines, rot, size=34) + '</g>')
    # what replaces the cleared columns
    for c, (big, l1, l2) in enumerate([(PURP, 'drafts wait', 'for your OK'), (BLUE, 'runs on', 'its own')]):
        cx = COLX[c]
        k = pop(lt, 1.0 + 0.25 * c, 0.45)
        inner = (f'<circle cx="{cx:.1f}" cy="640" r="104" fill="{hexmix(big, WHITE, 0.86)}" stroke="{big}" stroke-width="8"/>'
                 + icon('check', cx, 640, 3.4, big, 5.5))
        g.append(popg(k, cx, 640, inner))
        fit(l1, 'WHand', 44, 280); fit(l2, 'WHand', 44, 280)
        g.append(f'<g opacity="{k:.2f}">' + T(cx, 820, l1, 'WHand', 44, INK) + T(cx, 874, l2, 'WHand', 44, INK) + '</g>')
    # small stars beside the "only you" header, inside its column
    sk = pop(lt, 1.6, 0.4)
    for sx in (-128, 128):
        g.append(popg(sk, COLX[2] + sx, 340, icon('star', COLX[2] + sx, 340, 0.6 + 0.06 * math.sin(t * 5), GOLD, 6)))
    g.append(caption(["What's left is the work", '*only you* can do.'], pop(lt, 0.3, 0.4), hl=GREEN))
    g.append(floor_people(t, 'cheer', 'happy'))
    g.append(side_table(t) + phone_bubble(t, 'done', 1.0))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    k = ease(lt / 0.5)
    lw = 600; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{330 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    fit('Want help sorting', 'WMarker', 78, 900); fit('your board?', 'WMarker', 78, 900)
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 650, 'Want help sorting', 'WMarker', 78, WHITE) + T(540, 744, 'your board?', 'WMarker', 78, GOLD) + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    fit('Send me a DM', 'WMontXB', 52, 500)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,870) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-290" y="-60" width="580" height="120" rx="60" fill="#000000" opacity="0.22" transform="translate(0,10)"/>'
             f'<rect x="-290" y="-60" width="580" height="120" rx="60" fill="{GOLD}" stroke="{INK}" stroke-width="6"/>'
             + T(0, 18, 'Send me a DM', 'WMontXB', 52, INK) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1010, 'thirdhandai.com', 'WMontBold', 42, WHITE) + '</g>')
    for c, (txt, col) in enumerate([('AI drafts', PINK), ('Automate', SKY), ('Only you', MINT)]):
        nk = pop(lt, 0.8 + 0.15 * c, 0.35)
        cx = [220, 540, 860][c]
        g.append(popg(nk, cx, 1230, note(cx, 1230, 250, 120, col, [txt], [-2, 1.5, -1.5][c], size=40)))
    g.append(floor_people(t, 'cheer', 'happy'))
    g.append(side_table(t) + phone_bubble(t, 'done', 1.0))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def defs():
    return ('<defs><linearGradient id="alu" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E3E7EE"/>'
            f'<stop offset="0.5" stop-color="{ALU}"/><stop offset="1" stop-color="{ALU2}"/></linearGradient>'
            f'<linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{WALL}"/><stop offset="1" stop-color="{WALL2}"/></linearGradient></defs>')
DEFS = defs()

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    blue = 0.0
    if i == 6: blue = ease(a)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS,
             f'<rect width="{W}" height="{H}" fill="url(#wall)"/>', bunting(t), clock(t), calendar(t), board(t, blue), floor(t)]
    ao = clamp(1 - 2 * a) if prev is not None else 0.0
    ai = clamp(2 * a - 1) if prev is not None else 1.0
    if prev is not None and ao > 0:
        parts.append(f'<g opacity="{ao:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}</g>')
        parts.append(label_pill(t, prev, ao))
    if ai > 0:
        parts.append(f'<g opacity="{ai:.3f}">{SCENE_FN[i](t - s, t)}</g>')
        parts.append(label_pill(t, i, ai))
    parts.append(ticker(t, t >= SCENES[4][0] + 1.0))
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    out = os.path.join(FRAMEDIR, f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())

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
