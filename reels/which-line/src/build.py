#!/usr/bin/env python3
"""Third Hand AI reel: "Which Line Brings Your Customers?" (vintage train station).
Each train line is a way customers find a small business. The owner pays for every line but can't tell which
trains bring passengers; the fixes show where customers come from. One SVG per frame -> rsvg-convert -> ffmpeg.
Fonts (made by fonts.py) (TMontSemi/Bold/XB/Black, TAbril, TKalam, TKalamR, TBebas)."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people import figure

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#1B1F33'; BLUE = '#2A73D9'; BLUED = '#1450A8'; GREEN = '#1A845C'; YEL = '#FFC72C'; WHITE = '#FFFFFF'
IRON = '#1F4D3A'; IROND = '#143528'; GOLD = '#E3B04B'; CREAM = '#F6EDD8'; RED = '#D8433A'
MAG = '#C13584'; AMB = '#D97A12'; PUR = '#6C4AB6'; GREY = '#6B7180'
SLATE = '#26352E'; CHALK = '#F4F1E8'; CYEL = '#FFE08A'; CPINK = '#FFB3C7'; CBLUE = '#A9D4FF'; CGRN = '#A8E6C1'
WOOD = '#7A4E30'; WOODD = '#4A2E1E'; WOODL = '#9C6A44'
CAPBG = '#173C2D'; BANDBG = '#12302A'

LINES = {  # key: (name, color, icon)
    'google': ('Google', BLUE, 'search'),
    'insta': ('Instagram', MAG, 'camera'),
    'mouth': ('Word of mouth', GREEN, 'chat'),
    'flyer': ('Flyers', AMB, 'flyer'),
    'web': ('Website', PUR, 'web'),
}
ORDER = ['google', 'insta', 'mouth', 'flyer', 'web']

SCENES = [(0.0, 3.3), (3.3, 6.9), (6.9, 10.5), (10.5, 14.1), (14.1, 17.7), (17.7, 21.3), (21.3, 24.6)]
DUR = SCENES[-1][1]
FADE = 0.35
HEAD_H, FLOOR_Y, CAP_TOP, BAND_TOP = 300, 1150, 1185, 1425
WALLS = ['#F3E6CF', '#E6F2EC', '#E8F0FC', '#FCE9DF', '#ECE8FA', '#F3E6CF', BLUE]
LABELS = ['ALL ABOARD', 'THE LINES', 'FIX NO. 1', 'FIX NO. 2', 'FIX NO. 3', 'ARRIVALS', 'NEXT STOP']
CAPTIONS = [
    ('Five lines bring customers in. *Only some of them actually work.*', 'question'),
    ('You spend time and money on every line. *Which ones bring people?*', 'coin'),
    ('Fix 1: ask *How did you hear about us?* on your booking form.', 'chat'),
    ('Fix 2: turn on *free visitor stats* for your website.', 'chart'),
    ('Fix 3: give each flyer and post *its own link or code.*', 'link'),
    ('Now you know. *Put your time into the lines that bring people in.*', 'star'),
    None,
]

DANA = dict(skin='#8D5A3B', hair='#1E1410', hairstyle='long', outfit='apron', tee='#E5B33F', apron='#2A8C8C',
            trousers='#3A4256', shoes='#6B4423')
JAMIE = dict(skin='#F1C7A3', hair='#B9894E', hairstyle='short', outfit='cardigan', top='#FFFFFF', cardigan='#5B6CC9',
             jeans='#3B5B92', shoes='#FFFFFF')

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

def FT(x, y, s, font, size, fill, maxw, anchor='middle', extra=''):
    return T(x, y, s, font, fit(s, font, size, maxw), fill, anchor, extra)

def popg(inner, cx, cy, k):
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k*2):.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

# ---------------- icons (about a 48x48 box centred on x,y) ----------------
STAR_D = 'M0,-22 L6.5,-7 L22,-6.8 L10,3.6 L13.6,19 L0,10.8 L-13.6,19 L-10,3.6 L-22,-6.8 L-6.5,-7 Z'
def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    if kind == 'search':
        g += f'<circle cx="-5" cy="-5" r="13" fill="none" stroke="{c}" stroke-width="6"/><path d="M5,5 L17,17" stroke="{c}" stroke-width="7" stroke-linecap="round"/>'
    elif kind == 'camera':
        g += (f'<rect x="-19" y="-19" width="38" height="38" rx="11" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<circle cx="0" cy="0" r="9" fill="none" stroke="{c}" stroke-width="5"/><circle cx="11" cy="-11" r="3.2" fill="{c}"/>')
    elif kind == 'chat':
        g += (f'<path d="M-22,-18 H8 Q12,-18 12,-14 V2 Q12,6 8,6 H-8 L-16,13 V6 H-22 Q-26,6 -26,2 V-14 Q-26,-18 -22,-18 Z" fill="none" stroke="{c}" stroke-width="4.5" stroke-linejoin="round"/>'
              f'<path d="M16,-6 H22 Q26,-6 26,-2 V12 Q26,16 22,16 H20 V22 L13,16 H0 Q-4,16 -4,12 V10" fill="none" stroke="{c}" stroke-width="4.5" stroke-linejoin="round"/>')
    elif kind == 'flyer':
        g += (f'<path d="M-16,-21 H8 L18,-11 V21 H-16 Z" fill="none" stroke="{c}" stroke-width="5" stroke-linejoin="round"/>'
              f'<path d="M-8,-5 H10 M-8,4 H10 M-8,13 H4" stroke="{c}" stroke-width="4" stroke-linecap="round"/>')
    elif kind == 'web':
        g += (f'<rect x="-22" y="-18" width="44" height="36" rx="5" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M-22,-7 H22" stroke="{c}" stroke-width="4"/><circle cx="-15" cy="-12.5" r="2.2" fill="{c}"/><circle cx="-8" cy="-12.5" r="2.2" fill="{c}"/>'
              f'<path d="M-12,4 H12 M-12,11 H4" stroke="{c}" stroke-width="4" stroke-linecap="round"/>')
    elif kind == 'check':
        g += f'<path d="M-14,0 l9,10 l19,-20" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'question':
        g += (f'<path d="M-10,-10 Q-10,-22 1,-22 Q13,-22 13,-11 Q13,-3 4,1 Q0,3 0,9" fill="none" stroke="{c}" stroke-width="6.5" stroke-linecap="round"/>'
              f'<circle cx="0" cy="19" r="4.5" fill="{c}"/>')
    elif kind == 'coin':
        g += (f'<circle cx="0" cy="0" r="21" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M7,-9 Q4,-12 -1,-12 Q-8,-12 -8,-6 Q-8,-1 0,0 Q8,1 8,6 Q8,12 0,12 Q-5,12 -8,9 M0,-17 V-12 M0,12 V17" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round"/>')
    elif kind == 'chart':
        g += (f'<path d="M-20,20 H22" stroke="{c}" stroke-width="5" stroke-linecap="round"/>'
              f'<rect x="-17" y="2" width="9" height="14" rx="2" fill="{c}"/><rect x="-4" y="-8" width="9" height="24" rx="2" fill="{c}"/><rect x="9" y="-20" width="9" height="36" rx="2" fill="{c}"/>')
    elif kind == 'link':
        g += (f'<path d="M-4,8 l-6,6 a8,8 0 0 1 -11,-11 l6,-6 a8,8 0 0 1 11,0" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round"/>'
              f'<path d="M4,-8 l6,-6 a8,8 0 0 1 11,11 l-6,6 a8,8 0 0 1 -11,0" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round"/><path d="M-7,7 L7,-7" stroke="{c}" stroke-width="5" stroke-linecap="round"/>')
    elif kind == 'star':
        g += f'<path d="{STAR_D}" fill="{c}"/>'
    return g + '</g>'

def roundel(key, x, y, r, ring=WHITE):
    _, col, ic = LINES[key]
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" stroke="{ring}" stroke-width="{max(4, r*0.13):.1f}"/>'
            + icon(ic, x, y, r / 36, WHITE))

# ---------------- header (0-300): green iron, enamel sign, station clock, lantern ----------------
def header(t, i, lt):
    g = [f'<rect x="0" y="0" width="{W}" height="{HEAD_H}" fill="{IRON}"/>',
         f'<rect x="0" y="{HEAD_H-20}" width="{W}" height="20" fill="{IROND}"/>',
         f'<path d="M0,10 H{W}" stroke="{GOLD}" stroke-width="4"/>']
    for k in range(18):
        g.append(f'<circle cx="{30+k*60}" cy="{HEAD_H-10}" r="4" fill="{GOLD}"/>')
    # enamel sign with scene label
    sx, sy, sw, sh = 40, 52, 400, 190
    g.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="22" fill="{CREAM}" stroke="{GOLD}" stroke-width="6"/>')
    g.append(f'<rect x="{sx+14}" y="{sy+14}" width="{sw-28}" height="{sh-28}" rx="14" fill="none" stroke="{IRON}" stroke-width="5"/>')
    g.append(T(sx + sw / 2, sy + 66, 'PLATFORM', 'TBebas', 40, IRON, extra='letter-spacing="6"'))
    g.append(f'<path d="M{sx+70},{sy+84} H{sx+sw-70}" stroke="{GOLD}" stroke-width="4"/>')
    g.append(f'<clipPath id="lbl"><rect x="{sx+22}" y="{sy+90}" width="{sw-44}" height="{sh-108}"/></clipPath>')
    k = pop(lt, 0.0, 0.4)
    lab = LABELS[i]; sz = fit(lab, 'TAbril', 52, sw - 80)
    g.append(f'<g clip-path="url(#lbl)"><g transform="translate(0,{(1-k)*70:.1f})" opacity="{k:.3f}">{T(sx+sw/2, sy+148, lab, "TAbril", sz, INK)}</g></g>')
    # station clock on a bracket
    cx, cy, r = 650, 152, 104
    g.append(f'<rect x="{cx-8}" y="13" width="16" height="{cy-r-9}" fill="{IROND}"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r+8}" fill="{GOLD}" stroke="{IROND}" stroke-width="5"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r-6}" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>')
    for k2 in range(60):
        a = k2 * math.pi / 30; big = k2 % 5 == 0; l = 13 if big else 6
        g.append(f'<line x1="{cx+(r-16)*math.sin(a):.1f}" y1="{cy-(r-16)*math.cos(a):.1f}" x2="{cx+(r-16-l)*math.sin(a):.1f}" y2="{cy-(r-16-l)*math.cos(a):.1f}" stroke="{INK}" stroke-width="{5 if big else 2}" stroke-linecap="round"/>')
    for n, (dx, dy) in ((12, (0, -1)), (3, (1, 0)), (6, (0, 1)), (9, (-1, 0))):
        g.append(T(cx + dx * 56, cy + dy * 56 + 12, str(n), 'TBebas', 36, INK))
    mh = math.radians(-60 + t * 3.0); hh = math.radians(310 + t * 0.25); sec = math.floor(t * 1.0)
    sh_ = math.radians(sec * 6 + 120)
    g.append(f'<line x1="{cx}" y1="{cy}" x2="{cx+40*math.sin(hh):.1f}" y2="{cy-40*math.cos(hh):.1f}" stroke="{INK}" stroke-width="10" stroke-linecap="round"/>')
    g.append(f'<line x1="{cx}" y1="{cy}" x2="{cx+64*math.sin(mh):.1f}" y2="{cy-64*math.cos(mh):.1f}" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>')
    g.append(f'<line x1="{cx-14*math.sin(sh_):.1f}" y1="{cy+14*math.cos(sh_):.1f}" x2="{cx+72*math.sin(sh_):.1f}" y2="{cy-72*math.cos(sh_):.1f}" stroke="{RED}" stroke-width="3.5" stroke-linecap="round"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="8" fill="{RED}"/>')
    # swinging lantern
    px, py = 905, 24
    a = 7 * math.sin(t * 1.9)
    glow = 0.55 + 0.25 * math.sin(t * 11) * math.sin(t * 3.7)
    g.append(f'<rect x="{px-60}" y="14" width="120" height="14" rx="5" fill="{IROND}"/>')
    lan = (f'<line x1="0" y1="0" x2="0" y2="52" stroke="{GOLD}" stroke-width="5"/>'
           f'<circle cx="0" cy="0" r="7" fill="{GOLD}"/>'
           f'<path d="M-34,80 L0,54 L34,80 Z" fill="{IROND}" stroke="{GOLD}" stroke-width="4" stroke-linejoin="round"/>'
           f'<rect x="-30" y="80" width="60" height="86" rx="6" fill="#FFE7A0" opacity="{glow:.2f}"/>'
           f'<rect x="-30" y="80" width="60" height="86" rx="6" fill="none" stroke="{IROND}" stroke-width="6"/>'
           f'<path d="M0,80 V166 M-30,123 H30" stroke="{IROND}" stroke-width="4"/>'
           f'<ellipse cx="0" cy="128" rx="9" ry="14" fill="#FFB43A"/>'
           f'<rect x="-36" y="166" width="72" height="16" rx="5" fill="{IROND}" stroke="{GOLD}" stroke-width="3"/>'
           f'<path d="M-12,182 L0,198 L12,182 Z" fill="{GOLD}"/>')
    g.append(f'<g transform="translate({px},{py}) rotate({a:.2f})">{lan}</g>')
    return ''.join(g)

# ---------------- stage + caption band backgrounds ----------------
def stage_bg(i, t):
    if i == 6:
        return f'<rect x="0" y="{HEAD_H}" width="{W}" height="{BAND_TOP-HEAD_H}" fill="{BLUE}"/>'
    g = [f'<rect x="0" y="{HEAD_H}" width="{W}" height="{FLOOR_Y-HEAD_H}" fill="{WALLS[i]}"/>',
         f'<rect x="0" y="{FLOOR_Y-26}" width="{W}" height="26" fill="#FFFFFF" opacity="0.55"/>',
         f'<rect x="0" y="{FLOOR_Y}" width="{W}" height="{CAP_TOP-FLOOR_Y}" fill="#A9A49A"/>',
         f'<rect x="0" y="{FLOOR_Y+10}" width="{W}" height="9" fill="{YEL}"/>',
         f'<rect x="0" y="{CAP_TOP}" width="{W}" height="{BAND_TOP-CAP_TOP}" fill="{CAPBG}"/>']
    return ''.join(g)

# ---------------- caption: railway ticket ----------------
def caption(text, kind, lt):
    if not text: return ''
    k = pop(lt, 0.05, 0.4)
    x0, y0, w, h = 46, 1208, 988, 196
    stub = 160; px = x0 + stub
    parts = []; hl = False
    for p in text.split('*'):
        if p: parts.append((p, hl))
        hl = not hl
    tx = px + 34; maxw = x0 + w - 34 - tx
    words = [(wd, hlb) for seg, hlb in parts for wd in seg.split(' ') if wd]
    def wrap(sz):
        lines = [[]]; cur = 0
        for wd, hlb in words:
            ww = tw(wd + ' ', 'TMontXB', sz)
            if cur + ww - tw(' ', 'TMontXB', sz) > maxw and lines[-1]:
                lines.append([]); cur = 0
            lines[-1].append((wd, hlb)); cur += ww
        return lines
    size = 44
    lines = wrap(size)
    while len(lines) > 2: size -= 1; lines = wrap(size)
    assert size >= 34, (text, size)
    for ln in lines:
        assert tw(' '.join(w_ for w_, _ in ln), 'TMontXB', size) <= maxw, ln
    inner = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="18" fill="{CREAM}" stroke="{GOLD}" stroke-width="6"/>',
             f'<path d="M{px},{y0+26} V{y0+h-26}" stroke="{IRON}" stroke-width="4" stroke-dasharray="10 10"/>']
    # perforation notches (half circles bitten out of the top and bottom edges)
    for ny, sweep in ((y0, 0), (y0 + h, 1)):
        inner.append(f'<circle cx="{px}" cy="{ny}" r="17" fill="{CAPBG}"/>')
        d = f'M{px-17},{ny} A17,17 0 0 {0 if ny == y0 else 1} {px+17},{ny}'
        inner.append(f'<path d="{d}" fill="none" stroke="{GOLD}" stroke-width="6"/>')
    inner.append(f'<circle cx="{x0+stub/2}" cy="{y0+h/2}" r="50" fill="{IRON}"/>' + icon(kind, x0 + stub / 2, y0 + h / 2, 1.3, CREAM))
    lh = size * 1.2
    ty = y0 + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for li, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BLUED if hlb else INK}">{esc(wd)} </tspan>' for wd, hlb in ln)
        inner.append(f'<text x="{tx}" y="{ty+li*lh:.1f}" font-family="TMontXB" font-size="{size}" text-anchor="start" xml:space="preserve">{spans}</text>')
    dy = (1 - ease(k)) * 30
    return f'<g opacity="{clamp(k*1.5):.3f}" transform="translate(0,{dy:.1f})">{"".join(inner)}</g>'

# ---------------- bottom band (1425-1920): steam train with line cars + pigeon ----------------
RAIL_Y, PLAT_Y = 1830, 1848
LOCO_LEN, CAR_LEN, GAP = 330, 236, 18
TRAIN_LEN = LOCO_LEN + len(ORDER) * (CAR_LEN + GAP)
TS = 1.36                      # train drawn at this scale around the rail line
SPEED = 150                     # local units per second (about 204 px/s on screen)
LOOP = W / TS + TRAIN_LEN + 160

def wheel(cx, cy, r, ang, spokes=8, col='#2B2B33'):
    g = [f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{col}" stroke="{INK}" stroke-width="4"/>',
         f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r-7}" fill="none" stroke="{GOLD}" stroke-width="3"/>']
    for k in range(spokes):
        a = ang + k * math.pi * 2 / spokes
        g.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{cx+(r-8)*math.cos(a):.1f}" y2="{cy+(r-8)*math.sin(a):.1f}" stroke="{GOLD}" stroke-width="2.5"/>')
    g.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5" fill="{GOLD}"/>')
    return ''.join(g)

def loco(x, ang):
    """locomotive facing right; x = its rear (left) end. rail at RAIL_Y."""
    b = RAIL_Y
    g = []
    # cab
    g.append(f'<rect x="{x+10}" y="{b-200}" width="110" height="150" rx="8" fill="{IRON}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="{x}" y="{b-214}" width="132" height="22" rx="6" fill="{IROND}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="{x+34}" y="{b-180}" width="62" height="50" rx="6" fill="#FFE7A0" stroke="{INK}" stroke-width="4"/>')
    # boiler
    g.append(f'<rect x="{x+118}" y="{b-160}" width="190" height="96" rx="20" fill="{INK}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="{x+118}" y="{b-160}" width="190" height="96" rx="20" fill="#2E3445"/>')
    for bx in (x + 170, x + 230):
        g.append(f'<rect x="{bx}" y="{b-160}" width="10" height="96" fill="{GOLD}"/>')
    g.append(f'<circle cx="{x+306}" cy="{b-112}" r="40" fill="#3A4256" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<circle cx="{x+312}" cy="{b-130}" r="11" fill="#FFE7A0" stroke="{INK}" stroke-width="3"/>')
    # chimney and dome
    g.append(f'<path d="M{x+256},{b-160} L{x+250},{b-214} L{x+290},{b-214} L{x+284},{b-160} Z" fill="#2E3445" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    g.append(f'<rect x="{x+244}" y="{b-226}" width="52" height="16" rx="5" fill="{GOLD}" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<path d="M{x+178},{b-160} Q{x+198},{b-196} {x+218},{b-160} Z" fill="{GOLD}" stroke="{INK}" stroke-width="3"/>')
    # frame + red buffer beam
    g.append(f'<rect x="{x+4}" y="{b-66}" width="{LOCO_LEN-4}" height="22" rx="5" fill="{RED}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<path d="M{x+LOCO_LEN},{b-44} L{x+LOCO_LEN+18},{b-6} L{x+LOCO_LEN-24},{b-6} Z" fill="{RED}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    # wheels + rod
    wr = 36
    for wx in (x + 150, x + 236):
        g.append(wheel(wx, b - wr, wr, ang * (18 / wr)))
    for wx in (x + 50, x + 300):
        g.append(wheel(wx, b - 20, 20, ang, 6))
    ra = ang * (18 / wr)
    r1 = (x + 150 + 18 * math.cos(ra), b - wr + 18 * math.sin(ra)); r2 = (x + 236 + 18 * math.cos(ra), b - wr + 18 * math.sin(ra))
    g.append(f'<line x1="{r1[0]:.1f}" y1="{r1[1]:.1f}" x2="{r2[0]:.1f}" y2="{r2[1]:.1f}" stroke="#C9CEDA" stroke-width="8" stroke-linecap="round"/>')
    return ''.join(g)

def car(x, key, ang):
    _, col, ic = LINES[key]
    b = RAIL_Y; top = b - 178
    g = [f'<rect x="{x}" y="{top}" width="{CAR_LEN}" height="128" rx="14" fill="{col}" stroke="{INK}" stroke-width="4"/>',
         f'<rect x="{x-6}" y="{top-14}" width="{CAR_LEN+12}" height="22" rx="10" fill="{IROND}" stroke="{INK}" stroke-width="4"/>',
         f'<rect x="{x+4}" y="{b-62}" width="{CAR_LEN-8}" height="12" fill="{GOLD}"/>']
    for wx in (x + 22, x + CAR_LEN - 22 - 46):
        g.append(f'<rect x="{wx}" y="{top+22}" width="46" height="50" rx="7" fill="#FFE7A0" stroke="{INK}" stroke-width="3"/>')
    g.append(roundel(key, x + CAR_LEN / 2, top + 54, 36))
    for wx in (x + 44, x + 84, x + CAR_LEN - 84, x + CAR_LEN - 44):
        g.append(wheel(wx, b - 20, 20, ang, 6))
    return ''.join(g)

def smoke(t, x_of):
    """puffs leave the chimney and stay in world space; they fade before reaching the band's top."""
    g = []
    for n in range(-14, 1):
        birth = math.floor(t * 4) / 4 + n * 0.25
        age = t - birth
        if age < 0 or age > 2.2: continue
        cx = x_of(birth) + 270 - 10 * age
        cy = RAIL_Y - 250 - 5 * age
        r = 10 + 5 * age
        op = 0.8 * (1 - age / 2.2)
        if RAIL_Y + TS * (cy - r - RAIL_Y) < BAND_TOP + 34: continue
        g.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#E9ECEF" opacity="{op:.2f}"/>')
    return ''.join(g)

