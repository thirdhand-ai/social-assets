#!/usr/bin/env python3
"""Third Hand AI reel: "The second shift" (claymation / stop-motion clay look).
A lawn care owner (example) finishes the jobs, then does admin at the kitchen table until midnight.
Simple automations take the busywork; next night she's eating dinner at 7.
One SVG per pose (12 poses a second, held like stop-motion) -> rsvg-convert -> clay grain -> ffmpeg.
Fonts (made by fonts.py) (KMont*, KBaloo, KBalooB, KLilita, KHand)."""
import math, os, sys, zlib, base64, subprocess
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageFont, ImageFilter

W, H = 1080, 1920
FPS = 12                       # pose rate (stop-motion "on twos"); video is encoded at 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()

SCENES = [(0.0, 3.0), (3.0, 5.8), (5.8, 9.2), (9.2, 12.8), (12.8, 18.6), (18.6, 21.8), (21.8, 24.5)]
DUR = SCENES[-1][1]
FADE = 0.25

INK = '#2B2640'; CREAM = '#FFF4DE'; PAPER = '#FBF6EA'; WHITE = '#FFFFFF'
BLUE = '#2A73D9'; GREEN = '#1A845C'; YEL = '#FFD95A'; RED = '#E5484D'; ORANGE = '#F28C28'
WOOD = '#B8794C'; HONEY = '#E2A55E'; CHAIR = '#C9563C'; CORK = '#D4A46A'; FRAME = '#9C6236'
SKIN = '#C68A62'; HAIR = '#4A2C1D'; JEANS = '#3E5F96'; BOOT = '#6B4226'
WALL = ['#6F6294', '#EDB277', '#A497C2', '#5F5585', '#CFE3F7', '#F0C285']
TAGS = ['ADMIN TIP', '6:00 PM', '8:30 PM', '11:50 PM', 'THE FIX', 'NEXT DAY, 7 PM']
NIGHT = [0.30, 0.0, 0.12, 0.36, 0.0, 0.0]
FLOOR_Y = 1150; F = 1255; TABLE_Y = 973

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
def pingpong(t, lo, hi, speed, ph=0.0):
    span = hi - lo; d = (t * speed + ph) % (2 * span)
    return (lo + d, 1) if d < span else (hi - (d - span), -1)

def _rgb(c): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
def shade(c, k): return '#%02x%02x%02x' % tuple(max(0, min(255, int(v * k))) for v in _rgb(c))
def tint(c, k): return '#%02x%02x%02x' % tuple(int(v + (255 - v) * k) for v in _rgb(c))
def mix(c1, c2, k):
    a, b = _rgb(c1), _rgb(c2)
    return '#%02x%02x%02x' % tuple(int(lerp(a[j], b[j], clamp(k))) for j in range(3))

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'

# ---------------- clay toolkit ----------------
GR = set()
def cg(c):
    """soft clay shading: lit from the top left"""
    GR.add(c); return f'url(#g{c[1:]})'

def gdefs():
    out = []
    for c in sorted(GR):
        out.append(f'<radialGradient id="g{c[1:]}" cx="0.38" cy="0.30" r="0.80" fx="0.32" fy="0.24">'
                   f'<stop offset="0" stop-color="{tint(c, 0.22)}"/><stop offset="0.55" stop-color="{c}"/>'
                   f'<stop offset="1" stop-color="{shade(c, 0.80)}"/></radialGradient>')
    return ''.join(out)

FN = 0  # current pose index, drives the "boil" (tiny hand-made wobble)
def jit(key, amp=1.0):
    h = zlib.crc32(f'{key}:{FN}'.encode())
    return ((h & 255) / 255 - 0.5) * 2 * amp, (((h >> 8) & 255) / 255 - 0.5) * 2 * amp

def boil(key, body, amp=1.0):
    dx, dy = jit(key, amp)
    return f'<g transform="translate({dx:.1f},{dy:.1f})">{body}</g>'

def edge(c): return shade(c, 0.70)

def rr(x, y, w, h, r, c, sw=3, extra=''):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{cg(c)}" stroke="{edge(c)}" stroke-width="{sw}" {extra}/>'

def blob(d, c, sw=3, extra=''):
    return f'<path d="{d}" fill="{cg(c)}" stroke="{edge(c)}" stroke-width="{sw}" stroke-linejoin="round" {extra}/>'

def ball(cx, cy, r, c, sw=3, shine=True):
    s = f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{cg(c)}" stroke="{edge(c)}" stroke-width="{sw}"/>'
    if shine and r > 7:
        s += f'<ellipse cx="{cx - r*0.35:.1f}" cy="{cy - r*0.4:.1f}" rx="{r*0.22:.1f}" ry="{r*0.14:.1f}" fill="#FFFFFF" opacity="0.45" transform="rotate(-30 {cx - r*0.35:.1f} {cy - r*0.4:.1f})"/>'
    return s

def ell(cx, cy, rx, ry, c, sw=3):
    return f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{cg(c)}" stroke="{edge(c)}" stroke-width="{sw}"/>'

def _pl(pts): return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)

def limb(pts, c, w):
    """rolled clay snake: dark underside, body, lit top edge"""
    d = _pl(pts)
    o = w * 0.16
    return (f'<path d="{d}" stroke="{edge(c)}" stroke-width="{w+4:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{shade(c,0.86)}" stroke-width="{w:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round" transform="translate({o*0.5:.1f},{o*0.6:.1f})"/>'
            f'<path d="{d}" stroke="{c}" stroke-width="{w*0.84:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round" transform="translate({-o*0.25:.1f},{-o*0.3:.1f})"/>'
            f'<path d="{d}" stroke="{tint(c,0.35)}" stroke-width="{w*0.26:.1f}" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity="0.55" transform="translate({-o:.1f},{-o:.1f})"/>')

def thumb(cx, cy, s, c, rot=0, op=0.22):
    """a faint thumbprint pressed into the clay"""
    arcs = ''.join(f'<path d="M{-r:.1f},0 A{r:.1f},{r*0.8:.1f} 0 0 1 {r:.1f},0" stroke="{shade(c,0.78)}" stroke-width="2" fill="none"/>' for r in (5 * s, 9 * s, 13 * s))
    return f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({rot})" opacity="{op}">{arcs}</g>'

def floor_shadow(cx, cy, rx, ry, op=0.30):
    return f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="#2A1A10" opacity="{op}" filter="url(#soft)"/>'

def wall_shadow(svg_shape, dx=10, dy=12, op=0.28):
    return f'<g transform="translate({dx},{dy})" opacity="{op}" filter="url(#soft)">{svg_shape}</g>'

# ---------------- room ----------------
def wall(i):
    c = WALL[i]
    g = [f'<rect x="0" y="0" width="{W}" height="{FLOOR_Y}" fill="{c}"/>',
         f'<rect x="0" y="0" width="{W}" height="{FLOOR_Y}" fill="url(#wallshade)"/>']
    for x in range(30, W, 90):
        g.append(f'<rect x="{x}" y="0" width="38" height="{FLOOR_Y}" fill="{shade(c,0.94)}" opacity="0.55"/>')
    for k, (x, y, r) in enumerate(((150, 640, 20), (930, 640, 160), (300, 1000, 70), (870, 900, 40), (560, 120, 120), (80, 860, 10))):
        g.append(thumb(x, y, 2.2, c, r, 0.18))
    g.append(rr(-10, FLOOR_Y - 26, W + 20, 30, 6, tint(c, 0.45), 2))
    return ''.join(g)

