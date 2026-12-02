#!/usr/bin/env python3
"""Third Hand AI reel: "Where does your link in bio go?" (late-night talk show).
Example business on the guest couch: Bluebird Hair Studio. Their bio link goes to a dead page, an old homepage or an ended promo,
so followers back out. Fix: one simple page with booking, calling and this month's offer, kept up to date.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (see fonts.py).
`python3 build.py check` builds every frame and asserts text fits its shape and moving bits stay clear of other objects."""
import math, base64, os, sys, subprocess, random
from multiprocessing import Pool
from PIL import ImageFont
from people import figure, _shade

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()

INK = '#14172B'; WHITE = '#FFFFFF'; BLUE = '#2A73D9'; BLUED = '#1D56A8'; GREEN = '#1A845C'; GREEND = '#126645'
RED = '#E5484D'; GOLD = '#FFC93C'; GOLDD = '#E0A812'; PINK = '#FF4FA3'; CYAN = '#4FE3FF'; NAVY = '#232A5C'
PURPLE = '#6B3FA0'; GREY = '#8A8F9C'; LGREY = '#E3E5EC'; PAPER = '#F6F4EF'; TEAL = '#2BB3A3'; ORANGE = '#F28C28'

SCENES = [(0.0, 3.2), (3.2, 6.8), (6.8, 10.2), (10.2, 13.8), (13.8, 17.8), (17.8, 21.2), (21.2, 24.6)]
DUR = SCENES[-1][1]
FADE = 0.35
BPM = 112
DISP = (98, 334, 982, 862)        # inner screen
FLOOR_Y = 1232                    # couch / desk floor line
GX, HX, PS = 290, 830, 0.62       # guest x, host x, people scale
RISER = 1808                      # band feet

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
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def fit(text, font, size, maxw):
    w = tw(text, font, size)
    assert w <= maxw, (text, w, maxw)
    return w

def fit_size(text, font, size, maxw, lo=26):
    while size > lo and tw(text, font, size) > maxw: size -= 1
    fit(text, font, size, maxw)
    return size

CHK = {'on': False, 'boxes': [], 'movers': []}
def reg(x0, y0, x1, y1, name):
    if CHK['on']: CHK['boxes'].append((x0, y0, x1, y1, name))
def mov(x, y, r, name, within=None):
    if CHK['on']: CHK['movers'].append((x, y, r, name, within))
def circ_rect_gap(x, y, r, b):
    dx = max(b[0] - x, 0, x - b[2]); dy = max(b[1] - y, 0, y - b[3])
    return math.hypot(dx, dy) - r
def run_checks(label):
    for (x, y, r, mn, within) in CHK['movers']:
        if within:
            assert within[0] + 4 <= x - r and x + r <= within[2] - 4 and within[1] + 4 <= y - r and y + r <= within[3] - 4, (label, mn, 'leaves', within)
        for b in CHK['boxes']:
            if b[4].startswith(mn.split(':')[0] + '-own'): continue
            g = circ_rect_gap(x, y, r, b)
            assert g >= 4, (label, mn, 'touches', b[4], round(g, 1))

# ---------------- icons (drawn in a 64-unit box, white strokes) ----------------
def glyph(kind, c=WHITE, sw=6):
    if kind == 'link':
        return (f'<g transform="rotate(-45)"><rect x="-25" y="-10" width="30" height="20" rx="10" fill="none" stroke="{c}" stroke-width="{sw}"/>'
                f'<rect x="-5" y="-10" width="30" height="20" rx="10" fill="none" stroke="{c}" stroke-width="{sw}"/></g>')
    if kind == 'broken':
        return (f'<g transform="rotate(-45)"><path d="M-6,-10 H-15 Q-25,-10 -25,0 Q-25,10 -15,10 H-6" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="round"/>'
                f'<path d="M6,-10 H15 Q25,-10 25,0 Q25,10 15,10 H6" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="round"/></g>'
                f'<path d="M-4,-20 L-2,-12 M4,20 L2,12 M-20,-4 L-12,-2 M20,4 L12,2" stroke="{c}" stroke-width="4" stroke-linecap="round"/>')
    if kind == 'bird':
        return (f'<path d="M-20,8 Q-20,-12 0,-12 Q4,-22 16,-18 L26,-14 L16,-9 Q20,12 0,16 Q-12,18 -20,8 Z" fill="{c}"/>'
                f'<path d="M-6,0 Q2,-2 8,6 Q-2,10 -10,6 Z" fill="{BLUED}" opacity="0.45"/><circle cx="12" cy="-13" r="2.6" fill="{BLUED}"/>')
    if kind == 'phone':
        return f'<path d="M-13,-18 Q-20,-17 -18,-8 Q-12,10 8,18 Q17,20 18,12 L16,5 L7,3 L3,8 Q-5,3 -8,-5 L-3,-9 L-5,-18 Z" fill="{c}"/>'
    if kind == 'cal':
        return (f'<rect x="-17" y="-14" width="34" height="32" rx="5" fill="none" stroke="{c}" stroke-width="5"/><path d="M-17,-4 H17" stroke="{c}" stroke-width="5"/>'
                f'<path d="M-8,-20 V-10 M8,-20 V-10" stroke="{c}" stroke-width="5" stroke-linecap="round"/><rect x="-9" y="3" width="7" height="7" rx="1.5" fill="{c}"/>')
    if kind == 'pin':
        return f'<path d="M0,20 C-15,3 -15,-5 -15,-7 A15,15 0 1 1 15,-7 C15,-5 15,3 0,20 Z" fill="{c}"/><circle cx="0" cy="-7" r="5.5" fill="{INK}" opacity="0.35"/>'
    if kind == 'tag':
        return (f'<path d="M-18,-18 H2 L20,0 L2,18 L-18,-2 Z" fill="none" stroke="{c}" stroke-width="5" stroke-linejoin="round"/><circle cx="-8" cy="-8" r="4" fill="{c}"/>')
    if kind == 'check':
        return f'<path d="M-13,0 L-4,10 L14,-10" stroke="{c}" stroke-width="{sw+1}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    if kind == 'x':
        return f'<path d="M-11,-11 L11,11 M11,-11 L-11,11" stroke="{c}" stroke-width="{sw+1}" stroke-linecap="round"/>'
    if kind == 'back':
        return f'<path d="M4,-13 L-9,0 L4,13 M-9,0 H16" stroke="{c}" stroke-width="{sw}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    if kind == 'chat':
        return f'<path d="M-16,-12 Q-16,-18 -10,-18 H10 Q16,-18 16,-12 V4 Q16,10 10,10 H-2 L-10,18 L-9,10 H-10 Q-16,10 -16,4 Z" fill="{c}"/>'
    if kind == 'refresh':
        return (f'<path d="M15,-6 A16,16 0 1 0 14,8" stroke="{c}" stroke-width="{sw}" fill="none" stroke-linecap="round"/>'
                f'<path d="M20,-17 L16,-4 L4,-9" stroke="{c}" stroke-width="{sw}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    return ''

def icon(kind, x, y, r, bg, c=WHITE, rot=0):
    k = r / 32
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{bg}"/>'
            f'<g transform="translate({x:.1f},{y:.1f}) scale({k:.3f}) rotate({rot:.1f})">{glyph(kind, c)}</g>')