def pigeon(t):
    span = 760; per = 2 * span / 70
    u = (t % per) / per
    dirn = 1 if u < 0.5 else -1
    x = 160 + (u * 2 if u < 0.5 else (1 - u) * 2) * span
    y = 1915
    peck = max(0.0, math.sin(t * 5.3)) ** 6
    step = math.sin(t * 14)
    fl = 1 if dirn > 0 else -1
    head = f'<g transform="translate(16,{-30+peck*16:.1f})"><circle cx="0" cy="0" r="10" fill="#7C8796"/><circle cx="3" cy="-2" r="2.4" fill="{INK}"/><path d="M9,-1 L17,2 L9,4 Z" fill="{GOLD}"/></g>'
    body = (f'<path d="M-24,-20 Q-6,-38 14,-24 Q22,-12 10,-6 L-18,-6 Q-30,-8 -24,-20 Z" fill="#9AA5B3"/>'
            f'<path d="M-18,-20 Q-4,-28 6,-18" stroke="#6B7685" stroke-width="4" fill="none"/>'
            f'<path d="M-24,-14 L-36,-8 L-22,-8 Z" fill="#6B7685"/>'
            f'<path d="M2,-22 Q8,-30 14,-24" stroke="#5FB49C" stroke-width="5" fill="none"/>')
    legs = f'<path d="M{-4+step*3:.1f},-6 V0 M{4-step*3:.1f},-6 V0" stroke="#D9706A" stroke-width="3.5" stroke-linecap="round"/>'
    return f'<g transform="translate({x:.1f},{y}) scale({1.2*fl},1.2)">{legs}{body}{head}</g>'

