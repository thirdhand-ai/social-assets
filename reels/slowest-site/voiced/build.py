#!/usr/bin/env python3
"""Third Hand AI reel: "The slowest site in the West" (Wild West showdown).
Generates one SVG per video frame, rasterizes with rsvg-convert, then ffmpeg."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMES = os.environ.get('FRAMES_DIR', os.path.join(HERE, 'frames'))

CREAM = '#FFF3D6'; GOLD = '#FFC145'; WOOD = '#5B3420'; WOOD_D = '#3B2013'; WOOD_L = '#7A4A2C'
BLUE = '#2A73D9'; GREEN = '#1A845C'; RED = '#D9453B'; INK = '#2B1A12'; SKIN = '#B9784E'; DENIM = '#2F4A7A'
HAT = '#8A5A33'; HAT_D = '#5E3B1F'

SCENES = [(0.0, 5.93), (5.93, 8.56), (8.56, 11.34), (11.34, 13.56), (13.56, 15.96), (15.96, 20.0), (20.0, 24.05)]
DUR = SCENES[-1][1]
FADE = 0.35

# sky top, mid, horizon per scene; then far mesa, near dune, ground, ground dots
BG = [
    ('#2F93D3', '#86CBEF', '#FBE3B0'),
    ('#3486C6', '#93C9E6', '#F7D59C'),
    ('#D86A33', '#F0A055', '#FAD48C'),
    ('#C24E36', '#E5814A', '#F4BB74'),
    ('#35224F', '#94405A', '#EC8A4D'),
    ('#1B5E8F', '#46A6CF', '#CDEBDD'),
]
LAND = [
    ('#C98A55', '#E0A867', '#EFC283', '#D9A266'),
    ('#C2814E', '#DCA062', '#ECBC7C', '#D59C60'),
    ('#A8573A', '#C97447', '#E1995D', '#C9824C'),
    ('#94472F', '#BA643F', '#D88A55', '#BF7646'),
    ('#4B2A4F', '#7A3D4E', '#A75A4C', '#8C4B45'),
    ('#7E9B8A', '#B9A97A', '#E2C68C', '#CDAF77'),
]

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def ease(x):
    x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

def back(x):
    x = max(0.0, min(1.0, x)); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def lerp(a, b, k): return a + (b - a) * k

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'

def pop(lt, at, dur=0.35):
    return ease((lt - at) / dur)

# ---------- TOP: sun, clouds, vultures ----------
def sun(t, cx=885, cy=150, glow='#FFE9A8', body='#FFD25A'):
    rot = (t * 14) % 360
    rays = []
    for k in range(14):
        a = math.radians(k * 360 / 14)
        L = 150 + 14 * math.sin(t * 3 + k)
        rays.append(f'<path d="M{math.cos(a-0.09)*92:.1f},{math.sin(a-0.09)*92:.1f} L{math.cos(a)*L:.1f},{math.sin(a)*L:.1f} L{math.cos(a+0.09)*92:.1f},{math.sin(a+0.09)*92:.1f}Z" fill="{glow}" opacity="0.55"/>')
    pulse = 1 + 0.03 * math.sin(t * 2.2)
    return (f'<g transform="translate({cx},{cy})"><g transform="rotate({rot:.1f})">{"".join(rays)}</g>'
            f'<circle r="{98*pulse:.1f}" fill="{glow}" opacity="0.45"/><circle r="80" fill="{body}"/>'
            f'<circle r="80" fill="none" stroke="#F2A93B" stroke-width="5" opacity="0.6"/></g>')

def cloud(x, y, s, fill='#FFFFFF', o=0.9):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s})" opacity="{o}" fill="{fill}">'
            '<ellipse cx="0" cy="0" rx="70" ry="30"/><ellipse cx="-50" cy="8" rx="46" ry="24"/>'
            '<ellipse cx="55" cy="6" rx="52" ry="26"/><ellipse cx="10" cy="-20" rx="44" ry="30"/></g>')

CLOUDS = [(0, 92, 1.0, 26), (420, 300, 0.75, 18), (760, 52, 0.7, 22), (250, 210, 0.55, 14)]
def clouds(t, fill='#FFFFFF', o=0.85):
    out = []
    for x0, y, s, sp in CLOUDS:
        x = (x0 + t * sp) % (W + 300) - 150
        out.append(cloud(x, y + 4 * math.sin(t * 0.8 + x0), s, fill, o))
    return ''.join(out)

def vulture(x, y, s, flap, ang, col='#2B1A12'):
    w = 26 * math.sin(flap)
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang:.1f}) scale({s})">'
            f'<path d="M-46,{-w:.1f} Q-22,{-14-w*0.4:.1f} 0,0 Q22,{-14-w*0.4:.1f} 46,{-w:.1f} Q22,{-4:.1f} 0,8 Q-22,-4 -46,{-w:.1f}Z" fill="{col}"/>'
            f'<circle cx="0" cy="0" r="6" fill="{col}"/></g>')

def vultures(t, col='#2B1A12'):
    out = []
    for k, (cx, cy, r, sp, ph, s) in enumerate([(200, 170, 95, 0.55, 0.0, 0.9), (230, 150, 140, -0.42, 2.0, 0.7)]):
        a = t * sp + ph
        x, y = cx + r * math.cos(a), cy + r * 0.38 * math.sin(a)
        out.append(vulture(x, y, s, t * 7 + k, 8 * math.sin(a), col))
    return ''.join(out)

# ---------- BOTTOM: mesas, dunes, cacti, tumbleweed ----------
MESA = [(0, 1560), (110, 1560), (140, 1490), (330, 1490), (362, 1560), (540, 1560), (568, 1462), (690, 1462), (720, 1560),
        (860, 1560), (890, 1515), (1000, 1515), (1030, 1560), (1080, 1560)]

def mesas(t, fill, speed=26):
    sh = -(t * speed) % W
    out = []
    for off in (sh - W, sh):
        pts = ' '.join(f'{x + off:.1f},{y}' for x, y in MESA)
        out.append(f'<polygon points="{off:.1f},1920 {pts} {off + W:.1f},1920" fill="{fill}"/>')
    return ''.join(out)

def dune(t, fill, base, speed):
    sh = t * speed
    pts = []
    for i in range(0, 41):
        x = i * W / 40
        y = base - 26 * math.sin((x + sh) / 160) - 12 * math.sin((x + sh) / 61 + 1.3)
        pts.append(f'{x:.1f},{y:.1f}')
    return f'<polygon points="0,1920 {" ".join(pts)} {W},1920" fill="{fill}"/>'

def cactus(x, y, s, col='#3E7D4E', dark='#2F6340'):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s})">'
            f'<rect x="-18" y="-150" width="36" height="150" rx="18" fill="{col}"/>'
            f'<path d="M-18,-70 H-46 Q-58,-70 -58,-84 V-112" stroke="{col}" stroke-width="26" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M18,-92 H44 Q56,-92 56,-106 V-128" stroke="{col}" stroke-width="26" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M-4,-138 V-12 M6,-130 V-20" stroke="{dark}" stroke-width="3" opacity="0.6"/></g>')

def cacti(t, speed=60):
    out = []
    for x0, s in [(140, 0.75), (690, 0.95), (980, 0.6)]:
        x = (x0 - t * speed) % (W + 240) - 120
        out.append(cactus(x, 1700 + (1 - s) * 30, s))
    return ''.join(out)

def rocks(t, col, speed=95):
    out = []
    rng = random.Random(3)
    for k in range(9):
        x0 = rng.uniform(0, W + 200); y = rng.uniform(1790, 1900); r = rng.uniform(6, 14)
        x = (x0 - t * speed) % (W + 200) - 100
        out.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{r*1.8:.1f}" ry="{r:.1f}" fill="{col}"/>')
    return ''.join(out)

TW_RNG = random.Random(11)
TW_ARCS = [(TW_RNG.uniform(10, 52), TW_RNG.uniform(0, 6.28), TW_RNG.uniform(1.2, 3.0)) for _ in range(16)]
def tumbleweed(t, period=4.6, phase=0.0, y=1760, s=1.0, col='#9A6A3A', col2='#C6935A'):
    k = ((t + phase) % period) / period
    x = -120 + k * (W + 240)
    bounce = abs(math.sin(k * math.pi * 5)) * 46
    rot = (x / (58 * s)) * 57.3
    arcs = []
    for r, a0, sweep in TW_ARCS:
        a1 = a0 + sweep
        arcs.append(f'<path d="M{r*math.cos(a0):.1f},{r*math.sin(a0):.1f} A{r},{r} 0 0 1 {r*math.cos(a1):.1f},{r*math.sin(a1):.1f}" stroke="{col}" stroke-width="5" fill="none" stroke-linecap="round"/>')
    dust = ''
    if bounce < 8:
        dust = f'<ellipse cx="{x-30:.1f}" cy="{y+56*s:.1f}" rx="{30*s:.1f}" ry="{8*s:.1f}" fill="#FFFFFF" opacity="0.35"/>'
    return (dust + f'<ellipse cx="{x:.1f}" cy="{y+60*s:.1f}" rx="{44*s*(1-bounce/120):.1f}" ry="{8*s:.1f}" fill="#000000" opacity="0.12"/>'
            f'<g transform="translate({x:.1f},{y - bounce:.1f}) scale({s}) rotate({rot:.1f})">'
            f'<circle r="56" fill="{col2}" opacity="0.25"/>{"".join(arcs)}'
            f'<circle r="56" fill="none" stroke="{col}" stroke-width="4" stroke-dasharray="18 14"/></g>')

def ground(t, i):
    far, near, flo, dots = LAND[i]
    return (mesas(t, far) + dune(t, near, 1655, 40) + cacti(t) +
            f'<rect x="0" y="1745" width="{W}" height="{H-1745}" fill="{flo}"/>' +
            dune(t, flo, 1760, 95).replace('polygon', 'polygon opacity="1"') + rocks(t, dots) + tumbleweed(t))

# ---------- characters and props ----------
def cowgirl(x, y, s=1.0, mood='calm', phone='hand', t=0.0, walk=0.0, squint=False):
    """Origin = between the boots on the ground."""
    st = 18 * math.sin(walk) if walk else 0
    eyes = ''
    if squint:
        eyes = ('<path d="M-30,-372 h18 M12,-372 h18" stroke="#2B1A12" stroke-width="6" stroke-linecap="round"/>')
    elif mood == 'happy':
        eyes = ('<path d="M-30,-370 q9,-10 18,0 M12,-370 q9,-10 18,0" stroke="#2B1A12" stroke-width="6" fill="none" stroke-linecap="round"/>')
    else:
        eyes = '<circle cx="-21" cy="-372" r="7" fill="#2B1A12"/><circle cx="21" cy="-372" r="7" fill="#2B1A12"/>'
    if mood == 'happy':
        mouth = '<path d="M-16,-342 q16,16 32,0" stroke="#2B1A12" stroke-width="6" fill="#7A2E22" stroke-linecap="round"/>'
    elif mood == 'annoyed':
        mouth = '<path d="M-14,-336 q14,-10 28,0" stroke="#2B1A12" stroke-width="6" fill="none" stroke-linecap="round"/>'
    else:
        mouth = '<path d="M-12,-340 h24" stroke="#2B1A12" stroke-width="6" stroke-linecap="round"/>'
    brows = ''
    if mood == 'annoyed' or squint:
        brows = '<path d="M-36,-392 l22,8 M36,-392 l-22,8" stroke="#2B1A12" stroke-width="6" stroke-linecap="round"/>'
    # phone positions
    ph = ''
    if phone == 'hand':      # held up in front of chest
        arm = (f'<path d="M30,-250 Q70,-200 40,-180" stroke="{BLUE}" stroke-width="30" fill="none" stroke-linecap="round"/>'
               f'<path d="M-30,-250 Q-70,-200 -36,-182" stroke="{BLUE}" stroke-width="30" fill="none" stroke-linecap="round"/>')
        ph = ('<rect x="-30" y="-232" width="60" height="100" rx="12" fill="#1C1C22"/><rect x="-24" y="-224" width="48" height="80" rx="6" fill="#BFE3FF"/>'
              f'<circle cx="-34" cy="-180" r="15" fill="{SKIN}"/><circle cx="34" cy="-180" r="15" fill="{SKIN}"/>')
    elif phone == 'ear':
        arm = (f'<path d="M-30,-250 Q-70,-190 -60,-140" stroke="{BLUE}" stroke-width="30" fill="none" stroke-linecap="round"/>'
               f'<path d="M30,-250 Q80,-280 52,-336" stroke="{BLUE}" stroke-width="30" fill="none" stroke-linecap="round"/>'
               f'<circle cx="-60" cy="-136" r="15" fill="{SKIN}"/>')
        ph = f'<rect x="40" y="-392" width="34" height="66" rx="9" fill="#1C1C22" transform="rotate(12 57 -359)"/><circle cx="50" cy="-334" r="15" fill="{SKIN}"/>'
    elif phone == 'holster':
        arm = (f'<path d="M-30,-250 Q-62,-190 -58,-140" stroke="{BLUE}" stroke-width="30" fill="none" stroke-linecap="round"/>'
               f'<path d="M30,-250 Q62,-190 58,-140" stroke="{BLUE}" stroke-width="30" fill="none" stroke-linecap="round"/>'
               f'<circle cx="-58" cy="-136" r="15" fill="{SKIN}"/><circle cx="58" cy="-136" r="15" fill="{SKIN}"/>')
    else:  # wave
        arm = (f'<path d="M-30,-250 Q-62,-190 -58,-140" stroke="{BLUE}" stroke-width="30" fill="none" stroke-linecap="round"/>'
               f'<path d="M30,-250 Q90,-290 {78+10*math.sin(t*8):.1f},-350" stroke="{BLUE}" stroke-width="30" fill="none" stroke-linecap="round"/>'
               f'<circle cx="-58" cy="-136" r="15" fill="{SKIN}"/><circle cx="{78+10*math.sin(t*8):.1f}" cy="-358" r="16" fill="{SKIN}"/>')
    legs = (f'<path d="M-18,-140 L{-22-st:.1f},-34" stroke="{DENIM}" stroke-width="34" stroke-linecap="round"/>'
            f'<path d="M18,-140 L{22+st:.1f},-34" stroke="{DENIM}" stroke-width="34" stroke-linecap="round"/>'
            f'<path d="M{-8-st:.1f},-40 V-6 H{-12-st:.1f} V0 H{-52-st:.1f} Q{-60-st:.1f},0 {-58-st:.1f},-8 Q{-50-st:.1f},-20 {-36-st:.1f},-22 V-40 Z" fill="{HAT_D}"/>'
            f'<path d="M{8+st:.1f},-40 V-6 H{12+st:.1f} V0 H{52+st:.1f} Q{60+st:.1f},0 {58+st:.1f},-8 Q{50+st:.1f},-20 {36+st:.1f},-22 V-40 Z" fill="{HAT_D}"/>'
            f'<path d="M{-36-st:.1f},-30 H{-8-st:.1f} M{8+st:.1f},-30 H{36+st:.1f}" stroke="{GOLD}" stroke-width="4"/>')
    body = (f'<rect x="-16" y="-322" width="32" height="64" rx="8" fill="#A86A44"/>'
            f'<path d="M-48,-150 Q-50,-262 0,-268 Q50,-262 48,-150 Z" fill="{BLUE}"/>'
            f'<path d="M-48,-150 Q-50,-262 -14,-266 L-10,-150 Z" fill="#8A5A33"/><path d="M48,-150 Q50,-262 14,-266 L10,-150 Z" fill="#8A5A33"/>'
            f'<rect x="-50" y="-160" width="100" height="18" rx="6" fill="{HAT_D}"/><rect x="-12" y="-162" width="24" height="22" rx="4" fill="{GOLD}"/>'
            f'<path d="M-34,-272 L0,-232 L34,-272 Z" fill="{RED}"/>'
            f'<rect x="-30" y="-300" width="60" height="32" rx="14" fill="{RED}"/><path d="M-24,-288 h48" stroke="#A8322A" stroke-width="3"/>')
    hair = '#3A2416'
    braid = ''.join(f'<ellipse cx="{50+k*3}" cy="{-318+k*24}" rx="13" ry="15" fill="{hair}" stroke="#25160C" stroke-width="2"/>' for k in range(4))
    head = (f'<path d="M-50,-400 Q-70,-352 -62,-306 Q-50,-296 -40,-312 L-36,-380 Z" fill="{hair}"/>'
            f'<path d="M50,-400 Q68,-360 56,-322 L38,-330 L36,-380 Z" fill="{hair}"/>' + braid +
            f'<rect x="{56}" y="-232" width="22" height="10" rx="4" fill="{RED}"/>'
            f'<circle cx="0" cy="-360" r="54" fill="{SKIN}"/>'
            f'<path d="M-54,-372 Q-56,-396 -40,-404 L40,-404 Q56,-396 54,-376 Q40,-392 14,-388 Q-20,-384 -42,-390 Q-50,-384 -54,-372 Z" fill="{hair}"/>{eyes}{brows}{mouth}'
            f'<circle cx="-34" cy="-350" r="8" fill="#D9846A" opacity="0.6"/><circle cx="34" cy="-350" r="8" fill="#D9846A" opacity="0.6"/>'
            f'<ellipse cx="0" cy="-406" rx="112" ry="20" fill="{HAT}"/><path d="M-60,-410 Q-58,-470 0,-472 Q58,-470 60,-410 Z" fill="{HAT}"/>'
            f'<path d="M-60,-418 Q0,-406 60,-418 L60,-406 Q0,-394 -60,-406 Z" fill="{HAT_D}"/>')
    bob = 4 * math.sin(t * 3) if not walk else 6 * abs(math.sin(walk))
    return f'<g transform="translate({x:.1f},{y - bob:.1f}) scale({s})">{legs}{body}{arm}{head}{ph}</g>'

def phone(x, y, w, h, inner, rot=0):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot})">'
            f'<rect x="10" y="16" width="{w}" height="{h}" rx="54" fill="#000000" opacity="0.22"/>'
            f'<rect x="0" y="0" width="{w}" height="{h}" rx="54" fill="#1C1C22"/>'
            f'<rect x="16" y="16" width="{w-32}" height="{h-32}" rx="40" fill="#FFFFFF"/>'
            f'<rect x="{w/2-55}" y="30" width="110" height="26" rx="13" fill="#1C1C22"/>'
            f'<g transform="translate(16,16)">{inner}</g></g>')

def browser_bar(w, label='example site'):
    return (f'<rect x="20" y="62" width="{w-40}" height="58" rx="29" fill="#EFEAE2"/>'
            + T(w / 2, 102, label, 'WMontBold', 30, '#6B5E52'))

def tiny_lines(x, y, n, w, gap=13, col='#B9B1A7', rng_seed=4):
    r = random.Random(rng_seed)
    return ''.join(f'<rect x="{x}" y="{y + k*gap}" width="{w * r.uniform(0.55, 1.0):.1f}" height="6" rx="3" fill="{col}"/>' for k in range(n))

# ---------- HUD: hanging sign tag + plank caption ----------
def tag(text, lt, t):
    size = 40
    wpx = tw(text, 'WRye', size) + 90
    o = ease(lt / 0.4)
    sw = 2.6 * math.sin(t * 2.1) * (1 if lt > 0.4 else ease(lt / 0.4))
    y = 186
    ropes = (f'<path d="M{-wpx/2+40:.1f},0 L{-wpx/2+40:.1f},{-y-10}" stroke="#4A2D1A" stroke-width="5"/>'
             f'<path d="M{wpx/2-40:.1f},0 L{wpx/2-40:.1f},{-y-10}" stroke="#4A2D1A" stroke-width="5"/>')
    return (f'<g opacity="{o:.2f}" transform="translate(540,{y}) rotate({sw:.2f} 0 {-y})">{ropes}'
            f'<rect x="{-wpx/2:.1f}" y="0" width="{wpx:.1f}" height="76" rx="10" fill="{WOOD}" stroke="{WOOD_D}" stroke-width="5"/>'
            f'<path d="M{-wpx/2+14:.1f},26 H{wpx/2-14:.1f} M{-wpx/2+14:.1f},52 H{wpx/2-14:.1f}" stroke="{WOOD_L}" stroke-width="3" opacity="0.6"/>'
            f'<circle cx="{-wpx/2+40:.1f}" cy="12" r="5" fill="{GOLD}"/><circle cx="{wpx/2-40:.1f}" cy="12" r="5" fill="{GOLD}"/>'
            + T(0, 53, esc(text), 'WRye', size, CREAM) + '</g>')

def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

CAP_Y = 1262
TNOW = [9.0]
def caption(lines, lt):
    size = 50; lh = 66
    for ln in lines:
        wl = sum(tw(s, 'WMontXB', size) for s, _ in ln)
        assert wl <= 860, (ln, wl)
    bh = 72 + lh * len(lines)
    o = ease((lt - 0.15) / 0.45) * max(0.0, min(1.0, (TNOW[0] - 0.7) / 0.3))
    y0 = CAP_Y + 30 * (1 - o)
    bx, bw = 70, 940
    planks = ''.join(f'<path d="M{bx+12},{y0 + k*bh/3:.1f} H{bx+bw-12}" stroke="{WOOD_D}" stroke-width="3" opacity="0.55"/>' for k in (1, 2))
    nails = ''.join(f'<circle cx="{cx}" cy="{cy:.1f}" r="7" fill="#C9B48F"/><circle cx="{cx}" cy="{cy:.1f}" r="3" fill="{WOOD_D}"/>'
                    for cx in (bx + 26, bx + bw - 26) for cy in (y0 + 24, y0 + bh - 24))
    txt = []
    for i, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{GOLD if hl else CREAM}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 82 + i*lh:.1f}" font-family="WMontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    return (f'<g opacity="{o:.2f}"><rect x="{bx+8}" y="{y0+12:.1f}" width="{bw}" height="{bh}" rx="16" fill="#000000" opacity="0.25"/>'
            f'<rect x="{bx}" y="{y0:.1f}" width="{bw}" height="{bh}" rx="16" fill="{WOOD}" stroke="{WOOD_D}" stroke-width="6"/>'
            + planks + nails + ''.join(txt) + '</g>')

def small_label(x, y, text, fill='#FFFFFF', bg=INK, size=30, o=0.85):
    wpx = tw(text, 'WMontBold', size) + 40
    return (f'<rect x="{x - wpx/2:.1f}" y="{y - size - 6:.1f}" width="{wpx:.1f}" height="{size + 24}" rx="{(size+24)/2}" fill="{bg}" opacity="{o}"/>'
            + T(x, y + 4, esc(text), 'WMontBold', size, fill))

# ---------- scenes ----------
def scene1(lt, t):
    lt = lt + 1.0  # cover fully built at t=0
    g = [tag('HIGH NOON', lt, t)]
    k1 = pop(lt, 0.1, 0.45); k2 = pop(lt, 0.35, 0.45)
    g.append(f'<g opacity="{k1:.2f}" transform="translate(0,{20*(1-k1):.1f})">'
             + T(540, 448, 'THE SLOWEST', 'WRye', 104, INK) + '</g>')
    g.append(f'<g opacity="{k2:.2f}" transform="translate(0,{20*(1-k2):.1f})">'
             + T(540, 566, 'SITE IN THE', 'WRye', 104, INK) + T(540, 690, 'WEST', 'WRye', 128, RED, extra=f'stroke="{INK}" stroke-width="3" paint-order="stroke"') + '</g>')
    # cowgirl draws her phone (holster -> hand)
    mode = 'holster' if lt < 0.9 else 'hand'
    g.append(cowgirl(540, 1222, 0.98, 'calm', mode, t))
    if 0.9 <= lt < 1.3:
        k = (lt - 0.9) / 0.4
        g.append(f'<g opacity="{1-k:.2f}" stroke="{INK}" stroke-width="6" stroke-linecap="round">'
                 f'<path d="M430,{930} l-40,-14 M424,{970} l-46,0 M650,930 l40,-14 M656,970 l46,0"/></g>')
    g.append(caption([cap('A customer needs a plumber.'), cap('She pulls up *your site*.')], lt))
    return ''.join(g)

def scene2(lt, t):
    g = [tag('STILL LOADING', lt, t)]
    k = back(lt / 0.5)
    pw, phh = 440, 800
    rot = 3 * math.sin(t * 1.3)
    spin = ''.join(f'<rect x="-9" y="-78" width="18" height="40" rx="9" fill="{BLUE}" opacity="{0.15 + 0.85*((j/10))**1.4:.2f}" transform="rotate({j*36 + (t*300)%360:.1f})"/>' for j in range(10))
    prog = 0.08 + 0.22 * ease(lt / 3.0)
    inner = (browser_bar(pw - 32) +
             f'<rect x="30" y="140" width="{pw-92}" height="12" rx="6" fill="#EFEAE2"/>'
             f'<rect x="30" y="140" width="{(pw-92)*prog:.1f}" height="12" rx="6" fill="{BLUE}"/>'
             f'<g transform="translate({(pw-32)/2},{380})">{spin}</g>'
             + T((pw - 32) / 2, 560, 'Loading...', 'WMontXB', 40, '#6B5E52')
             + f'<rect x="60" y="620" width="{pw-152}" height="34" rx="10" fill="#F1ECE4"/><rect x="60" y="672" width="{pw-212}" height="34" rx="10" fill="#F1ECE4"/>')
    g.append(f'<g transform="translate(540,760) scale({k:.3f}) translate(-540,-760)">' + phone(540 - pw / 2, 340, pw, phh, inner, rot) + '</g>')
    # pocket watch with a racing hand
    wk = pop(lt, 0.45, 0.4)
    ang = (t * 420) % 360
    g.append(f'<g opacity="{wk:.2f}" transform="translate(860,{560 + 10*math.sin(t*2):.1f}) rotate({10*math.sin(t*1.7):.1f})">'
             f'<path d="M0,-150 Q30,-200 60,-230" stroke="{GOLD}" stroke-width="6" fill="none"/>'
             f'<circle r="118" fill="#C99A2E"/><circle r="100" fill="{CREAM}"/>'
             + ''.join(f'<rect x="-4" y="-92" width="8" height="18" rx="4" fill="{INK}" transform="rotate({j*30})"/>' for j in range(12)) +
             f'<rect x="-5" y="-78" width="10" height="82" rx="5" fill="{RED}" transform="rotate({ang:.1f})"/>'
             f'<rect x="-5" y="-50" width="10" height="54" rx="5" fill="{INK}" transform="rotate({ang/12:.1f})"/>'
             f'<circle r="11" fill="{INK}"/><rect x="-16" y="-136" width="32" height="22" rx="6" fill="#C99A2E"/></g>')
    # tapping foot cowgirl, small, left
    g.append(cowgirl(170, 1214, 0.62, 'annoyed', 'holster', t))
    g.append(caption([cap('Your site takes *forever*'), cap('to load on her phone.')], lt))
    return ''.join(g)

def scene3(lt, t):
    g = [tag('SQUINT CITY', lt, t)]
    pw, phh = 440, 800
    k = back(lt / 0.5)
    page = (tiny_lines(30, 160, 1, 200, col='#8C8279') + tiny_lines(30, 190, 14, pw - 92, 14) +
            f'<rect x="30" y="400" width="{pw-92}" height="120" rx="8" fill="#E7E1D8"/>' + tiny_lines(30, 540, 12, pw - 92, 14, rng_seed=9)
            + ''.join(f'<rect x="{30 + j*36}" y="720" width="28" height="10" rx="5" fill="{c}"/>' for j, c in enumerate([BLUE, GREEN, RED, '#8C8279'])))
    inner = browser_bar(pw - 32) + page
    g.append(f'<g transform="translate(540,760) scale({k:.3f}) translate(-540,-760)">' + phone(540 - pw / 2, 340, pw, phh, inner) + '</g>')
    # magnifying glass sweeping over the text
    mx = 540 + 90 * math.sin(lt * 1.6); my = 640 + 120 * math.sin(lt * 1.1 + 0.6)
    mk = pop(lt, 0.4, 0.4)
    zoom = f'<g transform="translate({mx:.1f},{my:.1f}) scale(2.1) translate({-mx:.1f},{-my:.1f})"><g transform="translate({540-pw/2+16},356)">{page}</g></g>'
    g.append(f'<defs><clipPath id="lens"><circle cx="{mx:.1f}" cy="{my:.1f}" r="120"/></clipPath></defs>'
             f'<g opacity="{mk:.2f}"><circle cx="{mx:.1f}" cy="{my:.1f}" r="120" fill="#FFFFFF"/>'
             f'<g clip-path="url(#lens)">{zoom}</g>'
             f'<path d="M{mx+84:.1f},{my+84:.1f} L{mx+190:.1f},{my+190:.1f}" stroke="{WOOD}" stroke-width="34" stroke-linecap="round"/>'
             f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="120" fill="none" stroke="#C99A2E" stroke-width="16"/>'
             f'<circle cx="{mx-50:.1f}" cy="{my-50:.1f}" r="22" fill="#FFFFFF" opacity="0.5"/></g>')
    g.append(cowgirl(150, 1214, 0.62, 'annoyed', 'holster', t, squint=True))
    g.append(caption([cap('When it finally loads,'), cap('the text is *tiny*.')], lt))
    return ''.join(g)

def scene4(lt, t):
    g = [tag('MISSED!', lt, t)]
    pw, phh = 440, 800
    k = back(lt / 0.5)
    btns = ''.join(f'<rect x="{150 + j*34}" y="470" width="26" height="12" rx="6" fill="{c}"/>' for j, c in enumerate([BLUE, GREEN, RED]))
    inner = browser_bar(pw - 32) + tiny_lines(30, 170, 10, pw - 92, 14) + btns + tiny_lines(30, 530, 14, pw - 92, 14, rng_seed=12)
    g.append(f'<g transform="translate(540,760) scale({k:.3f}) translate(-540,-760)">' + phone(540 - pw / 2, 340, pw, phh, inner) + '</g>')
    # thumb taps twice, misses both times
    taps = [(0.7, 500, 850), (1.7, 620, 770)]
    tx, ty = 760, 1150
    for at, x, y in taps:
        if lt >= at - 0.35:
            kk = min(1, (lt - (at - 0.35)) / 0.35)
            tx, ty = lerp(tx, x, ease(kk)), lerp(ty, y, ease(kk))
    g.append(f'<g transform="translate({tx:.1f},{ty:.1f}) rotate(-28)">'
             f'<rect x="-52" y="-10" width="104" height="330" rx="52" fill="{SKIN}"/>'
             f'<rect x="-34" y="4" width="68" height="74" rx="30" fill="#E8B79A"/>'
             f'<path d="M-52,150 q52,22 104,0" stroke="#9C6340" stroke-width="5" fill="none"/></g>')
    for at, x, y in taps:
        if lt >= at:
            bk = back((lt - at) / 0.3); fade = 1 if lt - at < 0.9 else max(0, 1 - (lt - at - 0.9) / 0.3)
            pts = []
            for j in range(20):
                a = j * math.pi / 10; r = 110 if j % 2 == 0 else 78
                pts.append(f'{r*math.cos(a):.1f},{r*math.sin(a):.1f}')
            g.append(f'<g opacity="{fade:.2f}" transform="translate({x-150:.1f},{y-120:.1f}) scale({bk:.3f}) rotate(-8)">'
                     f'<polygon points="{" ".join(pts)}" fill="{RED}" stroke="{INK}" stroke-width="5"/>'
                     + T(0, 12, 'MISS', 'WRye', 36, CREAM) + '</g>')
    g.append(caption([cap('And the buttons are'), cap('*too small* to tap.')], lt))
    return ''.join(g)

def storefront(x, y, w, h, sign, wall, roof, lit, t, label='example'):
    glow = ''
    if lit:
        glow = f'<circle cx="{w/2}" cy="{h*0.55}" r="{w*0.62:.1f}" fill="{GOLD}" opacity="{0.22 + 0.06*math.sin(t*4):.2f}"/>'
    win = '#FFD98A' if lit else '#4A3A48'
    sw = tw(sign, 'WRye', 34) + 40
    return (f'<g transform="translate({x:.1f},{y:.1f})">{glow}'
            f'<rect x="0" y="60" width="{w}" height="{h-60}" fill="{wall}" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M-10,60 H{w+10} V{30} Q{w/2},0 -10,30 Z" fill="{roof}" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="{w/2-sw/2:.1f}" y="82" width="{sw:.1f}" height="60" rx="8" fill="{WOOD}" stroke="{INK}" stroke-width="4"/>'
            + T(w / 2, 125, esc(sign), 'WRye', 34, CREAM) +
            f'<rect x="24" y="170" width="{w*0.3:.1f}" height="110" rx="6" fill="{win}" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="{w-24-w*0.3:.1f}" y="170" width="{w*0.3:.1f}" height="110" rx="6" fill="{win}" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="{w/2-44:.1f}" y="{h-170}" width="88" height="170" fill="{WOOD_D if not lit else WOOD_L}" stroke="{INK}" stroke-width="4"/>'
            + small_label(w / 2, h + 56, label, CREAM, INK, 30, 0.7) + '</g>')

def scene5(lt, t):
    g = [tag('SHE RODE ON', lt, t)]
    k = pop(lt, 0, 0.5)
    g.append(f'<g opacity="{k:.2f}">' + storefront(60, 500, 420, 620, 'YOUR SHOP', '#7A6A72', '#4E3F4C', False, t)
             + storefront(600, 500, 420, 620, 'NEXT SHOP', '#E0A867', RED, True, t) + '</g>')
    # she walks from left shop toward the right one, phone at ear
    wx = lerp(250, 790, ease(lt / 2.4))
    walking = lt < 2.4
    g.append(cowgirl(wx, 1140, 0.6, 'calm' if walking else 'happy', 'ear', t, walk=(t * 9 if walking else 0.0)))
    bk = pop(lt, 1.2, 0.4)
    bx = wx - 440
    g.append(f'<g opacity="{bk:.2f}" transform="translate({bx:.1f},{852 - 10*(1-bk):.1f})">'
             f'<path d="M356,56 l52,22 l-52,22 Z" fill="#FFFFFF" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
             f'<rect x="0" y="0" width="360" height="132" rx="26" fill="#FFFFFF" stroke="{INK}" stroke-width="4"/>'
             f'<rect x="348" y="60" width="14" height="36" fill="#FFFFFF"/>'
             + T(180, 56, 'Can you come', 'WMontXB', 34, INK) + T(180, 102, 'out today?', 'WMontXB', 34, GREEN) + '</g>')
    g.append(caption([cap('So she *called the next*'), cap('*plumber* in town.')], lt))
    return ''.join(g)

def scene6(lt, t):
    g = [tag('NEW SHERIFF', lt, t)]
    pw, phh = 440, 800
    k = back(lt / 0.45)
    bolt = 'M0,-22 L-12,4 L-2,4 L-8,24 L12,-4 L2,-4 Z'
    lk = pop(lt, 0.3, 0.3)
    inner = (browser_bar(pw - 32, 'example site') +
             f'<g opacity="{lk:.2f}"><rect x="{(pw-32)/2-120}" y="142" width="240" height="52" rx="26" fill="#E3F3EA"/>'
             f'<g transform="translate({(pw-32)/2-82},168) scale(0.9)"><path d="{bolt}" fill="{GREEN}"/></g>'
             + T((pw - 32) / 2 + 14, 180, 'Loaded', 'WMontXB', 30, GREEN) + '</g>'
             + T((pw - 32) / 2, 262, 'Example', 'WMontBlack', 44, INK) + T((pw - 32) / 2, 314, 'Plumbing', 'WMontBlack', 44, INK)
             + T((pw - 32) / 2, 370, 'Open today till 6', 'WMontBold', 30, '#5F5C58'))
    b1 = pop(lt, 0.55, 0.35); b2 = pop(lt, 0.75, 0.35)
    inner += (f'<g opacity="{b1:.2f}" transform="translate(0,{12*(1-b1):.1f})"><rect x="30" y="420" width="{pw-92}" height="104" rx="52" fill="{GREEN}"/>'
              + T((pw - 32) / 2, 486, 'Call now', 'WMontXB', 40, '#FFFFFF') + '</g>'
              f'<g opacity="{b2:.2f}" transform="translate(0,{12*(1-b2):.1f})"><rect x="30" y="548" width="{pw-92}" height="104" rx="52" fill="{BLUE}"/>'
              + T((pw - 32) / 2, 614, 'Book online', 'WMontXB', 40, '#FFFFFF') + '</g>')
    g.append(f'<g transform="translate(470,760) scale({k:.3f}) translate(-470,-760)">' + phone(470 - pw / 2, 340, pw, phh, inner) + '</g>')
    # sheriff star with FAST
    sk = back((lt - 0.9) / 0.4)
    if lt > 0.9:
        pts = []
        for j in range(10):
            a = -math.pi / 2 + j * math.pi / 5; r = 150 if j % 2 == 0 else 78
            pts.append(f'{r*math.cos(a):.1f},{r*math.sin(a):.1f}')
        tips = ''.join(f'<circle cx="{150*math.cos(-math.pi/2 + j*2*math.pi/5):.1f}" cy="{150*math.sin(-math.pi/2 + j*2*math.pi/5):.1f}" r="15" fill="{GOLD}" stroke="{INK}" stroke-width="4"/>' for j in range(5))
        g.append(f'<g transform="translate(850,{470 + 8*math.sin(t*2):.1f}) scale({sk:.3f}) rotate({6*math.sin(t*1.5):.1f})">'
                 f'<polygon points="{" ".join(pts)}" fill="{GOLD}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>{tips}'
                 f'<circle r="68" fill="#E8A92A" stroke="{INK}" stroke-width="4"/>'
                 + T(0, 14, 'FAST', 'WRye', 40, INK) + '</g>')
    g.append(cowgirl(880, 1214, 0.62, 'happy', 'wave', t))
    g.append(caption([cap('Fix: a *fast site*'), cap('built for *phones first*.')], lt))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = [f'<rect x="0" y="0" width="{W}" height="{H}" fill="{GREEN}"/>',
         sun(t, 885, 150, '#7FC7A4', '#FFD25A'), clouds(t, '#FFFFFF', 0.22), vultures(t, '#0F5238')]
    k = ease(lt / 0.5)
    lw, lh = 760, 760 * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{390 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 820, 'Want the fastest', 'WMontBlack', 74, '#FFFFFF') + T(540, 910, 'site in town?', 'WMontBlack', 74, '#FFFFFF') + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,1035) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-300" y="-66" width="600" height="132" rx="66" fill="#0B3B28" opacity="0.35" transform="translate(6,10)"/>'
             f'<rect x="-300" y="-66" width="600" height="132" rx="66" fill="{GOLD}"/>'
             + T(0, 18, 'Send me a DM', 'WMontXB', 52, INK) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1180, 'thirdhandai.com', 'WMontBold', 36, '#FFFFFF') + '</g>')
    g.append(cowgirl(540, 1470, 0.62, 'happy', 'wave', t))
    g.append(mesas(t, '#146B4A') + dune(t, '#12603F', 1655, 40) + cacti(t).replace('#3E7D4E', '#0E4F35').replace('#2F6340', '#0A3D29')
             + f'<rect x="0" y="1745" width="{W}" height="{H-1745}" fill="#0F5639"/>' + dune(t, '#0F5639', 1760, 95)
             + rocks(t, '#0C4A31') + tumbleweed(t, col='#E6C98F', col2='#FFE2A8'))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def world(t, i):
    top, mid, bot = BG[i]
    return (f'<defs><linearGradient id="bg{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/><stop offset="0.55" stop-color="{mid}"/><stop offset="0.8" stop-color="{bot}"/></linearGradient></defs>'
            f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#bg{i})"/>')

def sky_fx(t, i):
    cl_fill, cl_o = ('#FFFFFF', 0.85) if i in (0, 1, 5) else (('#FFE1C2', 0.55) if i in (2, 3) else ('#F7B9A6', 0.45))
    sun_c = ('#FFE9A8', '#FFD25A') if i != 4 else ('#FFB38A', '#FF8A4C')
    return sun(t, 885, 150, *sun_c) + clouds(t, cl_fill, cl_o) + vultures(t)

def frame_svg(t):
    TNOW[0] = t
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    if i < 6:
        if prev is not None:
            parts.append(world(t, prev)); parts.append(sky_fx(t, prev)); parts.append(ground(t, prev))
        parts.append(f'<g opacity="{a:.3f}">{world(t, i)}{sky_fx(t, i)}{ground(t, i)}</g>')
        if prev is not None: parts.append(f'<g opacity="{1-a:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}</g>')
        parts.append(f'<g opacity="{a:.3f}">{SCENE_FN[i](t - s, t)}</g>')
    else:
        p = 5
        parts.append(world(t, p)); parts.append(sky_fx(t, p)); parts.append(ground(t, p))
        parts.append(f'<g opacity="{1-a:.3f}">{scene6(t - SCENES[5][0], t)}</g>')
        parts.append(f'<g opacity="{a:.3f}">{scene7(t - s, t)}</g>')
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
    with Pool(int(os.environ.get('PROCS', '4'))) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