def pill(cx, cy, text, fill, txt, size=30, font='TMontBlack', padx=24, h=None, stroke=None, name=None):
    w = tw(text, font, size) + 2 * padx; h = h or size + 24
    reg(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, name or text)
    st = f' stroke="{stroke}" stroke-width="4"' if stroke else ''
    return (f'<rect x="{cx-w/2:.1f}" y="{cy-h/2:.1f}" width="{w:.1f}" height="{h}" rx="{h/2:.1f}" fill="{fill}"{st}/>'
            + T(cx, cy + size * 0.36, text, font, size, txt))

# ---------------- TOP BAND: truss, moving lamps, neon sign, ON AIR, APPLAUSE ----------------
GLOW = ('<defs><filter id="glow" x="-20%" y="-40%" width="140%" height="180%"><feGaussianBlur stdDeviation="5" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
        '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#151C47"/><stop offset="1" stop-color="#2E3C7E"/></linearGradient>'
        '<linearGradient id="cover" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3B1E6E"/><stop offset="0.55" stop-color="#7A2A8C"/><stop offset="1" stop-color="#C2366E"/></linearGradient>'
        '<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#352653"/><stop offset="1" stop-color="#1E1633"/></linearGradient>'
        '</filter></defs>').replace('</filter></defs>', '</defs>')

APPLAUSE_ON = {0, 5, 6}
CHIPS = ['TONIGHT’S TOPIC', 'MEET OUR GUEST', 'LET’S TAP IT', 'OOF', 'THE FIX', 'BOOKED!', 'GOOD NIGHT!']
CHIPC = [PINK, BLUE, ORANGE, RED, GREEN, TEAL, PINK]

def lamp(x, t, i):
    a = 22 * math.sin(t * 1.3 + 0.4)
    col = [PINK, CYAN, GOLD, CYAN][i]
    fl = 0.75 + 0.25 * math.sin(t * 9 + i * 2)
    return (f'<rect x="{x-4}" y="52" width="8" height="18" fill="#5A5F7A"/>'
            f'<g transform="rotate({a:.1f},{x},70)"><path d="M{x-30},70 V98 M{x+30},70 V98" stroke="#5A5F7A" stroke-width="6"/>'
            f'<rect x="{x-22}" y="74" width="44" height="54" rx="12" fill="#2A2D44" stroke="#6E7390" stroke-width="3"/>'
            f'<circle cx="{x}" cy="114" r="12" fill="{col}" opacity="{fl:.2f}" filter="url(#glow)"/></g>')

def top_band(i, lt, t):
    g = ['<rect x="0" y="0" width="1080" height="300" fill="#0F1130"/>']
    # truss
    g.append('<path d="M0,28 H1080 M0,52 H1080" stroke="#5A5F7A" stroke-width="6"/>')
    g.append('<path d="' + ''.join(f'M{x},28 L{x+24},52 L{x+48},28 ' for x in range(0, 1080, 48)) + '" stroke="#5A5F7A" stroke-width="3" fill="none"/>')
    for k, x in enumerate((70, 170, 910, 1010)):
        g.append(lamp(x, t, k))
    # ON AIR
    on = (t % 1.2) < 0.95
    g.append(f'<rect x="34" y="150" width="176" height="56" rx="12" fill="{RED if on else "#5A2230"}" stroke="#2A0E14" stroke-width="4"/>')
    fit('ON AIR', 'TMontBlack', 32, 140)
    g.append(T(122, 190, 'ON AIR', 'TMontBlack', 32, WHITE if on else '#C98A94'))
    reg(34, 150, 210, 206, 'onair')
    # APPLAUSE
    lit = i in APPLAUSE_ON and (t % 0.5) < 0.34
    g.append(f'<rect x="870" y="150" width="176" height="56" rx="12" fill="{GOLD if lit else "#3A3550"}" stroke="#1A1630" stroke-width="4"/>')
    fit('APPLAUSE', 'TMontBlack', 25, 148)
    g.append(T(958, 187, 'APPLAUSE', 'TMontBlack', 25, INK if lit else '#6D6888'))
    reg(870, 150, 1046, 206, 'applause')
    # neon sign with chasing bulbs
    g.append('<rect x="250" y="72" width="580" height="156" rx="28" fill="#1B1440" stroke="#3B2E72" stroke-width="5"/>')
    reg(250, 72, 830, 228, 'sign')
    pts = []
    x0, y0, x1, y1 = 270, 90, 810, 210
    per = 2 * (x1 - x0) + 2 * (y1 - y0); n = 40
    for k in range(n):
        d = per * k / n
        if d < x1 - x0: p = (x0 + d, y0)
        elif d < (x1 - x0) + (y1 - y0): p = (x1, y0 + d - (x1 - x0))
        elif d < 2 * (x1 - x0) + (y1 - y0): p = (x1 - (d - (x1 - x0) - (y1 - y0)), y1)
        else: p = (x0, y1 - (d - 2 * (x1 - x0) - (y1 - y0)))
        on_b = (k + int(t * 10)) % 3 == 0
        pts.append(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="5.5" fill="{GOLD if on_b else "#6A5A3A"}"/>')
    g.append(''.join(pts))
    fit('After Hours', 'TPac', 76, 470)
    fl = 1.0 if (t % 4.1) > 0.12 else 0.55
    g.append(f'<g opacity="{fl}" filter="url(#glow)">' + T(540, 170, 'After Hours', 'TPac', 76, '#FF7BBE') + '</g>')
    # segment chip (cross-fades between scenes)
    return ''.join(g)

def chip(i, a=1.0):
    txt = CHIPS[i]
    return f'<g opacity="{a:.3f}">' + pill(540, 262, txt, CHIPC[i], WHITE, 30, 'TMontBlack', 28, 50, name='chip') + '</g>'

# ---------------- STAGE: skyline, screen frame, couch, plant, desk ----------------
random.seed(7)
STARS = []
while len(STARS) < 46:
    x, y = random.uniform(10, 1070), random.uniform(320, 1060)
    if 70 < x < 1010 and y < 892: continue
    if math.hypot(x - 1030, y - 930) < 40: continue
    STARS.append((x, y, random.uniform(1.5, 3.2), random.uniform(0, 6.28)))
BUILDINGS = [(0, 90, 1000), (84, 70, 930), (150, 110, 1010), (255, 80, 960), (330, 120, 1040), (445, 70, 990),
             (510, 90, 925), (595, 110, 1000), (700, 90, 950), (785, 120, 1030), (900, 80, 970), (975, 105, 1015)]
WINDOWS = []
for bx, bw, top in BUILDINGS:
    for wy in range(int(top) + 18, 1170, 30):
        for wx in range(int(bx) + 14, int(bx + bw) - 18, 24):
            if random.random() < 0.55:
                WINDOWS.append((wx, wy, random.random() < 0.18, random.uniform(0, 6.28)))

def backdrop(t):
    g = ['<rect x="0" y="300" width="1080" height="880" fill="url(#sky)"/>']
    for x, y, r, ph in STARS:
        o = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 2.2 + ph))
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#FFFFFF" opacity="{o:.2f}"/>')
    g.append('<circle cx="1030" cy="930" r="26" fill="#FFF3C4"/><circle cx="1040" cy="922" r="22" fill="#2B3A7A" opacity="0.0"/>')
    g.append('<circle cx="1022" cy="924" r="5" fill="#EBDDA6"/><circle cx="1038" cy="940" r="4" fill="#EBDDA6"/>')
    for k, (bx, bw, top) in enumerate(BUILDINGS):
        g.append(f'<rect x="{bx}" y="{top}" width="{bw}" height="{1180-top}" fill="{"#222B5A" if k % 2 else "#1B2350"}"/>')
    for wx, wy, tw_, ph in WINDOWS:
        on = 0.9 if not tw_ else (0.9 if math.sin(t * 1.7 + ph) > 0 else 0.25)
        g.append(f'<rect x="{wx}" y="{wy}" width="10" height="14" rx="2" fill="#FFD98A" opacity="{on*0.55:.2f}"/>')
    # radio tower on the 510 building, blinking light
    g.append('<path d="M555,925 V900 M549,912 H561" stroke="#3A4680" stroke-width="4"/>')
    bl = (t % 1.4) < 0.5
    g.append(f'<circle cx="555" cy="898" r="6" fill="{"#FF5A5A" if bl else "#6A2A3A"}"/>')
    return ''.join(g)

