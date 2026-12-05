#!/usr/bin/env python3
"""Third Hand AI reel: "The recipe for a website that gets calls" (cooking show).
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts: made by fonts.py."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()

CREAM = '#FFF6E6'; BUTTER = '#FFD166'; TOMATO = '#E4572E'; TOMD = '#B83A1C'; COCOA = '#3B2416'
TEAL = '#2F8F83'; TEALD = '#246F66'; BRASS = '#E8B04A'; WOOD = '#D49A5C'; WOODD = '#A8683A'
BLUE = '#2A73D9'; GREEN = '#1A845C'; SKIN = '#B8743F'; SKIN2 = '#7A4A2E'; WHITE = '#FFFFFF'
STEEL = '#C9CED8'

SCENES = [(0.0, 3.2), (3.2, 6.6), (6.6, 10.0), (10.0, 13.4), (13.4, 16.8), (16.8, 20.2), (20.2, 23.6)]
DUR = SCENES[-1][1]
FADE = 0.35

WALLS = [('#FFF0C9', '#FFE1A3'),   # butter
         ('#DDF1E6', '#BFE3D0'),   # mint
         ('#FFE3D3', '#FFC9AE'),   # peach
         ('#EEF4FD', '#D3E3FA'),   # light brand blue
         ('#F4CFC6', '#E3A99D'),   # flop: dusty red
         ('#EAF5EF', '#CDE8DA'),   # light brand green
         ('#1F9367', '#1A845C')]   # CTA brand green

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def easein(x): x = clamp(x); return x * x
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

# ---------------- icons (drawn in a 48x48 box centred on x,y) ----------------
PHONE_D = 'M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z'
PIN_D = 'M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5a2.5 2.5 0 010-5 2.5 2.5 0 010 5z'

def star_pts(cx, cy, R, r=None, rot=-90):
    r = r or R * 0.45
    pts = []
    for k in range(10):
        a = math.radians(rot + k * 36); rr = R if k % 2 == 0 else r
        pts.append(f'{cx + rr*math.cos(a):.1f},{cy + rr*math.sin(a):.1f}')
    return ' '.join(pts)

def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    if kind == 'phone':
        g += f'<path d="{PHONE_D}" transform="translate(-24,-24) scale(2)" fill="{c}"/>'
    elif kind == 'pin':
        g += f'<path d="{PIN_D}" transform="translate(-24,-24) scale(2)" fill="{c}"/>'
    elif kind == 'star':
        g += f'<polygon points="{star_pts(0, 2, 22)}" fill="{c}"/>'
    elif kind == 'clock':
        g += (f'<circle r="19" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M0,-11 V0 L8,6" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
    elif kind == 'photo':
        g += (f'<rect x="-20" y="-16" width="40" height="32" rx="5" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M-15,11 L-5,0 L3,7 L8,2 L15,11 Z" fill="{c}"/><circle cx="7" cy="-7" r="4" fill="{c}"/>')
    elif kind == 'menu':
        g += (f'<rect x="-17" y="-20" width="34" height="40" rx="5" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M-8,-8 H8 M-8,1 H8 M-8,10 H3" stroke="{c}" stroke-width="5" stroke-linecap="round"/>')
    return g + '</g>'

# ---------------- persistent set: walls, pot rack, counter ----------------
def wall(i):
    a, b = WALLS[i]
    tile = 'tilesD' if i == 6 else 'tiles'
    return (f'<defs><linearGradient id="w{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>'
            f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#w{i})"/><rect x="0" y="0" width="{W}" height="1640" fill="url(#{tile})"/>')

def swing(x, y, ang, inner):
    return f'<g transform="translate({x},{y}) rotate({ang:.2f})">{inner}</g>'

def rack(t):
    g = [f'<line x1="120" y1="-10" x2="150" y2="66" stroke="{COCOA}" stroke-width="5" stroke-dasharray="10 6"/>',
         f'<line x1="960" y1="-10" x2="930" y2="66" stroke="{COCOA}" stroke-width="5" stroke-dasharray="10 6"/>',
         f'<rect x="60" y="62" width="960" height="24" rx="12" fill="{WOOD}" stroke="{COCOA}" stroke-width="5"/>',
         f'<line x1="80" y1="70" x2="1000" y2="70" stroke="#E8B77F" stroke-width="4" stroke-linecap="round"/>']
    hookl = f'<path d="M0,0 v10 a8,8 0 1 0 8,8" fill="none" stroke="{COCOA}" stroke-width="5"/>'
    pan = (hookl + f'<rect x="-9" y="16" width="18" height="110" rx="9" fill="{COCOA}"/>'
           f'<circle cx="0" cy="190" r="72" fill="#2E2A2A" stroke="{COCOA}" stroke-width="6"/><circle cx="0" cy="190" r="52" fill="#4A4444"/>'
           f'<path d="M-30,160 A40,40 0 0 1 10,148" stroke="#8C8585" stroke-width="7" fill="none" stroke-linecap="round"/>')
    ladle = (hookl + f'<path d="M-7,23 A7,7 0 0 1 7,23 V130 H38 A38,34 0 0 1 -38,130 H-7 Z" fill="{STEEL}" stroke="{COCOA}" stroke-width="5" stroke-linejoin="round"/>')
    whisk = (hookl + f'<rect x="-10" y="16" width="20" height="80" rx="9" fill="{TOMATO}" stroke="{COCOA}" stroke-width="5"/>'
             + ''.join(f'<path d="M-6,96 C{-6-w},150 {-w*0.8:.1f},226 0,232 C{w*0.8:.1f},226 {6+w},150 6,96" fill="none" stroke="{COCOA}" stroke-width="4"/>' for w in (6, 18, 30)))
    pot = (hookl + f'<path d="M-30,18 Q0,-2 30,18" fill="none" stroke="{COCOA}" stroke-width="6"/>'
           f'<rect x="-80" y="30" width="160" height="110" rx="18" fill="{COPPER}" stroke="{COCOA}" stroke-width="6"/>'
           f'<rect x="-88" y="28" width="176" height="18" rx="9" fill="{COPPERL}" stroke="{COCOA}" stroke-width="5"/>'
           f'<rect x="-60" y="62" width="20" height="60" rx="10" fill="{COPPERL}" opacity="0.8"/>')
    g.append(swing(160, 80, 7 * math.sin(t * 1.7), pan))
    g.append(swing(345, 80, 9 * math.sin(t * 2.1 + 1.2), ladle))
    g.append(swing(735, 80, 9 * math.sin(t * 1.9 + 2.4), whisk))
    g.append(swing(915, 80, 6 * math.sin(t * 1.5 + 0.6), pot))
    on = int(t * 2.2) % 3 != 2
    glow = f'<rect x="422" y="104" width="236" height="86" rx="22" fill="{TOMATO}" opacity="0.35"/>' if on else ''
    g.append(glow + f'<rect x="430" y="112" width="220" height="70" rx="16" fill="{TOMATO if on else "#7A3A2C"}" stroke="{COCOA}" stroke-width="6"/>'
             + T(540, 162, 'ON AIR', 'MontBlack', 40, CREAM if on else '#C79A8A'))
    return ''.join(g)

COPPER = '#C8763A'; COPPERL = '#E89A5B'

def steam(x, y, t, n=3, spread=40, height=110, w=9, period=1.6, color=WHITE, op=0.75):
    out = []
    for k in range(n):
        ph = ((t / period) + k / n) % 1.0
        yy = y - ph * height; xx = x + (k - (n - 1) / 2) * spread
        o = op * math.sin(ph * math.pi)
        wig = 14 * math.sin(t * 3 + k)
        d = f'M{xx:.1f},{yy+40:.1f} q{wig:.1f},-14 0,-26 q{-wig:.1f},-14 0,-28'
        out.append(f'<g opacity="{o:.2f}"><path d="{d}" fill="none" stroke="{COCOA}" stroke-width="{w+6}" stroke-linecap="round" opacity="0.18"/>'
                   f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"/></g>')
    return ''.join(out)

def counter(t, ring=False):
    g = []
    # cabinets
    g.append(f'<rect x="0" y="1684" width="{W}" height="240" fill="{TEAL}"/>')
    for x0 in (24, 756):
        g.append(f'<rect x="{x0}" y="1712" width="300" height="190" rx="14" fill="#38A193" stroke="{TEALD}" stroke-width="6"/>'
                 f'<rect x="{x0+30}" y="1740" width="240" height="134" rx="10" fill="none" stroke="{TEALD}" stroke-width="5"/>'
                 f'<circle cx="{x0+150}" cy="1730" r="0" fill="none"/>')
    g.append(f'<circle cx="300" cy="1806" r="11" fill="{BRASS}" stroke="{COCOA}" stroke-width="4"/><circle cx="780" cy="1806" r="11" fill="{BRASS}" stroke="{COCOA}" stroke-width="4"/>')
    # oven
    fl = 0.55 + 0.25 * math.sin(t * 9) + 0.1 * math.sin(t * 23)
    g.append(f'<rect x="372" y="1700" width="336" height="220" rx="16" fill="#E9E2D6" stroke="{COCOA}" stroke-width="6"/>'
             f'<rect x="420" y="1748" width="240" height="120" rx="16" fill="#3A1F14" stroke="{COCOA}" stroke-width="5"/>'
             f'<rect x="432" y="1760" width="216" height="96" rx="12" fill="#FF9A3C" opacity="{fl:.2f}"/>'
             f'<path d="M450,1846 Q540,1800 630,1846" stroke="#FFD166" stroke-width="6" fill="none" opacity="{fl*0.9:.2f}"/>'
             f'<rect x="410" y="1716" width="260" height="16" rx="8" fill="{BRASS}" stroke="{COCOA}" stroke-width="4"/>')
    # gingham towel swaying off the oven handle
    sw = 5 * math.sin(t * 2.3); sk = 4 * math.sin(t * 2.3 + 0.8)
    g.append(f'<g transform="translate(590,1724) rotate({sw:.2f}) skewX({sk:.2f})">'
             f'<rect x="-48" y="0" width="96" height="150" rx="8" fill="{CREAM}" stroke="{COCOA}" stroke-width="5"/>'
             f'<rect x="-48" y="0" width="96" height="150" rx="8" fill="url(#ging)"/>'
             f'<rect x="-48" y="0" width="96" height="150" rx="8" fill="none" stroke="{COCOA}" stroke-width="5"/></g>')
    # counter top
    g.append(f'<rect x="0" y="1640" width="{W}" height="32" fill="{WOOD}"/><rect x="0" y="1640" width="{W}" height="6" fill="#E8B77F"/>'
             f'<rect x="0" y="1670" width="{W}" height="16" fill="{WOODD}"/>')
    # burner + flames + pot with rattling lid
    g.append(f'<rect x="100" y="1626" width="200" height="16" rx="6" fill="#2E2A2A"/>')
    for k in range(6):
        fx = 118 + k * 33; fh = 16 + 8 * math.sin(t * 17 + k * 1.7) + 4 * math.sin(t * 29 + k)
        g.append(f'<path d="M{fx-7},1628 Q{fx},{1628-fh*1.6:.1f} {fx+7},1628 Z" fill="#4DA3FF" opacity="0.9"/>'
                 f'<path d="M{fx-3},1628 Q{fx},{1628-fh*0.8:.1f} {fx+3},1628 Z" fill="#CFE6FF"/>')
    g.append(steam(200, 1450, t, 3, 50, 150, 13, 1.3))
    g.append(f'<rect x="80" y="1540" width="30" height="20" rx="8" fill="{TOMD}" stroke="{COCOA}" stroke-width="5"/>'
             f'<rect x="290" y="1540" width="30" height="20" rx="8" fill="{TOMD}" stroke="{COCOA}" stroke-width="5"/>'
             f'<rect x="104" y="1510" width="192" height="122" rx="18" fill="{TOMATO}" stroke="{COCOA}" stroke-width="6"/>'
             f'<rect x="104" y="1556" width="192" height="22" fill="{CREAM}" opacity="0.9"/>'
             f'<rect x="104" y="1510" width="192" height="122" rx="18" fill="none" stroke="{COCOA}" stroke-width="6"/>')
    dy = -abs(math.sin(t * 13)) * 14; rt = 6 * math.sin(t * 13)
    g.append(f'<g transform="translate(200,{1510+dy:.1f}) rotate({rt:.2f})">'
             f'<path d="M-104,0 Q-96,-44 0,-48 Q96,-44 104,0 Z" fill="{TOMATO}" stroke="{COCOA}" stroke-width="6"/>'
             f'<rect x="-22" y="-66" width="44" height="22" rx="10" fill="{COCOA}"/></g>')
    # cutting board with a chopping knife
    g.append(f'<rect x="372" y="1616" width="250" height="26" rx="10" fill="#E6B47C" stroke="{COCOA}" stroke-width="5"/>')
    ch = (t * 2.6) % 1.0; up = abs(math.sin(ch * math.pi)) * 40
    for k in range(5):
        cx = 470 - ((t * 40 + k * 26) % 130)
        g.append(f'<ellipse cx="{cx:.1f}" cy="1608" rx="11" ry="8" fill="#FF8A3D" stroke="{COCOA}" stroke-width="3"/>')
    g.append(f'<rect x="490" y="1590" width="110" height="22" rx="8" fill="#FF8A3D" stroke="{COCOA}" stroke-width="4"/>'
             f'<path d="M600,1592 l20,9 l-20,9 z" fill="#3FA34D" stroke="{COCOA}" stroke-width="3"/>')
    g.append(f'<g transform="translate(488,{1612-up:.1f}) rotate({-6*up/40:.2f})">'
             f'<path d="M-6,0 L-6,-64 Q20,-70 30,-40 L30,0 Z" fill="{STEEL}" stroke="{COCOA}" stroke-width="5"/>'
             f'<rect x="-8" y="-118" width="20" height="56" rx="8" fill="{COCOA}"/></g>')
    # tomato kitchen timer
    wob = (7 * math.sin(t * 34)) if ring else 2 * math.sin(t * 3)
    hop = (abs(math.sin(t * 17)) * 8) if ring else 0
    ang = (t * 90) % 360
    g.append(f'<g transform="translate(915,{1588-hop:.1f}) rotate({wob:.2f})">'
             f'<ellipse cx="0" cy="0" rx="62" ry="52" fill="{TOMATO}" stroke="{COCOA}" stroke-width="6"/>'
             f'<path d="M-24,-46 L0,-60 L24,-46 L10,-50 L0,-40 L-10,-50 Z" fill="#3FA34D" stroke="{COCOA}" stroke-width="4"/>'
             f'<circle cx="0" cy="4" r="30" fill="{CREAM}" stroke="{COCOA}" stroke-width="4"/>'
             + ''.join(f'<line x1="{24*math.cos(math.radians(a)):.1f}" y1="{4+24*math.sin(math.radians(a)):.1f}" x2="{30*math.cos(math.radians(a)):.1f}" y2="{4+30*math.sin(math.radians(a)):.1f}" stroke="{COCOA}" stroke-width="3"/>' for a in range(0, 360, 45))
             + f'<line x1="0" y1="4" x2="{18*math.cos(math.radians(ang)):.1f}" y2="{4+18*math.sin(math.radians(ang)):.1f}" stroke="{TOMATO}" stroke-width="5" stroke-linecap="round"/></g>')
    if ring:
        o = 0.5 + 0.5 * math.sin(t * 20)
        g.append(f'<g opacity="{o:.2f}" stroke="{COCOA}" stroke-width="6" stroke-linecap="round" fill="none">'
                 f'<path d="M840,1530 l-22,-16 M832,1560 l-28,-2 M990,1530 l22,-16 M998,1560 l28,-2"/></g>')
    # tomatoes rolling along the counter
    for k in range(2):
        rx = ((t * 150 + k * 620) % 1300) - 110
        ang = rx / 32 * 57.3
        g.append(f'<g transform="translate({rx:.1f},1614) rotate({ang:.0f})"><circle r="26" fill="{TOMATO}" stroke="{COCOA}" stroke-width="5"/>'
                 f'<path d="M-10,-20 L0,-28 L10,-20 L0,-14 Z" fill="#3FA34D" stroke="{COCOA}" stroke-width="3"/>'
                 f'<path d="M-14,4 A14,14 0 0 0 4,16" stroke="{WHITE}" stroke-width="5" fill="none" opacity="0.6" stroke-linecap="round"/></g>')
    # little herb pot at far right
    lw = 4 * math.sin(t * 2.6)
    g.append(f'<g transform="translate(1030,1640)"><g transform="rotate({lw:.2f})">'
             f'<path d="M0,-60 C-30,-90 -40,-120 -10,-140" stroke="#3FA34D" stroke-width="8" fill="none" stroke-linecap="round"/>'
             f'<path d="M0,-60 C20,-90 34,-110 22,-150" stroke="#3FA34D" stroke-width="8" fill="none" stroke-linecap="round"/>'
             f'<ellipse cx="-14" cy="-128" rx="18" ry="11" fill="#57C267" stroke="{COCOA}" stroke-width="3" transform="rotate(-30 -14 -128)"/>'
             f'<ellipse cx="26" cy="-138" rx="18" ry="11" fill="#57C267" stroke="{COCOA}" stroke-width="3" transform="rotate(40 26 -138)"/>'
             f'<ellipse cx="-30" cy="-96" rx="16" ry="10" fill="#57C267" stroke="{COCOA}" stroke-width="3" transform="rotate(20 -30 -96)"/></g>'
             f'<path d="M-36,-62 L36,-62 L28,0 L-28,0 Z" fill="{COPPER}" stroke="{COCOA}" stroke-width="5"/></g>')
    return ''.join(g)

# ---------------- characters ----------------
def arm(sx, sy, hx, hy, color=WHITE, sk=SKIN, w=34):
    mx, my = (sx + hx) / 2, (sy + hy) / 2
    dx, dy = hx - sx, hy - sy; L = math.hypot(dx, dy) or 1
    ex, ey = mx - dy / L * 18, my + dx / L * 18
    p = f'M{sx},{sy} Q{ex:.1f},{ey:.1f} {hx:.1f},{hy:.1f}'
    return (f'<path d="{p}" stroke="{COCOA}" stroke-width="{w+12}" fill="none" stroke-linecap="round"/>'
            f'<path d="{p}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round"/>'
            f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="19" fill="{sk}" stroke="{COCOA}" stroke-width="5"/>')

def spoon(hx, hy, ang):
    return (f'<g transform="translate({hx:.1f},{hy:.1f}) rotate({ang:.1f})">'
            f'<rect x="-7" y="-130" width="14" height="140" rx="7" fill="{WOOD}" stroke="{COCOA}" stroke-width="5"/>'
            f'<ellipse cx="0" cy="-150" rx="24" ry="34" fill="{WOOD}" stroke="{COCOA}" stroke-width="5"/></g>')

def whisk_tool(hx, hy, ang):
    return (f'<g transform="translate({hx:.1f},{hy:.1f}) rotate({ang:.1f})">'
            + ''.join(f'<path d="M-6,-40 C{-6-w},-90 {-w*0.8:.1f},-160 0,-170 C{w*0.8:.1f},-160 {6+w},-90 6,-40" fill="none" stroke="{COCOA}" stroke-width="5"/>' for w in (8, 22, 36))
            + f'<rect x="-10" y="-46" width="20" height="70" rx="9" fill="{TOMATO}" stroke="{COCOA}" stroke-width="5"/></g>')

def chef(x, y, s, t, lh=(-118, 175), rh=(130, -40), tool=None, tool_ang=0, mouth='smile', flip=False):
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({-s if flip else s:.3f},{s:.3f})">']
    bob = 3 * math.sin(t * 4)
    for lx in (-44, 44):
        g.append(f'<rect x="{lx-28}" y="270" width="56" height="{140+bob:.1f}" rx="14" fill="{WHITE}" stroke="{COCOA}" stroke-width="6"/>'
                 f'<rect x="{lx-28}" y="270" width="56" height="{140+bob:.1f}" rx="14" fill="url(#check)"/>'
                 f'<rect x="{lx-28}" y="270" width="56" height="{140+bob:.1f}" rx="14" fill="none" stroke="{COCOA}" stroke-width="6"/>'
                 f'<rect x="{lx-36 if lx < 0 else lx-24}" y="{398+bob:.1f}" width="60" height="34" rx="16" fill="#2E2A2A" stroke="{COCOA}" stroke-width="5"/>')
    g.append(f'<path d="M-82,-4 C-112,4 -112,50 -108,130 L-104,300 L104,300 L108,130 C112,50 112,4 82,-4 Z" fill="{WHITE}" stroke="{COCOA}" stroke-width="6"/>')
    g.append(f'<path d="M-44,40 L44,40 L44,80 L70,80 L80,300 L-80,300 L-70,80 L-44,80 Z" fill="{TOMATO}" stroke="{COCOA}" stroke-width="6"/>'
             f'<rect x="-34" y="170" width="68" height="54" rx="10" fill="{TOMD}" stroke="{COCOA}" stroke-width="4"/>'
             f'<circle cx="-66" cy="36" r="6" fill="{COCOA}"/><circle cx="66" cy="36" r="6" fill="{COCOA}"/>'
             f'<circle cx="-70" cy="70" r="6" fill="{COCOA}"/><circle cx="70" cy="70" r="6" fill="{COCOA}"/>')
    g.append(f'<rect x="-22" y="-26" width="44" height="34" fill="{SKIN}" stroke="{COCOA}" stroke-width="5"/>')
    g.append(f'<path d="M-36,-6 L36,-6 L0,34 Z" fill="{BUTTER}" stroke="{COCOA}" stroke-width="5" stroke-linejoin="round"/>')
    g.append(f'<circle cx="-62" cy="-72" r="14" fill="{SKIN}" stroke="{COCOA}" stroke-width="5"/><circle cx="62" cy="-72" r="14" fill="{SKIN}" stroke="{COCOA}" stroke-width="5"/>')
    g.append(f'<circle cx="0" cy="-74" r="62" fill="{SKIN}" stroke="{COCOA}" stroke-width="6"/>')
    blink = (t % 3.1) < 0.12
    if blink:
        g.append(f'<path d="M-30,-84 h16 M14,-84 h16" stroke="{COCOA}" stroke-width="6" stroke-linecap="round"/>')
    else:
        g.append(f'<ellipse cx="-22" cy="-84" rx="7" ry="10" fill="{COCOA}"/><ellipse cx="22" cy="-84" rx="7" ry="10" fill="{COCOA}"/>'
                 f'<circle cx="-20" cy="-88" r="2.5" fill="{WHITE}"/><circle cx="24" cy="-88" r="2.5" fill="{WHITE}"/>')
    g.append(f'<circle cx="-40" cy="-58" r="11" fill="#E8836A" opacity="0.6"/><circle cx="40" cy="-58" r="11" fill="#E8836A" opacity="0.6"/>')
    g.append(f'<path d="M-34,-52 Q-16,-66 0,-56 Q16,-66 34,-52 Q16,-58 0,-48 Q-16,-58 -34,-52 Z" fill="{COCOA}"/>')
    if mouth == 'open':
        g.append(f'<path d="M-18,-42 Q0,-14 18,-42 Z" fill="#7A2A1E" stroke="{COCOA}" stroke-width="4"/>')
    elif mouth == 'kiss':
        g.append(f'<ellipse cx="0" cy="-36" rx="7" ry="8" fill="#7A2A1E"/>')
    elif mouth == 'sad':
        g.append(f'<path d="M-16,-32 Q0,-46 16,-32" stroke="{COCOA}" stroke-width="5" fill="none" stroke-linecap="round"/>')
    else:
        g.append(f'<path d="M-18,-42 Q0,-28 18,-42" stroke="{COCOA}" stroke-width="5" fill="none" stroke-linecap="round"/>')
    # toque
    g.append(f'<circle cx="-46" cy="-178" r="42" fill="{WHITE}" stroke="{COCOA}" stroke-width="6"/>'
             f'<circle cx="46" cy="-178" r="42" fill="{WHITE}" stroke="{COCOA}" stroke-width="6"/>'
             f'<circle cx="0" cy="-200" r="52" fill="{WHITE}" stroke="{COCOA}" stroke-width="6"/>'
             f'<rect x="-60" y="-174" width="120" height="44" fill="{WHITE}"/>'
             f'<rect x="-62" y="-150" width="124" height="38" rx="8" fill="{WHITE}" stroke="{COCOA}" stroke-width="6"/>'
             f'<path d="M-24,-150 v-22 M0,-150 v-28 M24,-150 v-22" stroke="#D8D2C8" stroke-width="5" stroke-linecap="round"/>')
    g.append(arm(-88, 20, lh[0], lh[1]))
    g.append(arm(88, 20, rh[0], rh[1]))
    if tool == 'spoon': g.append(spoon(rh[0], rh[1], tool_ang))
    if tool == 'whisk': g.append(whisk_tool(rh[0], rh[1], tool_ang))
    g.append('</g>')
    return ''.join(g)

def limb(pts, color, w=34):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return (f'<path d="{d}" stroke="{COCOA}" stroke-width="{w+12}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')

def hand(x, y, sk):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="19" fill="{sk}" stroke="{COCOA}" stroke-width="5"/>'

def customer(x, y, s, t, mode='walk', speed=1.0):
    """Example customer. Origin at the base of the neck."""
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">']
    ph = t * 6 * speed
    if mode == 'walk':
        la, ra = 20 * math.sin(ph), -20 * math.sin(ph)
    else:
        la, ra = 3, -3
    for hx, a, c in ((-28, la, '#2B4C8C'), (28, ra, '#33599E')):
        g.append(f'<g transform="translate({hx},214) rotate({a:.1f})"><rect x="-24" y="0" width="48" height="176" rx="20" fill="{c}" stroke="{COCOA}" stroke-width="6"/>'
                 f'<path d="M-28,168 h52 a18,18 0 0 1 18,18 v6 h-74 z" fill="{WHITE}" stroke="{COCOA}" stroke-width="5"/>'
                 f'<rect x="-28" y="190" width="74" height="10" rx="4" fill="{COCOA}"/></g>')
    # striped tee under an open cardigan
    g.append(f'<path d="M-78,-4 C-104,10 -104,70 -96,140 L-90,232 L90,232 L96,140 C104,70 104,10 78,-4 Z" fill="{CREAM}" stroke="{COCOA}" stroke-width="6"/>')
    g.append(''.join(f'<rect x="-40" y="{22+k*34}" width="80" height="14" fill="{TOMATO}"/>' for k in range(6)))
    g.append(f'<path d="M-78,-4 C-104,10 -104,70 -96,140 L-90,232 L-34,232 L-30,10 Z" fill="#2F8F83" stroke="{COCOA}" stroke-width="6" stroke-linejoin="round"/>'
             f'<path d="M78,-4 C104,10 104,70 96,140 L90,232 L34,232 L30,10 Z" fill="#2F8F83" stroke="{COCOA}" stroke-width="6" stroke-linejoin="round"/>'
             f'<path d="M-90,214 h56 M34,214 h56" stroke="{TEALD}" stroke-width="10"/>'
             f'<circle cx="-42" cy="90" r="6" fill="{BRASS}"/><circle cx="-42" cy="150" r="6" fill="{BRASS}"/>')
    # crossbody bag
    g.append(f'<path d="M60,-2 L-70,170" stroke="{COCOA}" stroke-width="8"/>'
             f'<rect x="-104" y="160" width="72" height="56" rx="12" fill="{TOMATO}" stroke="{COCOA}" stroke-width="5"/>'
             f'<path d="M-104,180 h72" stroke="{COCOA}" stroke-width="4"/>')
    g.append(f'<rect x="-20" y="-26" width="40" height="30" fill="{SKIN2}" stroke="{COCOA}" stroke-width="5"/>')
    # hair: bun + back hair, then head, then side-swept fringe
    HAIR = '#2A1A14'
    g.append(f'<circle cx="6" cy="-148" r="30" fill="{HAIR}" stroke="{COCOA}" stroke-width="5"/>'
             f'<path d="M-66,-66 C-74,-150 74,-150 66,-66 C66,-50 56,-40 46,-36 L-46,-36 C-56,-40 -66,-50 -66,-66 Z" fill="{HAIR}" stroke="{COCOA}" stroke-width="5"/>')
    g.append(f'<circle cx="0" cy="-74" r="56" fill="{SKIN2}" stroke="{COCOA}" stroke-width="6"/>')
    g.append(f'<path d="M-61,-66 C-76,-164 76,-164 61,-66 C50,-94 30,-106 6,-104 C-14,-96 -42,-92 -61,-66 Z" fill="{HAIR}" stroke="{COCOA}" stroke-width="5" stroke-linejoin="round"/>'
             f'<path d="M-12,-118 C8,-128 30,-124 42,-114" stroke="#5A3A2A" stroke-width="5" fill="none" stroke-linecap="round"/>'
             f'<circle cx="-52" cy="-56" r="7" fill="{BRASS}" stroke="{COCOA}" stroke-width="3"/>')
    sad = mode == 'walk'
    g.append(f'<ellipse cx="-20" cy="-72" rx="6" ry="9" fill="{COCOA}"/><ellipse cx="20" cy="-72" rx="6" ry="9" fill="{COCOA}"/>')
    if sad:
        g.append(f'<path d="M-30,-94 l18,6 M30,-94 l-18,6" stroke="{COCOA}" stroke-width="5" stroke-linecap="round"/>'
                 f'<path d="M-12,-40 h24" stroke="{COCOA}" stroke-width="5" stroke-linecap="round"/>')
    else:
        g.append(f'<path d="M-18,-46 Q0,-26 18,-46 Z" fill="#7A2A1E" stroke="{COCOA}" stroke-width="4"/>'
                 f'<circle cx="-36" cy="-54" r="10" fill="#E8836A" opacity="0.6"/><circle cx="36" cy="-54" r="10" fill="#E8836A" opacity="0.6"/>')
    if mode == 'walk':
        sw = math.sin(ph)
        # bag arm hangs relaxed, hand resting on the bag strap
        g.append(limb(((-84, 24), (-104 + 4 * sw, 120), (-80 + 6 * sw, 168)), '#2F8F83'))
        g.append(hand(-80 + 6 * sw, 168, SKIN2))
        # phone arm: elbow out, phone at her ear
        g.append(limb(((84, 24), (142, 50), (74, -44)), '#2F8F83'))
        g.append(f'<g transform="translate(64,-86) rotate(15)"><rect x="-22" y="-46" width="44" height="90" rx="11" fill="#D5DAE8" stroke="{COCOA}" stroke-width="5"/>'
                 f'<rect x="-15" y="-39" width="22" height="26" rx="7" fill="#2B2B36"/><circle cx="-7" cy="-32" r="4" fill="#8FD8FF"/><circle cx="-1" cy="-21" r="4" fill="#8FD8FF"/>'
                 f'<circle cx="0" cy="8" r="5.5" fill="#8A90A0"/></g>')
        g.append(hand(74, -44, SKIN2))
    else:
        g.append(limb(((-84, 24), (-104, 118), (-80, 166)), '#2F8F83'))
        g.append(hand(-80, 166, SKIN2))
        # phone held in front of her, elbow tucked at her side
        g.append(limb(((84, 24), (104, 128), (58, 128)), '#2F8F83'))
        g.append(f'<g transform="rotate(-8 50 84)"><rect x="22" y="34" width="56" height="96" rx="12" fill="{COCOA}"/><rect x="28" y="42" width="44" height="76" rx="6" fill="#7CC4FF"/></g>')
        g.append(hand(58, 128, SKIN2))
    g.append('</g>')
    return ''.join(g)

# ---------------- HUD: tag and caption ----------------
def tag(text, lt, t):
    size = 46
    wpx = tw(text, 'CavBold', size) + 84
    o = ease(lt / 0.4)
    sw = 2.2 * math.sin(t * 2.4)
    hw = wpx / 2
    return (f'<g opacity="{o:.2f}" transform="translate(540,182) rotate({sw:.2f})">'
            f'<line x1="-60" y1="0" x2="{-hw+40:.1f}" y2="88" stroke="{COCOA}" stroke-width="4"/><line x1="60" y1="0" x2="{hw-40:.1f}" y2="88" stroke="{COCOA}" stroke-width="4"/>'
            f'<rect x="{-hw:.1f}" y="80" width="{wpx:.1f}" height="86" rx="10" fill="{WOOD}" stroke="{COCOA}" stroke-width="5"/>'
            f'<rect x="{-hw+10:.1f}" y="90" width="{wpx-20:.1f}" height="66" rx="6" fill="#2E3B33"/>'
            + T(0, 138, esc(text), 'CavBold', size, CREAM) + '</g>')

def caption(lines, lt):
    size = 48; lh = 64
    for ln in lines:
        wl = sum(tw(s, 'MontXB', size) for s, _ in ln)
        assert wl <= 872, (ln, wl)
    bh = 62 + lh * len(lines)
    o = ease((lt - 0.15) / 0.45)
    bx, bw = 70, 940
    y0 = 1250 + (190 - bh) / 2 + 30 * (1 - o)
    txt = []
    for i, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{TOMATO if hl else COCOA}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 72 + i*lh:.1f}" font-family="MontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    return (f'<g opacity="{o:.2f}"><rect x="{bx+8}" y="{y0+10:.1f}" width="{bw}" height="{bh}" rx="26" fill="{COCOA}" opacity="0.25"/>'
            f'<rect x="{bx}" y="{y0:.1f}" width="{bw}" height="{bh}" rx="26" fill="{CREAM}" stroke="{COCOA}" stroke-width="6"/>'
            f'<rect x="{bx+14}" y="{y0+14:.1f}" width="{bw-28}" height="{bh-28}" rx="16" fill="none" stroke="{TOMATO}" stroke-width="4" stroke-dasharray="16 10"/>'
            + ''.join(txt) + '</g>')

def sparkle(x, y, r, t, ph=0, c=BUTTER):
    k = 0.6 + 0.4 * math.sin(t * 5 + ph)
    rr = r * k
    return (f'<path d="M{x},{y-rr:.1f} Q{x},{y} {x+rr:.1f},{y} Q{x},{y} {x},{y+rr:.1f} Q{x},{y} {x-rr:.1f},{y} Q{x},{y} {x},{y-rr:.1f} Z" fill="{c}" stroke="{COCOA}" stroke-width="3"/>')

# ---------------- props ----------------
def token(x, y, kind, label, color, rot=0, sc=1.0):
    w = tw(label, 'MontXB', 38) + 132
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({sc:.3f})">'
            f'<rect x="{-w/2+6:.1f}" y="-38" width="{w:.1f}" height="88" rx="44" fill="{COCOA}" opacity="0.25"/>'
            f'<rect x="{-w/2:.1f}" y="-46" width="{w:.1f}" height="88" rx="44" fill="{WHITE}" stroke="{COCOA}" stroke-width="6"/>'
            f'<circle cx="{-w/2+46:.1f}" cy="-2" r="32" fill="{color}" stroke="{COCOA}" stroke-width="4"/>'
            + icon(kind, -w/2 + 46, -2, 0.95)
            + T(f'{-w/2+92:.1f}', 12, esc(label), 'MontXB', 38, COCOA, 'start') + '</g>')

def cake(x, base, w=400, h=230, sink=0.0, stars=()):
    l, r = x - w / 2, x + w / 2
    top = base - h
    dip = 70 * sink
    g = [f'<path d="M{l},{base} L{l},{top+20} Q{x},{top-14+dip*1.6:.1f} {r},{top+20} L{r},{base} Z" fill="#F6C969" stroke="{COCOA}" stroke-width="6"/>',
         f'<rect x="{l+3}" y="{base-h*0.5-12:.1f}" width="{w-6}" height="22" fill="{TOMATO}"/>']
    fr = f'M{l-6},{top+28} Q{x},{top-22+dip*1.6:.1f} {r+6},{top+28}'
    drips = ''
    for k in range(7):
        dx = l + 30 + k * (w - 60) / 6
        dl = 26 + 22 * ((k * 37) % 5) / 4
        drips += f' L{dx-14:.1f},{top+22} Q{dx-14:.1f},{top+22+dl:.1f} {dx:.1f},{top+22+dl:.1f} Q{dx+14:.1f},{top+22+dl:.1f} {dx+14:.1f},{top+22}'
    g.append(f'<path d="{fr} L{r+6},{top+38} L{l-6},{top+38} Z" fill="{CREAM}" stroke="{COCOA}" stroke-width="6" stroke-linejoin="round"/>')
    g.append(f'<path d="M{l+16},{top+30}{drips} L{r-16},{top+30} Z" fill="{CREAM}"/>')
    g.append(f'<path d="M{l+12},{top+24} L{r-12},{top+24}" stroke="{CREAM}" stroke-width="16"/>')
    for sx, sy in stars:
        g.append(f'<polygon points="{star_pts(sx, sy, 15)}" fill="{BUTTER}" stroke="{COCOA}" stroke-width="3"/>')
    return ''.join(g)

def stand(x, base, w=520):
    return (f'<path d="M{x-40},{base+70} L{x-22},{base+18} L{x+22},{base+18} L{x+40},{base+70} Z" fill="{STEEL}" stroke="{COCOA}" stroke-width="6"/>'
            f'<ellipse cx="{x}" cy="{base+72}" rx="90" ry="16" fill="{STEEL}" stroke="{COCOA}" stroke-width="6"/>'
            f'<ellipse cx="{x}" cy="{base+4}" rx="{w/2}" ry="26" fill="{WHITE}" stroke="{COCOA}" stroke-width="6"/>')

def call_button(x, y, sc=1.0, label='Call now', w=300):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({sc:.3f})">'
            f'<rect x="{-w/2+6}" y="-36" width="{w}" height="90" rx="45" fill="{COCOA}" opacity="0.3"/>'
            f'<rect x="{-w/2}" y="-46" width="{w}" height="90" rx="45" fill="{GREEN}" stroke="{COCOA}" stroke-width="6"/>'
            f'<rect x="{-w/2+24}" y="-36" width="{w-48}" height="18" rx="9" fill="{WHITE}" opacity="0.25"/>'
            + icon('phone', -w/2 + 52, -1, 0.85) + T(f'{-w/2+92:.1f}', 13, label, 'MontXB', 40, WHITE, 'start') + '</g>')

# ---------------- scenes ----------------
def scene1(lt, t):
    g = [tag('Third Hand Kitchen', lt, t)]
    k1, k2, k3 = pop(lt, 0.05, 0.4), pop(lt, 0.2, 0.45), pop(lt, 0.38, 0.5)
    g.append(f'<g opacity="{k1:.2f}">' + T(540, 432 - 20 * (1 - k1), "Today's special:", 'CavBold', 74, TOMATO) + '</g>')
    g.append(f'<g opacity="{k2:.2f}">' + T(540, 545 - 20 * (1 - k2), 'Website not', 'FrauBlack', 94, COCOA) + '</g>')
    sc = back(k3)
    g.append(f'<g opacity="{k3:.2f}" transform="translate(540,672) scale({sc:.3f})">'
             f'<path d="M-300,22 Q0,52 300,16" stroke="{BUTTER}" stroke-width="26" fill="none" stroke-linecap="round"/>'
             + T(0, 0, 'getting calls?', 'FrauBlack', 116, TOMATO) + '</g>')
    wv = 22 * math.sin(t * 6)
    g.append(sparkle(250, 830, 26, t)); g.append(sparkle(830, 860, 32, t, 1.7)); g.append(sparkle(300, 1060, 18, t, 3.1)); g.append(sparkle(790, 1080, 22, t, 2.2))
    g.append(chef(540, 905, 0.74, t, lh=(-120, 170), rh=(150, -30 + 6 * math.sin(t * 6)), tool='spoon', tool_ang=20 + wv, mouth='open'))
    g.append(caption([cap('Today\'s special is *the fix.*'), cap('Just *five ingredients*.')], lt))
    return ''.join(g)

ROWS = [('menu', 'Your services, up top', BLUE), ('photo', 'Real photos of your work', TOMATO),
        ('clock', 'Hours and location', '#F2A33D'), ('star', 'Reviews', GREEN), ('phone', 'A big Call button', COCOA)]

def scene2(lt, t):
    g = [tag('The ingredients', lt, t)]
    k = ease((lt - 0.05) / 0.55)
    dx = 700 * (1 - k); rot = -2 + 6 * (1 - k)
    c = [f'<g transform="translate({540+dx:.1f},810) rotate({rot:.2f})">',
         f'<rect x="-424" y="-404" width="860" height="826" rx="22" fill="{COCOA}" opacity="0.22"/>',
         f'<rect x="-430" y="-414" width="860" height="826" rx="22" fill="{CREAM}" stroke="{COCOA}" stroke-width="6"/>']
    for i in range(5):
        c.append(f'<line x1="-400" y1="{-160 + 118*i + 52}" x2="400" y2="{-160 + 118*i + 52}" stroke="#9CC2F5" stroke-width="3"/>')
    c.append(f'<line x1="-400" y1="-262" x2="400" y2="-262" stroke="{TOMATO}" stroke-width="5"/>')
    c.append(T(0, -326, 'Recipe: a site that gets calls', 'FrauBlack', 46, COCOA))
    c.append(T(-380, -212, 'Serves: every customer', 'CavBold', 44, TOMATO, 'start'))
    c.append(f'<rect x="-330" y="-440" width="150" height="46" fill="{BUTTER}" opacity="0.85" transform="rotate(-6 -255 -417)"/>'
             f'<rect x="180" y="-440" width="150" height="46" fill="{BUTTER}" opacity="0.85" transform="rotate(5 255 -417)"/>')
    for i, (kind, text, col) in enumerate(ROWS):
        y = -160 + 118 * i
        rk = pop(lt, 0.55 + 0.32 * i, 0.3)
        ck = pop(lt, 0.75 + 0.32 * i, 0.25)
        c.append(f'<g opacity="{rk:.2f}" transform="translate({-30*(1-rk):.1f},0)">'
                 f'<circle cx="-360" cy="{y}" r="28" fill="{WHITE}" stroke="{COCOA}" stroke-width="5"/>'
                 f'<g opacity="{ck:.2f}">' + f'<path d="M-374,{y} l10,11 l22,-24" fill="none" stroke="{GREEN}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></g>'
                 f'<circle cx="-280" cy="{y}" r="34" fill="{col}" stroke="{COCOA}" stroke-width="4"/>' + icon(kind, -280, y, 0.9)
                 + T(-226, y + 20, esc(text), 'CavBold', 60, COCOA, 'start') + '</g>')
    c.append('</g>')
    g.append(''.join(c))
    g.append(caption([cap('Write these down.'), cap('You need *every one*.')], lt))
    return ''.join(g)

DROPS3 = [('menu', 'Services', BLUE, 500), ('photo', 'Real photos', TOMATO, 590), ('pin', 'Hours + map', '#F2A33D', 540)]

def bowl_back(cx=540, rim=1010):
    return (f'<ellipse cx="{cx}" cy="{rim}" rx="292" ry="52" fill="#1C5BB3" stroke="{COCOA}" stroke-width="6"/>'
            f'<ellipse cx="{cx}" cy="{rim+8}" rx="262" ry="38" fill="{CREAM}"/>')

def bowl_front(cx=540, rim=1010):
    d = f'M{cx-292},{rim} A292,52 0 0 0 {cx+292},{rim} C{cx+282},{rim+150} {cx+170},{rim+212} {cx},{rim+212} C{cx-170},{rim+212} {cx-282},{rim+150} {cx-292},{rim} Z'
    cid = f'bowl{int(cx)}_{int(rim)}'
    # the stripe runs past both sides and is trimmed to the bowl, then the outline goes on top
    band = (f'M{cx-340},{rim+36} C{cx-160},{rim+126} {cx+160},{rim+126} {cx+340},{rim+36} '
            f'L{cx+340},{rim+54} C{cx+160},{rim+144} {cx-160},{rim+144} {cx-340},{rim+54} Z')
    return (f'<clipPath id="{cid}"><path d="{d}"/></clipPath>'
            f'<path d="{d}" fill="{BLUE}"/>'
            f'<g clip-path="url(#{cid})"><path d="{band}" fill="{WHITE}" opacity="0.92"/></g>'
            f'<path d="{d}" fill="none" stroke="{COCOA}" stroke-width="6" stroke-linejoin="round"/>'
            f'<path d="M{cx-200},{rim+120} C{cx-120},{rim+170} {cx-60},{rim+180} {cx-20},{rim+182}" stroke="{WHITE}" stroke-width="10" fill="none" opacity="0.35" stroke-linecap="round"/>')

def scene3(lt, t):
    g = [tag('Step 1: mix', lt, t)]
    cx, rim = 540, 1010
    a = t * 5
    wx, wy = 748 + 26 * math.cos(a), 880 + 12 * math.sin(a)
    g.append(chef(885, 935, 0.62, t, lh=((wx + 6 - 885) / 0.62, (wy - 8 - 935) / 0.62), rh=(118, 170), mouth='smile'))
    g.append(bowl_back(cx, rim))
    sw = ''.join(f'<path d="M{cx-150+k*80},{rim+8} q30,-14 60,0" stroke="#EBD3AE" stroke-width="7" fill="none" transform="rotate({(t*90+k*40)%360:.0f} {cx} {rim+8}) scale(1 1)"/>' for k in range(0))
    g.append(sw)
    g.append(f'<ellipse cx="{cx+20*math.cos(t*4):.1f}" cy="{rim+10+5*math.sin(t*4):.1f}" rx="120" ry="16" fill="none" stroke="#EBD3AE" stroke-width="7"/>')
    g.append(whisk_tool(wx, wy, 210 + 10 * math.sin(a)))
    g.append(f'<circle cx="{wx+6:.1f}" cy="{wy-8:.1f}" r="13" fill="{SKIN}" stroke="{COCOA}" stroke-width="4"/>')
    # sticky note that ticks off each ingredient as it lands
    nk = pop(lt, 0.05, 0.4)
    note = [f'<g opacity="{nk:.2f}" transform="translate(110,{392 - 20*(1-nk):.1f}) rotate(-3)">'
            f'<rect x="6" y="10" width="380" height="270" rx="10" fill="{COCOA}" opacity="0.2"/>'
            f'<rect x="0" y="0" width="380" height="270" rx="10" fill="#FFF3A8" stroke="{COCOA}" stroke-width="5"/>'
            f'<rect x="130" y="-18" width="120" height="36" fill="{TOMATO}" opacity="0.75"/>'
            + T(28, 70, 'In the bowl:', 'CavBold', 50, TOMATO, 'start')]
    for i, (kind, label, col, x) in enumerate(DROPS3):
        yy = 130 + i * 56
        ck = pop(lt, 0.3 + 0.8 * i + 0.8, 0.25)
        note.append(f'<circle cx="46" cy="{yy}" r="18" fill="{WHITE}" stroke="{COCOA}" stroke-width="4"/>'
                    f'<path d="M37,{yy} l7,8 l15,-16" fill="none" stroke="{GREEN}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" opacity="{ck:.2f}"/>'
                    + T(78, yy + 15, esc(label), 'CavBold', 46, COCOA if ck > 0.5 else '#9A8A7A', 'start'))
    note.append('</g>')
    g.append(''.join(note))
    for i, (kind, label, col, x) in enumerate(DROPS3):
        t0 = 0.3 + 0.8 * i
        if lt < t0: continue
        k_in = pop(lt, t0, 0.25)
        fall = clamp((lt - t0 - 0.3) / 0.45)
        sx, sy, ex = 770, 470, x
        xx = lerp(sx, ex, fall)
        y = lerp(sy, rim - 10, easein(fall)) - 60 * math.sin(fall * math.pi)
        sink = clamp((lt - t0 - 0.75) / 0.35)
        y += 90 * sink
        rot = (1 - fall) * 6 + fall * (14 if i % 2 else -12)
        sc = back(k_in) * (1 - 0.35 * sink)
        op = 1 - clamp((sink - 0.3) / 0.7)
        if op > 0.01:
            g.append(f'<g opacity="{op:.2f}">' + token(xx, y, kind, label, col, rot, sc) + '</g>')
        sp = (lt - t0 - 0.75) / 0.5
        if 0 <= sp <= 1:
            for d in range(7):
                ang = math.radians(200 + d * 23)
                rr = 30 + 110 * sp
                g.append(f'<circle cx="{x + rr*math.cos(ang):.1f}" cy="{rim - 10 + rr*math.sin(ang)*0.8 + 120*sp*sp:.1f}" r="{12*(1-sp)+3:.1f}" fill="{CREAM}" stroke="{COCOA}" stroke-width="3" opacity="{1-sp:.2f}"/>')
    g.append(bowl_front(cx, rim))
    g.append(caption([cap('Say *what you do*. Use *real photos*.'), cap('Then your *hours* and *location*.')], lt))
    return ''.join(g)

STAR_SPOTS = [(380, 905), (452, 895), (520, 898), (586, 908), (418, 932), (556, 930)]

def scene4(lt, t):
    g = [tag('Step 2: top it', lt, t)]
    cx, base = 470, 1150
    top = base - 230
    g.append(chef(880, 935, 0.62, t, lh=(-120 - 30 * math.sin(t * 4) * 0, -110), rh=(118, 170), mouth='open', flip=False))
    g.append(stand(cx, base))
    landed = []
    # shaker (held upside down) shaking review stars onto the cake
    sk_in = pop(lt, 0.1, 0.35); sk_out = clamp((lt - 1.75) / 0.4)
    shx = cx + 18 * math.sin(t * 22) * (1 if 0.4 < lt < 1.7 else 0)
    shy = 470 - 300 * (1 - sk_in) - 420 * easein(sk_out)
    stars_out = []
    for j, (sx, sy) in enumerate(STAR_SPOTS):
        st = 0.45 + j * 0.18
        f = (lt - st) / 0.45
        if f >= 1: landed.append((sx, sy))
        elif f > 0:
            px = lerp(cx + (j - 2.5) * 10, sx, f); py = lerp(shy + 190, sy, easein(f))
            stars_out.append(f'<polygon points="{star_pts(px, py, 15, rot=-90 + f*200)}" fill="{BUTTER}" stroke="{COCOA}" stroke-width="3"/>')
    g.append(cake(cx, base, 400, 230, 0, landed))
    g.extend(stars_out)
    if sk_out < 1:
        g.append(f'<g transform="translate({shx:.1f},{shy:.1f}) rotate({6*math.sin(t*22) if 0.4 < lt < 1.7 else 0:.2f})">'
                 f'<rect x="-100" y="-90" width="200" height="200" rx="34" fill="#EEF4FD" stroke="{COCOA}" stroke-width="6"/>'
                 f'<rect x="-100" y="-22" width="200" height="64" fill="{BUTTER}" stroke="{COCOA}" stroke-width="5"/>'
                 + T(0, 22, 'REVIEWS', 'MontXB', 34, COCOA) +
                 f'<path d="M-80,110 L80,110 L64,170 L-64,170 Z" fill="{STEEL}" stroke="{COCOA}" stroke-width="6"/>'
                 + ''.join(f'<circle cx="{-36+18*k}" cy="152" r="5" fill="{COCOA}"/>' for k in range(5)) + '</g>')
    # call button drops onto the cake like a cherry
    bk = clamp((lt - 1.95) / 0.5)
    if bk > 0:
        yb = lerp(330, top - 46, easein(min(1, bk * 1.6)))
        sq = 1 + (0.12 * math.sin(bk * 12) * (1 - bk) if bk > 0.62 else 0)
        pul = 1 + 0.03 * math.sin(t * 6) if bk >= 1 else 1
        g.append(call_button(cx, yb, sq * pul))
        if bk > 0.62:
            g.append(sparkle(cx - 200, top - 80, 22, t)); g.append(sparkle(cx + 205, top - 110, 26, t, 2))
    g.append(caption([cap('Sprinkle in *reviews*. Then top it'), cap('with a *big Call button*.')], lt))
    return ''.join(g)

def scene5(lt, t):
    g = [tag('Uh oh', lt, t)]
    cx, base = 320, 1150
    sink = ease((lt - 0.35) / 0.9)
    wob = math.sin(lt * 14) * 6 * (1 - sink) if lt > 0.35 else 0
    g.append(stand(cx, base, 460))
    g.append(f'<g transform="translate({cx},{base}) scale({1 + 0.06*sink:.3f},{1 - 0.38*sink:.3f}) translate({-cx},{-base}) rotate({wob*0.3:.2f} {cx} {base})">'
             + cake(cx, base, 380, 230, sink, STAR_SPOTS and [(cx - 90 + 45 * j, 905 + 18 * (j % 2)) for j in range(5)]) + '</g>')
    if lt > 0.6:
        g.append(steam(cx, 1010, t, 3, 70, 150, 16, 1.7, '#8C7F7A', 0.55 * clamp((lt - 0.6) / 0.5)))
    # missing call button outline
    mk = pop(lt, 0.6, 0.4)
    yy = 790
    g.append(f'<g opacity="{mk:.2f}"><rect x="{cx-150}" y="{yy-50}" width="300" height="96" rx="48" fill="none" stroke="{COCOA}" stroke-width="6" stroke-dasharray="18 12"/>'
             + T(cx, yy + 22, '?', 'FrauBlack', 70, TOMATO) + '</g>')
    g.append(f'<g opacity="{mk:.2f}">' + T(cx, yy - 82, 'no Call button', 'CavBold', 52, COCOA) + '</g>')
    # example customer walks off
    wx = 790 + 70 * clamp((lt - 0.8) / 2.4)
    g.append(customer(wx, 845, 0.72, t, 'walk', 0.9))
    bk = pop(lt, 1.0, 0.35)
    bw = tw('Calling the next place.', 'CavBold', 48) + 60
    bx = 740 - bw / 2 + 20
    g.append(f'<g opacity="{bk:.2f}"><rect x="{bx:.1f}" y="560" width="{bw:.1f}" height="92" rx="46" fill="{WHITE}" stroke="{COCOA}" stroke-width="5"/>'
             f'<path d="M{wx-30:.1f},650 l20,36 l16,-38 z" fill="{WHITE}" stroke="{COCOA}" stroke-width="5" stroke-linejoin="round"/>'
             f'<rect x="{wx-34:.1f}" y="642" width="58" height="10" fill="{WHITE}"/>'
             + T(f'{bx + bw/2:.1f}', 622, 'Calling the next place.', 'CavBold', 48, COCOA) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(820, 1210, 'example customer', 'MontBold', 30, COCOA) + '</g>')
    g.append(caption([cap('Skip one and it *flops*.'), cap('She *called someone else*.')], lt))
    return ''.join(g)

def site_screen(x, y, w, h, lt, t, tapped):
    """Example local business site on a phone. x,y = screen top-left."""
    g = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="30" fill="{WHITE}"/>']
    g.append(f'<rect x="{x}" y="{y}" width="{w}" height="120" rx="30" fill="{BUTTER}"/><rect x="{x}" y="{y+90}" width="{w}" height="30" fill="{BUTTER}"/>')
    g.append(T(x + w / 2, y + 74, 'Sunny Side Cafe', 'FrauBlack', 40, COCOA))
    g.append(T(x + w / 2, y + 160, 'Breakfast + catering', 'MontXB', 30, COCOA))
    # photo block: pancakes
    px, py, pw, ph = x + 22, y + 186, w - 44, 172
    g.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="16" fill="#7CC4FF"/>'
             f'<ellipse cx="{px+pw/2}" cy="{py+150}" rx="130" ry="18" fill="{WHITE}"/>')
    for k in range(4):
        g.append(f'<ellipse cx="{px+pw/2}" cy="{py+136-k*24}" rx="{96-k*3}" ry="20" fill="#E9A54B" stroke="{COCOA}" stroke-width="4"/>')
    g.append(f'<rect x="{px+pw/2-26}" y="{py+46}" width="52" height="30" rx="6" fill="{BUTTER}" stroke="{COCOA}" stroke-width="4"/>'
             f'<path d="M{px+pw/2+40},{py+60} q10,30 0,50" stroke="#B8651F" stroke-width="10" fill="none" stroke-linecap="round"/>')
    g.append(steam(px + pw / 2, py + 40, t, 2, 40, 50, 6, 1.4, WHITE, 0.9))
    ry = y + 410
    g.append(icon('clock', x + 50, ry - 10, 0.75, COCOA) + T(x + 82, ry, 'Open daily 7 to 2', 'MontBold', 30, COCOA, 'start'))
    g.append(icon('pin', x + 50, ry + 46, 0.75, TOMATO) + T(x + 82, ry + 56, '12 Oak St', 'MontBold', 30, COCOA, 'start'))
    for k in range(5):
        g.append(f'<polygon points="{star_pts(x + 50 + k*34, ry + 106, 15)}" fill="#F2A33D"/>')
    g.append(T(x + 226, ry + 116, 'Reviews', 'MontBold', 30, COCOA, 'start'))
    pul = 1 + 0.04 * math.sin(t * 6)
    g.append(call_button(x + w / 2, y + h - 104, pul * 0.95, 'Call now', 300))
    g.append(T(x + w / 2, y + h - 20, 'example site', 'MontBold', 30, '#7A6A5A'))
    if tapped > 0:
        r = 30 + 90 * tapped
        g.append(f'<circle cx="{x + w/2 + 60}" cy="{y + h - 104}" r="{r:.1f}" fill="none" stroke="{GREEN}" stroke-width="8" opacity="{1-tapped:.2f}"/>')
    return ''.join(g)

def scene6(lt, t):
    g = [tag('Order up', lt, t)]
    cx = 540
    g.append(f'<ellipse cx="{cx}" cy="1196" rx="330" ry="40" fill="{WHITE}" stroke="{COCOA}" stroke-width="6"/>'
             f'<ellipse cx="{cx}" cy="1190" rx="270" ry="26" fill="none" stroke="#E4DCCD" stroke-width="5"/>')
    pw, ph = 420, 720; px, py = cx - pw / 2, 1180 - ph
    shake = 3 * math.sin(t * 40) if 1.9 < lt < 2.9 else 0
    g.append(f'<g transform="translate({shake:.1f},0)"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="46" fill="{COCOA}"/>')
    g.append(site_screen(px + 16, py + 16, pw - 32, ph - 32, lt, t, clamp((lt - 1.55) / 0.5) if lt > 1.55 else 0))
    g.append(f'<rect x="{cx-50}" y="{py+28}" width="100" height="22" rx="11" fill="{COCOA}"/>')
    tk = pop(lt, 1.95, 0.35)
    if tk > 0:
        ty = py + 40 - 30 * (1 - tk)
        g.append(f'<g opacity="{tk:.2f}"><rect x="{px+34}" y="{ty:.1f}" width="{pw-68}" height="140" rx="24" fill="{GREEN}" stroke="{COCOA}" stroke-width="5"/>'
                 + icon('phone', px + 84, ty + 70, 1.0) + T(px + 124, ty + 60, 'Calling', 'MontXB', 36, WHITE, 'start')
                 + T(px + 124, ty + 104, 'Sunny Side...', 'MontBold', 30, WHITE, 'start') + '</g>')
        o = 0.5 + 0.5 * math.sin(t * 14)
        g.append(f'<g opacity="{o*tk:.2f}" stroke="{GREEN}" stroke-width="8" fill="none" stroke-linecap="round">'
                 f'<path d="M{px-24},{py+200} a60,60 0 0 0 0,110 M{px-50},{py+170} a96,96 0 0 0 0,170"/>'
                 f'<path d="M{px+pw+24},{py+200} a60,60 0 0 1 0,110 M{px+pw+50},{py+170} a96,96 0 0 1 0,170"/></g>')
    g.append('</g>')
    # cloche lifting off
    lk = ease((lt - 0.25) / 0.8)
    if lk < 1:
        cy = 1190 - 900 * easein(clamp((lt - 0.25) / 0.8)); cxx = cx + 260 * lk; rot = 28 * lk
        g.append(f'<g opacity="{1-clamp((lk-0.6)/0.4):.2f}" transform="translate({cxx:.1f},{cy:.1f}) rotate({rot:.1f})">'
                 f'<path d="M-310,0 C-310,-420 310,-420 310,0 Z" fill="#DADFE7" stroke="{COCOA}" stroke-width="6"/>'
                 f'<path d="M-220,-80 C-220,-260 -120,-310 -40,-320" stroke="{WHITE}" stroke-width="20" fill="none" stroke-linecap="round" opacity="0.8"/>'
                 f'<rect x="-330" y="-14" width="660" height="26" rx="13" fill="{STEEL}" stroke="{COCOA}" stroke-width="6"/>'
                 f'<ellipse cx="0" cy="-330" rx="36" ry="22" fill="{STEEL}" stroke="{COCOA}" stroke-width="6"/></g>')
        if lt > 0.25:
            g.append(steam(cx, 900, t, 4, 90, 260, 18, 1.3, WHITE, 0.8 * (1 - lk)))
    # chef's kiss on the left, happy example customer on the right
    kk = clamp((lt - 0.9) / 1.0)
    kiss = kk < 0.45
    rh = (40, -50) if kiss else (lerp(40, 150, ease((kk - 0.45) / 0.3)), lerp(-50, -120, ease((kk - 0.45) / 0.3)))
    g.append(chef(150, 925, 0.56, t, lh=(-118, 175), rh=rh, mouth='kiss' if kiss and kk > 0 else 'smile'))
    if kk > 0.45:
        g.append(sparkle(150 + 110, 820 - 40 * (kk - 0.45), 22, t)); g.append(sparkle(150 + 60, 760 - 50 * (kk - 0.45), 16, t, 2))
    g.append(customer(940, 905, 0.55, t, 'happy'))
    g.append(caption([cap('All five in?'), cap('You\'re a lot *easier to call.*')], lt))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    k = ease(lt / 0.5)
    lw = 700; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{392 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 742, 'Let me do', 'FrauBlack', 92, WHITE) + T(540, 846, 'the cooking.', 'FrauBlack', 92, BUTTER) + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,975) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-300" y="-62" width="600" height="124" rx="62" fill="{COCOA}" opacity="0.3" transform="translate(6,10)"/>'
             f'<rect x="-300" y="-62" width="600" height="124" rx="62" fill="{BUTTER}" stroke="{COCOA}" stroke-width="6"/>'
             + T(0, 18, 'Send me a DM', 'MontXB', 52, COCOA) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1114, 'thirdhandai.com', 'MontBold', 38, WHITE) + '</g>')
    wv = 22 * math.sin(t * 6)
    g.append(chef(660, 1572, 0.74, t, lh=(-120, 170), rh=(150, -30 + 6 * math.sin(t * 6)), tool='spoon', tool_ang=20 + wv, mouth='open'))
    g.append(sparkle(420, 1330, 24, t)); g.append(sparkle(880, 1300, 30, t, 1.5))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

DEFS = ('<defs>'
        '<pattern id="tiles" width="120" height="120" patternUnits="userSpaceOnUse"><path d="M0,1.5H120 M0,61.5H120 M1.5,0V60 M61.5,60V120" stroke="#FFFFFF" stroke-width="4" opacity="0.55"/></pattern>'
        '<pattern id="tilesD" width="120" height="120" patternUnits="userSpaceOnUse"><path d="M0,1.5H120 M0,61.5H120 M1.5,0V60 M61.5,60V120" stroke="#0F5E40" stroke-width="4" opacity="0.45"/></pattern>'
        f'<pattern id="ging" width="32" height="32" patternUnits="userSpaceOnUse"><rect width="16" height="32" fill="{TOMATO}" opacity="0.55"/><rect width="32" height="16" fill="{TOMATO}" opacity="0.55"/></pattern>'
        f'<pattern id="check" width="16" height="16" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="{COCOA}" opacity="0.75"/><rect x="8" y="8" width="8" height="8" fill="{COCOA}" opacity="0.75"/></pattern>'
        '</defs>')

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    if prev is not None: parts.append(wall(prev))
    parts.append(f'<g opacity="{a:.3f}">{wall(i)}</g>')
    parts.append(rack(t))
    parts.append(counter(t, ring=(i == 4 and 0.3 < t - s < 2.6)))
    if prev is not None: parts.append(f'<g opacity="{1-a:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}</g>')
    parts.append(f'<g opacity="{a:.3f}">{SCENE_FN[i](t - s, t)}</g>')
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    out = os.path.join(HERE, 'frames', f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return n

if __name__ == '__main__':
    os.makedirs(os.path.join(HERE, 'frames'), exist_ok=True)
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
