#!/usr/bin/env python3
"""Third Hand AI reel: 80s late-night infomercial for a website chat assistant.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts: made by fonts.py."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()

INK = '#14082B'; NIGHT = '#2A0E5C'; MAG = '#FF2E93'; MAGD = '#C2006B'; CYAN = '#2DE2E6'
YEL = '#FFE14D'; ORA = '#FF8A3D'; BLUE = '#2A73D9'; BLUED = '#1B4FA6'; GREEN = '#1A845C'
WHITE = '#FFFFFF'; SKIN = '#C68642'; SKIND = '#9A6331'; HAIR = '#3B2416'; JEAN = '#2F4E8C'
BLAZER = '#E0338A'; BLAZERD = '#B01F69'; GREY = '#5F5C58'; CHATBG = '#F4F1FA'

SCENES = [(0.0, 3.94), (3.94, 9.06), (9.06, 12.02), (12.02, 16.43), (16.43, 20.58), (20.58, 24.44), (24.44, 29.36)]
DUR = SCENES[-1][1]
FADE = 0.3

BACKS = [('#FF2E93', '#6A1FB0'),   # cover: magenta to purple
         ('#36B7B4', '#1C7C86'),   # struggle (shown in black and white)
         ('#2A0E5C', '#0F0527'),   # introducing: night purple + light rays
         ('#2FD39A', '#1A845C'),   # demo: brand green
         ('#FFD23F', '#FF7A3D'),   # but wait: yellow to orange
         ('#CFE6FF', '#8DBDF3'),   # payoff: light brand blue
         ('#2A73D9', '#1B4FA6')]   # CTA: brand blue

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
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

def star_pts(cx, cy, R, r=None, n=5, rot=-90):
    r = r or R * 0.45
    pts = []
    for k in range(2 * n):
        a = math.radians(rot + k * 180 / n); rr = R if k % 2 == 0 else r
        pts.append(f'{cx + rr*math.cos(a):.1f},{cy + rr*math.sin(a):.1f}')
    return ' '.join(pts)

def burst(cx, cy, R, r, n, rot, fill, sx=1.0, sw=7):
    pts = []
    for k in range(2 * n):
        a = math.radians(rot + k * 180 / n); rr = R if k % 2 == 0 else r
        pts.append(f'{rr*math.cos(a)*sx:.1f},{rr*math.sin(a):.1f}')
    p = ' '.join(pts)
    return (f'<g transform="translate({cx:.1f},{cy:.1f})"><polygon points="{p}" fill="{INK}" transform="translate(10,12)" opacity="0.35"/>'
            f'<polygon points="{p}" fill="{fill}" stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"/></g>')

def chrome(x, y, text, font, size, anchor='middle', grad='chrome'):
    """80s chrome title: magenta and cyan ghosts, dark outline, chrome gradient fill."""
    s = esc(text)
    return (T(x + 7, y + 7, s, font, size, MAG, anchor)
            + T(x - 4, y + 2, s, font, size, CYAN, anchor, 'opacity="0.85"')
            + T(x, y, s, font, size, INK, anchor, f'stroke="{INK}" stroke-width="{size*0.1:.1f}" stroke-linejoin="round"')
            + T(x, y, s, font, size, f'url(#{grad})', anchor))

# ---------------- icons ----------------
PHONE_D = 'M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z'

def chat_icon(x, y, s=1.0, c=WHITE, dots=BLUE):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
            f'<path d="M-34,-26 h68 a14,14 0 0 1 14,14 v30 a14,14 0 0 1 -14,14 h-36 l-20,18 v-18 h-12 a14,14 0 0 1 -14,-14 v-30 a14,14 0 0 1 14,-14 z" fill="{c}"/>'
            f'<circle cx="-18" cy="3" r="6" fill="{dots}"/><circle cx="0" cy="3" r="6" fill="{dots}"/><circle cx="18" cy="3" r="6" fill="{dots}"/></g>')

def check(x, y, s=1.0, c=WHITE, w=9):
    return f'<path d="M{x-18*s:.1f},{y:.1f} l{12*s:.1f},{13*s:.1f} l{26*s:.1f},{-28*s:.1f}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'

def cal_icon(x, y, s=1.0, c=WHITE):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round">'
            f'<rect x="-20" y="-16" width="40" height="36" rx="6"/><path d="M-20,-4 H20 M-10,-24 v12 M10,-24 v12"/></g>')

# ---------------- persistent set: backdrop, VHS top band, neon floor, ticker ----------------
MEMPHIS = {}
def memphis_layout(i):
    if i in MEMPHIS: return MEMPHIS[i]
    rnd = random.Random(40 + i)
    spots = [(80, 300), (1000, 280), (80, 640), (1000, 700), (90, 1040), (990, 1080), (300, 250), (780, 250), (80, 860), (1000, 880), (540, 1170), (990, 1160), (90, 1160), (80, 520)]
    kinds = ['squig', 'tri', 'dots', 'ring', 'zig', 'squig', 'tri', 'ring', 'dots', 'zig', 'squig', 'ring', 'tri', 'zig']
    out = []
    for k, (x, y) in enumerate(spots):
        out.append((x + rnd.uniform(-20, 20), y + rnd.uniform(-20, 20), kinds[(k + i) % len(kinds)], rnd.uniform(0, 6.3), rnd.choice([0, 1, 2])))
    MEMPHIS[i] = out
    return out

ZONES = {0: [(600, 640, 900, 1200), (60, 700, 560, 1100), (60, 220, 1020, 620)],
         1: [(60, 220, 380, 480), (690, 240, 1030, 400), (40, 680, 1040, 1180), (150, 470, 930, 700)],
         2: [(250, 430, 850, 1110), (120, 230, 960, 350), (720, 410, 940, 630)],
         3: [(290, 230, 830, 1210), (10, 340, 290, 520), (840, 350, 1070, 590)],
         4: [(60, 190, 1020, 750), (100, 780, 980, 1060), (210, 1070, 1010, 1240)],
         5: [(140, 640, 400, 1200), (520, 290, 1040, 1110), (80, 230, 340, 400)],
         6: [(180, 220, 900, 480), (80, 540, 1000, 1060), (70, 1100, 460, 1200), (770, 1040, 990, 1260)]}

def clear_of(i, x, y, r=72):
    for x0, y0, x1, y1 in ZONES[i] + [(50, 1230, 1040, 1470), (0, 0, W, 200)]:
        if x + r > x0 and x - r < x1 and y + r > y0 and y - r < y1: return False
    return x - r > 0 and x + r < W

def memphis(i, t):
    cols = {0: [YEL, CYAN, WHITE], 1: [YEL, WHITE, MAG], 2: [CYAN, MAG, YEL], 3: [YEL, WHITE, MAG],
            4: [MAG, BLUE, WHITE], 5: [MAG, YEL, BLUE], 6: [YEL, CYAN, WHITE]}[i]
    g = []
    for x, y, kind, ph, ci in memphis_layout(i):
        if not clear_of(i, x, y): continue
        c = cols[ci]
        dx = 10 * math.sin(t * 1.1 + ph); dy = 12 * math.cos(t * 0.9 + ph); rot = 25 * math.sin(t * 0.7 + ph)
        if kind == 'squig':
            sh = f'<path d="M-50,0 q12,-22 25,0 t25,0 t25,0 t25,0" fill="none" stroke="{c}" stroke-width="10" stroke-linecap="round"/>'
        elif kind == 'tri':
            sh = f'<polygon points="0,-30 28,20 -28,20" fill="none" stroke="{c}" stroke-width="9" stroke-linejoin="round"/>'
        elif kind == 'dots':
            sh = ''.join(f'<circle cx="{-24 + 24*a}" cy="{-24 + 24*b}" r="6" fill="{c}"/>' for a in range(3) for b in range(3))
        elif kind == 'ring':
            sh = f'<circle r="24" fill="none" stroke="{c}" stroke-width="10"/>'
        else:
            sh = f'<path d="M-45,10 l15,-20 l15,20 l15,-20 l15,20 l15,-20 l15,20" fill="none" stroke="{c}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>'
        g.append(f'<g transform="translate({x+dx:.1f},{y+dy:.1f}) rotate({rot:.1f})" opacity="0.85">{sh}</g>')
    return ''.join(g)

def backdrop(i, t):
    a, b = BACKS[i]
    g = [f'<defs><linearGradient id="bg{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>'
         f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#bg{i})"/>']
    if i == 2:   # rotating light rays behind the product
        rot = t * 18
        rays = ''.join(f'<path d="M0,0 L{1400*math.cos(math.radians(a-5)):.0f},{1400*math.sin(math.radians(a-5)):.0f} L{1400*math.cos(math.radians(a+5)):.0f},{1400*math.sin(math.radians(a+5)):.0f} Z" fill="{YEL}" opacity="0.13"/>' for a in range(0, 360, 30))
        g.append(f'<g transform="translate(540,760) rotate({rot:.1f})">{rays}</g>')
    g.append(memphis(i, t))
    return ''.join(g)

def bulbs(y, t, n=17, step=3, speed=6):
    out = [f'<rect x="0" y="{y-18}" width="{W}" height="36" fill="{NIGHT}"/>']
    sh = int(t * speed)
    for k in range(n):
        x = 32 + k * (W - 64) / (n - 1)
        on = (k + sh) % step == 0
        if on:
            out.append(f'<circle cx="{x:.1f}" cy="{y}" r="17" fill="{YEL}" opacity="0.35"/>')
        out.append(f'<circle cx="{x:.1f}" cy="{y}" r="10" fill="{YEL if on else "#7A5A1E"}" stroke="{INK}" stroke-width="3"/>')
    return ''.join(out)

def top_band(t):
    g = [f'<rect x="0" y="0" width="{W}" height="150" fill="{INK}"/>']
    blink = (t % 1.0) < 0.6
    if blink:
        g.append(f'<polygon points="56,52 56,104 98,78" fill="{WHITE}"/>')
    g.append(T(116, 100, 'PLAY', 'IVT', 72, WHITE, 'start'))
    secs = int(t)
    tc = f'0:{secs // 60:02d}:{secs % 60:02d}'
    g.append(T(1024, 100, tc, 'IVT', 72, WHITE, 'end'))
    g.append(T(700, 100, 'SP', 'IVT', 72, CYAN, 'end'))
    # little rotating cassette reels in the middle of the band
    for cx in (470, 560):
        ang = (t * 240) % 360
        g.append(f'<g transform="translate({cx},76) rotate({ang:.0f})"><circle r="28" fill="none" stroke="{WHITE}" stroke-width="5"/>'
                 + ''.join(f'<rect x="-4" y="-26" width="8" height="14" fill="{WHITE}" transform="rotate({a})"/>' for a in (0, 120, 240)) + '</g>')
    g.append(bulbs(168, t))
    return ''.join(g)

TICK = ['ANSWERS AROUND THE CLOCK', 'NO MORE REPEAT QUESTIONS', 'ONLINE BOOKING', 'TEXT REMINDERS', 'THIRDHANDAI.COM']

def floor_and_ticker(t):
    g = []
    y0, y1 = 1470, 1786
    g.append(f'<defs><linearGradient id="flr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3A0F6B"/><stop offset="1" stop-color="{INK}"/></linearGradient></defs>'
             f'<rect x="0" y="{y0}" width="{W}" height="{y1-y0}" fill="url(#flr)"/>'
             f'<rect x="0" y="{y0-4}" width="{W}" height="8" fill="{MAG}"/><rect x="0" y="{y0-14}" width="{W}" height="10" fill="{MAG}" opacity="0.35"/>')
    vx, vy = 540, y0 - 260
    for k in range(-9, 10):
        bx = 540 + k * 150
        x_top = vx + (bx - vx) * (y0 - vy) / (y1 - vy)
        g.append(f'<line x1="{x_top:.1f}" y1="{y0}" x2="{bx:.1f}" y2="{y1}" stroke="{CYAN}" stroke-width="3" opacity="0.8"/>')
    n = 7
    for k in range(n):
        u = ((k + t * 1.4) % n) / n
        yy = y0 + (y1 - y0) * u ** 2.0
        g.append(f'<line x1="0" y1="{yy:.1f}" x2="{W}" y2="{yy:.1f}" stroke="{MAG}" stroke-width="{2 + 5*u:.1f}" opacity="{0.35 + 0.6*u:.2f}"/>')
    # neon sun sliver peeking at the horizon line, pulsing
    p = 0.75 + 0.25 * math.sin(t * 3)
    g.append(f'<g opacity="{p:.2f}"><rect x="420" y="{y0+8}" width="240" height="8" rx="4" fill="{YEL}"/><rect x="450" y="{y0+24}" width="180" height="6" rx="3" fill="{ORA}"/></g>')
    # ticker
    g.append(f'<rect x="0" y="1786" width="{W}" height="80" fill="{YEL}"/><rect x="0" y="1786" width="{W}" height="6" fill="{INK}"/>')
    size = 40; gap = 90
    items = []; x = 0
    for it in TICK:
        items.append((x, it)); x += tw(it, 'IMontBlackI', size) + gap
    wl = x
    off = -((t * 230) % wl)
    for rep in range(3):
        for ix, it in items:
            xx = off + rep * wl + ix
            if xx > W or xx + 900 < 0: continue
            g.append(T(f'{xx:.1f}', 1840, esc(it), 'IMontBlackI', size, INK, 'start'))
            sx = xx + tw(it, 'IMontBlackI', size) + gap / 2
            g.append(f'<polygon points="{star_pts(sx, 1826, 18)}" fill="{MAG}" stroke="{INK}" stroke-width="3"/>')
    g.append(bulbs(1893, t, step=2, speed=5))
    return ''.join(g)

def vhs_overlay(t, n):
    g = [f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#scan)"/>']
    by = (t * 300) % 2300 - 200
    rnd = random.Random(n // 2)
    band = ''.join(f'<rect x="{rnd.uniform(0, W):.0f}" y="{by + rnd.uniform(0, 30):.0f}" width="{rnd.uniform(40, 260):.0f}" height="3" fill="{WHITE}"/>' for _ in range(14))
    g.append(f'<rect x="0" y="{by:.0f}" width="{W}" height="34" fill="{WHITE}" opacity="0.06"/><g opacity="0.35">{band}</g>')
    return ''.join(g)

def glitch(n, k):
    rnd = random.Random(n * 7 + 3)
    out = []
    for _ in range(9):
        y = rnd.uniform(200, 1450); h = rnd.uniform(6, 40)
        c = rnd.choice([CYAN, MAG, WHITE, YEL])
        out.append(f'<rect x="0" y="{y:.0f}" width="{W}" height="{h:.0f}" fill="{c}" opacity="{0.45*k:.2f}"/>')
    return ''.join(out)

# ---------------- the owner (example salon owner) ----------------
def limb(pts, color, w=36):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return (f'<path d="{d}" stroke="{INK}" stroke-width="{w+11}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')

def hand(x, y):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="20" fill="{SKIN}" stroke="{INK}" stroke-width="5"/>'

def sleeve_arm(sh, el, hd):
    """Blazer sleeve from shoulder to wrist, then the hand."""
    wx, wy = lerp(el[0], hd[0], 0.82), lerp(el[1], hd[1], 0.82)
    return (limb((sh, el, (wx, wy)), BLAZER)
            + f'<path d="M{lerp(el[0], hd[0], 0.7):.1f},{lerp(el[1], hd[1], 0.7):.1f} L{wx:.1f},{wy:.1f}" stroke="{BLAZERD}" stroke-width="36" stroke-linecap="butt" opacity="0.5"/>'
            + hand(*hd))

def owner(x, y, s, t, pose='phone', face='smile'):
    """Origin at the base of the neck. Head top about -170, feet at +640 (legs about 0.43 of height)."""
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">']
    sway = 2 * math.sin(t * 2.2)
    # legs: straight-leg jeans and white sneakers
    for sgn in (-1, 1):
        g.append(f'<path d="M{sgn*4},282 L{sgn*74},282 L{sgn*62},606 L{sgn*14},606 Z" fill="{JEAN}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
                 f'<path d="M{sgn*38},300 L{sgn*38},590" stroke="#43649F" stroke-width="4" opacity="0.6"/>')
        sx0 = sgn * 10; sx1 = sgn * 84
        lo, hi = min(sx0, sx1), max(sx0, sx1)
        g.append(f'<path d="M{lo},606 L{hi},606 Q{hi+ (8 if sgn>0 else 0)},606 {hi+(8 if sgn>0 else 0)},626 L{hi+(8 if sgn>0 else 0)},640 L{lo-(8 if sgn<0 else 0)},640 L{lo-(8 if sgn<0 else 0)},626 Q{lo-(8 if sgn<0 else 0)},606 {lo},606 Z" fill="{WHITE}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
                 f'<rect x="{lo-(8 if sgn<0 else 0)}" y="630" width="{hi-lo+8}" height="10" fill="#D9D3E6"/>')
    g.append(f'<path d="M-76,250 L76,250 L76,300 L-76,300 Z" fill="{JEAN}" stroke="{INK}" stroke-width="6"/>'
             f'<rect x="-14" y="256" width="28" height="18" rx="4" fill="{YEL}" stroke="{INK}" stroke-width="4"/>')
    # white tee
    g.append(f'<path d="M-80,-2 C-96,8 -94,60 -86,130 L-76,262 L76,262 L86,130 C94,60 96,8 80,-2 Z" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>'
             f'<path d="M-24,-4 Q0,22 24,-4" fill="none" stroke="#D9D3E6" stroke-width="6"/>'
             f'<path d="M-30,2 Q0,52 30,2" fill="none" stroke="{YEL}" stroke-width="4"/><circle cx="0" cy="28" r="7" fill="{YEL}" stroke="{INK}" stroke-width="3"/>')
    # open blazer with lapels
    for sgn in (-1, 1):
        g.append(f'<path d="M{sgn*80},-4 C{sgn*104},8 {sgn*102},70 {sgn*96},140 L{sgn*92},300 L{sgn*34},300 L{sgn*30},150 L{sgn*22},6 Z" fill="{BLAZER}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
                 f'<path d="M{sgn*24},4 L{sgn*52},96 L{sgn*34},150" fill="none" stroke="{BLAZERD}" stroke-width="6" stroke-linejoin="round"/>'
                 f'<path d="M{sgn*60},200 h{sgn*26}" stroke="{BLAZERD}" stroke-width="6" stroke-linecap="round"/>')
    g.append(f'<circle cx="-40" cy="214" r="6" fill="{YEL}" stroke="{INK}" stroke-width="3"/>')
    # neck
    g.append(f'<rect x="-18" y="-30" width="36" height="32" fill="{SKIN}" stroke="{INK}" stroke-width="5"/>')
    # curly hair behind the head
    hc = [f'<ellipse cx="0" cy="-96" rx="96" ry="90" fill="{HAIR}"/>']
    for a in range(-210, 31, 20):
        r = math.radians(a)
        hc.append(f'<circle cx="{92*math.cos(r):.1f}" cy="{-96 + 86*math.sin(r):.1f}" r="30" fill="{HAIR}" stroke="{INK}" stroke-width="5"/>')
    hc.append(f'<ellipse cx="0" cy="-96" rx="90" ry="84" fill="{HAIR}"/>')
    g.append(''.join(hc))
    # head
    g.append(f'<ellipse cx="0" cy="-82" rx="58" ry="62" fill="{SKIN}" stroke="{INK}" stroke-width="6"/>')
    # gold hoop earrings
    g.append(f'<circle cx="-58" cy="-52" r="12" fill="none" stroke="{YEL}" stroke-width="5"/><circle cx="58" cy="-52" r="12" fill="none" stroke="{YEL}" stroke-width="5"/>')
    # front curls
    g.append(''.join(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{HAIR}"/>' for cx, cy, r in
                     ((-40, -132, 26), (-12, -142, 26), (18, -140, 26), (44, -128, 24), (-56, -110, 18), (58, -106, 16))))
    g.append(f'<path d="M-60,-112 Q-30,-160 0,-140 Q30,-160 62,-108" fill="none" stroke="#5A3A26" stroke-width="5" stroke-linecap="round"/>')
    # face
    blink = (t % 3.3) < 0.12
    if blink:
        g.append(f'<path d="M-30,-84 h18 M12,-84 h18" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>')
    else:
        g.append(f'<ellipse cx="-21" cy="-84" rx="7" ry="10" fill="{INK}"/><ellipse cx="21" cy="-84" rx="7" ry="10" fill="{INK}"/>'
                 f'<circle cx="-19" cy="-88" r="2.5" fill="{WHITE}"/><circle cx="23" cy="-88" r="2.5" fill="{WHITE}"/>')
    if face == 'worried':
        g.append(f'<path d="M-34,-104 l18,-8 M34,-104 l-18,-8" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
                 f'<path d="M-14,-40 Q0,-50 14,-40" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>')
    elif face == 'open':
        g.append(f'<path d="M-32,-106 q14,-8 22,0 M10,-106 q14,-8 22,0" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>'
                 f'<path d="M-16,-50 Q0,-22 16,-50 Z" fill="#7A1E3E" stroke="{INK}" stroke-width="4"/>')
    else:
        g.append(f'<path d="M-32,-106 q14,-8 22,0 M10,-106 q14,-8 22,0" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/>'
                 f'<path d="M-18,-48 Q0,-30 18,-48" stroke="#B0284F" stroke-width="6" fill="none" stroke-linecap="round"/>')
    g.append(f'<circle cx="-38" cy="-58" r="10" fill="#E8836A" opacity="0.55"/><circle cx="38" cy="-58" r="10" fill="#E8836A" opacity="0.55"/>')
    # arms
    if pose in ('phone', 'frazzled'):
        # right arm: phone at her ear, elbow out
        g.append(sleeve_arm((84, 22), (150, 62), (66, -58)))
        g.append(f'<g transform="rotate(14 70 -92)"><rect x="54" y="-136" width="36" height="66" rx="8" fill="{INK}"/><rect x="59" y="-130" width="26" height="46" rx="4" fill="{CYAN}"/></g>')
        g.append(hand(66, -58))
        if pose == 'phone':
            # left arm: palm-up shrug
            g.append(sleeve_arm((-84, 22), (-118, 140), (-196, 104)))
        else:
            # left hand pressed to the side of her head
            g.append(sleeve_arm((-84, 22), (-152, -34), (-74, -136)))
    elif pose == 'coffee':
        g.append(sleeve_arm((-84, 22), (-150, 138), (-84, 232)))
        g.append(sleeve_arm((84, 22), (128, 146), (54, 112)))
        g.append(f'<rect x="20" y="62" width="58" height="66" rx="10" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
                 f'<path d="M78,76 q24,0 24,20 q0,20 -24,20" fill="none" stroke="{INK}" stroke-width="7"/>'
                 f'<rect x="20" y="62" width="58" height="12" fill="{MAG}"/><rect x="20" y="62" width="58" height="66" rx="10" fill="none" stroke="{INK}" stroke-width="5"/>')
        g.append(hand(54, 112))
        for k in range(2):
            ph = ((t / 1.5) + k / 2) % 1
            o = 0.8 * math.sin(ph * math.pi)
            sx = 38 + k * 22; sy = 48 - ph * 70
            g.append(f'<path d="M{sx},{sy:.1f} q10,-12 0,-24 q-10,-12 0,-24" stroke="{WHITE}" stroke-width="7" fill="none" stroke-linecap="round" opacity="{o:.2f}"/>')
    g.append('</g>')
    return ''.join(g)

# ---------------- bubbles, phone, caption ----------------
def qbubble(x, y, text, fill, lt, at, t, tail='right', size=38, ph=0.0):
    k = pop(lt, at, 0.3)
    if k <= 0: return ''
    w = tw(text, 'IMontXB', size) + 64; h = 84
    jig = 3 * math.sin(t * 7 + ph)
    sc = back(k)
    tx = w / 2 - 40 if tail == 'right' else -w / 2 + 40
    tl = (f'<path d="M{tx-16:.1f},{h/2-6} L{tx + (30 if tail=="right" else -30):.1f},{h/2+30} L{tx+16:.1f},{h/2-6} Z" fill="{fill}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
          f'<rect x="{tx-14:.1f}" y="{h/2-14}" width="28" height="12" fill="{fill}"/>')
    return (f'<g transform="translate({x:.1f},{y+jig:.1f}) scale({sc:.3f})" opacity="{k:.2f}">'
            f'<rect x="{-w/2+7:.1f}" y="{-h/2+9}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{INK}" opacity="0.3"/>'
            + tl + f'<rect x="{-w/2:.1f}" y="{-h/2}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{fill}" stroke="{INK}" stroke-width="5"/>'
            + f'<rect x="{tx-14:.1f}" y="{h/2-14}" width="28" height="11" fill="{fill}"/>'
            + T(0, 13, esc(text), 'IMontXB', size, INK) + '</g>')

def wrap(text, font, size, maxw):
    words = text.split(); lines = []; cur = ''
    for w_ in words:
        cand = (cur + ' ' + w_).strip()
        if tw(cand, font, size) <= maxw: cur = cand
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def chat_msg(x0, x1, y, text, side, k, size=34):
    """Chat message inside a screen spanning x0..x1. Returns (svg, height)."""
    lines = wrap(text, 'IMontBold', size, (x1 - x0) * 0.8)
    lh = size + 10
    bw = max(tw(l, 'IMontBold', size) for l in lines) + 48
    bh = lh * len(lines) + 34
    if side == 'bot':
        bx = x0 + 20; fill, col = BLUE, WHITE
    else:
        bx = x1 - 20 - bw; fill, col = '#E4DEF0', INK
    o = k
    dy = 24 * (1 - k)
    txt = ''.join(T(f'{bx + 24:.1f}', f'{y + dy + 17 + size*0.82 + i*lh:.1f}', esc(l), 'IMontBold', size, col, 'start') for i, l in enumerate(lines))
    return (f'<g opacity="{o:.2f}"><rect x="{bx:.1f}" y="{y+dy:.1f}" width="{bw:.1f}" height="{bh}" rx="26" fill="{fill}"/>' + txt + '</g>', bh)

def typing(x, y, t):
    out = [f'<rect x="{x}" y="{y}" width="120" height="64" rx="26" fill="{BLUE}"/>']
    for k in range(3):
        o = 0.4 + 0.6 * abs(math.sin(t * 6 + k * 0.9))
        out.append(f'<circle cx="{x + 32 + k*28}" cy="{y + 32}" r="9" fill="{WHITE}" opacity="{o:.2f}"/>')
    return ''.join(out)

def caption(lines, lt):
    size = 52; lh = 68
    for ln in lines:
        wl = sum(tw(s, 'IMontBlackI', size) for s, _ in ln)
        assert wl <= 800, (ln, wl)
    bh = 60 + lh * len(lines)
    o = ease((lt - 0.15) / 0.4)
    bx, bw = 70, 940
    y0 = 1262 + (180 - bh) / 2 + 30 * (1 - o)
    txt = []
    for i, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{MAGD if hl else INK}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 70 + i*lh:.1f}" font-family="IMontBlackI" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    cy = y0 + bh / 2
    box = f'transform="translate(540,{cy:.1f}) skewX(-8) translate(-540,{-cy:.1f})"'
    return (f'<g opacity="{o:.2f}"><g {box}><rect x="{bx+12}" y="{y0+12:.1f}" width="{bw}" height="{bh}" rx="12" fill="{MAG}"/>'
            f'<rect x="{bx}" y="{y0:.1f}" width="{bw}" height="{bh}" rx="12" fill="{YEL}" stroke="{INK}" stroke-width="6"/>'
            f'<rect x="{bx+16}" y="{y0+12:.1f}" width="{bw-32}" height="8" rx="4" fill="{WHITE}" opacity="0.7"/></g>'
            + ''.join(txt) + '</g>')

def sparkle(x, y, r, t, ph=0, c=WHITE):
    k = 0.6 + 0.4 * math.sin(t * 5 + ph); rr = r * k
    return (f'<path d="M{x},{y-rr:.1f} Q{x},{y} {x+rr:.1f},{y} Q{x},{y} {x},{y+rr:.1f} Q{x},{y} {x-rr:.1f},{y} Q{x},{y} {x},{y-rr:.1f} Z" fill="{c}"/>')

def ring_lines(x, y, t, c=WHITE):
    o = 0.4 + 0.6 * abs(math.sin(t * 9))
    return (f'<g opacity="{o:.2f}" stroke="{c}" stroke-width="7" fill="none" stroke-linecap="round">'
            f'<path d="M{x},{y-40} a40,40 0 0 1 0,80 M{x+22},{y-66} a66,66 0 0 1 0,132"/></g>')

def label(x, y, text, color=WHITE, size=30, bg=None):
    if bg:
        w = tw(text, 'IMontBold', size) + 36
        return (f'<rect x="{x-w/2:.1f}" y="{y-size*0.85-8:.1f}" width="{w:.1f}" height="{size+20}" rx="{(size+20)/2}" fill="{bg}"/>'
                + T(x, y, esc(text), 'IMontBold', size, color))
    return T(x, y, esc(text), 'IMontBold', size, color)

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    k1, k2, k3 = pop(lt, 0.0, 0.35), pop(lt, 0.15, 0.45), pop(lt, 0.35, 0.4)
    g.append(f'<g opacity="{k1:.2f}">' + T(540, 300 - 20 * (1 - k1), 'ARE YOU', 'IBungee', 76, YEL, extra=f'stroke="{INK}" stroke-width="3"') + '</g>')
    sc = back(k2)
    g.append(f'<g opacity="{k2:.2f}" transform="translate(540,505) scale({sc:.3f})">' + chrome(0, 0, 'TIRED', 'IMontBlackI', 220) + '</g>')
    g.append(f'<g opacity="{k3:.2f}">' + T(540, 600, 'of the same questions?', 'IMontXBI', 62, WHITE, extra=f'stroke="{INK}" stroke-width="2"') + '</g>')
    g.append(owner(745, 760, 0.56, t, 'phone', 'worried'))
    g.append(ring_lines(745 + 0.56 * 200, 760 - 0.56 * 96, t))
    g.append(qbubble(300, 760, 'Open Sunday?', WHITE, lt, 0.55, t, ph=0))
    g.append(qbubble(290, 900, 'How much?', CYAN, lt, 0.85, t, ph=1.3))
    g.append(qbubble(320, 1040, 'Walk-ins okay?', YEL, lt, 1.15, t, ph=2.2))
    g.append(f'<g opacity="{pop(lt, 1.2):.2f}">' + label(745, 1160, 'example salon owner', WHITE, 30, INK) + '</g>')
    g.append(caption([cap('Same questions,'), cap('*all day long*.')], lt))
    return ''.join(g)

def scene2(lt, t):
    gray = []
    # night window with moon and stars, and a digital clock
    gray.append(f'<rect x="70" y="230" width="300" height="240" rx="14" fill="#0E1A3A" stroke="{INK}" stroke-width="8"/>'
                f'<path d="M220,230 V470 M70,350 H370" stroke="{INK}" stroke-width="8"/>'
                f'<circle cx="300" cy="290" r="30" fill="#FFF4C2"/><circle cx="314" cy="280" r="26" fill="#0E1A3A"/>'
                + ''.join(sparkle(sx, sy, 10, t, ph) for sx, sy, ph in ((120, 280, 0), (160, 410, 1.5), (300, 420, 2.7), (260, 380, 0.8))))
    colon = ':' if (t % 1) < 0.6 else ' '
    gray.append(f'<rect x="700" y="250" width="320" height="140" rx="20" fill="{INK}" stroke="#3C3C3C" stroke-width="6"/>'
                + T(860, 344, f'11{colon}42 PM', 'IVT', 96, '#FF5A5A', extra='xml:space="preserve"'))
    gray.append(owner(560, 800, 0.52, t, 'frazzled', 'worried'))
    qs = [(250, 760, 'Open Sunday?', 0.1), (840, 740, 'Prices?', 0.4), (230, 880, 'Do you do color?', 0.7),
          (850, 880, 'Hours?', 1.0), (240, 1000, 'Walk-ins?', 1.3), (840, 1020, 'Open Sunday??', 1.6),
          (300, 1120, 'Still open?', 1.9)]
    for i, (x, y, q, at) in enumerate(qs):
        gray.append(qbubble(x, y, q, WHITE, lt, at, t, 'right' if x < 540 else 'left', 34, i))
    gray.append(caption([cap('Still answering'), cap('at *11:42 PM*?')], lt))
    # color stamp on top of the black-and-white scene
    sk = pop(lt, 2.0, 0.3)
    col = ''
    if sk > 0:
        sc = 1.6 - 0.6 * ease((lt - 2.0) / 0.25)
        l1, l2 = "There's got to be", 'a better way!'
        size = 58
        wmax = max(tw(l1, 'IMontBlackI', size), tw(l2, 'IMontBlackI', size)) + 90
        col = (f'<g opacity="{sk:.2f}" transform="translate(540,580) rotate(-6) scale({sc:.3f})">'
               f'<rect x="{-wmax/2+10:.1f}" y="-86" width="{wmax:.1f}" height="172" rx="16" fill="{INK}" opacity="0.4"/>'
               f'<rect x="{-wmax/2:.1f}" y="-96" width="{wmax:.1f}" height="172" rx="16" fill="#E8262B" stroke="{WHITE}" stroke-width="8"/>'
               + T(0, -22, esc(l1), 'IMontBlackI', size, WHITE) + T(0, 46, esc(l2), 'IMontBlackI', size, YEL) + '</g>')
    return ('GRAY', ''.join(gray), col)

def product_box(cx, cy, s, t):
    w, h, d = 420, 480, 90
    g = [f'<g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">']
    x0, y0 = -w / 2, -h / 2
    g.append(f'<ellipse cx="{d/2}" cy="{h/2+40}" rx="{w*0.62}" ry="34" fill="{INK}" opacity="0.4"/>')
    g.append(f'<path d="M{x0},{y0} L{x0+d},{y0-d*0.7} L{x0+w+d},{y0-d*0.7} L{x0+w},{y0} Z" fill="#6FA6EE" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    g.append(f'<path d="M{x0+w},{y0} L{x0+w+d},{y0-d*0.7} L{x0+w+d},{y0+h-d*0.7} L{x0+w},{y0+h} Z" fill="{BLUED}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    g.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="{BLUE}" stroke="{INK}" stroke-width="7"/>')
    g.append(f'<rect x="{x0}" y="{y0+h-70}" width="{w}" height="70" fill="{MAG}" stroke="{INK}" stroke-width="7"/>')
    g.append(chat_icon(0, y0 + 90, 1.35))
    g.append(T(0, y0 + 255, '24/7', 'IBungee', 116, YEL, extra=f'stroke="{INK}" stroke-width="4"'))
    g.append(T(0, y0 + 320, 'Website Chat', 'IMontBlack', 48, WHITE))
    g.append(T(0, y0 + 372, 'Assistant', 'IMontBlack', 48, WHITE))
    g.append(T(0, y0 + h - 22, 'for your website', 'IMontXB', 32, WHITE))
    assert tw('Website Chat', 'IMontBlack', 48) < w - 50 and tw('for your website', 'IMontXB', 32) < w - 40
    g.append('</g>')
    return ''.join(g)

def scene3(lt, t):
    g = []
    k1 = pop(lt, 0.0, 0.35)
    g.append(f'<g opacity="{k1:.2f}" transform="translate(540,{318 - 30*(1-k1):.1f})">' + chrome(0, 0, 'INTRODUCING', 'IBungee', 104, grad='chromeY') + '</g>')
    bk = clamp((lt - 0.25) / 0.55)
    sc = back(bk) * (1 + 0.02 * math.sin(t * 3))
    spin = 18 * (1 - ease(bk))
    if bk > 0:
        g.append(f'<g transform="rotate({spin:.1f} 540 790)" opacity="{min(1, bk*3):.2f}">' + product_box(530, 800, 0.95 * sc, t) + '</g>')
    nk = pop(lt, 0.9, 0.3)
    if nk > 0:
        g.append(f'<g opacity="{nk:.2f}" transform="translate(830,520) rotate({t*40 % 360:.1f})">' + burst(0, 0, 96, 74, 14, 0, YEL) + '</g>')
        g.append(f'<g opacity="{nk:.2f}" transform="translate(830,520) rotate(-12)">' + T(0, 14, 'NEW!', 'IBungee', 40, INK) + '</g>')
        assert tw('NEW!', 'IBungee', 40) < 140
    for sx, sy, r, ph in ((180, 560, 26, 0), (930, 860, 30, 1.4), (170, 1030, 20, 2.5), (900, 1120, 18, 0.7), (230, 760, 16, 3.3)):
        g.append(sparkle(sx, sy, r, t, ph, YEL))
    g.append(caption([cap('A *chat assistant*'), cap('for your website.')], lt))
    return ''.join(g)

def phone_chat(px, py, pw, ph, lt, t, msgs, header=('Shear Magic', 'example salon')):
    g = [f'<rect x="{px+12}" y="{py+16}" width="{pw}" height="{ph}" rx="58" fill="{INK}" opacity="0.35"/>',
         f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="58" fill="{INK}"/>']
    sx, sy, sw, sh = px + 18, py + 18, pw - 36, ph - 36
    g.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="42" fill="{CHATBG}"/>')
    g.append(f'<path d="M{sx},{sy+42} a42,42 0 0 1 42,-42 h{sw-84} a42,42 0 0 1 42,42 v118 h{-sw} z" fill="{BLUE}"/>')
    g.append(f'<circle cx="{sx+70}" cy="{sy+90}" r="40" fill="{WHITE}"/>' + chat_icon(sx + 70, sy + 88, 0.62, BLUE, WHITE))
    g.append(T(sx + 128, sy + 82, header[0], 'IMontXB', 38, WHITE, 'start'))
    g.append(T(sx + 128, sy + 124, header[1], 'IMontBold', 30, '#D6E6FB', 'start'))
    g.append(f'<rect x="{sx+sw-150}" y="{sy+16}" width="68" height="0" fill="none"/>')
    y = sy + 196
    for kind, text, at in msgs:
        if kind == 'typing':
            if at[0] <= lt < at[1]:
                g.append(typing(sx + 20, y, t))
            continue
        if lt < at: continue
        k = pop(lt, at, 0.3)
        svg, bh = chat_msg(sx, sx + sw, y, text, kind, k)
        g.append(svg); y += bh + 18
    assert y < sy + sh - 100, y
    # input bar
    g.append(f'<rect x="{sx+18}" y="{sy+sh-96}" width="{sw-36}" height="74" rx="37" fill="{WHITE}" stroke="#CFC8DE" stroke-width="3"/>'
             + T(sx + 50, sy + sh - 48, 'Type a message', 'IMontBold', 30, '#8A84A0', 'start')
             + f'<circle cx="{sx+sw-58}" cy="{sy+sh-59}" r="26" fill="{BLUE}"/>'
             + f'<path d="M{sx+sw-70},{sy+sh-70} l26,11 l-26,11 z" fill="{WHITE}"/>')
    g.append(f'<rect x="{px+pw/2-55}" y="{py+28}" width="110" height="20" rx="10" fill="{INK}" opacity="0"/>')
    return ''.join(g)

def scene4(lt, t):
    g = []
    k = ease(lt / 0.45)
    px, py, pw, ph = 300, 240 + 900 * (1 - k), 520, 960
    msgs = [('user', 'Are you open Sunday?', 0.3), ('typing', '', (0.6, 0.9)), ('bot', 'Yes! Sundays 10 to 4.', 0.9),
            ('user', 'How much for a cut?', 1.4), ('typing', '', (1.7, 2.0)), ('bot', 'Cuts start at $35.', 2.0),
            ('user', 'Walk-ins okay?', 2.5), ('typing', '', (2.8, 3.1)), ('bot', 'Yes! Come on in.', 3.1)]
    g.append(phone_chat(px, py, pw, ph, lt, t, msgs))
    # clock badge on the left
    ck = pop(lt, 0.2, 0.35)
    colon = ':' if (t % 1) < 0.6 else ' '
    g.append(f'<g opacity="{ck:.2f}" transform="translate(150,{430 - 20*(1-ck):.1f}) rotate(-6)">'
             f'<rect x="-128" y="-74" width="256" height="148" rx="22" fill="{INK}" stroke="{YEL}" stroke-width="6"/>'
             + T(0, 4, f'11{colon}42', 'IVT', 92, '#FF5A5A', extra='xml:space="preserve"') + T(0, 52, 'PM', 'IVT', 52, '#FF5A5A') + '</g>')
    assert tw('11:42', 'IVT', 92) < 230
    # spinning 24/7 burst on the right
    bk = pop(lt, 0.5, 0.35)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(955,470) rotate({(t*30)%360:.1f})">' + burst(0, 0, 104, 84, 16, 0, MAG) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(955, 489, '24/7', 'IBungee', 50, WHITE, extra=f'stroke="{INK}" stroke-width="3"') + '</g>')
    assert tw('24/7', 'IBungee', 50) < 150
    g.append(f'<g opacity="{pop(lt, 1.2):.2f}">' + sparkle(150, 760, 26, t, 0, YEL) + sparkle(940, 820, 22, t, 1.7, YEL) + sparkle(160, 1060, 18, t, 2.6, WHITE) + '</g>')
    g.append(caption([cap('It answers *in seconds*,'), cap("using what's on your site.")], lt))
    return ''.join(g)

def scene5(lt, t):
    g = []
    # "But wait... there's more!" burst
    k = clamp(lt / 0.35)
    sc = back(k)
    wob = 2.5 * math.sin(t * 5)
    g.append(f'<g transform="translate(540,470) rotate({wob:.2f}) scale({sc:.3f})" opacity="{min(1, k*3):.2f}">'
             + burst(0, 0, 270, 225, 24, 0, MAG, sx=1.75, sw=8)
             + T(0, -50, 'BUT WAIT...', 'IBungee', 64, YEL, extra=f'stroke="{INK}" stroke-width="3"')
             + chrome(0, 66, "THERE'S MORE!", 'IMontBlackI', 78) + '</g>')
    assert tw("THERE'S MORE!", 'IMontBlackI', 78) < 2 * 225 * 1.75 * 0.88
    # booking page card
    ck = pop(lt, 0.7, 0.4)
    cx0, cy0, cw, chh = 110, 790 + 60 * (1 - ck), 860, 250
    g.append(f'<g opacity="{ck:.2f}"><rect x="{cx0+10}" y="{cy0+12:.1f}" width="{cw}" height="{chh}" rx="30" fill="{INK}" opacity="0.3"/>'
             f'<rect x="{cx0}" y="{cy0:.1f}" width="{cw}" height="{chh}" rx="30" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>'
             f'<path d="M{cx0},{cy0+30:.1f} a30,30 0 0 1 30,-30 h{cw-60} a30,30 0 0 1 30,30 v42 h{-cw} z" fill="{GREEN}"/>'
             + cal_icon(cx0 + 46, cy0 + 38, 0.9) + T(cx0 + 84, cy0 + 50, 'Book online', 'IMontXB', 34, WHITE, 'start')
             + T(cx0 + cw - 30, cy0 + 50, 'example', 'IMontBold', 30, '#CFEBDD', 'end'))
    slots = ['9:00', '10:30', '1:15', '3:45']
    pick = lt > 1.4
    for i, sl in enumerate(slots):
        bx = cx0 + 36 + i * 204; by = cy0 + 104
        on = pick and i == 1
        g.append(f'<rect x="{bx}" y="{by:.1f}" width="180" height="76" rx="38" fill="{GREEN if on else CHATBG}" stroke="{GREEN}" stroke-width="5"/>'
                 + T(bx + 90, by + 50, sl, 'IMontXB', 36, WHITE if on else INK))
    g.append(T(cx0 + cw / 2, cy0 + 226, 'Sun Jan 10', 'IMontBold', 32, GREY))
    if pick:
        r = 20 + 80 * clamp((lt - 1.4) / 0.4)
        g.append(f'<circle cx="{cx0+36+204+90}" cy="{cy0+142:.1f}" r="{r:.1f}" fill="none" stroke="{GREEN}" stroke-width="6" opacity="{1-clamp((lt-1.4)/0.4):.2f}"/>')
    g.append('</g>')
    # text reminder
    rk = pop(lt, 1.9, 0.4)
    if rk > 0:
        rx, ry, rw, rh = 220, 1078 + 40 * (1 - rk), 640, 150
        g.append(f'<g opacity="{rk:.2f}"><rect x="{rx+8}" y="{ry+10:.1f}" width="{rw}" height="{rh}" rx="28" fill="{INK}" opacity="0.3"/>'
                 f'<rect x="{rx}" y="{ry:.1f}" width="{rw}" height="{rh}" rx="28" fill="{INK}" stroke="{WHITE}" stroke-width="5"/>'
                 f'<circle cx="{rx+64}" cy="{ry+75:.1f}" r="38" fill="{GREEN}"/>' + chat_icon(rx + 64, ry + 73, 0.55, WHITE, GREEN)
                 + T(rx + 122, ry + 62, 'Reminder: haircut', 'IMontXB', 34, WHITE, 'start')
                 + T(rx + 122, ry + 108, 'tomorrow at 10:30 AM', 'IMontBold', 32, '#CFC8DE', 'start') + '</g>')
        assert tw('tomorrow at 10:30 AM', 'IMontBold', 32) < rw - 150
        sh = 4 * math.sin(t * 40) if lt < 2.6 else 0
        g.append(f'<g opacity="{rk:.2f}" transform="translate({sh:.1f},0)">' + ring_lines(rx + rw + 26, ry + 75, t, INK) + '</g>')
    g.append(caption([cap('Plus *online booking*'), cap('and *text reminders*.')], lt))
    return ''.join(g)

def scene6(lt, t):
    g = []
    g.append(owner(270, 760, 0.56, t, 'coffee', 'smile'))
    g.append(label(270, 1160, 'example salon owner', WHITE, 30, INK))
    # week board
    bx, by, bw, bh = 530, 300, 500, 800
    k = ease(lt / 0.4)
    g.append(f'<g transform="translate({60*(1-k):.1f},0)" opacity="{k:.2f}">'
             f'<rect x="{bx+10}" y="{by+12}" width="{bw}" height="{bh}" rx="30" fill="{INK}" opacity="0.3"/>'
             f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="30" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>'
             f'<path d="M{bx},{by+30} a30,30 0 0 1 30,-30 h{bw-60} a30,30 0 0 1 30,30 v80 h{-bw} z" fill="{MAG}"/>'
             + T(bx + bw / 2, by + 70, 'Booked overnight', 'IMontBlack', 40, WHITE))
    assert tw('Booked overnight', 'IMontBlack', 40) < bw - 40
    rows = [('Sun', '10:30 AM'), ('Mon', '9:00 AM'), ('Tue', '1:15 PM'), ('Wed', '3:45 PM'), ('Thu', '11:00 AM')]
    for i, (d, tm) in enumerate(rows):
        ry = by + 150 + i * 124
        on = lt > 0.6 + i * 0.4
        fk = pop(lt, 0.6 + i * 0.4, 0.25)
        g.append(f'<rect x="{bx+24}" y="{ry}" width="{bw-48}" height="100" rx="20" fill="{CHATBG}"/>'
                 + T(bx + 50, ry + 62, d, 'IMontBlack', 36, INK, 'start') + T(bx + 166, ry + 62, tm, 'IMontBold', 34, GREY, 'start'))
        if on:
            g.append(f'<g opacity="{fk:.2f}" transform="translate({bx+bw-100},{ry+50}) scale({back(fk):.3f})">'
                     f'<circle r="34" fill="{GREEN}"/>' + check(0, 2, 0.9, WHITE, 8) + '</g>')
    g.append(T(bx + bw / 2, by + bh - 30, 'example week', 'IMontBold', 30, GREY))
    g.append('</g>')
    # moon and zzz drifting in the top left
    g.append(f'<circle cx="140" cy="320" r="46" fill="#FFF4C2"/><circle cx="162" cy="304" r="40" fill="url(#bg5)"/>')
    for kk in range(3):
        ph = ((t / 2.4) + kk / 3) % 1
        g.append(f'<g opacity="{math.sin(ph*math.pi):.2f}">' + T(f'{230 + ph*80:.1f}', f'{360 - ph*120:.1f}', 'z', 'IBungee', 40 + kk * 6, BLUE) + '</g>')
    g.append(caption([cap('You get your'), cap('*evenings back*.')], lt))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    k = ease(lt / 0.45)
    lw = 680; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{250 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.2, 0.4)
    g.append(f'<g opacity="{hk:.2f}">' + chrome(540, 640, 'Want one', 'IMontBlackI', 100) + chrome(540, 752, 'on your site?', 'IMontBlackI', 100) + '</g>')
    assert tw('on your site?', 'IMontBlackI', 100) < 960
    bk = pop(lt, 0.5, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,900) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-300" y="-62" width="600" height="124" rx="62" fill="{MAG}" transform="translate(8,12)"/>'
             f'<rect x="-300" y="-62" width="600" height="124" rx="62" fill="{YEL}" stroke="{INK}" stroke-width="6"/>'
             + T(0, 20, 'Send me a DM', 'IMontBlack', 56, INK) + '</g>')
    assert tw('Send me a DM', 'IMontBlack', 56) < 540
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1040, 'thirdhandai.com', 'IMontXB', 44, WHITE) + '</g>')
    # little chat bubble and 24/7 burst
    ck = pop(lt, 0.9, 0.35)
    msg = 'Hi! How can I help?'
    mw = tw(msg, 'IMontBold', 34) + 48
    g.append(f'<g opacity="{ck:.2f}" transform="translate(0,{20*(1-ck):.1f})"><rect x="80" y="1110" width="{mw:.1f}" height="80" rx="30" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
             + T(104, 1163, msg, 'IMontBold', 34, BLUED, 'start') + '</g>')
    g.append(f'<g opacity="{ck:.2f}" transform="translate(880,1150) rotate({(t*30)%360:.1f})">' + burst(0, 0, 92, 72, 14, 0, MAG) + '</g>')
    g.append(f'<g opacity="{ck:.2f}">' + T(880, 1167, '24/7', 'IBungee', 44, WHITE, extra=f'stroke="{INK}" stroke-width="3"') + '</g>')
    assert tw('24/7', 'IBungee', 44) < 135 and 80 + mw < 780
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

DEFS = ('<defs>'
        '<pattern id="scan" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="2" fill="#000000" opacity="0.13"/></pattern>'
        '<linearGradient id="chrome" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="0.45" stop-color="#9FDBFF"/>'
        '<stop offset="0.5" stop-color="#3B1A6B"/><stop offset="0.56" stop-color="#FF7AC8"/><stop offset="1" stop-color="#FFE6F4"/></linearGradient>'
        '<linearGradient id="chromeY" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFBE0"/><stop offset="0.45" stop-color="#FFE14D"/>'
        '<stop offset="0.5" stop-color="#C2006B"/><stop offset="0.56" stop-color="#FF8A3D"/><stop offset="1" stop-color="#FFE14D"/></linearGradient>'
        '<filter id="gray" x="0" y="0" width="1" height="1"><feColorMatrix type="saturate" values="0"/></filter>'
        '</defs>')

def scene_layers(i, lt, t):
    """Returns (backdrop+content svg). Scene 2 is drawn in black and white except its stamp."""
    r = SCENE_FN[i](lt, t)
    if isinstance(r, tuple):
        _, gray, col = r
        return f'<g filter="url(#gray)">{backdrop(i, t)}{gray}</g>{col}'
    return backdrop(i, t) + r

TNOW = [9.0]
_cap_orig = caption
def caption(*a, **k):
    s = _cap_orig(*a, **k)
    g = max(0.0, min(1.0, (TNOW[0] - 0.7) / 0.3))
    return s if g >= 1.0 else (f'<g opacity="{g:.3f}">' + s + '</g>' if g > 0 else '')
def frame_svg(t, n=0):
    t_real = t
    TNOW[0] = t_real
    S1 = SCENES[0][1]
    OFF = float(os.environ.get('OFF', '1.0'))
    t2 = t_real if t_real >= S1 else OFF + t_real * (S1 - OFF) / S1
    return _frame_svg_orig(t2, n)
def _frame_svg_orig(t, n=0):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    if i > 0 and a < 1:
        parts.append(scene_layers(i - 1, t - SCENES[i - 1][0], t))
        parts.append(f'<g opacity="{a:.3f}">{scene_layers(i, t - s, t)}</g>')
    else:
        parts.append(scene_layers(i, t - s, t))
    parts.append(floor_and_ticker(t))
    parts.append(top_band(t))
    parts.append(vhs_overlay(t, n))
    if i > 0 and t - s < 0.2:
        parts.append(glitch(n, 1 - (t - s) / 0.2))
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    out = os.path.join(HERE, 'frames', f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t, n).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return n

if __name__ == '__main__':
    os.makedirs(os.path.join(HERE, 'frames'), exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        outdir = os.environ.get('STILLDIR', HERE)
        for tt in [float(x) for x in sys.argv[2:]]:
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=frame_svg(tt, int(tt * FPS)).encode(), check=True)
        sys.exit()
    N = int(round(DUR * FPS))
    with Pool(os.cpu_count() or 4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