def screen_frame():
    return ('<rect x="86" y="324" width="920" height="566" rx="26" fill="#000" opacity="0.3"/>'
            '<rect x="80" y="316" width="920" height="564" rx="26" fill="#0D0F22" stroke="#4A5080" stroke-width="5"/>')

def floor():
    g = ['<rect x="0" y="1180" width="1080" height="320" fill="url(#floor)"/>']
    for k in range(9):
        x = 60 + k * 120
        g.append(f'<path d="M{x},1180 L{x + (x - 540) * 0.5:.0f},1500" stroke="#FFFFFF" stroke-width="3" opacity="0.06"/>')
    g.append('<rect x="0" y="1494" width="1080" height="8" fill="#C9A24A"/>')
    return ''.join(g)

def couch():
    c = '#C2365A'; cd = _shade(c, 0.82); cl = _shade(c, 1.12)
    g = [f'<ellipse cx="290" cy="1234" rx="250" ry="12" fill="#000" opacity="0.25"/>',
         f'<rect x="70" y="1080" width="440" height="100" rx="34" fill="{cd}"/>',
         f'<rect x="92" y="1094" width="188" height="70" rx="22" fill="{c}"/><rect x="300" y="1094" width="188" height="70" rx="22" fill="{c}"/>',
         f'<rect x="84" y="1150" width="412" height="44" rx="18" fill="{cl}"/><path d="M290,1154 V1190" stroke="{cd}" stroke-width="4"/>',
         f'<rect x="84" y="1188" width="412" height="26" rx="8" fill="{cd}"/>',
         f'<rect x="100" y="1212" width="14" height="20" rx="4" fill="#3A2418"/><rect x="466" y="1212" width="14" height="20" rx="4" fill="#3A2418"/>']
    for ax in (52, 462):
        g.append(f'<rect x="{ax}" y="1104" width="66" height="112" rx="26" fill="{c}"/><rect x="{ax}" y="1104" width="66" height="22" rx="11" fill="{cl}"/>')
    return ''.join(g)

def plant(t):
    r = 3 * math.sin(t * 1.1)
    leaves = ''.join(f'<ellipse cx="{564 + dx}" cy="{1150 + dy}" rx="12" ry="34" fill="{col}" transform="rotate({a},{564 + dx},{1150 + dy})"/>'
                     for dx, dy, a, col in ((-14, -8, -26, '#2E9E6A'), (14, -8, 26, '#2E9E6A'), (0, -26, 0, '#3DB57B'), (-8, -34, -12, '#28875B'), (10, -36, 14, '#3DB57B')))
    return (f'<g transform="rotate({r:.2f},564,1186)">{leaves}</g>'
            '<path d="M546,1182 H582 L576,1232 H552 Z" fill="#E9A23B"/><rect x="543" y="1178" width="42" height="10" rx="4" fill="#D18A24"/>')

def chair():
    return '<rect x="770" y="1012" width="120" height="96" rx="20" fill="#3A2E5C" stroke="#4A3D72" stroke-width="3"/>'

def desk(t):
    g = ['<ellipse cx="830" cy="1236" rx="230" ry="10" fill="#000" opacity="0.25"/>',
         '<path d="M612,1096 H1048 L1040,1110 H620 Z" fill="#8C6A4A"/>',
         '<rect x="620" y="1110" width="420" height="122" fill="#5E3F2C"/>',
         '<rect x="620" y="1110" width="420" height="10" fill="#4A3122"/>',
         f'<rect x="620" y="1214" width="420" height="6" fill="{CYAN}" opacity="0.7"/>',
         '<rect x="700" y="1140" width="260" height="58" rx="14" fill="#1B1440" stroke="#C9A24A" stroke-width="3"/>']
    fit('AFTER HOURS', 'TRight', 30, 228)
    g.append(T(830, 1180, 'AFTER HOURS', 'TRight', 30, GOLD))
    # mug with steam
    g.append('<rect x="972" y="1052" width="40" height="44" rx="6" fill="#FFFFFF"/><rect x="972" y="1066" width="40" height="10" fill="' + PINK + '"/>'
             '<path d="M1012,1062 q14,0 14,12 q0,12 -14,12" stroke="#FFFFFF" stroke-width="5" fill="none"/>')
    for k in range(2):
        ph = (t * 0.6 + k * 0.5) % 1.0
        y = 1044 - 40 * ph
        g.append(f'<path d="M{984 + k*14},{y:.1f} q-8,-10 0,-20 q8,-10 0,-20" stroke="#FFFFFF" stroke-width="3" fill="none" opacity="{0.5*(1-ph):.2f}" stroke-linecap="round"/>')
    return ''.join(g)

HOST = dict(skin='#C68863', hair='#2B1A12', hairstyle='side', outfit='suit', jacket='#233D73', tie=PINK, pocket=GOLD, trousers='#2E3445', shoes='#3A2418')
GUEST = dict(skin='#8D5A3B', hair='#1E1410', hairstyle='curly', outfit='apron', tee='#F4E9D8', apron=BLUE, trousers='#3A4256', shoes='#2B2B2B', earrings=True)
POSES = [  # (host pose, host mood, host flip, guest pose, guest mood)
    ('wave', 'happy', False, 'lap', 'happy'),
    ('deskpoint', 'happy', True, 'lap', 'happy'),
    ('hostdesk', 'calm', False, 'lap', 'worried'),
    ('hostdesk', 'worried', False, 'shrug', 'worried'),
    ('deskpoint', 'happy', True, 'lap', 'happy'),
    ('clap', 'happy', False, 'cheer', 'happy'),
    ('wave', 'happy', False, 'seatwave', 'happy'),
]

def people(i, t):
    hp, hm, hf, gp, gm = POSES[i]
    return (couch() + figure(GX, FLOOR_Y, PS, GUEST, gp, t, gm, seated=True, shadow=False)
            + chair() + figure(HX, FLOOR_Y, PS, HOST, hp, t, hm, flip=hf, seated=True, shadow=False) + desk(t))

# ---------------- CAPTION (lower third) ----------------
def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