def floor(y0=FLOOR_Y):
    g = [f'<rect x="0" y="{y0}" width="{W}" height="{H-y0}" fill="{cg(WOOD)}"/>']
    ys = [y for y in (1188, 1236, 1296, 1368, 1452, 1548, 1656, 1776, 1906) if y > y0 + 10]
    for y in ys:
        g.append(f'<path d="M0,{y} H{W}" stroke="{shade(WOOD,0.78)}" stroke-width="4"/>')
        g.append(f'<path d="M0,{y+3} H{W}" stroke="{tint(WOOD,0.25)}" stroke-width="2" opacity="0.6"/>')
    prev = y0
    for j, y in enumerate(ys):
        for x in ((j * 337) % 900 + 90, (j * 337 + 460) % 900 + 90):
            g.append(f'<path d="M{x},{prev+4} V{y-4}" stroke="{shade(WOOD,0.8)}" stroke-width="3"/>')
        prev = y
    for x, y, r in ((200, 1210, 30), (820, 1330, 120), (480, 1600, 200), (960, 1700, 60)):
        if y > y0 + 20:
            g.append(thumb(x, y, 2.0, WOOD, r, 0.2))
    return ''.join(g)

def tag(text, lt):
    size = 52
    w = tw(text, 'KLilita', size) + 84
    k = back((lt - 0.05) / 0.45)
    x0, y0, h = 40, 40, 92
    shape = f'<rect x="{x0}" y="{y0}" width="{w:.0f}" height="{h}" rx="46" fill="#000"/>'
    body = (wall_shadow(shape, 6, 8, 0.25) + rr(x0, y0, w, h, 46, GREEN, 3)
            + thumb(x0 + w - 40, y0 + 30, 1.4, GREEN, 20, 0.25)
            + T(f'{x0 + w/2:.1f}', y0 + 64, esc(text), 'KLilita', size, CREAM))
    return f'<g transform="translate({x0},{y0+h/2}) scale({k:.3f}) translate({-x0},{-(y0+h/2)})">{boil("tag", body, 0.8)}</g>'