def bottom_band(t):
    g = [f'<rect x="0" y="{BAND_TOP}" width="{W}" height="{H-BAND_TOP}" fill="{BANDBG}"/>',
         f'<rect x="0" y="{BAND_TOP}" width="{W}" height="12" fill="{GOLD}"/>']
    # rails and sleepers
    g.append(f'<rect x="0" y="{RAIL_Y}" width="{W}" height="{PLAT_Y-RAIL_Y}" fill="#3A3A40"/>')
    g.append(f'<rect x="0" y="{RAIL_Y}" width="{W}" height="7" fill="#AEB4BF"/>')
    # train
    def x_of(tt):  # rear x of the locomotive at time tt
        return ((tt * SPEED + 420) % LOOP) - LOCO_LEN
    xl = x_of(t)
    ang = (t * SPEED) / 20.0
    cars = []
    cx = xl - GAP - CAR_LEN
    for key in ORDER:
        cars.append(car(cx, key, ang))
        cars.append(f'<rect x="{cx+CAR_LEN-2}" y="{RAIL_Y-60}" width="{GAP+4}" height="8" fill="{INK}"/>')
        cx -= CAR_LEN + GAP
    g.append(f'<g transform="translate(0,{RAIL_Y}) scale({TS}) translate(0,{-RAIL_Y})">' + smoke(t, x_of) + ''.join(cars) + loco(xl, ang) + '</g>')
    # platform
    g.append(f'<rect x="0" y="{PLAT_Y}" width="{W}" height="{H-PLAT_Y}" fill="#B9B3A8"/>')
    g.append(f'<rect x="0" y="{PLAT_Y}" width="{W}" height="6" fill="#8F897F"/>')
    g.append(f'<rect x="0" y="{PLAT_Y+8}" width="{W}" height="7" fill="{YEL}"/>')
    g.append(pigeon(t))
    return ''.join(g)