CAPTIONS = [
    ['Your posts get people curious.', '*Then they tap your link in bio.*'],
    ['Tonight’s guest has a great feed.', '*So let’s tap that link in bio.*'],
    ['Some bio links go nowhere.', '*Page not found.*'],
    ['Old homepage. Promo that ended.', '*So they tap back and move on.*'],
    ['The fix: one simple page for', '*booking, calling and this month’s deal.*'],
    ['Keep it current, and one tap', '*turns a follower into a booking.*'],
]
CAP_SIZE = 42

def caption(lines, a=1.0):
    size = CAP_SIZE; lh = 60
    for ln in lines:
        wl = sum(tw(s, 'TMontXB', size) for s, _ in ln)
        assert wl <= 880, (ln, wl)
    bh = 60 + lh * len(lines)
    bx, bw = 50, 980; y0 = 1302
    txt = []
    for k, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{GOLD if hl else WHITE}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 74 + k*lh:.1f}" font-family="TMontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    return (f'<g opacity="{a:.3f}"><rect x="{bx+8}" y="{y0+10}" width="{bw}" height="{bh}" rx="24" fill="#000" opacity="0.3"/>'
            f'<rect x="{bx}" y="{y0}" width="{bw}" height="{bh}" rx="24" fill="{NAVY}" stroke="{GOLD}" stroke-width="6"/>'
            f'<rect x="{bx+14}" y="{y0+14}" width="{bw-28}" height="{bh-28}" rx="14" fill="none" stroke="{PINK}" stroke-width="3" opacity="0.8"/>'
            + ''.join(txt) + '</g>')

# ---------------- BOTTOM BAND: curtain, house band, riser lights, audience ----------------
SAX = dict(skin='#F1C7A3', hair='#7A4325', hairstyle='long', outfit='polo', tee=PURPLE, logo=None, trousers='#2E3445', shoes='#2B2B2B')
DRUMMER = dict(skin='#C68863', hair='#1E1410', hairstyle='cap', accent=TEAL, outfit='polo', tee='#2B2B3A', trousers='#2E3445', shoes='#2B2B2B')
BASSIST = dict(skin='#8D5A3B', hair='#1E1410', hairstyle='short', outfit='polo', tee=ORANGE, trousers='#3A4256', shoes='#FFFFFF')
SAX_PROP = ('<path d="M2,-500 Q8,-492 12,-474" stroke="#B8902A" stroke-width="8" fill="none" stroke-linecap="round"/>'
            '<path d="M8,-474 L26,-474 L30,-336 Q30,-300 52,-306 L66,-382 L84,-372 L68,-296 Q60,-280 36,-282 Q8,-288 10,-330 Z" fill="#E0AE12" stroke="#8A6A12" stroke-width="3" stroke-linejoin="round"/>'
            '<circle cx="18" cy="-440" r="4" fill="#8A6A12"/><circle cx="20" cy="-410" r="4" fill="#8A6A12"/><circle cx="22" cy="-380" r="4" fill="#8A6A12"/>')
BASS_PROP = ('<path d="M10,-345 L-170,-460" stroke="#6B4423" stroke-width="16" stroke-linecap="round"/>'
             '<rect x="-196" y="-480" width="34" height="22" rx="6" fill="#3A2418" transform="rotate(32,-179,-469)"/>'
             '<ellipse cx="40" cy="-330" rx="52" ry="40" fill="#C2365A" stroke="#7A1E36" stroke-width="4" transform="rotate(-28,40,-330)"/>'
             '<ellipse cx="22" cy="-334" rx="12" ry="9" fill="#2B2B2B" transform="rotate(-28,22,-334)"/>'
             '<path d="M10,-345 L-150,-447" stroke="#E3E5EC" stroke-width="2" opacity="0.8"/>')

def bottom_band(i, t):
    beat = t * BPM / 60
    g = ['<rect x="0" y="1502" width="1080" height="418" fill="#4A1028"/>']
    for k in range(14):
        x = k * 80 + 20 * math.sin(t * 0.9 + k * 0.7)
        g.append(f'<rect x="{x:.1f}" y="1530" width="36" height="270" fill="#6A1838" opacity="0.8"/>')
        g.append(f'<rect x="{x+44:.1f}" y="1530" width="14" height="270" fill="#360A1C" opacity="0.6"/>')
    g.append('<rect x="0" y="1502" width="1080" height="30" fill="#7A1E3E"/>')
    g.append(''.join(f'<path d="M{x},1532 q30,26 60,0" fill="#7A1E3E" stroke="#C9A24A" stroke-width="3"/>' for x in range(0, 1080, 60)))
    # band sign
    g.append('<rect x="410" y="1556" width="260" height="56" rx="14" fill="#1B1440" stroke="#C9A24A" stroke-width="3"/>')
    fit('HOUSE BAND', 'TRight', 32, 220)
    g.append(f'<g filter="url(#glow)">' + T(540, 1596, 'HOUSE BAND', 'TRight', 32, CYAN) + '</g>')
    reg(410, 1556, 670, 1612, 'band sign')
    # riser
    g.append('<rect x="0" y="1796" width="1080" height="16" fill="#5A4670"/><rect x="0" y="1812" width="1080" height="56" fill="#241A33"/>')
    for k in range(27):
        on = (k + int(t * 8)) % 4 == 0
        g.append(f'<circle cx="{20 + k*40}" cy="1840" r="6" fill="{GOLD if on else "#4A3A5A"}"/>')
    # musicians
    bob = 4 * abs(math.sin(beat * math.pi))
    g.append(f'<g transform="translate(0,{-bob*0.5:.1f})">' + figure(250, RISER, 0.42, SAX, 'sax', t, 'happy', prop=SAX_PROP) + '</g>')
    g.append(figure(540, RISER, 0.42, DRUMMER, 'drum', t, 'happy', seated=True, shadow=False, beat=beat))
    # drum kit (in front of the drummer)
    hit = math.exp(-((beat % 1.0) * 6))
    g.append('<path d="M420,1722 V1808 M664,1700 V1808" stroke="#9AA0AD" stroke-width="4"/>')
    g.append(f'<ellipse cx="420" cy="1716" rx="26" ry="6" fill="#E0AE12" transform="rotate({-4*hit:.1f},420,1716)"/>')
    g.append(f'<ellipse cx="664" cy="1692" rx="32" ry="7" fill="#E0AE12" transform="rotate({10*hit*math.sin(t*20):.1f},664,1692)"/>')
    g.append('<circle cx="540" cy="1778" r="30" fill="#F6F4EF" stroke="#C2365A" stroke-width="7"/>')
    g.append(T(540, 1787, 'AH', 'TRight', 24, '#C2365A'))
    g.append('<rect x="450" y="1760" width="48" height="22" rx="4" fill="#C2365A"/><ellipse cx="474" cy="1760" rx="25" ry="6" fill="#F6F4EF"/><path d="M474,1782 V1808" stroke="#9AA0AD" stroke-width="4"/>')
    g.append('<rect x="582" y="1760" width="48" height="26" rx="4" fill="#C2365A"/><ellipse cx="606" cy="1760" rx="25" ry="6" fill="#F6F4EF"/><path d="M606,1786 V1808" stroke="#9AA0AD" stroke-width="4"/>')
    g.append(f'<g transform="translate(0,{-bob*0.5:.1f})">' + figure(830, RISER, 0.42, BASSIST, 'bass', t, 'happy', flip=False, prop=BASS_PROP) + '</g>')
    # notes floating up from the sax bell
    for k in range(3):
        ph = (t * 0.45 + k / 3) % 1.0
        nx = 292 + 70 * ph + 8 * math.sin(t * 3 + k); ny = 1684 - 130 * ph
        o = math.sin(math.pi * ph)
        mov(nx, ny - 8, 16, 'note')
        g.append(f'<g opacity="{o:.2f}" transform="translate({nx:.1f},{ny:.1f})"><ellipse cx="0" cy="0" rx="9" ry="7" fill="{GOLD}" transform="rotate(-20)"/>'
                 f'<path d="M8,-2 V-26 Q14,-22 18,-16" stroke="{GOLD}" stroke-width="3" fill="none"/></g>')
    # audience heads
    g.append('<rect x="0" y="1868" width="1080" height="52" fill="#0E0B18"/>')
    clap_on = i in APPLAUSE_ON
    for k in range(13):
        x = 42 + k * 84; b = 4 * math.sin(t * 5 + k * 1.3)
        g.append(f'<ellipse cx="{x}" cy="{1930 + b*0.5:.1f}" rx="40" ry="22" fill="#2B2140"/><circle cx="{x}" cy="{1902 + b:.1f}" r="22" fill="#2B2140"/>')
        if clap_on:
            d = 6 + 5 * math.sin(t * 16 + k)
            g.append(f'<circle cx="{x + 28 - d:.1f}" cy="1898" r="8" fill="#3A2E55"/><circle cx="{x + 28 + d:.1f}" cy="1898" r="8" fill="#3A2E55"/>')
    return ''.join(g)