def clock(t, h0, h1, lt, dur, cx=915, cy=200, r=100):
    hrs = lerp(h0, h1, clamp(lt / dur))
    mins = (hrs % 1) * 60
    am = math.radians(mins * 6); ah = math.radians((hrs % 12) * 30)
    g = []
    # pendulum box under the clock (bob always stays inside the glass)
    bx, by, bw, bh = cx - 60, cy + r - 6, 120, 226
    g.append(wall_shadow(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="26" fill="#000"/>'))
    g.append(rr(bx, by, bw, bh, 26, FRAME, 3))
    g.append(f'<rect x="{bx+12}" y="{by+14}" width="{bw-24}" height="{bh-30}" rx="18" fill="{shade(FRAME,0.55)}"/>')
    sw = math.radians(9 * math.sin(t * 2 * math.pi / 1.4))
    px, py = cx, by + 22; L = 140
    bxp, byp = px + L * math.sin(sw), py + L * math.cos(sw)
    g.append(f'<path d="M{px},{py} L{bxp:.1f},{byp:.1f}" stroke="#D9A441" stroke-width="7" stroke-linecap="round"/>')
    g.append(ball(bxp, byp, 20, '#D9A441', 2))
    # face
    g.append(wall_shadow(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#000"/>'))
    g.append(ball(cx, cy, r, BLUE, 3, False))
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r-18}" fill="{cg(CREAM)}" stroke="{edge(CREAM)}" stroke-width="2"/>')
    for k in range(12):
        a = math.radians(k * 30); rr_ = r - 34
        g.append(f'<circle cx="{cx + rr_*math.sin(a):.1f}" cy="{cy - rr_*math.cos(a):.1f}" r="{6 if k % 3 == 0 else 3.5}" fill="{INK}"/>')
    g.append(limb([(cx, cy), (cx + 42 * math.sin(ah), cy - 42 * math.cos(ah))], INK, 11))
    g.append(limb([(cx, cy), (cx + 62 * math.sin(am), cy - 62 * math.cos(am))], INK, 8))
    g.append(ball(cx, cy, 9, RED, 2, False))
    g.append(thumb(cx - 58, cy + 52, 1.2, BLUE, 40, 0.3))
    return boil('clock', ''.join(g), 0.8)

SKY = {1: ('#FF9A62', '#FFD7A0'), 3: ('#1E2350', '#3B3F7A'), 5: ('#F7A07A', '#FFE0A6')}
def window(i, t):
    x0, x1, y0, y1 = 390, 750, 180, 560
    cx = (x0 + x1) / 2; R = (x1 - x0) / 2
    outer = f'M{x0},{y1} V{y0+R} A{R},{R} 0 0 1 {x1},{y0+R} V{y1} Z'
    ins = 22
    inner = f'M{x0+ins},{y1-ins} V{y0+R} A{R-ins},{R-ins} 0 0 1 {x1-ins},{y0+R} V{y1-ins} Z'
    a, b = SKY[i]
    g = [wall_shadow(f'<path d="{outer}" fill="#000"/>'), blob(outer, CREAM, 3),
         f'<defs><linearGradient id="sky{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
         f'<clipPath id="pane{i}"><path d="{inner}"/></clipPath></defs>',
         f'<path d="{inner}" fill="url(#sky{i})" stroke="{edge(CREAM)}" stroke-width="3"/>']
    sc = [f'<g clip-path="url(#pane{i})">']
    if i == 3:
        sc.append(f'<path d="M640,270 a40,40 0 1 0 22,66 a32,32 0 1 1 -22,-66 Z" fill="{cg("#FFF0B8")}"/>')
        for k, (sx, sy) in enumerate(((470, 300), (540, 250), (700, 410), (470, 470), (600, 360))):
            s = 0.6 + 0.4 * abs(math.sin(t * 2.2 + k * 1.7))
            sc.append(f'<g transform="translate({sx},{sy}) scale({s:.2f})"><path d="M0,-12 L3,-3 L12,0 L3,3 L0,12 L-3,3 L-12,0 L-3,-3 Z" fill="#FFF3C4"/></g>')
        cxl, _ = pingpong(t, 480, 600, 18)
        sc.append(cloud(cxl, 420, 0.55, '#8A8FC2'))
        sc.append(f'<path d="M412,540 Q500,488 600,520 T730,500 V560 H412 Z" fill="{cg("#2B3A5E")}"/>')
    else:
        sun_y = 420 if i == 1 else 410
        sc.append(ball(640 if i == 1 else 500, sun_y, 36, '#FFC23D', 2))
        cxl, _ = pingpong(t, 492, 640, 16, 40 if i == 1 else 0)
        sc.append(cloud(cxl, 330 if i == 1 else 340, 0.6, '#FFF2E2'))
        hill = '#6FAE5A' if i == 1 else '#7DB565'
        sc.append(f'<path d="M412,520 Q520,470 620,505 T730,488 V560 H412 Z" fill="{cg(hill)}"/>')
    sc.append('</g>')
    g += sc
    g.append(rr(x0 - 20, y1 - 4, (x1 - x0) + 40, 24, 10, CREAM, 3))
    return boil('window', ''.join(g), 0.8)

def cloud(x, y, s, c):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" fill="{c}">'
            '<ellipse cx="0" cy="10" rx="90" ry="28"/><circle cx="-36" cy="0" r="30"/><circle cx="10" cy="-14" r="40"/><circle cx="48" cy="4" r="26"/></g>')

NOTES = {1: ['Oak St', 'Pine Ave', 'Elm Rd', 'Bay Ct'], 3: ['PAID?', 'PAID?', 'PAID?', '??'], 5: ['PAID', 'PAID', 'PAID', 'PAID']}
NOTE_C = ['#FFE27A', '#FFB3C7', '#BFE3FF', '#C8F0B4']
def corkboard(i, t, lt):
    g = [wall_shadow('<rect x="50" y="190" width="280" height="290" rx="16" fill="#000"/>'),
         rr(50, 190, 280, 290, 16, FRAME, 3), rr(66, 206, 248, 258, 10, CORK, 2)]
    for k in range(40):
        h = zlib.crc32(f'cork{k}'.encode())
        g.append(f'<circle cx="{74 + h % 232}" cy="{214 + (h >> 9) % 242}" r="2" fill="{shade(CORK,0.75)}"/>')
    pos = [(74, 220), (194, 220), (74, 346), (194, 346)]
    for k, (nx, ny) in enumerate(pos):
        txt = NOTES[i][k]
        rot = (-2, 2, 1.5, -1.5)[k]
        k_in = pop(lt, 0.15 + 0.12 * k, 0.3) if i == 3 else 1.0
        if k_in <= 0: continue
        col = RED if i == 3 else INK
        nsz = 34 if tw(txt, 'KHand', 34) <= 108 - 22 else 29
        fit(txt, 'KHand', nsz, 108 - 18)
        note = (rr(nx, ny, 108, 104, 6, NOTE_C[k], 2)
                + ball(nx + 54, ny + 14, 8, RED, 1.5)
                + T(nx + 54, ny + 62, esc(txt), 'KHand', nsz, col))
        if i != 3:
            note += f'<path d="M{nx+38},{ny+80} l10,10 l22,-18" stroke="{GREEN}" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
        sc = 0.6 + 0.4 * back(k_in)
        g.append(f'<g transform="translate({nx+54},{ny+52}) rotate({rot}) scale({sc:.3f}) translate({-(nx+54)},{-(ny+52)})">{note}</g>')
    return boil('board', ''.join(g), 0.8)

# ---------------- furniture & props ----------------
def chair():
    g = [floor_shadow(405, F + 4, 110, 12),
         rr(340, 760, 26, 363, 12, CHAIR, 3), ball(353, 756, 17, CHAIR, 3),
         rr(342, 1131, 22, F - 1131, 8, shade(CHAIR, 0.85), 3), rr(450, 1131, 22, F - 1131, 8, shade(CHAIR, 0.85), 3),
         rr(335, 1110, 142, 26, 12, CHAIR, 3), thumb(400, 1121, 1.1, CHAIR, 10, 0.3)]
    return boil('chair', ''.join(g), 0.7)

def table():
    g = [floor_shadow(760, F + 4, 120, 12),
         rr(737, TABLE_Y + 30, 46, F - 26 - TABLE_Y - 30, 14, shade(HONEY, 0.9), 3),
         rr(690, F - 26, 140, 26, 12, shade(HONEY, 0.85), 3),
         rr(500, TABLE_Y, 510, 34, 14, HONEY, 3),
         thumb(560, TABLE_Y + 17, 1.2, HONEY, 0, 0.28), thumb(950, TABLE_Y + 18, 1.2, HONEY, 180, 0.28)]
    return boil('table', ''.join(g), 0.6)

def laptop(state):
    if state == 'closed':
        return boil('laptop', rr(870, TABLE_Y - 22, 130, 22, 8, '#A7B0C2', 3) + f'<circle cx="935" cy="{TABLE_Y-11}" r="4" fill="{tint("#A7B0C2",0.5)}"/>', 0.6)
    g = [rr(540, TABLE_Y - 13, 180, 13, 6, '#A7B0C2', 3),
         limb([(714, TABLE_Y - 10), (736, TABLE_Y - 170)], '#A7B0C2', 16),
         f'<circle cx="{727}" cy="{TABLE_Y-92}" r="6" fill="{tint("#A7B0C2",0.5)}"/>']
    return boil('laptop', ''.join(g), 0.6)

def pile(n, t=0.0, falling=None, x0=815):
    g = []
    n_full = int(n); frac = n - n_full
    for k in range(n_full + (1 if frac > 0.01 else 0)):
        h = zlib.crc32(f'sheet{k}'.encode())
        off = (h % 13) - 6
        y = TABLE_Y - 11 * (k + 1)
        sc = 1.0 if k < n_full else frac
        sh = (f'<rect x="{x0+off}" y="{y}" width="170" height="10" rx="4" fill="{cg(PAPER)}" stroke="{shade(PAPER,0.72)}" stroke-width="2"/>'
              f'<path d="M{x0+off+20},{y+5} H{x0+off+90}" stroke="#9BB3D6" stroke-width="2" opacity="0.8"/>')
        if sc < 1:
            cxp, cyp = x0 + off + 85, y + 5
            sh = f'<g transform="translate({cxp},{cyp}) scale({sc:.3f}) translate({-cxp},{-cyp})" opacity="{sc:.2f}">{sh}</g>'
        g.append(sh)
    if falling is not None:  # a new sheet dropping straight onto the top (stays above the pile until it lands)
        fy, tilt = falling
        g.append(f'<g transform="rotate({tilt:.1f} {x0+85} {fy+5:.1f})"><rect x="{x0}" y="{fy:.1f}" width="170" height="10" rx="4" fill="{cg(PAPER)}" stroke="{shade(PAPER,0.72)}" stroke-width="2"/></g>')
    return boil('pile', ''.join(g), 0.6)

def steam(x, y, t, n=2, hgt=60):
    out = []
    for k in range(n):
        ph = (t * 0.7 + k / n) % 1.0
        yy = y - ph * hgt; op = 0.55 * math.sin(ph * math.pi)
        xx = x + k * 18 + 6 * math.sin(t * 3 + k)
        out.append(f'<path d="M{xx:.1f},{yy:.1f} q-8,-12 0,-24 q8,-12 0,-24" stroke="#FFFFFF" stroke-width="7" fill="none" stroke-linecap="round" opacity="{op:.2f}"/>')
    return ''.join(out)

def mug(x, t, c=BLUE):
    y = TABLE_Y - 62
    g = [f'<path d="M{x+50},{y+16} q26,0 26,18 q0,18 -26,18" stroke="{edge(c)}" stroke-width="14" fill="none"/>',
         f'<path d="M{x+50},{y+16} q26,0 26,18 q0,18 -26,18" stroke="{c}" stroke-width="9" fill="none"/>',
         rr(x, y, 54, 62, 12, c, 3), f'<ellipse cx="{x+27}" cy="{y+6}" rx="20" ry="5" fill="#5A3A22"/>']
    return boil('mug', ''.join(g), 0.6) + steam(x + 16, y - 8, t)

def plate(t):
    g = [ell(660, TABLE_Y - 6, 78, 10, '#F4F1EC', 3)]
    for k in range(9):
        ang = k * 0.7
        g.append(f'<path d="M{622+k*9},{TABLE_Y-14} q{8*math.sin(ang):.1f},-26 {18:.1f},-30" stroke="#F2C96B" stroke-width="7" fill="none" stroke-linecap="round"/>')
    g.append(ball(668, TABLE_Y - 40, 13, '#9A4A2C', 2))
    g.append(ball(696, TABLE_Y - 30, 11, '#C0392B', 2))
    g.append(rr(800, TABLE_Y - 74, 40, 74, 10, '#BFE6FF', 3, 'opacity="0.9"'))
    g.append(f'<rect x="806" y="{TABLE_Y-50}" width="28" height="44" rx="6" fill="#8FD0F7" opacity="0.7"/>')
    return boil('plate', ''.join(g), 0.6) + steam(660, TABLE_Y - 64, t, 2, 50)

def notepad():
    return boil('pad', rr(540, TABLE_Y - 9, 150, 9, 4, PAPER, 2), 0.5)

# ---------------- the owner (example lawn care owner), side view facing right ----------------
L_UA, L_FA, L_TH, L_SH, TORSO = 125, 112, 140, 135, 228

def ik(a, b, l1, l2, prefer):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(1.0, min(math.hypot(dx, dy), l1 + l2 - 0.5))
    ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
    b = (a[0] + ux * d, a[1] + uy * d)
    m = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, l1 * l1 - m * m))
    px, py = a[0] + ux * m, a[1] + uy * m
    c1 = (px - uy * h, py + ux * h); c2 = (px + uy * h, py - ux * h)
    return (c1 if prefer(c1) >= prefer(c2) else c2), b

