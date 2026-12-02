#!/usr/bin/env python3
"""Third Hand AI reel: "See the Real Thing" (vintage travel posters).
Story: stock photos make a local business look like anywhere; real photos of the storefront, team and work make people want to visit.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (VMont*, VAbril, VBebas, VDeco)."""
import math, random, base64, os, sys, io, subprocess
from multiprocessing import Pool
from PIL import Image, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

NAVY = '#1E2F4D'; NAVYD = '#14213A'; TEAL = '#2B7A78'; TEALD = '#1F5C5A'; CORAL = '#E0603F'; CORALD = '#B8462C'
MUST = '#E9A93A'; MUSTL = '#F4CC72'; SAGE = '#93B48B'; SAGED = '#5E8C6A'; BROWN = '#7A4A2B'; BROWNL = '#A8724A'
CREAM = '#F5E9CF'; PAPER = '#EBD9B2'; SKY = '#A9D3DB'; PEACH = '#F6DDB4'; INK = '#1A1D26'; WHITE = '#FFFFFF'
BLUE = '#2A73D9'; BLUED = '#1450A8'; GREEN = '#1A845C'; GREY = '#8C8F96'; GREYL = '#C8CBD0'; GREYD = '#5C6068'

SCENES = [(0.0, 3.3), (3.3, 6.9), (6.9, 10.3), (10.3, 13.7), (13.7, 17.1), (17.1, 20.9), (20.9, 24.2)]
DUR = SCENES[-1][1]
FADE = 0.35
TOP_H = 310
STAGE_TOP, BAND_TOP = 310, 1470
PX, PY, PW, PH = 80, 548, 920, 878          # poster
AX, AY, AW, AH = 108, 760, 864, 520          # art panel inside the poster

WALLS = ['#F1E3C6', '#E6EEF0', '#F3E1D5', '#E5EDDF', '#F1E6D0', '#E3E9F2', BLUE]
BANNERS = ['NOW DEPARTING', 'STOP 1: STOCK CITY', 'STOP 2: MAPLE ST.', 'STOP 3: THE TEAM', 'STOP 4: THE GOODS', 'STOP 5: YOUR WEBSITE', 'LAST STOP: YOUR DMS']
CAPTIONS = [
    ('Are stock photos *keeping customers away?*', 'eye'),
    ('Stock photos show *people who don\'t work there.*', 'users'),
    ('Show your *real storefront* so people know where to go.', 'store'),
    ('Show the *real team* your customers will meet.', 'team'),
    ('Show your *real work,* not a stock cupcake.', 'camera'),
    ('Before your next site update, *pack these five.*', 'list'),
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
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def back(x):
    x = clamp(x); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def shade(c, k):
    a = [int(c[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(v * k))) for v in a)

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def fit(text, font, size, maxw, floor=30, ls=0):
    def w(sz): return tw(text, font, sz) + ls * max(0, len(text) - 1)
    while w(size) > maxw and size > floor: size -= 1
    assert w(size) <= maxw, (text, size, w(size), maxw)
    return size

def popg(inner, cx, cy, k):
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k*2):.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

# ---------------- grain tile ----------------
def grain_tile():
    rnd = random.Random(7)
    im = Image.new('RGBA', (180, 180), (0, 0, 0, 0)); px = im.load()
    for _ in range(2600):
        x, y = rnd.randrange(180), rnd.randrange(180)
        dark = rnd.random() < 0.6
        px[x, y] = (40, 30, 20, rnd.randint(30, 70)) if dark else (255, 250, 235, rnd.randint(40, 90))
    b = io.BytesIO(); im.save(b, 'PNG')
    return base64.b64encode(b.getvalue()).decode()
GRAIN = grain_tile()
DEFS = (f'<defs><pattern id="grain" width="180" height="180" patternUnits="userSpaceOnUse">'
        f'<image width="180" height="180" href="data:image/png;base64,{GRAIN}"/></pattern>'
        f'<clipPath id="art"><rect x="{AX}" y="{AY}" width="{AW}" height="{AH}" rx="6"/></clipPath>'
        f'<clipPath id="top"><rect x="0" y="0" width="{W}" height="{TOP_H}"/></clipPath>'
        f'<clipPath id="band"><rect x="0" y="{BAND_TOP}" width="{W}" height="{H-BAND_TOP}"/></clipPath></defs>')

# ---------------- icons (about 48x48, centred) ----------------
def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    sw = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    if kind == 'eye':
        g += (f'<path d="M-22,0 Q0,-20 22,0 Q0,20 -22,0 Z" {sw} stroke="{c}" stroke-width="4.5"/>'
              f'<circle r="7" fill="{c}"/>')
    elif kind == 'users':
        for dx in (-11, 11):
            g += f'<circle cx="{dx}" cy="-9" r="7.5" fill="{c}"/><path d="M{dx-13},18 C{dx-13},2 {dx+13},2 {dx+13},18 Z" fill="{c}"/>'
    elif kind == 'store':
        g += (f'<path d="M-20,-16 H20 L22,-4 H-22 Z" fill="{c}"/>'
              f'<path d="M-18,-2 V18 H18 V-2" {sw} stroke="{c}" stroke-width="4.5"/><rect x="-6" y="5" width="12" height="13" fill="{c}"/>')
    elif kind == 'team':
        g += (f'<circle cx="0" cy="-10" r="8" fill="{c}"/><path d="M-13,18 C-13,0 13,0 13,18 Z" fill="{c}"/>'
              f'<circle cx="-17" cy="-4" r="6" fill="{c}"/><path d="M-27,18 C-27,6 -15,4 -12,8 L-14,18 Z" fill="{c}"/>'
              f'<circle cx="17" cy="-4" r="6" fill="{c}"/><path d="M27,18 C27,6 15,4 12,8 L14,18 Z" fill="{c}"/>')
    elif kind == 'camera':
        g += (f'<path d="M-21,-10 H-10 L-6,-16 H6 L10,-10 H21 V16 H-21 Z" {sw} stroke="{c}" stroke-width="4.5"/>'
              f'<circle cx="0" cy="3" r="7" {sw} stroke="{c}" stroke-width="4.5"/>')
    elif kind == 'list':
        for yy in (-13, 0, 13):
            g += f'<path d="M-20,{yy} l3,3 l6,-6" {sw} stroke="{c}" stroke-width="3.5"/><rect x="-5" y="{yy-3}" width="26" height="6" rx="3" fill="{c}"/>'
    elif kind == 'cal':
        g += (f'<rect x="-19" y="-15" width="38" height="34" rx="6" {sw} stroke="{c}" stroke-width="4.5"/>'
              f'<path d="M-19,-4 H19 M-9,-21 v10 M9,-21 v10" {sw} stroke="{c}" stroke-width="4.5"/>'
              f'<path d="M-7,8 a7,7 0 1 0 7,-7" {sw} stroke="{c}" stroke-width="3.5"/><path d="M-1,-3 l2,4 l-5,1" {sw} stroke="{c}" stroke-width="3"/>')
    elif kind == 'bolt':
        g += f'<path d="M4,-22 L-14,4 H-1 L-5,22 L14,-4 H1 Z" fill="{c}"/>'
    elif kind == 'check':
        g += f'<path d="M-14,0 l9,10 l19,-20" {sw} stroke="{c}" stroke-width="7"/>'
    return g + '</g>'