# ---------------- reusable bits ----------------
def chalkboard(x, y, w, h):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{WOOD}" stroke="{WOODD}" stroke-width="5"/>'
            f'<rect x="{x+16}" y="{y+16}" width="{w-32}" height="{h-32}" rx="6" fill="{SLATE}"/>')

def bubble(x, y, w, h, lines, tail, k, font='TMontXB', size=40, colors=None):
    """lines of text centred inside; tail = (bx, tip_x, tip_y) leaving the bottom edge (or left when bx is None)."""
    colors = colors or [INK] * len(lines)
    lh = size * 1.2
    for ln in lines: fit(ln, font, size, w - 60)
    path = f'M{x+22},{y} H{x+w-22} Q{x+w},{y} {x+w},{y+22} V{y+h-22} Q{x+w},{y+h} {x+w-22},{y+h} '
    side, a, tx, ty = tail
    if side == 'bottom':
        path += f'H{a+22} L{tx},{ty} L{a-14},{y+h} H{x+22} Q{x},{y+h} {x},{y+h-22} V{y+22} Q{x},{y} {x+22},{y} Z'
    else:  # left edge at height a
        path += f'H{x+22} Q{x},{y+h} {x},{y+h-22} V{a+18} L{tx},{ty} L{x},{a-14} V{y+22} Q{x},{y} {x+22},{y} Z'
    g = [f'<path d="{path}" fill="{WHITE}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>']
    t0 = y + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for n, ln in enumerate(lines):
        g.append(T(x + w / 2, t0 + n * lh, ln, font, size, colors[n]))
    return popg(''.join(g), x + w / 2, y + h / 2, k)

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    k = pop(lt, 0.0, 0.45)
    sign = [f'<rect x="70" y="346" width="940" height="370" rx="30" fill="{CREAM}" stroke="{IRON}" stroke-width="10"/>',
            f'<rect x="90" y="366" width="900" height="330" rx="20" fill="none" stroke="{GOLD}" stroke-width="5"/>']
    for ln, yy, c in (('Which train', 468, INK), ('brings your', 566, INK), ('customers?', 664, BLUED)):
        sign.append(T(540, yy, ln, 'TAbril', fit(ln, 'TAbril', 98, 820), c))
    for rx_, ry_ in ((112, 388), (968, 388), (112, 674), (968, 674)):
        sign.append(f'<circle cx="{rx_}" cy="{ry_}" r="7" fill="{GOLD}"/>')
    g.append(popg(''.join(sign), 540, 530, k))
    # route map with five stops
    kk = pop(lt, 0.45, 0.5)
    g.append(f'<g opacity="{kk:.2f}"><path d="M140,790 H940" stroke="{IRON}" stroke-width="14" stroke-linecap="round"/></g>')
    labels = {'google': ['Google'], 'insta': ['Instagram'], 'mouth': ['Word of', 'mouth'], 'flyer': ['Flyers'], 'web': ['Website']}
    for n, key in enumerate(ORDER):
        x = 140 + n * 200
        kn = pop(lt, 0.6 + n * 0.15, 0.32)
        lab = ''.join(T(x, 868 + m * 36, l, 'TMontXB', fit(l, 'TMontXB', 32, 180), INK) for m, l in enumerate(labels[key]))
        g.append(popg(roundel(key, x, 790, 48, WHITE) + lab, x, 790, kn))
    # Dana wondering
    kd = pop(lt, 1.3, 0.4)
    g.append(f'<g opacity="{kd:.2f}">' + figure(470, FLOOR_Y, 0.42, DANA, 'idle', t, 'worried') + '</g>')
    qb = (f'<circle cx="610" cy="990" r="44" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
          f'<circle cx="556" cy="1030" r="9" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>' + icon('question', 610, 990, 1.25, BLUED))
    g.append(popg(qb, 610, 990, pop(lt, 1.7, 0.35)))
    return ''.join(g)