def boot(ax, ay, c=BOOT):
    d = f'M{ax-20:.1f},{ay-10:.1f} L{ax+14:.1f},{ay-10:.1f} Q{ax+50:.1f},{ay+2:.1f} {ax+52:.1f},{F-4:.1f} Q{ax+50:.1f},{F:.1f} {ax+40:.1f},{F:.1f} L{ax-22:.1f},{F:.1f} Q{ax-26:.1f},{ay+10:.1f} {ax-20:.1f},{ay-10:.1f} Z'
    return blob(d, c, 3) + f'<rect x="{ax-24:.1f}" y="{F-8}" width="{78}" height="8" rx="4" fill="{shade(c,0.6)}"/>'

def head(hc, tilt, mood, t):
    g = []
    sway = 5 * math.sin(t * 2.4)
    g.append(f'<g transform="rotate({sway:.1f} -40 -14)">' + limb([(-40, -14), (-64, 6), (-66, 44)], HAIR, 22) + '</g>')
    g.append(ball(0, 0, 46, SKIN, 3))
    g.append(blob('M-46,-6 C-52,16 -44,32 -30,38 C-34,22 -28,6 -18,-8 Z', HAIR, 2))
    g.append(ball(-6, 6, 11, shade(SKIN, 0.92), 2, False))
    # face
    if mood == 'happy':
        g.append(f'<path d="M12,-4 Q21,-14 30,-4" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>')
        g.append(f'<path d="M20,22 Q34,36 44,20" stroke="{INK}" stroke-width="5" fill="#8C2F3A" stroke-linecap="round"/>')
        g.append(f'<ellipse cx="22" cy="12" rx="9" ry="6" fill="#E8806E" opacity="0.5"/>')
    else:
        g.append(f'<ellipse cx="22" cy="-4" rx="9" ry="11" fill="#FFFFFF" stroke="{shade(SKIN,0.7)}" stroke-width="2"/>')
        g.append(f'<circle cx="25" cy="-2" r="5.5" fill="{INK}"/><circle cx="23" cy="-4" r="1.8" fill="#FFFFFF"/>')
        if mood == 'tired':
            g.append(f'<path d="M12,-5 A10,10 0 0 1 32,-5 Z" fill="{SKIN}" stroke="{shade(SKIN,0.7)}" stroke-width="2"/>')
            g.append(f'<path d="M14,10 Q22,14 30,10" stroke="{shade(SKIN,0.7)}" stroke-width="3" fill="none"/>')
            g.append(f'<path d="M12,-20 L32,-16" stroke="{HAIR}" stroke-width="5" stroke-linecap="round"/>')
            g.append(f'<path d="M24,28 Q32,24 42,28" stroke="{INK}" stroke-width="4" fill="none" stroke-linecap="round"/>')
        else:
            g.append(f'<path d="M12,-20 Q22,-25 32,-19" stroke="{HAIR}" stroke-width="5" fill="none" stroke-linecap="round"/>')
            g.append(f'<path d="M24,26 Q33,30 42,24" stroke="{INK}" stroke-width="4" fill="none" stroke-linecap="round"/>')
    g.append(ball(45, 6, 9, SKIN, 2, False))
    # cap
    g.append(blob('M-47,-8 C-50,-62 40,-68 46,-16 Z', BLUE, 3))
    g.append(blob('M30,-22 Q70,-28 86,-14 Q62,-6 30,-12 Z', shade(BLUE, 0.9), 3))
    g.append(f'<circle cx="0" cy="-40" r="7" fill="{tint(BLUE,0.4)}"/>')
    return f'<g transform="translate({hc[0]:.1f},{hc[1]:.1f}) rotate({tilt:.1f})">' + ''.join(g) + '</g>'

def arm(sh, el, hd, far=False):
    k = 0.82 if far else 1.0
    mid = (sh[0] + (el[0] - sh[0]) * 0.55, sh[1] + (el[1] - sh[1]) * 0.55)
    return (limb([sh, el, hd], shade(SKIN, k), 28) + limb([sh, mid], shade(GREEN, k), 40)
            + ball(hd[0], hd[1], 16, shade(SKIN, k), 2, not far))

def leg(hip, knee, ank, far=False):
    k = 0.8 if far else 1.0
    return limb([hip, knee, ank], shade(JEANS, k), 50) + boot(ank[0], ank[1], shade(BOOT, k))