# ---------------- SCREEN CONTENT ----------------
X0, Y0, X1, Y1 = DISP
CX = (X0 + X1) / 2

def disp_bg(fill):
    return f'<rect x="{X0}" y="{Y0}" width="{X1-X0}" height="{Y1-Y0}" rx="14" fill="{fill}"/>'

def s1(lt, t):
    g = [disp_bg('url(#cover)')]
    for k in range(7):  # soft spotlight circles drifting
        x = X0 + 80 + k * 130 + 20 * math.sin(t * 0.8 + k); y = 420 + 300 * ((k * 37) % 7) / 7
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{50 + 10*(k%3)}" fill="#FFFFFF" opacity="0.05"/>')
    fit('Where does your', 'TMontBlack', 64, 800)
    o1 = pop(lt, 0.0, 0.4); o2 = pop(lt, 0.25, 0.45); o3 = pop(lt, 0.55, 0.4)
    g.append(f'<g opacity="{o1:.2f}">' + T(CX, 452, 'Where does your', 'TMontBlack', 64, WHITE) + '</g>')
    # sticker pill
    tw_ = tw('link in bio', 'TMontBlack', 88); pw = tw_ + 150; ph = 132
    k = 0.8 + 0.2 * back(o2)
    px0 = CX - pw / 2; py0 = 500
    g.append(f'<g opacity="{o2:.2f}" transform="translate({CX},{py0+ph/2}) scale({k:.3f}) rotate(-2) translate({-CX},{-(py0+ph/2)})">'
             f'<rect x="{px0+8:.1f}" y="{py0+10}" width="{pw:.1f}" height="{ph}" rx="30" fill="#000" opacity="0.25"/>'
             f'<rect x="{px0:.1f}" y="{py0}" width="{pw:.1f}" height="{ph}" rx="30" fill="{GOLD}" stroke="{INK}" stroke-width="5"/>'
             + f'<g transform="translate({px0+70:.1f},{py0+ph/2}) rotate({8*math.sin(t*3):.1f}) scale(1.15)">{glyph("link", INK, 7)}</g>'
             + T(px0 + 120, py0 + 98, 'link in bio', 'TMontBlack', 88, INK, 'start') + '</g>')
    assert pw < 860
    g.append(f'<g opacity="{o3:.2f}">' + T(CX, 744, 'actually go?', 'TMontBlack', 64, WHITE) + '</g>')
    return ''.join(g)

# Bluebird profile pieces
def avatar(x, y, r):
    return (f'<circle cx="{x}" cy="{y}" r="{r+8}" fill="none" stroke="{PINK}" stroke-width="6"/>'
            + icon('bird', x, y, r, BLUE))

def tile_art(x0, y0, w, h, bg, hair, skin, k, t):
    """salon photo: the back of a fresh cut, client in a cape"""
    cx = x0 + w / 2; cy = y0 + 118
    sw = 2 * math.sin(t * 2 + k)
    cape = ['#2B2F45', '#FFFFFF', '#1A845C'][k]
    hl = _shade(hair, 1.35)
    styles = [
        f'<path d="M{cx-56:.1f},{cy+30:.1f} C{cx-66:.1f},{cy-70:.1f} {cx+66:.1f},{cy-70:.1f} {cx+56:.1f},{cy+30:.1f} L{cx+50:.1f},{cy+64:.1f} L{cx-50:.1f},{cy+64:.1f} Z" fill="{hair}"/>',
        f'<path d="M{cx-50:.1f},{cy+18:.1f} C{cx-58:.1f},{cy-66:.1f} {cx+58:.1f},{cy-66:.1f} {cx+50:.1f},{cy+18:.1f} Q{cx:.1f},{cy+34:.1f} {cx-50:.1f},{cy+18:.1f} Z" fill="{hair}"/>',
        f'<path d="M{cx-58:.1f},{cy+20:.1f} C{cx-68:.1f},{cy-70:.1f} {cx+68:.1f},{cy-70:.1f} {cx+58:.1f},{cy+20:.1f} C{cx+70:.1f},{cy+70:.1f} {cx+40:.1f},{cy+96:.1f} {cx:.1f},{cy+96:.1f} C{cx-40:.1f},{cy+96:.1f} {cx-70:.1f},{cy+70:.1f} {cx-58:.1f},{cy+20:.1f} Z" fill="{hair}"/>',
    ]
    return (f'<clipPath id="tile{k}"><rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="16"/></clipPath>'
            f'<g clip-path="url(#tile{k})"><rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="{bg}"/>'
            f'<path d="M{cx-110:.1f},{y0+h+10} Q{cx-104:.1f},{cy+62:.1f} {cx:.1f},{cy+58:.1f} Q{cx+104:.1f},{cy+62:.1f} {cx+110:.1f},{y0+h+10} Z" fill="{cape}"/>'
            f'<rect x="{cx-22:.1f}" y="{cy+24:.1f}" width="44" height="40" rx="8" fill="{skin}"/>'
            f'<g transform="rotate({sw:.1f},{cx:.1f},{cy+60:.1f})">{styles[k]}'
            f'<path d="M{cx-24:.1f},{cy-30:.1f} Q{cx-30:.1f},{cy:.1f} {cx-26:.1f},{cy+24:.1f} M{cx+6:.1f},{cy-38:.1f} Q{cx+2:.1f},{cy-6:.1f} {cx+8:.1f},{cy+24:.1f} M{cx+30:.1f},{cy-28:.1f} Q{cx+36:.1f},{cy:.1f} {cx+30:.1f},{cy+20:.1f}" stroke="{hl}" stroke-width="5" fill="none" stroke-linecap="round" opacity="0.7"/></g></g>')

def example_chip(x, y, name='example'):
    return pill(x, y, 'EXAMPLE', GOLD, INK, 24, 'TMontBlack', 16, 38, stroke=INK, name=name)

