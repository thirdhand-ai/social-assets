#!/usr/bin/env python3
"""Third Hand AI reel: "Review Bowl" (TV sports broadcast).
A local shop is losing the game on reviews; an automatic text after every job asks for one; comeback.
One SVG per video frame -> rsvg-convert -> PNG frames -> ffmpeg."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people import figure

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMES = os.environ.get('FRAMES_DIR', os.path.join(HERE, 'frames'))

NAVY = '#0D1B3D'; NAVY2 = '#16295A'; INK = '#1B1F33'
BLUE = '#2A73D9'; GREEN = '#1A845C'; MINT = '#7EE2B0'; WHITE = '#FFFFFF'
RED = '#D64545'; AMBER = '#FFB020'; GOLD = '#FFD23F'; GREY = '#5F5C58'; LIGHT = '#F4F3F1'
TURF1 = '#2F8F4E'; TURF2 = '#287F44'

SCENES = [(0.0, 3.2), (3.2, 6.4), (6.4, 9.6), (9.6, 12.8), (12.8, 16.2), (16.2, 19.6), (19.6, 23.4)]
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
def back(x):
    x = max(0.0, min(1.0, x)); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, k): return a + (b - a) * k
def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'
def shade(c, k):
    a = [int(c[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(v * k))) for v in a)

def star(cx, cy, r, fill=GOLD, stroke=None, sw=0, rot=0):
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f'{cx + rr*math.cos(a + math.radians(rot)):.1f},{cy - rr*math.sin(a + math.radians(rot)):.1f}')
    st = f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"' if stroke else ''
    return f'<polygon points="{" ".join(pts)}" fill="{fill}"{st}/>'

def stars(x, y, r, n=5, gap=None, fill=GOLD, empty='#C9CED8', filled=5.0):
    gap = gap or r * 2.25
    out = []
    for i in range(n):
        f = fill if i < round(filled) else empty
        out.append(star(x + i * gap, y, r, f))
    return ''.join(out)

def football(x, y, s, rot):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({s:.2f})">'
            '<ellipse cx="0" cy="0" rx="56" ry="32" fill="#8A4A26" stroke="#5A2E15" stroke-width="4"/>'
            '<path d="M-40,-20 Q-44,0 -40,20 M40,-20 Q44,0 40,20" stroke="#FFFFFF" stroke-width="5" fill="none"/>'
            '<line x1="-20" y1="0" x2="20" y2="0" stroke="#FFFFFF" stroke-width="4"/>'
            + ''.join(f'<line x1="{k}" y1="-7" x2="{k}" y2="7" stroke="#FFFFFF" stroke-width="4"/>' for k in (-14, -5, 4, 13)) + '</g>')

def check_icon(x, y, s=1.0, color=WHITE, sw=7):
    return f'<path d="M{x-14*s:.1f},{y:.1f} l{10*s:.1f},{11*s:.1f} l{20*s:.1f},{-22*s:.1f}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'

def chat_icon(x, y, s=1.0, color=WHITE):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.2f})"><path d="M-24,-18 h48 a8,8 0 0 1 8,8 v24 a8,8 0 0 1 -8,8 h-30 l-14,12 v-12 h-4 a8,8 0 0 1 -8,-8 v-24 a8,8 0 0 1 8,-8 Z" fill="{color}"/>'
            f'<circle cx="-12" cy="2" r="4" fill="{NAVY}"/><circle cx="0" cy="2" r="4" fill="{NAVY}"/><circle cx="12" cy="2" r="4" fill="{NAVY}"/></g>')

def tap_icon(x, y, s=1.0, color=WHITE):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.2f})"><circle r="26" fill="none" stroke="{color}" stroke-width="5"/><circle r="10" fill="{color}"/></g>')

# ---------------- top: night sky, light towers, sweeping beams (always moving) ----------------
TOWER_X = (92, 988)

def sky(t):
    g = ['<defs><linearGradient id="nsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#050B1F"/><stop offset="1" stop-color="#1B3470"/></linearGradient>'
         '<radialGradient id="glow"><stop offset="0" stop-color="#FFF6D8" stop-opacity="0.9"/><stop offset="1" stop-color="#FFF6D8" stop-opacity="0"/></radialGradient>'
         '<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF6D8" stop-opacity="0.38"/><stop offset="1" stop-color="#FFF6D8" stop-opacity="0"/></linearGradient></defs>',
         f'<rect x="0" y="0" width="{W}" height="620" fill="url(#nsky)"/>']
    for k, (sx, sy) in enumerate(((210, 60), (380, 34), (560, 70), (700, 40), (830, 84), (300, 100), (640, 22), (470, 96))):
        o = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 2.4 + k * 1.7))
        g.append(f'<circle cx="{sx}" cy="{sy}" r="3" fill="#FFFFFF" opacity="{o:.2f}"/>')
    return ''.join(g)

def beams(t):
    g = []
    for side, tx in enumerate(TOWER_X):
        base = 28 if side == 0 else -28
        ang = base + 14 * math.sin(t * 0.9 + side * 1.9)
        g.append(f'<g transform="translate({tx},84) rotate({ang:.1f})"><path d="M-40,0 L40,0 L170,640 L-170,640 Z" fill="url(#beam)"/></g>')
    return ''.join(g)

def towers(t):
    g = []
    for side, tx in enumerate(TOWER_X):
        g.append(f'<rect x="{tx-7}" y="120" width="14" height="420" fill="#2B3554"/>')
        g.append(f'<rect x="{tx-62}" y="40" width="124" height="86" rx="8" fill="#2B3554"/>')
        for r in range(3):
            for c in range(4):
                bx, by = tx - 45 + c * 30, 58 + r * 25
                fl = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(t * 7 + r * 1.3 + c * 2.1 + side))
                g.append(f'<circle cx="{bx}" cy="{by}" r="10" fill="#FFF6D8" opacity="{fl:.2f}"/>')
        g.append(f'<circle cx="{tx}" cy="84" r="{90 + 8*math.sin(t*3+side):.1f}" fill="url(#glow)" opacity="0.55"/>')
    return ''.join(g)

def far_stands(t, y0=470, y1=640):
    """upper deck crowd with camera flashes."""
    g = [f'<rect x="0" y="{y0}" width="{W}" height="{y1-y0}" fill="#14203F"/>',
         f'<rect x="0" y="{y0}" width="{W}" height="10" fill="#26386A"/>']
    rnd = random.Random(7)
    cols = ['#2A73D9', '#1A845C', '#FFFFFF', '#E9EEF7', '#3E5B9C', '#4DAA7A']
    for r in range(5):
        for c in range(36):
            x = c * 31 + (r % 2) * 15 + 6
            y = y0 + 26 + r * 28
            g.append(f'<circle cx="{x}" cy="{y}" r="8" fill="{cols[rnd.randrange(6)]}" opacity="0.8"/>')
    for k in range(7):
        ph = (t * 1.7 + k * 0.37) % 1.0
        if ph < 0.18:
            fx = (k * 157 + int(t * 1.7 + k * 0.37) * 263) % 1040 + 20
            fy = y0 + 30 + (k * 41 % (y1 - y0 - 50))
            g.append(f'<circle cx="{fx}" cy="{fy}" r="{14*(1-ph/0.18)+4:.1f}" fill="#FFFFFF" opacity="{0.95*(1-ph/0.18):.2f}"/>')
    return ''.join(g)

def field(t, y0=640, y1=1540, dim=0.0):
    g = []
    n = 9
    ys = [y0 + (y1 - y0) * ((k / n) ** 1.35) for k in range(n + 1)]
    for k in range(n):
        g.append(f'<rect x="0" y="{ys[k]:.1f}" width="{W}" height="{ys[k+1]-ys[k]+1:.1f}" fill="{TURF1 if k % 2 == 0 else TURF2}"/>')
    vx, vy = 540, y0 - 900
    for k in range(-6, 7):
        bx = 540 + k * 230
        k0 = (y0 - vy) / (y1 - vy)
        tx = vx + (bx - vx) * k0
        g.append(f'<line x1="{tx:.1f}" y1="{y0}" x2="{bx:.1f}" y2="{y1}" stroke="#FFFFFF" stroke-width="5" opacity="0.55"/>')
    g.append(f'<rect x="0" y="{y0}" width="{W}" height="12" fill="#FFFFFF" opacity="0.6"/>')
    if dim:
        g.append(f'<rect x="0" y="{y0}" width="{W}" height="{y1-y0}" fill="{NAVY}" opacity="{dim:.2f}"/>')
    return ''.join(g)

# ---------------- score bug + scene tag ----------------
CLOCK0 = 134  # 2:14 left in the 4th

def score_bug(t, home, away, final=False):
    x0, y0, h = 40, 118, 84
    parts = []
    def block(x, wdt, fill):
        parts.append(f'<rect x="{x:.1f}" y="{y0}" width="{wdt:.1f}" height="{h}" fill="{fill}"/>')
    # panel
    parts.append(f'<rect x="{x0}" y="{y0}" width="1000" height="{h}" rx="14" fill="{NAVY}" stroke="#33477E" stroke-width="3"/>')
    x = x0
    block(x + 3, 150, BLUE); parts.append(T(x + 78, y0 + 62, 'YOU', 'STekoBold', 58, WHITE))
    x += 153
    block(x, 104, WHITE); parts.append(T(x + 52, y0 + 66, str(home), 'STekoBold', 70, NAVY))
    x += 104
    block(x, 150, RED); parts.append(T(x + 75, y0 + 62, 'RIVAL', 'STekoBold', 58, WHITE))
    x += 150
    block(x, 104, WHITE); parts.append(T(x + 52, y0 + 66, str(away), 'STekoBold', 70, NAVY))
    x += 104
    # the label
    parts.append(T(x + 120, y0 + 60, 'REVIEWS', 'STekoBold', 50, MINT, extra='letter-spacing="2"'))
    if final:
        parts.append(f'<rect x="{x0+800}" y="{y0+14}" width="184" height="{h-28}" rx="10" fill="{GOLD}"/>' + T(x0 + 892, y0 + 62, 'FINAL', 'STekoBold', 54, NAVY))
    else:
        left = max(0, CLOCK0 - int(t))
        clock = f'{left // 60}:{left % 60:02d}'
        parts.append(T(x0 + 828, y0 + 60, '4TH', 'STekoBold', 50, WHITE))
        parts.append(f'<rect x="{x0+866}" y="{y0+16}" width="118" height="{h-32}" rx="8" fill="#000000" opacity="0.35"/>')
        parts.append(T(x0 + 925, y0 + 60, clock, 'STekoBold', 54, AMBER))
    # rounded corners: clip
    return (f'<clipPath id="bugclip"><rect x="{x0}" y="{y0}" width="1000" height="{h}" rx="14"/></clipPath>'
            f'<g clip-path="url(#bugclip)">{"".join(parts)}</g><rect x="{x0}" y="{y0}" width="1000" height="{h}" rx="14" fill="none" stroke="#33477E" stroke-width="3"/>')

def scene_tag(text, lt, color=GREEN):
    k = ease(lt / 0.45)
    size = 54
    wd = tw(text, 'STekoBold', size) + 70
    x = 40 - 420 * (1 - k)
    y = 226
    return (f'<g opacity="{k:.2f}"><rect x="{x:.1f}" y="{y}" width="84" height="76" rx="12" fill="{color}"/>'
            + football(x + 42, y + 38, 0.52, -30 + 8 * math.sin(lt * 4))
            + f'<rect x="{x+92:.1f}" y="{y}" width="{wd:.1f}" height="76" rx="12" fill="{WHITE}"/>'
            + T(f'{x+92+wd/2:.1f}', y + 58, esc(text), 'STekoBold', size, NAVY, extra='letter-spacing="2"') + '</g>')

# ---------------- bottom: ribbon board + crowd doing the wave (always moving) ----------------
CROWD_ROWS = [(1792, 0.9, 15), (1898, 1.0, 0), (2010, 1.1, 30)]
SKINS = ['#F1C7A3', '#C68863', '#8D5A3B', '#E0A97F', '#5E3B26', '#F6D5B8', '#A86F4C']
HAIRS = ['#2B1A12', '#7A4325', '#1E1410', '#C9923E', '#3D2A1E', '#111111']
SHIRTS = [BLUE, '#FFFFFF', GREEN, '#1F4FA3', '#4DAA7A', '#FFFFFF', '#2A73D9']

def fan(x, base, s, skin, hair, shirt, lift, t, k, prop):
    """head + shoulders fan, seen from the field. lift 0..1 = wave height."""
    up = lift
    yb = base - 28 * up * s
    g = [f'<g transform="translate({x:.1f},{yb:.1f}) scale({s:.2f})">']
    # arms (behind torso when down, raised when up)
    for sgn in (-1, 1):
        shx, shy = sgn * 38, -92
        ang = math.radians(lerp(200 if sgn < 0 else -20, 255 if sgn < 0 else -75, up))
        ln1 = 52
        ex, ey = shx + ln1 * math.cos(ang), shy + ln1 * -math.sin(ang) * -1
        # elbow then hand straight up when raised, hanging when down
        if up < 0.05:
            ex, ey, hx, hy = shx + sgn * 8, shy + 46, shx + sgn * 6, shy + 80
        else:
            ex = shx + sgn * lerp(10, 22, up); ey = shy + lerp(46, -50, up)
            hx = shx + sgn * lerp(6, 16, up); hy = shy + lerp(80, -104, up)
        g.append(f'<path d="M{shx},{shy} L{ex:.1f},{ey:.1f} L{hx:.1f},{hy:.1f}" stroke="{shirt}" stroke-width="22" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
        g.append(f'<path d="M{ex:.1f},{ey:.1f} L{hx:.1f},{hy:.1f}" stroke="{skin}" stroke-width="16" fill="none" stroke-linecap="round"/>')
        if prop == 'finger' and sgn > 0 and up > 0.05:
            g.append(f'<g transform="translate({hx:.1f},{hy:.1f})"><rect x="-17" y="-26" width="34" height="40" rx="8" fill="{GOLD}"/><rect x="-7" y="-70" width="14" height="50" rx="7" fill="{GOLD}"/></g>')
        elif prop == 'pom':
            g.append(''.join(f'<circle cx="{hx + 10*math.cos(a + t*4):.1f}" cy="{hy + 10*math.sin(a + t*4):.1f}" r="11" fill="{MINT if sgn<0 else BLUE}"/>' for a in (0, 2.1, 4.2)))
        else:
            g.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="10" fill="{skin}"/>')
    g.append(f'<path d="M-48,0 L-46,-82 Q-44,-100 -24,-102 L24,-102 Q44,-100 46,-82 L48,0 Z" fill="{shirt}" stroke="{shade(shirt,0.8)}" stroke-width="2"/>')
    g.append(f'<path d="M-14,-102 Q0,-88 14,-102" stroke="{shade(shirt,0.75)}" stroke-width="4" fill="none"/>')
    g.append(f'<rect x="-9" y="-118" width="18" height="18" fill="{skin}"/>')
    g.append(f'<ellipse cx="0" cy="-142" rx="27" ry="31" fill="{skin}"/>')
    g.append(f'<path d="M-28,-144 C-30,-180 30,-180 28,-144 C22,-158 10,-162 0,-162 C-10,-162 -22,-158 -28,-144 Z" fill="{hair}"/>')
    if up > 0.4:
        g.append(f'<ellipse cx="0" cy="-128" rx="8" ry="7" fill="#7A2E24"/>')
    else:
        g.append(f'<path d="M-8,-130 Q0,-124 8,-130" stroke="#7A2E24" stroke-width="3" fill="none" stroke-linecap="round"/>')
    g.append(f'<circle cx="-10" cy="-146" r="3" fill="{INK}"/><circle cx="10" cy="-146" r="3" fill="{INK}"/>')
    if k % 4 == 1:  # face paint stripes
        g.append(f'<rect x="-22" y="-142" width="8" height="12" rx="2" fill="{BLUE}"/><rect x="14" y="-142" width="8" height="12" rx="2" fill="{GREEN}"/>')
    g.append('</g>')
    return ''.join(g)

def ribbon(t, y=1540):
    g = [f'<rect x="0" y="{y}" width="{W}" height="58" fill="#070D1F"/>',
         f'<rect x="0" y="{y}" width="{W}" height="4" fill="{MINT}"/><rect x="0" y="{y+54}" width="{W}" height="4" fill="{MINT}"/>']
    off = (t * 160) % 120
    for k in range(-1, 11):
        x = k * 120 + off
        c = [BLUE, GREEN, GOLD][(k + int(t * 160 // 120)) % 3]
        g.append(f'<path d="M{x:.1f},{y+12} l26,17 l-26,17 h18 l26,-17 l-26,-17 Z" fill="{c}"/>')
        g.append(star(x + 82, y + 29, 14, WHITE))
    return ''.join(g)

def crowd(t, cheer=False):
    g = [f'<clipPath id="stands"><rect x="0" y="1600" width="{W}" height="{H-1600}"/></clipPath><g clip-path="url(#stands)">',
         f'<rect x="0" y="1598" width="{W}" height="{H-1598}" fill="#1A2C5C"/>']
    for k in range(4):
        g.append(f'<rect x="0" y="{1640 + k*80}" width="{W}" height="10" fill="#23397A"/>')
    rnd = random.Random(11)
    speed = 480  # px per second for the wave
    for r, (base, s, offx) in enumerate(CROWD_ROWS):
        n = 10
        for c in range(n):
            x = 54 + offx + c * 108 + (r % 2) * 20
            if x > W + 30: continue
            phase = (t * speed - x - r * 60) % 1080
            d = phase - 540
            lift = math.exp(-(d / 170) ** 2)
            if cheer:
                lift = max(lift, 0.55 + 0.45 * math.sin(t * 7 + c * 1.3 + r))
            bob = 3 * math.sin(t * 5 + c + r)
            prop = 'finger' if (c + r) % 5 == 2 else ('pom' if (c * 3 + r) % 7 == 3 else None)
            g.append(fan(x, base + bob, s, SKINS[rnd.randrange(7)], HAIRS[rnd.randrange(6)], SHIRTS[rnd.randrange(7)], lift, t, c + r, prop))
    g.append('</g>')
    return ''.join(g)

def bottom(t, cheer=False):
    return ribbon(t) + crowd(t, cheer)

# ---------------- caption lower third ----------------
CAP_LABEL = ['GAME NIGHT', 'PLAY-BY-PLAY', 'SIDELINE', 'REPLAY', 'THE NEW PLAY', 'COMEBACK']
def caption(lines, lt, label):
    size, lh = 50, 66
    for ln in lines:
        wl = sum(tw(s, 'SMontXB', size) for s, _ in ln)
        assert wl <= 880, (ln, wl)
    bh = 50 + lh * len(lines)
    k = ease((lt - 0.12) / 0.4)
    y0 = 1500 - bh
    x0 = 50
    wbox = 980
    g = [f'<g transform="translate({(1-k)*-1100:.1f},0)">']
    g.append(f'<rect x="{x0+8}" y="{y0+8}" width="{wbox}" height="{bh}" rx="16" fill="#000000" opacity="0.3"/>')
    g.append(f'<rect x="{x0}" y="{y0}" width="{wbox}" height="{bh}" rx="16" fill="{NAVY}" stroke="{BLUE}" stroke-width="4"/>')
    g.append(f'<rect x="{x0}" y="{y0}" width="14" height="{bh}" rx="7" fill="{MINT}"/>')
    lw = tw(label, 'STekoBold', 40) + 44
    g.append(f'<rect x="{x0+44}" y="{y0-30}" width="{lw:.1f}" height="50" rx="10" fill="{BLUE}"/>' + T(f'{x0+44+lw/2:.1f}', y0 + 7, label, 'STekoBold', 40, WHITE, extra='letter-spacing="2"'))
    for j, ln in enumerate(lines):
        wl = sum(tw(s, 'SMontXB', size) for s, _ in ln)
        x = x0 + 14 + (wbox - 14) / 2 - wl / 2
        y = y0 + 38 + 44 + j * lh
        spans = ''.join(f'<tspan fill="{MINT if hl else WHITE}">{esc(s)}</tspan>' for s, hl in ln)
        g.append(f'<text x="{x:.1f}" y="{y}" font-family="SMontXB" font-size="{size}" xml:space="preserve">{spans}</text>')
    g.append('</g>')
    return ''.join(g)

def L(*parts):
    return [(p, False) if isinstance(p, str) else (p[0], True) for p in parts]

CAPTIONS = [
    [L("Fourth quarter, and you're"), L(("way behind",), ' on reviews.')],
    [L('You do great work, but happy'), L('customers ', ('rarely leave reviews',), '.')],
    [L('New customers check reviews,'), L('then ', ('call the shop with more',), '.')],
    [L('The missed play? ', ), L(('Nobody asked',), ' for a review.')],
    [L('New play: an ', ('auto text',), ' after'), L('every job ', ('asks for a review',), '.')],
    [L('Every happy customer gets'), L('asked, and ', ('reviews pile up',), '.')],
]

# ---------------- reusable pieces ----------------
def phone(x, y, w, h, inner, rot=0):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f})">'
            f'<rect x="10" y="12" width="{w}" height="{h}" rx="46" fill="#000000" opacity="0.3"/>'
            f'<rect x="0" y="0" width="{w}" height="{h}" rx="46" fill="{INK}"/>'
            f'<rect x="14" y="14" width="{w-28}" height="{h-28}" rx="34" fill="{WHITE}"/>'
            f'<rect x="{w/2-50:.1f}" y="26" width="100" height="22" rx="11" fill="{INK}"/>'
            f'{inner}</g>')

def bubble(x, y, wdt, hgt, fill, tail='left', stroke=None):
    st = f' stroke="{stroke}" stroke-width="4"' if stroke else ''
    if tail == 'left':
        tp = f'M{x+50},{y+hgt-2} L{x+30},{y+hgt+34} L{x+92},{y+hgt-2} Z'
    elif tail == 'right':
        tp = f'M{x+wdt-50},{y+hgt-2} L{x+wdt-30},{y+hgt+34} L{x+wdt-92},{y+hgt-2} Z'
    else:
        tp = ''
    return (f'<path d="{tp}" fill="{fill}"{st}/><rect x="{x}" y="{y}" width="{wdt}" height="{hgt}" rx="24" fill="{fill}"{st}/>'
            + (f'<path d="{tp}" fill="{fill}"/>' if stroke and tp else ''))

def example_tag(x, y, color=GREY, bg=None, size=30):
    wd = tw('example', 'SMontBold', size) + 32
    b = f'<rect x="{x-wd/2:.1f}" y="{y-size}" width="{wd:.1f}" height="{size+14}" rx="{(size+14)/2:.1f}" fill="{bg}"/>' if bg else ''
    return b + T(x, y, 'example', 'SMontBold', size, color)

# ---------------- scoreboard (big, on posts) ----------------
def big_board(x, y, wdt, hgt, home, away, t, header='REVIEW BOWL', flash_home=False):
    g = [f'<rect x="{x+wdt*0.28-14:.1f}" y="{y+hgt}" width="28" height="{640-y-hgt+700:.1f}" fill="#2B3554"/>',
         f'<rect x="{x+wdt*0.72-14:.1f}" y="{y+hgt}" width="28" height="{640-y-hgt+700:.1f}" fill="#2B3554"/>']
    g.append(f'<rect x="{x}" y="{y}" width="{wdt}" height="{hgt}" rx="22" fill="#0A1124" stroke="#3A4C80" stroke-width="8"/>')
    g.append(f'<rect x="{x+24}" y="{y+22}" width="{wdt-48}" height="80" rx="12" fill="{BLUE}"/>')
    g.append(T(x + wdt / 2, y + 86, header, 'SGrad', 58, WHITE, extra='letter-spacing="3"'))
    cw = (wdt - 72) / 2
    for side, (name, val, col) in enumerate((('YOUR SHOP', home, MINT), ('RIVAL CO.', away, '#FF8A8A'))):
        cx = x + 24 + cw / 2 + side * (cw + 24)
        g.append(T(f'{cx:.1f}', y + 162, name, 'STekoBold', 58, col, extra='letter-spacing="2"'))
        g.append(f'<rect x="{cx-cw/2+20:.1f}" y="{y+184}" width="{cw-40:.1f}" height="{hgt-290:.1f}" rx="14" fill="#000000" stroke="#1F2A48" stroke-width="4"/>')
        glow = 1.0
        if side == 0 and flash_home:
            glow = 0.7 + 0.3 * math.sin(t * 14)
        g.append(T(f'{cx:.1f}', f'{y+184+(hgt-290)/2+(hgt-290)*0.27:.1f}', str(val), 'STekoBold', int((hgt-290)*0.78), AMBER, extra=f'opacity="{glow:.2f}"'))
    g.append(stars(x + wdt / 2 - 2 * 30, y + hgt - 58, 16, 5, 30, GOLD))
    return ''.join(g)

# ---------------- scenes ----------------
def scene1(lt, t):
    g = [field(t)]
    bx, by, bw, bh = 140, 340, 800, 520
    g.append(big_board(bx, by, bw, bh, 3, 48, t))
    g.append(example_tag(bx + bw - 90, by + bh - 40, '#9BA8C7', None, 28))
    # hook slabs
    k1 = back((lt - 0.15) / 0.5); k2 = back((lt - 0.35) / 0.5)
    g.append(f'<g transform="translate(540,960) rotate(-3) scale({max(0.01,k1):.3f})">'
             f'<rect x="-430" y="-78" width="860" height="140" rx="18" fill="{RED}" stroke="{WHITE}" stroke-width="6"/>'
             + T(0, 34, "YOU'RE LOSING", 'SMontBlack', 96, WHITE) + '</g>')
    g.append(f'<g transform="translate(540,1104) rotate(-3) scale({max(0.01,k2):.3f})">'
             f'<rect x="-380" y="-70" width="760" height="128" rx="18" fill="{WHITE}" stroke="{NAVY}" stroke-width="6"/>'
             + T(0, 28, 'ON REVIEWS.', 'SMontBlack', 90, NAVY) + '</g>')
    # football arc across the field
    ph = (lt / 3.2)
    fx = lerp(-80, 1160, ph); fy = 1252 - 22 * math.sin(math.pi * ph)
    g.append(football(fx, fy, 0.9, ph * 720))
    g.append(caption(CAPTIONS[0], lt, CAP_LABEL[0]))
    return ''.join(g)

COMMENTATOR_A = dict(skin='#8D5A3B', hair='#1E1410', hairstyle='short', outfit='suit', jacket='#233D73', tie='#2A73D9', pocket='#FFFFFF', trousers='#2E3445', headset='#2B2F3E')
COMMENTATOR_B = dict(skin='#F1C7A3', hair='#7A4325', hairstyle='long', outfit='suit', jacket='#1A845C', tie=None, shirt='#FFFFFF', pocket='#FFFFFF', trousers='#2E3445', headset='#2B2F3E', earrings=True)

def booth(t, lt, poseA, poseB, moodA, moodB, desk_y=1190):
    g = []
    # press box wall + window onto the field
    g.append(f'<rect x="0" y="330" width="{W}" height="1210" fill="#22325E"/>')
    g.append(f'<rect x="50" y="350" width="980" height="420" rx="18" fill="#0A1430" stroke="#5B6C9A" stroke-width="10"/>')
    g.append(f'<clipPath id="win"><rect x="55" y="355" width="970" height="410" rx="14"/></clipPath><g clip-path="url(#win)">')
    g.append(f'<rect x="55" y="355" width="970" height="200" fill="#14203F"/>')
    rnd = random.Random(3)
    for r in range(4):
        for c in range(34):
            g.append(f'<circle cx="{60 + c*29 + (r%2)*14}" cy="{380 + r*26}" r="7" fill="{rnd.choice([BLUE, GREEN, WHITE, "#3E5B9C"])}" opacity="0.7"/>')
    g.append(f'<rect x="55" y="500" width="970" height="370" fill="{TURF1}"/>')
    for k in range(9):
        g.append(f'<line x1="{80+k*120}" y1="500" x2="{40+k*125}" y2="870" stroke="#FFFFFF" stroke-width="4" opacity="0.5"/>')
    # tiny players running (they move)
    for k in range(6):
        px = (180 + k * 150 + t * (40 if k % 2 else -40)) % 1000 + 40
        py = 640 + (k % 3) * 60
        col = BLUE if k % 2 else RED
        g.append(f'<circle cx="{px:.1f}" cy="{py-22}" r="8" fill="{WHITE}"/><rect x="{px-9:.1f}" y="{py-14}" width="18" height="22" rx="5" fill="{col}"/>'
                 f'<path d="M{px-5:.1f},{py+8} l{-5+5*math.sin(t*12+k):.1f},14 M{px+5:.1f},{py+8} l{5-5*math.sin(t*12+k):.1f},14" stroke="{col}" stroke-width="5" stroke-linecap="round"/>')
    g.append('</g>')
    # commentators
    g.append(figure(310, desk_y + 390, 1.5, COMMENTATOR_A, poseA, t, moodA))
    g.append(figure(770, desk_y + 390, 1.5, COMMENTATOR_B, poseB, t + 0.7, moodB))
    # desk
    g.append(f'<rect x="20" y="{desk_y-20}" width="1040" height="40" rx="12" fill="#3B4F86"/>')
    g.append(f'<rect x="40" y="{desk_y+16}" width="1000" height="{1540-desk_y-16}" fill="#2A3B6B"/>')
    g.append(f'<rect x="40" y="{desk_y+16}" width="1000" height="10" fill="#1E2C55"/>')
    # mics on desk
    for mx in (300, 800):
        g.append(f'<rect x="{mx-24}" y="{desk_y-34}" width="48" height="16" rx="6" fill="#2B2F3E"/><rect x="{mx-4}" y="{desk_y-96}" width="8" height="64" fill="#2B2F3E"/>'
                 f'<rect x="{mx-16}" y="{desk_y-140}" width="32" height="52" rx="16" fill="#4A5068"/>')
    # papers + coffee
    g.append(f'<rect x="90" y="{desk_y-30}" width="110" height="14" rx="3" fill="{WHITE}" transform="rotate(-4 145 {desk_y-23})"/>')
    g.append(f'<rect x="930" y="{desk_y-64}" width="44" height="52" rx="8" fill="{WHITE}"/><path d="M974,{desk_y-52} q22,4 0,24" stroke="{WHITE}" stroke-width="7" fill="none"/>')
    for k in range(3):  # steam
        ph = (t * 0.8 + k * 0.33) % 1.0
        g.append(f'<path d="M{942+k*10},{desk_y-74-ph*50:.1f} q-8,-12 0,-24" stroke="#FFFFFF" stroke-width="4" fill="none" opacity="{0.6*(1-ph):.2f}" stroke-linecap="round"/>')
    return ''.join(g)

def scene2(lt, t):
    g = [booth(t, lt, 'deskpoint', 'desk', 'calm', 'worried')]
    # stat graphic on the window
    k = back((lt - 0.2) / 0.5)
    g.append(f'<g transform="translate(540,474) scale({max(0.01,k):.3f})">'
             f'<rect x="-420" y="-90" width="840" height="190" rx="22" fill="{WHITE}" stroke="{BLUE}" stroke-width="6"/>'
             + T(-200, -14, 'HAPPY CUSTOMERS', 'STekoBold', 48, NAVY)
             + T(200, -14, 'REVIEWS', 'STekoBold', 48, NAVY)
             + T(-200, 82, 'LOTS', 'STekoBold', 96, GREEN) + T(200, 82, '3', 'STekoBold', 96, RED)
             + f'<line x1="0" y1="-56" x2="0" y2="90" stroke="#D5DAE5" stroke-width="4"/></g>')
    k2 = back((lt - 0.8) / 0.45)
    g.append(f'<g transform="translate(540,656) scale({max(0.01,k2):.3f})"><rect x="-330" y="-46" width="660" height="92" rx="46" fill="{GOLD}"/>'
             f'<rect x="-296" y="-22" width="28" height="40" rx="14" fill="{NAVY}"/><path d="M-298,6 q16,22 32,0 M-282,28 v10" stroke="{NAVY}" stroke-width="5" fill="none" stroke-linecap="round"/>'
             + T(24, 14, 'Great work. Zero reviews!', 'SMontXB', 40, NAVY) + '</g>')
    g.append(caption(CAPTIONS[1], lt, CAP_LABEL[1]))
    return ''.join(g)

CUSTOMER = dict(skin='#C68863', hair='#2B1A12', hairstyle='curly', outfit='cardigan', top='#FFFFFF', cardigan='#D64545', jeans='#2E4C80', shoes='#FFFFFF', earrings=True)
OWNER = dict(skin='#E0A97F', hair='#3D2A1E', hairstyle='cap', outfit='polo', tee=GREEN, accent=BLUE, trousers='#C8B28A', shoes='#5B4636', logo=WHITE)

def listing(x, y, w, name, rating, count, hot, lt, t):
    g = []
    bg = '#FFFFFF'
    g.append(f'<rect x="{x}" y="{y}" width="{w}" height="186" rx="20" fill="{bg}" stroke="{GREEN if hot else "#D5DAE5"}" stroke-width="{5 if hot else 3}"/>')
    g.append(T(x + 28, y + 52, name, 'SMontXB', 36, NAVY, 'start'))
    g.append(T(x + 28, y + 100, rating, 'SMontXB', 32, NAVY, 'start'))
    g.append(stars(x + 112, y + 89, 14, 5, 31))
    g.append(T(x + 28, y + 148, f'{count} reviews', 'SMontBold', 30, GREY, 'start'))
    bw = 130
    if hot:
        pulse = 1 + 0.05 * math.sin(t * 8)
        g.append(f'<g transform="translate({x+w-28-bw/2},{y+124}) scale({pulse:.3f})"><rect x="{-bw/2}" y="-32" width="{bw}" height="64" rx="32" fill="{GREEN}"/>' + T(0, 12, 'Call', 'SMontXB', 32, WHITE) + '</g>')
    else:
        g.append(f'<rect x="{x+w-28-bw}" y="{y+92}" width="{bw}" height="64" rx="32" fill="#E9ECF2"/>' + T(x + w - 28 - bw / 2, y + 136, 'Call', 'SMontXB', 32, '#9AA2B4'))
    return ''.join(g)

def scene3(lt, t):
    g = [field(t, dim=0.15)]
    # sideline bench in the back
    g.append(f'<rect x="0" y="760" width="{W}" height="40" fill="#1E2C55" opacity="0.7"/>')
    g.append(figure(250, 1290, 1.22, CUSTOMER, 'look', t, 'calm'))
    pw, ph = 470, 820
    px, py = 560, 380
    inner = [f'<rect x="34" y="70" width="{pw-68}" height="64" rx="32" fill="#F0F2F6"/>',
             f'<circle cx="74" cy="102" r="14" fill="none" stroke="{GREY}" stroke-width="5"/><line x1="84" y1="112" x2="96" y2="124" stroke="{GREY}" stroke-width="5" stroke-linecap="round"/>',
             T(112, 114, 'shops near me', 'SMontBold', 32, GREY, 'start')]
    k1 = ease((lt - 0.2) / 0.4); k2 = ease((lt - 0.5) / 0.4)
    inner.append(f'<g opacity="{k1:.2f}">' + listing(24, 160, pw - 48, 'Rival Co.', '4.8', 212, True, lt, t) + '</g>')
    inner.append(f'<g opacity="{k2*0.55:.2f}">' + listing(24, 370, pw - 48, 'Your Shop', '5.0', 3, False, lt, t) + '</g>')
    # tap ripple on rival's call
    if lt > 1.4:
        rp = ((lt - 1.4) * 1.3) % 1.0
        inner.append(f'<circle cx="{pw-24-28-65}" cy="284" r="{44+18*rp:.1f}" fill="none" stroke="{GREEN}" stroke-width="5" opacity="{1-rp:.2f}"/>')
    inner.append(f'<rect x="24" y="580" width="{pw-48}" height="150" rx="20" fill="#E8F0FC"/>')
    inner.append(T(pw / 2, 640, 'More reviews,', 'SMontXB', 34, NAVY) + T(pw / 2, 688, 'more trust.', 'SMontXB', 34, BLUE))
    inner.append(example_tag(pw / 2, 778, GREY, None, 28))
    g.append(phone(px, py, pw, ph, ''.join(inner), 2))
    g.append(caption(CAPTIONS[2], lt, CAP_LABEL[2]))
    return ''.join(g)

def shopfront(t):
    g = [f'<rect x="0" y="330" width="{W}" height="1210" fill="#E8DCC8"/>']
    # brick pattern
    for r in range(22):
        y = 340 + r * 40
        off = 0 if r % 2 else 50
        for c in range(-1, 12):
            g.append(f'<rect x="{c*100+off+4}" y="{y+4}" width="92" height="32" rx="3" fill="#D9C7AA"/>')
    g.append(f'<rect x="190" y="356" width="700" height="96" rx="14" fill="{NAVY}"/>' + T(540, 426, 'YOUR SHOP', 'SGrad', 60, WHITE, extra='letter-spacing="4"'))
    # awning
    for k in range(10):
        g.append(f'<path d="M{90+k*90},478 h90 v64 q-45,28 -90,0 Z" fill="{BLUE if k%2==0 else WHITE}"/>')
    g.append(f'<rect x="80" y="468" width="920" height="16" rx="6" fill="#1F4FA3"/>')
    g.append(f'<rect x="100" y="600" width="400" height="400" rx="10" fill="#BFE0F5" stroke="#3B4F86" stroke-width="12"/>')
    g.append(f'<path d="M130,660 l110,-36 M150,720 l160,-56" stroke="#FFFFFF" stroke-width="12" opacity="0.6" stroke-linecap="round"/>')
    g.append(f'<rect x="640" y="600" width="300" height="620" rx="10" fill="#3B4F86"/><rect x="664" y="624" width="252" height="250" rx="6" fill="#BFE0F5"/>'
             f'<circle cx="890" cy="980" r="12" fill="{GOLD}"/>')

    g.append(f'<rect x="0" y="1220" width="{W}" height="320" fill="#B9B4AC"/><rect x="0" y="1220" width="{W}" height="12" fill="#9E988F"/>')
    for k in range(6):
        g.append(f'<line x1="{k*200+60}" y1="1232" x2="{k*200+20}" y2="1540" stroke="#A7A198" stroke-width="5"/>')
    return ''.join(g)

def scene4(lt, t):
    slow = t * 0.45 + 3  # slow motion replay
    g = [shopfront(slow)]
    g.append(figure(270, 1290, 1.15, OWNER, 'wave', slow, 'happy'))
    g.append(figure(830, 1290, 1.15, CUSTOMER, 'carry', slow + 0.4, 'happy', flip=False))
    g.append(bubble(60, 574, 400, 96, WHITE, 'left', NAVY) + T(260, 637, 'Thanks, see ya!', 'SMontXB', 38, NAVY))
    g.append(bubble(620, 574, 400, 96, WHITE, 'right', NAVY) + T(820, 637, 'Loved it, thanks!', 'SMontXB', 38, NAVY))
    # telestrator: circle around the owner + tag
    k = ease((lt - 0.6) / 0.9)
    circ = 2 * math.pi * 230
    g.append(f'<ellipse cx="272" cy="1012" rx="148" ry="262" fill="none" stroke="{GOLD}" stroke-width="10" stroke-linecap="round" '
             f'stroke-dasharray="{circ:.0f}" stroke-dashoffset="{circ*(1-k):.0f}"/>')
    k2 = ease((lt - 1.5) / 0.5)
    if k2 > 0:
        nw = tw('NEVER ASKED', 'STekoBold', 48) + 34
        g.append(f'<g opacity="{k2:.2f}"><rect x="{588-nw/2:.1f}" y="1150" width="{nw:.1f}" height="76" rx="14" fill="{RED}" stroke="{WHITE}" stroke-width="5"/>'
                 + T(588, 1203, 'NEVER ASKED', 'STekoBold', 48, WHITE, extra='letter-spacing="1"') + '</g>')
    # replay frame: tint, scanlines, bug
    g.append(f'<rect x="0" y="330" width="{W}" height="1210" fill="#2A73D9" opacity="0.10"/>')
    sl = ''.join(f'<rect x="0" y="{330+k*12}" width="{W}" height="3" fill="#000000" opacity="0.05"/>' for k in range(100))
    g.append(sl)
    blink = 0.5 + 0.5 * math.sin(t * 6)
    smw = tw('SLOW-MO', 'STekoBold', 52)
    bw_ = 26 + 50 + 18 + smw + 30
    bx_ = 1040 - bw_
    g.append(f'<rect x="{bx_:.1f}" y="226" width="{bw_:.1f}" height="76" rx="12" fill="{NAVY}" stroke="#33477E" stroke-width="3"/>'
             f'<path d="M{bx_+26:.1f},264 l24,-16 v32 Z M{bx_+52:.1f},264 l24,-16 v32 Z" fill="{GOLD}" opacity="{0.4+0.6*blink:.2f}"/>'
             + T(f'{bx_+94:.1f}', 284, 'SLOW-MO', 'STekoBold', 52, WHITE, 'start'))
    g.append(caption(CAPTIONS[3], lt, CAP_LABEL[3]))
    return ''.join(g)

def lockers(t):
    g = [f'<rect x="0" y="330" width="{W}" height="1210" fill="#1F3A73"/>']
    for k in range(9):
        x = k * 122 + 6
        g.append(f'<rect x="{x}" y="340" width="112" height="1200" rx="6" fill="#2A4E95" stroke="#173066" stroke-width="4"/>')
        for v in range(4):
            g.append(f'<rect x="{x+30}" y="{370+v*16}" width="52" height="6" rx="3" fill="#173066"/>')
    g.append(f'<rect x="0" y="1380" width="{W}" height="160" fill="#173066"/>')
    return ''.join(g)

def scene5(lt, t):
    g = [lockers(t)]
    bx, by, bw, bh = 60, 370, 960, 600
    g.append(f'<rect x="{bx-14}" y="{by-14}" width="{bw+28}" height="{bh+28}" rx="18" fill="#8A5A34"/>')
    g.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="8" fill="#1F4D3A"/>')
    g.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="8" fill="#FFFFFF" opacity="0.04"/>')
    # endzone stripe
    nodes = [(170, 800, 'JOB DONE', 'check'), (400, 560, 'AUTO TEXT', 'chat'), (630, 800, 'TAP LINK', 'tap'), (870, 560, 'REVIEW!', 'star')]
    # obstacles (X's) that the play gets past
    for (xx, yy, lab) in ((150, 520, 'busy'), (530, 450, 'awkward'), (830, 820, 'forgot')):
        g.append(f'<path d="M{xx-24},{yy-24} l48,48 M{xx+24},{yy-24} l-48,48" stroke="#F2B8B8" stroke-width="9" stroke-linecap="round"/>')
        g.append(T(xx, yy + 64, lab, 'SGrad', 30, '#F2B8B8'))
    # route
    k = ease((lt - 0.3) / 1.8)
    pts = [(n[0], n[1]) for n in nodes]
    d = f'M{pts[0][0]},{pts[0][1]}'
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        d += f' Q{(x1+x2)/2},{min(y1,y2)-80} {x2},{y2}'
    length = 1300
    g.append(f'<path d="{d}" stroke="#FFFFFF" stroke-width="8" fill="none" stroke-dasharray="22 16" opacity="0.9"/>')
    g.append(f'<path d="{d}" stroke="#1F4D3A" stroke-width="12" fill="none" stroke-dasharray="{length}" stroke-dashoffset="{-length*k:.0f}"/>')
    for j, (nx, ny, lab, ic) in enumerate(nodes):
        kn = back((lt - 0.2 - j * 0.45) / 0.4)
        if kn <= 0.01: continue
        g.append(f'<g transform="translate({nx},{ny}) scale({kn:.3f})">')
        col = GOLD if ic == 'star' else WHITE
        g.append(f'<circle r="58" fill="#1F4D3A" stroke="{col}" stroke-width="9"/>')
        if ic == 'check': g.append(check_icon(2, 4, 1.6, WHITE, 9))
        elif ic == 'chat': g.append(chat_icon(0, -4, 1.15, WHITE))
        elif ic == 'tap': g.append(tap_icon(0, 0, 1.0, WHITE))
        else: g.append(star(0, 2, 34, GOLD))
        lw = tw(lab, 'SGrad', 34) + 30
        g.append(f'<rect x="{-lw/2:.1f}" y="70" width="{lw:.1f}" height="52" rx="10" fill="{col}"/>' + T(0, 108, lab, 'SGrad', 34, '#1F4D3A'))
        g.append('</g>')
    # phone text card under the board
    k3 = ease((lt - 1.2) / 0.5)
    cy = 1020 + 40 * (1 - k3)
    g.append(f'<g opacity="{k3:.2f}" transform="translate(0,{cy-1040:.1f})">'
             f'<rect x="110" y="1040" width="860" height="250" rx="26" fill="{WHITE}" stroke="{BLUE}" stroke-width="5"/>'
             f'<circle cx="180" cy="1110" r="36" fill="{GREEN}"/>' + chat_icon(180, 1108, 0.9, WHITE)
             + T(236, 1100, 'Your Shop', 'SMontXB', 34, NAVY, 'start') + T(236, 1140, 'text, right after the job', 'SMontBold', 30, GREY, 'start')
             + example_tag(890, 1100, GREY, None, 28)
             + f'<rect x="150" y="1170" width="780" height="96" rx="22" fill="#E8F0FC"/>'
             + T(176, 1210, 'Thanks for choosing us today!', 'SMontBold', 31, NAVY, 'start')
             + T(176, 1250, 'Mind leaving a quick review?', 'SMontBold', 31, NAVY, 'start')
             + f'<rect x="748" y="1184" width="164" height="66" rx="33" fill="{BLUE}"/>' + stars(782, 1217, 11, 5, 24, GOLD)
             + '</g>')
    g.append(caption(CAPTIONS[4], lt, CAP_LABEL[4]))
    return ''.join(g)

def scene6(lt, t):
    g = [field(t)]
    # confetti
    rnd = random.Random(5)
    for k in range(60):
        cx = rnd.uniform(0, W); sp = rnd.uniform(160, 320); ph = rnd.uniform(0, 1500)
        cy = 330 + ((lt * sp + ph) % 1210)
        rot = (lt * 300 + k * 40) % 360
        col = rnd.choice([GOLD, MINT, WHITE, BLUE, '#FF8A8A'])
        g.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="16" height="9" fill="{col}" transform="rotate({rot:.0f} {cx:.1f} {cy:.1f})"/>')
    home = int(round(lerp(3, 61, ease((lt - 0.3) / 2.2))))
    bx, by, bw, bh = 140, 340, 800, 470
    g.append(big_board(bx, by, bw, bh, home, 48, t, flash_home=home > 48))
    g.append(example_tag(bx + bw - 90, by + bh - 40, '#9BA8C7', None, 28))
    # review notifications sliding in
    for j in range(3):
        k = back((lt - 0.4 - j * 0.45) / 0.45)
        if k <= 0.01: continue
        y = 1014 + j * 104
        x = 540 + (1 - k) * 700 + (j - 1) * 30
        g.append(f'<g transform="translate({x:.1f},{y})">'
                 f'<rect x="-330" y="-46" width="660" height="92" rx="46" fill="{WHITE}" stroke="{GREEN}" stroke-width="4"/>'
                 f'<circle cx="-280" cy="0" r="30" fill="{GREEN}"/>' + check_icon(-280, 2, 1.0, WHITE, 6)
                 + T(-232, 13, 'New review', 'SMontXB', 34, NAVY, 'start') + stars(30, 0, 17, 5, 38) + '</g>')
    k4 = back((lt - 1.9) / 0.45)
    if k4 > 0.01:
        g.append(f'<g transform="translate(540,880) rotate(-2) scale({k4:.3f})"><rect x="-330" y="-60" width="660" height="116" rx="18" fill="{GOLD}" stroke="{NAVY}" stroke-width="6"/>'
                 + T(0, 26, 'TAKES THE LEAD!', 'STekoBold', 92, NAVY, extra='letter-spacing="2"') + '</g>')
    g.append(caption(CAPTIONS[5], lt, CAP_LABEL[5]))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = [field(t)]
    x, y, w, h = 70, 330, 940, 1150
    # jumbotron posts and frame
    g.append(f'<rect x="{x+w*0.3-16:.0f}" y="{y+h}" width="32" height="80" fill="#2B3554"/><rect x="{x+w*0.7-16:.0f}" y="{y+h}" width="32" height="80" fill="#2B3554"/>')
    g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="26" fill="#0A1124" stroke="#3A4C80" stroke-width="8"/>')
    sx, sy, sw, sh = x + 26, y + 26, w - 52, h - 52
    g.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="14" fill="{BLUE}"/>')
    # LED dot texture
    g.append(f'<defs><pattern id="led" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="6" cy="6" r="1.6" fill="#FFFFFF" opacity="0.10"/></pattern></defs>'
             f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="14" fill="url(#led)"/>')
    # sparkle stars
    for k, (px, py) in enumerate(((180, 420), (900, 440), (150, 1060), (920, 1100), (540, 400))):
        s = 0.6 + 0.4 * math.sin(t * 4 + k * 1.3)
        g.append(star(px, py, 22 * s, WHITE, rot=t * 40))
    kl = ease((lt - 0.1) / 0.5)
    lw = 600; lh = lw * 287 / 900
    g.append(f'<image x="{540-lw/2:.0f}" y="{470 + 30*(1-kl):.0f}" width="{lw}" height="{lh:.0f}" opacity="{kl:.2f}" href="data:image/png;base64,{LOGO}"/>')
    k2 = ease((lt - 0.35) / 0.5)
    g.append(f'<g opacity="{k2:.2f}">' + T(540, 800, 'Want this play', 'SMontBlack', 68, WHITE) + T(540, 884, 'run for you?', 'SMontBlack', 68, WHITE) + '</g>')
    k3 = back((lt - 0.7) / 0.5)
    pulse = 1 + 0.03 * math.sin(t * 6)
    g.append(f'<g transform="translate(540,1006) scale({max(0.01,k3)*pulse:.3f})"><rect x="-246" y="-56" width="492" height="112" rx="56" fill="{NAVY}" opacity="0.35" transform="translate(6,8)"/>'
             f'<rect x="-246" y="-56" width="492" height="112" rx="56" fill="{GOLD}"/>' + T(0, 17, 'Send me a DM', 'SMontXB', 50, NAVY) + '</g>')
    k4 = ease((lt - 1.0) / 0.5)
    g.append(f'<g opacity="{k4:.2f}">' + T(540, 1128, 'thirdhandai.com', 'SMontBold', 42, WHITE)
             + f'<rect x="196" y="1182" width="688" height="80" rx="40" fill="#FFFFFF" opacity="0.16"/>'
             + f'<circle cx="244" cy="1222" r="26" fill="{GREEN}"/>' + check_icon(244, 1224, 0.9, WHITE, 6)
             + T(560, 1234, 'a review ask after every job', 'SMontBold', 34, WHITE) + '</g>')
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]
TAGS = ['GAME NIGHT', 'IN THE BOOTH', 'SIDELINE CAM', 'INSTANT REPLAY', 'THE NEW PLAY', 'COMEBACK', None]
TAG_COL = [GREEN, BLUE, GREEN, RED, GREEN, GREEN, None]

def top_layer(i, t, lt):
    g = []
    if i < 5:
        g.append(score_bug(t, 3, 48))
    elif i == 5:
        home = int(round(lerp(3, 61, ease((lt - 0.3) / 2.2))))
        g.append(score_bug(t, home, 48))
    else:
        g.append(score_bug(t, 61, 48, final=True))
    if TAGS[i]:
        g.append(scene_tag(TAGS[i], lt, TAG_COL[i]))
    return ''.join(g)

def middle_bg(i, t):
    if i in (1, 3, 4):  # their scenes paint their own full middle
        return ''
    return far_stands(t)

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    parts.append(sky(t))
    parts.append(towers(t))
    parts.append(far_stands(t))
    if prev is not None:
        parts.append(SCENE_FN[prev](t - SCENES[prev][0], t))
        parts.append(f'<g opacity="{a:.3f}">{SCENE_FN[i](t - s, t)}</g>')
    else:
        parts.append(SCENE_FN[i](t - s, t))
    parts.append(beams(t))
    parts.append(top_layer(i, t, t - s))
    parts.append(bottom(t, cheer=(i >= 5)))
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
        os.makedirs(outdir, exist_ok=True)
        for tt in [float(x) for x in sys.argv[2:]]:
            svg = frame_svg(tt)
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=svg.encode(), check=True)
        sys.exit()
    N = int(round(DUR * FPS))
    with Pool(4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
