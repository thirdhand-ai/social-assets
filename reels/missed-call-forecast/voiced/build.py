#!/usr/bin/env python3
"""Third Hand AI reel: "Today's forecast: missed calls" (local TV weather broadcast).
One SVG per video frame -> rsvg-convert -> PNG frames -> ffmpeg (see make.sh)."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people import figure, FORECASTER, PAINTER, CALLER

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMES = os.environ.get('FRAMES_DIR', os.path.join(HERE, 'frames'))

NAVY = '#0E2350'; INK = '#1B1F33'; YELLOW = '#FFD23F'; RED = '#E63946'
BLUE = '#2A73D9'; GREEN = '#1A845C'; WHITE = '#FFFFFF'; CREAM = '#FFF8E7'
GREY = '#5F5C58'; LIGHT = '#F4F3F1'

SCENES = [(0.0, 4.9), (4.9, 8.89), (8.89, 11.71), (11.71, 14.48), (14.48, 17.34), (17.34, 23.85), (23.85, 28.85)]
DUR = SCENES[-1][1]
FADE = 0.35

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def ease(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def lerp(a, b, k): return a + (b - a) * k
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'
def hexmix(c1, c2, k):
    a = [int(c1[i:i+2], 16) for i in (1, 3, 5)]; b = [int(c2[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(round(lerp(x, y, k))) for x, y in zip(a, b))

# ---------------- icons ----------------
HANDSET = ('M-9,-17 C-15,-17 -19,-12 -18,-5 C-15,10 -5,21 9,24 C16,25 20,21 20,15 L18,9 C17,6 14,5 11,6 '
           'L6,8 C1,5 -3,0 -5,-6 L-3,-11 C-2,-14 -4,-17 -7,-17 Z')

def handset(x, y, s=1.0, fill=WHITE, rot=0):
    return f'<path d="{HANDSET}" transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({s:.2f})" fill="{fill}"/>'

def cloud(x, y, s=1.0, fill=WHITE, op=1.0):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.2f})" opacity="{op:.2f}" fill="{fill}">'
            '<circle cx="-48" cy="6" r="34"/><circle cx="-8" cy="-18" r="46"/><circle cx="40" cy="-2" r="38"/>'
            '<circle cx="70" cy="16" r="26"/><rect x="-80" y="6" width="176" height="36" rx="18"/></g>')

def bolt(x, y, s=1.0, fill=YELLOW, op=1.0):
    return (f'<path d="M6,-40 L-18,4 L-2,4 L-10,40 L18,-6 L2,-6 Z" transform="translate({x:.1f},{y:.1f}) scale({s:.2f})" '
            f'fill="{fill}" stroke="{INK}" stroke-width="{3/s:.1f}" stroke-linejoin="round" opacity="{op:.2f}"/>')

def sun(x, y, r, t, op=1.0, face=False):
    rays = ''.join(
        f'<rect x="{-7}" y="{-r-34}" width="14" height="26" rx="7" fill="{YELLOW}" transform="rotate({i*30 + t*25:.1f})"/>' for i in range(12))
    f = ''
    if face:
        f = (f'<circle cx="{-r*0.3:.1f}" cy="{-r*0.12:.1f}" r="{r*0.09:.1f}" fill="{INK}"/><circle cx="{r*0.3:.1f}" cy="{-r*0.12:.1f}" r="{r*0.09:.1f}" fill="{INK}"/>'
             f'<path d="M{-r*0.35:.1f},{r*0.2:.1f} Q0,{r*0.55:.1f} {r*0.35:.1f},{r*0.2:.1f}" stroke="{INK}" stroke-width="{max(4, r*0.08):.1f}" fill="none" stroke-linecap="round"/>')
    return (f'<g transform="translate({x:.1f},{y:.1f})" opacity="{op:.2f}">{rays}'
            f'<circle r="{r}" fill="{YELLOW}" stroke="#F4A100" stroke-width="5"/>{f}</g>')

def moon(x, y, r, op=1.0):
    return (f'<g transform="translate({x:.1f},{y:.1f})" opacity="{op:.2f}"><circle r="{r}" fill="#F7F1D2"/>'
            f'<circle cx="{r*0.45:.1f}" cy="{-r*0.25:.1f}" r="{r*0.9:.1f}" fill="#13284F"/></g>')

def check(x, y, s=1.0, color=WHITE, sw=7):
    return f'<path d="M{x-14*s:.1f},{y:.1f} l{10*s:.1f},{11*s:.1f} l{20*s:.1f},{-22*s:.1f}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'

def pin(x, y, color, s=1.0):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.2f})"><ellipse cx="0" cy="4" rx="20" ry="7" fill="#000" opacity="0.25"/>'
            f'<path d="M0,0 C-10,-20 -34,-36 -34,-62 A34,34 0 0 1 34,-62 C34,-36 10,-20 0,0Z" fill="{color}" stroke="{WHITE}" stroke-width="5"/>'
            f'<circle cx="0" cy="-62" r="13" fill="{WHITE}"/></g>')

# ---------------- top sky: header, clouds, sun ----------------
SKY = [  # top, bottom of the sky band per scene
    ('#5BB7F0', '#A9DCF8'), ('#0F1F45', '#25427A'), ('#5BB7F0', '#A9DCF8'),
    ('#8E9AAB', '#C3CAD3'), ('#6AA9E0', '#B5D6F2'), ('#3FA9F5', '#BDE6FF'), ('#3FA9F5', '#BDE6FF')]
CLOUDS = [(0.0, 270, 0.75, 34), (0.35, 330, 0.55, 22), (0.62, 250, 0.9, 46), (0.85, 345, 0.6, 28), (0.15, 380, 0.45, 18)]
TIMES = ['5:58 PM', '8:47 PM', '2:15 PM', '2:16 PM', '2:21 PM', '2:15 PM', 'NOW']

def sky_band(i, t):
    top, bot = SKY[i]
    g = [f'<defs><linearGradient id="sky{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{bot}"/></linearGradient></defs>',
         f'<rect x="0" y="0" width="{W}" height="440" fill="url(#sky{i})"/>']
    return ''.join(g)

def sky_life(i, t):
    """sun or moon plus drifting clouds; everything here moves."""
    g = []
    if i == 1:
        g.append(moon(930, 300, 54))
        for k, (sx, sy) in enumerate(((120, 120), (300, 90), (520, 140), (700, 80), (860, 160), (240, 400), (640, 390))):
            o = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(t * 3 + k))
            g.append(f'<circle cx="{sx}" cy="{sy}" r="3.5" fill="#FFFFFF" opacity="{o:.2f}"/>')
    elif i == 3:
        g.append(sun(930, 300, 50, t, 0.45))
    else:
        g.append(sun(930, 300, 56, t, 1.0, face=(i >= 5)))
    cf = {1: '#3C5A8F', 3: '#E3E6EA'}.get(i, WHITE)
    for ph, y, s, sp in CLOUDS:
        x = W + 220 - ((t * sp + ph * (W + 440)) % (W + 440))
        g.append(cloud(x, y + 6 * math.sin(t * 0.8 + ph * 6), s, cf, 0.95))
    return ''.join(g)

def header(i, t, lt):
    # LIVE box, station box, clock box
    blink = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 6))
    g = [f'<rect x="56" y="134" width="150" height="70" rx="10" fill="{RED}"/>'
         f'<circle cx="88" cy="169" r="11" fill="{WHITE}" opacity="{blink:.2f}"/>'
         + T(150, 189, 'LIVE', 'OswBold', 40, WHITE)
         + f'<rect x="214" y="134" width="350" height="70" rx="10" fill="{NAVY}"/>'
         + T(389, 189, 'FORECAST DESK', 'OswBold', 40, WHITE)]
    tm = TIMES[i]
    tw_ = tw(tm, 'OswBold', 40) + 92
    x0 = 1024 - tw_
    g.append(f'<rect x="{x0:.1f}" y="134" width="{tw_:.1f}" height="70" rx="10" fill="{WHITE}"/>'
             f'<circle cx="{x0+38:.1f}" cy="169" r="20" fill="none" stroke="{NAVY}" stroke-width="5"/>'
             f'<line x1="{x0+38:.1f}" y1="169" x2="{x0+38+12*math.cos(t*3):.1f}" y2="{169+12*math.sin(t*3):.1f}" stroke="{RED}" stroke-width="4" stroke-linecap="round"/>'
             f'<line x1="{x0+38:.1f}" y1="169" x2="{x0+38:.1f}" y2="157" stroke="{NAVY}" stroke-width="4" stroke-linecap="round"/>'
             + T(x0 + 68, 189, tm, 'OswBold', 40, NAVY, 'start'))
    return ''.join(g)

def tag(text, lt, color=YELLOW, txt=NAVY):
    size = 46
    wpx = tw(text, 'OswBold', size) + 110
    k = ease(lt / 0.4)
    x = 540 - wpx / 2 - 60 * (1 - k)
    y = 268
    return (f'<g opacity="{k:.2f}"><path d="M{x+22:.1f},{y} H{x+wpx+22:.1f} L{x+wpx-22:.1f},{y+80} H{x-22:.1f} Z" fill="{NAVY}" opacity="0.35" transform="translate(8,8)"/>'
            f'<path d="M{x+22:.1f},{y} H{x+wpx+22:.1f} L{x+wpx-22:.1f},{y+80} H{x-22:.1f} Z" fill="{color}" stroke="{NAVY}" stroke-width="4"/>'
            + T(f'{x+wpx/2:.1f}', y + 58, esc(text), 'OswBold', size, txt, extra='letter-spacing="1"') + '</g>')

# ---------------- bottom: ticker and 5-day strip (always moving) ----------------
TICKER = ('MISSED CALL ADVISORY IN EFFECT AFTER 5 PM   •   VOICEMAIL FOG LINGERING INTO THE WEEKEND   •   '
          'CALLERS DRIFTING TOWARD THE NEXT BUSINESS   •   CLEARING SKIES WITH AN INSTANT TEXT BACK   •   ')
TICK_W = None
DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI']
STORM = ['rain', 'storm', 'phone', 'storm', 'rain']

def tile_icon(kind, cx, cy, t, k):
    g = []
    if kind == 'sun':
        g.append(sun(cx, cy - 6, 30, t * 1.6 + cx))
    elif kind in ('rain', 'storm', 'phone'):
        cf = '#C9D3E0' if kind != 'storm' else '#9AA6B8'
        for j in range(5):
            ph = ((t * 1.6 + j * 0.37 + cx * 0.01) % 1.0)
            dx = cx - 44 + j * 22
            dy = cy + 8 + ph * 46
            if kind == 'phone' and j % 2 == 0:
                g.append(handset(dx, dy, 0.55, '#7FD0FF', -20))
            else:
                g.append(f'<line x1="{dx:.1f}" y1="{dy:.1f}" x2="{dx-6:.1f}" y2="{dy+16:.1f}" stroke="#7FD0FF" stroke-width="5" stroke-linecap="round" opacity="{1-ph*0.6:.2f}"/>')
        g.append(cloud(cx - 4, cy - 26 + 3 * math.sin(t * 2 + cx), 0.42, cf))
        if kind == 'storm' and (int(t * 2.3 + cx) % 3 == 0):
            g.append(bolt(cx + 6, cy + 28, 0.6))
    return ''.join(g)

def bottom(t, sunny):
    global TICK_W
    if TICK_W is None: TICK_W = tw(TICKER, 'OswSemi', 38)
    g = [f'<rect x="0" y="1548" width="{W}" height="{H-1548}" fill="{NAVY}"/>',
         f'<rect x="0" y="1548" width="{W}" height="8" fill="{YELLOW}"/>']
    off = (t * 150) % TICK_W
    crawl = ''.join(T(f'{336 - off + r*TICK_W:.1f}', 1622, esc(TICKER), 'OswSemi', 38, WHITE, 'start', 'xml:space="preserve"') for r in range(3))
    g.append(f'<clipPath id="tk"><rect x="320" y="1560" width="{W-320}" height="90"/></clipPath><g clip-path="url(#tk)">{crawl}</g>')
    pulse = 0.85 + 0.15 * math.sin(t * 5)
    g.append(f'<rect x="0" y="1566" width="300" height="76" fill="{RED}"/>'
             f'<rect x="0" y="1566" width="300" height="76" fill="#FFFFFF" opacity="{(1-pulse)*1.5:.2f}"/>'
             + T(150, 1621, 'WEATHER ALERT', 'OswBold', 38, WHITE)
             + f'<path d="M299,1566 L324,1604 L299,1642Z" fill="{RED}"/>')
    # 5-day strip
    tw_, gap, x0, y0, th = 184, 15, 30, 1664, 236
    for d in range(5):
        x = x0 + d * (tw_ + gap)
        g.append(f'<rect x="{x}" y="{y0}" width="{tw_}" height="{th}" rx="18" fill="#1A3672" stroke="#2E5296" stroke-width="3"/>'
                 + T(x + tw_ / 2, y0 + 52, DAYS[d], 'OswBold', 38, YELLOW))
        cx, cy = x + tw_ / 2, y0 + 140
        if sunny >= 1:
            g.append(tile_icon('sun', cx, cy, t, 1))
        elif sunny <= 0:
            g.append(tile_icon(STORM[d], cx, cy, t, 1))
        else:
            g.append(f'<g opacity="{1-sunny:.2f}">{tile_icon(STORM[d], cx, cy, t, 1)}</g><g opacity="{sunny:.2f}">{tile_icon("sun", cx, cy, t, 1)}</g>')
    return ''.join(g)

# ---------------- lower third caption ----------------
TNOW = [9.0]
def caption(lines, lt, hl=BLUE):
    size, lh = 50, 66
    for ln in lines:
        wl = sum(tw(s, 'MontXB', size) for s, _ in ln)
        assert wl <= 860, (ln, wl)
    bh = 64 + lh * len(lines)
    k = ease((lt - 0.12) / 0.4) * max(0.0, min(1.0, (TNOW[0] - 0.7) / 0.3))
    y0 = 1312
    x = 60 - 1100 * (1 - k)
    txt = []
    for i, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{hl if h else NAVY}">{esc(s)}</tspan>' for s, h in ln)
        txt.append(f'<text x="{x+480:.1f}" y="{y0 + 72 + i*lh}" font-family="MontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    return (f'<rect x="{x+10:.1f}" y="{y0+12}" width="960" height="{bh}" rx="16" fill="#000" opacity="0.22"/>'
            f'<rect x="{x:.1f}" y="{y0}" width="960" height="{bh}" rx="16" fill="{WHITE}"/>'
            f'<rect x="{x:.1f}" y="{y0}" width="22" height="{bh}" rx="8" fill="{hl}"/>'
            + ''.join(txt))

def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

# ---------------- weather map ----------------
LAND = ('M-20,440 H700 C690,520 740,560 720,620 C700,690 760,720 790,770 C830,840 800,900 850,960 '
        'C900,1020 880,1090 940,1150 C980,1200 960,1250 1000,1300 C1030,1360 1010,1450 1040,1560 H-20 Z')
LAKES = [(260, 720, 60, 34), (480, 1040, 46, 26), (150, 1150, 40, 22)]
ROADS = ['M-20,820 C200,800 400,860 760,800', 'M380,440 C400,640 360,900 420,1300 S400,1500 430,1560', 'M-20,1040 C240,1000 520,1080 900,1060']
MAPC = {
    'day':   ('#4FA8E0', '#8ED081', '#79C06C', '#CFE9C4'),
    'night': ('#0B2142', '#203E5E', '#2A4B6E', '#4D6E92'),
    'fog':   ('#8FA4B8', '#A9BBA5', '#9EB09A', '#C8D2C4'),
    'clear': ('#45B0F0', '#7FD38A', '#6CC77B', '#D9F2D6'),
}

def wmap(style, t, dim=0.0):
    water, land, land2, road = MAPC[style]
    g = [f'<rect x="0" y="440" width="{W}" height="1120" fill="{water}"/>']
    # water shimmer lines
    for j in range(9):
        y = 470 + j * 120 + 10 * math.sin(t + j)
        x = 820 + ((t * 30 + j * 90) % 260)
        g.append(f'<path d="M{x:.1f},{y:.1f} q14,-8 28,0 t28,0" stroke="#FFFFFF" stroke-width="4" fill="none" opacity="0.35"/>')
    g.append(f'<path d="{LAND}" fill="{land}"/>')
    g.append(f'<path d="M-20,620 C140,600 260,680 520,640 M-20,940 C160,960 300,900 600,930" stroke="{land2}" stroke-width="5" fill="none" stroke-dasharray="14 12"/>')
    for r in ROADS:
        g.append(f'<path d="{r}" stroke="{road}" stroke-width="9" fill="none" stroke-linecap="round" opacity="0.8"/>')
    for x, y, rx, ry in LAKES:
        g.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{water}"/>')
    if dim:
        g.append(f'<rect x="0" y="440" width="{W}" height="1120" fill="{NAVY}" opacity="{dim:.2f}"/>')
    g.append(f'<rect x="0" y="436" width="{W}" height="8" fill="{YELLOW}"/>')
    return ''.join(g)

def radar_blob(x, y, r, t):
    return (f'<g transform="translate({x:.1f},{y:.1f})"><circle r="{r}" fill="#3CCB5A" opacity="0.55"/>'
            f'<circle cx="{r*0.15:.1f}" cy="{r*0.1:.1f}" r="{r*0.66:.1f}" fill="#F5D33A" opacity="0.7"/>'
            f'<circle cx="{r*0.22:.1f}" cy="{r*0.18:.1f}" r="{r*0.34:.1f}" fill="#E8453C" opacity="{0.6+0.3*math.sin(t*4+x):.2f}"/></g>')

# ---------------- people ----------------
def person(x, y, s, skin, hair, top, accent, pose, t, mood='calm', hairstyle='short', tie=True):
    """y is roughly the waist line. Head center at (0,-300)."""
    if mood == 'happy':
        mouth = '<path d="M-16,-282 Q0,-262 16,-282 Z" fill="#5A2316"/>'
    elif mood == 'worried':
        mouth = '<path d="M-12,-272 Q0,-284 12,-272" stroke="#5A2316" stroke-width="5" fill="none" stroke-linecap="round"/>'
    elif mood == 'annoyed':
        mouth = '<line x1="-12" y1="-276" x2="12" y2="-276" stroke="#5A2316" stroke-width="5" stroke-linecap="round"/>'
    else:
        mouth = '<path d="M-13,-280 Q0,-268 13,-280" stroke="#5A2316" stroke-width="5" fill="none" stroke-linecap="round"/>'
    brows = ''
    if mood in ('worried', 'annoyed'):
        a = -7 if mood == 'worried' else 5
        brows = f'<path d="M-30,{-328-a} L-10,-326 M30,{-328-a} L10,-326" stroke="{hair}" stroke-width="6" stroke-linecap="round"/>'
    blink = (t % 3.1) < 0.12
    eyes = ('<line x1="-24" y1="-306" x2="-12" y2="-306" stroke="#1B0E08" stroke-width="5" stroke-linecap="round"/>'
            '<line x1="12" y1="-306" x2="24" y2="-306" stroke="#1B0E08" stroke-width="5" stroke-linecap="round"/>') if blink else \
           '<circle cx="-18" cy="-306" r="7" fill="#1B0E08"/><circle cx="18" cy="-306" r="7" fill="#1B0E08"/>'
    if hairstyle == 'short':
        hair_back = ''
        hair_front = f'<path d="M-56,-306 Q-60,-372 0,-372 Q58,-372 56,-306 Q46,-344 6,-340 Q-30,-352 -56,-306Z" fill="{hair}"/>'
    elif hairstyle == 'bun':
        hair_back = f'<circle cx="0" cy="-384" r="30" fill="{hair}"/><path d="M-58,-300 Q-64,-370 0,-370 Q64,-370 58,-300 L58,-250 L-58,-250Z" fill="{hair}"/>'
        hair_front = f'<path d="M-56,-306 Q-58,-366 0,-366 Q58,-366 56,-306 Q30,-350 -56,-306Z" fill="{hair}"/>'
    else:  # cap
        hair_back = ''
        hair_front = (f'<path d="M-58,-310 Q-58,-378 0,-378 Q58,-378 58,-310Z" fill="{accent}"/>'
                      f'<path d="M20,-318 Q70,-322 96,-306 Q60,-298 20,-306Z" fill="{accent}"/>'
                      f'<path d="M-56,-306 Q-50,-318 -40,-312" stroke="{hair}" stroke-width="10" fill="none"/>')
    # arms
    def arm(sx, sy, ex, ey, hx, hy, sleeve=top):
        return (f'<path d="M{sx},{sy} Q{ex},{ey} {hx},{hy}" stroke="{sleeve}" stroke-width="44" fill="none" stroke-linecap="round"/>'
                f'<circle cx="{hx}" cy="{hy}" r="22" fill="{skin}"/>')
    left = arm(-92, -180, -130, -60, -84, 10)
    right = arm(92, -180, 130, -60, 84, 10)
    extra = ''
    if pose == 'point':
        sw = 8 * math.sin(t * 3)
        hx, hy = 220, -330 + sw
        right = (f'<path d="M92,-186 Q170,-210 {hx},{hy:.1f}" stroke="{top}" stroke-width="44" fill="none" stroke-linecap="round"/>'
                 f'<circle cx="{hx}" cy="{hy:.1f}" r="22" fill="{skin}"/>'
                 f'<rect x="{hx+6}" y="{hy-36:.1f}" width="14" height="30" rx="6" fill="{skin}" transform="rotate(30 {hx} {hy:.1f})"/>')
        left = arm(-92, -180, -150, -90, -70, -60) + f'<rect x="-92" y="-96" width="40" height="64" rx="8" fill="{INK}"/><circle cx="-72" cy="-84" r="6" fill="{RED}"/>'
    elif pose == 'thumbs':
        b = 6 * math.sin(t * 5)
        rot = 14 * math.sin(t * 6)
        fingers = ''.join(f'<rect x="-8" y="-62" width="16" height="40" rx="8" fill="{skin}" transform="rotate({ang})"/>' for ang in (-30, -10, 10, 30))
        right = (f'<path d="M92,-186 Q180,-170 176,-270" stroke="{top}" stroke-width="44" fill="none" stroke-linecap="round"/>'
                 f'<g transform="translate(176,-300) rotate({rot:.1f})">{fingers}'
                 f'<rect x="-8" y="-40" width="16" height="36" rx="8" fill="{skin}" transform="rotate(-75)"/>'
                 f'<circle r="28" fill="{skin}"/></g>')
    elif pose == 'phone':
        right = (f'<path d="M92,-186 Q150,-200 70,-296" stroke="{top}" stroke-width="44" fill="none" stroke-linecap="round"/>'
                 f'<rect x="44" y="-360" width="40" height="80" rx="10" fill="{INK}" transform="rotate(14 64 -320)"/>'
                 f'<circle cx="62" cy="-292" r="22" fill="{skin}"/>')
    elif pose == 'roller':
        sw = 26 * math.sin(t * 4)
        hx, hy = 140, -400 + sw
        right = (f'<path d="M92,-186 Q160,-240 {hx},{hy:.1f}" stroke="{top}" stroke-width="44" fill="none" stroke-linecap="round"/>'
                 f'<line x1="{hx}" y1="{hy:.1f}" x2="{hx+30}" y2="{hy-90:.1f}" stroke="{INK}" stroke-width="10" stroke-linecap="round"/>'
                 f'<path d="M{hx+30},{hy-90:.1f} h40 v-20" stroke="{INK}" stroke-width="8" fill="none"/>'
                 f'<rect x="{hx+40}" y="{hy-140:.1f}" width="70" height="36" rx="12" fill="{accent}" stroke="{INK}" stroke-width="5"/>'
                 f'<circle cx="{hx}" cy="{hy:.1f}" r="22" fill="{skin}"/>')
    tie_svg = (f'<path d="M-14,-224 L14,-224 L8,-200 L18,-90 L0,-70 L-18,-90 L-8,-200 Z" fill="{accent}"/>') if tie else ''
    collar = (f'<path d="M-40,-232 L0,-176 L40,-232" fill="none" stroke="{WHITE}" stroke-width="16" stroke-linejoin="round"/>') if tie else \
             (f'<path d="M-34,-232 Q0,-200 34,-232" fill="none" stroke="{skin}" stroke-width="14"/>')
    shirt = f'<path d="M-36,-232 L0,-170 L36,-232 Z" fill="{WHITE}"/>' if tie else ''
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.2f})">{hair_back}'
            f'<path d="M-104,-170 Q-104,-236 -40,-236 H40 Q104,-236 104,-170 V140 H-104 Z" fill="{top}"/>'
            f'{shirt}{tie_svg}{collar}'
            f'<rect x="-20" y="-262" width="40" height="36" fill="{skin}"/>'
            f'<circle cx="0" cy="-300" r="58" fill="{skin}"/>'
            f'<circle cx="-58" cy="-298" r="12" fill="{skin}"/><circle cx="58" cy="-298" r="12" fill="{skin}"/>'
            f'{hair_front}{eyes}{brows}{mouth}'
            f'<circle cx="-34" cy="-284" r="8" fill="#E07A5F" opacity="0.35"/><circle cx="34" cy="-284" r="8" fill="#E07A5F" opacity="0.35"/>'
            f'{left}{right}{extra}</g>')

def forecaster(x, y, s, pose, t, mood='calm'):
    return person(x, y, s, '#C68863', '#2B1A12', '#24407A', RED, pose, t, mood, 'short', True)

def phone(x, y, w, h, inner, screen=WHITE, rot=0):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f})">'
            f'<rect x="8" y="14" width="{w}" height="{h}" rx="44" fill="#000000" opacity="0.3"/>'
            f'<rect x="0" y="0" width="{w}" height="{h}" rx="44" fill="{INK}"/>'
            f'<rect x="12" y="12" width="{w-24}" height="{h-24}" rx="34" fill="{screen}"/>'
            f'<rect x="{w/2-46}" y="24" width="92" height="20" rx="10" fill="{INK}"/>'
            f'{inner}</g>')

def cam_box(x, y, w, h, label, inner, lt):
    k = pop(lt, 0.0, 0.4)
    lw = tw(label, 'OswBold', 34) + 66
    return (f'<g opacity="{k:.2f}"><rect x="{x+10}" y="{y+12}" width="{w}" height="{h}" rx="20" fill="#000" opacity="0.25"/>'
            f'<clipPath id="cb{x}{y}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20"/></clipPath>'
            f'<g clip-path="url(#cb{x}{y})">{inner}</g>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" fill="none" stroke="{WHITE}" stroke-width="8"/>'
            f'<rect x="{x+24}" y="{y-28}" width="{lw:.1f}" height="56" rx="10" fill="{RED}"/>'
            f'<circle cx="{x+50}" cy="{y}" r="9" fill="{WHITE}" opacity="{0.5+0.5*math.sin(lt*7):.2f}"/>'
            + T(f'{x+24+lw/2+12:.1f}', y + 12, esc(label), 'OswBold', 34, WHITE) + '</g>')

# ---------------- scenes ----------------
def scene1(lt, t):
    lt = lt + 0.9  # cover is fully built at t=0
    g = [tag('BREAKING FORECAST', lt)]
    # storm cloud raining phones over the map, right side
    cx, cy = 850, 800
    for j in range(6):
        ph = (t * 0.8 + j * 0.37) % 1.0
        dx = cx - 150 + j * 58 + 10 * math.sin(t * 2 + j)
        dy = cy + 70 + ph * 380
        o = min(1, (1 - ph) * 3)
        g.append(f'<g opacity="{o:.2f}"><circle cx="{dx:.1f}" cy="{dy:.1f}" r="30" fill="{YELLOW if j % 2 else WHITE}" stroke="{NAVY}" stroke-width="4"/>'
                 + handset(dx, dy, 1.0, NAVY, -20 + 25 * math.sin(t * 6 + j)) + '</g>')
    g.append(cloud(cx, cy, 1.9, '#5D6B82'))
    g.append(cloud(cx + 40, cy - 30, 1.2, '#76849B'))
    if int(t * 2.2) % 3 == 0:
        g.append(bolt(cx + 110, cy + 110, 1.4))
    # title bars
    k = ease(lt / 0.5)
    g.append(f'<g opacity="{k:.2f}">'
             f'<path d="M64,476 H580 L560,556 H44 Z" fill="{YELLOW}" stroke="{NAVY}" stroke-width="5"/>'
             + T(312, 536, "TODAY'S FORECAST:", 'OswBold', 54, NAVY)
             + f'<path d="M64,574 H800 L770,718 H34 Z" fill="{RED}" stroke="{NAVY}" stroke-width="5"/>'
             + T(417, 692, 'MISSED CALLS', 'OswBold', 112, WHITE, extra='letter-spacing="1"') + '</g>')
    g.append(figure(220, 1294, 1.02, FORECASTER, 'point', t, 'worried'))
    g.append(caption([cap('Heavy *missed calls* all week,'), cap('with no relief in sight.')], lt))
    return ''.join(g)

def scene2(lt, t):
    g = [tag('AFTER-HOURS FRONT', lt)]
    # radar blobs sweeping across the night map toward the shop pin
    bx = lerp(-160, 520, ease(lt / 2.8))
    for j, (ox, oy, r) in enumerate(((0, 0, 120), (130, 90, 90), (-60, 170, 80), (210, -60, 70), (60, 290, 60))):
        g.append(radar_blob(bx + ox, 760 + oy + 10 * math.sin(t * 2 + j), r, t))
    # shop pin
    sx, sy = 640, 960
    g.append(f'<g transform="translate({sx},{sy})">'
             f'<rect x="-110" y="-190" width="220" height="150" rx="10" fill="#2C3E66" stroke="{WHITE}" stroke-width="5"/>'
             f'<path d="M-126,-190 L0,-260 L126,-190 Z" fill="{RED}" stroke="{WHITE}" stroke-width="5"/>'
             f'<rect x="-80" y="-160" width="70" height="60" rx="6" fill="#152447"/><rect x="10" y="-160" width="70" height="60" rx="6" fill="#152447"/>'
             f'<g transform="rotate({4*math.sin(t*2.5):.1f} 0 -120)"><line x1="-50" y1="-130" x2="0" y2="-150" stroke="{WHITE}" stroke-width="3"/><line x1="50" y1="-130" x2="0" y2="-150" stroke="{WHITE}" stroke-width="3"/>'
             f'<rect x="-74" y="-132" width="148" height="56" rx="8" fill="{CREAM}" stroke="{INK}" stroke-width="3"/>'
             + T(0, -91, 'CLOSED', 'OswBold', 40, RED) + '</g></g>')
    g.append(pin(sx, sy + 40, BLUE, 1.1))
    lab = 'YOUR SHOP'
    lw = tw(lab, 'OswBold', 36) + 44
    g.append(f'<rect x="{sx-lw/2:.1f}" y="{sy+60}" width="{lw:.1f}" height="58" rx="10" fill="{WHITE}"/>' + T(sx, sy + 102, lab, 'OswBold', 36, NAVY))
    # ringing phones popping over the shop
    for j, (px, py, at) in enumerate(((470, 640, 0.4), (820, 700, 0.8), (520, 820, 1.2), (860, 900, 1.6), (720, 560, 2.0))):
        kk = pop(lt, at, 0.3)
        if kk <= 0: continue
        wob = 12 * math.sin(t * 18 + j)
        g.append(f'<g opacity="{kk:.2f}" transform="translate({px},{py}) scale({0.6+0.4*kk:.2f})">'
                 f'<circle r="44" fill="{YELLOW}" stroke="{NAVY}" stroke-width="5"/>' + handset(0, -2, 1.3, NAVY, wob)
                 + ''.join(f'<path d="M{50+i*14},{-18-i*6} q12,{18+i*6} 0,{36+i*12}" stroke="{YELLOW}" stroke-width="6" fill="none" stroke-linecap="round" opacity="{0.5+0.5*math.sin(t*10-i):.2f}"/>' for i in range(2))
                 + '</g>')
    # legend card
    g.append(f'<g opacity="{pop(lt,0.3):.2f}"><rect x="50" y="1100" width="330" height="150" rx="16" fill="{NAVY}" opacity="0.92" stroke="#3F5F98" stroke-width="3"/>'
             + T(215, 1152, 'CALL RADAR', 'OswBold', 36, YELLOW)
             + '<rect x="84" y="1180" width="56" height="34" rx="6" fill="#3CCB5A"/><rect x="146" y="1180" width="56" height="34" rx="6" fill="#F5D33A"/><rect x="208" y="1180" width="56" height="34" rx="6" fill="#E8453C"/>'
             + T(330, 1210, 'busy', 'MontBold', 30, WHITE) + '</g>')
    g.append(caption([cap('Calls pour in *after hours*'), cap('while the shop is closed.')], lt))
    return ''.join(g)

def scene3(lt, t):
    g = [tag('STORM WARNING', lt, RED, WHITE)]
    # live cam: owner on a ladder painting
    inner = (f'<rect x="60" y="470" width="600" height="760" fill="#F2E6CF"/>'
             f'<rect x="60" y="470" width="{300 + 60*math.sin(lt*0.3):.0f}" height="760" fill="#9FD3C7"/>'
             f'<rect x="60" y="1140" width="600" height="90" fill="#C9B79A"/>')
    # ladder
    inner += (f'<path d="M250,1230 L320,700 M430,1230 L380,700" stroke="#B07A3A" stroke-width="16" stroke-linecap="round"/>'
              + ''.join(f'<line x1="{lerp(250,320,f):.0f}" y1="{lerp(1230,700,f):.0f}" x2="{lerp(430,380,f):.0f}" y2="{lerp(1230,700,f):.0f}" stroke="#B07A3A" stroke-width="12"/>' for f in (0.15, 0.35, 0.55, 0.75)))
    inner += figure(330, 1150, 0.84, PAINTER, 'roller', t, 'calm')
    g.append(cam_box(60, 470, 600, 760, 'LIVE CAM: ON A JOB', inner, lt))
    # ringing phone on the right with incoming call
    ring = pop(lt, 0.5, 0.3)
    shake = 9 * math.sin(t * 40) * ring
    inner_p = (f'<rect x="12" y="12" width="276" height="496" rx="34" fill="url(#call)"/>'
               + T(150, 140, 'Incoming call', 'MontBold', 30, '#DCE8FA')
               + f'<circle cx="150" cy="230" r="54" fill="#DCE8FA"/><circle cx="150" cy="214" r="20" fill="#7A8FB8"/><path d="M114,262 Q150,226 186,262 Z" fill="#7A8FB8"/>'
               + T(150, 336, 'New caller', 'MontXB', 34, WHITE)
               + f'<circle cx="80" cy="430" r="36" fill="{RED}"/>' + handset(80, 432, 1.1, WHITE, 135)
               + f'<circle cx="220" cy="430" r="{36 + 6*math.sin(t*8):.1f}" fill="#2FBF71"/>' + handset(220, 430, 1.1, WHITE, 0))
    g.append(f'<g opacity="{ring:.2f}">' + phone(730 + shake, 640, 300, 520, inner_p, '#1F3F7A', 6) + '</g>')
    for i in range(3):
        o = (0.5 + 0.5 * math.sin(t * 9 - i)) * ring
        r = 40 + i * 26
        g.append(f'<path d="M{880-r*0.7:.0f},{600-r*0.7:.0f} A{r},{r} 0 0 1 {880+r*0.7:.0f},{600-r*0.7:.0f}" stroke="{YELLOW}" stroke-width="8" fill="none" stroke-linecap="round" opacity="{o:.2f}"/>')
    g.append(caption([cap('And they hit *mid-job*,'), cap('when your hands are full.')], lt))
    return ''.join(g)

def fog(t, y0, y1, op=0.55):
    g = []
    for j in range(5):
        y = lerp(y0, y1, j / 4)
        x = -400 + ((t * (40 + j * 12) + j * 300) % 1400)
        g.append(f'<rect x="{x - 600:.1f}" y="{y:.1f}" width="900" height="90" rx="45" fill="#FFFFFF" opacity="{op*(0.6+0.4*math.sin(j)):.2f}"/>'
                 f'<rect x="{x + 500:.1f}" y="{y+40:.1f}" width="700" height="80" rx="40" fill="#FFFFFF" opacity="{op*0.7:.2f}"/>')
    return ''.join(g)

def scene4(lt, t):
    g = [tag('VOICEMAIL FOG', lt, '#D7DEE7', NAVY)]
    # caller cam
    inner = (f'<rect x="80" y="470" width="560" height="760" fill="#E9D8F2"/>'
             f'<rect x="420" y="560" width="180" height="230" rx="8" fill="#BFE3FA" stroke="#FFFFFF" stroke-width="12"/>'
             f'<line x1="510" y1="560" x2="510" y2="790" stroke="#FFFFFF" stroke-width="8"/><line x1="420" y1="675" x2="600" y2="675" stroke="#FFFFFF" stroke-width="8"/>'
             f'<rect x="80" y="1110" width="560" height="120" fill="#D9BE9A"/><rect x="80" y="1106" width="560" height="10" fill="#C7A77F"/>'
             f'<rect x="80" y="470" width="560" height="760" fill="url(#window)"/>')
    hung = lt > 1.7
    inner += figure(290, 1162, 0.92, CALLER, 'lowered' if hung else 'phone', t, 'annoyed' if hung else 'worried')
    inner += (f'<rect x="160" y="1170" width="260" height="52" rx="26" fill="{WHITE}"/>' + T(290, 1207, 'example caller', 'MontSemi', 30, NAVY))
    g.append(cam_box(80, 470, 560, 760, 'CALLER CAM', inner, lt))
    # speech bubble: rings then voicemail
    bk = pop(lt, 0.4, 0.3)
    rings = min(3, int(max(0, lt - 0.4) / 0.35) + 1) if lt > 0.4 else 0
    txt = 'Ring' + '.' * 0 if False else None
    bubble_lines = ['Ring... ring...', 'ring...'] if lt < 1.5 else ['Voicemail.', 'Never mind.']
    g.append(f'<g opacity="{bk:.2f}" transform="translate(700,520)">'
             f'<rect x="0" y="0" width="340" height="150" rx="30" fill="{WHITE}" stroke="{NAVY}" stroke-width="4"/>'
             f'<path d="M40,148 L10,196 L90,148 Z" fill="{WHITE}" stroke="{NAVY}" stroke-width="4" stroke-linejoin="round"/>'
             f'<rect x="38" y="140" width="56" height="14" fill="{WHITE}"/>'
             + T(170, 64, bubble_lines[0], 'MontXB', 34, NAVY) + T(170, 112, bubble_lines[1], 'MontBold', 32, GREY) + '</g>')
    # call ended card
    ek = pop(lt, 1.8, 0.35)
    g.append(f'<g opacity="{ek:.2f}" transform="translate(700,{820 + 30*(1-ek):.1f})">'
             f'<rect x="0" y="0" width="340" height="190" rx="24" fill="{NAVY}" stroke="{WHITE}" stroke-width="4"/>'
             f'<circle cx="60" cy="64" r="34" fill="{RED}"/>' + handset(60, 66, 1.0, WHITE, 135)
             + T(116, 78, 'Call ended', 'MontXB', 34, WHITE, 'start')
             + T(170, 150, 'no voicemail', 'MontBold', 32, YELLOW) + '</g>')
    g.append(fog(t, 500, 1120, 0.28))
    g.append(caption([cap('Nobody picks up.'), cap('The caller *hangs up*.')], lt))
    return ''.join(g)

def scene5(lt, t):
    g = [tag('WINDS SHIFTING', lt)]
    ax, ay = 400, 720   # your pin
    bx, by = 840, 1020  # next business
    # wind arrows streaming from A to B
    for j in range(5):
        ph = (t * 0.7 + j * 0.2) % 1.0
        x = lerp(ax + 40, bx - 60, ph); y = lerp(ay + 60, by - 120, ph) + 50 * math.sin(ph * math.pi) * (1 if j % 2 else -1)
        o = math.sin(ph * math.pi)
        g.append(f'<g transform="translate({x:.1f},{y:.1f}) rotate(27)" opacity="{o*0.85:.2f}">'
                 f'<path d="M-70,0 H30" stroke="{WHITE}" stroke-width="10" stroke-linecap="round"/><path d="M14,-22 L44,0 L14,22" stroke="{WHITE}" stroke-width="10" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>')
    g.append(pin(ax, ay, '#8C96A8', 1.3))
    l1 = 'YOU'; w1 = tw(l1, 'OswBold', 36) + 44
    g.append(f'<rect x="{ax-w1/2:.1f}" y="{ay+18}" width="{w1:.1f}" height="58" rx="10" fill="{WHITE}"/>' + T(ax, ay + 60, l1, 'OswBold', 36, NAVY))
    g.append(pin(bx, by, GREEN, 1.3))
    l2 = 'NEXT BUSINESS'; w2 = tw(l2, 'OswBold', 36) + 44
    g.append(f'<rect x="{bx-w2/2:.1f}" y="{by+18}" width="{w2:.1f}" height="58" rx="10" fill="{WHITE}"/>' + T(bx, by + 60, l2, 'OswBold', 36, NAVY))
    # caller icon travelling
    u = ease((lt - 0.3) / 1.5)
    cx = lerp(ax + 80, bx - 70, u); cy = lerp(ay - 120, by - 190, u) - 40 * math.sin(u * math.pi)
    g.append(f'<g transform="translate({cx:.1f},{cy:.1f})"><circle r="40" fill="#E76F51" stroke="{WHITE}" stroke-width="5"/>'
             '<circle cx="0" cy="-8" r="13" fill="#F1C7A3"/><path d="M-20,22 Q0,-2 20,22Z" fill="#F1C7A3"/></g>')
    # booked bubble
    bk = pop(lt, 1.9, 0.35)
    g.append(f'<g opacity="{bk:.2f}" transform="translate({bx-60},{by-300}) scale({0.85+0.15*bk:.2f})">'
             f'<rect x="-150" y="-60" width="300" height="110" rx="26" fill="{WHITE}" stroke="{GREEN}" stroke-width="5"/>'
             f'<circle cx="-96" cy="-5" r="28" fill="{GREEN}"/>{check(-96, -3, 0.85, WHITE, 6)}'
             + T(-54, 10, 'Booked!', 'MontXB', 40, GREEN, 'start') + '</g>')
    g.append(figure(150, 1294, 0.92, FORECASTER, 'point', t, 'worried'))
    g.append(caption([cap('So they *call someone else*'), cap('and book with them.')], lt))
    return ''.join(g)

def scene6(lt, t):
    g = [tag('CLEARING UP', lt, GREEN, WHITE)]
    # rainbow arc behind
    rk = pop(lt, 0.2, 0.8)
    cols = ['#E63946', '#F4A261', '#FFD23F', '#2FBF71', '#2A73D9']
    for j, c in enumerate(cols):
        r = 560 - j * 26
        g.append(f'<path d="M{540-r},1300 A{r},{r} 0 0 1 {540+r},1300" stroke="{c}" stroke-width="26" fill="none" opacity="{0.55*rk:.2f}"/>')
    # phone: missed call then instant text back
    pw, ph = 470, 780
    m1 = pop(lt, 0.3, 0.3); m2 = pop(lt, 0.9, 0.35); m3 = pop(lt, 1.8, 0.35)
    inner = (T(pw/2, 98, 'Messages', 'MontXB', 34, NAVY)
             + f'<line x1="30" y1="124" x2="{pw-30}" y2="124" stroke="#E2DFD9" stroke-width="2"/>'
             + f'<g opacity="{m1:.2f}"><rect x="30" y="146" width="{pw-60}" height="72" rx="18" fill="#FDECEC"/>'
             + f'<circle cx="74" cy="182" r="22" fill="{RED}"/>' + handset(74, 183, 0.8, WHITE, 135)
             + T(110, 194, 'Missed call, 2:15 PM', 'MontBold', 30, '#9B1C24', 'start') + '</g>'
             + f'<g opacity="{m2:.2f}" transform="translate(0,{(1-m2)*20:.1f})">'
             + f'<rect x="30" y="246" width="{pw-60}" height="196" rx="28" fill="{GREEN}"/>'
             + T(56, 298, 'Sorry we missed you!', 'MontXB', 30, WHITE, 'start')
             + T(56, 344, 'What can we help', 'MontBold', 30, WHITE, 'start')
             + T(56, 390, 'you with?', 'MontBold', 30, WHITE, 'start')
             + T(36, 484, 'Auto text, instantly', 'MontSemi', 30, GREY, 'start') + '</g>'
             + f'<g opacity="{m3:.2f}" transform="translate(0,{(1-m3)*20:.1f})">'
             + f'<rect x="{pw-370}" y="512" width="340" height="112" rx="28" fill="#E6F0FC"/>'
             + T(pw - 200, 560, 'Need a quote for', 'MontBold', 30, NAVY)
             + T(pw - 200, 602, 'Thursday!', 'MontXB', 30, NAVY) + '</g>'
             + T(pw/2, 720, 'example', 'MontSemi', 30, GREY))
    g.append(phone(470, 452, pw, ph, inner))
    g.append(figure(220, 1294, 1.06, FORECASTER, 'wave', t, 'happy'))
    # sparkles
    for j, (sx, sy) in enumerate(((420, 520), (980, 480), (440, 1000))):
        o = 0.5 + 0.5 * math.sin(t * 4 + j * 2)
        L = 18 * o + 6
        g.append(f'<path d="M{sx-L:.1f},{sy} H{sx+L:.1f} M{sx},{sy-L:.1f} V{sy+L:.1f}" stroke="{YELLOW}" stroke-width="7" stroke-linecap="round" opacity="{o:.2f}"/>')
    g.append(caption([cap('Fix: every missed call gets'), cap('an *instant text back*.')], lt, GREEN))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = [f'<rect x="0" y="0" width="{W}" height="1548" fill="{BLUE}"/>']
    # moving top: sun with face + drifting clouds on blue
    for ph, y, s, sp in CLOUDS[:4]:
        x = W + 220 - ((t * sp + ph * (W + 440)) % (W + 440))
        g.append(cloud(x, y - 60, s, WHITE, 0.9))
    g.append(sun(930, 230, 60, t, 1.0, face=True))
    k = ease(lt / 0.5)
    lw, lh = 780, 780 * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{450 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 880, 'Turn missed calls', 'MontBlack', 78, WHITE) + T(540, 972, 'into booked jobs?', 'MontBlack', 78, WHITE) + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,1110) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-300" y="-66" width="600" height="132" rx="66" fill="{NAVY}" opacity="0.3" transform="translate(6,10)"/>'
             f'<rect x="-300" y="-66" width="600" height="132" rx="66" fill="{YELLOW}"/>'
             + T(0, 18, 'Send me a DM', 'MontXB', 54, NAVY) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1262, 'thirdhandai.com', 'MontBold', 38, WHITE) + '</g>')
    # little phone with text-back badge
    gk = pop(lt, 0.8, 0.4)
    g.append(f'<g opacity="{gk:.2f}" transform="translate(540,{1400 + 8*math.sin(t*2):.1f})">'
             f'<rect x="-330" y="-52" width="660" height="104" rx="52" fill="#FFFFFF" opacity="0.16"/>'
             f'<circle cx="-272" cy="0" r="34" fill="{GREEN}"/>{check(-272, 2, 1.0, WHITE, 7)}'
             + T(34, 12, 'every missed call gets a text', 'MontBold', 34, WHITE) + '</g>')
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]
MAPSTYLE = ['day', 'night', 'day', 'fog', 'day', 'clear']
MAPDIM = [0.0, 0.0, 0.35, 0.25, 0.0, 0.0]

DEFS = ('<defs><linearGradient id="call" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A73D9"/><stop offset="1" stop-color="#0E2350"/></linearGradient>'
        '<linearGradient id="window" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0.5"/><stop offset="0.5" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'
        '</defs>')

def backdrop(i, t):
    """sky band + map for scene i (no moving header pieces)."""
    return sky_band(i, t) + wmap(MAPSTYLE[i], t, MAPDIM[i])

def frame_svg(t):
    TNOW[0] = t
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
    sunny = ease((t - 16.3) / 0.8)
    if i < 6:
        if prev is not None:
            parts.append(backdrop(prev, t)); parts.append(f'<g opacity="{1-a:.3f}">{sky_life(prev, t)}</g>')
            parts.append(f'<g opacity="{a:.3f}">{backdrop(i, t)}</g>')
        else:
            parts.append(backdrop(i, t))
        parts.append(f'<g opacity="{a:.3f}">{sky_life(i, t)}</g>')
        if prev is not None:
            parts.append(f'<g opacity="{1-a:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}</g>')
        parts.append(f'<g opacity="{a:.3f}">{SCENE_FN[i](t - s, t)}</g>')
        parts.append(header(i, t, t - s))
    else:
        parts.append(backdrop(5, t)); parts.append(sky_life(5, t))
        parts.append(f'<g opacity="{1-a:.3f}">{scene6(t - SCENES[5][0], t)}</g>')
        parts.append(f'<g opacity="{a:.3f}">{scene7(t - s, t)}</g>')
    parts.append(bottom(t, sunny))
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    svg = frame_svg(t)
    out = os.path.join(FRAMES, f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=svg.encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return n

if __name__ == '__main__':
    os.makedirs(FRAMES, exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        outdir = os.environ.get('STILLS_DIR', HERE)
        for tt in [float(x) for x in sys.argv[2:]]:
            svg = frame_svg(tt)
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=svg.encode(), check=True)
        sys.exit()
    N = int(round(DUR * FPS))
    with Pool(4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