def person(mode, t, mood, lt=0.0):
    if mode == 'stand':
        hip = (170, F - 304); lean = 0
    else:
        hip = (410, 1110 - 25)
        lean = {'type': 6, 'write': 12, 'slump': 16, 'rest': 2, 'eat': 5}[mode]
    br = 1.5 * math.sin(t * 2.2)
    a = math.radians(lean)
    sh = (hip[0] + TORSO * math.sin(a), hip[1] - TORSO * math.cos(a) + br)
    ta = math.radians(lean * 1.15)
    hc = (sh[0] + 56 * math.sin(ta), sh[1] - 56 * math.cos(ta))
    tilt = lean * 0.6 + (8 if mode == 'slump' else 0) + (-3 if mood == 'happy' else 0)
    shN = (sh[0] + 6, sh[1] + 16); shF = (sh[0] - 8, sh[1] + 12)
    down = lambda c: c[1]
    fwd = lambda c: c[0]
    props = ''
    # hands
    if mode == 'stand':
        eN = (shN[0] + 16, shN[1] + 122); hN = (eN[0] + 88, eN[1] - 68)
        eF = (shF[0] + 4, shF[1] + 124); hF = (shF[0] + 12, shF[1] + 232)
        bz = 2.5 * math.sin(t * 50)
        props = (f'<g transform="translate({bz:.1f},0)">' + rr(hN[0] - 14, hN[1] - 52, 34, 62, 8, '#33364A', 3)
                 + f'<rect x="{hN[0]-9:.1f}" y="{hN[1]-46:.1f}" width="24" height="44" rx="4" fill="#BFE3FF"/>' + '</g>'
                 + ball(hN[0], hN[1], 16, SKIN, 2))
    elif mode == 'type':
        b1 = 4 * abs(math.sin(t * 9)); b2 = 4 * abs(math.sin(t * 9 + 1.6))
        hN = (592, TABLE_Y - 27 - b1); hF = (566, TABLE_Y - 25 - b2)
        eN, hN = ik(shN, hN, L_UA, L_FA, down); eF, hF = ik(shF, hF, L_UA, L_FA, down)
    elif mode == 'write':
        hN = (598 + 10 * math.sin(t * 7), TABLE_Y - 30 + 3 * math.sin(t * 14)); hF = (556, TABLE_Y - 24)
        eN, hN = ik(shN, hN, L_UA, L_FA, down); eF, hF = ik(shF, hF, L_UA, L_FA, down)
        props = (f'<path d="M{hN[0]:.1f},{hN[1]:.1f} L{hN[0]+14:.1f},{hN[1]+18:.1f}" stroke="#2B2640" stroke-width="5" stroke-linecap="round"/>'
                 f'<path d="M{hN[0]-22:.1f},{hN[1]-30:.1f} L{hN[0]+12:.1f},{hN[1]+14:.1f}" stroke="#F2B53A" stroke-width="11" stroke-linecap="round"/>'
                 f'<path d="M{hN[0]-22:.1f},{hN[1]-30:.1f} L{hN[0]-16:.1f},{hN[1]-22:.1f}" stroke="#F28FA8" stroke-width="11" stroke-linecap="round"/>'
                 + ball(hN[0], hN[1], 16, SKIN, 2))
    elif mode == 'slump':
        hN = (hc[0] + 14, hc[1] + 52); eN = (566, TABLE_Y - 16)
        hF = (600, TABLE_Y - 24); eF, hF = ik(shF, hF, L_UA, L_FA, down)
    elif mode == 'rest':
        hN = (592, TABLE_Y - 18); hF = (566, TABLE_Y - 18)
        eN, hN = ik(shN, hN, L_UA, L_FA, down); eF, hF = ik(shF, hF, L_UA, L_FA, down)
    elif mode == 'eat':
        lift = 10 * (0.5 + 0.5 * math.sin(t * 3))
        hN = (586, TABLE_Y - 70 - lift); hF = (560, TABLE_Y - 18)
        eN, hN = ik(shN, hN, L_UA, L_FA, down); eF, hF = ik(shF, hF, L_UA, L_FA, down)
        props = (f'<path d="M{hN[0]+2:.1f},{hN[1]-8:.1f} L{hN[0]+30:.1f},{hN[1]+34:.1f}" stroke="#B8BEC9" stroke-width="7" stroke-linecap="round"/>'
                 + ball(hN[0], hN[1], 16, SKIN, 2))
    # legs
    if mode == 'stand':
        aN, aF = (172, F - 30), (158, F - 30)
    else:
        aN, aF = (566, F - 30), (546, F - 30)
    kN, aN = ik(hip, aN, L_TH, L_SH, fwd)
    hipF = (hip[0] - 10, hip[1] - 2)
    kF, aF = ik(hipF, aF, L_TH, L_SH, fwd)
    g = []
    g.append(floor_shadow((hip[0] + aN[0]) / 2 + 30, F + 4, 90, 10, 0.25))
    g.append(arm(shF, eF, hF, True))
    g.append(leg(hipF, kF, aF, True))
    # torso: shirt
    tb = (hip[0] + 30 * math.sin(a), hip[1] - 30 * math.cos(a))
    g.append(limb([tb, (sh[0], sh[1] + 20)], GREEN, 98))
    g.append(f'<path d="M{sh[0]-6:.1f},{sh[1]-12:.1f} q14,14 30,4" stroke="{shade(GREEN,0.7)}" stroke-width="5" fill="none" stroke-linecap="round"/>')
    g.append(f'<circle cx="{sh[0]+28:.1f}" cy="{sh[1]+44:.1f}" r="9" fill="{YEL}" stroke="{shade(YEL,0.7)}" stroke-width="2"/>')
    g.append(thumb(sh[0] - 10, sh[1] + 110, 1.3, GREEN, 30, 0.3))
    g.append(leg(hip, kN, aN))
    g.append(limb([sh, hc], SKIN, 30))
    g.append(head(hc, tilt, mood, t))
    g.append(arm(shN, eN, hN))
    g.append(props)
    return boil('owner', ''.join(g), 0.9)

# ---------------- bottom strip: the dog and the cat ----------------
def dog_bed():
    return (floor_shadow(250, 1834, 200, 18, 0.3) + ell(250, 1790, 190, 62, '#C8484A', 3)
            + ell(250, 1786, 158, 44, '#F3D9B8', 2) + thumb(120, 1806, 1.2, '#C8484A', 0, 0.3))

DOG = '#C98B4F'; DOGD = '#7A4A2A'
def dog(t, awake=False):
    g = []
    if not awake:
        bre = 1 + 0.04 * math.sin(t * 2.0)
        ang = 12 * math.sin(t * 2.6)
        g.append(f'<g transform="rotate({ang:.1f} 336 1786)">' + limb([(336, 1786), (362, 1794), (384, 1792)], DOG, 16) + '</g>')
        g.append(f'<g transform="translate(250,1782) scale(1,{bre:.3f}) translate(-250,-1782)">'
                 + ell(250, 1768, 96, 40, DOG, 3) + ell(262, 1784, 58, 18, '#F4E3C8', 0) + '</g>')
        g.append(ball(160, 1780, 40, DOG, 3))
        g.append(ell(126, 1792, 22, 16, '#F4E3C8', 2))
        g.append(ball(108, 1788, 7, INK, 1, False))
        g.append(f'<path d="M146,1770 q10,6 20,0" stroke="{INK}" stroke-width="4" fill="none" stroke-linecap="round"/>')
        ear = 3 * math.sin(t * 1.3)
        g.append(f'<g transform="rotate({ear:.1f} 178 1752)">' + blob('M170,1750 C196,1744 206,1770 198,1796 C186,1800 176,1784 170,1750 Z', DOGD, 2) + '</g>')
    else:
        ang = 22 * math.sin(t * 9)
        g.append(f'<g transform="rotate({ang:.1f} 300 1792)">' + limb([(300, 1792), (330, 1796), (358, 1790)], DOG, 16) + '</g>')
        g.append(ell(255, 1770, 62, 34, DOG, 3))
        g.append(blob('M212,1780 C204,1730 214,1690 248,1676 C276,1686 284,1726 280,1784 Z', DOG, 3))
        g.append(ell(232, 1730, 14, 30, '#F4E3C8', 0))
        g.append(rr(222, 1748, 22, 46, 10, DOG, 2))
        nod = 3 * math.sin(t * 4)
        hd = [ball(236, 1652 + nod, 40, DOG, 3), ell(204, 1664 + nod, 22, 16, '#F4E3C8', 2),
              ball(186, 1658 + nod, 7, INK, 1, False),
              f'<ellipse cx="226" cy="{1642+nod:.1f}" rx="6" ry="7" fill="{INK}"/><circle cx="224" cy="{1640+nod:.1f}" r="2" fill="#FFF"/>',
              f'<path d="M198,{1676+nod:.1f} q6,16 14,2" fill="#F07A8A" stroke="#C85A6A" stroke-width="2"/>',
              f'<g transform="rotate({4*math.sin(t*5):.1f} 254 {1626+nod:.1f})">' + blob(f'M246,{1626+nod:.1f} C272,{1620+nod:.1f} 282,{1648+nod:.1f} 274,{1674+nod:.1f} C262,{1678+nod:.1f} 252,{1660+nod:.1f} 246,{1626+nod:.1f} Z', DOGD, 2) + '</g>']
        g += hd
    return boil('dog', ''.join(g), 0.8)