S2_COST = {'google': '$$', 'insta': 'hours', 'mouth': 'free', 'flyer': '$$$', 'web': '$$'}
def board_rows(lt, rows, t, title, mode):
    """rows: list of (key, value); mode 'cost' or 'count'"""
    g = [chalkboard(50, 336, 980, 548)]
    if isinstance(title, str):
        g.append(T(540, 404, title, 'TKalam', fit(title, 'TKalam', 44, 880), CYEL))
    else:
        for txt, x, anc in title:
            g.append(T(x, 404, txt, 'TKalam', 40, CYEL, anc))
    g.append(f'<path d="M100,424 Q540,432 980,420" stroke="{CHALK}" stroke-width="3" fill="none" opacity="0.7"/>')
    for n, (key, val) in enumerate(rows):
        y = 474 + n * 82
        kr = pop(lt, 0.2 + n * 0.14, 0.3)
        name = LINES[key][0]
        row = roundel(key, 118, y, 28, CHALK) + T(166, y + 14, name, 'TKalam', fit(name, 'TKalam', 44, 300), CHALK, 'start')
        g.append(popg(row, 300, y, kr))
    return g

def scene2(lt, t):
    g = board_rows(lt, [(k_, None) for k_ in ORDER], t, [('LINE', 96, 'start'), ('COST', 640, 'middle'), ('RIDERS', 880, 'middle')], 'cost')
    for n, key in enumerate(ORDER):
        y = 474 + n * 82
        kc = pop(lt, 1.0 + n * 0.12, 0.3)
        g.append(popg(T(640, y + 15, S2_COST[key], 'TKalam', 44, CGRN if key == 'mouth' else CPINK), 640, y, kc))
        kq = pop(lt, 1.8 + n * 0.12, 0.3)
        g.append(popg(T(880, y + 18, '?', 'TKalam', 56, CYEL), 880, y, kq))
    g.append(figure(200, FLOOR_Y, 0.48, DANA, 'idle', t, 'worried'))
    g.append(bubble(372, 938, 640, 170, ['Which lines are', 'actually working?'], ('left', 1010, 296, 990), pop(lt, 2.2, 0.35)))
    return ''.join(g)