# ---------------- flat poster people (feet at y, height h) ----------------
def person(x, y, h, look, pose='idle', t=0.0, face='smile', sway=0.0):
    u = h
    def P(px, py): return (x + px * u, y + py * u)
    skin = look['skin']; hair = look['hair']; top = look['top']; bot = look['bottom']
    g = []
    sw = math.sin(t * 1.6 + sway) * 0.004 * u if sway is not None else 0
    # back hair
    hs = look.get('hairstyle', 'short')
    hx, hy = P(0, -0.925)
    if hs == 'long':
        g.append(f'<path d="M{hx-0.07*u:.1f},{hy-0.02*u:.1f} Q{hx-0.08*u:.1f},{hy+0.11*u:.1f} {hx-0.06*u:.1f},{hy+0.15*u:.1f} '
                 f'L{hx+0.06*u:.1f},{hy+0.15*u:.1f} Q{hx+0.08*u:.1f},{hy+0.11*u:.1f} {hx+0.07*u:.1f},{hy-0.02*u:.1f} Z" fill="{hair}"/>')
    # legs
    lw = 0.072 * u
    if look.get('outfit') == 'dress':
        legc = look.get('legs', skin)
        for sg in (-1, 1):
            a = P(sg * 0.042, -0.36); b = P(sg * 0.046, -0.045)
            g.append(f'<path d="M{a[0]:.1f},{a[1]:.1f} L{b[0]:.1f},{b[1]:.1f}" stroke="{legc}" stroke-width="{0.05*u:.1f}" stroke-linecap="round"/>')
    else:
        for sg in (-1, 1):
            a = P(sg * 0.048, -0.49); b = P(sg * 0.052, -0.05)
            g.append(f'<path d="M{a[0]:.1f},{a[1]:.1f} L{b[0]:.1f},{b[1]:.1f}" stroke="{bot}" stroke-width="{lw:.1f}" stroke-linecap="round"/>')
    for sg in (-1, 1):
        fx, fy = P(sg * 0.058, -0.022)
        g.append(f'<rect x="{fx-0.045*u:.1f}" y="{fy-0.024*u:.1f}" width="{0.09*u:.1f}" height="{0.04*u:.1f}" rx="{0.018*u:.1f}" fill="{look.get("shoes", INK)}"/>')
    # torso
    def tp(px, py): q = P(px, py); return f'{q[0]:.1f},{q[1]:.1f}'
    torso = (f'M{tp(-0.10,-0.825)} Q{tp(-0.125,-0.82)} {tp(-0.122,-0.78)} L{tp(-0.098,-0.50)} Q{tp(0,-0.475)} {tp(0.098,-0.50)} '
             f'L{tp(0.122,-0.78)} Q{tp(0.125,-0.82)} {tp(0.10,-0.825)} Q{tp(0,-0.84)} {tp(-0.10,-0.825)} Z')
    if look.get('outfit') == 'dress':
        dress = (f'M{tp(-0.10,-0.825)} Q{tp(-0.125,-0.82)} {tp(-0.12,-0.78)} L{tp(-0.09,-0.56)} L{tp(-0.135,-0.33)} '
                 f'Q{tp(0,-0.315)} {tp(0.135,-0.33)} L{tp(0.09,-0.56)} L{tp(0.12,-0.78)} Q{tp(0.125,-0.82)} {tp(0.10,-0.825)} Q{tp(0,-0.84)} {tp(-0.10,-0.825)} Z')
        g.append(f'<path d="{dress}" fill="{top}"/>')
    else:
        g.append(f'<path d="{torso}" fill="{top}"/>')
    of = look.get('outfit', 'casual')
    if of == 'suit':
        g.append(f'<path d="M{tp(-0.04,-0.83)} L{tp(0,-0.70)} L{tp(0.04,-0.83)} Z" fill="{WHITE}"/>')
        g.append(f'<path d="M{tp(-0.012,-0.80)} L{tp(0.012,-0.80)} L{tp(0.016,-0.69)} L{tp(0,-0.665)} L{tp(-0.016,-0.69)} Z" fill="{look.get("tie", CORAL)}"/>')
        g.append(f'<path d="M{tp(0,-0.665)} L{tp(0,-0.50)}" stroke="{shade(top,0.75)}" stroke-width="{0.006*u:.1f}"/>')
    elif of == 'apron':
        ap = look.get('apron', CREAM)
        g.append(f'<path d="M{tp(-0.06,-0.79)} L{tp(0.06,-0.79)} L{tp(0.07,-0.62)} L{tp(0.095,-0.62)} L{tp(0.095,-0.40)} '
                 f'Q{tp(0,-0.385)} {tp(-0.095,-0.40)} L{tp(-0.095,-0.62)} L{tp(-0.07,-0.62)} Z" fill="{ap}"/>')
        g.append(f'<path d="M{tp(-0.06,-0.79)} L{tp(-0.035,-0.85)} M{tp(0.06,-0.79)} L{tp(0.035,-0.85)}" stroke="{ap}" stroke-width="{0.012*u:.1f}"/>')
        g.append(f'<rect x="{P(-0.04,-0.56)[0]:.1f}" y="{P(-0.04,-0.56)[1]:.1f}" width="{0.08*u:.1f}" height="{0.05*u:.1f}" rx="{0.008*u:.1f}" fill="{shade(ap,0.9)}"/>')
    elif of == 'casual':
        g.append(f'<path d="M{tp(-0.035,-0.832)} Q{tp(0,-0.79)} {tp(0.035,-0.832)}" fill="{skin}"/>')
    # arms
    POSE = {
        'idle': ((0.138, -0.64), (0.142, -0.47)),
        'tray': ((0.148, -0.645), (0.128, -0.575)),
        'hip':  ((0.178, -0.66), (0.10, -0.55)),
    }
    for sg in (-1, 1):
        pz = pose if not isinstance(pose, tuple) else (pose[0] if sg < 0 else pose[1])
        (ex, ey), (wx, wy) = POSE[pz]
        s0 = P(sg * 0.108, -0.80); e = P(sg * ex, ey); w_ = P(sg * wx, wy)
        e = (e[0] + sg * sw, e[1]); w_ = (w_[0] + sg * sw, w_[1])
        sl = look.get('sleeve', top)
        g.append(f'<path d="M{s0[0]:.1f},{s0[1]:.1f} L{e[0]:.1f},{e[1]:.1f} L{w_[0]:.1f},{w_[1]:.1f}" stroke="{sl}" stroke-width="{0.054*u:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
        if look.get('short_sleeve'):
            # skin forearm from mid upper arm
            mx, my = (s0[0] + e[0]) / 2 + (e[0] - s0[0]) * 0.25, (s0[1] + e[1]) / 2 + (e[1] - s0[1]) * 0.25
            g.append(f'<path d="M{mx:.1f},{my:.1f} L{e[0]:.1f},{e[1]:.1f} L{w_[0]:.1f},{w_[1]:.1f}" stroke="{skin}" stroke-width="{0.044*u:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
        g.append(f'<circle cx="{w_[0]:.1f}" cy="{w_[1]+0.012*u:.1f}" r="{0.026*u:.1f}" fill="{skin}"/>')
    # neck + head
    nx, ny = P(-0.022, -0.875)
    g.append(f'<rect x="{nx:.1f}" y="{ny:.1f}" width="{0.044*u:.1f}" height="{0.06*u:.1f}" fill="{shade(skin,0.88)}"/>')
    g.append(f'<ellipse cx="{hx:.1f}" cy="{hy:.1f}" rx="{0.058*u:.1f}" ry="{0.068*u:.1f}" fill="{skin}"/>')
    # front hair
    if hs in ('short', 'long', 'bun'):
        g.append(f'<path d="M{hx-0.061*u:.1f},{hy+0.005*u:.1f} Q{hx-0.065*u:.1f},{hy-0.085*u:.1f} {hx:.1f},{hy-0.074*u:.1f} '
                 f'Q{hx+0.065*u:.1f},{hy-0.085*u:.1f} {hx+0.061*u:.1f},{hy+0.005*u:.1f} Q{hx+0.04*u:.1f},{hy-0.04*u:.1f} {hx:.1f},{hy-0.038*u:.1f} '
                 f'Q{hx-0.04*u:.1f},{hy-0.04*u:.1f} {hx-0.061*u:.1f},{hy+0.005*u:.1f} Z" fill="{hair}"/>')
        if hs == 'bun':
            g.append(f'<circle cx="{hx:.1f}" cy="{hy-0.085*u:.1f}" r="{0.03*u:.1f}" fill="{hair}"/>')
    elif hs == 'curly':
        for k in range(7):
            a = math.pi * (1.0 + k / 6)
            g.append(f'<circle cx="{hx+math.cos(a)*0.055*u:.1f}" cy="{hy-0.01*u+math.sin(a)*0.062*u:.1f}" r="{0.026*u:.1f}" fill="{hair}"/>')
    # baker hat
    if look.get('hat') == 'baker':
        hy0 = hy - 0.05 * u
        g.append(f'<rect x="{hx-0.058*u:.1f}" y="{hy0-0.03*u:.1f}" width="{0.116*u:.1f}" height="{0.035*u:.1f}" rx="{0.008*u:.1f}" fill="{WHITE}"/>')
        g.append(f'<path d="M{hx-0.055*u:.1f},{hy0-0.028*u:.1f} Q{hx-0.085*u:.1f},{hy0-0.10*u:.1f} {hx-0.025*u:.1f},{hy0-0.095*u:.1f} '
                 f'Q{hx:.1f},{hy0-0.125*u:.1f} {hx+0.025*u:.1f},{hy0-0.095*u:.1f} Q{hx+0.085*u:.1f},{hy0-0.10*u:.1f} {hx+0.055*u:.1f},{hy0-0.028*u:.1f} Z" fill="{WHITE}"/>')
    elif look.get('hat') == 'cap':
        g.append(f'<path d="M{hx-0.062*u:.1f},{hy-0.02*u:.1f} Q{hx:.1f},{hy-0.11*u:.1f} {hx+0.062*u:.1f},{hy-0.02*u:.1f} Z" fill="{look.get("capc", CORAL)}"/>'
                 f'<path d="M{hx+0.02*u:.1f},{hy-0.024*u:.1f} L{hx+0.095*u:.1f},{hy-0.018*u:.1f}" stroke="{look.get("capc", CORAL)}" stroke-width="{0.016*u:.1f}" stroke-linecap="round"/>')
    # face
    ey_ = hy + 0.004 * u
    g.append(f'<circle cx="{hx-0.022*u:.1f}" cy="{ey_:.1f}" r="{0.0075*u:.1f}" fill="{INK}"/><circle cx="{hx+0.022*u:.1f}" cy="{ey_:.1f}" r="{0.0075*u:.1f}" fill="{INK}"/>')
    if face == 'grin':   # glossy stock-photo grin
        g.append(f'<path d="M{hx-0.028*u:.1f},{hy+0.026*u:.1f} Q{hx:.1f},{hy+0.058*u:.1f} {hx+0.028*u:.1f},{hy+0.026*u:.1f} Z" fill="{WHITE}" stroke="{INK}" stroke-width="{0.004*u:.1f}"/>')
    else:
        g.append(f'<path d="M{hx-0.02*u:.1f},{hy+0.03*u:.1f} Q{hx:.1f},{hy+0.046*u:.1f} {hx+0.02*u:.1f},{hy+0.03*u:.1f}" fill="none" stroke="{INK}" stroke-width="{0.006*u:.1f}" stroke-linecap="round"/>')
    if look.get('cheeks'):
        g.append(f'<circle cx="{hx-0.034*u:.1f}" cy="{hy+0.024*u:.1f}" r="{0.01*u:.1f}" fill="{CORAL}" opacity="0.35"/><circle cx="{hx+0.034*u:.1f}" cy="{hy+0.024*u:.1f}" r="{0.01*u:.1f}" fill="{CORAL}" opacity="0.35"/>')
    return ''.join(g)

CLONE = dict(skin='#E8C3A0', hair='#3B2A20', hairstyle='short', top='#5E6672', bottom='#4A515C', outfit='suit', tie='#8E96A3', shoes='#2A2D33')
BAKERS = [
    dict(skin='#C68B5E', hair='#2B1D16', hairstyle='curly', top=TEAL, bottom=NAVY, outfit='apron', apron=CREAM, shoes=BROWN, hat='baker', short_sleeve=True, cheeks=True),
    dict(skin='#F0CBA8', hair='#B8562E', hairstyle='bun', top=CORAL, bottom='#3A3F55', outfit='apron', apron=CREAM, shoes=NAVY, cheeks=True),
    dict(skin='#8D5A3B', hair='#1E1612', hairstyle='short', top=MUST, bottom=BROWN, outfit='apron', apron=CREAM, shoes=INK, hat='cap', capc=NAVY, short_sleeve=True),
]

# ---------------- top band: biplane with banner ----------------
def top_band(t, i, lt):
    g = ['<linearGradient id="tsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1E3A5C"/><stop offset="1" stop-color="#2B7A78"/></linearGradient>',
         f'<rect x="0" y="0" width="{W}" height="{TOP_H}" fill="url(#tsky)"/>']
    # rising sun with slowly turning rays (background)
    sx, sy = 540, TOP_H
    rays = []
    for k in range(18):
        a = math.radians(k * 20 + t * 6)
        a2 = a + math.radians(8)
        rays.append(f'M{sx},{sy} L{sx+math.cos(a)*900:.1f},{sy+math.sin(a)*900:.1f} L{sx+math.cos(a2)*900:.1f},{sy+math.sin(a2)*900:.1f} Z')
    g.append(f'<g clip-path="url(#top)"><path d="{" ".join(rays)}" fill="#FFFFFF" opacity="0.06"/>')
    g.append(f'<circle cx="{sx}" cy="{sy}" r="74" fill="{MUST}"/><circle cx="{sx}" cy="{sy}" r="54" fill="{MUSTL}"/></g>')
    # clouds drift in the upper lane (above the plane lane)
    for base, yy, sc, sp in [(80, 58, 0.8, 26), (520, 44, 0.6, 18), (880, 66, 0.7, 30)]:
        cx = (base + t * sp) % (W + 260) - 130
        g.append(f'<g transform="translate({cx:.1f},{yy}) scale({sc})"><ellipse rx="64" ry="18" fill="{CREAM}"/>'
                 f'<ellipse cx="-20" cy="-12" rx="30" ry="18" fill="{CREAM}"/><ellipse cx="20" cy="-14" rx="26" ry="20" fill="{CREAM}"/></g>')
    # plane + banner (lane y 118..222)
    dx = 46 * math.sin(t * 0.7); dy = 6 * math.sin(t * 2.1)
    px, py = 820 + dx, 170 + dy
    bx0, bx1 = 130 + dx, 640 + dx; by = 170 + dy
    # rope
    g.append(f'<path d="M{bx1:.1f},{by:.1f} L{px-74:.1f},{py:.1f}" stroke="{CREAM}" stroke-width="3"/>')
    # wavy banner
    n = 24; top_pts = []; bot_pts = []
    for k in range(n + 1):
        x = bx0 + (bx1 - bx0) * k / n
        wv = 7 * math.sin(t * 6 - k * 0.6) * (1 - k / n * 0.7)
        top_pts.append((x, by - 38 + wv)); bot_pts.append((x, by + 38 + wv))
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in top_pts) + ' L' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in reversed(bot_pts)) + ' Z'
    g.append(f'<path d="{d}" fill="{CREAM}"/>')
    g.append(f'<path d="M{bx0+4:.1f},{top_pts[0][1]-8:.1f} V{bot_pts[0][1]+8:.1f}" stroke="{CORAL}" stroke-width="10" stroke-linecap="round"/>')
    def banner_text(txt, op):
        sz = fit(txt, 'VBebas', 54, (bx1 - bx0) - 70, ls=2)
        mid = (bx0 + bx1) / 2 + 6
        wv = 7 * math.sin(t * 6 - 12 * 0.6) * 0.65
        return f'<g opacity="{op:.3f}">' + T(mid, by + wv + sz * 0.35, txt, 'VBebas', sz, NAVY, extra='letter-spacing="2"') + '</g>'
    if i > 0 and lt < FADE:
        a = lt / FADE
        g.append(banner_text(BANNERS[i - 1], 1 - a)); g.append(banner_text(BANNERS[i], a))
    else:
        g.append(banner_text(BANNERS[i], 1))
    # biplane (flying right)
    pl = [f'<g transform="translate({px:.1f},{py:.1f})">',
          f'<rect x="-46" y="-40" width="92" height="10" rx="5" fill="{CORAL}"/>',
          f'<path d="M-30,-30 L-24,2 M26,-30 L20,2" stroke="{NAVYD}" stroke-width="4"/>',
          f'<path d="M-72,-4 Q-72,-14 -60,-14 L44,-14 Q66,-12 70,2 Q66,16 44,16 L-56,16 Q-72,14 -72,-4 Z" fill="{CREAM}"/>',
          f'<path d="M-72,-4 L-84,-22 L-66,-22 L-58,-8 Z" fill="{CORAL}"/>',
          f'<rect x="-50" y="0" width="100" height="10" rx="5" fill="{CORAL}"/>',
          f'<circle cx="-6" cy="-12" r="9" fill="{NAVY}"/>',
          f'<path d="M14,16 L20,30 M-14,16 L-20,30" stroke="{NAVYD}" stroke-width="4"/><circle cx="20" cy="32" r="6" fill="{NAVYD}"/><circle cx="-20" cy="32" r="6" fill="{NAVYD}"/>',
          f'<rect x="68" y="-6" width="8" height="16" rx="3" fill="{NAVYD}"/>']
    pr = abs(math.sin(t * 40)) * 26 + 4
    pl.append(f'<ellipse cx="80" cy="2" rx="4" ry="{pr:.1f}" fill="{CREAM}" opacity="0.85"/>')
    pl.append('</g>')
    g.append(''.join(pl))
    g.append(f'<rect x="0" y="{TOP_H-6}" width="{W}" height="6" fill="{NAVYD}"/>')
    return ''.join(g)

