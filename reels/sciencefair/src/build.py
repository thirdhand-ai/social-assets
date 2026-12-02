#!/usr/bin/env python3
"""Third Hand AI reel: "The Website Science Fair".
A kid scientist runs 4 two-minute experiments on Mom's (example) bakery website; the judge awards a blue ribbon.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts: made by fonts.py."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from kid import kid
from people import figure

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()

INK = '#1E2433'; WHITE = '#FFFFFF'; BLUE = '#2A73D9'; BLUED = '#1D58AD'; GREEN = '#1A845C'; GREEND = '#126645'
RED = '#D93A3F'; YEL = '#FFC93C'; YELL = '#FFE891'; PINK = '#FFD3DE'; SKY = '#D6E8FF'; MINT = '#CDEFD9'
WALL = '#EFE7D6'; WALLD = '#DED3BC'; WOOD = '#E2B272'; WOODD = '#C9965A'; WOODL = '#EEC690'; GREY = '#9AA0AD'
CLOTH = '#2A73D9'; CLOTH2 = '#1D58AD'

SCENES = [(0.0, 3.2), (3.2, 6.6), (6.6, 10.0), (10.0, 13.4), (13.4, 16.8), (16.8, 20.4), (20.4, 24.0)]
DUR = SCENES[-1][1]
FADE = 0.35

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
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def fit(text, font, size, maxw):
    w = tw(text, font, size)
    assert w <= maxw, (text, font, size, w, maxw)
    return w

def popin(cx, cy, k, inner):
    """scale a group in around its center (k from back())"""
    return f'<g transform="translate({cx},{cy}) scale({max(k,0.001):.3f}) translate({-cx},{-cy})">{inner}</g>'

# ---------------- icons ----------------
def bulb(cx, cy, s=1.0, on=1.0):
    glow = f'<circle cx="{cx}" cy="{cy-8*s}" r="{44*s*(0.9+0.1*on):.1f}" fill="{YEL}" opacity="{0.35*on:.2f}"/>'
    return (glow + f'<path d="M{cx-26*s},{cy-10*s} a{26*s},{26*s} 0 1 1 {52*s},0 c0,{14*s} {-10*s},{20*s} {-12*s},{32*s} h{-28*s} c{-2*s},{-12*s} {-12*s},{-18*s} {-12*s},{-32*s} Z" fill="{YEL}" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="{cx-14*s}" y="{cy+24*s}" width="{28*s}" height="{14*s}" rx="4" fill="{GREY}" stroke="{INK}" stroke-width="3"/>')

def check(cx, cy, s, c=GREEN, w=9):
    return f'<path d="M{cx-14*s},{cy} l{10*s},{11*s} l{20*s},{-24*s}" stroke="{c}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'

def cross(cx, cy, s, c=RED, w=9):
    return f'<path d="M{cx-12*s},{cy-12*s} l{24*s},{24*s} M{cx+12*s},{cy-12*s} l{-24*s},{24*s}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>'

def envelope(cx, cy, s, c=WHITE):
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})"><rect x="-34" y="-24" width="68" height="48" rx="6" fill="{c}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M-32,-20 L0,6 L32,-20" stroke="{INK}" stroke-width="4" fill="none" stroke-linejoin="round"/></g>')

def phone_icon(cx, cy, s, c=WHITE):
    return (f'<path transform="translate({cx},{cy}) scale({s})" d="M-14,-18 c4,-4 9,-4 11,0 l5,8 c2,4 0,7 -3,9 c3,6 7,10 13,13 c2,-3 5,-5 9,-3 l8,5 c4,2 4,7 0,11 c-6,6 -14,6 -24,0 c-10,-6 -19,-15 -24,-25 c-4,-8 -2,-14 5,-18 Z" fill="{c}"/>')

# ---------------- top band ----------------
BUNT = [BLUE, YEL, GREEN, '#E5484D', WHITE]
def wall():
    rows = ''.join(f'<path d="M0,{y} H{W}" stroke="{WALLD}" stroke-width="3"/>' for y in range(60, 1150, 64))
    cols = []
    for r, y in enumerate(range(-4, 1150, 64)):
        off = 0 if r % 2 == 0 else 64
        cols.append(''.join(f'<path d="M{x},{y} V{y+64}" stroke="{WALLD}" stroke-width="3"/>' for x in range(off, W + 1, 128)))
    return (f'<rect x="0" y="0" width="{W}" height="1150" fill="{WALL}"/>' + rows + ''.join(cols)
            + f'<rect x="0" y="1060" width="{W}" height="34" fill="{BLUE}"/><rect x="0" y="1094" width="{W}" height="14" fill="{YEL}"/>'
            + f'<rect x="0" y="1108" width="{W}" height="42" fill="{WALL}"/>')

def floor():
    planks = ''.join(f'<path d="M0,{y} H{W}" stroke="{WOODD}" stroke-width="3" opacity="0.6"/>' for y in range(1180, 1560, 34))
    seams = ''.join(f'<path d="M{x},{y} v34" stroke="{WOODD}" stroke-width="3" opacity="0.5"/>' for i, y in enumerate(range(1146, 1560, 34)) for x in range(90 + (i % 3) * 140, W, 420))
    return (f'<rect x="0" y="1150" width="{W}" height="410" fill="{WOOD}"/><rect x="0" y="1150" width="{W}" height="10" fill="{WOODD}"/>' + planks + seams
            + f'<path d="M0,1280 H{W}" stroke="{RED}" stroke-width="8" opacity="0.75"/>')

def bunting(t):
    out = [f'<path d="M-10,18 Q540,92 1090,18" stroke="{INK}" stroke-width="4" fill="none"/>']
    n = 13
    for k in range(n):
        x = 20 + k * 80
        u = (x + 10) / 1100
        y = 18 + 4 * 74 * u * (1 - u) * 0.98
        rot = 7 * math.sin(t * 2.4 + k * 0.8)
        c = BUNT[k % len(BUNT)]
        out.append(f'<g transform="translate({x+30},{y:.1f}) rotate({rot:.1f})"><path d="M-30,0 L30,0 L0,62 Z" fill="{c}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/></g>')
    return ''.join(out)

def clock(t, cx=975, cy=200, r=58):
    ticks = ''.join(f'<path d="M{cx + (r-10)*math.cos(math.radians(a)):.1f},{cy + (r-10)*math.sin(math.radians(a)):.1f} L{cx + (r-18)*math.cos(math.radians(a)):.1f},{cy + (r-18)*math.sin(math.radians(a)):.1f}" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>' for a in range(0, 360, 30))
    sa = math.radians(-90 + 6 * math.floor(t * 1.0) * 1)
    sec = f'<path d="M{cx},{cy} L{cx + (r-14)*math.cos(sa):.1f},{cy + (r-14)*math.sin(sa):.1f}" stroke="{RED}" stroke-width="3" stroke-linecap="round"/>'
    ma = math.radians(-90 + 60 + t * 0.4)
    return (f'<circle cx="{cx}" cy="{cy}" r="{r+8}" fill="{BLUE}" stroke="{INK}" stroke-width="4"/><circle cx="{cx}" cy="{cy}" r="{r}" fill="{WHITE}"/>' + ticks
            + f'<path d="M{cx},{cy} L{cx+22},{cy-22}" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>'
            + f'<path d="M{cx},{cy} L{cx + (r-20)*math.cos(ma):.1f},{cy + (r-20)*math.sin(ma):.1f}" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
            + sec + f'<circle cx="{cx}" cy="{cy}" r="6" fill="{INK}"/>')

def airplane(t):
    """paper airplane glides back and forth in its own lane between the sign and the poster"""
    x, d = pingpong(t, 80, 820, 150, 300)
    y = 292 + 8 * math.sin(t * 2.6)
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({d},1) rotate({-4*math.cos(t*2.6):.1f})">'
            f'<path d="M34,0 L-30,-18 L-14,0 Z" fill="{WHITE}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M34,0 L-14,0 L-26,14 Z" fill="#DCE3EE" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/></g>')

def tag(text, lt, color=BLUE):
    size = 46
    w = fit(text, 'FFredBold', size, 600) + 70
    k = back((lt - 0.05) / 0.5)
    x0, y0, h = 40, 156, 84
    inner = (f'<rect x="{x0+6}" y="{y0+8}" width="{w:.0f}" height="{h}" rx="16" fill="{INK}" opacity="0.18"/>'
             f'<rect x="{x0}" y="{y0}" width="{w:.0f}" height="{h}" rx="16" fill="{color}" stroke="{INK}" stroke-width="5"/>'
             f'<rect x="{x0+w/2-30:.0f}" y="{y0-14}" width="60" height="24" rx="3" fill="#F6E7B0" opacity="0.9" transform="rotate(-4,{x0+w/2:.0f},{y0-2})"/>'
             + T(x0 + w / 2, y0 + h / 2 + 16, text, 'FFredBold', size, WHITE))
    return popin(x0 + w / 2, y0 + h / 2, k, inner)

# ---------------- bottom band: demo bench + toy car ----------------
def beaker(cx, base, t):
    out = [f'<defs><clipPath id="bk"><path d="M{cx-34},{base-96} L{cx-34},{base-40} Q{cx-34},{base-8} {cx-2},{base-8} L{cx+2},{base-8} Q{cx+34},{base-8} {cx+34},{base-40} L{cx+34},{base-96} Z"/></clipPath></defs>']
    out.append(f'<path d="M{cx-40},{base-118} L{cx-40},{base-40} Q{cx-40},{base} {cx},{base} Q{cx+40},{base} {cx+40},{base-40} L{cx+40},{base-118}" fill="#EAF6FF" stroke="{INK}" stroke-width="5"/>')
    out.append(f'<g clip-path="url(#bk)"><rect x="{cx-40}" y="{base-96}" width="80" height="96" fill="#7BD88F"/>')
    for k in range(6):
        ph = (t * 0.9 + k / 6) % 1
        bx = cx - 20 + (k * 17) % 40 + 4 * math.sin(t * 4 + k)
        by = base - 14 - ph * 78
        out.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{4 + (k % 3) * 2}" fill="{WHITE}" opacity="0.85"/>')
    out.append('</g>')
    out.append(f'<path d="M{cx-48},{base-118} H{cx+48}" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    for k, y in enumerate((base - 80, base - 56, base - 32)):
        out.append(f'<path d="M{cx+24},{y} h10" stroke="{INK}" stroke-width="3"/>')
    return ''.join(out)

def pinwheel(cx, base, t):
    top = base - 112
    blades = ''.join(f'<path d="M0,0 L0,-46 Q30,-40 26,-8 Z" fill="{c}" stroke="{INK}" stroke-width="3" transform="rotate({a})"/>'
                     for a, c in ((0, '#E5484D'), (90, YEL), (180, BLUE), (270, GREEN)))
    return (f'<rect x="{cx-5}" y="{top}" width="10" height="{base-top}" fill="{WOODD}"/>'
            f'<rect x="{cx-30}" y="{base-14}" width="60" height="14" rx="4" fill="{GREY}" stroke="{INK}" stroke-width="3"/>'
            f'<g transform="translate({cx},{top}) rotate({t*220:.1f})">{blades}</g><circle cx="{cx}" cy="{top}" r="7" fill="{INK}"/>')

def pendulum(cx, base, t):
    top = base - 128
    a = 19 * math.sin(t * 3.2)
    return (f'<path d="M{cx-52},{base} V{top} H{cx+52} V{base}" stroke="{WOODD}" stroke-width="10" fill="none" stroke-linejoin="round"/>'
            f'<rect x="{cx-64}" y="{base-12}" width="128" height="12" rx="4" fill="{WOODD}"/>'
            f'<g transform="translate({cx},{top+6}) rotate({a:.1f})"><path d="M0,0 V74" stroke="{INK}" stroke-width="3"/><circle cx="0" cy="86" r="14" fill="{BLUE}" stroke="{INK}" stroke-width="4"/></g>')

def potato(cx, base, t):
    on = (t % 1.2) < 0.7
    glow = f'<circle cx="{cx+34}" cy="{base-96}" r="22" fill="{YEL}" opacity="0.5"/>' if on else ''
    return (f'<ellipse cx="{cx-14}" cy="{base-30}" rx="46" ry="30" fill="#C9A26B" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="{cx-34}" cy="{base-38}" r="3" fill="#8C6A3C"/><circle cx="{cx-4}" cy="{base-24}" r="3" fill="#8C6A3C"/>'
            f'<path d="M{cx},{base-52} C{cx+10},{base-84} {cx+20},{base-80} {cx+28},{base-84}" stroke="{RED}" stroke-width="4" fill="none"/>'
            f'<path d="M{cx-24},{base-56} C{cx-10},{base-100} {cx+30},{base-110} {cx+38},{base-84}" stroke="{INK}" stroke-width="4" fill="none"/>'
            + glow + f'<circle cx="{cx+34}" cy="{base-96}" r="12" fill="{YEL if on else "#F2EBD5"}" stroke="{INK}" stroke-width="3"/>')

def cradle(cx, base, t):
    top = base - 110
    ph = (t * 1.6) % 2
    a1 = 32 * math.sin(math.pi * ph) if ph < 1 else 0
    a5 = -32 * math.sin(math.pi * (ph - 1)) if ph >= 1 else 0
    out = [f'<path d="M{cx-74},{base} V{top} H{cx+74} V{base}" stroke="{GREY}" stroke-width="7" fill="none"/>',
           f'<rect x="{cx-86}" y="{base-12}" width="172" height="12" rx="4" fill="{INK}"/>']
    for k in range(5):
        x = cx - 40 + k * 20
        a = a1 if k == 0 else (a5 if k == 4 else 0)
        out.append(f'<g transform="translate({x},{top+4}) rotate({a:.1f})"><path d="M0,0 V60" stroke="{INK}" stroke-width="2"/><circle cx="0" cy="70" r="10" fill="#C7CED9" stroke="{INK}" stroke-width="3"/></g>')
    return ''.join(out)

def toycar(t):
    x, d = pingpong(t, 90, 990, 210, 0)
    y = 1868
    sp = t * 400 * d
    wheel = lambda wx: (f'<g transform="translate({wx},16) rotate({sp:.0f})"><circle r="17" fill="{INK}"/><circle r="7" fill="{GREY}"/><path d="M0,-12 V12" stroke="{GREY}" stroke-width="3"/></g>')
    return (f'<g transform="translate({x:.1f},{y}) scale({d},1)">'
            f'<ellipse cx="0" cy="34" rx="70" ry="6" fill="#000" opacity="0.15"/>'
            f'<path d="M-66,10 L-62,-10 L-30,-12 L-14,-36 L26,-36 L44,-12 L66,-8 L66,14 L-66,14 Z" fill="#E5484D" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M-8,-30 L22,-30 L34,-14 L-18,-14 Z" fill="#BFE6FF" stroke="{INK}" stroke-width="3"/>'
            + wheel(-38) + wheel(40) + '</g>')

def bench(t):
    base = 1700
    out = [f'<rect x="0" y="1556" width="{W}" height="{H-1556}" fill="{WOOD}"/>',
           f'<rect x="20" y="{base}" width="{W-40}" height="26" rx="6" fill="{WOODL}" stroke="{INK}" stroke-width="4"/>',
           f'<rect x="34" y="{base+26}" width="{W-68}" height="64" fill="{WOODD}" stroke="{INK}" stroke-width="4"/>',
           f'<path d="M34,{base+58} H{W-34}" stroke="#B07E45" stroke-width="3"/>',
           f'<rect x="0" y="1806" width="{W}" height="{H-1806}" fill="#D9A564"/>',
           f'<path d="M0,1806 H{W}" stroke="{WOODD}" stroke-width="4"/>',
           f'<path d="M0,1910 H{W}" stroke="{BLUE}" stroke-width="8" opacity="0.7"/>']
    out += [beaker(110, base, t), pinwheel(320, base, t), pendulum(540, base, t), potato(770, base, t), cradle(965, base, t)]
    out.append(toycar(t))
    return ''.join(out)

# ---------------- caption card (lined notebook paper) ----------------
CAP_SIZE = 46
def caption(lines, lt, y_center=1418):
    size = CAP_SIZE; lh = 64
    for ln in lines:
        wl = sum(tw(s, 'FMontXB', size) for s, _ in ln)
        assert wl <= 850, (ln, wl)
    bh = 48 + lh * len(lines)
    o = ease((lt - 0.12) / 0.45)
    bx, bw = 60, 960
    y0 = y_center - bh / 2 + 30 * (1 - o)
    rules = ''.join(f'<path d="M{bx+6},{y0 + 78 + i*lh:.1f} H{bx+bw-6}" stroke="#BFD6F2" stroke-width="3"/>' for i in range(len(lines)))
    txt = []
    for i, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BLUE if hl else INK}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="{bx+bw/2+18:.0f}" y="{y0 + 62 + i*lh:.1f}" font-family="FMontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    return (f'<g opacity="{o:.2f}"><rect x="{bx+8}" y="{y0+10:.1f}" width="{bw}" height="{bh}" rx="12" fill="{INK}" opacity="0.2"/>'
            f'<rect x="{bx}" y="{y0:.1f}" width="{bw}" height="{bh}" rx="12" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
            + rules + f'<path d="M{bx+58},{y0+3:.1f} V{y0+bh-3:.1f}" stroke="#F08A8D" stroke-width="3"/>'
            + ''.join(f'<circle cx="{bx+28}" cy="{y0 + bh*f:.1f}" r="9" fill="{WOOD}" stroke="{INK}" stroke-width="3"/>' for f in (0.3, 0.7))
            + ''.join(txt) + '</g>')

def cap(s):
    """'plain *blue* plain' -> spans"""
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

# ---------------- trifold poster on the table ----------------
PX0, PX1 = 300, 1060
WL, WR = 520, 840            # wing/center seams
PTOP, PBOT = 330, 860
LMAT = (316, 504); CMAT = (536, 824); RMAT = (856, 1044)

def table():
    return (f'<rect x="290" y="{PBOT}" width="780" height="22" rx="6" fill="{WOODL}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M296,{PBOT+22} H1064 L1070,1238 H290 Z" fill="{CLOTH}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            + ''.join(f'<path d="M{x},{PBOT+30} V1230" stroke="{CLOTH2}" stroke-width="5"/>' for x in range(360, 1060, 110))
            + f'<path d="M290,1238 H1070" stroke="{INK}" stroke-width="5"/>')

def board(c_left=YELL, c_mid=SKY, c_right=PINK):
    out = [f'<path d="M{PX0+8},{PTOP+22} L{WL+8},{PTOP+8} L{WR+8},{PTOP+8} L{PX1+8},{PTOP+22} L{PX1+8},{PBOT-2} L{PX0+8},{PBOT-2} Z" fill="{INK}" opacity="0.16"/>',
           f'<path d="M{PX0},{PTOP+14} L{WL},{PTOP} L{WL},{PBOT} L{PX0},{PBOT} Z" fill="#F4F6FA" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>',
           f'<path d="M{WR},{PTOP} L{PX1},{PTOP+14} L{PX1},{PBOT} L{WR},{PBOT} Z" fill="#F4F6FA" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>',
           f'<rect x="{WL}" y="{PTOP}" width="{WR-WL}" height="{PBOT-PTOP}" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>']
    out.append(f'<rect x="{LMAT[0]}" y="{PTOP+30}" width="{LMAT[1]-LMAT[0]}" height="{PBOT-PTOP-48}" rx="10" fill="{c_left}"/>')
    out.append(f'<rect x="{CMAT[0]}" y="{PTOP+18}" width="{CMAT[1]-CMAT[0]}" height="{PBOT-PTOP-36}" rx="10" fill="{c_mid}"/>')
    out.append(f'<rect x="{RMAT[0]}" y="{PTOP+30}" width="{RMAT[1]-RMAT[0]}" height="{PBOT-PTOP-48}" rx="10" fill="{c_right}"/>')
    return ''.join(out)

def strip(x0, x1, y, text, font, size, fill=WHITE, bg=BLUE, h=62, rot=0):
    fit(text, font, size, x1 - x0 - 24)
    cx = (x0 + x1) / 2
    return (f'<g transform="rotate({rot},{cx},{y+h/2})"><rect x="{x0}" y="{y}" width="{x1-x0}" height="{h}" rx="8" fill="{bg}" stroke="{INK}" stroke-width="4"/>'
            + T(cx, y + h / 2 + size * 0.36, text, font, size, fill) + '</g>')

def hand_lines(cx, y, lines, size=38, maxw=164, fill=INK, lh=44):
    out = []
    for i, s in enumerate(lines):
        fit(s, 'FHand', size, maxw)
        out.append(T(cx, y + i * lh, s, 'FHand', size, fill))
    return ''.join(out)

def stamp(cx, cy, word, ok, k, rot=-12):
    c = GREEN if ok else RED
    fit(word, 'FMontBlack', 34, 104)
    inner = (f'<g transform="rotate({rot},{cx},{cy})"><circle cx="{cx}" cy="{cy}" r="66" fill="{WHITE}" stroke="{c}" stroke-width="8"/>'
             f'<circle cx="{cx}" cy="{cy}" r="54" fill="none" stroke="{c}" stroke-width="3"/>'
             + T(cx, cy + 13, word, 'FMontBlack', 34, c) + '</g>')
    return popin(cx, cy, k, inner)

def experiment(lt, title, hyp, res_word, ok, res_lines, mock):
    """common layout for frames 2 to 5"""
    g = [board(YELL, SKY, PINK if not ok else MINT)]
    lc = (LMAT[0] + LMAT[1]) / 2; rc = (RMAT[0] + RMAT[1]) / 2; cc = (CMAT[0] + CMAT[1]) / 2
    g.append(strip(LMAT[0] + 8, LMAT[1] - 8, PTOP + 44, 'HYPOTHESIS', 'FHand', 33, WHITE, BLUE))
    g.append(strip(CMAT[0] + 10, CMAT[1] - 10, PTOP + 34, title, 'FMarker', 30, INK, YEL, 66))
    g.append(strip(RMAT[0] + 8, RMAT[1] - 8, PTOP + 44, 'RESULT', 'FHand', 33, WHITE, BLUE))
    hk = pop(lt, 0.25, 0.4)
    g.append(f'<g opacity="{hk:.2f}">' + bulb(lc, 500, 1.0, 0.6 + 0.4 * math.sin(lt * 5) ** 2) + hand_lines(lc, 630, hyp) + '</g>')
    g.append(mock)
    rk = back((lt - 2.15) / 0.4)
    g.append(stamp(rc, 520, res_word, ok, rk))
    tk = pop(lt, 2.4, 0.35)
    g.append(f'<g opacity="{tk:.2f}">' + hand_lines(rc, 660, res_lines, fill=GREEN if ok else RED) + '</g>')
    g.append(f'<g opacity="{tk:.2f}">' + doodle_face(rc, 772, ok, lt) + '</g>')
    g.append(f'<g opacity="{hk:.2f}">' + doodle_q(lc, 770, lt) + '</g>')
    return ''.join(g)

def doodle_face(cx, cy, ok, t):
    c = GREEN if ok else RED
    wob = 4 * math.sin(t * 3)
    mouth = (f'M{cx-16},{cy+8} Q{cx},{cy+24} {cx+16},{cy+8}' if ok else f'M{cx-16},{cy+18} Q{cx},{cy+4} {cx+16},{cy+18}')
    return (f'<g transform="rotate({wob:.1f},{cx},{cy})"><circle cx="{cx}" cy="{cy}" r="36" fill="none" stroke="{c}" stroke-width="5"/>'
            f'<circle cx="{cx-12}" cy="{cy-8}" r="5" fill="{c}"/><circle cx="{cx+12}" cy="{cy-8}" r="5" fill="{c}"/>'
            f'<path d="{mouth}" stroke="{c}" stroke-width="5" fill="none" stroke-linecap="round"/></g>')

def doodle_q(cx, cy, t):
    wob = 6 * math.sin(t * 2.6)
    return (f'<g transform="rotate({wob:.1f},{cx},{cy})"><circle cx="{cx}" cy="{cy}" r="36" fill="{WHITE}" stroke="{BLUE}" stroke-width="5"/>'
            + T(cx, cy + 17, '?', 'FMontBlack', 48, BLUE) + '</g>')

# ---------------- mocks (center panel, x 536..824, y 420..840) ----------------
def mock_form(lt, t):
    g = []
    x0, x1, y0 = 556, 804, 432
    g.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="236" rx="14" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>')
    fit('Contact us', 'FMontXB', 30, x1 - x0 - 30)
    g.append(T((x0 + x1) / 2, y0 + 46, 'Contact us', 'FMontXB', 30, INK))
    for k, y in enumerate((y0 + 70, y0 + 118)):
        g.append(f'<rect x="{x0+18}" y="{y}" width="{x1-x0-36}" height="36" rx="6" fill="#EEF2F7" stroke="{GREY}" stroke-width="3"/>')
    tk = clamp((lt - 0.5) / 0.6)
    g.append(f'<rect x="{x0+30}" y="{y0+84}" width="{(x1-x0-80)*tk:.0f}" height="8" rx="4" fill="{GREY}"/>')
    press = 1.0 - 0.08 * math.exp(-((lt - 1.25) / 0.08) ** 2)
    bx, by = (x0 + x1) / 2, y0 + 196
    sent = lt > 1.3
    fit('Sent!', 'FMontXB', 30, 120)
    g.append(f'<g transform="translate({bx},{by}) scale({press:.3f})"><rect x="-70" y="-24" width="140" height="48" rx="24" fill="{GREEN if sent else BLUE}"/>'
             + T(0, 11, 'Sent!' if sent else 'Send', 'FMontXB', 30, WHITE) + '</g>')
    # inbox: a little "checking" pulse, then nothing arrives
    iy = 700
    g.append(f'<rect x="{x0}" y="{iy}" width="{x1-x0}" height="118" rx="14" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>')
    fit("Mom's inbox", 'FHand', 34, x1 - x0 - 30)
    g.append(T((x0 + x1) / 2, iy + 44, "Mom's inbox", 'FHand', 34, INK))
    if 1.4 < lt < 2.0:
        g.append(''.join(f'<circle cx="{(x0+x1)/2 - 24 + k*24}" cy="{iy+80}" r="{6 + 3*max(0, math.sin(t*9 - k)):.1f}" fill="{GREY}"/>' for k in range(3)))
    nk = pop(lt, 2.0, 0.3)
    g.append(f'<g opacity="{nk:.2f}">' + T((x0 + x1) / 2, iy + 92, '0 new', 'FMontXB', 34, RED) + '</g>')
    return ''.join(g)

def mock_tap(lt, t):
    g = []
    cx = 680; y0, y1 = 432, 836; w = 220
    g.append(f'<rect x="{cx-w/2}" y="{y0}" width="{w}" height="{y1-y0}" rx="30" fill="{INK}"/>')
    sx0, sx1, sy0, sy1 = cx - w / 2 + 12, cx + w / 2 - 12, y0 + 34, y1 - 30
    g.append(f'<defs><clipPath id="scr"><rect x="{sx0}" y="{sy0}" width="{sx1-sx0}" height="{sy1-sy0}" rx="10"/></clipPath></defs>')
    g.append(f'<g clip-path="url(#scr)"><rect x="{sx0}" y="{sy0}" width="{sx1-sx0}" height="{sy1-sy0}" fill="#FFF6E5"/>')
    g.append(f'<rect x="{sx0}" y="{sy0}" width="{sx1-sx0}" height="70" fill="{YEL}"/>')
    fit('Sunny Side', 'FFredBold', 30, sx1 - sx0 - 20)
    g.append(T(cx, sy0 + 46, 'Sunny Side', 'FFredBold', 30, INK))
    # bread loaf picture
    g.append(f'<path d="M{cx-60},{sy0+170} Q{cx-60},{sy0+110} {cx},{sy0+110} Q{cx+60},{sy0+110} {cx+60},{sy0+170} Z" fill="#E0A458" stroke="{INK}" stroke-width="4"/>'
             f'<path d="M{cx-30},{sy0+130} l14,14 M{cx-2},{sy0+124} l14,14 M{cx+26},{sy0+130} l14,14" stroke="#B57A33" stroke-width="5" stroke-linecap="round"/>')
    # phone number shown as a flat picture (no link)
    ny = sy0 + 190
    tapping = (0.75 < lt < 0.95) or (1.25 < lt < 1.45)
    g.append(f'<rect x="{sx0+14}" y="{ny}" width="{sx1-sx0-28}" height="58" rx="8" fill="{"#CFE3FF" if tapping else "#EEE3CC"}"/>')
    fit('555-0142', 'FMontXB', 30, sx1 - sx0 - 40)
    g.append(T(cx, ny + 40, '555-0142', 'FMontXB', 30, INK))
    dk = pop(lt, 1.85, 0.3)
    g.append(f'<g opacity="{dk:.2f}"><rect x="{cx-48}" y="{ny+80}" width="96" height="44" rx="22" fill="{WHITE}" stroke="{GREY}" stroke-width="3"/>'
             + ''.join(f'<circle cx="{cx-24+k*24}" cy="{ny+102}" r="{5 + 2*math.sin(t*6+k):.1f}" fill="{GREY}"/>' for k in range(3)) + '</g>')
    g.append('</g>')
    # fingertip under the number box: pokes up toward it and stops just short of its edge
    fy = ny + 70 + (0 if tapping else 14) + 40 * (1 - pop(lt, 0.4, 0.3))
    fo = pop(lt, 0.4, 0.2) * (1 - pop(lt, 1.6, 0.2))
    g.append(f'<g opacity="{fo:.2f}" clip-path="url(#scr)"><g transform="translate({cx},{fy:.1f})">'
             f'<rect x="-16" y="0" width="32" height="90" rx="16" fill="#A86B4A" stroke="{INK}" stroke-width="3"/>'
             f'<rect x="-9" y="6" width="18" height="16" rx="6" fill="#E9C2A8"/></g></g>')
    g.append(f'<rect x="{cx-34}" y="{y0+12}" width="68" height="10" rx="5" fill="#3A4256"/>')
    return ''.join(g)

def mock_five(lt, t):
    g = []
    # stopwatch counting 5 -> 0
    sx, sy, r = 680, 510, 52
    left = max(0, 5 - int(clamp((lt - 0.4) / 1.6) * 5))
    frac = clamp((lt - 0.4) / 1.6)
    g.append(f'<rect x="{sx-12}" y="{sy-r-22}" width="24" height="18" rx="4" fill="{INK}"/>')
    g.append(f'<circle cx="{sx}" cy="{sy}" r="{r}" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>')
    if frac > 0:
        a = math.radians(-90 + 360 * frac)
        large = 1 if frac > 0.5 else 0
        g.append(f'<path d="M{sx},{sy} L{sx},{sy-r+10} A{r-10},{r-10} 0 {large} 1 {sx+(r-10)*math.cos(a):.1f},{sy+(r-10)*math.sin(a):.1f} Z" fill="{YELL}"/>')
    g.append(T(sx, sy + 20, f'{left}s', 'FMontBlack', 48, INK))
    # homepage card
    x0, x1, y0 = 556, 804, 584
    g.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="170" rx="14" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="16" rx="8" fill="{YEL}"/>')
    for i, s in enumerate(('Fresh bread', '& cakes')):
        fit(s, 'FMontBlack', 32, x1 - x0 - 30)
        g.append(T((x0 + x1) / 2, y0 + 62 + i * 40, s, 'FMontBlack', 32, INK))
    g.append(f'<rect x="{(x0+x1)/2-80}" y="{y0+114}" width="160" height="40" rx="20" fill="{BLUE}"/>')
    fit('Order', 'FMontXB', 30, 140)
    g.append(T((x0 + x1) / 2, y0 + 145, 'Order', 'FMontXB', 30, WHITE))
    # friend's answer bubble
    bk = back((lt - 1.9) / 0.35)
    bx0, bx1, by0 = 572, 788, 772
    fit('"A bakery!"', 'FHand', 40, bx1 - bx0 - 24)
    g.append(popin((bx0 + bx1) / 2, by0 + 30, bk,
                   f'<rect x="{bx0}" y="{by0}" width="{bx1-bx0}" height="58" rx="29" fill="{WHITE}" stroke="{GREEN}" stroke-width="4"/>'
                   + T((bx0 + bx1) / 2, by0 + 42, '"A bakery!"', 'FHand', 40, GREEN)))
    return ''.join(g)

def mock_hours(lt, t):
    g = []
    x0, x1 = 556, 804
    def card(y, head, val, valc, k):
        fit(head, 'FHand', 34, x1 - x0 - 24); fit(val, 'FMontXB', 32, x1 - x0 - 24)
        inner = (f'<rect x="{x0}" y="{y}" width="{x1-x0}" height="128" rx="14" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>'
                 + T((x0 + x1) / 2, y + 44, head, 'FHand', 34, '#5A6273') + T((x0 + x1) / 2, y + 96, val, 'FMontXB', 32, valc))
        return f'<g opacity="{k:.2f}" transform="translate(0,{18*(1-k):.1f})">{inner}</g>'
    g.append(card(434, 'Our website', 'Sun: Closed', INK, pop(lt, 0.45, 0.35)))
    g.append(card(682, 'Search result', 'Sun: 8 to 2', INK, pop(lt, 1.05, 0.35)))
    nk = back((lt - 1.6) / 0.35)
    cy = 622
    g.append(popin(680, cy, nk, f'<circle cx="680" cy="{cy}" r="34" fill="{RED}" stroke="{INK}" stroke-width="4"/>'
                   f'<path d="M664,{cy-8} h32 M664,{cy+8} h32 M686,{cy-20} l-12,40" stroke="{WHITE}" stroke-width="6" stroke-linecap="round"/>'))
    return ''.join(g)

# ---------------- scenes ----------------
LOGO = None

def scene1(lt, t):
    g = [board(YELL, SKY, MINT)]
    # left wing: a cupcake + a "?" ; right wing: magnifier on a website
    lc = (LMAT[0] + LMAT[1]) / 2; rc = (RMAT[0] + RMAT[1]) / 2
    ck = pop(lt, 0.4, 0.4)
    g.append(f'<g opacity="{ck:.2f}">'
             f'<path d="M{lc-50},{560} L{lc+50},{560} L{lc+36},{640} L{lc-36},{640} Z" fill="{PINK}" stroke="{INK}" stroke-width="4"/>'
             + ''.join(f'<path d="M{lc-30+k*20},{566} V{634}" stroke="#E79AAE" stroke-width="4"/>' for k in range(4))
             + f'<path d="M{lc-58},{560} Q{lc-60},{510} {lc-20},{506} Q{lc},{470} {lc+22},{506} Q{lc+62},{510} {lc+58},{560} Z" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>'
             f'<circle cx="{lc}" cy="{482}" r="12" fill="{RED}" stroke="{INK}" stroke-width="3"/>'
             + hand_lines(lc, 720, ['Mom\'s', 'bakery'], 38) + '</g>')
    mk = pop(lt, 0.6, 0.4)
    mx = 938 + 24 * math.sin(t * 2)
    g.append(f'<g opacity="{mk:.2f}"><rect x="{RMAT[0]+18}" y="448" width="{RMAT[1]-RMAT[0]-36}" height="200" rx="10" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>'
             f'<path d="M{RMAT[0]+18},468 a20,20 0 0 1 20,-20 H{RMAT[1]-38} a20,20 0 0 1 20,20 V476 H{RMAT[0]+18} Z" fill="{BLUE}"/>'
             + ''.join(f'<rect x="{RMAT[0]+36}" y="{496+k*24}" width="{110-k*26}" height="10" rx="5" fill="{GREY}"/>' for k in range(3))
             + f'<g transform="translate({mx:.1f},578)"><circle r="26" fill="#BFE6FF" fill-opacity="0.6" stroke="{INK}" stroke-width="5"/>'
             f'<path d="M19,19 L38,38" stroke="{INK}" stroke-width="10" stroke-linecap="round"/></g>'
             + hand_lines(rc, 720, ['4 tests', '2 min each'], 38) + '</g>')
    # center: the project title
    cc = (CMAT[0] + CMAT[1]) / 2
    g.append(strip(CMAT[0] + 10, CMAT[1] - 10, PTOP + 34, 'MY PROJECT', 'FMarker', 34, INK, YEL, 66))
    lines = [('Is my', INK), ('mom\'s', INK), ('bakery site', BLUE), ('working?', INK)]
    for i, (s, c) in enumerate(lines):
        k = pop(lt, 0.15 + i * 0.12, 0.35)
        fz = 46 if i != 2 else 38
        fit(s, 'FMontBlack', fz, CMAT[1] - CMAT[0] - 26)
        g.append(f'<g opacity="{k:.2f}" transform="translate(0,{14*(1-k):.1f})">' + T(cc, 494 + i * 66, s, 'FMontBlack', fz, c) + '</g>')
    sk = back((lt - 0.9) / 0.4)
    fit('(example bakery)', 'FHand', 34, CMAT[1] - CMAT[0] - 40)
    g.append(popin(cc, 790, sk, f'<g transform="rotate(-3,{cc},790)"><rect x="{CMAT[0]+26}" y="762" width="{CMAT[1]-CMAT[0]-52}" height="56" rx="10" fill="{WHITE}" stroke="{GREY}" stroke-width="3" stroke-dasharray="10 6"/>'
                                     + T(cc, 801, '(example bakery)', 'FHand', 34, '#5A6273') + '</g>'))
    return ''.join(g)

def scene_exp(n):
    data = {
        1: ('FORM TEST', ['Messages', 'reach Mom.'], 'FAIL', False, ['It never', 'showed up.'], mock_form),
        2: ('TAP TEST', ['Tap it and', 'it calls.'], 'FAIL', False, ['It\'s just', 'a picture.'], mock_tap),
        3: ('5-SECOND TEST', ['People get', 'it fast.'], 'PASS', True, ['Friend said', '"bakery!"'], mock_five),
        4: ('HOURS TEST', ['The hours', 'match.'], 'FAIL', False, ['Sunday is', 'different.'], mock_hours),
    }[n]
    def fn(lt, t):
        title, hyp, word, ok, res, mock = data
        return experiment(lt, title, hyp, word, ok, res, mock(lt, t))
    return fn

def ribbon(cx, cy, k, t):
    sway = 3 * math.sin(t * 2)
    inner = (f'<g transform="rotate({sway:.1f},{cx},{cy})">'
             f'<path d="M{cx-34},{cy+30} L{cx-46},{cy+150} L{cx-22},{cy+132} L{cx-6},{cy+156} L{cx+4},{cy+36} Z" fill="{BLUE}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
             f'<path d="M{cx+34},{cy+30} L{cx+46},{cy+150} L{cx+22},{cy+132} L{cx+6},{cy+156} L{cx-4},{cy+36} Z" fill="{BLUED}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
             + ''.join(f'<circle cx="{cx + 60*math.cos(math.radians(a)):.1f}" cy="{cy + 60*math.sin(math.radians(a)):.1f}" r="14" fill="{BLUE}" stroke="{INK}" stroke-width="3"/>' for a in range(0, 360, 30))
             + f'<circle cx="{cx}" cy="{cy}" r="56" fill="{BLUE}"/><circle cx="{cx}" cy="{cy}" r="44" fill="{WHITE}" stroke="{INK}" stroke-width="3"/>'
             + T(cx, cy + 14, '1st', 'FMontBlack', 40, BLUE) + '</g>')
    return popin(cx, cy, k, inner)

JUDGE = dict(skin='#E0B08A', hair='#8C8C8C', hairstyle='short', outfit='suit', jacket='#3D4B66', tie=BLUE, pocket=YEL,
             trousers='#2E3445', shoes='#4A2E1E', glasses=True)

def scene6(lt, t):
    # narrower board for the judge's turn: the to-do list for Mom, ribbon on the right wing
    g = []
    x0, x1, s0, s1 = 290, 740, 370, 660
    g.append(f'<path d="M{x0},{PTOP+14} L{s0},{PTOP} L{s0},{PBOT} L{x0},{PBOT} Z" fill="#F4F6FA" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    g.append(f'<path d="M{s1},{PTOP} L{x1},{PTOP+14} L{x1},{PBOT} L{s1},{PBOT} Z" fill="#F4F6FA" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    g.append(f'<rect x="{s0}" y="{PTOP}" width="{s1-s0}" height="{PBOT-PTOP}" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<rect x="{x0+12}" y="{PTOP+30}" width="{s0-x0-24}" height="{PBOT-PTOP-48}" rx="10" fill="{SKY}"/>')
    g.append(f'<rect x="{s0+14}" y="{PTOP+18}" width="{s1-s0-28}" height="{PBOT-PTOP-36}" rx="10" fill="{YELL}"/>')
    g.append(f'<rect x="{s1+12}" y="{PTOP+30}" width="{x1-s1-24}" height="{PBOT-PTOP-48}" rx="10" fill="{SKY}"/>')
    cc = (s0 + s1) / 2
    g.append(strip(s0 + 24, s1 - 24, PTOP + 34, 'TO-DO', 'FMarker', 34, INK, WHITE, 66))
    items = [('Fix the form', False), ('Tap-to-call', False), ('Homepage', True), ('Update hours', False)]
    for i, (s, ok) in enumerate(items):
        k = pop(lt, 0.3 + i * 0.18, 0.3)
        y = 488 + i * 86
        fit(s, 'FHand', 34, s1 - s0 - 96)
        box = (f'<rect x="{s0+30}" y="{y-30}" width="40" height="40" rx="6" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>'
               + (check(s0 + 50, y - 10, 1.0, GREEN, 6) if ok else ''))
        g.append(f'<g opacity="{k:.2f}">' + box + T(s0 + 82, y + 2, s, 'FHand', 34, INK if not ok else '#5A6273', 'start') + '</g>')
    g.append(f'<g opacity="{pop(lt,1.1,0.3):.2f}">' + hand_lines(cc, 830, ['for Mom'], 36, s1 - s0 - 40, BLUE) + '</g>')
    # left wing stars, right wing ribbon
    lc = (x0 + s0) / 2
    for k, yy in enumerate((470, 600, 730)):
        sc = 1 + 0.12 * math.sin(t * 4 + k)
        pts = ' '.join(f'{lc + 30*sc*(1 if j%2==0 else 0.45)*math.cos(math.radians(-90+j*36)):.1f},{yy + 30*sc*(1 if j%2==0 else 0.45)*math.sin(math.radians(-90+j*36)):.1f}' for j in range(10))
        g.append(f'<polygon points="{pts}" fill="{YEL}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    rc_ = (s1 + x1) / 2
    for k, yy in enumerate((470, 600, 730)):
        sc = 1 + 0.12 * math.sin(t * 4 + k + 1.5)
        pts = ' '.join(f'{rc_ + 30*sc*(1 if j%2==0 else 0.45)*math.cos(math.radians(-90+j*36)):.1f},{yy + 30*sc*(1 if j%2==0 else 0.45)*math.sin(math.radians(-90+j*36)):.1f}' for j in range(10))
        g.append(f'<polygon points="{pts}" fill="{YEL}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    # table (narrower, plain cloth) with the blue ribbon pinned on the front
    g.append(f'<rect x="280" y="{PBOT}" width="470" height="22" rx="6" fill="{WOODL}" stroke="{INK}" stroke-width="4"/>'
             f'<path d="M286,{PBOT+22} H744 L750,1238 H280 Z" fill="{GREEN}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
             + f'<path d="M280,1238 H750" stroke="{INK}" stroke-width="5"/>')
    rk = back((lt - 0.9) / 0.45)
    g.append(ribbon(515, 980, rk, t))
    g.append(figure(918, 1252, 1.5, JUDGE, 'clip', t, 'happy'))
    return ''.join(g)

def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = [f'<rect x="0" y="0" width="{W}" height="1560" fill="{BLUE}"/>']
    grid = ''.join(f'<path d="M{x},0 V1560" stroke="#3F82E0" stroke-width="2"/>' for x in range(0, W + 1, 60))
    grid += ''.join(f'<path d="M0,{y} H{W}" stroke="#3F82E0" stroke-width="2"/>' for y in range(0, 1561, 60))
    g.append(grid)
    g.append(bunting(t))
    k = ease(lt / 0.5)
    lw = 600; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{230 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    for s in ('Did a test fail?', "Let's fix it."):
        fit(s, 'FMontBlack', 84, 960)
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 610, 'Did a test fail?', 'FMontBlack', 84, WHITE)
             + T(540, 720, "Let's fix it.", 'FMontBlack', 96, YEL) + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    fit('Send me a DM', 'FMontXB', 56, 520)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,880) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-300" y="-64" width="600" height="128" rx="64" fill="{BLUED}" transform="translate(6,10)"/>'
             f'<rect x="-300" y="-64" width="600" height="128" rx="64" fill="{YEL}" stroke="{INK}" stroke-width="6"/>'
             + T(0, 20, 'Send me a DM', 'FMontXB', 56, INK) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1030, 'thirdhandai.com', 'FMontBold', 46, WHITE) + '</g>')
    # kid with the ribbon waves from the floor
    g.append(f'<rect x="0" y="1150" width="{W}" height="410" fill="{WOOD}"/><rect x="0" y="1150" width="{W}" height="10" fill="{WOODD}"/>')
    g.append(''.join(f'<path d="M0,{y} H{W}" stroke="{WOODD}" stroke-width="3" opacity="0.6"/>' for y in range(1180, 1560, 34)))
    g.append(kid(250, 1530, 0.64, 'wave', t, 'happy'))
    tx0, tx1, ty0, ty1 = 440, 1000, 1190, 1390
    s0_, s1_ = 560, 880
    g.append(f'<path d="M{tx0},{ty0+10} L{s0_},{ty0} L{s0_},{ty1} L{tx0},{ty1} Z" fill="#F4F6FA" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
             f'<path d="M{s1_},{ty0} L{tx1},{ty0+10} L{tx1},{ty1} L{s1_},{ty1} Z" fill="#F4F6FA" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
             f'<rect x="{s0_}" y="{ty0}" width="{s1_-s0_}" height="{ty1-ty0}" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
             f'<rect x="{s0_+12}" y="{ty0+12}" width="{s1_-s0_-24}" height="{ty1-ty0-24}" rx="8" fill="{MINT}"/>')
    fit('ALL PASS', 'FMarker', 40, s1_ - s0_ - 40)
    g.append(T((s0_ + s1_) / 2, ty0 + 66, 'ALL PASS', 'FMarker', 40, GREEN))
    for k in range(4):
        ck = back((lt - 0.7 - k * 0.15) / 0.3)
        cx_ = s0_ + 52 + k * 72
        g.append(popin(cx_, ty0 + 132, ck, f'<circle cx="{cx_}" cy="{ty0+132}" r="26" fill="{WHITE}" stroke="{GREEN}" stroke-width="4"/>' + check(cx_, ty0 + 134, 0.9, GREEN, 6)))
    for cx_ in ((tx0 + s0_) / 2, (s1_ + tx1) / 2):
        for k, yy in enumerate((ty0 + 60, ty0 + 140)):
            sc = 1 + 0.12 * math.sin(t * 4 + k + cx_)
            pts = ' '.join(f'{cx_ + 26*sc*(1 if j%2==0 else 0.45)*math.cos(math.radians(-90+j*36)):.1f},{yy + 26*sc*(1 if j%2==0 else 0.45)*math.sin(math.radians(-90+j*36)):.1f}' for j in range(10))
            g.append(f'<polygon points="{pts}" fill="{YEL}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    g.append(f'<rect x="{tx0-10}" y="{ty1}" width="{tx1-tx0+20}" height="18" rx="5" fill="{WOODL}" stroke="{INK}" stroke-width="4"/>'
             f'<path d="M{tx0-6},{ty1+18} H{tx1+6} L{tx1+10},1530 H{tx0-10} Z" fill="{GREEN}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    return ''.join(g)

SCENE_FN = [scene1, scene_exp(1), scene_exp(2), scene_exp(3), scene_exp(4), scene6, scene7]
TAGS = [('SCIENCE FAIR', BLUE), ('TEST 1 OF 4', BLUE), ('TEST 2 OF 4', BLUE), ('TEST 3 OF 4', BLUE), ('TEST 4 OF 4', BLUE), ('JUDGING', GREEN)]
KID = [('wave', 'happy'), ('eureka', 'happy'), ('phone', 'oops'), ('eureka', 'happy'), ('eureka', 'oops'), ('cheer', 'happy')]
CAPS = [
    ['4 quick tests for *your*', '*website*, science fair style.'],
    ['Test 1: send yourself a', 'message through your *form*.'],
    ['Test 2: on your phone,', 'try to *tap your number*.'],
    ['Test 3: 5 seconds on your', 'homepage. Can a *friend* tell', 'what you sell?'],
    ['Test 4: search your name.', 'Do the *hours match*?'],
    ['Blue ribbon for the kid.', 'A *to-do list* for Mom.'],
]

def draw_scene(i, lt, t):
    if i == 6:
        return scene7(lt, t) + bench(t)
    out = [wall(), floor(), bunting(t), clock(t), airplane(t)]
    if i != 5:
        out.append(table())
    out.append(SCENE_FN[i](lt, t))
    pose, mood = KID[i]
    if i == 4 and lt < 2.15:
        pose = 'phone'
    if i in (2,) and lt > 2.15:
        mood = 'oops'
    if i == 1:
        mood = 'happy' if lt < 2.15 else 'oops'
    if i == 4:
        mood = 'happy' if lt < 2.15 else 'oops'
    out.append(kid(124 if i != 5 else 150, 1252, 1.08, pose, t, mood))
    out.append(caption([cap(s) for s in CAPS[i]], lt))
    out.append(bench(t))
    out.append(tag(*TAGS[i] if False else (TAGS[i][0], lt, TAGS[i][1])))
    return ''.join(out)

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    if i > 0 and a < 1:
        parts.append(draw_scene(i - 1, t - SCENES[i - 1][0], t))
    parts.append(f'<g opacity="{a:.3f}">{draw_scene(i, t - s, t)}</g>')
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
        for n in range(int(DUR * FPS)):
            frame_svg(n / FPS)
        print('all frames build'); sys.exit()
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
