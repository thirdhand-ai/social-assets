#!/usr/bin/env python3
"""Third Hand AI reel: "Is anyone out there?" (retro space mission).
Generates one SVG per video frame, rasterizes with rsvg-convert, then ffmpeg."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()

NAVY = '#0B1033'; CREAM = '#FFF3D6'; AMBER = '#FFC145'; CYAN = '#5CE1E6'
BLUE = '#2A73D9'; GREEN = '#1A845C'; RED = '#FF5A5F'; ORANGE = '#FF8A3D'
SUIT = '#F4F1EA'; INK = '#232849'

SCENES = [(0.0, 4.62), (4.62, 8.37), (8.37, 12.3), (12.3, 16.0), (16.0, 18.67), (18.67, 23.63), (23.63, 27.86)]
DUR = SCENES[-1][1]
FADE = 0.35

BG = [  # top, mid, bottom gradient per scene
    ('#0B1033', '#24206B', '#4B2C7F'),
    ('#0A1238', '#1C2D74', '#3B3A8C'),
    ('#071A2E', '#0E3550', '#1E4F6B'),
    ('#05060F', '#141235', '#2A1E52'),
    ('#1A0A26', '#3E1238', '#6A1F3D'),
    ('#0B1D3F', '#1D4E89', '#2E8A7A'),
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

def lerp(a, b, k): return a + (b - a) * k

def hexmix(c1, c2, k):
    a = [int(c1[i:i+2], 16) for i in (1, 3, 5)]; b = [int(c2[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(round(lerp(x, y, k))) for x, y in zip(a, b))

# ---------- persistent world: stars, planet, satellite, ground ----------
rng = random.Random(7)
STARS = [(rng.uniform(0, W), rng.uniform(0, 1560), rng.uniform(1.6, 4.2), rng.uniform(0, 6.28), rng.uniform(1.2, 3.2)) for _ in range(170)]
for _ in range(60):  # denser near the top band
    STARS.append((rng.uniform(0, W), rng.uniform(0, 380), rng.uniform(1.8, 4.6), rng.uniform(0, 6.28), rng.uniform(1.5, 3.5)))

def stars(t, color='#FFFFFF'):
    out = []
    for x, y, r, ph, sp in STARS:
        o = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * sp + ph))
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{color}" opacity="{o:.2f}"/>')
        if r > 3.9:  # a few sparkle crosses
            L = r * 3.2 * o
            out.append(f'<path d="M{x-L:.1f},{y:.1f}H{x+L:.1f}M{x:.1f},{y-L:.1f}V{y+L:.1f}" stroke="{color}" stroke-width="1.6" opacity="{o*0.8:.2f}"/>')
    return ''.join(out)

def shooting(t, period=2.6, offset=0.0, y0=60):
    k = ((t + offset) % period) / 0.9
    if k > 1: return ''
    x = lerp(-120, 1200, k); y = y0 + k * 240
    o = math.sin(k * math.pi)
    return (f'<g opacity="{o:.2f}"><line x1="{x:.1f}" y1="{y:.1f}" x2="{x-190:.1f}" y2="{y-36:.1f}" stroke="url(#trail)" stroke-width="5" stroke-linecap="round"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#FFFFFF"/></g>')

def planet(t):
    cx, cy = 905, 190 + 8 * math.sin(t * 1.1)
    mo = t * 1.4
    mx, my = cx + 120 * math.cos(mo), cy + 34 * math.sin(mo)
    moon_front = math.sin(mo) > 0
    moon = f'<circle cx="{mx:.1f}" cy="{my:.1f}" r="13" fill="#D9D4F2"/><circle cx="{mx-4:.1f}" cy="{my-3:.1f}" r="4" fill="#B5AEDB"/>'
    p = (f'<circle cx="{cx}" cy="{cy:.1f}" r="120" fill="url(#pglow)"/>'
         + ('' if moon_front else moon) +
         f'<ellipse cx="{cx}" cy="{cy:.1f}" rx="118" ry="26" fill="none" stroke="#F7C77E" stroke-width="10" opacity="0.55" transform="rotate(-14 {cx} {cy:.1f})"/>'
         f'<circle cx="{cx}" cy="{cy:.1f}" r="64" fill="url(#pbody)"/>'
         f'<path d="M{cx-60},{cy-14:.1f} Q{cx},{cy-30:.1f} {cx+60},{cy-12:.1f}" stroke="#F49A5C" stroke-width="10" fill="none" opacity="0.7"/>'
         f'<path d="M{cx-56},{cy+20:.1f} Q{cx},{cy+6:.1f} {cx+58},{cy+24:.1f}" stroke="#C9573A" stroke-width="8" fill="none" opacity="0.6"/>'
         f'<path d="M{cx-118*math.cos(0.244):.1f},{cy+118*math.sin(0.244):.1f} A118,26 -14 0 0 {cx+118*math.cos(0.244):.1f},{cy-118*math.sin(0.244):.1f}" fill="none" stroke="#F7C77E" stroke-width="10" opacity="0.9"/>'
         + (moon if moon_front else ''))
    return p

def satellite(t):
    k = (t % 9.0) / 9.0
    x = lerp(-140, 1220, k); y = 300 - 120 * k + 10 * math.sin(t * 2)
    blink = AMBER if int(t * 3) % 2 == 0 else '#5A4A20'
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({-12 + 6*math.sin(t):.1f})">'
            f'<rect x="-70" y="-14" width="48" height="28" fill="{BLUE}" stroke="#9CC2F5" stroke-width="2"/>'
            f'<line x1="-58" y1="-14" x2="-58" y2="14" stroke="#9CC2F5" stroke-width="2"/><line x1="-46" y1="-14" x2="-46" y2="14" stroke="#9CC2F5" stroke-width="2"/><line x1="-34" y1="-14" x2="-34" y2="14" stroke="#9CC2F5" stroke-width="2"/>'
            f'<rect x="22" y="-14" width="48" height="28" fill="{BLUE}" stroke="#9CC2F5" stroke-width="2"/>'
            f'<line x1="34" y1="-14" x2="34" y2="14" stroke="#9CC2F5" stroke-width="2"/><line x1="46" y1="-14" x2="46" y2="14" stroke="#9CC2F5" stroke-width="2"/><line x1="58" y1="-14" x2="58" y2="14" stroke="#9CC2F5" stroke-width="2"/>'
            f'<rect x="-22" y="-20" width="44" height="40" rx="6" fill="#D7DAE6"/><line x1="0" y1="-20" x2="0" y2="-42" stroke="#D7DAE6" stroke-width="4"/>'
            f'<circle cx="0" cy="-44" r="6" fill="{blink}"/></g>')

def hill_path(base, amps, shift, top=1920):
    pts = []
    for i in range(0, 2 * W + 1, 12):
        x = i - shift
        y = base + sum(a * math.sin(2 * math.pi * f * (i) / W + p) for a, f, p in amps)
        pts.append(f'{x:.1f},{y:.1f}')
    return f'M{-shift:.1f},{top} L' + ' L'.join(pts) + f' L{2*W-shift:.1f},{top} Z'

FAR = [(22, 2, 0.3), (12, 5, 1.1)]
NEAR = [(26, 1, 2.0), (14, 3, 0.4), (6, 7, 1.7)]
CRATERS = [(130, 34, 10), (420, 52, 14), (700, 26, 8), (930, 44, 12)]

def ground(t, far='#4A3F7A', near='#7E74AE', crater='#655B98', rim='#9C94C8'):
    sf = (t * 40) % W; sn = (t * 95) % W
    g = [f'<path d="{hill_path(1650, FAR, sf)}" fill="{far}"/>',
         f'<path d="{hill_path(1750, NEAR, sn)}" fill="{near}"/>']
    for rep in (0, W):
        for cx, rx, ry in CRATERS:
            x = cx + rep - sn
            if -80 < x < W + 80:
                yb = 1750 + sum(a * math.sin(2 * math.pi * f * (cx + rep) / W + p) for a, f, p in NEAR) + 70
                g.append(f'<ellipse cx="{x:.1f}" cy="{yb:.1f}" rx="{rx}" ry="{ry}" fill="{crater}"/>'
                         f'<path d="M{x-rx:.1f},{yb:.1f} A{rx},{ry} 0 0 0 {x+rx:.1f},{yb:.1f}" fill="none" stroke="{rim}" stroke-width="4"/>')
    # rocks further down
    for rep in (0, W):
        for cx, cy, r in ((260, 1890, 16), (610, 1870, 11), (880, 1900, 20)):
            x = cx + rep - sn
            if -40 < x < W + 40:
                g.append(f'<circle cx="{x:.1f}" cy="{cy}" r="{r}" fill="{crater}"/>')
    return ''.join(g)

def rover(t, body=GREEN):
    x = 260 + 70 * math.sin(t * 0.7)
    yb = 1750 + sum(a * math.sin(2 * math.pi * f * ((x + (t * 95) % W) % W) / W + p) for a, f, p in NEAR) - 8
    bump = 3 * math.sin(t * 9)
    ang = (t * 420) % 360
    wheel = lambda wx: (f'<g transform="translate({wx},{0}) rotate({ang:.0f})"><circle r="22" fill="{INK}"/><circle r="9" fill="#9AA0BD"/>'
                        f'<line x1="-20" y1="0" x2="20" y2="0" stroke="#9AA0BD" stroke-width="4"/><line x1="0" y1="-20" x2="0" y2="20" stroke="#9AA0BD" stroke-width="4"/></g>')
    blink = AMBER if int(t * 2.5) % 2 == 0 else '#6B5520'
    dust = ''.join(f'<circle cx="{-70 - ((t*60 + i*23) % 70):.1f}" cy="{-6 - ((t*40 + i*17) % 30):.1f}" r="{5 - i:.1f}" fill="#C9C2E8" opacity="{0.6 - i*0.1:.2f}"/>' for i in range(4))
    return (f'<g transform="translate({x:.1f},{yb + bump:.1f})">{dust}{wheel(-44)}{wheel(0)}{wheel(44)}'
            f'<rect x="-66" y="-66" width="132" height="44" rx="10" fill="{body}"/>'
            f'<rect x="-50" y="-58" width="54" height="26" rx="5" fill="#E6F2EC"/>'
            f'<rect x="20" y="-92" width="52" height="30" rx="6" fill="#D7DAE6"/><circle cx="58" cy="-77" r="8" fill="{INK}"/>'
            f'<line x1="-40" y1="-66" x2="-40" y2="-118" stroke="#D7DAE6" stroke-width="5"/><circle cx="-40" cy="-122" r="8" fill="{blink}"/></g>')

# ---------- characters and props ----------
def astronaut(x, y, s=1.0, rot=0, mood='calm', t=0, flame=False, wave=False):
    face = '#8D5A3B'; hair = '#2A1A14'
    if mood == 'worried':
        mouth = '<ellipse cx="0" cy="-70" rx="7" ry="6" fill="#4A2416"/>'
        brows = '<path d="M-22,-104 l12,-5 M22,-104 l-12,-5" stroke="#2A1A14" stroke-width="4" stroke-linecap="round"/>'
    elif mood == 'happy':
        mouth = '<path d="M-14,-76 Q0,-60 14,-76" fill="#4A2416"/>'
        brows = ''
    else:
        mouth = '<path d="M-11,-73 Q0,-65 11,-73" stroke="#4A2416" stroke-width="4" fill="none" stroke-linecap="round"/>'
        brows = ''
    flame_svg = ''
    if flame:
        fl = 60 + 18 * math.sin(t * 30)
        flame_svg = (f'<path d="M-62,40 Q-62-0 -96,0 Q-62-0 -62,40 Z" fill="none"/>'
                     f'<path d="M-78,30 L{-78-fl:.1f},50 L-78,70 Z" fill="{ORANGE}"/><path d="M-78,40 L{-78-fl*0.6:.1f},50 L-78,60 Z" fill="{AMBER}"/>')
    arm_r = (f'<g transform="rotate({18*math.sin(t*7):.1f} 52 -10)"><path d="M52,-10 Q96,-40 98,-92" stroke="#F4F1EA" stroke-width="30" fill="none" stroke-linecap="round"/>'
             f'<circle cx="98" cy="-98" r="18" fill="{ORANGE}"/></g>') if wave else \
            '<path d="M50,-8 Q60,40 24,52" stroke="#F4F1EA" stroke-width="30" fill="none" stroke-linecap="round"/>'
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({s})">{flame_svg}'
            f'<rect x="-82" y="-30" width="40" height="110" rx="14" fill="#C9CEDC" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="-52" y="90" width="42" height="80" rx="16" fill="{SUIT}" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="10" y="90" width="42" height="80" rx="16" fill="{SUIT}" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="-56" y="150" width="50" height="28" rx="10" fill="{INK}"/><rect x="6" y="150" width="50" height="28" rx="10" fill="{INK}"/>'
            f'<rect x="-64" y="-36" width="128" height="140" rx="40" fill="{SUIT}" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="-62" y="48" width="124" height="16" fill="{ORANGE}"/>'
            f'<rect x="-30" y="0" width="34" height="26" rx="6" fill="{BLUE}"/><circle cx="18" cy="13" r="7" fill="{GREEN}"/>'
            '<path d="M-50,-8 Q-62,40 -26,52" stroke="#F4F1EA" stroke-width="30" fill="none" stroke-linecap="round"/>'
            f'{arm_r}'
            + ('' if wave else f'<rect x="-30" y="24" width="56" height="88" rx="10" fill="{INK}" transform="rotate(-8)"/><rect x="-24" y="32" width="44" height="66" rx="5" fill="{CYAN}" opacity="0.85" transform="rotate(-8)"/>')
            + f'<circle cx="-26" cy="54" r="15" fill="{ORANGE}"/>' + ('' if wave else f'<circle cx="24" cy="54" r="15" fill="{ORANGE}"/>')
            + f'<line x1="44" y1="-140" x2="64" y2="-196" stroke="{INK}" stroke-width="5"/><circle cx="66" cy="-200" r="9" fill="{AMBER if int(t*3)%2==0 else RED}"/>'
            f'<circle cx="0" cy="-92" r="82" fill="{SUIT}" stroke="{INK}" stroke-width="5"/>'
            f'<circle cx="0" cy="-88" r="64" fill="#1B2150"/>'
            f'<path d="M-46,-96 Q-44,-140 0,-142 Q44,-140 46,-96 Q40,-118 0,-120 Q-40,-118 -46,-96Z" fill="{hair}"/>'
            f'<circle cx="0" cy="-86" r="40" fill="{face}"/>'
            f'<path d="M-42,-92 Q-40,-134 0,-132 Q40,-134 42,-92 Q30,-116 0,-116 Q-30,-116 -42,-92Z" fill="{hair}"/>'
            f'<circle cx="-15" cy="-90" r="5" fill="#1B0E08"/><circle cx="15" cy="-90" r="5" fill="#1B0E08"/>{brows}{mouth}'
            f'<circle cx="-24" cy="-76" r="6" fill="#C9735A" opacity="0.6"/><circle cx="24" cy="-76" r="6" fill="#C9735A" opacity="0.6"/>'
            f'<path d="M-50,-110 A64,64 0 0 1 -10,-148" stroke="#FFFFFF" stroke-width="9" fill="none" opacity="0.35" stroke-linecap="round"/>'
            '</g>')

def envelope(x, y, w, h, rot=0, fill=CREAM, stroke=INK, sw=5):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f})">'
            f'<rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="{h*0.08:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
            f'<path d="M{-w/2},{-h/2} L0,{h*0.08:.1f} L{w/2},{-h/2}" fill="none" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"/>'
            f'<path d="M{-w/2},{h/2} L{-w*0.12:.1f},{-h*0.04:.1f} M{w/2},{h/2} L{w*0.12:.1f},{-h*0.04:.1f}" fill="none" stroke="{stroke}" stroke-width="{sw*0.7:.1f}"/></g>')

def phone(x, y, w, h, inner, screen='#FFFFFF'):
    return (f'<g transform="translate({x},{y})">'
            f'<rect x="8" y="14" width="{w}" height="{h}" rx="46" fill="#000000" opacity="0.35"/>'
            f'<rect x="0" y="0" width="{w}" height="{h}" rx="46" fill="{INK}"/>'
            f'<rect x="14" y="14" width="{w-28}" height="{h-28}" rx="34" fill="{screen}"/>'
            f'<rect x="{w/2-50}" y="26" width="100" height="22" rx="11" fill="{INK}"/>'
            f'{inner}</g>')

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'

def check(x, y, s=1.0, color='#FFFFFF', sw=7):
    return f'<path d="M{x-14*s:.1f},{y:.1f} l{10*s:.1f},{11*s:.1f} l{20*s:.1f},{-22*s:.1f}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'

# ---------- HUD pieces ----------
def tag(text, lt):
    size = 32
    wpx = tw(text, 'OrbXB', size) + 70
    o = ease(lt / 0.4)
    y = 238 - 14 * (1 - o)
    return (f'<g opacity="{o:.2f}"><rect x="{540-wpx/2:.1f}" y="{y:.1f}" width="{wpx:.1f}" height="62" rx="31" fill="{NAVY}" opacity="0.75" stroke="{AMBER}" stroke-width="3"/>'
            f'<circle cx="{540-wpx/2+28:.1f}" cy="{y+31:.1f}" r="7" fill="{RED if int(lt*2.5)%2==0 else "#7A2A2E"}"/>'
            + T(540 + 12, f'{y+43:.1f}', esc(text), 'OrbXB', size, CREAM) + '</g>')

TNOW = [9.0]
def caption(lines, lt):
    """lines: list of lists of (text, highlight?)"""
    size = 50; lh = 66
    for ln in lines:
        wl = sum(tw(s, 'MontXB', size) for s, _ in ln)
        assert wl <= 880, (ln, wl)
    bh = 70 + lh * len(lines)
    o = ease((lt - 0.15) / 0.45) * max(0.0, min(1.0, (TNOW[0] - 0.7) / 0.3))
    y0 = 1288 + 30 * (1 - o)
    bx, bw = 70, 940
    c = 26
    brackets = (f'<path d="M{bx-8},{y0+c} V{y0-8} H{bx+c}" stroke="{CYAN}" stroke-width="7" fill="none"/>'
                f'<path d="M{bx+bw-c},{y0-8} H{bx+bw+8} V{y0+c}" stroke="{CYAN}" stroke-width="7" fill="none"/>'
                f'<path d="M{bx-8},{y0+bh-c} V{y0+bh+8} H{bx+c}" stroke="{CYAN}" stroke-width="7" fill="none"/>'
                f'<path d="M{bx+bw-c},{y0+bh+8} H{bx+bw+8} V{y0+bh-c}" stroke="{CYAN}" stroke-width="7" fill="none"/>')
    txt = []
    for i, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{AMBER if hl else "#FFFFFF"}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 78 + i*lh:.1f}" font-family="MontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    return (f'<g opacity="{o:.2f}"><rect x="{bx}" y="{y0:.1f}" width="{bw}" height="{bh}" rx="18" fill="#070B24" opacity="0.88"/>'
            f'<rect x="{bx}" y="{y0:.1f}" width="{bw}" height="{bh}" rx="18" fill="none" stroke="{CYAN}" stroke-width="3" opacity="0.7"/>'
            + brackets + ''.join(txt) + '</g>')

def pop(lt, at, dur=0.35):
    k = ease((lt - at) / dur)
    return k

def cap(s):
    """Parse 'plain *highlight* plain' into spans."""
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

def label(x, y, text, color=CREAM, size=30, font='MontBold'):
    return T(x, y, esc(text), font, size, color)

# ---------- scenes ----------
def scene1(lt, t):
    lt = lt + 1.0
    bob = 14 * math.sin(t * 1.6)
    g = [tag('MISSION LOG  9:14 PM', lt)]
    k = ease(lt / 0.5)
    g.append(f'<g opacity="{k:.2f}">'
             + T(540, 470, 'IS ANYONE', 'OrbBlack', 100, CREAM, extra='letter-spacing="2"')
             + T(540, 588, 'OUT THERE?', 'OrbBlack', 100, AMBER, extra='letter-spacing="2"') + '</g>')
    g.append(f'<g transform="translate(0,{(1-k)*40:.1f})">' + astronaut(540, 950 + bob, 1.45, 6 * math.sin(t * 0.9), 'worried', t) + '</g>')
    # floating question marks
    for i, (qx, qy) in enumerate(((330, 760), (760, 720), (800, 980))):
        o = 0.5 + 0.5 * math.sin(t * 2 + i * 2)
        g.append(T(qx, f'{qy - 10*math.sin(t*1.8+i):.1f}', '?', 'OrbBlack', 64, CYAN, extra=f'opacity="{o:.2f}"'))
    g.append(caption([cap('A customer just filled out'), cap('your *contact form*.')], lt))
    return ''.join(g)

def scene2(lt, t):
    g = [tag('TRANSMISSION SENT', lt)]
    px, py, pw, ph = 150, 400, 430, 800
    pressed = lt > 0.45
    inner = (T(pw/2, 120, 'Request a quote', 'MontXB', 36, NAVY)
             + T(44, 196, 'Name', 'MontBold', 30, '#5F5C58', 'start')
             + f'<rect x="40" y="212" width="{pw-80}" height="70" rx="12" fill="#F4F3F1" stroke="#D5D2CC" stroke-width="2"/>'
             + T(62, 258, 'Maya', 'MontBold', 32, NAVY, 'start')
             + T(44, 338, 'Message', 'MontBold', 30, '#5F5C58', 'start')
             + f'<rect x="40" y="354" width="{pw-80}" height="150" rx="12" fill="#F4F3F1" stroke="#D5D2CC" stroke-width="2"/>'
             + T(62, 410, 'Can you come out', 'MontBold', 30, NAVY, 'start')
             + T(62, 456, 'this week?', 'MontBold', 30, NAVY, 'start')
             + f'<rect x="40" y="{536 + (4 if pressed and lt < 0.7 else 0)}" width="{pw-80}" height="84" rx="42" fill="{GREEN if not pressed else "#146B4A"}"/>'
             + T(pw/2, 592 + (4 if pressed and lt < 0.7 else 0), 'SEND', 'MontXB', 36, '#FFFFFF')
             + (f'<g opacity="{pop(lt,0.6):.2f}"><circle cx="{pw/2-70}" cy="676" r="22" fill="{GREEN}"/>{check(pw/2-70,678,0.8,"#FFFFFF",6)}'
                + T(pw/2+18, 688, 'Sent', 'MontXB', 32, GREEN) + '</g>')
             + T(pw/2, 748, 'example form', 'MontSemi', 30, '#6E6A64'))
    g.append(phone(px, py, pw, ph, inner))
    # tap ripple
    if 0.3 < lt < 1.0:
        k = (lt - 0.3) / 0.7
        g.append(f'<circle cx="{px+pw/2}" cy="{py+578}" r="{20+80*k:.1f}" fill="none" stroke="{AMBER}" stroke-width="6" opacity="{1-k:.2f}"/>')
    # envelope launches along a curve to the upper right
    k = ease((lt - 0.7) / 1.7)
    if lt > 0.7:
        sx, sy = px + pw/2, py + 560
        ex, ey = 930, 330
        cx_, cy_ = 820, 900
        def bez(u):
            return ((1-u)**2*sx + 2*(1-u)*u*cx_ + u*u*ex, (1-u)**2*sy + 2*(1-u)*u*cy_ + u*u*ey)
        dots = ''.join(f'<circle cx="{bez(u)[0]:.1f}" cy="{bez(u)[1]:.1f}" r="5" fill="{AMBER}" opacity="{0.25+0.6*u/k if k>0 else 0:.2f}"/>' for u in [i/22*k for i in range(1, 22)])
        ex_, ey_ = bez(k)
        sc = 1 - 0.45 * k
        g.append(dots + envelope(ex_, ey_, 170 * sc, 112 * sc, -18 + 30 * k)
                 + f'<g transform="translate({ex_:.1f},{ey_:.1f}) rotate(150)" opacity="{0.9:.2f}"><path d="M{60*sc:.1f},-10 L{(110+20*math.sin(t*28))*sc:.1f},0 L{60*sc:.1f},10Z" fill="{ORANGE}"/></g>')
    # small mission control readout on the right
    rk = pop(lt, 0.9, 0.5)
    g.append(f'<g opacity="{rk:.2f}"><rect x="650" y="930" width="320" height="200" rx="18" fill="{NAVY}" opacity="0.8" stroke="{CYAN}" stroke-width="3"/>'
             + T(810, 990, 'STATUS', 'OrbXB', 30, CYAN)
             + T(810, 1050, 'IN ORBIT', 'OrbBlack', 40, AMBER)
             + T(810, 1100, 'reply: none', 'MontBold', 30, CREAM) + '</g>')
    g.append(caption([cap('She hits *send*. Her message'), cap('launches into space.')], lt))
    return ''.join(g)

def scene3(lt, t):
    g = [tag('AWAITING REPLY', lt)]
    cx, cy, r = 540, 690, 250
    ang = (t * 140) % 360
    rings = ''.join(f'<circle cx="{cx}" cy="{cy}" r="{r*f:.1f}" fill="none" stroke="{CYAN}" stroke-width="3" opacity="0.35"/>' for f in (0.33, 0.66, 1.0))
    sweep = ''.join(
        f'<path d="M{cx},{cy} L{cx + r*math.cos(math.radians(ang - i*6)):.1f},{cy + r*math.sin(math.radians(ang - i*6)):.1f} '
        f'A{r},{r} 0 0 0 {cx + r*math.cos(math.radians(ang - i*6 - 6)):.1f},{cy + r*math.sin(math.radians(ang - i*6 - 6)):.1f}Z" fill="{CYAN}" opacity="{0.42 - i*0.05:.2f}"/>'
        for i in range(8))
    blink = int(lt * 2.2) % 2 == 0
    k = ease(lt / 0.5)
    g.append(f'<g opacity="{k:.2f}"><circle cx="{cx}" cy="{cy}" r="{r+26}" fill="#0F1B3A" stroke="#3A4A78" stroke-width="10"/>'
             f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#061024"/>{rings}'
             f'<line x1="{cx-r}" y1="{cy}" x2="{cx+r}" y2="{cy}" stroke="{CYAN}" stroke-width="2" opacity="0.3"/>'
             f'<line x1="{cx}" y1="{cy-r}" x2="{cx}" y2="{cy+r}" stroke="{CYAN}" stroke-width="2" opacity="0.3"/>{sweep}'
             f'<rect x="{cx-170}" y="{cy+60}" width="340" height="76" rx="12" fill="#061024" opacity="0.85"/>'
             + T(cx, cy + 114, 'NO SIGNAL', 'OrbBlack', 44, AMBER if blink else '#8A6A22') + '</g>')
    # clock counting from 9:14 PM to 8:03 AM
    m0 = 21 * 60 + 14; m1 = (24 + 8) * 60 + 3
    m = int(lerp(m0, m1, ease(max(0, lt - 0.3) / 2.5))) % (24 * 60)
    hh, mm = divmod(m, 60)
    ap = 'AM' if hh < 12 else 'PM'
    h12 = hh % 12 or 12
    ck = pop(lt, 0.2, 0.4)
    g.append(f'<g opacity="{ck:.2f}"><rect x="230" y="1010" width="620" height="140" rx="22" fill="{NAVY}" opacity="0.85" stroke="{CYAN}" stroke-width="3"/>'
             + T(330, 1095, 'TIME', 'OrbXB', 30, CYAN)
             + T(620, 1108, f'{h12}:{mm:02d} {ap}', 'OrbBlack', 68, CREAM) + '</g>')
    # moon/sun swap hint at top-left
    g.append(caption([cap('*No reply.* Not that night.'), cap('Not the next morning.')], lt))
    return ''.join(g)

def scene4(lt, t):
    g = [tag('SIGNAL LOST', lt)]
    k = ease(lt / 0.6)
    # dotted orbit ring
    g.append(f'<ellipse cx="540" cy="760" rx="420" ry="150" fill="none" stroke="{CREAM}" stroke-width="4" stroke-dasharray="4 22" stroke-linecap="round" opacity="0.4" transform="rotate(-10 540 760)"/>')
    # old inbox asteroid
    ax, ay = 230, 520 + 10 * math.sin(t * 1.3)
    g.append(f'<g transform="translate({ax},{ay:.1f}) rotate({(t*12)%360:.1f})"><path d="M-80,-20 Q-70,-75 -10,-78 Q60,-82 82,-30 Q96,30 40,70 Q-20,92 -66,52 Q-96,20 -80,-20Z" fill="#6E6690"/>'
             '<circle cx="-30" cy="-20" r="16" fill="#58507A"/><circle cx="30" cy="30" r="12" fill="#58507A"/><circle cx="36" cy="-38" r="8" fill="#58507A"/></g>')
    g.append(f'<rect x="{ax-120}" y="{ay+100:.1f}" width="240" height="56" rx="28" fill="{NAVY}" opacity="0.85" stroke="{CREAM}" stroke-width="2"/>'
             + T(ax, f'{ay+139:.1f}', 'old inbox', 'MontXB', 30, CREAM))
    # tumbling envelope with UNREAD stamp
    ex = 600 + 30 * math.sin(t * 0.8); ey = 820 + 24 * math.sin(t * 1.1)
    rot = -12 + 14 * math.sin(t * 0.9)
    sc = lerp(0.85, 1.0, k)
    sw_ = tw('UNREAD', 'OrbBlack', 40) + 44
    g.append(f'<g transform="translate({ex:.1f},{ey:.1f}) scale({sc:.2f})">' + envelope(0, 0, 380, 250, rot, CREAM, INK, 7)
             + f'<g transform="rotate({rot:.1f}) translate(0,58) rotate(-8)"><rect x="{-sw_/2:.1f}" y="-32" width="{sw_:.1f}" height="64" rx="8" fill="{CREAM}" stroke="{RED}" stroke-width="7"/>'
             + T(0, 15, 'UNREAD', 'OrbBlack', 40, RED) + '</g></g>')
    # a few stray envelopes drifting by
    for i, (sx, sy, sp) in enumerate(((880, 520, 0.6), (840, 1080, 0.45), (180, 1010, 0.5))):
        dx = 20 * math.sin(t * sp + i)
        g.append(envelope(sx + dx, sy + 8 * math.cos(t + i), 90, 60, 20 * math.sin(t * sp + i * 2), '#B9B3D6', '#4A4470', 4))
    g.append(caption([cap('It landed in an inbox'), cap('*nobody* was checking.')], lt))
    return ''.join(g)

def scene5(lt, t):
    g = [tag('MISSION ABORTED', lt)]
    k = pop(lt, 0.0, 0.3)
    shake = 6 * math.sin(lt * 50) * max(0, 1 - lt / 0.6)
    g.append(f'<g opacity="{k:.2f}" transform="translate({shake:.1f},0)">'
             + T(540, 520, 'ABORT.', 'OrbBlack', 150, RED, extra=f'stroke="{NAVY}" stroke-width="6" paint-order="stroke"') + '</g>')
    # other planet with a friendly answer
    pcx, pcy = 820, 930
    g.append(f'<circle cx="{pcx}" cy="{pcy}" r="175" fill="#7FE0B5" opacity="0.10"/>'
             f'<circle cx="{pcx}" cy="{pcy}" r="140" fill="#2E9E6E"/><path d="M{pcx-130},{pcy+30} Q{pcx},{pcy-10} {pcx+136},{pcy+20}" stroke="#57C795" stroke-width="16" fill="none" opacity="0.6"/>'
             f'<circle cx="{pcx-50}" cy="{pcy+60}" r="18" fill="#26855C"/><circle cx="{pcx+60}" cy="{pcy-60}" r="12" fill="#26855C"/>'
             # little shop on top
             f'<rect x="{pcx-46}" y="{pcy-200}" width="92" height="72" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>'
             f'<path d="M{pcx-60},{pcy-198} L{pcx},{pcy-250} L{pcx+60},{pcy-198}Z" fill="{RED}" stroke="{INK}" stroke-width="4"/>'
             f'<rect x="{pcx-14}" y="{pcy-168}" width="28" height="40" fill="{BLUE}"/>')
    bk = pop(lt, 1.1, 0.4)
    g.append(f'<g opacity="{bk:.2f}" transform="translate({pcx-20},{pcy-330}) scale({0.8+0.2*bk:.2f})">'
             '<rect x="-200" y="-56" width="400" height="104" rx="26" fill="#FFFFFF"/><path d="M10,46 L40,46 L22,78Z" fill="#FFFFFF"/>'
             + T(0, -12, 'Hi Maya! We can.', 'MontXB', 32, NAVY) + T(0, 30, "How's Thursday?", 'MontBold', 30, GREEN) + '</g>')
    # astronaut jets toward the other planet
    u = ease(lt / 2.6)
    ax = lerp(230, 560, u); ay = lerp(1010, 880, u) + 8 * math.sin(t * 3)
    g.append(''.join(f'<line x1="{ax-150-i*40:.1f}" y1="{ay-30+i*30:.1f}" x2="{ax-90-i*40:.1f}" y2="{ay-30+i*30:.1f}" stroke="{CREAM}" stroke-width="6" stroke-linecap="round" opacity="0.5"/>' for i in range(3)))
    g.append(astronaut(ax, ay, 0.95, 14, 'happy', t, flame=True))
    g.append(caption([cap('So she went with the company'), cap('that *answered first*.')], lt))
    return ''.join(g)

def scene6(lt, t):
    g = [tag('MISSION CONTROL', lt)]
    pw, ph = 400, 760
    # left: her phone with instant reply
    ik = pop(lt, 0.5, 0.4)
    inner_l = (T(pw/2, 108, 'Messages', 'MontXB', 34, NAVY)
               + f'<line x1="30" y1="134" x2="{pw-30}" y2="134" stroke="#E2DFD9" stroke-width="2"/>'
               + f'<rect x="{pw-246}" y="160" width="216" height="64" rx="26" fill="#E6F0FC"/>'
               + T(pw-138, 203, 'Request sent', 'MontBold', 30, NAVY)
               + f'<g opacity="{ik:.2f}" transform="translate(0,{(1-ik)*20:.1f})">'
               + f'<rect x="30" y="250" width="320" height="250" rx="28" fill="{GREEN}"/>'
               + T(56, 304, 'Thanks, Maya!', 'MontXB', 30, '#FFFFFF', 'start')
               + T(56, 352, 'Got your request.', 'MontBold', 30, '#FFFFFF', 'start')
               + T(56, 400, "We'll call you", 'MontBold', 30, '#FFFFFF', 'start')
               + T(56, 448, 'by 10 AM.', 'MontBold', 30, '#FFFFFF', 'start')
               + T(36, 548, 'Auto-reply, just now', 'MontSemi', 30, '#5F5C58', 'start') + '</g>'
               + T(pw/2, 700, 'example', 'MontSemi', 30, '#6E6A64'))
    g.append(phone(90, 430, pw, ph, inner_l))
    # right: your phone lock screen with a text alert sliding in
    nk = pop(lt, 1.0, 0.45)
    pulse = 0.5 + 0.5 * math.sin(t * 6)
    inner_r = (f'<rect x="14" y="14" width="{pw-28}" height="{ph-28}" rx="34" fill="url(#lock)"/>'
               + T(pw/2, 190, '9:15', 'MontBlack', 96, '#FFFFFF')
               + T(pw/2, 238, 'Tuesday', 'MontSemi', 30, '#D7E4F7')
               + f'<g opacity="{nk:.2f}" transform="translate(0,{(1-nk)*-60:.1f})">'
               + f'<rect x="30" y="290" width="{pw-60}" height="200" rx="24" fill="#FFFFFF" opacity="0.95"/>'
               + f'<circle cx="74" cy="336" r="22" fill="{GREEN}" opacity="{0.7+0.3*pulse:.2f}"/>{check(74, 338, 0.7, "#FFFFFF", 5)}'
               + T(108, 348, 'New lead', 'MontXB', 32, NAVY, 'start')
               + T(52, 410, 'Maya wants a', 'MontBold', 30, '#3A3A44', 'start')
               + T(52, 452, 'quote this week', 'MontBold', 30, '#3A3A44', 'start') + '</g>'
               + T(pw/2, 700, 'example', 'MontSemi', 30, '#D7E4F7'))
    g.append(phone(590, 430, pw, ph, inner_r, screen='#1D4E89'))
    g.append(label(290, 410, 'HER PHONE', CYAN, 30, 'OrbXB') + label(790, 410, 'YOUR PHONE', CYAN, 30, 'OrbXB'))
    # signal arcs between phones
    for i in range(3):
        o = (0.5 + 0.5 * math.sin(t * 5 - i * 1.2)) * pop(lt, 0.5)
        r = 16 + i * 18
        g.append(f'<path d="M{514},{760-r} A{r},{r} 0 0 1 {514},{760+r}" stroke="{AMBER}" stroke-width="7" fill="none" stroke-linecap="round" opacity="{o:.2f}"/>')
    g.append(caption([cap('Fix: an *instant reply* for her,'), cap('a *text alert* for you.')], lt))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = [f'<rect x="0" y="0" width="{W}" height="{H}" fill="{BLUE}"/>', stars(t, '#FFFFFF').replace('opacity="', 'opacity="0.6" data-o="'),
         shooting(t, 2.2, 0.4, 80)]
    k = ease(lt / 0.5)
    lw, lh = 760, 760 * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{400 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 820, 'Want every message', 'MontBlack', 74, '#FFFFFF') + T(540, 910, 'to land?', 'MontBlack', 74, '#FFFFFF') + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,1035) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-300" y="-66" width="600" height="132" rx="66" fill="{NAVY}" opacity="0.25" transform="translate(6,10)"/>'
             f'<rect x="-300" y="-66" width="600" height="132" rx="66" fill="{AMBER}"/>'
             + T(0, 18, 'Send me a DM', 'MontXB', 52, NAVY) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1180, 'thirdhandai.com', 'MontBold', 36, '#FFFFFF') + '</g>')
    g.append(astronaut(540, 1390 + 10 * math.sin(t * 1.8), 0.8, 4 * math.sin(t * 2), 'happy', t, wave=True))
    g.append(ground(t, '#1F5FC0', '#174EA0', '#134388', '#3B7BD6'))
    g.append(rover(t, GREEN))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

DEFS = (f'<defs><linearGradient id="trail" x1="1" y1="0" x2="0" y2="0"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'
        '<radialGradient id="pglow"><stop offset="0.5" stop-color="#FF9F5A" stop-opacity="0.35"/><stop offset="1" stop-color="#FF9F5A" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="pbody" cx="0.35" cy="0.35"><stop offset="0" stop-color="#FFC58A"/><stop offset="1" stop-color="#E0663F"/></radialGradient>'
        '<linearGradient id="lock" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A73D9"/><stop offset="1" stop-color="#1A845C"/></linearGradient>'
        '</defs>')

def world(t, i):
    top, mid, bot = BG[i]
    return (f'<defs><linearGradient id="bg{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{top}"/><stop offset="0.55" stop-color="{mid}"/><stop offset="1" stop-color="{bot}"/></linearGradient></defs>'
            f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#bg{i})"/>')

def frame_svg(t):
    TNOW[0] = t
    # which scene is current
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
    def layer(j, alpha):
        if j == 6:
            return f'<g opacity="{alpha:.3f}">{scene7(t - SCENES[6][0], t)}</g>'
        return (f'<g opacity="{alpha:.3f}">{world(t, j)}</g>')
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    # backgrounds (crossfaded)
    if i < 6:
        if prev is not None: parts.append(layer(prev, 1))
        parts.append(layer(i, a))
        parts.append(stars(t)); parts.append(shooting(t)); parts.append(planet(t)); parts.append(satellite(t))
        parts.append(ground(t)); parts.append(rover(t))
        if prev is not None: parts.append(f'<g opacity="{1-a:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}</g>')
        parts.append(f'<g opacity="{a:.3f}">{SCENE_FN[i](t - s, t)}</g>')
    else:
        # last space scene underneath, CTA fades in on top
        p = 5
        parts.append(layer(p, 1)); parts.append(stars(t)); parts.append(planet(t)); parts.append(satellite(t)); parts.append(ground(t)); parts.append(rover(t))
        parts.append(f'<g opacity="{1-a:.3f}">{scene6(t - SCENES[5][0], t)}</g>')
        parts.append(f'<g opacity="{a:.3f}">{scene7(t - s, t)}</g>')
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    svg = frame_svg(t)
    out = os.path.join(HERE, 'frames', f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=svg.encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return n

if __name__ == '__main__':
    os.makedirs(os.path.join(HERE, 'frames'), exist_ok=True)
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        for tt in [float(x) for x in sys.argv[2:]]:
            svg = frame_svg(tt)
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(HERE, f'still_{tt:05.2f}.png')], input=svg.encode(), check=True)
        sys.exit()
    N = int(round(DUR * FPS))
    with Pool(4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