# ---------------- bottom band: train through the hills ----------------
def hills(t, base_y, amp, period, speed, col, seed):
    off = (t * speed) % period
    pts = []
    for k in range(-1, int(W / 40) + 3):
        x = k * 40 - off % 40
        phase = (x + off) / period * 2 * math.pi
        y = base_y - amp * (0.6 + 0.4 * math.sin(phase + seed)) * (0.7 + 0.3 * math.sin(phase * 2.3 + seed * 2))
        pts.append((x, y))
    d = f'M{pts[0][0]:.1f},{H} ' + ' '.join(f'L{x:.1f},{y:.1f}' for x, y in pts) + f' L{pts[-1][0]:.1f},{H} Z'
    return f'<path d="{d}" fill="{col}"/>'

def bottom_band(t):
    g = [f'<g clip-path="url(#band)">',
         '<linearGradient id="bsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F7D9A8"/><stop offset="1" stop-color="#F6E7C8"/></linearGradient>',
         f'<rect x="0" y="{BAND_TOP}" width="{W}" height="{H-BAND_TOP}" fill="url(#bsky)"/>',
         f'<rect x="0" y="{BAND_TOP}" width="{W}" height="10" fill="{NAVY}"/>']
    g.append(hills(t, 1716, 90, 620, 22, '#B9C99A', 0.7))
    g.append(hills(t, 1772, 70, 420, 55, SAGE, 2.1))
    # track bed
    ty = 1838
    g.append(f'<rect x="0" y="{ty-14}" width="{W}" height="{H-ty+14}" fill="{SAGED}"/>')
    g.append(f'<rect x="0" y="{ty}" width="{W}" height="26" fill="{BROWN}"/>')
    off = (t * 260) % 44
    ties = ''.join(f'<rect x="{x0:.1f}" y="{ty+2}" width="18" height="22" rx="3" fill="{shade(BROWN,0.7)}"/>' for x0 in [k * 44 - off for k in range(27)])
    g.append(ties)
    g.append(f'<rect x="0" y="{ty-2}" width="{W}" height="7" fill="{GREYD}"/>')
    # foreground flowers strip
    fy = ty + 26
    g.append(f'<rect x="0" y="{fy}" width="{W}" height="{H-fy}" fill="{SAGED}"/>')
    off2 = (t * 320) % 90
    for k in range(14):
        x0 = k * 90 - off2 + 20
        c = [CORAL, MUST, CREAM][k % 3]
        g.append(f'<circle cx="{x0:.1f}" cy="{fy+22}" r="7" fill="{c}"/><circle cx="{x0+40:.1f}" cy="{fy+38}" r="5" fill="{shade(SAGED,0.8)}"/>')
    # train (stays in frame, bobs on the rails)
    bob = 2.0 * math.sin(t * 18)
    tx = 210 + 18 * math.sin(t * 0.5)
    g.append(train(tx, ty - 6 + bob, t))
    g.append('</g>')
    return ''.join(g)

