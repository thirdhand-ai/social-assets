#!/usr/bin/env python3
"""Third Hand AI reel: "Buried on page 5?" (deep sea dive).
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts: made by fonts.py."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()

INK = '#0B1B2E'; WHITE = '#FFFFFF'; YEL = '#FFD23F'; YELD = '#E0A800'; CORAL = '#FF7A59'; PINK = '#FF8FB1'
AQUA = '#3CC6D8'; FOAM = '#BFF3F7'; SAND = '#E2C48C'; SANDD = '#BF9D62'; ROCK = '#33465C'; ROCKL = '#4A6280'
KELP = '#2FA162'; KELPD = '#1D7A47'; BLUE = '#2A73D9'; GREEN = '#1A845C'; ORANGE = '#D9480F'; RED = '#E5484D'
CTA_BLUE = '#1A57B0'

SCENES = [(0.0, 3.2), (3.2, 6.6), (6.6, 10.0), (10.0, 13.4), (13.4, 16.8), (16.8, 20.2), (20.2, 23.6)]
DUR = SCENES[-1][1]
FADE = 0.35

WATER = [('#0D3561', '#020C1A'),   # 1 deep
         ('#1C86B4', '#0A3560'),   # 2 near the surface
         ('#2AA7C9', '#04152B'),   # 3 full column
         ('#2496BC', '#03122A'),   # 4 full column, a bit darker
         ('#0E3866', '#020E1F'),   # 5 deep, sub lights
         ('#1A93C2', '#0A3A68'),   # 6 rising
         ]
TAGS = ['DIVE LOG', 'SONAR PING', 'DEPTH CHECK', 'LOST SIGNAL', 'RESCUE DIVE', 'ASCENDING']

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
def lerp(a, b, k): return a + (b - a) * k
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def back(x):
    x = clamp(x); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'

def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

def pill(cx, cy, text, font, size, fill, txt, stroke=INK, pad=28, h=None, sw=5):
    """Rounded label whose box is sized from the measured text, so text always sits inside."""
    w = tw(text, font, size) + pad * 2
    h = h or size + 30
    return (f'<rect x="{cx-w/2:.1f}" y="{cy-h/2:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
            + T(f'{cx:.1f}', f'{cy + size*0.36:.1f}', esc(text), font, size, txt))

# ---------------- icons (48x48 box centred on 0,0) ----------------
PHONE_D = 'M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z'
PIN_D = 'M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5a2.5 2.5 0 010-5 2.5 2.5 0 010 5z'

def star_pts(cx, cy, R, r=None, rot=-90):
    r = r or R * 0.45
    pts = []
    for k in range(10):
        a = math.radians(rot + k * 36); rr = R if k % 2 == 0 else r
        pts.append(f'{cx + rr*math.cos(a):.1f},{cy + rr*math.sin(a):.1f}')
    return ' '.join(pts)

def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    if kind == 'phone':
        g += f'<path d="{PHONE_D}" transform="translate(-24,-24) scale(2)" fill="{c}"/>'
    elif kind == 'pin':
        g += f'<path d="{PIN_D}" transform="translate(-24,-24) scale(2)" fill="{c}"/>'
    elif kind == 'star':
        g += f'<polygon points="{star_pts(0, 2, 22)}" fill="{c}"/>'
    elif kind == 'clock':
        g += (f'<circle r="19" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M0,-11 V0 L8,6" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
    elif kind == 'photo':
        g += (f'<rect x="-20" y="-16" width="40" height="32" rx="5" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M-15,11 L-5,0 L3,7 L8,2 L15,11 Z" fill="{c}"/><circle cx="7" cy="-7" r="4" fill="{c}"/>')
    elif kind == 'search':
        g += (f'<circle cx="-4" cy="-4" r="13" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M6,6 L17,17" stroke="{c}" stroke-width="6" stroke-linecap="round"/>')
    elif kind == 'bolt':
        g += f'<path d="M4,-22 L-14,4 L-2,4 L-6,22 L14,-6 L2,-6 Z" fill="{c}"/>'
    elif kind == 'lock':
        g += (f'<rect x="-13" y="-4" width="26" height="22" rx="4" fill="{c}"/>'
              f'<path d="M-8,-4 V-10 a8,8 0 0 1 16,0 V-4" fill="none" stroke="{c}" stroke-width="5"/>')
    elif kind == 'shop':
        g += (f'<path d="M-20,-6 L-16,-18 L16,-18 L20,-6 Z" fill="{c}"/>'
              f'<rect x="-16" y="-4" width="32" height="22" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<rect x="-5" y="4" width="10" height="14" fill="{c}"/>')
    return g + '</g>'

# ---------------- ambient water: rays, bubbles, marine snow ----------------
RNG = random.Random(7)
BUBBLES = [(RNG.uniform(30, 1050), RNG.uniform(40, 110), RNG.uniform(0, 1), RNG.uniform(5, 15), RNG.uniform(0, 6)) for _ in range(34)]
SNOW = [(RNG.uniform(0, W), RNG.uniform(0, H), RNG.uniform(10, 26), RNG.uniform(1.5, 3.5), RNG.uniform(0, 6)) for _ in range(70)]

def water(i):
    a, b = WATER[i]
    return (f'<defs><linearGradient id="wt{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>'
            f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#wt{i})"/>')

def rays(t, strength=1.0):
    out = []
    for k, (x, wd, ang) in enumerate(((120, 120, 12), (330, 90, 8), (560, 150, 4), (780, 100, -2), (980, 130, -8))):
        o = strength * (0.07 + 0.05 * math.sin(t * 1.1 + k * 1.7))
        sway = 30 * math.sin(t * 0.5 + k)
        x2 = x + sway + math.tan(math.radians(ang)) * 1300
        out.append(f'<polygon points="{x-wd/2:.1f},0 {x+wd/2:.1f},0 {x2+wd:.1f},1300 {x2-wd:.1f},1300" fill="url(#ray)" opacity="{o:.3f}"/>')
    return ''.join(out)

def bubbles(t, rate=1.0, ymin=0, ymax=H, op=0.7):
    out = []
    span = ymax - ymin
    for x0, sp, ph, r, wp in BUBBLES:
        y = ymax - ((t * sp * rate + ph * span) % span)
        x = x0 + 14 * math.sin(t * 2 + wp)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{FOAM}" fill-opacity="0.12" stroke="{FOAM}" stroke-width="3" opacity="{op}"/>'
                   f'<circle cx="{x-r*0.35:.1f}" cy="{y-r*0.35:.1f}" r="{r*0.25:.1f}" fill="{WHITE}" opacity="{op}"/>')
    return ''.join(out)

def snow(t, op=0.45):
    out = []
    for x0, y0, sp, r, ph in SNOW:
        y = (y0 + t * sp) % H
        x = x0 + 10 * math.sin(t * 0.7 + ph)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{FOAM}" opacity="{op}"/>')
    return ''.join(out)

# ---------------- top HUD: dive cam ----------------
def hud(t, tag, page, lt):
    g = [f'<rect x="0" y="0" width="{W}" height="164" fill="#020C1A" opacity="0.78"/>',
         f'<rect x="0" y="160" width="{W}" height="5" fill="{AQUA}" opacity="0.9"/>']
    on = (t % 1.0) < 0.6
    g.append(f'<circle cx="66" cy="82" r="16" fill="{RED if on else "#5A1E22"}"/>')
    g.append(T(96, 96, 'REC', 'DBungee', 34, WHITE, 'start'))
    secs = int(t)
    g.append(T(96, 138, f'00:{secs:02d}', 'DMontXB', 30, FOAM, 'start'))
    # scene tag
    g.append(pill(470, 82, tag, 'DBungee', 32, '#0A2A4F', YEL, stroke=AQUA, pad=26, h=66, sw=4))
    # depth readout + dial
    g.append(pill(822, 82, f'PAGE {page}', 'DBungee', 32, '#0A2A4F', WHITE, stroke=AQUA, pad=22, h=66, sw=4))
    cx, cy, r = 990, 82, 58
    ticks = ''.join(
        f'<line x1="{cx + (r-8)*math.cos(math.radians(a)):.1f}" y1="{cy + (r-8)*math.sin(math.radians(a)):.1f}" '
        f'x2="{cx + (r-20)*math.cos(math.radians(a)):.1f}" y2="{cy + (r-20)*math.sin(math.radians(a)):.1f}" stroke="{FOAM}" stroke-width="4" stroke-linecap="round"/>'
        for a in range(150, 391, 30))
    ang = 150 + (page - 1) / 4 * 240 + 5 * math.sin(t * 7)
    nx, ny = cx + (r - 18) * math.cos(math.radians(ang)), cy + (r - 18) * math.sin(math.radians(ang))
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#0A2A4F" stroke="{AQUA}" stroke-width="5"/>' + ticks
             + f'<line x1="{cx}" y1="{cy}" x2="{nx:.1f}" y2="{ny:.1f}" stroke="{YEL}" stroke-width="7" stroke-linecap="round"/>'
             + f'<circle cx="{cx}" cy="{cy}" r="9" fill="{YEL}"/>')
    return ''.join(g)

# ---------------- sea creatures ----------------
def fish(x, y, s, col, t, ph=0, flip=False, fin=None):
    wig = 14 * math.sin(t * 10 + ph)
    fin = fin or col
    sx = -s if flip else s
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({sx:.3f},{s:.3f})">'
            f'<path d="M40,0 L76,{-26+wig*0.6:.1f} L70,0 L76,{26+wig*0.6:.1f} Z" fill="{fin}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<ellipse cx="0" cy="0" rx="52" ry="32" fill="{col}" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M-6,-30 Q8,-50 26,-26" fill="{fin}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M10,-26 Q20,0 10,26" fill="none" stroke="{INK}" stroke-width="4" opacity="0.5"/>'
            f'<circle cx="-26" cy="-6" r="9" fill="{WHITE}" stroke="{INK}" stroke-width="3"/><circle cx="-28" cy="-6" r="4.5" fill="{INK}"/>'
            '</g>')

def school(t, y0, n=7, speed=110, s=0.42, col='#FFB547', fin=CORAL, ph=0.0, flip=False):
    out = []
    for k in range(n):
        x = ((t * speed + k * 120 + ph * 600) % 1500) - 210
        if flip: x = W - x
        y = y0 + 34 * ((k * 37) % 5 - 2) / 2 + 8 * math.sin(t * 2 + k)
        out.append(fish(x, y, s, col, t, k, flip=not flip, fin=fin))
    return ''.join(out)

def jelly(x, y, s, t, col=PINK, ph=0):
    bob = 18 * math.sin(t * 1.4 + ph)
    sq = 1 + 0.07 * math.sin(t * 2.8 + ph)
    tent = ''
    for k, dx in enumerate((-30, -10, 10, 30)):
        w = 12 * math.sin(t * 3 + k + ph)
        tent += f'<path d="M{dx},8 q{w:.1f},30 0,60 q{-w:.1f},30 0,60" fill="none" stroke="{col}" stroke-width="7" stroke-linecap="round" opacity="0.85"/>'
    return (f'<g transform="translate({x:.1f},{y+bob:.1f}) scale({s*sq:.3f},{s/sq:.3f})">' + tent +
            f'<path d="M-56,10 Q-56,-60 0,-60 Q56,-60 56,10 Q42,0 28,10 Q14,0 0,10 Q-14,0 -28,10 Q-42,0 -56,10 Z" fill="{col}" fill-opacity="0.8" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M-30,-30 Q-24,-46 -6,-48" stroke="{WHITE}" stroke-width="6" fill="none" stroke-linecap="round" opacity="0.7"/></g>')

def angler(x, y, s, t):
    glow = 0.75 + 0.25 * math.sin(t * 4)
    lure_y = -128 + 6 * math.sin(t * 2)
    bob = 10 * math.sin(t * 1.3)
    return (f'<g transform="translate({x:.1f},{y+bob:.1f}) scale({s:.3f})">'
            f'<circle cx="-118" cy="{lure_y:.1f}" r="{60*glow:.1f}" fill="url(#glow)" opacity="{glow:.2f}"/>'
            f'<path d="M-24,-70 Q-60,-150 -118,{lure_y:.1f}" fill="none" stroke="#3B4A63" stroke-width="7" stroke-linecap="round"/>'
            f'<path d="M80,0 L138,-44 L128,0 L138,44 Z" fill="#2A3850" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<ellipse cx="0" cy="0" rx="96" ry="76" fill="#2A3850" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M-92,8 Q-50,44 -4,22 L-4,40 Q-56,62 -92,26 Z" fill="#1A2233" stroke="{INK}" stroke-width="4"/>'
            + ''.join(f'<path d="M{-86+k*16},{14+k*3} l6,14 l6,-12" fill="{WHITE}" stroke="{INK}" stroke-width="2"/>' for k in range(5))
            + f'<circle cx="-40" cy="-22" r="17" fill="{FOAM}" stroke="{INK}" stroke-width="4"/><circle cx="-44" cy="-22" r="8" fill="{INK}"/>'
            f'<path d="M10,-74 Q24,-100 44,-70" fill="#2A3850" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="-118" cy="{lure_y:.1f}" r="16" fill="{YEL}" stroke="{INK}" stroke-width="4"/></g>')

def crab(x, y, s, t):
    step = math.sin(t * 9)
    legs = ''
    for side in (-1, 1):
        for k in range(3):
            lx = side * (34 + k * 14); ly = 10
            a = 8 * step * (1 if k % 2 else -1)
            legs += f'<path d="M{side*20},{4+k*6} L{lx:.1f},{ly+k*4} L{lx+side*16:.1f},{34+a:.1f}" fill="none" stroke="#C43C2A" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    claw = 6 * math.sin(t * 5)
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">' + legs +
            f'<path d="M-30,-10 L-54,{-40+claw:.1f}" stroke="#C43C2A" stroke-width="9" stroke-linecap="round"/>'
            f'<path d="M30,-10 L54,{-40-claw:.1f}" stroke="#C43C2A" stroke-width="9" stroke-linecap="round"/>'
            f'<circle cx="-56" cy="{-48+claw:.1f}" r="14" fill="{CORAL}" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="56" cy="{-48-claw:.1f}" r="14" fill="{CORAL}" stroke="{INK}" stroke-width="4"/>'
            f'<ellipse cx="0" cy="0" rx="44" ry="28" fill="{CORAL}" stroke="{INK}" stroke-width="5"/>'
            f'<line x1="-12" y1="-24" x2="-14" y2="-44" stroke="{INK}" stroke-width="4"/><line x1="12" y1="-24" x2="14" y2="-44" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="-14" cy="-48" r="8" fill="{WHITE}" stroke="{INK}" stroke-width="3"/><circle cx="14" cy="-48" r="8" fill="{WHITE}" stroke="{INK}" stroke-width="3"/>'
            f'<circle cx="-14" cy="-48" r="3.5" fill="{INK}"/><circle cx="14" cy="-48" r="3.5" fill="{INK}"/>'
            f'<path d="M-10,6 Q0,14 10,6" fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round"/></g>')

def kelp(x0, base, height, t, ph, col=KELP, w=22):
    pts = []
    n = 9
    for k in range(n + 1):
        s = k / n
        x = x0 + 34 * s * math.sin(t * 1.3 + ph + s * 2.4)
        pts.append((x, base - s * height))
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    leaves = ''
    for k in range(2, n, 2):
        x, y = pts[k]
        side = 1 if k % 4 == 0 else -1
        a = side * (40 + 10 * math.sin(t * 2 + k + ph))
        leaves += f'<ellipse cx="{x + side*22:.1f}" cy="{y:.1f}" rx="26" ry="11" transform="rotate({a:.1f} {x + side*22:.1f} {y:.1f})" fill="{col}" stroke="{INK}" stroke-width="4"/>'
    return (f'<path d="{d}" stroke="{INK}" stroke-width="{w+10}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{col}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>' + leaves)

def anemone(x, y, t, col=PINK):
    out = ''
    for k in range(7):
        a = -150 + k * 20 + 8 * math.sin(t * 2.2 + k)
        ex, ey = x + 70 * math.cos(math.radians(a)), y + 70 * math.sin(math.radians(a))
        out += (f'<line x1="{x}" y1="{y}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{INK}" stroke-width="18" stroke-linecap="round"/>'
                f'<line x1="{x}" y1="{y}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{col}" stroke-width="10" stroke-linecap="round"/>')
    return out + f'<ellipse cx="{x}" cy="{y+8}" rx="44" ry="24" fill="#B04A7A" stroke="{INK}" stroke-width="5"/>'

def coral(x, y, s, col=CORAL):
    br = 'M0,0 L0,-70 M0,-40 L-30,-80 M-30,-80 L-30,-110 M0,-50 L32,-90 M32,-90 L50,-120 M32,-90 L20,-128 M0,-70 L-6,-120'
    return (f'<g transform="translate({x},{y}) scale({s})"><path d="{br}" stroke="{INK}" stroke-width="30" stroke-linecap="round" fill="none"/>'
            f'<path d="{br}" stroke="{col}" stroke-width="20" stroke-linecap="round" fill="none"/></g>')

def seafloor(t, dark=0.0):
    g = []
    # back dune
    g.append(f'<path d="M0,1640 C200,1580 360,1610 540,1630 C720,1650 880,1590 1080,1610 L1080,{H} L0,{H} Z" fill="{SANDD}" stroke="{INK}" stroke-width="5"/>')
    g.append(kelp(60, 1720, 190, t, 0.0, KELPD)); g.append(kelp(1020, 1720, 200, t, 1.4, KELPD))
    g.append(kelp(880, 1740, 190, t, 2.2, KELP))
    g.append(coral(260, 1690, 1.0, CORAL)); g.append(coral(640, 1700, 0.8, '#FFB547'))
    g.append(f'<ellipse cx="760" cy="1702" rx="90" ry="46" fill="{ROCK}" stroke="{INK}" stroke-width="5"/><ellipse cx="740" cy="1686" rx="40" ry="14" fill="{ROCKL}"/>')
    g.append(anemone(150, 1736, t))
    # school of fish crossing the seabed
    g.append(school(t, 1630, n=6, speed=120, s=0.40))
    # front dune
    g.append(f'<path d="M0,1760 C180,1720 380,1750 560,1740 C760,1728 900,1770 1080,1740 L1080,{H} L0,{H} Z" fill="{SAND}" stroke="{INK}" stroke-width="5"/>')
    for k in range(9):
        x = 60 + k * 120 + 20 * ((k * 7) % 3); y = 1800 + 30 * ((k * 5) % 3)
        g.append(f'<path d="M{x},{y} q14,-10 28,0" stroke="{SANDD}" stroke-width="5" fill="none" stroke-linecap="round"/>')
    g.append(crab(540 + 300 * math.sin(t * 0.7), 1840, 0.9, t))
    # vent bubbles from the sand
    for k in range(5):
        ph = ((t * 0.9) + k / 5) % 1.0
        g.append(f'<circle cx="{960 + 10*math.sin(t*3+k):.1f}" cy="{1790 - ph*220:.1f}" r="{8 + 6*ph:.1f}" fill="none" stroke="{FOAM}" stroke-width="3" opacity="{0.8*(1-ph):.2f}"/>')
    if dark > 0:
        g.append(f'<rect x="0" y="1560" width="{W}" height="{H-1560}" fill="#020C1A" opacity="{dark:.2f}"/>')
    return ''.join(g)

# ---------------- props ----------------
def shop(x, base, s, t, lit=False, tilt=0.0, sign_on=None, screen=False):
    """Storefront, origin at bottom centre. Footprint 420 wide x 400 tall at scale 1."""
    if sign_on is None: sign_on = lit
    brick = '#D2785A' if lit else '#7A5A5E'
    trim = '#F6EBDD' if lit else '#9AA3B5'
    aw1, aw2 = (BLUE, WHITE) if lit else ('#3E5478', '#8E99AE')
    g = [f'<g transform="translate({x:.1f},{base:.1f}) rotate({tilt:.2f}) scale({s:.3f})">']
    g.append(f'<rect x="-200" y="-300" width="400" height="300" fill="{brick}" stroke="{INK}" stroke-width="6"/>')
    for r in range(5):
        for c in range(4):
            bxx = -190 + c*100 + (50 if r % 2 else 0)
            if bxx + 70 <= 190:
                g.append(f'<rect x="{bxx}" y="{-292 + r*24}" width="70" height="14" rx="3" fill="#000" opacity="0.08"/>')
    # sign board
    g.append(f'<rect x="-170" y="-392" width="340" height="80" rx="14" fill="{trim}" stroke="{INK}" stroke-width="6"/>')
    st = 'YOUR SHOP'
    assert tw(st, 'DBungee', 44) < 300, tw(st, 'DBungee', 44)
    g.append(T(0, -336, st, 'DBungee', 44, INK if sign_on else '#5B6577'))
    # awning
    n = 7; aw = 440 / n
    for k in range(n):
        col = aw1 if k % 2 == 0 else aw2
        x0 = -220 + k * aw
        g.append(f'<path d="M{x0:.1f},-300 L{x0+aw:.1f},-300 L{x0+aw:.1f},-250 Q{x0+aw/2:.1f},-226 {x0:.1f},-250 Z" fill="{col}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    # window
    wincol = '#FFE7A3' if lit else '#3B4E66'
    g.append(f'<rect x="-176" y="-206" width="196" height="150" rx="8" fill="{wincol}" stroke="{INK}" stroke-width="6"/>')
    if screen:
        g.append(f'<rect x="-160" y="-194" width="164" height="72" rx="6" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>'
                 f'<rect x="-158" y="-192" width="160" height="14" rx="5" fill="{BLUE}"/>'
                 f'<rect x="-150" y="-172" width="64" height="40" rx="4" fill="{AQUA}"/>'
                 f'<rect x="-76" y="-170" width="70" height="10" rx="5" fill="#C9D3E3"/><rect x="-76" y="-154" width="52" height="10" rx="5" fill="#C9D3E3"/>'
                 f'<rect x="-76" y="-140" width="56" height="10" rx="5" fill="{GREEN}"/>')
    # open sign hangs inside the window, below the screen area
    ow = tw('OPEN', 'DBungee', 30) + 30
    oc = GREEN if sign_on else '#56606F'
    oy = -114
    g.append(f'<line x1="{-78-ow/2+14:.1f}" y1="{oy}" x2="-78" y2="{oy-14}" stroke="{INK}" stroke-width="3"/><line x1="{-78+ow/2-14:.1f}" y1="{oy}" x2="-78" y2="{oy-14}" stroke="{INK}" stroke-width="3"/>' if not screen else '')
    g.append(f'<rect x="{-78-ow/2:.1f}" y="{oy}" width="{ow:.1f}" height="44" rx="8" fill="{oc}" stroke="{INK}" stroke-width="4"/>'
             + T(-78, oy + 33, 'OPEN', 'DBungee', 30, WHITE if sign_on else '#9AA3B5'))
    # door
    g.append(f'<rect x="56" y="-216" width="120" height="216" rx="8" fill="{"#2F6FB0" if lit else "#34465E"}" stroke="{INK}" stroke-width="6"/>'
             f'<rect x="74" y="-196" width="84" height="80" rx="6" fill="{wincol}" stroke="{INK}" stroke-width="4"/>'
             f'<circle cx="150" cy="-100" r="8" fill="{YEL if lit else "#8A8F9A"}" stroke="{INK}" stroke-width="3"/>')
    if not lit:
        # seaweed and barnacles on a sunken shop
        for k, (sx, hgt) in enumerate(((-188, 120), (38, 80), (190, 140))):
            sw = 10 * math.sin(t * 1.6 + k)
            g.append(f'<path d="M{sx},0 q{sw:.1f},{-hgt/3:.1f} 0,{-hgt*2/3:.1f} q{-sw:.1f},{-hgt/6:.1f} {sw/2:.1f},{-hgt/3:.1f}" stroke="{KELPD}" stroke-width="12" fill="none" stroke-linecap="round"/>')
        for bx, by in ((-150, -268), (120, -274), (40, -240), (-60, -30)):
            g.append(f'<circle cx="{bx}" cy="{by}" r="9" fill="#B9C2CF" stroke="{INK}" stroke-width="3"/><circle cx="{bx}" cy="{by}" r="3" fill="{INK}"/>')
    g.append('</g>')
    return ''.join(g)

def ledge(x, y, w=520):
    return (f'<path d="M{x-w/2},{y+10} Q{x-w/2+30},{y-14} {x-w/4},{y-10} Q{x},{y-20} {x+w/4},{y-12} Q{x+w/2-20},{y-14} {x+w/2},{y+10} '
            f'L{x+w/2-40},{y+56} L{x-w/2+40},{y+56} Z" fill="{ROCK}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
            f'<path d="M{x-w/2+60},{y+6} Q{x-w/4},{y-4} {x},{y+2}" stroke="{ROCKL}" stroke-width="8" fill="none" stroke-linecap="round"/>')

def sub(x, y, s, t, beam=True, claw_to=None):
    """Yellow submarine facing left. Origin at hull centre. Hull 340 x 170 at scale 1."""
    prop = abs(math.sin(t * 14))
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">']
    if beam:
        bo = 0.55 + 0.1 * math.sin(t * 3)
        g.append(f'<polygon points="-176,-10 -760,-230 -760,230" fill="url(#beam)" opacity="{bo:.2f}"/>')
    # propeller
    g.append(f'<rect x="166" y="-12" width="40" height="24" fill="#8A93A6" stroke="{INK}" stroke-width="5"/>'
             f'<ellipse cx="214" cy="0" rx="12" ry="{60*prop+8:.1f}" fill="#B8C1D1" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<path d="M150,-30 L196,-78 L210,-78 L182,-10 Z" fill="{YELD}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    # tower + periscope
    g.append(f'<path d="M-30,-130 L-30,-176 L-6,-176 L-6,-150" fill="none" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>'
             f'<rect x="-50" y="-188" width="34" height="22" rx="6" fill="#8A93A6" stroke="{INK}" stroke-width="4"/>'
             f'<rect x="-70" y="-140" width="150" height="70" rx="22" fill="{YEL}" stroke="{INK}" stroke-width="6"/>')
    # hull
    g.append(f'<rect x="-176" y="-86" width="352" height="172" rx="86" fill="{YEL}" stroke="{INK}" stroke-width="6"/>'
             f'<rect x="-130" y="38" width="300" height="20" rx="10" fill="{BLUE}"/>'
             f'<path d="M-120,-62 Q-60,-80 20,-74" stroke="{WHITE}" stroke-width="10" fill="none" stroke-linecap="round" opacity="0.6"/>')
    for px in (-90, -10, 70):
        g.append(f'<circle cx="{px}" cy="-8" r="30" fill="#8A93A6" stroke="{INK}" stroke-width="5"/>'
                 f'<circle cx="{px}" cy="-8" r="20" fill="{AQUA}" stroke="{INK}" stroke-width="3"/>'
                 f'<path d="M{px-10},-16 Q{px-6},-24 {px+2},-24" stroke="{WHITE}" stroke-width="5" fill="none" stroke-linecap="round"/>')
    # headlight
    g.append(f'<circle cx="-168" cy="-10" r="20" fill="{WHITE}" stroke="{INK}" stroke-width="5"/><circle cx="-168" cy="-10" r="10" fill="#FFF6C8"/>')
    g.append('</g>')
    out = ''.join(g)
    if claw_to:
        ax, ay = x - 90 * s, y + 80 * s
        tx, ty = claw_to
        mx, my = (ax + tx) / 2 + 40, max(ay, ty) + 40
        d = f'M{ax:.1f},{ay:.1f} L{mx:.1f},{my:.1f} L{tx:.1f},{ty:.1f}'
        ang = math.degrees(math.atan2(ty - my, tx - mx))
        op = 14 + 8 * math.sin(t * 6)
        out = (f'<path d="{d}" stroke="{INK}" stroke-width="30" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
               f'<path d="{d}" stroke="#8A93A6" stroke-width="18" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
               f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="16" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
               f'<g transform="translate({tx:.1f},{ty:.1f}) rotate({ang:.1f})">'
               f'<path d="M0,-6 L26,{-6-op:.1f} L40,-4" fill="none" stroke="{INK}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>'
               f'<path d="M0,6 L26,{6+op:.1f} L40,4" fill="none" stroke="{INK}" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>'
               f'<circle r="12" fill="{YEL}" stroke="{INK}" stroke-width="5"/></g>') + out
    return out

# ---------------- caption: a diver's writing slate ----------------
def caption(lines, lt):
    size = 50; lh = 66
    for ln in lines:
        wl = sum(tw(s, 'DMontXB', size) for s, _ in ln)
        assert wl <= 840, (ln, wl)
    bh = 70 + lh * len(lines)
    o = ease((lt - 0.15) / 0.45)
    bx, bw = 80, 920
    y0 = 1300 + (200 - bh) / 2 + 30 * (1 - o)
    txt = []
    for i, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{ORANGE if hl else INK}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 80 + i*lh:.1f}" font-family="DMontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    return (f'<g opacity="{o:.2f}"><rect x="{bx+8}" y="{y0+12:.1f}" width="{bw}" height="{bh}" rx="28" fill="#020C1A" opacity="0.35"/>'
            f'<rect x="{bx}" y="{y0:.1f}" width="{bw}" height="{bh}" rx="28" fill="#F4FBFC" stroke="{INK}" stroke-width="6"/>'
            f'<circle cx="{bx+36}" cy="{y0+36:.1f}" r="9" fill="none" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="{bx+bw-36}" cy="{y0+36:.1f}" r="9" fill="none" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="{540-70}" y="{y0-22:.1f}" width="140" height="40" rx="12" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
            + ''.join(txt) + '</g>')

def glowtext(x, y, s, font, size, fill, glow=YEL, op=0.35):
    return (T(x, y, s, font, size, glow, extra=f'stroke="{glow}" stroke-width="18" stroke-linejoin="round" opacity="{op}"')
            + T(x, y, s, font, size, fill, extra=f'stroke="{INK}" stroke-width="8" stroke-linejoin="round" paint-order="stroke"'))

# ---------------- scenes ----------------
def scene1(lt, t):
    g = [bubbles(t, 0.6, 180, 1300, 0.5), rays(t, 0.6), snow(t), jelly(140, 300, 0.7, t, PINK), jelly(960, 380, 0.55, t, '#B7A4FF', 2.0)]
    k1, k2, k3 = pop(lt, 0.05, 0.4), pop(lt, 0.25, 0.5), pop(lt, 0.5, 0.4)
    g.append(f'<g opacity="{k1:.2f}">' + glowtext(540, 360 - 20 * (1 - k1), 'Buried on', 'DFredBold', 104, WHITE, op=0.0) + '</g>')
    assert tw('PAGE 5', 'DBungee', 190) < 1000, tw('PAGE 5', 'DBungee', 190)
    sc = back(k2)
    pulse = 0.3 + 0.12 * math.sin(t * 4)
    g.append(f'<g opacity="{k2:.2f}" transform="translate(540,560) scale({sc:.3f})">' + glowtext(0, 0, 'PAGE 5', 'DBungee', 190, YEL, op=pulse) + '</g>')
    g.append(f'<g opacity="{k3:.2f}">' + glowtext(540, 704 - 20 * (1 - k3), 'of Google?', 'DFredBold', 104, WHITE, op=0.0) + '</g>')
    g.append(ledge(470, 1196, 560))
    g.append(shop(470, 1200, 0.78, t, lit=False, tilt=-3))
    g.append(angler(860, 960, 0.85, t))
    g.append(caption([cap('Nobody dives *this deep.*')], lt))
    return ''.join(g), 5

def phone_mock(cx, top, lt, t):
    w, h = 560, 860
    x0 = cx - w / 2
    g = [f'<rect x="{x0+10}" y="{top+16}" width="{w}" height="{h}" rx="60" fill="#020C1A" opacity="0.35"/>',
         f'<rect x="{x0}" y="{top}" width="{w}" height="{h}" rx="60" fill="#14223A" stroke="{INK}" stroke-width="6"/>',
         f'<rect x="{x0+22}" y="{top+22}" width="{w-44}" height="{h-44}" rx="42" fill="#F4F7FB"/>',
         f'<rect x="{cx-60}" y="{top+34}" width="120" height="24" rx="12" fill="#14223A"/>']
    # search bar with typing
    q = 'plumber near me'
    n = int(clamp((lt - 0.3) / 1.2) * len(q))
    shown = q[:n]
    cur = '|' if (t % 0.8) < 0.45 and n < len(q) else ''
    bx, by, bw, bh = x0 + 48, top + 96, w - 96, 92
    assert tw(q, 'DMontBold', 36) + 80 < bw - 20
    g.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="46" fill="{WHITE}" stroke="{BLUE}" stroke-width="5"/>'
             + icon('search', bx + 46, by + 46, 0.95, BLUE)
             + T(bx + 86, by + 58, esc(shown + cur), 'DMontBold', 36, INK, 'start'))
    g.append(pill(cx, by + bh + 46, 'example search', 'DMontBold', 30, '#E6EEF9', BLUE, stroke=BLUE, pad=22, h=50, sw=3))
    # results
    for k in range(3):
        kk = pop(lt, 1.6 + k * 0.25, 0.35)
        ry = top + 330 + k * 150 + 20 * (1 - kk)
        g.append(f'<g opacity="{kk:.2f}"><rect x="{bx}" y="{ry:.1f}" width="{bw}" height="124" rx="22" fill="{WHITE}" stroke="#C9D3E3" stroke-width="4"/>'
                 f'<circle cx="{bx+56}" cy="{ry+62:.1f}" r="34" fill="{[BLUE, GREEN, CORAL][k]}"/>'
                 + icon('pin', bx + 56, ry + 62, 0.85)
                 + f'<rect x="{bx+108}" y="{ry+30:.1f}" width="{[230, 200, 250][k]}" height="20" rx="10" fill="#9AA8BD"/>'
                 + ''.join(f'<polygon points="{star_pts(bx+120+s*34, ry+86, 14)}" fill="{YEL}" stroke="{YELD}" stroke-width="2"/>' for s in range(5))
                 + f'<rect x="{bx+300}" y="{ry+76:.1f}" width="{[110, 80, 120][k]}" height="16" rx="8" fill="#C9D3E3"/></g>')
    return ''.join(g)

def scene2(lt, t):
    g = [bubbles(t, 0.8, 180, 1300, 0.45), rays(t, 1.1), snow(t, 0.3)]
    # sonar ping rings from the phone
    for k in range(3):
        ph = ((t * 0.7) + k / 3) % 1.0
        g.append(f'<circle cx="540" cy="680" r="{530 + ph*300:.1f}" fill="none" stroke="{FOAM}" stroke-width="5" opacity="{0.45*(1-ph):.2f}"/>')
    g.append(fish(110 + 30 * math.sin(t), 960, 0.7, '#FFB547', t, fin=CORAL, flip=True))
    g.append(fish(970 - 30 * math.sin(t * 1.2), 360, 0.6, '#7FD1AE', t, 1.0, fin=GREEN))
    g.append(phone_mock(540, 250 + 8 * math.sin(t * 1.5), lt, t))
    g.append(caption([cap('Someone nearby searches'), cap('for *what you do.*')], lt))
    return ''.join(g), 1

DEPTHS = [330, 500, 670, 840, 1010]
def depth_ruler(t, hi=None):
    g = []
    for k, y in enumerate(DEPTHS):
        g.append(f'<line x1="250" y1="{y}" x2="1040" y2="{y}" stroke="{FOAM}" stroke-width="3" stroke-dasharray="14 12" opacity="0.45"/>')
        col = YEL if hi == k else '#0A2A4F'
        tc = INK if hi == k else WHITE
        g.append(pill(140, y, f'PAGE {k+1}', 'DBungee', 30, col, tc, stroke=AQUA, pad=20, h=58, sw=4))
    return ''.join(g)

def result_float(x, y, col, t, ph):
    bob = 8 * math.sin(t * 2 + ph)
    return (f'<g transform="translate({x},{y+bob:.1f})"><rect x="-80" y="-40" width="160" height="80" rx="18" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
            f'<circle cx="-40" cy="0" r="24" fill="{col}"/>' + icon('pin', -40, 0, 0.6)
            + f'<rect x="-6" y="-16" width="66" height="12" rx="6" fill="#9AA8BD"/><rect x="-6" y="6" width="44" height="12" rx="6" fill="#C9D3E3"/></g>')

def scene3(lt, t):
    g = [bubbles(t, 0.6, 180, 1300, 0.4), rays(t, 0.9), snow(t, 0.3), depth_ruler(t, hi=0)]
    # three results float at page 1
    for k, (x, col) in enumerate(((440, BLUE), (650, GREEN), (860, CORAL))):
        kk = pop(lt, 0.2 + k * 0.15, 0.35)
        g.append(f'<g opacity="{kk:.2f}">' + result_float(x, DEPTHS[0] - 64, col, t, k) + '</g>')
    # a search hook only drops to page 1
    hy = 270 + 30 * ease((lt - 0.6) / 0.8) + 6 * math.sin(t * 2.5)
    g.append(f'<line x1="540" y1="164" x2="540" y2="{hy:.1f}" stroke="{WHITE}" stroke-width="4"/>'
             f'<path d="M540,{hy:.1f} v26 a16,16 0 1 1 -24,10" fill="none" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>'
             f'<path d="M540,{hy:.1f} v26 a16,16 0 1 1 -24,10" fill="none" stroke="#C9D3E3" stroke-width="6" stroke-linecap="round"/>')
    # empty pages 2-4: a lone fish wandering
    g.append(fish(700 + 200 * math.sin(t * 0.6), 740, 0.55, '#7FD1AE', t, fin=GREEN, flip=math.cos(t * 0.6) < 0))
    # page 5: the sunken shop
    g.append(ledge(660, 1196, 500))
    g.append(shop(660, 1200, 0.64, t, lit=False, tilt=2))
    zk = (t * 0.8) % 1.0
    g.append(f'<g opacity="{(1-zk)*0.9:.2f}">' + T(880, 1080 - zk * 60, 'z', 'DFredBold', 44 + 14 * zk, FOAM) + '</g>')
    g.append(caption([cap('They pick from the top.'), cap('*Nobody dives to page 5.*')], lt))
    return ''.join(g), 5

def call_card(cx, cy, lt, t):
    w, h = 640, 370
    x0, y0 = cx - w / 2, cy - h / 2
    ring = 1 + 0.08 * abs(math.sin(t * 9))
    g = [f'<rect x="{x0+10}" y="{y0+14}" width="{w}" height="{h}" rx="40" fill="#020C1A" opacity="0.35"/>',
         f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="40" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>']
    g.append(f'<circle cx="{x0+120}" cy="{cy-20}" r="70" fill="{GREEN}" stroke="{INK}" stroke-width="5"/>' + icon('shop', x0 + 120, cy - 20, 1.7))
    g.append(T(x0 + 220, cy - 46, 'Calling...', 'DMontBold', 36, '#5B6577', 'start'))
    assert tw('Shop up top', 'DFredBold', 60) < w - 250
    g.append(T(x0 + 220, cy + 16, 'Shop up top', 'DFredBold', 60, INK, 'start'))
    g.append(pill(x0 + 300, cy + 108, 'example', 'DMontBold', 30, '#E6EEF9', BLUE, stroke=BLUE, pad=20, h=48, sw=3))
    bx, by = x0 + w - 110, cy + 98
    for k in range(2):
        ph = ((t * 1.4) + k / 2) % 1.0
        g.append(f'<circle cx="{bx}" cy="{by}" r="{46 + ph*28:.1f}" fill="none" stroke="{GREEN}" stroke-width="5" opacity="{0.8*(1-ph):.2f}"/>')
    g.append(f'<g transform="translate({bx},{by}) scale({ring:.3f})"><circle r="46" fill="{GREEN}" stroke="{INK}" stroke-width="5"/>' + icon('phone', 0, 0, 1.0) + '</g>')
    return ''.join(g)

def scene4(lt, t):
    g = [bubbles(t, 0.5, 180, 1300, 0.35), rays(t, 0.7), snow(t, 0.35)]
    kk = pop(lt, 0.15, 0.45)
    g.append(f'<g opacity="{kk:.2f}" transform="translate(0,{24*(1-kk):.1f})">' + call_card(540, 420, lt, t) + '</g>')
    # hook pulls the other result up, away from your shop
    g.append(fish(250 + 40 * math.sin(t), 760, 0.5, '#B7A4FF', t, 1.0, fin='#7F6BE0'))
    g.append(jelly(880, 760, 0.5, t, PINK, 1.0))
    g.append(ledge(540, 1196, 560))
    flick = (t * 7) % 3 < 0.6 and lt < 1.4
    g.append(shop(540, 1200, 0.72, t, lit=False, tilt=-2, sign_on=flick))
    g.append(caption([cap('So they *call someone else.*')], lt))
    return ''.join(g), 5

def browser(cx, top, lt, t):
    w, h = 640, 460
    x0 = cx - w / 2
    parts = []
    k0 = pop(lt, 0.9, 0.35); k1 = pop(lt, 1.2, 0.35); k2 = pop(lt, 1.5, 0.35); k3 = pop(lt, 1.8, 0.4)
    glow = 0.25 + 0.1 * math.sin(t * 3)
    parts.append(f'<rect x="{x0-24}" y="{top-24}" width="{w+48}" height="{h+48}" rx="48" fill="{AQUA}" opacity="{glow*k0:.2f}"/>')
    parts.append(f'<g opacity="{k0:.2f}"><rect x="{x0}" y="{top}" width="{w}" height="{h}" rx="30" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>'
                 f'<path d="M{x0},{top+30} a30,30 0 0 1 30,-30 h{w-60} a30,30 0 0 1 30,30 v34 h-{w} Z" fill="{BLUE}" stroke="{INK}" stroke-width="6"/>'
                 + ''.join(f'<circle cx="{x0+36+i*30}" cy="{top+32}" r="9" fill="{WHITE}"/>' for i in range(3))
                 + f'<rect x="{x0+140}" y="{top+14}" width="{w-180}" height="36" rx="18" fill="#E6EEF9"/>' + icon('lock', x0 + 168, top + 32, 0.6, BLUE)
                 + f'<rect x="{x0+194}" y="{top+26}" width="200" height="12" rx="6" fill="#9AA8BD"/></g>')
    # hero photo block
    parts.append(f'<g opacity="{k1:.2f}"><rect x="{x0+30}" y="{top+92}" width="270" height="190" rx="18" fill="#BFE6F0" stroke="{INK}" stroke-width="4"/>'
                 f'<path d="M{x0+30},{top+250} L{x0+110},{top+170} L{x0+170},{top+230} L{x0+210},{top+196} L{x0+300},{top+260} L{x0+300},{top+264} a18,18 0 0 1 -18,18 h-234 a18,18 0 0 1 -18,-18 Z" fill="{GREEN}"/>'
                 f'<circle cx="{x0+240}" cy="{top+140}" r="22" fill="{YEL}"/></g>')
    # headline bars + services
    parts.append(f'<g opacity="{k2:.2f}"><rect x="{x0+330}" y="{top+100}" width="270" height="30" rx="15" fill="{INK}"/>'
                 f'<rect x="{x0+330}" y="{top+146}" width="200" height="30" rx="15" fill="{INK}"/>'
                 f'<rect x="{x0+330}" y="{top+200}" width="250" height="16" rx="8" fill="#C9D3E3"/><rect x="{x0+330}" y="{top+230}" width="220" height="16" rx="8" fill="#C9D3E3"/>'
                 f'<rect x="{x0+330}" y="{top+260}" width="180" height="16" rx="8" fill="#C9D3E3"/></g>')
    # call button + fast badge
    bw = tw('Call now', 'DMontXB', 38) + 110
    pul = 1 + 0.03 * math.sin(t * 6)
    parts.append(f'<g opacity="{k3:.2f}"><g transform="translate({x0+30+bw/2:.1f},{top+360}) scale({pul:.3f})">'
                 f'<rect x="{-bw/2:.1f}" y="-40" width="{bw:.1f}" height="80" rx="40" fill="{GREEN}" stroke="{INK}" stroke-width="5"/>'
                 + icon('phone', -bw / 2 + 46, 0, 0.8) + T(f'{-bw/2+82:.1f}', 13, 'Call now', 'DMontXB', 38, WHITE, 'start') + '</g>'
                 + f'<g transform="translate({x0+w-150},{top+360})"><rect x="-110" y="-40" width="220" height="80" rx="40" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
                 + icon('bolt', -62, 0, 0.9, INK) + T(18, 13, 'Fast', 'DMontXB', 38, INK) + '</g></g>')
    assert tw('Fast', 'DMontXB', 38) < 110
    return ''.join(parts)

def scene5(lt, t):
    g = [bubbles(t, 0.8, 180, 1300, 0.45), rays(t, 0.5), snow(t, 0.35)]
    sx = lerp(1340, 790, ease((lt - 0.0) / 1.1))
    sy = 930 + 12 * math.sin(t * 1.6)
    target = (540 - 320 + 40, 300 + 460 + 10) if lt > 1.0 else None
    if target:
        k = ease((lt - 1.0) / 0.5)
        ax, ay = sx - 90 * 0.62, sy + 80 * 0.62
        target = (lerp(ax - 40, target[0], k), lerp(ay + 20, target[1], k))
    g.append(sub(sx, sy, 0.62, t, beam=True, claw_to=target))
    g.append(browser(540, 300, lt, t))
    g.append(ledge(250, 1196, 420))
    lit = lt > 1.9
    g.append(shop(250, 1200, 0.6, t, lit=lit, tilt=0 if lit else -2))
    g.append(school(t, 800, n=4, speed=90, s=0.35, col='#7FD1AE', fin=GREEN, ph=0.3, flip=True))
    g.append(caption([cap('The fix starts with'), cap('a *clean, fast site.*')], lt))
    return ''.join(g), 5

def buoy(x, y, kind, label, col, k, t, ph):
    sc = back(k)
    bob = 6 * math.sin(t * 2.2 + ph)
    lw = tw(label, 'DMontXB', 34) + 44
    return (f'<g opacity="{clamp(k*2):.2f}" transform="translate({x:.1f},{y+bob:.1f}) scale({sc:.3f})">'
            f'<circle r="72" fill="{col}" stroke="{INK}" stroke-width="6"/>'
            f'<path d="M-46,-40 A60,60 0 0 1 20,-62" stroke="{WHITE}" stroke-width="9" fill="none" stroke-linecap="round" opacity="0.5"/>'
            + icon(kind, 0, 0, 1.45)
            + f'<rect x="{-lw/2:.1f}" y="88" width="{lw:.1f}" height="58" rx="29" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
            + T(0, 129, esc(label), 'DMontXB', 34, INK) + '</g>')

def scene6(lt, t):
    rise = inout((lt - 0.9) / 2.3)
    page = 5 - int(round(4 * rise))
    g = [bubbles(t, 1.4, 180, 1300, 0.5), rays(t, 1.0 + 0.6 * rise), snow(t, 0.3)]
    base = lerp(1200, 1150, rise)
    sc = 0.66
    roof = base - 400 * sc
    items = (('photo', 'Photos', BLUE), ('clock', 'Hours', GREEN), ('star', 'Reviews', CORAL))
    for k, (kind, label, col) in enumerate(items):
        x = 300 + k * 240
        y = lerp(640, 520, rise) - (30 if k == 1 else 0)
        kk = pop(lt, 0.25 + k * 0.22, 0.45)
        if kk > 0:
            attach = 540 + (k - 1) * 110
            g.append(f'<path d="M{x},{y+146:.1f} Q{(x+attach)/2:.1f},{(y+roof)/2+60:.1f} {attach},{roof-6:.1f}" stroke="{FOAM}" stroke-width="5" fill="none" opacity="{kk:.2f}"/>')
    # rising streak bubbles under the shop
    for k in range(10):
        ph = ((t * 1.6) + k / 10) % 1.0
        x = 420 + (k * 29) % 240
        g.append(f'<circle cx="{x}" cy="{base + 40 - ph*180*rise:.1f}" r="{6+4*(k%3)}" fill="none" stroke="{FOAM}" stroke-width="3" opacity="{rise*(1-ph):.2f}"/>')
    g.append(shop(540, base, sc, t, lit=True, screen=True))
    for k, (kind, label, col) in enumerate(items):
        x = 300 + k * 240
        y = lerp(640, 520, rise) - (30 if k == 1 else 0)
        g.append(buoy(x, y, kind, label, col, pop(lt, 0.25 + k * 0.22, 0.45), t, k))
    # sparkles once up
    if rise > 0.8:
        for k, (x, y) in enumerate(((150, 360), (930, 330), (180, 900), (900, 880))):
            r = 18 * (0.6 + 0.4 * math.sin(t * 5 + k))
            g.append(f'<path d="M{x},{y-r:.1f} Q{x},{y} {x+r:.1f},{y} Q{x},{y} {x},{y+r:.1f} Q{x},{y} {x-r:.1f},{y} Q{x},{y} {x},{y-r:.1f} Z" fill="{YEL}" stroke="{INK}" stroke-width="3"/>')
    g.append(caption([cap('Then fill your Google profile'), cap('with *photos, hours, reviews.*')], lt))
    return ''.join(g), page

LOGO = None
def gull(x, y, s, t, ph=0):
    f = 18 * math.sin(t * 6 + ph)
    return (f'<path d="M{x-40*s:.1f},{y+f*s*0.4:.1f} Q{x-20*s:.1f},{y-20*s-f*s:.1f} {x},{y} Q{x+20*s:.1f},{y-20*s-f*s:.1f} {x+40*s:.1f},{y+f*s*0.4:.1f}" '
            f'fill="none" stroke="{INK}" stroke-width="{6*s:.1f}" stroke-linecap="round" stroke-linejoin="round"/>')

def cloud(x, y, s):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s})"><path d="M-90,30 a40,40 0 0 1 20,-70 a54,54 0 0 1 96,-10 a40,40 0 0 1 64,50 a30,30 0 0 1 -10,30 Z" fill="{WHITE}" stroke="{INK}" stroke-width="5"/></g>')

def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = ['<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8FD3FF"/><stop offset="1" stop-color="#D9F2FF"/></linearGradient></defs>',
         f'<rect x="0" y="0" width="{W}" height="420" fill="url(#sky)"/>']
    # sun with turning rays
    rot = t * 20
    g.append(f'<g transform="translate(930,112) rotate({rot:.1f})">' + ''.join(
        f'<rect x="-7" y="-96" width="14" height="30" rx="7" fill="{YEL}" transform="rotate({a})"/>' for a in range(0, 360, 30)) + '</g>')
    g.append(f'<circle cx="930" cy="112" r="52" fill="{YEL}" stroke="{INK}" stroke-width="6"/>')
    g.append(cloud(((t * 40) % 1400) - 200, 318, 0.6)); g.append(cloud(((t * 28 + 700) % 1400) - 200, 300, 0.5))
    g.append(gull(((t * 90 + 300) % 1300) - 100, 236, 1.0, t)); g.append(gull(((t * 90 + 420) % 1300) - 100, 262, 0.8, t, 1.2))
    # sea
    g.append(f'<rect x="0" y="380" width="{W}" height="{H-380}" fill="{CTA_BLUE}"/>')
    g.append(rays(t, 0.5))
    # the sub surfacing at the waterline, behind the wave
    g.append(sub(200, 420 + 8 * math.sin(t * 2), 0.5, t, beam=False))
    pts = ' '.join(f'{x},{396 + 14*math.sin(x/70 + t*3):.1f}' for x in range(0, W + 20, 20))
    g.append(f'<polygon points="0,{H} {pts} {W},{H}" fill="{CTA_BLUE}"/>')
    g.append(f'<polyline points="{pts}" fill="none" stroke="{WHITE}" stroke-width="8" stroke-linecap="round"/>')
    pts2 = ' '.join(f'{x},{430 + 8*math.sin(x/50 - t*2.4):.1f}' for x in range(0, W + 20, 20))
    g.append(f'<polyline points="{pts2}" fill="none" stroke="{FOAM}" stroke-width="5" opacity="0.6"/>')
    k = ease(lt / 0.5)
    lw = 660; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{500 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    for s, y, c in (('Come up where', 830, WHITE), ('locals look.', 940, '#FFE066')):
        assert tw(s, 'DFredBold', 100) < 980, s
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 830, 'Come up where', 'DFredBold', 100, WHITE) + T(540, 940, 'locals look.', 'DFredBold', 100, '#FFE066') + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    assert tw('Send me a DM', 'DMontXB', 54) < 520
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,1080) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-300" y="-62" width="600" height="124" rx="62" fill="#020C1A" opacity="0.3" transform="translate(6,10)"/>'
             f'<rect x="-300" y="-62" width="600" height="124" rx="62" fill="#FFE066" stroke="{INK}" stroke-width="6"/>'
             + T(0, 19, 'Send me a DM', 'DMontXB', 54, INK) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1222, 'thirdhandai.com', 'DMontBold', 42, WHITE) + '</g>')
    g.append(bubbles(t, 0.7, 480, 1560, 0.35))
    g.append(jelly(120, 1300, 0.45, t, PINK)); g.append(jelly(960, 1260, 0.4, t, '#B7A4FF', 1.5))
    return ''.join(g), None

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

DEFS = ('<defs>'
        '<linearGradient id="ray" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#E8FBFF" stop-opacity="1"/><stop offset="1" stop-color="#E8FBFF" stop-opacity="0"/></linearGradient>'
        '<radialGradient id="glow"><stop offset="0" stop-color="#FFF3B0" stop-opacity="1"/><stop offset="0.4" stop-color="#FFD23F" stop-opacity="0.6"/><stop offset="1" stop-color="#FFD23F" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="beam" x1="1" y1="0" x2="0" y2="0"><stop offset="0" stop-color="#FFF6C8" stop-opacity="0.9"/><stop offset="1" stop-color="#FFF6C8" stop-opacity="0"/></linearGradient>'
        '</defs>')

def draw_scene(i, lt, t):
    body, page = SCENE_FN[i](lt, t)
    if i == 6:
        return body + seafloor(t, 0.0)
    dark = [0.35, 0.0, 0.25, 0.25, 0.35, 0.0][i]
    return water(i) + body + seafloor(t, dark) + hud(t, TAGS[i], page, lt)

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    if i > 0 and a < 1:
        parts.append(draw_scene(i - 1, t - SCENES[i - 1][0], t))
    parts.append(f'<g opacity="{a:.3f}">{draw_scene(i, t - s, t)}</g>')
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    out = os.path.join(HERE, 'frames', f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return n

if __name__ == '__main__':
    os.makedirs(os.path.join(HERE, 'frames'), exist_ok=True)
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