def s2(lt, t):
    g = [disp_bg(PAPER)]
    g.append(avatar(206, 452, 70))
    fit('Bluebird Hair Studio', 'TMontBlack', 42, 560)
    g.append(T(320, 432, 'Bluebird Hair Studio', 'TMontBlack', 42, INK, 'start'))
    g.append(example_chip(872, 372))
    g.append(T(320, 482, 'Cuts & color in Gainesville', 'TMontBold', 32, '#5A5F70', 'start'))
    # link row
    g.append(f'<g transform="translate(340,524) scale(0.8)">{glyph("link", BLUE, 7)}</g>')
    g.append(T(376, 536, 'Book with us here!', 'TMontXB', 34, BLUE, 'start'))
    lw = tw('Book with us here!', 'TMontXB', 34)
    # tap: finger ring pulses on the link at 2.0s
    if lt > 1.9:
        k = clamp((lt - 1.9) / 0.6)
        for j in range(2):
            kk = clamp(k * 1.3 - j * 0.3)
            if 0 < kk < 1:
                g.append(f'<circle cx="{376+lw+40:.1f}" cy="524" r="{8 + 22*kk:.1f}" fill="none" stroke="{BLUE}" stroke-width="4" opacity="{1-kk:.2f}"/>')
    m = inout(clamp((lt - 1.2) / 0.7))
    hx = 376 + lw + 40 + 40 * (1 - m); hy = 530 + 10 * (1 - m)
    press = 3 if 1.9 < lt < 2.3 else 0
    g.append(f'<g transform="translate({hx:.1f},{hy+press:.1f}) scale(0.6)">' + hand(0, 0, pop(lt, 1.0, 0.3)) + '</g>')
    mov(hx + 3, hy + 26, 24, 'hand', (X0, Y0, X1, 596)); reg(376, 506, 376 + lw, 548, 'link text')
    # three post tiles
    cols = [('#FFD1E3', '#7A2E24', '#F1C7A3'), ('#CDEBFF', '#2A73D9', '#8D5A3B'), ('#FFE9A8', '#9B4FD1', '#C68863')]
    for k, (bg, hair, skin) in enumerate(cols):
        o = pop(lt, 0.2 + 0.15 * k, 0.4)
        x0 = 122 + k * 286
        g.append(f'<g opacity="{o:.2f}">' + tile_art(x0, 600, 266, 240, bg, hair, skin, k, t) + '</g>')
        g.append(f'<g opacity="{o:.2f}"><circle cx="{x0+236}" cy="630" r="18" fill="#FFFFFF"/><path d="M{x0+236},640 l-9,-9 a5.5,5.5 0 0 1 9,-6 a5.5,5.5 0 0 1 9,6 z" fill="{RED}"/></g>')
    return ''.join(g)

def hand(x, y, o=1.0):
    """pointing finger, fingertip at (x, y)"""
    return (f'<g opacity="{o:.2f}" transform="translate({x:.1f},{y:.1f})">'
            f'<rect x="-9" y="-4" width="18" height="46" rx="9" fill="#F1C7A3" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M-24,30 Q-26,22 -18,22 L18,22 Q30,22 30,34 L30,62 Q30,80 12,80 L-10,80 Q-24,80 -24,64 Z" fill="#F1C7A3" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M-4,32 V44 M8,32 V44 M19,34 V46" stroke="{INK}" stroke-width="2.5" opacity="0.5"/></g>')

def browser_bar(x0, y0, x1, h=50, prog=1.0):
    g = [f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{h}" rx="12" fill="#D6D9E2"/>',
         f'<rect x="{x0}" y="{y0+h-12}" width="{x1-x0}" height="12" fill="#D6D9E2"/>']
    for k, c in enumerate((RED, GOLD, GREEN)):
        g.append(f'<circle cx="{x0+28+k*26}" cy="{y0+h/2}" r="8" fill="{c}"/>')
    g.append(f'<rect x="{x0+120}" y="{y0+12}" width="{x1-x0-160}" height="{h-24}" rx="{(h-24)/2}" fill="#FFFFFF"/>')
    if prog < 1:
        g.append(f'<rect x="{x0}" y="{y0+h-5}" width="{(x1-x0)*prog:.1f}" height="5" fill="{BLUE}"/>')
    return ''.join(g)

def s3(lt, t):
    g = [disp_bg('#2B2F45')]
    bx0, by0, bx1, by1 = 130, 360, 950, 836
    prog = clamp(lt / 0.9)
    g.append(f'<rect x="{bx0}" y="{by0}" width="{bx1-bx0}" height="{by1-by0}" rx="14" fill="#FFFFFF"/>')
    g.append(browser_bar(bx0, by0, bx1, 54, prog))
    if lt < 0.9:
        a = t * 400
        g.append(f'<g transform="rotate({a:.1f},540,610)"><circle cx="540" cy="610" r="44" fill="none" stroke="{LGREY}" stroke-width="10"/>'
                 f'<path d="M540,566 A44,44 0 0 1 584,610" stroke="{BLUE}" stroke-width="10" fill="none" stroke-linecap="round"/></g>')
    else:
        o = pop(lt, 0.9, 0.3)
        sh = 10 * math.sin(lt * 40) * math.exp(-(lt - 0.9) * 5)
        g.append(f'<g opacity="{o:.2f}" transform="translate({sh:.1f},0)">')
        g.append(f'<g transform="translate(540,494) scale(1.5)">{glyph("broken", RED, 7)}</g>')
        fit('404', 'TMontBlack', 120, 400)
        g.append(T(540, 666, '404', 'TMontBlack', 120, '#2B2F45'))
        g.append(T(540, 734, 'Page not found', 'TMontXB', 46, RED))
        g.append(T(540, 790, 'This link doesn’t go anywhere anymore.', 'TMontBold', 30, '#5A5F70'))
        fit('This link doesn’t go anywhere anymore.', 'TMontBold', 30, 780)
        g.append('</g>')
    return ''.join(g)

def stamp(cx, cy, text, col, rot, k=1.0, name='stamp'):
    w = tw(text, 'TMontBlack', 40) + 44; h = 70
    reg(cx - w / 2 - 10, cy - h / 2 - 16, cx + w / 2 + 10, cy + h / 2 + 16, name)
    return (f'<g transform="translate({cx},{cy}) rotate({rot}) scale({k:.3f})"><rect x="{-w/2:.1f}" y="{-h/2}" width="{w:.1f}" height="{h}" rx="10" fill="#FFFFFF" opacity="0.85" stroke="{col}" stroke-width="6"/>'
            + T(0, 14, text, 'TMontBlack', 40, col) + '</g>')