CAT = '#8D8F9E'
def cat(t):
    g = [floor_shadow(925, 1884, 80, 10, 0.3)]
    sw = 7 + 7 * math.sin(t * 1.7)
    g.append(f'<g transform="rotate({sw:.1f} 968 1858)">' + limb([(968, 1858), (1006, 1846), (1018, 1806), (1004, 1778)], CAT, 18) + '</g>')
    g.append(blob('M872,1880 C862,1820 884,1772 928,1768 C972,1772 990,1830 980,1880 Z', CAT, 3))
    g.append(ell(904, 1836, 16, 34, '#D9DAE2', 0))
    g.append(rr(884, 1856, 22, 28, 10, CAT, 2))
    g.append(blob('M884,1716 L894,1680 L912,1708 Z', CAT, 2) + blob('M926,1704 L944,1676 L950,1714 Z', CAT, 2))
    g.append(ball(914, 1730, 38, CAT, 3))
    blink = (t % 3.1) < 0.18
    for ex in (898, 922):
        if blink:
            g.append(f'<path d="M{ex-6},1726 h12" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
        else:
            g.append(f'<ellipse cx="{ex}" cy="1726" rx="6" ry="8" fill="#C7E36A" stroke="{INK}" stroke-width="2"/><ellipse cx="{ex-1}" cy="1726" rx="2" ry="6" fill="{INK}"/>')
    g.append(f'<path d="M904,1744 l6,5 l6,-5" stroke="{INK}" stroke-width="3" fill="#F2A0B0"/>')
    return boil('cat', ''.join(g), 0.8)

def yarn(t):
    x, d = pingpong(t, 565, 740, 70)
    r = 34; y = 1848
    rot = math.degrees(x / r)
    g = [floor_shadow(x, 1884, 38, 7, 0.3), ball(x, y, r, '#E86A92', 3)]
    g.append(f'<g transform="translate({x:.1f},{y}) rotate({rot:.1f})">'
             + ''.join(f'<path d="M-24,{o} Q0,{o-16} 24,{o}" stroke="{shade("#E86A92",0.72)}" stroke-width="3" fill="none"/>' for o in (-12, 0, 12))
             + '</g>')
    g.append(f'<path d="M{x - d*30:.1f},{y+26} q{-d*30:.1f},14 {-d*60:.1f},4" stroke="#E86A92" stroke-width="5" fill="none" stroke-linecap="round"/>')
    return ''.join(g)

def bottom(t, awake=False):
    return dog_bed() + dog(t, awake) + yarn(t) + cat(t)

# ---------------- caption ----------------
def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

CAPTIONS = [
    ["Here's how to get", '*your evenings back.*'],
    ['The jobs wrap up at 6.', '*Then shift two starts.*'],
    ['Copying texts into a spreadsheet.', '*Same info, typed twice.*'],
    ['Invoices by hand. Who paid?', '*Hello, midnight.*'],
    ['Simple automations', '*do the busywork for you.*'],
    ['Tip: if you type it twice,', '*it can probably be automated.*'],
]
CAP_SIZE = 46
def caption(i, lt):
    lines = [cap(s) for s in CAPTIONS[i]]
    lh = 60
    for ln in lines:
        wl = sum(tw(s, 'KBaloo', CAP_SIZE) for s, _ in ln)
        assert wl <= 940 - 90, (ln, wl)
    bh = 64 + lh * len(lines)
    o = ease((lt - 0.1) / 0.4)
    y0 = 1372 + 26 * (1 - o)
    txt = []
    for j, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BLUE if hl else INK}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 76 + j*lh:.1f}" font-family="KBaloo" font-size="{CAP_SIZE}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    body = (wall_shadow(f'<rect x="70" y="{y0:.1f}" width="940" height="{bh}" rx="34" fill="#000"/>', 8, 10, 0.35)
            + rr(70, y0, 940, bh, 34, CREAM, 3)
            + thumb(118, y0 + 30, 1.3, CREAM, 200, 0.35) + thumb(966, y0 + bh - 26, 1.3, CREAM, 20, 0.35)
            + ''.join(txt))
    return f'<g opacity="{o:.2f}">{boil("cap", body, 0.6)}</g>'

def night(op):
    if op <= 0: return ''
    return f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#vig)" opacity="{op:.2f}"/>'