def wheel(cx, cy, r, t, col):
    a = t * 9
    sp = ''.join(f'<path d="M{cx:.1f},{cy:.1f} L{cx+math.cos(a+k*math.pi/3)*(r-5):.1f},{cy+math.sin(a+k*math.pi/3)*(r-5):.1f}" stroke="{CREAM}" stroke-width="3"/>' for k in range(3))
    return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{col}"/>{sp}<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5" fill="{MUST}"/>'

def train(x, y, t):
    """locomotive on the right (moving right), two coaches behind; y = rail top"""
    g = []
    # coaches
    for k, col in enumerate([TEAL, CORAL]):
        cx0 = x + k * 232
        g.append(f'<rect x="{cx0:.1f}" y="{y-118:.1f}" width="214" height="92" rx="12" fill="{col}"/>')
        g.append(f'<rect x="{cx0-6:.1f}" y="{y-128:.1f}" width="226" height="16" rx="8" fill="{NAVY}"/>')
        for wk in range(3):
            g.append(f'<rect x="{cx0+20+wk*64:.1f}" y="{y-100:.1f}" width="46" height="36" rx="6" fill="{CREAM}"/>')
        g.append(f'<rect x="{cx0:.1f}" y="{y-50:.1f}" width="214" height="8" fill="{MUST}"/>')
        g.append(wheel(cx0 + 44, y - 16, 16, t, NAVYD)); g.append(wheel(cx0 + 170, y - 16, 16, t, NAVYD))
        if k: g.append(f'<rect x="{cx0-18:.1f}" y="{y-42:.1f}" width="18" height="8" fill="{NAVYD}"/>')
    # locomotive
    lx = x + 2 * 232
    g.append(f'<rect x="{lx-18:.1f}" y="{y-42:.1f}" width="18" height="8" fill="{NAVYD}"/>')
    g.append(f'<rect x="{lx:.1f}" y="{y-150:.1f}" width="96" height="124" rx="10" fill="{NAVY}"/>')
    g.append(f'<rect x="{lx+14:.1f}" y="{y-134:.1f}" width="66" height="44" rx="6" fill="{MUSTL}"/>')
    g.append(f'<rect x="{lx-6:.1f}" y="{y-164:.1f}" width="108" height="18" rx="9" fill="{CORAL}"/>')
    g.append(f'<path d="M{lx+96:.1f},{y-104:.1f} H{lx+226:.1f} Q{lx+250:.1f},{y-104:.1f} {lx+250:.1f},{y-80:.1f} V{y-34:.1f} H{lx+96:.1f} Z" fill="{NAVY}"/>')
    g.append(f'<rect x="{lx+130:.1f}" y="{y-144:.1f}" width="30" height="42" rx="4" fill="{NAVYD}"/><rect x="{lx+124:.1f}" y="{y-152:.1f}" width="42" height="12" rx="4" fill="{CORAL}"/>')
    g.append(f'<circle cx="{lx+250:.1f}" cy="{y-70:.1f}" r="12" fill="{MUSTL}"/>')
    g.append(f'<path d="M{lx+250:.1f},{y-34:.1f} L{lx+280:.1f},{y-10:.1f} H{lx+236:.1f} Z" fill="{CORAL}"/>')
    g.append(f'<rect x="{lx+96:.1f}" y="{y-60:.1f}" width="154" height="8" fill="{MUST}"/>')
    for wx, r in ((lx + 40, 22), (lx + 130, 22), (lx + 200, 18)):
        g.append(wheel(wx, y - 22 if r == 22 else y - 18, r, t, NAVYD))
    a = t * 9
    g.append(f'<path d="M{lx+40+math.cos(a)*12:.1f},{y-22+math.sin(a)*12:.1f} L{lx+130+math.cos(a)*12:.1f},{y-22+math.sin(a)*12:.1f}" stroke="{MUST}" stroke-width="6" stroke-linecap="round"/>')
    # steam puffs rising from the chimney, fading before the band top
    for k in range(5):
        ph = (t * 0.9 + k / 5) % 1
        px = lx + 145 - ph * 150; py = y - 160 - ph * 120
        r = 12 + ph * 22
        g.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r:.1f}" fill="{WHITE}" opacity="{(1-ph)*0.8:.2f}"/>')
    return ''.join(g)