def s4(lt, t):
    g = [disp_bg('#2B2F45')]
    cards = [
        (120, 'OLD HOMEPAGE', 'Grand Opening!', 'Spring 2021', 'OUTDATED', BLUE),
        (550, 'LAST YEAR’S PROMO', 'Holiday Giveaway', 'Ended Dec 20, 2025', 'ENDED', PURPLE),
    ]
    for k, (x0, tag, head, sub, st, col) in enumerate(cards):
        o = pop(lt, 0.1 + 0.35 * k, 0.4)
        w = 410; y0 = 356
        c = [f'<g opacity="{o:.2f}" transform="translate(0,{20*(1-o):.1f})">',
             f'<rect x="{x0}" y="{y0}" width="{w}" height="480" rx="16" fill="#FFFFFF"/>',
             f'<rect x="{x0}" y="{y0}" width="{w}" height="62" rx="16" fill="{col}"/><rect x="{x0}" y="{y0+46}" width="{w}" height="16" fill="{col}"/>']
        fs = fit_size(tag, 'TMontBlack', 30, w - 40)
        c.append(T(x0 + w / 2, y0 + 42, tag, 'TMontBlack', fs, WHITE))
        # faded hero picture
        c.append(f'<rect x="{x0+24}" y="{y0+84}" width="{w-48}" height="140" rx="10" fill="{"#C9D7EE" if k == 0 else "#E5D7F2"}"/>')
        if k == 0:
            c.append(f'<path d="M{x0+40},{y0+214} L{x0+130},{y0+130} L{x0+200},{y0+190} L{x0+260},{y0+150} L{x0+370},{y0+214} Z" fill="#A9BEDF"/>'
                     f'<circle cx="{x0+320}" cy="{y0+122}" r="20" fill="#E8EEF8"/>')
        else:
            for j in range(3):
                gx = x0 + 110 + j * 95
                c.append(f'<rect x="{gx-30}" y="{y0+130}" width="60" height="60" rx="6" fill="#C7A9E6"/><path d="M{gx},{y0+130} V{y0+190} M{gx-30},{y0+160} H{gx+30}" stroke="#FFFFFF" stroke-width="7"/>')
        fh = fit_size(head, 'TMontBlack', 40, w - 48)
        c.append(T(x0 + w / 2, y0 + 280, head, 'TMontBlack', fh, '#9AA0AD'))
        c.append(T(x0 + w / 2, y0 + 326, sub, 'TMontBold', 30, '#9AA0AD'))
        fit(sub, 'TMontBold', 30, w - 48)
        # stamp slams in
        so = pop(lt, 0.8 + 0.35 * k, 0.25)
        sk = 1.6 - 0.6 * ease((lt - 0.8 - 0.35 * k) / 0.25)
        if lt > 0.8 + 0.35 * k:
            c.append(f'<g opacity="{so:.2f}">' + stamp(x0 + w / 2, y0 + 172, st, RED, -8 if k == 0 else 7, sk, 'stamp%d' % k) + '</g>')
        # back button bounces in
        bo = pop(lt, 1.6 + 0.3 * k, 0.35)
        by = y0 + 418 + 4 * math.sin(t * 6 + k)
        bw = tw('Back', 'TMontBlack', 32) + 96
        c.append(f'<g opacity="{bo:.2f}"><rect x="{x0+w/2-bw/2:.1f}" y="{by-30:.1f}" width="{bw:.1f}" height="60" rx="30" fill="{INK}"/>'
                 f'<g transform="translate({x0+w/2-bw/2+38:.1f},{by:.1f}) scale(0.9)">{glyph("back", WHITE, 7)}</g>'
                 + T(x0 + w / 2 + 22, by + 11, 'Back', 'TMontBlack', 32, WHITE) + '</g>')
        assert y0 + 326 + 10 < by - 34 and by + 34 < y0 + 480
        c.append('</g>')
        g.append(''.join(c))
    return ''.join(g)

LINKS = [('cal', 'Book an appointment', BLUE, WHITE), ('phone', 'Call the studio', GREEN, WHITE),
         ('tag', '$10 off color this month', GOLD, INK), ('pin', 'Directions to Elm St', '#E9ECF3', INK)]

def link_page(x0, y0, w, lt, t, appear=True, tap=None):
    """the simple bio-link page. returns svg; buttons at y0+150 + k*80"""
    g = [f'<rect x="{x0+8}" y="{y0+10}" width="{w}" height="500" rx="26" fill="#000" opacity="0.2"/>',
         f'<rect x="{x0}" y="{y0}" width="{w}" height="500" rx="26" fill="#FFFFFF"/>']
    g.append(icon('bird', x0 + 70, y0 + 66, 38, BLUE))
    fit('Bluebird Hair Studio', 'TMontBlack', 34, w - 150)
    g.append(T(x0 + 126, y0 + 64, 'Bluebird Hair Studio', 'TMontBlack', 34, INK, 'start'))
    g.append(T(x0 + 126, y0 + 100, '412 Elm St, Gainesville', 'TMontBold', 26, '#5A5F70', 'start'))
    for k, (ic, text, col, tc) in enumerate(LINKS):
        o = pop(lt, 0.3 + 0.25 * k, 0.35) if appear else 1.0
        by = y0 + 140 + k * 86
        bx = x0 + 30; bw = w - 60
        sc = 1.0
        if tap is not None and k == 0:
            sc = 1 - 0.04 * math.sin(math.pi * clamp((tap - 0.0) / 0.3))
        sz = fit_size(text, 'TMontXB', 30, bw - 110)
        c = (f'<g opacity="{o:.2f}" transform="translate({x0+w/2:.1f},{by+34}) scale({sc:.3f}) translate({-(x0+w/2):.1f},{-(by+34)}) translate({24*(1-o):.1f},0)">'
             f'<rect x="{bx}" y="{by}" width="{bw}" height="68" rx="34" fill="{col}"/>'
             + f'<g transform="translate({bx+44},{by+34}) scale(0.78)">{glyph(ic, tc)}</g>'
             + T(bx + 84, by + 45, text, 'TMontXB', sz, tc, 'start') + '</g>')
        g.append(c)
    return ''.join(g)

def s5(lt, t):
    g = [disp_bg('url(#cover)')]
    g.append(link_page(270, 348, 540, lt, t))
    # left: refresh badge, right: calendar "updated"
    o = pop(lt, 1.4, 0.4)
    g.append(f'<g opacity="{o:.2f}">' + icon('refresh', 184, 520, 58, GREEN, WHITE, rot=t * 90)
             + T(184, 628, 'KEPT', 'TMontBlack', 30, WHITE) + T(184, 664, 'CURRENT', 'TMontBlack', 30, WHITE) + '</g>')
    fit('CURRENT', 'TMontBlack', 30, 160)
    o2 = pop(lt, 1.7, 0.4)
    k = 0.85 + 0.15 * back(o2)
    g.append(f'<g opacity="{o2:.2f}" transform="translate(896,520) scale({k:.3f}) translate(-896,-520)">'
             f'<rect x="836" y="452" width="120" height="132" rx="16" fill="#FFFFFF"/><rect x="836" y="452" width="120" height="42" rx="16" fill="{RED}"/><rect x="836" y="478" width="120" height="16" fill="{RED}"/>'
             + T(896, 484, 'DEC', 'TMontBlack', 28, WHITE) + T(896, 566, '1', 'TMontBlack', 64, INK) + '</g>')
    g.append(f'<g opacity="{o2:.2f}">' + T(896, 628, 'UPDATED', 'TMontBlack', 26, WHITE) + '</g>')
    fit('UPDATED', 'TMontBlack', 26, 150)
    return ''.join(g)