# ---------------- scenes ----------------
def scene1(lt, t):
    g = [wall(0), floor(), clock(t, 11 + 56 / 60, 11 + 58 / 60, lt, 3.0)]
    # title card
    x0, y0, w, h = 60, 170, 700, 440
    lines = [('Still doing', CREAM, 92), ('paperwork at', CREAM, 92), ('midnight?', YEL, 104)]
    for s, _, sz in lines: fit(s, 'KLilita', sz, w - 80)
    k = back(lt / 0.5)
    body = (wall_shadow(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="40" fill="#000"/>', 12, 14, 0.35)
            + rr(x0, y0, w, h, 40, GREEN, 4) + thumb(x0 + 620, y0 + 380, 1.6, GREEN, 30, 0.3) + thumb(x0 + 70, y0 + 50, 1.4, GREEN, 200, 0.3)
            + ''.join(T(x0 + w / 2, y0 + 120 + j * 112, esc(s), 'KLilita', sz, c, extra=f'stroke="{shade(GREEN,0.6)}" stroke-width="8" paint-order="stroke"') for j, (s, c, sz) in enumerate(lines)))
    g.append(f'<g transform="translate({x0+w/2},{y0+h/2}) scale({0.7+0.3*k:.3f}) translate({-(x0+w/2)},{-(y0+h/2)})">{boil("title", body, 0.8)}</g>')
    g += [chair(), table(), mug(690, t), pile(26), person('slump', t, 'tired')]
    g.append(bottom(t))
    g.append(night(NIGHT[0]))
    return ''.join(g)

def scene2(lt, t):
    g = [wall(1), floor(), corkboard(1, t, lt), window(1, t), clock(t, 18.0, 18 + 2 / 60, lt, 2.8),
         chair(), table(), laptop('closed'), mug(560, t, ORANGE) if False else '', person('stand', t, 'neutral')]
    # text badge
    k = pop(lt, 0.5, 0.35)
    if k > 0:
        txt = '4 new texts'
        bw = tw(txt, 'KBaloo', 40) + 110
        fit(txt, 'KBaloo', 40, bw - 100)
        bx, by = 330, 640
        badge = (wall_shadow(f'<rect x="{bx}" y="{by}" width="{bw:.0f}" height="76" rx="38" fill="#000"/>', 6, 8, 0.25)
                 + rr(bx, by, bw, 76, 38, CREAM, 3) + ball(bx + 40, by + 38, 22, RED, 2)
                 + T(bx + 40, by + 49, '4', 'KMontBlack', 30, WHITE)
                 + T(bx + 72, by + 52, 'new texts', 'KBaloo', 40, INK, 'start'))
        fit('new texts', 'KBaloo', 40, bw - 72 - 24)
        cx_, cy_ = bx + bw / 2, by + 38
        g.append(f'<g transform="translate({cx_:.1f},{cy_}) scale({0.6+0.4*back(k):.3f}) translate({-cx_:.1f},{-cy_})">{boil("badge", badge, 0.8)}</g>')
    g.append(bottom(t))
    return ''.join(g)

TEXTS = [('Can you do Fri?', '12 Oak St'), ('Need a quote!', '4 Pine Ave'), ('Mon works for', 'me. 88 Elm Rd')]
ROWS = [('Dana', '12 Oak St', 'Fri'), ('Luis', '4 Pine Ave', 'Sat'), ('Kim', '88 Elm Rd', 'Mon')]
def scene3(lt, t):
    g = [wall(2), floor()]
    # phone card
    px, py, pw, ph = 60, 175, 290, 500
    k = back(lt / 0.4)
    ph_svg = [wall_shadow(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="46" fill="#000"/>', 10, 12, 0.35),
              rr(px, py, pw, ph, 46, '#33364A', 4),
              f'<rect x="{px+16}" y="{py+40}" width="{pw-32}" height="{ph-70}" rx="22" fill="{cg("#EEF3FF")}"/>',
              f'<rect x="{px+pw/2-30}" y="{py+16}" width="60" height="10" rx="5" fill="#1E2030"/>']
    by = py + 62
    for j, (l1, l2) in enumerate(TEXTS):
        bk = pop(lt, 0.3 + 0.55 * j, 0.3)
        if bk <= 0: continue
        bw = max(tw(l1, 'KBaloo', 28), tw(l2, 'KBaloo', 28)) + 36
        assert bw <= pw - 32 - 20, (l1, bw)
        bx = px + 28
        bub = (rr(bx, by, bw, 90, 22, '#D9DDE8', 2)
               + T(bx + 18, by + 38, esc(l1), 'KBaloo', 28, INK, 'start') + T(bx + 18, by + 72, esc(l2), 'KBaloo', 28, INK, 'start'))
        g_ = f'<g opacity="{bk:.2f}" transform="translate(0,{12*(1-bk):.1f})">{bub}</g>'
        ph_svg.append(g_)
        by += 90 + 18
    dk = pop(lt, 2.0, 0.3)
    if dk > 0:
        bx = px + 28
        dots = ''.join(f'<circle cx="{bx+26+j*24}" cy="{by+30 - 5*max(0.0, math.sin(t*8 - j*0.9)):.1f}" r="7" fill="#7D8499"/>' for j in range(3))
        ph_svg.append(f'<g opacity="{dk:.2f}">' + rr(bx, by, 100, 60, 22, '#D9DDE8', 2) + dots + '</g>')
    g.append(f'<g transform="translate({px+pw/2},{py+ph/2}) scale({0.7+0.3*k:.3f}) translate({-(px+pw/2)},{-(py+ph/2)})">{boil("phone", "".join(ph_svg), 0.8)}</g>')
    # spreadsheet card
    sx, sy, sw, sh = 400, 175, 620, 500
    k2 = back((lt - 0.15) / 0.4)
    cols = [(sx + 24, 150), (sx + 174, 270), (sx + 444, 152)]
    sp = [wall_shadow(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="34" fill="#000"/>', 10, 12, 0.35),
          rr(sx, sy, sw, sh, 34, CREAM, 4),
          rr(sx + 24, sy + 24, sw - 48, 80, 20, GREEN, 3),
          T(sx + sw / 2, sy + 80, 'CUSTOMERS', 'KLilita', 46, CREAM)]
    fit('CUSTOMERS', 'KLilita', 46, sw - 48 - 40)
    hy = sy + 130
    for (cx_, cw), lab in zip(cols, ('NAME', 'STREET', 'DAY')):
        sp.append(rr(cx_ + 4, hy, cw - 8, 54, 14, tint(BLUE, 0.75), 2))
        fit(lab, 'KMontXB', 28, cw - 24)
        sp.append(T(cx_ + cw / 2, hy + 37, lab, 'KMontXB', 28, shade(BLUE, 0.7)))
    # rows typed in after each text arrives
    cursor = None
    for r, row in enumerate(ROWS):
        ry = hy + 72 + r * 92
        sp.append(f'<rect x="{sx+28}" y="{ry}" width="{sw-56}" height="78" rx="14" fill="{tint(CREAM,0.5)}" stroke="{edge(CREAM)}" stroke-width="2"/>')
        start = 0.55 + 0.55 * r
        total = sum(len(c) for c in row)
        n = int(clamp((lt - start) / 0.5) * total)
        for (cx_, cw), cell in zip(cols, row):
            fit(cell, 'KBaloo', 30, cw - 20)
            shown = cell[:max(0, n)]
            n -= len(cell)
            if shown:
                sp.append(T(cx_ + 14, ry + 50, esc(shown), 'KBaloo', 30, INK, 'start'))
                if len(shown) < len(cell): cursor = (cx_ + 16 + tw(shown, 'KBaloo', 30), ry + 18)
    if cursor and int(t * 6) % 2 == 0:
        sp.append(f'<rect x="{cursor[0]:.1f}" y="{cursor[1]}" width="5" height="40" rx="2" fill="{BLUE}"/>')
    g.append(f'<g transform="translate({sx+sw/2},{sy+sh/2}) scale({0.7+0.3*k2:.3f}) translate({-(sx+sw/2)},{-(sy+sh/2)})">{boil("sheet", "".join(sp), 0.8)}</g>')
    g += [chair(), table(), laptop('open'), mug(900, t), person('type', t, 'neutral')]
    g.append(bottom(t))
    g.append(night(NIGHT[2]))
    return ''.join(g)

def scene4(lt, t):
    g = [wall(3), floor(), corkboard(3, t, lt), window(3, t), clock(t, 11 + 48 / 60, 11 + 57 / 60, lt, 3.6),
         chair(), table(), notepad()]
    # the pile grows: a sheet drops every 0.3 s
    n0, step = 9, 0.30
    landed = int(clamp(lt / step, 0, 11))
    n = n0 + landed
    fall = None
    if landed < 11:
        ph = (lt % step) / step
        top = TABLE_Y - 11 * (n + 1)
        fall = (top - 50 * (1 - ph * ph), 4 * (1 - ph))
    g.append(pile(n, t, fall))
    g.append(person('write', t, 'tired'))
    g.append(bottom(t))
    g.append(night(NIGHT[3]))
    return ''.join(g)

FIX = [('New booking', 'cal', ('Added to your', 'customer list'), 'list'),
       ('Job marked done', 'check', ('Invoice sends', 'by itself'), 'plane'),
       ('Payment due', 'clock', ('Friendly reminder', 'goes out'), 'bell')]
def icon(kind, cx, cy, t):
    g = [ball(cx, cy, 36, WHITE, 2, False)]
    if kind == 'cal':
        g.append(rr(cx - 20, cy - 16, 40, 36, 6, WHITE, 3) + f'<rect x="{cx-20}" y="{cy-16}" width="40" height="11" rx="4" fill="{RED}"/>'
                 + ''.join(f'<rect x="{cx-12+j*10}" y="{cy+1+k*9}" width="5" height="5" fill="{INK}"/>' for j in range(3) for k in range(2)))
    elif kind == 'check':
        g.append(f'<path d="M{cx-16},{cy} l10,11 l22,-22" stroke="{GREEN}" stroke-width="9" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    elif kind == 'clock':
        g.append(f'<circle cx="{cx}" cy="{cy}" r="20" fill="none" stroke="{INK}" stroke-width="5"/><path d="M{cx},{cy-11} V{cy} L{cx+9},{cy+6}" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>')
    elif kind == 'list':
        g.append(''.join(f'<circle cx="{cx-14}" cy="{cy-12+k*12}" r="3.5" fill="{BLUE}"/><path d="M{cx-6},{cy-12+k*12} H{cx+18}" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>' for k in range(3)))
    elif kind == 'plane':
        g.append(f'<path d="M{cx-20},{cy+2} L{cx+20},{cy-16} L{cx+6},{cy+18} L{cx-2},{cy+6} Z" fill="{BLUE}" stroke="{shade(BLUE,0.7)}" stroke-width="2" stroke-linejoin="round"/>')
    elif kind == 'bell':
        sw_ = 10 * math.sin(t * 8)
        g.append(f'<g transform="rotate({sw_:.1f} {cx} {cy-18})"><path d="M{cx-16},{cy+10} Q{cx-16},{cy-18} {cx},{cy-18} Q{cx+16},{cy-18} {cx+16},{cy+10} Z" fill="{YEL}" stroke="{shade(YEL,0.6)}" stroke-width="3"/>'
                 f'<circle cx="{cx}" cy="{cy+14}" r="4" fill="{shade(YEL,0.6)}"/></g>')
    return ''.join(g)

def scene5(lt, t):
    g = [wall(4), floor()]
    for j, (lab, ic1, lab2, ic2) in enumerate(FIX):
        at = 0.4 + 1.5 * j
        k = pop(lt, at, 0.4)
        if k <= 0: continue
        x0, y0, w, h = 60, 160 + j * 190, 960, 160
        lp = (x0 + 20, y0 + 24, 380, 112)
        rp = (x0 + 20 + 380 + 70, y0 + 24, 450, 112)
        fit(lab, 'KBaloo', 32, lp[2] - 104 - 22)
        for s in lab2: fit(s, 'KBaloo', 32, rp[2] - 100 - 16)
        arrow_k = pop(lt, at + 0.25, 0.35)
        ax0, ax1, ay = lp[0] + lp[2] + 12, rp[0] - 12, y0 + 80
        body = [wall_shadow(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="36" fill="#000"/>', 8, 10, 0.3),
                rr(x0, y0, w, h, 36, CREAM, 3), thumb(x0 + 930, y0 + 30, 1.2, CREAM, 0, 0.3),
                rr(*lp, 56, tint(BLUE, 0.72), 3), icon(ic1, lp[0] + 58, lp[1] + 56, t),
                T(lp[0] + 104, lp[1] + 67, esc(lab), 'KBaloo', 32, INK, 'start')]
        if arrow_k > 0:
            ax = ax0 + (ax1 - ax0 - 6) * arrow_k
            body.append(limb([(ax0 + 2, ay), (ax - 12, ay)], GREEN, 14))
            body.append(f'<path d="M{ax-16:.1f},{ay-16} L{ax+2:.1f},{ay} L{ax-16:.1f},{ay+16} Z" fill="{cg(GREEN)}" stroke="{edge(GREEN)}" stroke-width="2" stroke-linejoin="round"/>')
        rk = pop(lt, at + 0.5, 0.35)
        if rk > 0:
            rcx = rp[0] + rp[2] / 2
            res = (rr(*rp, 56, tint(GREEN, 0.72), 3) + icon(ic2, rp[0] + 58, rp[1] + 56, t)
                   + T(rp[0] + 104, rp[1] + 50, esc(lab2[0]), 'KBaloo', 32, INK, 'start')
                   + T(rp[0] + 104, rp[1] + 88, esc(lab2[1]), 'KBaloo', 32, INK, 'start'))
            body.append(f'<g transform="translate({rcx},{y0+80}) scale({0.6+0.4*back(rk):.3f}) translate({-rcx},{-(y0+80)})">{res}</g>')
        cxk, cyk = x0 + w / 2, y0 + h / 2
        g.append(f'<g transform="translate({cxk},{cyk}) scale({0.6+0.4*back(k):.3f}) translate({-cxk},{-cyk})">{boil("fix"+str(j), "".join(body), 0.8)}</g>')
    # the pile melts away a third at a time, one sheet per pose, from the top
    n = 20.0
    for j in range(3):
        at = 0.4 + 1.5 * j + 0.7
        n -= clamp((lt - at) / 0.8) * (7 if j < 2 else 6)
    mood = 'happy' if lt > 3.2 else 'neutral'
    g += [chair(), table(), laptop('open'), pile(max(0.0, n)), person('rest', t, mood)]
    g.append(bottom(t))
    return ''.join(g)

def scene6(lt, t):
    g = [wall(5), floor(), corkboard(5, t, lt), window(5, t), clock(t, 19.0, 19 + 2 / 60, lt, 3.2),
         chair(), table(), laptop('closed'), plate(t), person('eat', t, 'happy')]
    g.append(bottom(t, awake=True))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = [f'<rect x="0" y="0" width="{W}" height="1430" fill="{cg(BLUE)}"/>']
    for x, y, r in ((140, 520, 30), (930, 610, 200), (220, 1120, 90), (880, 1240, 10), (540, 1380, 150)):
        g.append(thumb(x, y, 2.4, BLUE, r, 0.25))
    for k, (sx, sy) in enumerate(((150, 230), (930, 200), (110, 760), (970, 780))):
        s = 0.7 + 0.3 * abs(math.sin(t * 2.4 + k * 1.3))
        g.append(f'<g transform="translate({sx},{sy}) scale({s:.2f})"><path d="M0,-26 L7,-7 L26,0 L7,7 L0,26 L-7,7 L-26,0 L-7,-7 Z" fill="{cg(YEL)}" stroke="{edge(YEL)}" stroke-width="2"/></g>')
    k = ease(lt / 0.5)
    lw = 600; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{190 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    for s, sz in (('Get your', 104), ('evenings back.', 104)): fit(s, 'KLilita', sz, 960)
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 560, 'Get your', 'KLilita', 104, WHITE, extra=f'stroke="{shade(BLUE,0.6)}" stroke-width="10" paint-order="stroke"')
             + T(540, 676, 'evenings back.', 'KLilita', 104, YEL, extra=f'stroke="{shade(BLUE,0.6)}" stroke-width="10" paint-order="stroke"') + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    fit('Send me a DM', 'KMontXB', 56, 600 - 80)
    btn = (f'<rect x="-300" y="-64" width="600" height="128" rx="64" fill="#0B2A5C" opacity="0.35" transform="translate(8,10)" filter="url(#soft)"/>'
           + rr(-300, -64, 600, 128, 64, YEL, 4) + T(0, 20, 'Send me a DM', 'KMontXB', 56, INK))
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,830) scale({pul*(0.9+0.1*bk):.3f})">{btn}</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 984, 'thirdhandai.com', 'KMontBold', 46, WHITE) + '</g>')
    # three automation badges bobbing
    for j, (kind, x) in enumerate((('list', 270), ('plane', 540), ('bell', 810))):
        bkk = pop(lt, 0.8 + 0.15 * j, 0.35)
        if bkk <= 0: continue
        y = 1190 + 10 * math.sin(t * 2.5 + j * 1.4)
        badge = ball(x, y, 92, tint(BLUE, 0.25), 3) + f'<g transform="translate({x},{y}) scale(1.7) translate({-x},{-y})">{icon(kind, x, y, t)}</g>'
        g.append(f'<g opacity="{bkk:.2f}">{boil("b"+str(j), badge, 0.8)}</g>')
    g.append(floor(1420))
    g.append(rr(-10, 1408, W + 20, 26, 6, tint(BLUE, 0.5), 2))
    g.append(bottom(t, awake=True))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def draw_scene(i, lt, t):
    body = SCENE_FN[i](lt, t)
    if i < 6:
        body += caption(i, lt) + tag(TAGS[i], lt)
    return body

STATIC_DEFS = ('<filter id="soft" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="7"/></filter>'
               '<radialGradient id="vig" cx="0.5" cy="0.45" r="0.75"><stop offset="0.35" stop-color="#140C2A" stop-opacity="0"/><stop offset="1" stop-color="#140C2A" stop-opacity="1"/></radialGradient>'
               '<linearGradient id="wallshade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity="0.12"/><stop offset="0.7" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.10"/></linearGradient>')

def frame_svg(n):
    global FN
    FN = n
    t = n / FPS
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s - 1e-9)
    s, e = SCENES[i]
    parts = []
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    if i > 0 and a < 1:
        parts.append(draw_scene(i - 1, t - SCENES[i - 1][0], t))
    parts.append(f'<g opacity="{a:.3f}">{draw_scene(i, t - s, t)}</g>')
    flick = ((zlib.crc32(f'fl{n}'.encode()) & 255) / 255) * 0.03
    parts.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#000" opacity="{flick:.3f}"/>')
    body = ''.join(parts)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<defs>{STATIC_DEFS}{gdefs()}</defs>{body}</svg>')

# ---------------- clay grain (fine grit + soft thumb mottling) ----------------
_GRAIN = None
def grain():
    global _GRAIN
    if _GRAIN is None:
        rng = np.random.default_rng(7)
        fine = rng.normal(0, 1, (H, W))
        blot = np.array(Image.fromarray(((rng.normal(0, 1, (H // 8, W // 8)) * 40) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6)), dtype=np.float32)
        blot = (blot - 128) / 40
        _GRAIN = (0.5 + fine * 0.018 + blot * 0.025).astype(np.float32)[..., None]
    return _GRAIN

def clayify(path):
    im = np.asarray(Image.open(path).convert('RGB'), dtype=np.float32) / 255
    B = grain()
    out = (1 - 2 * B) * im * im + 2 * B * im
    Image.fromarray((out.clip(0, 1) * 255 + 0.5).astype(np.uint8)).save(path)

def render_to(n, out):
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(n).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode()[:2000])
    clayify(out)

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