# ---------------- stage + poster ----------------
def stage_bg(i, t):
    wall = WALLS[i]
    g = [f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="{wall}"/>']
    return ''.join(g)

def poster(k, head_small, head_big, art, foot, accent, example=False, big_col=NAVY, head_bg=CREAM, foot_bg=None, tilt=0.0):
    """poster frame; art is SVG drawn in the art panel coordinates (clipped)"""
    if k <= 0: return ''
    foot_bg = foot_bg or accent
    g = [f'<rect x="{PX+10}" y="{PY+14}" width="{PW}" height="{PH}" rx="10" fill="#000000" opacity="0.14"/>',
         f'<rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="10" fill="{head_bg}"/>',
         f'<rect x="{PX+12}" y="{PY+12}" width="{PW-24}" height="{PH-24}" rx="6" fill="none" stroke="{accent}" stroke-width="4"/>']
    # heading: small label + big title
    ss = fit(head_small, 'VBebas', 50, AW - 60, ls=10)
    g.append(T(540, PY + 82, head_small, 'VBebas', ss, accent, extra='letter-spacing="10"'))
    bs = fit(head_big, 'VAbril', 100, AW - 40)
    g.append(T(540, AY - 0.34 * bs - 8, head_big, 'VAbril', bs, big_col))
    # art panel
    g.append(f'<g clip-path="url(#art)">{art}</g>')
    # footer band
    fy0 = AY + AH + 16; fh = PY + PH - 28 - fy0
    g.append(f'<rect x="{AX}" y="{fy0}" width="{AW}" height="{fh}" rx="6" fill="{foot_bg}"/>')
    if example:
        tag_w = 176
        fs = fit(foot, 'VMontXB', 40, AW - tag_w - 70)
        g.append(T(AX + 28, fy0 + fh / 2 + fs * 0.36, foot, 'VMontXB', fs, CREAM, 'start'))
        tx0 = AX + AW - tag_w - 20
        g.append(f'<rect x="{tx0}" y="{fy0+fh/2-26:.1f}" width="{tag_w}" height="52" rx="26" fill="{CREAM}"/>')
        g.append(T(tx0 + tag_w / 2, fy0 + fh / 2 + 11, 'EXAMPLE', 'VBebas', 34, foot_bg, extra='letter-spacing="3"'))
    else:
        fs = fit(foot, 'VMontXB', 40, AW - 60)
        g.append(T(540, fy0 + fh / 2 + fs * 0.36, foot, 'VMontXB', fs, CREAM))
    g.append(f'<rect x="{PX}" y="{PY}" width="{PW}" height="{PH}" rx="10" fill="url(#grain)"/>')
    inner = ''.join(g)
    cx, cy = PX + PW / 2, PY + PH / 2
    s = 0.92 + 0.08 * ease(k)
    return f'<g opacity="{clamp(k*1.6):.3f}" transform="translate({cx},{cy + (1-ease(k))*40:.1f}) rotate({tilt:.2f}) scale({s:.3f}) translate({-cx},{-cy})">{inner}</g>'

def art_sky(top, bot, t, clouds=True, sun=None):
    g = [f'<linearGradient id="as{top[1:]}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bot}"/></linearGradient>',
         f'<rect x="{AX}" y="{AY}" width="{AW}" height="{AH}" fill="url(#as{top[1:]})"/>']
    if sun:
        g.append(f'<circle cx="{sun[0]}" cy="{sun[1]}" r="{sun[2]}" fill="{sun[3]}"/>')
    return ''.join(g)

def stamp(cx, cy, lines, k, col=CORAL, rot=-8):
    """rubber stamp, two short lines, about 210 x 150"""
    if k <= 0: return ''
    fs = min(fit(l, 'VBebas', 60, 160, ls=3) for l in lines)
    wdt, hgt = 210, 150
    txt = T(0, -6, lines[0], 'VBebas', fs, col, extra='letter-spacing="3"') + T(0, -6 + fs * 0.95, lines[1], 'VBebas', fs, col, extra='letter-spacing="3"')
    inner = (f'<g transform="translate({cx},{cy}) rotate({rot})">'
             f'<rect x="{-wdt/2}" y="{-hgt/2}" width="{wdt}" height="{hgt}" rx="12" fill="{CREAM}" stroke="{col}" stroke-width="7"/>'
             f'<rect x="{-wdt/2+12}" y="{-hgt/2+12}" width="{wdt-24}" height="{hgt-24}" rx="6" fill="none" stroke="{col}" stroke-width="3"/>'
             + txt + '</g>')
    s = 0.7 + 0.3 * ease(k)   # grows to its final size, never larger, so it stays inside the poster
    return f'<g opacity="{clamp(k*2):.3f}" transform="translate({cx},{cy}) scale({s:.3f}) translate({-cx},{-cy})">{inner}</g>'

# ---------------- captions (ticket stub) ----------------
def caption(text, kind, lt):
    if not text: return ''
    k = pop(lt, 0.05, 0.4)
    x0, y0, w, h = 40, 334, 1000, 180
    parts = []; hl = False
    for p in text.split('*'):
        if p: parts.append((p, hl))
        hl = not hl
    size = 46; maxw = w - 236
    words = [(wd, hlb) for seg, hlb in parts for wd in seg.split(' ') if wd]
    def wrap(sz):
        lines = [[]]; cur = 0
        for wd, hlb in words:
            ww = tw(wd + ' ', 'VMontXB', sz)
            if cur + ww - tw(' ', 'VMontXB', sz) > maxw and lines[-1]:
                lines.append([]); cur = 0
            lines[-1].append((wd, hlb)); cur += ww
        return lines
    lines = wrap(size)
    while len(lines) > 2: size -= 2; lines = wrap(size)
    if len(lines) == 2:   # balance the two lines so no word sits alone
        def lw(ws): return tw(' '.join(w for w, _ in ws), 'VMontXB', size)
        best = None
        for cut in range(1, len(words)):
            a, b = words[:cut], words[cut:]
            m = max(lw(a), lw(b))
            if m <= maxw and (best is None or m < best[0]): best = (m, [a, b])
        lines = best[1]
    for ln in lines:
        assert tw(' '.join(w for w, _ in ln), 'VMontXB', size) <= maxw, ln
    r = 22  # ticket notches on left and right
    d = (f'M{x0+14},{y0} H{x0+w-14} Q{x0+w},{y0} {x0+w},{y0+14} V{y0+h/2-r} A{r},{r} 0 0 0 {x0+w},{y0+h/2+r} V{y0+h-14} '
         f'Q{x0+w},{y0+h} {x0+w-14},{y0+h} H{x0+14} Q{x0},{y0+h} {x0},{y0+h-14} V{y0+h/2+r} A{r},{r} 0 0 0 {x0},{y0+h/2-r} V{y0+14} Q{x0},{y0} {x0+14},{y0} Z')
    inner = [f'<path d="{d}" fill="{CREAM}"/>',
             f'<path d="M{x0+196},{y0+18} V{y0+h-18}" stroke="{PAPER}" stroke-width="4" stroke-dasharray="10 8"/>',
             f'<circle cx="{x0+108}" cy="{y0+h/2}" r="60" fill="{CORAL}"/>',
             icon(kind, x0 + 108, y0 + h / 2, 1.55, CREAM)]
    lh = size * 1.22
    ty = y0 + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for li, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{CORALD if hlb else NAVY}">{esc(wd)} </tspan>' for wd, hlb in ln)
        inner.append(f'<text x="{x0+222}" y="{ty+li*lh:.1f}" font-family="VMontXB" font-size="{size}" text-anchor="start" xml:space="preserve">{spans}</text>')
    dx = (1 - ease(k)) * -40
    return f'<g opacity="{clamp(k*1.5):.3f}" transform="translate({dx:.1f},0)">{"".join(inner)}</g>'

# ---------------- scenes ----------------
def office_art(t, lt, cover=False):
    """generic stock scene: grey office, identical grinning people on the left two thirds, plain wall on the right"""
    g = [art_sky('#DDE2E8', '#C9CFD8', t)]
    for c in range(3):
        g.append(f'<rect x="{AX+24+c*196}" y="{AY+30}" width="172" height="250" rx="4" fill="#EEF2F6"/>')
        g.append(f'<path d="M{AX+110+c*196},{AY+30} V{AY+280}" stroke="#D3D9E1" stroke-width="5"/>')
    g.append(f'<rect x="{AX}" y="{AY+AH-70}" width="{AW}" height="70" fill="#AEB5BF"/>')
    for j, x in enumerate((AX + 120, AX + 300, AX + 480)):
        g.append(person(x, AY + AH - 36, 390, CLONE, 'idle', t, 'grin', sway=0.0))
    if cover:
        # generic potted plant on the right
        px0 = AX + 730
        g.append(f'<rect x="{px0}" y="{AY+AH-150}" width="64" height="84" rx="6" fill="#8C939D"/>')
        for k in range(3):
            cx = px0 + 32 + (k - 1) * 22
            g.append(f'<ellipse cx="{cx}" cy="{AY+AH-188}" rx="18" ry="36" fill="#7E9A88" transform="rotate({(k-1)*22},{cx},{AY+AH-160})"/>')
        # swinging price-tag style label
        ang = 5 * math.sin(t * 2.2)
        hx, hy = AX + 760, AY + 40
        tag = (f'<circle cx="{hx}" cy="{hy}" r="7" fill="{GREYD}"/><path d="M{hx},{hy} L{hx},{hy+40}" stroke="{GREYD}" stroke-width="3"/>'
               f'<path d="M{hx-90},{hy+60} L{hx-20},{hy+40} H{hx+20} L{hx+90},{hy+60} V{hy+180} H{hx-90} Z" fill="{CREAM}"/>'
               f'<circle cx="{hx}" cy="{hy+56}" r="8" fill="#C9CFD8"/>'
               + T(hx, hy + 118, 'STOCK', 'VBebas', 52, CORAL, extra='letter-spacing="3"')
               + T(hx, hy + 160, 'PHOTO', 'VBebas', 40, NAVY, extra='letter-spacing="3"'))
        g.append(f'<g transform="rotate({ang:.2f},{hx},{hy})">{tag}</g>')
    return ''.join(g)

def scene1(lt, t):
    k = pop(lt, 0.0, 0.5)
    art = office_art(t, lt, cover=True)
    return poster(k, 'WELCOME TO', 'Anywhere, USA', art, 'Looks like every other website', TEAL, big_col=CORAL)

def scene2(lt, t):
    k = pop(lt, 0.0, 0.45)
    art = office_art(t, lt)
    art += stamp(AX + 735, AY + 128, ('SEEN IT', 'BEFORE?'), pop(lt, 1.3, 0.25), CORAL, -7)
    art += stamp(AX + 735, AY + 330, ('WHO ARE', 'THEY?'), pop(lt, 2.1, 0.25), NAVY, 6)
    g = poster(k, 'VISIT', 'Maple St. Bakery', art, 'Wait, is this a bakery or an office?', NAVY, example=True, big_col=BROWN)
    return g

def storefront_art(t, lt):
    g = [art_sky('#9CCFD9', '#D9EEF0', t, sun=(AX + 80, AY + 70, 34, MUSTL))]
    # neighbouring buildings
    g.append(f'<rect x="{AX}" y="{AY+150}" width="140" height="{AH-150}" fill="{SAGED}"/>')
    g.append(f'<rect x="{AX+AW-140}" y="{AY+120}" width="140" height="{AH-120}" fill="{TEALD}"/>')
    for r in range(3):
        g.append(f'<rect x="{AX+30}" y="{AY+190+r*90}" width="80" height="54" rx="4" fill="{PEACH}"/>')
        g.append(f'<rect x="{AX+AW-110}" y="{AY+160+r*90}" width="80" height="54" rx="4" fill="{PEACH}"/>')
    # bakery building
    bx0, bx1 = AX + 160, AX + AW - 160
    g.append(f'<rect x="{bx0}" y="{AY+100}" width="{bx1-bx0}" height="{AH-100}" fill="{CORAL}"/>')
    g.append(f'<rect x="{bx0-10}" y="{AY+88}" width="{bx1-bx0+20}" height="22" fill="{CORALD}"/>')
    # sign board
    sx0, sx1 = bx0 + 40, bx1 - 40
    g.append(f'<rect x="{sx0}" y="{AY+130}" width="{sx1-sx0}" height="84" rx="10" fill="{NAVY}"/>')
    fs = fit('MAPLE ST. BAKERY', 'VDeco', 50, sx1 - sx0 - 50)
    g.append(T((sx0 + sx1) / 2, AY + 172 + fs * 0.36, 'MAPLE ST. BAKERY', 'VDeco', fs, MUSTL))
    # striped awning, scalloped edge that flutters a little
    ay0 = AY + 238
    stripes = 8; sw_ = (bx1 - bx0 + 30) / stripes
    for s in range(stripes):
        c = CREAM if s % 2 else TEAL
        g.append(f'<path d="M{bx0-15+s*sw_:.1f},{ay0} H{bx0-15+(s+1)*sw_:.1f} L{bx0-15+(s+1)*sw_:.1f},{ay0+60} L{bx0-15+s*sw_:.1f},{ay0+60} Z" fill="{c}"/>')
        fl = 3 * math.sin(t * 4 + s)
        g.append(f'<path d="M{bx0-15+s*sw_:.1f},{ay0+60} Q{bx0-15+(s+0.5)*sw_:.1f},{ay0+86+fl:.1f} {bx0-15+(s+1)*sw_:.1f},{ay0+60} Z" fill="{c}"/>')
    # windows with bread + door
    wy0 = AY + 340
    for wx in (bx0 + 36, bx1 - 36 - 170):
        g.append(f'<rect x="{wx}" y="{wy0}" width="170" height="130" rx="8" fill="{PEACH}"/>')
        g.append(f'<rect x="{wx+14}" y="{wy0+96}" width="142" height="10" fill="{BROWNL}"/>')
        for b in range(3):
            g.append(f'<ellipse cx="{wx+38+b*47}" cy="{wy0+80}" rx="20" ry="15" fill="{BROWNL}"/><path d="M{wx+28+b*47},{wy0+76} l8,-6 M{wx+38+b*47},{wy0+78} l8,-6" stroke="{BROWN}" stroke-width="3"/>')
    dx0 = (bx0 + bx1) / 2 - 62
    g.append(f'<rect x="{dx0}" y="{wy0-6}" width="124" height="{AY+AH-wy0+6}" rx="10" fill="{NAVY}"/>')
    g.append(f'<rect x="{dx0+18}" y="{wy0+4}" width="88" height="80" rx="6" fill="{PEACH}"/>')
    g.append(f'<circle cx="{dx0+100}" cy="{wy0+120}" r="7" fill="{MUST}"/>')
    # OPEN sign swinging in the door window
    sang = 6 * math.sin(t * 3)
    g.append(f'<g transform="rotate({sang:.1f},{dx0+62},{wy0+16})"><path d="M{dx0+44},{wy0+16} L{dx0+62},{wy0+8} L{dx0+80},{wy0+16}" stroke="{INK}" stroke-width="2" fill="none"/>'
             f'<rect x="{dx0+30}" y="{wy0+18}" width="64" height="34" rx="5" fill="{CORAL}"/>' + T(dx0 + 62, wy0 + 46, 'OPEN', 'VBebas', 30, CREAM) + '</g>')
    # sidewalk
    g.append(f'<rect x="{AX}" y="{AY+AH-22}" width="{AW}" height="22" fill="#CFC6B6"/>')
    # sun rays
    for r in range(8):
        a = math.radians(r * 45 + t * 20)
        cx, cy = AX + 80, AY + 70
        g.append(f'<path d="M{cx+math.cos(a)*44:.1f},{cy+math.sin(a)*44:.1f} L{cx+math.cos(a)*58:.1f},{cy+math.sin(a)*58:.1f}" stroke="{MUSTL}" stroke-width="6" stroke-linecap="round"/>')
    return ''.join(g)

def scene3(lt, t):
    k = pop(lt, 0.0, 0.45)
    return poster(k, 'VISIT', '14 Maple Street', storefront_art(t, lt), 'Look for the striped awning.', TEAL, example=True, big_col=CORAL)

def team_art(t, lt):
    g = [art_sky('#F3D7A6', '#F7E8C8', t)]
    # bakery interior: shelf of loaves + counter
    g.append(f'<rect x="{AX}" y="{AY+40}" width="{AW}" height="16" fill="{BROWN}"/>')
    for b in range(9):
        g.append(f'<ellipse cx="{AX+60+b*94}" cy="{AY+28}" rx="34" ry="16" fill="{BROWNL}"/>')
    # pendant lamps between the bakers, swinging gently
    for j, lx in enumerate((AX + 316, AX + 548)):
        ang = 4 * math.sin(t * 1.8 + j)
        s_ = f'<path d="M{lx},{AY+56} V{AY+120}" stroke="{NAVY}" stroke-width="4"/>'
        s_ += f'<path d="M{lx-34},{AY+150} Q{lx-30},{AY+118} {lx},{AY+116} Q{lx+30},{AY+118} {lx+34},{AY+150} Z" fill="{TEAL}"/>'
        s_ += f'<ellipse cx="{lx}" cy="{AY+152}" rx="16" ry="7" fill="{MUSTL}"/>'
        g.append(f'<g transform="rotate({ang:.2f},{lx},{AY+56})">{s_}</g>')
    g.append(f'<rect x="{AX}" y="{AY+AH-90}" width="{AW}" height="90" fill="{TEALD}"/>')
    g.append(f'<rect x="{AX}" y="{AY+AH-96}" width="{AW}" height="12" fill="{MUST}"/>')
    hh = 360
    feet = AY + AH - 26
    xs = [AX + 200, AX + AW / 2, AX + AW - 200]
    poses = ['idle', 'tray', 'idle']
    for j, (x, lk, pz) in enumerate(zip(xs, BAKERS, poses)):
        g.append(person(x, feet, hh, lk, pz, t, 'smile', sway=j * 1.3))
        if pz == 'tray':
            ty = feet - 0.60 * hh
            g.append(f'<rect x="{x-0.17*hh:.1f}" y="{ty:.1f}" width="{0.34*hh:.1f}" height="{0.022*hh:.1f}" rx="3" fill="{GREYD}"/>')
            for b in range(3):
                bx = x - 0.11 * hh + b * 0.11 * hh
                g.append(f'<ellipse cx="{bx:.1f}" cy="{ty-0.028*hh:.1f}" rx="{0.045*hh:.1f}" ry="{0.03*hh:.1f}" fill="{BROWNL}"/>')
            # steam
            for s in range(2):
                ph = (lt * 0.8 + s * 0.5) % 1
                sx = x - 0.05 * hh + s * 0.1 * hh
                g.append(f'<path d="M{sx:.1f},{ty-0.07*hh-ph*30:.1f} q8,-12 0,-24 q-8,-12 0,-24" stroke="{WHITE}" stroke-width="5" fill="none" stroke-linecap="round" opacity="{(1-ph)*0.9:.2f}"/>')
    return ''.join(g)

def scene4(lt, t):
    k = pop(lt, 0.0, 0.45)
    names = ['Dana', 'Rosa', 'Marcus']
    g = poster(k, 'MEET THE BAKERS', 'Dana, Rosa & Marcus', team_art(t, lt), 'The faces behind the counter.', CORAL, example=True, big_col=TEAL)
    return g

def case_art(t, lt):
    g = [art_sky('#2B7A78', '#1F5C5A', t)]
    # glass display case with three shelves
    cx0, cx1 = AX + 40, AX + AW - 40
    g.append(f'<rect x="{cx0}" y="{AY+40}" width="{cx1-cx0}" height="{AH-60}" rx="18" fill="{CREAM}"/>')
    g.append(f'<rect x="{cx0+16}" y="{AY+56}" width="{cx1-cx0-32}" height="{AH-110}" rx="10" fill="#FFF8E8"/>')
    shelves = [AY + 190, AY + 330, AY + 440]
    for sy in shelves:
        g.append(f'<rect x="{cx0+16}" y="{sy}" width="{cx1-cx0-32}" height="12" fill="{BROWNL}"/>')
    # row 1: croissants
    for b in range(5):
        x = cx0 + 100 + b * 150; y = shelves[0] - 26
        g.append(f'<path d="M{x-50},{y+16} Q{x-44},{y-30} {x},{y-34} Q{x+44},{y-30} {x+50},{y+16} Q{x},{y+4} {x-50},{y+16} Z" fill="{MUST}"/>')
        for c in (-24, 0, 24):
            g.append(f'<path d="M{x+c},{y-28} Q{x+c+6},{y-6} {x+c},{y+8}" stroke="{BROWNL}" stroke-width="4" fill="none"/>')
    # row 2: cinnamon rolls
    for b in range(5):
        x = cx0 + 100 + b * 150; y = shelves[1] - 40
        g.append(f'<circle cx="{x}" cy="{y}" r="38" fill="{BROWNL}"/>')
        g.append(f'<path d="M{x},{y} m-4,0 a6,6 0 1 1 10,4 a14,14 0 1 1 -20,-10 a22,22 0 1 1 30,18" stroke="{CREAM}" stroke-width="6" fill="none" stroke-linecap="round"/>')
    # row 3: a cake and loaves (shelf sits near the bottom)
    x = cx0 + 160; y = shelves[2]
    g.append(f'<rect x="{x-80}" y="{y-66}" width="160" height="66" rx="10" fill="{CORAL}"/>')
    g.append(f'<rect x="{x-80}" y="{y-66}" width="160" height="20" rx="10" fill="{CREAM}"/>')
    for c in range(5):
        g.append(f'<circle cx="{x-60+c*30}" cy="{y-72}" r="7" fill="{CORALD}"/>')
    for b in range(3):
        lx = cx0 + 400 + b * 140
        g.append(f'<ellipse cx="{lx}" cy="{y-30}" rx="58" ry="30" fill="{BROWNL}"/>')
        for c in (-20, 0, 20):
            g.append(f'<path d="M{lx+c-8},{y-46} l14,-10" stroke="{BROWN}" stroke-width="5" stroke-linecap="round"/>')
    # steam over the rolls
    for s in range(3):
        ph = (lt * 0.7 + s / 3) % 1
        sx = cx0 + 100 + s * 300
        g.append(f'<path d="M{sx:.1f},{AY+120-ph*16:.1f} q6,-8 0,-16 q-6,-8 0,-16" stroke="{BROWNL}" stroke-width="5" fill="none" stroke-linecap="round" opacity="{(1-ph)*0.7:.2f}"/>')
    return ''.join(g)

def scene5(lt, t):
    k = pop(lt, 0.0, 0.45)
    return poster(k, 'TASTE THE', 'Real Thing', case_art(t, lt), 'Baked here this morning.', BROWN, example=True, big_col=CORAL)

TIPS = [('store', 'Your storefront', 'so they can find you', TEAL),
        ('team', 'Your team', 'the people they\'ll meet', CORAL),
        ('camera', 'Your real work', 'what you actually make', MUST),
        ('cal', 'Keep them current', 'swap out old photos', NAVY),
        ('bolt', 'Compress them', 'so pages load fast', GREEN)]

def scene6(lt, t):
    k = pop(lt, 0.0, 0.4)
    # luggage tag / ticket
    x0, y0, w, h = 70, 556, 940, 870
    g = [f'<rect x="{x0+10}" y="{y0+14}" width="{w}" height="{h}" rx="28" fill="#000000" opacity="0.12"/>',
         f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="28" fill="{CREAM}"/>',
         f'<rect x="{x0}" y="{y0}" width="{w}" height="130" rx="28" fill="{NAVY}"/><rect x="{x0}" y="{y0+100}" width="{w}" height="30" fill="{NAVY}"/>',
         f'<circle cx="{x0+70}" cy="{y0+65}" r="22" fill="{CREAM}"/><circle cx="{x0+70}" cy="{y0+65}" r="11" fill="{NAVY}"/>']
    hs = fit('PHOTO PACKING LIST', 'VBebas', 76, w - 220, ls=6)
    g.append(T(x0 + w / 2 + 30, y0 + 65 + hs * 0.36, 'PHOTO PACKING LIST', 'VBebas', hs, MUSTL, extra='letter-spacing="6"'))
    rh = 132; ry0 = y0 + 146
    for j, (ic, t1, t2, col) in enumerate(TIPS):
        y = ry0 + j * (rh + 10)
        kk = pop(lt, 0.25 + j * 0.42, 0.3)
        row = [f'<rect x="{x0+30}" y="{y}" width="{w-60}" height="{rh}" rx="20" fill="{PAPER if j % 2 == 0 else "#F0E1C0"}"/>',
               f'<circle cx="{x0+106}" cy="{y+rh/2}" r="50" fill="{col}"/>', icon(ic, x0 + 106, y + rh / 2, 1.45, CREAM),
               T(x0 + 180, y + 58, t1, 'VMontXB', fit(t1, 'VMontXB', 46, 560), NAVY, 'start'),
               T(x0 + 180, y + 102, t2, 'VMontSemi', fit(t2, 'VMontSemi', 34, 560), shade(NAVY, 1.3), 'start')]
        # check stamp
        kc = pop(lt, 0.45 + j * 0.42, 0.25)
        if kc > 0:
            cxs, cys = x0 + w - 110, y + rh / 2
            row.append(popg(f'<circle cx="{cxs}" cy="{cys}" r="44" fill="none" stroke="{CORAL}" stroke-width="6"/>' + icon('check', cxs, cys, 1.5, CORAL), cxs, cys, kc))
        g.append(f'<g opacity="{clamp(kk*1.5):.3f}">{"".join(row)}</g>')
    g.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="28" fill="url(#grain)"/>')
    cx, cy = x0 + w / 2, y0 + h / 2
    return f'<g opacity="{clamp(k*1.6):.3f}" transform="translate(0,{(1-ease(k))*40:.1f})">{"".join(g)}</g>'

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    # deco sunburst on brand blue
    rays = []
    for kr in range(24):
        a = math.radians(kr * 15 + t * 4); a2 = a + math.radians(7)
        rays.append(f'M540,900 L{540+math.cos(a)*1400:.1f},{900+math.sin(a)*1400:.1f} L{540+math.cos(a2)*1400:.1f},{900+math.sin(a2)*1400:.1f} Z')
    g.append(f'<clipPath id="stg"><rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}"/></clipPath>')
    g.append(f'<g clip-path="url(#stg)"><path d="{" ".join(rays)}" fill="#FFFFFF" opacity="0.07"/></g>')
    lw = 540; lh = lw * 287 / 900
    k = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{k:.3f}"><image x="{540-lw/2}" y="388" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    k2 = pop(lt, 0.25, 0.4)
    s1 = fit('Let them see', 'VAbril', 96, 940)
    g.append(f'<g opacity="{k2:.3f}">' + T(540, 680, 'Let them see', 'VAbril', s1, WHITE) + T(540, 790, 'the real you.', 'VAbril', s1, MUSTL) + '</g>')
    k3 = pop(lt, 0.5, 0.4)
    sub = 'Real photos. Fast pages. Your business.'
    g.append(f'<g opacity="{k3:.3f}">' + T(540, 862, sub, 'VMontSemi', fit(sub, 'VMontSemi', 38, 940), WHITE) + '</g>')
    # postage stamp with the storefront
    k4 = pop(lt, 0.7, 0.45)
    sx0, sy0, sw_, sh_ = 380, 912, 320, 240
    perf = ''.join(f'<circle cx="{sx0+12+p*(sw_-24)/9:.1f}" cy="{sy0}" r="9" fill="{BLUE}"/><circle cx="{sx0+12+p*(sw_-24)/9:.1f}" cy="{sy0+sh_}" r="9" fill="{BLUE}"/>' for p in range(10))
    perf += ''.join(f'<circle cx="{sx0}" cy="{sy0+12+p*(sh_-24)/7:.1f}" r="9" fill="{BLUE}"/><circle cx="{sx0+sw_}" cy="{sy0+12+p*(sh_-24)/7:.1f}" r="9" fill="{BLUE}"/>' for p in range(8))
    st = [f'<rect x="{sx0}" y="{sy0}" width="{sw_}" height="{sh_}" fill="{CREAM}"/>', perf,
          f'<rect x="{sx0+24}" y="{sy0+24}" width="{sw_-48}" height="{sh_-48}" fill="{SKY}"/>',
          f'<rect x="{sx0+84}" y="{sy0+76}" width="152" height="140" fill="{CORAL}"/>',
          f'<rect x="{sx0+96}" y="{sy0+88}" width="128" height="26" rx="4" fill="{NAVY}"/>']
    for s in range(6):
        st.append(f'<rect x="{sx0+80+s*26.7:.1f}" y="{sy0+122}" width="26.7" height="22" fill="{CREAM if s % 2 else TEAL}"/>')
    st.append(f'<rect x="{sx0+140}" y="{sy0+156}" width="40" height="60" rx="4" fill="{NAVY}"/>')
    st.append(f'<rect x="{sx0+96}" y="{sy0+156}" width="34" height="30" rx="3" fill="{PEACH}"/><rect x="{sx0+190}" y="{sy0+156}" width="34" height="30" rx="3" fill="{PEACH}"/>')
    st.append(f'<circle cx="{sx0+250}" cy="{sy0+56}" r="18" fill="{MUSTL}"/>')
    rot = 4 * math.sin(t * 1.4)
    g.append(popg(f'<g transform="rotate({rot:.2f},{sx0+sw_/2},{sy0+sh_/2})">{"".join(st)}</g>', sx0 + sw_ / 2, sy0 + sh_ / 2, k4))
    k5 = pop(lt, 0.95, 0.4)
    pulse = 1 + 0.035 * math.sin(t * 5) * (lt > 1.4)
    btn = (f'<rect x="250" y="1196" width="580" height="112" rx="56" fill="{MUST}"/>' + T(540, 1269, 'Send me a DM', 'VMontBlack', 50, NAVY))
    g.append(popg(f'<g transform="translate(540,1252) scale({pulse:.3f}) translate(-540,-1252)">{btn}</g>', 540, 1252, k5))
    k6 = pop(lt, 1.2, 0.4)
    g.append(f'<g opacity="{k6:.3f}">' + T(540, 1392, 'thirdhandai.com', 'VMontBold', 42, WHITE) + '</g>')
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    lt = t - s
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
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