OPTS = [('Google', 'google'), ('Instagram', 'insta'), ('A friend', 'mouth'), ('A flyer', 'flyer'), ('Other', None)]
def scene3(lt, t):
    g = []
    k = pop(lt, 0.0, 0.4)
    card = [f'<rect x="50" y="336" width="640" height="790" rx="24" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
            f'<path d="M52.5,360 Q52.5,338.5 74,338.5 H666 Q687.5,338.5 687.5,360 V426 H52.5 Z" fill="{BLUE}"/>',
            FT(84, 395, 'Sunny Paws: book a groom', 'TMontBlack', 38, WHITE, 570, 'start')]
    for lab, val, y in (('Name', 'Jamie R.', 470), ('Date', 'Sat, 10:00 AM', 580)):
        card.append(T(84, y, lab, 'TMontBold', 30, GREY, 'start'))
        card.append(f'<rect x="80" y="{y+14}" width="580" height="62" rx="12" fill="#F4F3F1" stroke="#C9CDD4" stroke-width="3"/>')
        card.append(T(102, y + 57, val, 'TMontBold', 32, INK, 'start'))
    card.append(FT(84, 712, 'How did you hear about us?', 'TMontXB', 34, BLUED, 570, 'start'))
    g.append(popg(''.join(card), 370, 730, k))
    sel = pop(lt, 1.5, 0.25)
    for n, (lab, key) in enumerate(OPTS):
        y = 766 + n * 56
        ko = pop(lt, 0.4 + n * 0.1, 0.3)
        row = []
        if lab == 'A friend' and sel > 0:
            row.append(f'<rect x="74" y="{y-25}" width="592" height="50" rx="12" fill="#E6F2EC" opacity="{sel:.2f}"/>')
        row.append(f'<circle cx="104" cy="{y}" r="15" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>')
        if lab == 'A friend' and sel > 0:
            row.append(f'<circle cx="104" cy="{y}" r="{8*sel:.1f}" fill="{GREEN}"/>')
        row.append(T(134, y + 11, lab, 'TMontBold', 32, INK, 'start'))
        if key:
            row.append(f'<rect x="618" y="{y-13}" width="26" height="26" rx="7" fill="{LINES[key][1]}"/>')
        g.append(f'<g opacity="{ko:.2f}">{"".join(row)}</g>')
    kb = pop(lt, 0.9, 0.3)
    press = 1 - 0.06 * max(0.0, 1 - abs(lt - 2.5) / 0.12)
    btn = (f'<rect x="80" y="1040" width="580" height="66" rx="33" fill="{GREEN}"/>' + T(370, 1085, 'Book now', 'TMontBlack', 36, WHITE))
    g.append(f'<g opacity="{kb:.2f}" transform="translate(370,1073) scale({press:.3f}) translate(-370,-1073)">{btn}</g>')
    g.append(figure(880, FLOOR_Y, 0.6, JAMIE, 'look', t, 'happy' if lt > 1.5 else 'calm'))
    g.append(bubble(724, 572, 312, 170, ['A friend', 'told me!'], ('bottom', 860, 864, 806), pop(lt, 1.7, 0.35), size=42, colors=[INK, GREEN]))
    if lt > 2.6:
        g.append(popg(f'<rect x="722" y="430" width="314" height="96" rx="20" fill="{GREEN}"/>'
                      + T(879, 470, '+1 rider for', 'TMontBold', 30, WHITE) + T(879, 508, 'Word of mouth', 'TMontXB', 30, WHITE), 879, 478, pop(lt, 2.6, 0.3)))
    return ''.join(g)