def s6(lt, t):
    g = [disp_bg('url(#cover)')]
    sl = inout(clamp((lt - 0.7) / 0.45))
    if sl < 1:
        g.append(f'<g opacity="{1-sl:.2f}" transform="translate({-60*sl:.1f},0)">' + link_page(270, 348, 540, 1.0, t, appear=False, tap=lt) + '</g>')
        bw = tw('Book an appointment', 'TMontXB', 30)
        hx, hy = 300 + 84 + bw * 0.6, 348 + 140 + 40
        g.append(hand(hx + 20 * (1 - clamp(lt / 0.25)), hy + (3 if lt < 0.3 else 0), 1 - sl))
    if sl > 0:
        k = 0.85 + 0.15 * back(sl)
        cx, cy = 540, 598
        g.append(f'<g opacity="{sl:.2f}" transform="translate({cx},{cy}) scale({k:.3f}) translate({-cx},{-cy})">'
                 f'<rect x="270" y="372" width="540" height="452" rx="26" fill="#FFFFFF"/>'
                 + icon('check', 540, 470, 62, GREEN)
                 + T(540, 604, 'You’re booked!', 'TMontBlack', 54, INK)
                 + T(540, 664, 'Sat, 10:00 AM', 'TMontXB', 40, BLUE)
                 + T(540, 716, 'Bluebird Hair Studio', 'TMontBold', 30, '#5A5F70')
                 + '</g>')
        fit('You’re booked!', 'TMontBlack', 54, 480)
        # +1 booking badge on the right
        bo = pop(lt, 1.4, 0.35)
        g.append(f'<g opacity="{bo:.2f}">' + pill(896, 470, '+1', GOLD, INK, 44, 'TMontBlack', 26, 76, stroke=INK, name='plus1')
                 + T(896, 548, 'NEW', 'TMontBlack', 28, WHITE) + T(896, 582, 'BOOKING', 'TMontBlack', 28, WHITE) + '</g>')
        fit('BOOKING', 'TMontBlack', 28, 150)
        # confetti inside the left and right gutters of the screen only
        random.seed(3)
        for j in range(26):
            side = j % 2
            gx = (X0 + 20 + random.uniform(0, 120)) if side == 0 else (X1 - 140 + random.uniform(0, 120))
            if side == 1 and 420 < 360 + ((lt * random.uniform(110, 170) + random.uniform(0, 480)) % 470) < 600:
                pass
            sp = random.uniform(110, 170); ph = random.uniform(0, 480)
            gy = Y0 + 24 + ((lt * sp + ph) % 470)
            if side == 1 and 418 < gy < 608: continue   # keep clear of the +1 badge
            col = random.choice([GOLD, CYAN, PINK, WHITE, GREEN])
            fade = min(1, (gy - Y0 - 24) / 40, (Y1 - 20 - gy) / 40)
            g.append(f'<rect x="{gx:.1f}" y="{gy:.1f}" width="12" height="18" rx="2" fill="{col}" opacity="{clamp(fade)*sl:.2f}" transform="rotate({(lt*200+j*40)%360:.0f},{gx+6:.1f},{gy+9:.1f})"/>')
    return ''.join(g)

LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
def s7(lt, t):
    g = [disp_bg(GREEN)]
    for k in range(6):
        x = X0 + 60 + k * 160
        g.append(f'<circle cx="{x}" cy="{Y1 - 30 + 10*math.sin(t*2+k):.1f}" r="60" fill="#FFFFFF" opacity="0.05"/>')
    o = ease(lt / 0.5)
    lw = 560; lh = lw * 287 / 900
    g.append(f'<g opacity="{o:.2f}"><image x="{CX-lw/2:.1f}" y="372" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    s = fit_size('Make your link in bio', 'TMontBlack', 60, 800)
    o2 = ease((lt - 0.25) / 0.5)
    g.append(f'<g opacity="{o2:.2f}">' + T(CX, 640, 'Make your link in bio', 'TMontBlack', s, WHITE) + T(CX, 712, 'work for you.', 'TMontBlack', s, GOLD) + '</g>')
    o4 = ease((lt - 0.8) / 0.4)
    g.append(f'<g opacity="{o4:.2f}">' + T(CX, 800, 'thirdhandai.com', 'TMontBold', 40, WHITE) + '</g>')
    return ''.join(g)

def cta_button(lt, t):
    o3 = ease((lt - 0.55) / 0.45); k = 0.85 + 0.15 * back(o3)
    bp = 1 + 0.02 * math.sin(t * 5) * clamp(lt - 1.2)
    bs = fit_size('Send me a DM', 'TMontBlack', 64, 520)
    cy = 1392
    return (f'<g opacity="{o3:.2f}" transform="translate(540,{cy}) scale({k*bp:.3f}) translate(-540,{-cy})">'
            f'<rect x="196" y="{cy-66}" width="688" height="132" rx="66" fill="#000" opacity="0.3" transform="translate(6,8)"/>'
            f'<rect x="196" y="{cy-66}" width="688" height="132" rx="66" fill="{GOLD}" stroke="{INK}" stroke-width="6"/>'
            + f'<g transform="translate(292,{cy}) scale(1.3)">{glyph("chat", INK)}</g>' + T(578, cy + 23, 'Send me a DM', 'TMontBlack', bs, INK) + '</g>')

SCREEN = [s1, s2, s3, s4, s5, s6, s7]

def scene_index(t):
    for i, (s, e) in enumerate(SCENES):
        if t < e: return i
    return len(SCENES) - 1

def frame_svg(t):
    i = scene_index(t); s = SCENES[i][0]; lt = t - s
    a = clamp(lt / FADE) if i > 0 else 1.0
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', GLOW]
    p.append(top_band(i, lt, t))
    if i > 0 and a < 1: p.append(chip(i - 1, 1 - a))
    p.append(chip(i, a))
    p.append(backdrop(t)); p.append(floor()); p.append(screen_frame())
    p.append(f'<clipPath id="dc"><rect x="{X0}" y="{Y0}" width="{X1-X0}" height="{Y1-Y0}" rx="14"/></clipPath><g clip-path="url(#dc)">')
    if i > 0 and a < 1: p.append(SCREEN[i - 1](t - SCENES[i - 1][0], t))
    p.append(f'<g opacity="{a:.3f}">{SCREEN[i](lt, t)}</g></g>')
    p.append(plant(t))
    p.append(people(i, t))
    if i > 0 and a < 1 and i - 1 < 6: p.append(caption([cap(x) for x in CAPTIONS[i - 1]], 1 - a))
    if i < 6: p.append(caption([cap(x) for x in CAPTIONS[i]], a))
    else: p.append(cta_button(lt, t))
    p.append(bottom_band(i, t))
    p.append('</svg>')
    return ''.join(p)

def render(n):
    t = n / FPS
    out = os.path.join(FRAMEDIR, f'f{n:04d}.png')
    r = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t).encode(), capture_output=True)
    if r.returncode: raise RuntimeError(r.stderr.decode())
    return n

FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        CHK['on'] = True
        N = int(round(DUR * FPS))
        for n in range(N):
            CHK['boxes'].clear(); CHK['movers'].clear()
            frame_svg(n / FPS)
            run_checks(f't={n/FPS:.2f}')
        print('check ok', N); sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        outdir = os.environ.get('STILLDIR', HERE)
        for tt in [float(x) for x in sys.argv[2:]]:
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=frame_svg(tt).encode(), check=True)
        sys.exit()
    os.makedirs(FRAMEDIR, exist_ok=True)
    N = int(round(DUR * FPS))
    with Pool(os.cpu_count() or 4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
