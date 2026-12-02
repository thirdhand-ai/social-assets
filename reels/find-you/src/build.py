#!/usr/bin/env python3
"""Third Hand AI reel: "They booked. Can they find you?" (road trip map).
The trip a customer takes AFTER booking: vague confirmation, lost, parking and doors, then a confirmation that does the navigating.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (see fonts.py).
`python3 build.py check` builds every frame and asserts text fits its shape and moving cars never touch labels or signs."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people import figure

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()

INK = '#1F2433'; WHITE = '#FFFFFF'; BLUE = '#2A73D9'; BLUED = '#1D56A8'; GREEN = '#1A845C'; GREEND = '#126645'
RED = '#E5484D'; REDD = '#B8322F'; YEL = '#FFD23F'; YELD = '#E0AE12'; PAPER = '#F8F0DC'; PAPERD = '#EBDFC2'
PARK = '#BFE3A8'; PARKD = '#9CCF82'; WATER = '#A9D8F5'; WATERD = '#7FC2EC'; GREY = '#8A8F9C'; LGREY = '#D9DCE3'
ASPH = '#4B505E'; ASPHL = '#5A6070'; GRASS = '#7CC060'; GRASSD = '#5FA347'; SKIN = '#C68863'; ORANGE = '#F28C28'
PURPLE = '#8B6FD6'; TEAL = '#2BB3A3'; BRICK = '#E7CFA8'; BRICKD = '#D4B487'

SCENES = [(0.0, 3.2), (3.2, 6.6), (6.6, 10.0), (10.0, 13.4), (13.4, 18.0), (18.0, 21.4), (21.4, 24.6)]
DUR = SCENES[-1][1]
FADE = 0.35
PANEL = (40, 330, 1040, 1300)   # fold-out map panel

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
def pingpong(t, lo, hi, speed, ph=0.0):
    span = hi - lo; d = (t * speed + ph) % (2 * span)
    return (lo + d, 1) if d < span else (hi - (d - span), -1)

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def fit(text, font, size, maxw):
    w = tw(text, font, size)
    assert w <= maxw, (text, w, maxw)
    return w

def fit_size(text, font, size, maxw, lo=30):
    while size > lo and tw(text, font, size) > maxw: size -= 1
    fit(text, font, size, maxw)
    return size

# ---------------- overlap bookkeeping (used by `check`) ----------------
CHK = {'on': False, 'boxes': [], 'movers': [], 'lines': []}
def reg(x0, y0, x1, y1, name):
    if CHK['on']: CHK['boxes'].append((x0, y0, x1, y1, name))
def mov(x, y, r, name):
    if CHK['on']: CHK['movers'].append((x, y, r, name))
def regline(pts, hw, name):
    if CHK['on']: CHK['lines'].append((pts, hw, name))

def circ_rect_gap(x, y, r, b):
    dx = max(b[0] - x, 0, x - b[2]); dy = max(b[1] - y, 0, y - b[3])
    return math.hypot(dx, dy) - r

def run_checks(label):
    for (x, y, r, mn) in CHK['movers']:
        for b in CHK['boxes']:
            g = circ_rect_gap(x, y, r, b)
            assert g >= 6, (label, mn, 'touches', b[4], round(g, 1))
        if mn.startswith('mapcar'):
            assert PANEL[0] + 10 <= x - r and x + r <= PANEL[2] - 10 and PANEL[1] + 10 <= y - r and y + r <= PANEL[3] - 10, (label, mn, 'leaves panel', x, y)
    for (pts, hw, ln) in CHK['lines']:
        for b in CHK['boxes']:
            for (x, y) in pts[::3]:
                g = circ_rect_gap(x, y, hw, b)
                assert g >= 4, (label, ln, 'runs under', b[4], round(g, 1), (round(x), round(y)))

# ---------------- route helpers ----------------
def catmull(pts, n=24, closed=False):
    P = list(pts)
    if closed: P = [P[-1]] + P + [P[0], P[1]]
    else: P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            u = k / n; u2 = u * u; u3 = u2 * u
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * u3) for j in (0, 1)))
    out.append(P[-2])
    return out

class Route:
    def __init__(self, pts):
        self.p = pts; self.c = [0.0]
        for i in range(1, len(pts)):
            self.c.append(self.c[-1] + math.dist(pts[i - 1], pts[i]))
        self.L = self.c[-1]
    def at(self, f):
        d = clamp(f) * self.L
        lo, hi = 0, len(self.c) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if self.c[m] <= d: lo = m
            else: hi = m
        seg = self.c[hi] - self.c[lo] or 1
        k = (d - self.c[lo]) / seg
        (x0, y0), (x1, y1) = self.p[lo], self.p[hi]
        return lerp(x0, x1, k), lerp(y0, y1, k), math.degrees(math.atan2(y1 - y0, x1 - x0))
    def upto(self, f):
        d = clamp(f) * self.L
        pts = [q for q, c in zip(self.p, self.c) if c <= d]
        x, y, _ = self.at(f)
        return pts + [(x, y)]
    def d(self, pts=None):
        pts = pts or self.p
        return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)

# ---------------- icons ----------------
def house(x, y, s=1.0, c=RED):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
            f'<path d="M-40,-4 L0,-40 L40,-4 Z" fill="{c}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<rect x="-30" y="-6" width="60" height="44" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="-9" y="12" width="18" height="26" fill="{BLUE}"/></g>')

def pin(x, y, c=RED, s=1.0, inner='dot'):
    """teardrop map pin, point at (x, y); height about 92*s"""
    ins = f'<circle cx="0" cy="-60" r="13" fill="{WHITE}"/>'
    if inner == '?':
        ins = T(0, -45, '?', 'RMontBlack', 44, WHITE)
    elif inner == 'check':
        ins = '<path d="M-14,-60 L-4,-49 L15,-71" stroke="#FFFFFF" stroke-width="8" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
            f'<ellipse cx="0" cy="0" rx="18" ry="6" fill="#000" opacity="0.18"/>'
            f'<path d="M0,0 C-10,-22 -34,-38 -34,-60 C-34,-80 -18,-94 0,-94 C18,-94 34,-80 34,-60 C34,-38 10,-22 0,0 Z" fill="{c}" stroke="{INK}" stroke-width="5"/>{ins}</g>')

def icon(kind, x, y, r, c):
    g = [f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>']
    k = r / 32
    tr = f'translate({x},{y}) scale({k:.3f})'
    if kind == 'P':
        g.append(f'<g transform="{tr}">' + T(0, 14, 'P', 'RMontBlack', 40, WHITE) + '</g>')
    elif kind == 'door':
        g.append(f'<g transform="{tr}"><rect x="-11" y="-17" width="22" height="34" rx="2" fill="none" stroke="#FFFFFF" stroke-width="5"/><circle cx="5" cy="2" r="3" fill="#FFFFFF"/></g>')
    elif kind == 'list':
        g.append(f'<g transform="{tr}"><rect x="-13" y="-16" width="26" height="34" rx="4" fill="none" stroke="#FFFFFF" stroke-width="5"/>'
                 '<rect x="-6" y="-21" width="12" height="8" rx="2" fill="#FFFFFF"/><path d="M-6,-3 h12 M-6,7 h12" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round"/></g>')
    elif kind == 'chat':
        g.append(f'<g transform="{tr}"><path d="M-16,-12 Q-16,-18 -10,-18 H10 Q16,-18 16,-12 V4 Q16,10 10,10 H-2 L-10,18 L-9,10 H-10 Q-16,10 -16,4 Z" fill="#FFFFFF"/></g>')
    elif kind == 'q':
        g.append(f'<g transform="{tr}">' + T(0, 15, '?', 'RMontBlack', 44, WHITE) + '</g>')
    elif kind == 'bolt':
        g.append(f'<g transform="{tr}"><path d="M4,-22 L-12,4 L0,4 L-4,22 L12,-4 L0,-4 Z" fill="{YEL}" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/></g>')
    return ''.join(g)

def tag(cx, cy, text, size=34, fill=WHITE, txt=INK, font='RMontXB', stroke=INK, padx=22, name=None, h=None):
    w = tw(text, font, size) + 2 * padx
    h = h or size + 26
    x0, y0 = cx - w / 2, cy - h / 2
    reg(x0, y0, x0 + w, y0 + h, name or text)
    return (f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{h}" rx="{h/2-4:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="4"/>'
            + T(cx, cy + size * 0.36, text, font, size, txt))

# ---------------- cars ----------------
def car_top(x, y, ang, c=RED, s=1.0, name='mapcar'):
    if not name.startswith('parked'): mov(x, y, 46 * s, name)
    cd = {RED: REDD}.get(c, c)
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang:.1f}) scale({s:.3f})">'
            f'<rect x="-38" y="-18" width="80" height="44" rx="12" fill="#000" opacity="0.15"/>'
            f'<rect x="-40" y="-22" width="80" height="44" rx="13" fill="{c}" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="-18" y="-15" width="30" height="30" rx="6" fill="{cd}" opacity="0.55"/>'
            f'<path d="M14,-16 L24,-13 L24,13 L14,16 Z" fill="#CDEBFF" stroke="{INK}" stroke-width="2.5"/>'
            f'<path d="M-24,-14 L-30,-11 L-30,11 L-24,14 Z" fill="#CDEBFF" stroke="{INK}" stroke-width="2.5"/>'
            f'<rect x="34" y="-17" width="6" height="8" rx="2" fill="{YEL}"/><rect x="34" y="9" width="6" height="8" rx="2" fill="{YEL}"/></g>')

def car_side(x, y, s, t, roll, c=RED):
    """side-view hatchback driving right; origin = ground under the middle; about 300 x 165 at s=1"""
    spin = roll * 1.8
    wheels = ''
    for wx in (-92, 96):
        spokes = ''.join(f'<path d="M0,0 L{18*math.cos(math.radians(spin+a)):.1f},{18*math.sin(math.radians(spin+a)):.1f}" stroke="#9AA1AE" stroke-width="5" stroke-linecap="round"/>' for a in (0, 120, 240))
        wheels += (f'<g transform="translate({wx},-32)"><circle r="32" fill="#2A2D36"/><circle r="20" fill="#C9CED8"/>{spokes}<circle r="6" fill="#2A2D36"/></g>')
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
            f'<ellipse cx="0" cy="2" rx="150" ry="9" fill="#000" opacity="0.25"/>'
            f'<rect x="-74" y="-168" width="104" height="16" rx="5" fill="{BLUE}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M-104,-96 L-82,-150 Q-78,-156 -70,-156 L46,-156 Q56,-156 62,-150 L100,-100 Z" fill="{c}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<path d="M-86,-102 L-70,-142 L-22,-142 L-22,-102 Z" fill="#CDEBFF" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M-10,-102 L-10,-142 L48,-142 L80,-102 Z" fill="#CDEBFF" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M14,-130 C14,-142 34,-142 34,-130 L34,-124 L14,-124 Z" fill="#3B2416"/>'
            f'<circle cx="24" cy="-120" r="11" fill="{SKIN}"/>'
            f'<path d="M6,-102 Q24,-114 42,-102 Z" fill="{GREEN}"/>'
            f'<path d="M-150,-96 Q-152,-34 -140,-32 L148,-32 Q156,-40 154,-70 Q150,-96 120,-100 Z" fill="{c}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<rect x="138" y="-82" width="16" height="14" rx="4" fill="{YEL}" stroke="{INK}" stroke-width="3"/>'
            f'<rect x="-152" y="-84" width="12" height="16" rx="3" fill="#FF6B6B" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M-20,-92 V-40" stroke="{INK}" stroke-width="3" opacity="0.5"/>'
            f'<rect x="-2" y="-78" width="16" height="5" rx="2" fill="{INK}" opacity="0.6"/>'
            f'{wheels}</g>')

# ---------------- global layers: sky, progress strip, road ----------------
SPEEDS = [250, 250, 300, 110, 250, 200, 250]
_DT = 1 / 300
_DIST = [0.0]
def _speed(t):
    for i, (s, e) in enumerate(SCENES):
        if t < e or i == len(SCENES) - 1:
            if i > 0 and t - s < 0.6:
                return lerp(SPEEDS[i - 1], SPEEDS[i], inout((t - s) / 0.6))
            return SPEEDS[i]
for _k in range(int((DUR + 1) / _DT)):
    _DIST.append(_DIST[-1] + _speed(_k * _DT) * _DT)
def dist(t): return _DIST[min(len(_DIST) - 1, max(0, int(t / _DT)))]

def sky():
    return (f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9FD4FA"/><stop offset="1" stop-color="#E4F4FF"/></linearGradient></defs>'
            f'<rect width="{W}" height="{H}" fill="url(#sky)"/>')

PROG = [90, 240, 390, 540, 690, 840, 990]
def progress(t):
    y = 316
    g = [f'<path d="M{PROG[0]},{y} H{PROG[-1]}" stroke="{INK}" stroke-width="5" stroke-dasharray="14 12" opacity="0.55"/>']
    # car position along the strip
    i = scene_index(t); s, e = SCENES[i]; lt = t - s
    if i == 0:
        x = PROG[0]
    else:
        x = lerp(PROG[i - 1], PROG[i], inout(lt / 1.4))
    for k, px in enumerate(PROG):
        done = px <= x + 1
        if k == len(PROG) - 1:
            # finish flag
            g.append(f'<rect x="{px-2}" y="{y-34}" width="5" height="42" fill="{INK}"/>')
            for r in range(2):
                for c_ in range(3):
                    col = INK if (r + c_) % 2 == 0 else WHITE
                    g.append(f'<rect x="{px+3+c_*9}" y="{y-34+r*9}" width="9" height="9" fill="{col}"/>')
            g.append(f'<rect x="{px+3}" y="{y-34}" width="27" height="18" fill="none" stroke="{INK}" stroke-width="2"/>')
        else:
            g.append(f'<circle cx="{px}" cy="{y}" r="11" fill="{GREEN if done else WHITE}" stroke="{INK}" stroke-width="4"/>')
    if i < len(PROG) - 1 or x < PROG[-1] - 40:
        bob = 1.5 * math.sin(t * 14)
        g.append(f'<g transform="translate({x:.1f},{y-27+bob:.1f}) scale(0.62)">'
                 f'<path d="M-34,-6 L-24,-26 L22,-26 L34,-8 L44,-6 Q48,-6 48,2 L48,10 L-44,10 L-44,0 Q-44,-6 -34,-6 Z" fill="{RED}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                 f'<circle cx="-24" cy="12" r="9" fill="{INK}"/><circle cx="28" cy="12" r="9" fill="{INK}"/></g>')
    return ''.join(g)

ROAD_Y = 1656
def road(t):
    d = dist(t)
    g = [f'<rect x="0" y="1600" width="{W}" height="{ROAD_Y-1600}" fill="{GRASS}"/>',
         f'<rect x="0" y="1600" width="{W}" height="6" fill="{GRASSD}"/>',
         f'<rect x="0" y="{ROAD_Y}" width="{W}" height="{H-ROAD_Y}" fill="{ASPH}"/>',
         f'<rect x="0" y="{ROAD_Y+8}" width="{W}" height="6" fill="{WHITE}" opacity="0.9"/>',
         f'<rect x="0" y="1904" width="{W}" height="6" fill="{WHITE}" opacity="0.9"/>']
    off = d % 160
    g.append(''.join(f'<rect x="{x - off:.1f}" y="1702" width="80" height="10" rx="3" fill="{YEL}"/>' for x in range(0, W + 200, 160)))
    # far-lane texture specks
    off2 = d % 220
    g.append(''.join(f'<rect x="{x - off2:.1f}" y="1680" width="36" height="5" rx="2" fill="{ASPHL}"/>' for x in range(60, W + 260, 220)))
    # car
    i = scene_index(t)
    cx = 330 + 22 * math.sin(t * 0.9)
    if i == 2: cx += 14 * math.sin(t * 5.0)
    bob = 2.5 * math.sin(t * (9 if i != 3 else 4))
    # exhaust puffs drift back from the tailpipe
    for k in range(4):
        ph = (t * 1.6 + k / 4) % 1.0
        px = cx - 160 - ph * 120; py = 1858 - ph * 26
        g.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{8 + ph*14:.1f}" fill="#FFFFFF" opacity="{0.55*(1-ph):.2f}"/>')
    g.append(car_side(cx, 1890 + bob * 0.3, 1.0, t, d, RED).replace(f'translate({cx:.1f},', f'translate({cx:.1f},', 1))
    return ''.join(g)

# roadside items for each scene (they ride the same road scroll)
ROADSIDE = [
    [('tree',), ('sign', 'BOOKED!', GREEN), ('tree',), ('mile', '1'), ('tree',), ('sign', 'NEXT STOP', GREEN), ('tree',)],
    [('tree',), ('mile', '2'), ('sign', 'ADDRESS?', GREEN), ('tree',), ('tree',), ('sign', 'NO DETAILS', GREEN), ('tree',)],
    [('sign', 'OAK ST', GREEN), ('tree',), ('sign', 'OAK AVE', GREEN), ('mile', '3'), ('sign', 'U-TURN', GREEN), ('tree',), ('sign', 'OAK ST', GREEN)],
    [('sign', 'PERMIT ONLY', RED), ('tree',), ('sign', 'TOW ZONE', RED), ('tree',), ('sign', 'NO PARKING', RED)],
    [('tree',), ('sign', 'SHORTCUT', BLUE), ('tree',), ('mile', '4'), ('sign', 'EASY ROUTE', BLUE), ('tree',), ('tree',)],
    [('tree',), ('sign', 'JUNIPER PT', GREEN), ('tree',), ('sign', 'PARK HERE', BLUE), ('tree',), ('tree',)],
    [('tree',), ('sign', 'THIRD HAND AI', BLUE), ('tree',), ('mile', '5'), ('tree',), ('sign', 'SEND A DM', GREEN), ('tree',)],
]
def item_w(it):
    if it[0] == 'tree': return 90
    if it[0] == 'mile': return 50
    return tw(it[1], 'RFredBold', 32) + 40

def roadside(i, t):
    lt = t - SCENES[i][0]
    shift = dist(t) - dist(SCENES[i][0])
    x = 70; g = []
    for k, it in enumerate(ROADSIDE[i]):
        w = item_w(it)
        sx = x - shift
        x += w + 90
        if sx + w < -20 or sx > W + 20: continue
        if it[0] == 'tree':
            cx = sx + w / 2; sw = 3 * math.sin(t * 2 + k)
            g.append(f'<rect x="{cx-7:.1f}" y="1600" width="14" height="44" fill="#8E5B30"/>'
                     f'<g transform="rotate({sw:.1f},{cx:.1f},1640)"><circle cx="{cx:.1f}" cy="1590" r="32" fill="{GRASSD}" stroke="{INK}" stroke-width="4"/>'
                     f'<circle cx="{cx-12:.1f}" cy="1582" r="10" fill="#8FD06B"/></g>')
        elif it[0] == 'mile':
            cx = sx + w / 2
            g.append(f'<rect x="{cx-4:.1f}" y="1600" width="8" height="44" fill="{GREY}"/>'
                     f'<rect x="{cx-23:.1f}" y="1562" width="46" height="54" rx="6" fill="{GREEN}" stroke="{WHITE}" stroke-width="3"/>'
                     + T(cx, 1601, it[1], 'RFredBold', 34, WHITE))
        else:
            _, text, col = it
            fit(text, 'RFredBold', 32, w - 28)
            g.append(f'<rect x="{sx+w*0.25-4:.1f}" y="1610" width="8" height="34" fill="{GREY}"/><rect x="{sx+w*0.75-4:.1f}" y="1610" width="8" height="34" fill="{GREY}"/>'
                     f'<rect x="{sx:.1f}" y="1560" width="{w:.1f}" height="54" rx="8" fill="{col}" stroke="{WHITE}" stroke-width="3"/>'
                     + T(sx + w / 2, 1598, text, 'RFredBold', 32, WHITE))
    return ''.join(g)

# ---------------- per-scene header: highway sign + widget ----------------
SIGNS = [('THIRD HAND AI', 'ROAD TRIP TIP'), ('STOP 1', 'BOOKED!'), ('STOP 2', 'LOST'), ('STOP 3', 'PARKING?'),
         ('THE FIX', 'SHORTCUT'), ('STOP 4', 'ARRIVED'), ('NEXT EXIT', 'THIRD HAND AI')]
def hw_sign(i, lt):
    small, big = SIGNS[i]
    x0, y0, x1, y1 = 50, 34, 720, 222
    g = [f'<rect x="200" y="{y1-6}" width="14" height="50" fill="{GREY}"/><rect x="556" y="{y1-6}" width="14" height="50" fill="{GREY}"/>',
         f'<rect x="{x0+6}" y="{y0+8}" width="{x1-x0}" height="{y1-y0}" rx="24" fill="#000" opacity="0.15"/>',
         f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="24" fill="{GREEN}" stroke="{INK}" stroke-width="4"/>',
         f'<rect x="{x0+11}" y="{y0+11}" width="{x1-x0-22}" height="{y1-y0-22}" rx="16" fill="none" stroke="{WHITE}" stroke-width="5"/>']
    fit(small, 'RFredSemi', 38, 560)
    g.append(T(385, y0 + 72, small, 'RFredSemi', 38, '#D7F2E4', extra='letter-spacing="3"'))
    sz = fit_size(big, 'RMontBlack', 76, 590, lo=50)
    o = ease(lt / 0.4)
    g.append(f'<g opacity="{o:.2f}">' + T(385, y0 + 152 + 10 * (1 - o), big, 'RMontBlack', sz, WHITE) + '</g>')
    return ''.join(g)

WX, WY = 885, 124
def pill(cx, cy, text, fill, txt, size=34, w=None):
    w = w or tw(text, 'RFredBold', size) + 44
    fit(text, 'RFredBold', size, w - 30)
    return (f'<rect x="{cx-w/2:.1f}" y="{cy-27:.1f}" width="{w:.1f}" height="54" rx="27" fill="{fill}" stroke="{INK}" stroke-width="4"/>'
            + T(cx, cy + 12, text, 'RFredBold', size, txt))

def clock_widget(t, lt, m0, m1, status, col, dur):
    m = lerp(m0, m1, clamp(lt / dur))
    hh, mm = divmod(int(m), 60)
    ma = (m % 60) * 6; ha = ((m / 60) % 12) * 30
    face = (f'<circle cx="{WX}" cy="{WY-8}" r="78" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>'
            + ''.join(f'<rect x="{WX-3}" y="{WY-8-70}" width="6" height="14" rx="3" fill="{INK}" transform="rotate({a},{WX},{WY-8})"/>' for a in range(0, 360, 30))
            + f'<path d="M{WX},{WY-8} L{WX},{WY-8-38}" stroke="{INK}" stroke-width="9" stroke-linecap="round" transform="rotate({ha:.1f},{WX},{WY-8})"/>'
            + f'<path d="M{WX},{WY-8} L{WX},{WY-8-60}" stroke="{col}" stroke-width="6" stroke-linecap="round" transform="rotate({ma:.1f},{WX},{WY-8})"/>'
            + f'<circle cx="{WX}" cy="{WY-8}" r="8" fill="{INK}"/>')
    hh12 = hh % 12 or 12
    txt = f'{hh12}:{mm:02d}' + (f' {status}' if status else '')
    return face + pill(WX, 236, txt, col, WHITE if col != WHITE else INK, 32, 216)

def widget(i, t, lt):
    if i == 0:   # compass
        a = 18 * math.sin(t * 2.2) + 6 * math.sin(t * 5.1)
        g = (f'<circle cx="{WX}" cy="{WY+4}" r="96" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>'
             f'<circle cx="{WX}" cy="{WY+4}" r="80" fill="none" stroke="{LGREY}" stroke-width="4"/>'
             + T(WX, WY - 44, 'N', 'RMontBlack', 34, RED) + T(WX, WY + 82, 'S', 'RMontBlack', 30, INK)
             + T(WX - 62, WY + 15, 'W', 'RMontBlack', 30, INK) + T(WX + 62, WY + 15, 'E', 'RMontBlack', 30, INK)
             + f'<g transform="rotate({a:.1f},{WX},{WY+4})"><path d="M{WX},{WY-36} L{WX+12},{WY+4} L{WX-12},{WY+4} Z" fill="{RED}"/>'
             f'<path d="M{WX},{WY+44} L{WX+12},{WY+4} L{WX-12},{WY+4} Z" fill="{INK}"/><circle cx="{WX}" cy="{WY+4}" r="7" fill="{YEL}" stroke="{INK}" stroke-width="3"/></g>')
        return g
    if i == 1:   # calendar page that swings on its ring
        a = 4 * math.sin(t * 3)
        sz = fit_size('10:00', 'RMontBlack', 60, 150)
        return (f'<g transform="rotate({a:.1f},{WX},46)">'
                f'<rect x="{WX-90}" y="56" width="180" height="200" rx="18" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
                f'<path d="M{WX-90},74 Q{WX-90},56 {WX-72},56 H{WX+72} Q{WX+90},56 {WX+90},74 V120 H{WX-90} Z" fill="{RED}" stroke="{INK}" stroke-width="5"/>'
                + T(WX, 104, 'THU', 'RFredBold', 40, WHITE) + T(WX, 192, '10:00', 'RMontBlack', sz, INK) + T(WX, 236, 'AM', 'RMontXB', 32, GREY)
                + f'<rect x="{WX-48}" y="40" width="12" height="30" rx="6" fill="{GREY}" stroke="{INK}" stroke-width="3"/>'
                f'<rect x="{WX+36}" y="40" width="12" height="30" rx="6" fill="{GREY}" stroke="{INK}" stroke-width="3"/></g>')
    if i == 2: return clock_widget(t, lt, 9 * 60 + 48, 9 * 60 + 58, '', WHITE, 3.3)
    if i == 3: return clock_widget(t, lt, 10 * 60 + 4, 10 * 60 + 9, 'LATE', RED, 3.3)
    if i == 4:   # auto-send badge with pulse rings
        g = []
        for k in range(2):
            ph = (t * 0.8 + k * 0.5) % 1
            g.append(f'<circle cx="{WX}" cy="{WY-8}" r="{62 + ph*30:.1f}" fill="none" stroke="{BLUE}" stroke-width="5" opacity="{0.7*(1-ph):.2f}"/>')
        g.append(f'<circle cx="{WX}" cy="{WY-8}" r="62" fill="{BLUE}" stroke="{INK}" stroke-width="5"/>')
        g.append(f'<g transform="translate({WX},{WY-8}) scale(1.9)"><path d="M4,-22 L-12,4 L0,4 L-4,22 L12,-4 L0,-4 Z" fill="{YEL}" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/></g>')
        g.append(pill(WX, 236, 'AUTO-SENT', WHITE, INK, 32, 216))
        return ''.join(g)
    if i == 5: return clock_widget(t, lt, 9 * 60 + 47, 9 * 60 + 50, 'EARLY', GREEN, 2.0)
    # waving checkered flag
    g = [f'<rect x="{WX-70}" y="40" width="10" height="170" rx="4" fill="{INK}"/>']
    for r in range(4):
        for c_ in range(6):
            x = WX - 60 + c_ * 24; y = 46 + r * 24
            wv = 8 * math.sin(t * 6 - c_ * 0.9)
            wv2 = 8 * math.sin(t * 6 - (c_ + 1) * 0.9)
            col = INK if (r + c_) % 2 == 0 else WHITE
            g.append(f'<path d="M{x},{y+wv:.1f} L{x+24},{y+wv2:.1f} L{x+24},{y+24+wv2:.1f} L{x},{y+24+wv:.1f} Z" fill="{col}"/>')
    g.append(pill(WX, 236, 'ARRIVED', GREEN, WHITE, 32, 216))
    return ''.join(g)

# ---------------- map panel ----------------
def map_panel(i, t, content):
    x0, y0, x1, y1 = PANEL
    w, h = x1 - x0, y1 - y0
    g = [f'<rect x="{x0+10}" y="{y0+12}" width="{w}" height="{h}" rx="22" fill="#000" opacity="0.18"/>',
         f'<clipPath id="pc{i}"><rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="22"/></clipPath>',
         f'<g clip-path="url(#pc{i})"><rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="{PAPER}"/>']
    # fold-out panels (alternate shading) and creases
    for k in range(3):
        if k % 2: g.append(f'<rect x="{x0 + k*w/3:.1f}" y="{y0}" width="{w/3:.1f}" height="{h}" fill="{PAPERD}" opacity="0.45"/>')
    # faint minor street grid
    for gx in range(x0 + 70, x1, 150):
        g.append(f'<path d="M{gx},{y0} V{y1}" stroke="#E2D5B5" stroke-width="10"/>')
    for gy in range(y0 + 60, y1, 150):
        g.append(f'<path d="M{x0},{gy} H{x1}" stroke="#E2D5B5" stroke-width="10"/>')
    for k in (1, 2):
        g.append(f'<path d="M{x0 + k*w/3:.1f},{y0} V{y1}" stroke="#C9B994" stroke-width="3" opacity="0.7"/>')
    g.append(f'<path d="M{x0},{(y0+y1)/2:.1f} H{x1}" stroke="#C9B994" stroke-width="3" opacity="0.5"/>')
    g.append(content)
    g.append('</g>')
    g.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="22" fill="none" stroke="{INK}" stroke-width="6"/>')
    return ''.join(g)

def street(pts, w=58):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return (f'<path d="{d}" stroke="#CDBF9C" stroke-width="{w+10}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{WHITE}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')

def park(x, y, rx, ry, rot=0):
    return (f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" transform="rotate({rot},{x},{y})" fill="{PARK}" stroke="{PARKD}" stroke-width="4"/>'
            + ''.join(f'<circle cx="{x + dx}" cy="{y + dy}" r="13" fill="{PARKD}"/>' for dx, dy in ((-rx*0.4, -ry*0.2), (rx*0.2, ry*0.25), (rx*0.45, -ry*0.3))))

# ---------------- caption: a yellow road sign ----------------
CAP_SIZE = 48
def caption(lines, lt):
    size = CAP_SIZE; lh = 62
    for ln in lines:
        wl = sum(tw(s, 'RMontXB', size) for s, _ in ln)
        assert wl <= 850, (ln, wl)
    bh = 72 + lh * len(lines)
    o = ease((lt - 0.12) / 0.45)
    bx, bw = 60, 960
    y0 = 1326 + 30 * (1 - o)
    txt = []
    for k, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BLUED if hl else INK}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 68 + k*lh:.1f}" font-family="RMontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    return (f'<g opacity="{o:.2f}"><rect x="{bx+8}" y="{y0+10:.1f}" width="{bw}" height="{bh}" rx="22" fill="#000" opacity="0.18"/>'
            f'<rect x="{bx}" y="{y0:.1f}" width="{bw}" height="{bh}" rx="22" fill="{YEL}" stroke="{INK}" stroke-width="6"/>'
            f'<rect x="{bx+12}" y="{y0+12:.1f}" width="{bw-24}" height="{bh-24}" rx="14" fill="none" stroke="{INK}" stroke-width="3"/>'
            + ''.join(txt) + '</g>')

def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

CAPTIONS = [
    ['The booking is step one.', '*Getting there is step two.*'],
    ['Their confirmation text says:', '*"See you Thursday."* That’s it.'],
    ['No address. No map link.', '*So they drive in circles.*'],
    ['Where to park? Which door?', '*And what do they bring?*'],
    ['The fix: a confirmation that', '*does the navigating for them.*'],
    ['They show up early, relaxed', '*and ready to go.*'],
]

# ---------------- scenes ----------------
R1 = Route(catmull([(262, 1205), (420, 1190), (470, 1080), (360, 960), (430, 850), (600, 840), (700, 940), (800, 900), (840, 830)], 30))
def scene1(lt, t):
    c = [park(880, 1150, 130, 70, -8), park(170, 860, 100, 60, 12),
         f'<path d="M40,1010 C240,1050 300,960 520,1000 S900,1110 1040,1040" stroke="{WATER}" stroke-width="44" fill="none"/>',
         street([(40, 1205), (600, 1205)]), street([(600, 700), (600, 1300)]), street([(40, 760), (1040, 760)])]
    c.append(f'<path d="{R1.d()}" stroke="{BLUE}" stroke-width="10" fill="none" stroke-dasharray="20 14" stroke-linecap="round"/>')
    regline(R1.p, 5, 'route')
    c.append(house(160, 1175, 1.0))
    reg(120, 1135, 200, 1215, 'house')
    c.append(pin(905, 812, RED, 1.15, '?'))
    reg(865, 700, 945, 815, 'dest pin')
    f = 0.85 * inout(lt / 2.8)
    x, y, a = R1.at(f)
    c.append(car_top(x, y, a))
    # title card
    o = ease(lt / 0.5)
    s1 = fit_size('They booked.', 'RAlfa', 112, 840, 60)
    s2 = fit_size('Can they find you?', 'RAlfa', 84, 840, 50)
    reg(80, 362, 1000, 650, 'title')
    c.append(f'<g opacity="{o:.2f}" transform="translate(0,{18*(1-o):.1f})">'
             f'<rect x="88" y="372" width="920" height="278" rx="26" fill="#000" opacity="0.15"/>'
             f'<rect x="80" y="362" width="920" height="278" rx="26" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>'
             + T(540, 488, 'They booked.', 'RAlfa', s1, INK) + T(540, 592, 'Can they find you?', 'RAlfa', s2, BLUE) + '</g>')
    return map_panel(0, t, ''.join(c))

def phone(x0, y0, w, h):
    return (f'<rect x="{x0+10}" y="{y0+12}" width="{w}" height="{h}" rx="56" fill="#000" opacity="0.2"/>'
            f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="56" fill="{INK}"/>'
            f'<rect x="{x0+18}" y="{y0+18}" width="{w-36}" height="{h-36}" rx="40" fill="{WHITE}"/>'
            f'<rect x="{x0+w/2-60:.1f}" y="{y0+26}" width="120" height="22" rx="11" fill="{INK}"/>')

def contact_bar(x0, y, w, name_size=36):
    return (f'<circle cx="{x0+52}" cy="{y}" r="32" fill="{GREEN}"/>' + T(x0 + 52, y + 13, 'J', 'RMontBlack', 36, WHITE)
            + T(x0 + 100, y + 13, 'Juniper PT', 'RMontXB', name_size, INK, 'start')
            + f'<path d="M{x0+20},{y+50} H{x0+w-20}" stroke="{LGREY}" stroke-width="3"/>')

def scene2(lt, t):
    c = [park(830, 1000, 120, 55, 6), street([(40, 1205), (1040, 1205)])]
    # phone with the vague text
    px, py, pw, ph = 80, 372, 480, 690
    c.append(phone(px, py, pw, ph))
    c.append(contact_bar(px + 18, py + 100, pw - 36))
    reg(px, py, px + pw, py + ph, 'phone')
    o = pop(lt, 0.35, 0.4)
    bx, by, bw = px + 44, py + 196, pw - 88
    s = fit_size("See you Thursday.", 'RMontBold', 38, bw - 44)
    fit('Mon 4:12 PM', 'RMontSemi', 30, bw)
    c.append(T(px + pw / 2, by - 12, 'Mon 4:12 PM', 'RMontSemi', 30, GREY))
    c.append(f'<g opacity="{o:.2f}" transform="translate(0,{14*(1-o):.1f})"><rect x="{bx}" y="{by+8}" width="{bw}" height="150" rx="28" fill="#EEF1F6" stroke="{LGREY}" stroke-width="3"/>'
             + T(bx + 22, by + 68, "You’re booked!", 'RMontXB', s, INK, 'start') + T(bx + 22, by + 124, 'See you Thursday.', 'RMontBold', s, INK, 'start') + '</g>')
    o2 = pop(lt, 1.0, 0.5)
    fit("(that’s the whole text)", 'RHand', 44, pw - 80)
    c.append(f'<g opacity="{o2:.2f}">' + T(px + pw / 2, by + 260, "(that’s the whole text)", 'RHand', 44, GREY) + '</g>')
    # empty space where details should be
    for k in range(2):
        c.append(f'<rect x="{bx}" y="{by+316+k*64}" width="{bw - k*70}" height="40" rx="12" fill="none" stroke="{LGREY}" stroke-width="4" stroke-dasharray="14 10"/>')
    # missing details pop in on the right
    for k, word in enumerate(['Address?', 'Parking?', 'Which door?']):
        o3 = pop(lt, 0.9 + 0.45 * k, 0.4)
        cy = 470 + k * 165
        w = tw(word, 'RMontXB', 40) + 120
        x0 = 600 + (420 - w) / 2
        fit(word, 'RMontXB', 40, 420 - 120)
        reg(x0, cy - 50, x0 + w, cy + 50, word)
        c.append(f'<g opacity="{o3:.2f}" transform="translate({x0 + w/2:.1f},{cy}) scale({0.8+0.2*back(o3):.3f}) translate({-(x0 + w/2):.1f},{-cy})">'
                 f'<rect x="{x0:.1f}" y="{cy-50}" width="{w:.1f}" height="100" rx="24" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
                 + icon('q', x0 + 52, cy, 30, RED) + T(x0 + 96, cy + 14, word, 'RMontXB', 40, INK, 'start') + '</g>')
    # home, car idling in the driveway, route that fades into a question mark
    c.append(house(150, 1130, 1.0))
    reg(110, 1090, 190, 1170, 'house')
    rt = [(380, 1205), (700, 1205)]
    c.append(f'<path d="M380,1205 H700" stroke="{BLUE}" stroke-width="10" stroke-dasharray="20 14" stroke-linecap="round" opacity="0.8"/>')
    c.append(pin(800, 1228, RED, 1.0, '?'))
    reg(764, 1130, 836, 1230, 'q pin')
    jig = 2 * math.sin(t * 30)
    c.append(car_top(290 + jig, 1205, 0))
    return map_panel(1, t, ''.join(c))

def rrect_pts(x0, y0, x1, y1, r, n=10):
    pts = []
    corners = [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]
    for cx, cy, a0 in corners:
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append(pts[0])
    return pts
LOOP = Route(rrect_pts(240, 575, 840, 975, 70))
def scene3(lt, t):
    c = [park(130, 430, 60, 45, 0), park(965, 1250, 60, 38, 0),
         f'<path d="M40,1170 C300,1150 500,1230 700,1190 S960,1150 1040,1170" stroke="{WATER}" stroke-width="30" fill="none" opacity="0.8"/>']
    c.append(street([(40, 575), (1040, 575)]))
    c.append(street([(40, 975), (1040, 975)]))
    c.append(street([(240, 330), (240, 1300)]))
    c.append(street([(840, 330), (840, 1300)]))
    # buildings inside the block, each with a question mark that pops
    for k, bx in enumerate((310, 470, 630)):
        c.append(f'<rect x="{bx}" y="640" width="140" height="270" rx="12" fill="#D8CFE9" stroke="{INK}" stroke-width="4"/>')
        for wy in (670, 730):
            c.append(f'<rect x="{bx+24}" y="{wy}" width="36" height="30" rx="4" fill="{WHITE}" opacity="0.8"/><rect x="{bx+80}" y="{wy}" width="36" height="30" rx="4" fill="{WHITE}" opacity="0.8"/>')
        o = pop(lt, 0.6 + 0.6 * k, 0.35)
        c.append(f'<g opacity="{o:.2f}" transform="translate({bx+70},845) scale({0.6+0.4*back(o):.3f}) translate({-(bx+70)},-845)">' + icon('q', bx + 70, 845, 40, RED) + '</g>')
    # dashed trail of where they have been driving
    f = (lt / 3.4) * 1.25
    c.append(f'<path d="{LOOP.d()} Z" stroke="{RED}" stroke-width="8" fill="none" stroke-dasharray="16 14" opacity="{0.35 + 0.4*clamp(f):.2f}"/>')
    regline(LOOP.p, 4, 'loop')
    x, y, a = LOOP.at(f % 1.0)
    c.append(car_top(x, y, a))
    c.append(tag(540, 466, 'OAK ST', 36, name='oak st'))
    c.append(tag(540, 1082, 'OAK AVE', 36, name='oak ave'))
    return map_panel(2, t, ''.join(c))

LOT_X = [80, 312, 544, 776]
def scene4(lt, t):
    c = []
    # building from above
    c.append(f'<rect x="100" y="372" width="880" height="250" rx="16" fill="{BRICK}" stroke="{INK}" stroke-width="5"/>')
    c.append(tag(540, 422, 'JUNIPER PT', 38, fill=GREEN, txt=WHITE, name='bldg sign'))
    for dx, lab in ((290, 'A'), (790, 'B')):
        c.append(f'<rect x="{dx-38}" y="520" width="76" height="86" rx="8" fill="#9A6B3C" stroke="{INK}" stroke-width="4"/>' + T(dx, 576, lab, 'RMontBlack', 40, WHITE))
    o = pop(lt, 0.5, 0.4)
    sz = fit_size('Which door?', 'RMontXB', 38, 300)
    c.append(f'<g opacity="{o:.2f}"><rect x="380" y="506" width="320" height="86" rx="24" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
             + T(540, 563, 'Which door?', 'RMontXB', sz, INK) + '</g>')
    c.append(f'<rect x="40" y="636" width="1000" height="50" fill="{LGREY}"/>')
    # parking lot
    c.append(f'<rect x="60" y="700" width="960" height="580" rx="14" fill="#5E6474" stroke="{INK}" stroke-width="4"/>')
    rows = [(712, 'up', [('car', BLUE), ('sign', ['RESERVED']), ('car', TEAL), ('sign', ['STAFF', 'ONLY'])]),
            (1092, 'down', [('sign', ['TOW ZONE']), ('car', ORANGE), ('sign', ['PERMIT', 'ONLY']), ('car', PURPLE)])]
    for ry, nose, spots in rows:
        for k, (kind, val) in enumerate(spots):
            sx = LOT_X[k]
            c.append(f'<path d="M{sx},{ry} V{ry+176} M{sx+224},{ry} V{ry+176}" stroke="{WHITE}" stroke-width="5"/>')
            cx, cy = sx + 112, ry + 88
            if kind == 'car':
                c.append(car_top(cx, cy, -90 if nose == 'up' else 90, val, 1.25, name='parked').replace('', ''))
                reg(cx - 30, cy - 52, cx + 30, cy + 52, 'parked car')
            else:
                lines = val; h = 40 * len(lines) + 34
                fs = 34
                for ln in lines: fs = min(fs, fit_size(ln, 'RMontXB', 34, 180))
                c.append(f'<rect x="{cx-102}" y="{cy-h/2:.1f}" width="204" height="{h}" rx="12" fill="{WHITE}" stroke="{RED}" stroke-width="6"/>')
                reg(cx - 102, cy - h / 2, cx + 102, cy + h / 2, ' '.join(lines))
                for j, ln in enumerate(lines):
                    c.append(T(cx, cy - h / 2 + 46 + j * 40, ln, 'RMontXB', fs, RED))
    # aisle arrows
    # their car crawls the aisle looking for a spot
    x, d = pingpong(lt, 170, 910, 260, 0)
    c.append(car_top(x, 990, 0 if d > 0 else 180))
    return map_panel(3, t, ''.join(c))

FIX_ROWS = [('P', 'Free parking out back', GREEN), ('door', 'Side door, Suite B', ORANGE),
            ('list', 'Bring ID + insurance card', PURPLE), ('chat', 'Questions? Reply here.', TEAL)]
def scene5(lt, t):
    c = [park(105, 520, 50, 120, 0), park(975, 1100, 50, 120, 0)]
    c.append(street([(105, 700), (105, 1290)], 40))
    c.append(street([(975, 340), (975, 900)], 40))
    px, py, pw, ph = 170, 352, 740, 932
    c.append(phone(px, py, pw, ph))
    c.append(contact_bar(px + 18, py + 96, pw - 36, 38))
    c.append(f'<rect x="{px+pw-232}" y="{py+70}" width="190" height="52" rx="26" fill="{YEL}" stroke="{INK}" stroke-width="4"/>'
             + T(px + pw - 137, py + 107, 'EXAMPLE', 'RFredBold', 32, INK))
    fit('EXAMPLE', 'RFredBold', 32, 160)
    bx, by, bw, bh = px + 40, py + 176, pw - 80, 706
    o = pop(lt, 0.2, 0.4)
    c.append(f'<g opacity="{o:.2f}"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="30" fill="#EEF1F6" stroke="{LGREY}" stroke-width="3"/>')
    s0 = fit_size("You’re booked!", 'RMontBlack', 52, bw - 60)
    c.append(T(bx + 30, by + 74, "You’re booked!", 'RMontBlack', s0, INK, 'start'))
    c.append(T(bx + 30, by + 128, 'Thu, 10:00 AM', 'RMontBold', 40, BLUED, 'start') + '</g>')
    # directions button with a mini map
    o = pop(lt, 0.7, 0.4)
    yb = by + 160
    pulse = 1 + 0.025 * math.sin(t * 6) * clamp(lt - 1.2)
    bcx, bcy = bx + bw / 2, yb + 56
    sz = fit_size('Tap for directions', 'RMontXB', 38, bw - 170)
    c.append(f'<g opacity="{o:.2f}" transform="translate({bcx:.1f},{bcy}) scale({pulse:.3f}) translate({-bcx:.1f},{-bcy})">'
             f'<rect x="{bx+24}" y="{yb}" width="{bw-48}" height="112" rx="22" fill="{BLUE}" stroke="{INK}" stroke-width="4"/>'
             f'<rect x="{bx+40}" y="{yb+14}" width="84" height="84" rx="14" fill="{PAPER}"/>'
             f'<path d="M{bx+48},{yb+82} Q{bx+70},{yb+40} {bx+100},{yb+60}" stroke="{BLUE}" stroke-width="6" fill="none" stroke-dasharray="8 6"/>'
             + pin(bx + 104, yb + 62, RED, 0.42)
             + T(bx + 142, yb + 70, 'Tap for directions', 'RMontXB', sz, WHITE, 'start')
             + f'<path d="M{bx+bw-64},{yb+40} L{bx+bw-46},{yb+56} L{bx+bw-64},{yb+72}" stroke="#FFFFFF" stroke-width="7" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>')
    ry = yb + 158
    for k, (ic, text, col) in enumerate(FIX_ROWS):
        o = pop(lt, 1.2 + 0.5 * k, 0.4)
        y = ry + k * 104
        sz = fit_size(text, 'RMontBold', 38, bw - 140, 32)
        c.append(f'<g opacity="{o:.2f}" transform="translate({18*(1-o):.1f},0)">' + icon(ic, bx + 62, y, 32, col)
                 + T(bx + 112, y + 13, text, 'RMontBold', sz, INK, 'start') + '</g>')
        if k < 3:
            c.append(f'<path d="M{bx+112},{y+52} H{bx+bw-30}" stroke="{LGREY}" stroke-width="3" opacity="{o:.2f}"/>')
    # small cars on the side streets keep the map moving
    y1, d1 = pingpong(lt, 760, 1230, 150, 0)
    c.append(car_top(105, y1, 90 if d1 > 0 else -90, BLUE, 0.8, 'mapcar-side'))
    y2, d2 = pingpong(lt, 400, 840, 140, 300)
    c.append(car_top(975, y2, 90 if d2 > 0 else -90, TEAL, 0.8, 'mapcar-side2'))
    reg(px, py, px + pw, py + ph, 'phone')
    return map_panel(4, t, ''.join(c))

CUSTOMER = dict(skin='#F1C7A3', hair='#7A4325', hairstyle='long', outfit='cardigan', top='#FFFFFF', cardigan='#E9A23B', jeans='#3B5B92', shoes='#FFFFFF', earrings=True, bag='#2A73D9')
STAFF = dict(skin='#8D5A3B', hair='#1E1410', hairstyle='short', outfit='polo', tee=GREEN, logo=WHITE, trousers='#3A4256', shoes='#2B2B2B')
R6 = Route(catmull([(250, 600), (520, 600), (760, 600), (850, 630), (880, 690), (885, 705)], 24))
def scene6(lt, t):
    c = [park(470, 450, 120, 50, 0), street([(40, 600), (1040, 600)])]
    c.append(house(140, 520, 1.0))
    reg(100, 480, 180, 560, 'house')
    c.append(tag(140, 410, 'HOME', 34, name='home tag'))
    c.append(pin(890, 548, GREEN, 1.0, 'check'))
    reg(856, 452, 924, 552, 'shop pin')
    c.append(tag(820, 410, 'JUNIPER PT', 34, name='shop tag'))
    # parking spot (open on the road side)
    c.append(f'<rect x="812" y="652" width="156" height="110" fill="#E6EEF8"/>'
             f'<path d="M812,652 V762 H968 V652" stroke="{BLUE}" stroke-width="6" fill="none"/>')
    c.append(f'<rect x="991" y="700" width="6" height="56" fill="{GREY}"/><rect x="976" y="660" width="36" height="40" rx="6" fill="{BLUE}" stroke="{INK}" stroke-width="3"/>' + T(994, 690, 'P', 'RMontBlack', 30, WHITE))
    reg(976, 660, 1012, 756, 'P sign')
    f = inout(lt / 2.0)
    c.append(f'<path d="{R6.d(R6.upto(1.0))}" stroke="{BLUE}" stroke-width="10" fill="none" stroke-linecap="round" opacity="0.35"/>')
    c.append(f'<path d="{R6.d(R6.upto(f))}" stroke="{BLUE}" stroke-width="10" fill="none" stroke-linecap="round"/>')
    x, y, a = R6.at(f)
    c.append(car_top(x, y, a))
    # storefront vignette (side view)
    vx0, vy0, vx1, vy1 = 60, 790, 1020, 1282
    v = [f'<clipPath id="vig"><rect x="{vx0}" y="{vy0}" width="{vx1-vx0}" height="{vy1-vy0}" rx="20"/></clipPath>',
         f'<g clip-path="url(#vig)"><rect x="{vx0}" y="{vy0}" width="{vx1-vx0}" height="{vy1-vy0}" fill="{BRICK}"/>']
    for by in range(vy0 + 30, vy1, 46):
        v.append(f'<path d="M{vx0},{by} H{vx1}" stroke="{BRICKD}" stroke-width="3" opacity="0.6"/>')
    v.append(f'<rect x="{vx0}" y="1248" width="{vx1-vx0}" height="40" fill="{LGREY}"/>')
    # sign, window, door
    v.append(f'<rect x="300" y="812" width="420" height="78" rx="14" fill="{GREEN}" stroke="{INK}" stroke-width="5"/>' + T(510, 866, 'JUNIPER PT', 'RMontBlack', 46, WHITE))
    fit('JUNIPER PT', 'RMontBlack', 46, 380)
    v.append(f'<rect x="96" y="930" width="180" height="200" rx="10" fill="#CDEBFF" stroke="{INK}" stroke-width="5"/><path d="M186,930 V1130 M96,1030 H276" stroke="{INK}" stroke-width="4"/>')
    v.append(f'<rect x="600" y="908" width="170" height="340" rx="8" fill="#9A6B3C" stroke="{INK}" stroke-width="5"/>'
             f'<rect x="612" y="930" width="146" height="54" rx="8" fill="{WHITE}"/>' + T(685, 968, 'SUITE B', 'RMontXB', 30, INK)
             + f'<circle cx="748" cy="1090" r="9" fill="{YEL}" stroke="{INK}" stroke-width="3"/>')
    fit('SUITE B', 'RMontXB', 30, 136)
    o = pop(lt, 0.9, 0.5)
    v.append(f'<g opacity="{o:.2f}" transform="translate({-30*(1-o):.1f},0)">' + figure(430, 1252, 0.64, CUSTOMER, 'carry', t, 'happy', flip=False) + '</g>')
    o2 = pop(lt, 1.3, 0.4)
    v.append(f'<g opacity="{o2:.2f}">' + figure(885, 1252, 0.64, STAFF, 'wave', t, 'happy', flip=False) + '</g>')
    o3 = pop(lt, 1.8, 0.4)
    sz = fit_size('Welcome!', 'RMontXB', 36, 172)
    v.append(f'<g opacity="{o3:.2f}"><rect x="796" y="812" width="200" height="64" rx="20" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>'
             f'<path d="M846,874 L838,900 L866,874" fill="{WHITE}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/><rect x="842" y="868" width="26" height="8" fill="{WHITE}"/>'
             + T(896, 857, 'Welcome!', 'RMontXB', sz, INK) + '</g>')
    v.append('</g>')
    v.append(f'<rect x="{vx0}" y="{vy0}" width="{vx1-vx0}" height="{vy1-vy0}" rx="20" fill="none" stroke="{INK}" stroke-width="5"/>')
    c.append(''.join(v))
    return map_panel(5, t, ''.join(c))

LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
RCTA = Route([(250, 1340), (850, 1340)])
def scene7(lt, t):
    x0, y0, x1, y1 = 40, 330, 1040, 1540
    g = [f'<rect x="{x0+10}" y="{y0+12}" width="{x1-x0}" height="{y1-y0}" rx="26" fill="#000" opacity="0.18"/>',
         f'<clipPath id="ctac"><rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="26"/></clipPath>',
         f'<g clip-path="url(#ctac)"><rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="{BLUE}"/>']
    for gx in range(x0 + 90, x1, 170):
        g.append(f'<path d="M{gx},{y0} V{y1}" stroke="#FFFFFF" stroke-width="12" opacity="0.07"/>')
    for gy in range(y0 + 80, y1, 170):
        g.append(f'<path d="M{x0},{gy} H{x1}" stroke="#FFFFFF" stroke-width="12" opacity="0.07"/>')
    g.append('</g>')
    g.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="26" fill="none" stroke="{INK}" stroke-width="6"/>')
    o = ease(lt / 0.5)
    lw = 680; lh = lw * 287 / 900
    g.append(f'<g opacity="{o:.2f}"><image x="{540-lw/2:.1f}" y="392" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    s = fit_size('Let’s get them there', 'RMontBlack', 76, 880, 50)
    o2 = ease((lt - 0.25) / 0.5)
    g.append(f'<g opacity="{o2:.2f}">' + T(540, 718, 'Let’s get them there', 'RMontBlack', s, WHITE) + T(540, 850, 'on time.', 'RMontBlack', s, YEL) + '</g>')
    o3 = ease((lt - 0.55) / 0.45); k = 0.85 + 0.15 * back(o3)
    bp = 1 + 0.02 * math.sin(t * 5) * clamp(lt - 1.2)
    bs = fit_size('Send me a DM', 'RMontBlack', 58, 470)
    g.append(f'<g opacity="{o3:.2f}" transform="translate(540,990) scale({k*bp:.3f}) translate(-540,-990)">'
             f'<rect x="210" y="930" width="660" height="120" rx="60" fill="#000" opacity="0.2" transform="translate(6,8)"/>'
             f'<rect x="210" y="930" width="660" height="120" rx="60" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
             + icon('chat', 296, 990, 38, INK) + T(580, 1010, 'Send me a DM', 'RMontBlack', bs, INK) + '</g>')
    o4 = ease((lt - 0.8) / 0.4)
    g.append(f'<g opacity="{o4:.2f}">' + T(540, 1150, 'thirdhandai.com', 'RMontBold', 46, WHITE) + '</g>')
    reg(150, 1104, 930, 1166, 'url')
    # route along the bottom of the panel, car drives up to the finish flag
    g.append(house(150, 1335, 1.1, YEL))
    reg(104, 1290, 196, 1382, 'cta house')
    g.append(f'<path d="M210,1340 H940" stroke="#FFFFFF" stroke-width="10" stroke-dasharray="22 16" stroke-linecap="round" opacity="0.8"/>')
    for r in range(3):
        for c_ in range(3):
            col = INK if (r + c_) % 2 == 0 else WHITE
            wv = 4 * math.sin(t * 6 - c_)
            g.append(f'<rect x="{948+c_*20}" y="{1280+r*20+wv:.1f}" width="20" height="20" fill="{col}"/>')
    g.append(f'<rect x="940" y="1270" width="8" height="110" rx="3" fill="{INK}"/>')
    reg(936, 1270, 1012, 1380, 'flag')
    f = inout(clamp((lt - 0.4) / 2.2))
    x, y, a = RCTA.at(f)
    g.append(car_top(x, y, a, RED, 1.0, 'ctacar'))
    return ''.join(g)

SCENEFN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]
def scene_index(t):
    for i, (s, e) in enumerate(SCENES):
        if t < e: return i
    return len(SCENES) - 1

def draw_scene(i, lt, t):
    g = [hw_sign(i, lt), widget(i, t, lt), roadside(i, t), SCENEFN[i](lt, t)]
    if i < 6: g.append(caption([cap(s) for s in CAPTIONS[i]], lt))
    return ''.join(g)

def frame_svg(t):
    i = scene_index(t); s = SCENES[i][0]
    a = clamp((t - s) / FADE) if i > 0 else 1.0
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', sky()]
    parts.append(road(t))
    if i > 0 and a < 1:
        parts.append(draw_scene(i - 1, t - SCENES[i - 1][0], t))
    parts.append(f'<g opacity="{a:.3f}">{draw_scene(i, t - s, t)}</g>')
    parts.append(progress(t))
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    out = os.path.join(FRAMEDIR, f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return n

FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        CHK['on'] = True
        for i, (s, e) in enumerate(SCENES):
            n = 0; lt = 0.0
            while lt < e - s:
                CHK['boxes'].clear(); CHK['movers'].clear(); CHK['lines'].clear()
                draw_scene(i, lt, s + lt)
                run_checks(f'scene{i+1} t={lt:.2f}')
                lt += 1 / FPS; n += 1
            print('scene', i + 1, 'ok', n)
        sys.exit()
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