STATS = [('Google search', 142, BLUE), ('Instagram', 38, MAG), ('Typed it in', 24, PUR), ('Other sites', 9, GREY)]
def scene4(lt, t):
    g = []
    k = pop(lt, 0.0, 0.4)
    win = [f'<rect x="50" y="336" width="980" height="548" rx="20" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
           f'<path d="M52.5,356 Q52.5,338.5 70,338.5 H1010 Q1027.5,338.5 1027.5,356 V404 H52.5 Z" fill="#2E3445"/>',
           f'<circle cx="92" cy="372" r="9" fill="#FF5F57"/><circle cx="122" cy="372" r="9" fill="#FFBD2E"/><circle cx="152" cy="372" r="9" fill="#28C840"/>',
           FT(190, 383, 'Website visitors: last 30 days', 'TMontBold', 30, WHITE, 800, 'start'),
           f'<rect x="830" y="424" width="170" height="48" rx="24" fill="{YEL}"/>' + T(915, 459, 'EXAMPLE', 'TMontBlack', 30, INK)]
    g.append(popg(''.join(win), 540, 610, k))
    for n, (lab, v, col) in enumerate(STATS):
        y = 530 + n * 88
        ka = pop(lt, 0.5 + n * 0.15, 0.3)
        kb = ease((lt - 0.8 - n * 0.2) / 0.9)
        bw = 470 * v / 142 * kb
        row = (T(86, y + 12, lab, 'TMontXB', fit(lab, 'TMontXB', 34, 290), INK, 'start')
               + f'<rect x="400" y="{y-24}" width="{max(bw,0.1):.1f}" height="48" rx="10" fill="{col}"/>'
               + (T(400 + bw + 14, y + 12, str(round(v * kb)), 'TMontBlack', 34, col, 'start') if kb > 0.02 else ''))
        g.append(f'<g opacity="{ka:.2f}">{row}</g>')
    g.append(figure(230, FLOOR_Y, 0.46, DANA, 'point', t, 'happy'))
    ks = pop(lt, 1.6, 0.4)
    slate = (chalkboard(424, 918, 606, 214)
             + T(727, 982, 'Free to set up:', 'TKalam', 36, CYEL)
             + FT(727, 1036, 'Google Analytics, or', 'TKalam', 40, CHALK, 540)
             + FT(727, 1086, "your site builder's stats", 'TKalam', 40, CHALK, 540))
    g.append(popg(slate, 727, 1025, ks))
    return ''.join(g)

def qr(x, y, s):
    g = [f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="{WHITE}" stroke="{INK}" stroke-width="3"/>']
    c = s / 11
    pat = [0b11100010111, 0b10101100101, 0b11100110111, 0b00011011000, 0b10110100110, 0b01001011011,
           0b11010110100, 0b00010101100, 0b11101101011, 0b10100010110, 0b11101011101]
    for r in range(11):
        for q in range(11):
            if pat[r] >> (10 - q) & 1:
                g.append(f'<rect x="{x+q*c+1:.1f}" y="{y+r*c+1:.1f}" width="{c:.1f}" height="{c:.1f}" fill="{INK}"/>')
    return ''.join(g)

def check_badge(cx, cy, k):
    return popg(f'<circle cx="{cx}" cy="{cy}" r="30" fill="{GREEN}" stroke="{WHITE}" stroke-width="5"/>' + icon('check', cx, cy + 2, 0.85, WHITE), cx, cy, k)

def scene5(lt, t):
    g = []
    # flyer
    k1 = pop(lt, 0.0, 0.4)
    fl = [f'<rect x="56" y="338" width="456" height="440" rx="16" fill="#FFF3D6" stroke="{INK}" stroke-width="5"/>',
          f'<path d="M58.5,354 Q58.5,340.5 72,340.5 H496 Q509.5,340.5 509.5,354 V432 H58.5 Z" fill="{AMB}"/>',
          T(244, 404, 'SUNNY PAWS', 'TBebas', 54, WHITE, extra='letter-spacing="3"'),
          T(284, 478, 'Scan to book', 'TMontXB', 34, INK),
          qr(224, 498, 120),
          FT(284, 658, 'yoursite.com/flyer', 'TMontBold', 32, BLUED, 400),
          f'<rect x="80" y="686" width="408" height="68" rx="14" fill="{AMB}"/>',
          FT(284, 731, 'Counts as: Flyers', 'TMontXB', 32, WHITE, 370)]
    g.append(popg(''.join(fl), 284, 558, k1))
    # instagram post
    k2 = pop(lt, 0.3, 0.4)
    ig = [f'<rect x="568" y="338" width="456" height="440" rx="16" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
          f'<circle cx="618" cy="390" r="24" fill="{MAG}"/>' + icon('camera', 618, 390, 0.62, WHITE),
          T(656, 401, 'sunnypaws', 'TMontXB', 30, INK, 'start'),
          f'<rect x="592" y="428" width="408" height="150" rx="10" fill="#FCE4EF"/>',
          f'<circle cx="700" cy="503" r="44" fill="{YEL}"/>',
          f'<path d="M780,560 L840,470 L900,560 Z M850,560 L920,490 L980,560 Z" fill="{MAG}" opacity="0.55"/>',
          T(796, 622, 'Book with the link', 'TMontBold', 30, INK),
          FT(796, 660, 'yoursite.com/ig', 'TMontBold', 32, BLUED, 400),
          f'<rect x="592" y="686" width="408" height="68" rx="14" fill="{MAG}"/>',
          FT(796, 731, 'Counts as: Instagram', 'TMontXB', 32, WHITE, 370)]
    g.append(popg(''.join(ig), 796, 558, k2))
    # referral card
    k3 = pop(lt, 0.6, 0.4)
    rf = [f'<rect x="56" y="810" width="968" height="306" rx="20" fill="{GREEN}" stroke="{INK}" stroke-width="5"/>',
          T(96, 890, 'Refer a friend', 'TAbril', 58, CREAM, 'start'),
          T(96, 950, 'Give them your code:', 'TMontBold', 34, WHITE, 'start'),
          f'<rect x="96" y="986" width="470" height="88" rx="16" fill="{CREAM}"/>',
          FT(331, 1041, 'Counts as: Word of mouth', 'TMontXB', 30, GREEN, 434),
          f'<rect x="596" y="864" width="340" height="200" rx="18" fill="none" stroke="{CREAM}" stroke-width="5" stroke-dasharray="16 12"/>',
          T(766, 920, 'CODE', 'TBebas', 44, CYEL, extra='letter-spacing="6"'),
          T(766, 1022, 'JAMIE', 'TBebas', 104, WHITE, extra='letter-spacing="4"')]
    g.append(popg(''.join(rf), 540, 963, k3))
    g.append(check_badge(466, 386, pop(lt, 1.4, 0.3)))
    g.append(check_badge(980, 386, pop(lt, 1.8, 0.3)))
    g.append(check_badge(982, 854, pop(lt, 2.2, 0.3)))
    return ''.join(g)

S6 = [('google', 14), ('mouth', 9), ('insta', 5), ('web', 3), ('flyer', 1)]
def scene6(lt, t):
    g = board_rows(lt, [(k_, v) for k_, v in S6], t, 'EXAMPLE MONTH: NEW CUSTOMERS', 'count')
    for n, (key, v) in enumerate(S6):
        y = 474 + n * 82
        kb = ease((lt - 0.9 - n * 0.12) / 0.8)
        bw = 340 * v / 14 * kb
        col = {'google': CBLUE, 'mouth': CGRN, 'insta': CPINK, 'web': '#D3C3FF', 'flyer': CYEL}[key]
        if kb > 0:
            g.append(f'<rect x="490" y="{y-18}" width="{max(bw,0.1):.1f}" height="36" rx="6" fill="{col}" opacity="0.9"/>')
            g.append(T(880, y + 17, str(round(v * kb)), 'TKalam', 50, CHALK))
        if n < 2:
            g.append(popg(icon('star', 958, y, 0.95, CYEL), 958, y, pop(lt, 2.0 + n * 0.15, 0.3)))
        if key == 'flyer':
            g.append(popg(T(546, y + 15, 'rethink?', 'TKalam', 42, CPINK, 'start'), 590, y, pop(lt, 2.3, 0.3)))
    g.append(figure(200, FLOOR_Y, 0.46, DANA, 'cheer', t, 'happy'))
    g.append(bubble(372, 938, 640, 170, ['Fewer flyers,', 'more referrals!'], ('left', 1010, 300, 990), pop(lt, 1.6, 0.35), colors=[INK, GREEN]))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    lw = 500; lh = lw * 287 / 900
    k = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{k:.3f}"><image x="{540-lw/2}" y="350" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    k2 = pop(lt, 0.25, 0.4)
    g.append(f'<g opacity="{k2:.3f}">' + FT(540, 650, 'Know your best line.', 'TAbril', 86, WHITE, 940)
             + T(540, 716, 'Then put your time there.', 'TMontBold', 42, WHITE) + '</g>')
    k3 = pop(lt, 0.5, 0.4)
    box = (f'<rect x="140" y="766" width="800" height="128" rx="24" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
           + T(540, 818, 'Want a website built', 'TMontXB', 38, INK) + T(540, 866, 'to bring people in?', 'TMontBlack', 40, BLUED))
    g.append(popg(box, 540, 830, k3))
    k4 = pop(lt, 0.8, 0.4)
    pulse = 1 + 0.035 * math.sin(t * 5) * (lt > 1.3)
    btn = (f'<rect x="270" y="944" width="540" height="110" rx="55" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
           + T(540, 1016, 'Send me a DM', 'TMontBlack', 50, INK))
    g.append(popg(f'<g transform="translate(540,999) scale({pulse:.3f}) translate(-540,-999)">{btn}</g>', 540, 999, k4))
    k5 = pop(lt, 1.05, 0.4)
    g.append(f'<g opacity="{k5:.3f}">' + T(540, 1134, 'thirdhandai.com', 'TMontBold', 44, WHITE) + '</g>')
    for n, key in enumerate(ORDER):
        cx = 220 + n * 160; cy = 1290 + 9 * math.sin(t * 3 + n)
        g.append(popg(roundel(key, cx, cy, 48, WHITE), cx, cy, pop(lt, 1.2 + n * 0.12)))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    lt = t - s
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    a = 1.0 if i == 0 else min(1.0, lt / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    if prev is not None:
        parts.append(stage_bg(prev, t))
        parts.append(f'<g opacity="{1-a:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}{caption(*CAPTIONS[prev], 9) if CAPTIONS[prev] else ""}</g>')
        parts.append(f'<g opacity="{a:.3f}">{stage_bg(i, t)}</g>')
    else:
        parts.append(stage_bg(i, t))
    parts.append(f'<g opacity="{a:.3f}">{SCENE_FN[i](lt, t)}</g>')
    if CAPTIONS[i]: parts.append(caption(*CAPTIONS[i], lt))
    parts.append(header(t, i, lt))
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
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        for n in range(int(round(DUR * FPS))): frame_svg(n / FPS)
        print('check ok'); sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        outdir = os.environ.get('STILLDIR', HERE)
        os.makedirs(outdir, exist_ok=True)
        for tt in [float(x) for x in sys.argv[2:]]:
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=frame_svg(tt).encode(), check=True)
        sys.exit()
    os.makedirs(FRAMEDIR, exist_ok=True)
    N = int(round(DUR * FPS))
    with Pool(os.cpu_count() or 4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
