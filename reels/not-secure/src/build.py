#!/usr/bin/env python3
"""Third Hand AI reel: "NOT SECURE" (playful horror movie trailer).
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py)."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

BONE = '#F1E8D4'; INK = '#15121F'; SLIME = '#9BE15D'; PUMPKIN = '#FF8A2B'; BLOOD = '#E5484D'
BLUE = '#2A73D9'; GREEN = '#1A845C'; AMBER = '#FFC145'; MOON = '#F6EFC8'; LILAC = '#B9AEE0'

SCENES = [(0.0, 3.2), (3.2, 6.6), (6.6, 10.0), (10.0, 13.2), (13.2, 16.6), (16.6, 20.0), (20.0, 23.6)]
DUR = SCENES[-1][1]
FADE = 0.35

# sky gradient per story scene (top, mid, horizon)
SKY = [
    ('#0D0A1F', '#2A1747', '#4B2A63'),   # cover: purple
    ('#081521', '#12304A', '#1F4D63'),   # late night: teal
    ('#120814', '#3A0F2A', '#5E1A34'),   # warning: blood plum
    ('#0B1416', '#163329', '#24503A'),   # escape: swamp green
    ('#140E22', '#2D2148', '#46356A'),   # more scares: violet
    ('#1A2550', '#7A4A86', '#F0A36B'),   # cure: dawn
]
TAGS = ['NOW SHOWING', "IT'S LATE...", 'THE WARNING', 'SHE ESCAPES', 'MORE SCARES', 'THE CURE']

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
def pop(lt, at, d=0.35): return ease((lt - at) / d)

def T(x, y, text, font, size, fill, anchor='middle', extra=''):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" {extra}>{esc(text)}</text>')

def fits(text, font, size, maxw, label=''):
    w = tw(text, font, size)
    assert w <= maxw, f'overflow {label}: "{text}" {w:.0f} > {maxw}'
    return w

# ---------------- top band: moon, clouds, bats, lightning ----------------
def moon(t, cx=820, cy=180, col=MOON):
    g = [f'<circle cx="{cx}" cy="{cy}" r="125" fill="url(#mglow)"/>',
         f'<circle cx="{cx}" cy="{cy}" r="86" fill="{col}"/>']
    for dx, dy, r in ((-26, -18, 14), (22, 20, 18), (30, -30, 8), (-14, 34, 9)):
        g.append(f'<circle cx="{cx+dx}" cy="{cy+dy}" r="{r}" fill="#000000" opacity="0.07"/>')
    return ''.join(g)

# Clouds stay in the left part of the sky, below the bats, and keep a fixed gap from each
# other and from the moon's glow (glow: centre 820,180, radius 125).
CLOUDS = [(190, 300, 0.75), (480, 300, 0.70)]
def cloud_x(t, x0):
    return x0 + 60 * math.sin(t * 0.45)
def clouds(t, col='#3A2C55', op=0.85):
    g = []
    for x0, y, s in CLOUDS:
        x = cloud_x(t, x0)
        g.append(f'<g transform="translate({x:.1f},{y}) scale({s})" opacity="{op}">'
                 f'<ellipse cx="0" cy="0" rx="120" ry="30" fill="{col}"/><ellipse cx="-40" cy="-20" rx="60" ry="32" fill="{col}"/>'
                 f'<ellipse cx="40" cy="-28" rx="54" ry="34" fill="{col}"/></g>')
    return ''.join(g)

# Each bat loops (figure eight) inside its own lane, clear of the moon, clouds, bolt and the other bats.
# lane: (x centre, x half-range, y centre, y half-range, speed, phase)
BATS = [(180, 90, 92, 28, 0.9, 0.0), (460, 100, 92, 28, 0.75, 1.9), (325, 195, 202, 12, 0.6, 3.3)]
BAT_S = 0.55
def bat_pos(t, lane):
    cx, ax, cy, ay, sp, ph = lane
    u = t * sp + ph
    return cx + ax * math.sin(u), cy + ay * math.sin(2 * u)

def bat(x, y, s, flap, col):
    wy = -26 * flap
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s})">'
            f'<path d="M0,0 C-20,{wy-10:.1f} -46,{wy-14:.1f} -66,{wy:.1f} C-54,{wy+6:.1f} -48,{wy+14:.1f} -44,{wy+22:.1f} '
            f'C-34,{wy+12:.1f} -22,{wy+14:.1f} -16,{wy+22:.1f} C-10,8 -4,6 0,8 Z" fill="{col}"/>'
            f'<path d="M0,0 C20,{wy-10:.1f} 46,{wy-14:.1f} 66,{wy:.1f} C54,{wy+6:.1f} 48,{wy+14:.1f} 44,{wy+22:.1f} '
            f'C34,{wy+12:.1f} 22,{wy+14:.1f} 16,{wy+22:.1f} C10,8 4,6 0,8 Z" fill="{col}"/>'
            f'<ellipse cx="0" cy="4" rx="11" ry="15" fill="{col}"/><path d="M-8,-8 L-6,-20 L-1,-10 M8,-8 L6,-20 L1,-10" fill="{col}" stroke="{col}" stroke-width="3"/>'
            f'<circle cx="-4" cy="0" r="2.4" fill="{AMBER}"/><circle cx="4" cy="0" r="2.4" fill="{AMBER}"/></g>')

def bats(t, col='#0A0712'):
    g = []
    for lane in BATS:
        x, y = bat_pos(t, lane)
        g.append(bat(x, y, BAT_S, math.sin(t * 16 + lane[5] * 3), col))
    return ''.join(g)

FLASHES = [1.55, 7.05, 7.35, 8.9, 13.6]
def flash_amount(t):
    a = 0.0
    for f in FLASHES:
        d = t - f
        if 0 <= d < 0.32:
            a = max(a, (1 - d / 0.32) * (0.65 if int(d * 30) % 3 != 1 else 0.2))
    return a

def bolt(t):
    for f in FLASHES:
        d = t - f
        if 0 <= d < 0.18:
            return ('<path transform="translate(465,0)" d="M190,0 L160,90 L200,92 L150,210 L215,120 L176,118 L214,0 Z" fill="#FFFDF2" opacity="0.95"/>')
    return ''

# ---------------- bottom band: hills, tombstones, fence, cat, fog ----------------
def hill(base, amps, shift, top=H):
    pts = []
    for i in range(0, 2 * W + 1, 16):
        x = i - shift
        y = base + sum(a * math.sin(2 * math.pi * f * i / W + p) for a, f, p in amps)
        pts.append(f'{x:.1f},{y:.1f}')
    return f'M{-shift:.1f},{top} L' + ' L'.join(pts) + f' L{2*W-shift:.1f},{top} Z'

FARH = [(18, 2, 0.4), (10, 5, 1.0)]
STONES = [(90, 'r'), (300, 'c'), (520, 'r'), (700, 'x'), (900, 'c')]
def stone(x, y, kind, col, eng):
    if kind == 'r':
        return (f'<path d="M{x-26},{y} V{y-46} Q{x-26},{y-74} {x},{y-74} Q{x+26},{y-74} {x+26},{y-46} V{y} Z" fill="{col}"/>'
                f'<text x="{x}" y="{y-32}" font-family="HElite" font-size="22" fill="{eng}" text-anchor="middle">RIP</text>')
    if kind == 'c':
        return (f'<rect x="{x-8}" y="{y-86}" width="16" height="86" fill="{col}"/><rect x="{x-30}" y="{y-66}" width="60" height="16" fill="{col}"/>')
    return f'<rect x="{x-30}" y="{y-52}" width="60" height="52" rx="8" fill="{col}"/>'

def fence(shift, y, col):
    g = [f'<rect x="0" y="{y-90}" width="{W}" height="8" fill="{col}"/><rect x="0" y="{y-30}" width="{W}" height="8" fill="{col}"/>']
    for i in range(-1, W // 54 + 2):
        x = i * 54 - (shift % 54)
        g.append(f'<rect x="{x-4:.1f}" y="{y-116}" width="8" height="116" fill="{col}"/>'
                 f'<path d="M{x-11:.1f},{y-114} L{x:.1f},{y-138} L{x+11:.1f},{y-114} Z" fill="{col}"/>')
    return ''.join(g)

def cat(t, col):
    per = 16.0
    k = (t % per) / per
    x = lerp(W + 80, -80, k); y = 1876
    st = math.sin(t * 9)
    legs = ''.join(f'<rect x="{lx + d*st:.1f}" y="-6" width="9" height="26" rx="4" fill="{col}"/>'
                   for lx, d in ((-34, 6), (-20, -6), (16, -6), (28, 6)))
    tail = f'<path d="M38,-14 Q70,{-30 - 14*math.sin(t*3):.1f} 62,{-62 - 8*math.sin(t*3):.1f}" stroke="{col}" stroke-width="9" fill="none" stroke-linecap="round"/>'
    return (f'<g transform="translate({x:.1f},{y + 2*abs(st):.1f})">{tail}{legs}'
            f'<ellipse cx="0" cy="-12" rx="44" ry="20" fill="{col}"/>'
            f'<circle cx="-46" cy="-30" r="18" fill="{col}"/><path d="M-60,-40 L-58,-60 L-46,-46 M-42,-46 L-34,-62 L-32,-40" fill="{col}" stroke="{col}" stroke-width="2"/>'
            f'<circle cx="-53" cy="-32" r="3.5" fill="{SLIME}"/><circle cx="-41" cy="-32" r="3.5" fill="{SLIME}"/></g>')

def fog(t, col, y0, sp, amp, op, ph):
    sh = (t * sp) % W
    pts = []
    for i in range(0, 2 * W + 1, 20):
        x = i - sh
        y = y0 + amp * math.sin(2 * math.pi * 3 * i / W + ph) + amp * 0.5 * math.sin(2 * math.pi * 7 * i / W + ph * 2)
        pts.append(f'{x:.1f},{y:.1f}')
    return f'<path d="M{-sh:.1f},{H} L' + ' L'.join(pts) + f' L{2*W-sh:.1f},{H} Z" fill="{col}" opacity="{op}"/>'

def bottom(t, pal=None):
    p = pal or dict(far='#1B1430', stone='#2A2244', eng='#4A3F6E', fence='#0B0814', ground='#0E0A18', cat='#2E2540', fog='#CFC6EC')
    sf = (t * 22) % W; sn = (t * 60) % W
    g = [f'<path d="{hill(1712, FARH, sf)}" fill="{p["far"]}"/>']
    for rep in (0, W):
        for sx, kind in STONES:
            x = sx + rep - sf
            if -60 < x < W + 60:
                yb = 1712 + sum(a * math.sin(2 * math.pi * f * (sx + rep) / W + ph) for a, f, ph in FARH) + 24
                g.append(stone(x, yb, kind, p['stone'], p['eng']))
    g.append(fence(sn, 1880, p['fence']))
    g.append(f'<rect x="0" y="1872" width="{W}" height="{H-1872}" fill="{p["ground"]}"/>')
    g.append(cat(t, p['cat']))
    g.append(fog(t, p['fog'], 1790, 34, 16, 0.22, 0.0))
    g.append(fog(t, p['fog'], 1850, -50, 12, 0.28, 1.7))
    return ''.join(g)

# ---------------- scene tag + caption box ----------------
def tag(text, lt):
    k = pop(lt, 0.05, 0.3)
    w = fits(text, 'HElite', 44, 560, 'tag') + 70
    fl = 1.0 if int(lt * 20) % 23 else 0.55   # occasional flicker
    return (f'<g opacity="{k*fl:.2f}"><rect x="{540-w/2:.1f}" y="382" width="{w:.1f}" height="76" rx="6" fill="{BONE}"/>'
            f'<rect x="{540-w/2+8:.1f}" y="390" width="{w-16:.1f}" height="60" rx="3" fill="none" stroke="{INK}" stroke-width="2.5"/>'
            + T(540, 434, text, 'HElite', 44, INK) + '</g>')

CAP_Y, CAP_H = 1462, 176
def caption(lines, lt, size=48):
    k = pop(lt, 0.15, 0.35)
    g = [f'<g opacity="{k:.2f}" transform="translate(0,{14*(1-k):.1f})">',
         f'<rect x="60" y="{CAP_Y}" width="960" height="{CAP_H}" rx="14" fill="#0A0710" opacity="0.92"/>',
         f'<rect x="72" y="{CAP_Y+12}" width="936" height="{CAP_H-24}" rx="8" fill="none" stroke="{BONE}" stroke-width="2.5" opacity="0.7"/>']
    n = len(lines); lh = size * 1.28
    y0 = CAP_Y + CAP_H / 2 - (n - 1) * lh / 2 + size * 0.35
    for i, line in enumerate(lines):
        plain = line.replace('*', '')
        fits(plain, 'HMontXB', size, 880, 'caption')
        parts = line.split('*'); tsp = []
        for j, ptxt in enumerate(parts):
            if ptxt:
                tsp.append(f'<tspan fill="{SLIME if j % 2 else BONE}">{esc(ptxt)}</tspan>')
        g.append(f'<text xml:space="preserve" x="540" y="{y0 + i*lh:.1f}" font-family="HMontXB" font-size="{size}" text-anchor="middle">{"".join(tsp)}</text>')
    g.append('</g>')
    return ''.join(g)

# ---------------- the customer (legs = half her height) ----------------
SKIN = '#E7B48F'; SKIN2 = '#CF9873'; HAIR = '#2B1B14'; JACKET = '#8E2A3B'; JACK2 = '#6E1F2D'
SCARF = '#F1E6CF'; JEANS = '#2F4A78'; JEANS2 = '#263D63'

ARMS = {
    'idle':  (((-72, -360), (-68, -252)), ((72, -360), (68, -252))),
    'phone': (((-78, -372), (-26, -410)), ((78, -372), (26, -410))),
    'shock': (((-98, -396), (-50, -520)), ((98, -396), (50, -520))),
    'call':  (((-72, -360), (-68, -252)), ((104, -418), (50, -536))),
}

def limb(pts, col, w):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return f'<path d="{d}" stroke="{col}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'

def customer(x, y, s, pose, t, mood='calm', glow=False):
    blink = (t * 1.0) % 3.7 < 0.12
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s})">',
         '<ellipse cx="0" cy="4" rx="110" ry="16" fill="#000000" opacity="0.35"/>']
    # ponytail behind head
    sw = 6 * math.sin(t * 2.4)
    g.append(f'<path d="M30,-578 Q{78+sw:.1f},-560 {66+sw:.1f},-490 Q{60+sw:.1f},-468 {50+sw:.1f},-476 Q58,-530 24,-560 Z" fill="{HAIR}"/>')
    # legs: hips at -300, feet at 0
    for sg in (-1, 1):
        g.append(limb([(sg * 24, -300), (sg * 26, -160), (sg * 27, -36)], JEANS, 50))
        g.append(f'<path d="M{sg*27-2:.1f},-150 V-40" stroke="{JEANS2}" stroke-width="3"/>')
        g.append(f'<path d="M{sg*27 - 28 + sg*6:.1f},-6 Q{sg*27 - 30 + sg*6:.1f},-40 {sg*27:.1f},-42 Q{sg*27 + 30 + sg*6:.1f},-40 {sg*27 + 30 + sg*6:.1f},-6 Z" fill="#FFFFFF"/>'
                 f'<rect x="{sg*27 - 30 + sg*6:.1f}" y="-10" width="60" height="10" rx="4" fill="#C9C4BC"/>')
    # puffer jacket
    g.append(f'<path d="M-62,-484 Q-74,-400 -74,-284 Q0,-270 74,-284 Q74,-400 62,-484 Q0,-500 -62,-484 Z" fill="{JACKET}"/>')
    for qy in (-440, -396, -352, -310):
        g.append(f'<path d="M-70,{qy} Q0,{qy+10} 70,{qy}" stroke="{JACK2}" stroke-width="3.5" fill="none"/>')
    g.append(f'<line x1="0" y1="-480" x2="0" y2="-278" stroke="{JACK2}" stroke-width="4"/>')
    # neck + scarf
    g.append(f'<rect x="-15" y="-522" width="30" height="34" fill="{SKIN2}"/>')
    g.append(f'<path d="M-40,-500 Q0,-480 40,-500 L38,-474 Q0,-458 -38,-474 Z" fill="{SCARF}"/>'
             f'<path d="M14,-474 L30,-474 L34,-408 L18,-404 Z" fill="{SCARF}"/>')
    # arms
    (eL, hL), (eR, hR) = ARMS[pose]
    for (sx, e, h) in ((-58, eL, hL), (58, eR, hR)):
        g.append(limb([(sx, -472), e, h], JACKET, 40))
        g.append(f'<circle cx="{h[0]}" cy="{h[1]}" r="16" fill="{SKIN}"/>')
    if pose == 'phone':
        g.append(f'<rect x="-30" y="-470" width="60" height="96" rx="10" fill="{INK}"/>'
                 f'<rect x="-24" y="-462" width="48" height="80" rx="6" fill="#BFE8FF"/>'
                 f'<circle cx="-26" cy="-410" r="16" fill="{SKIN}"/><circle cx="26" cy="-410" r="16" fill="{SKIN}"/>')
    if pose == 'call':
        g.append(f'<rect x="38" y="-590" width="30" height="66" rx="7" fill="{INK}" transform="rotate(14 50 -556)"/>'
                 f'<circle cx="50" cy="-536" r="16" fill="{SKIN}"/>')
    # head
    g.append(f'<ellipse cx="-40" cy="-548" rx="8" ry="12" fill="{SKIN2}"/><ellipse cx="40" cy="-548" rx="8" ry="12" fill="{SKIN2}"/>')
    g.append(f'<ellipse cx="0" cy="-552" rx="40" ry="47" fill="{SKIN}"/>')
    g.append(f'<path d="M-44,-552 Q-48,-612 0,-608 Q46,-610 44,-552 Q36,-586 6,-590 Q-18,-574 -44,-552 Z" fill="{HAIR}"/>')
    # face
    ey = -552
    if mood == 'shock':
        g.append(f'<circle cx="-15" cy="{ey}" r="7" fill="#FFFFFF"/><circle cx="15" cy="{ey}" r="7" fill="#FFFFFF"/>'
                 f'<circle cx="-15" cy="{ey}" r="3.5" fill="#1B0E08"/><circle cx="15" cy="{ey}" r="3.5" fill="#1B0E08"/>'
                 f'<path d="M-24,{ey-16} q8,-8 16,-2 M24,{ey-16} q-8,-8 -16,-2" stroke="{HAIR}" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
                 f'<ellipse cx="0" cy="{ey+26}" rx="9" ry="12" fill="#5A2418"/>')
    else:
        if blink:
            g.append(f'<path d="M-21,{ey} h12 M9,{ey} h12" stroke="#1B0E08" stroke-width="3.5" stroke-linecap="round"/>')
        else:
            g.append(f'<circle cx="-15" cy="{ey}" r="4.5" fill="#1B0E08"/><circle cx="15" cy="{ey}" r="4.5" fill="#1B0E08"/>')
        g.append(f'<path d="M-23,{ey-14} q8,-4 15,0 M23,{ey-14} q-8,-4 -15,0" stroke="{HAIR}" stroke-width="3.5" fill="none" stroke-linecap="round"/>')
        if mood == 'happy':
            g.append(f'<path d="M-14,{ey+20} Q0,{ey+36} 14,{ey+20} Z" fill="#5A2418"/>')
        else:
            g.append(f'<path d="M-9,{ey+24} Q0,{ey+29} 9,{ey+24}" stroke="#5A2418" stroke-width="3.5" fill="none" stroke-linecap="round"/>')
    g.append(f'<circle cx="-24" cy="{ey+14}" r="6" fill="#D9826A" opacity="0.5"/><circle cx="24" cy="{ey+14}" r="6" fill="#D9826A" opacity="0.5"/>')
    if glow:
        g.append(f'<ellipse cx="0" cy="-520" rx="70" ry="90" fill="#BFE8FF" opacity="{0.10 + 0.04*math.sin(t*5):.2f}"/>')
    g.append('</g>')
    return ''.join(g)

# ---------------- props ----------------
def warn_icon(x, y, s, col):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s})"><path d="M0,-20 L22,18 L-22,18 Z" fill="{col}" stroke="{col}" stroke-width="5" stroke-linejoin="round"/>'
            f'<rect x="-2.6" y="-8" width="5.2" height="15" rx="2" fill="#FFFFFF"/><circle cx="0" cy="12" r="3" fill="#FFFFFF"/></g>')

def lock_icon(x, y, s, col):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s})"><path d="M-11,-4 V-12 A11,11 0 0 1 11,-12 V-4" stroke="{col}" stroke-width="5" fill="none"/>'
            f'<rect x="-16" y="-5" width="32" height="25" rx="5" fill="{col}"/><circle cx="0" cy="7" r="3.5" fill="#FFFFFF"/></g>')

def addr_bar(x, y, w, secure, lt, domain='maplestreetbakery.com', scale=1.0):
    """Browser address bar. All content is measured to sit inside the pill."""
    h = 104 * scale
    g = [f'<rect x="{x}" y="{y}" width="{w}" height="{h:.1f}" rx="{h/2:.1f}" fill="#F4F2F7"/>']
    fs = 38 * scale
    if secure:
        g.append(lock_icon(x + 56 * scale, y + h / 2 - 4 * scale, 1.35 * scale, GREEN))
        tx = x + 96 * scale
        fits(domain, 'HMontBold', fs, w - (tx - x) - 30 * scale, 'bar')
        g.append(T(tx, y + h / 2 + fs * 0.35, domain, 'HMontBold', fs, '#2A2436', 'start'))
    else:
        pul = 0.75 + 0.25 * math.sin(lt * 10)
        pw = tw('Not secure', 'HMontXB', fs) + 96 * scale
        g.append(f'<rect x="{x+12*scale:.1f}" y="{y+12*scale:.1f}" width="{pw:.1f}" height="{h-24*scale:.1f}" rx="{(h-24*scale)/2:.1f}" fill="{BLOOD}" opacity="{0.18 + 0.10*pul:.2f}"/>')
        g.append(warn_icon(x + 50 * scale, y + h / 2, 0.95 * scale, BLOOD))
        g.append(T(x + 80 * scale, y + h / 2 + fs * 0.35, 'Not secure', 'HMontXB', fs, '#B3262B', 'start'))
        tx = x + 12 * scale + pw + 22 * scale
        fits(domain, 'HMontSemi', fs * 0.82, w - (tx - x) - 30 * scale, 'bar2')
        g.append(T(tx, y + h / 2 + fs * 0.3, domain, 'HMontSemi', fs * 0.82, '#5E5870', 'start'))
    return ''.join(g)

# ---------------- haunted house (cover) ----------------
def house(t, cx=540, base=1340):
    body = '#140F24'; trim = '#2B2246'
    win = lambda wx, wy, w, h, ph: (f'<rect x="{wx}" y="{wy}" width="{w}" height="{h}" rx="4" fill="{AMBER}" opacity="{0.55 + 0.45*abs(math.sin(t*7+ph))*(1 if int(t*9+ph)%5 else 0.3):.2f}"/>'
                                    f'<path d="M{wx+w/2},{wy} V{wy+h} M{wx},{wy+h/2} H{wx+w}" stroke="{body}" stroke-width="5"/>')
    g = [f'<g transform="translate({cx},{base}) scale(0.8) translate({-540},{-base})">',
         # hill
         f'<path d="M120,{base} Q540,{base-120} 960,{base} Z" fill="#0E0A19"/>',
         # main block
         f'<rect x="330" y="{base-430}" width="420" height="380" fill="{body}"/>',
         f'<path d="M300,{base-428} L540,{base-610} L780,{base-428} Z" fill="{trim}"/>',
         # tower
         f'<rect x="640" y="{base-640}" width="120" height="260" fill="{body}"/>',
         f'<path d="M620,{base-638} L700,{base-790} L780,{base-638} Z" fill="{trim}"/>',
         f'<line x1="700" y1="{base-790}" x2="700" y2="{base-832}" stroke="{trim}" stroke-width="6"/>',
         # chimney
         f'<rect x="400" y="{base-600}" width="44" height="110" fill="{body}"/>',
         # porch
         f'<rect x="300" y="{base-90}" width="480" height="40" fill="{trim}"/>',
         f'<rect x="500" y="{base-230}" width="80" height="140" rx="40" fill="#0A0712"/>',
         f'<circle cx="566" cy="{base-160}" r="5" fill="{AMBER}"/>',
         win(372, base - 380, 84, 100, 0.3), win(372, base - 230, 84, 100, 1.7), win(624, base - 380, 84, 100, 2.4),
         win(668, base - 600, 64, 76, 4.1),
         f'<circle cx="540" cy="{base-500}" r="34" fill="{AMBER}" opacity="{0.6+0.4*abs(math.sin(t*3)):.2f}"/>',
         f'<path d="M506,{base-500} H574 M540,{base-534} V{base-466}" stroke="{body}" stroke-width="6"/>',
         '</g>']
    return ''.join(g)

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    # title: drips stay inside the title zone
    k = pop(lt, 0.0, 0.5)
    fits('NOT SECURE', 'HCreep', 176, 960, 'title')
    g.append(f'<g opacity="{k:.2f}">' + T(540, 640, 'NOT SECURE', 'HCreep', 176, SLIME,
             extra='stroke="#0A0712" stroke-width="6" paint-order="stroke"') + '</g>')
    g.append(house(t, 540, 1350))
    sk = pop(lt, 0.6, 0.4)
    sub = 'COMING SOON TO A BROWSER NEAR YOU'
    fits(sub, 'HMontBlack', 38, 900, 'sub')
    g.append(f'<g opacity="{sk:.2f}">' + T(540, 1418, sub, 'HMontBlack', 38, BONE) + '</g>')
    g.append(caption(['Is your website *scaring*', 'customers away?'], lt))
    return ''.join(g)

def big_phone(x, y, w, h, inner):
    return (f'<g transform="translate({x},{y})">'
            f'<rect x="0" y="0" width="{w}" height="{h}" rx="54" fill="#0A0712"/>'
            f'<rect x="16" y="16" width="{w-32}" height="{h-32}" rx="40" fill="#FBF9FD"/>'
            f'<rect x="{w/2-56}" y="30" width="112" height="24" rx="12" fill="#0A0712"/>{inner}</g>')

def scene2(lt, t):
    g = [customer(250, 1400, 0.95, 'phone', t, 'calm')]
    # phone mock: search then the site starts loading
    pw, ph = 470, 840
    inner = []
    inner.append(f'<rect x="40" y="86" width="{pw-80}" height="84" rx="42" fill="#ECE8F2"/>')
    q = 'cake near me'
    shown = q[:int(clamp((lt - 0.3) / 1.0) * len(q))]
    inner.append(f'<circle cx="86" cy="126" r="15" fill="none" stroke="#6A6380" stroke-width="5"/><line x1="97" y1="137" x2="108" y2="148" stroke="#6A6380" stroke-width="5" stroke-linecap="round"/>')
    cur = '|' if int(lt * 3) % 2 == 0 and lt < 1.5 else ''
    inner.append(T(126, 140, shown + cur, 'HMontBold', 36, '#2A2436', 'start'))
    rk = pop(lt, 1.4, 0.4)
    res = [('Maple Street Bakery', 'example', True), ('Oak Lane Bakery', 'example', False), ('Sweet Crumb Cafe', 'example', False)]
    for i, (name, sub, hi) in enumerate(res):
        yy = 210 + i * 150
        inner.append(f'<g opacity="{rk:.2f}"><rect x="40" y="{yy}" width="{pw-80}" height="126" rx="20" fill="{"#FFF1D6" if hi else "#F1EEF5"}"/>'
                     + T(70, yy + 56, name, 'HMontXB', 30, '#2A2436', 'start') + T(70, yy + 100, sub, 'HMontSemi', 30, '#7A738C', 'start') + '</g>')
        fits(name, 'HMontXB', 30, pw - 130, 'res')
    # tap ripple on first result
    tk = clamp((lt - 2.1) / 0.6)
    if 0 < tk < 1:
        inner.append(f'<circle cx="{pw-110}" cy="273" r="{14 + 40*tk:.1f}" fill="none" stroke="{PUMPKIN}" stroke-width="6" opacity="{1-tk:.2f}"/>')
    lk = pop(lt, 2.6, 0.3)
    if lk > 0:
        ang = (lt * 400) % 360
        inner.append(f'<g opacity="{lk:.2f}"><rect x="16" y="190" width="{pw-32}" height="{ph-206}" fill="#FBF9FD"/>'
                     f'<g transform="translate({pw/2},{ph/2}) rotate({ang:.0f})"><circle r="52" fill="none" stroke="#E2DDEA" stroke-width="12"/>'
                     f'<path d="M0,-52 A52,52 0 0 1 52,0" stroke="{PUMPKIN}" stroke-width="12" fill="none" stroke-linecap="round"/></g>'
                     + T(pw / 2, ph / 2 + 120, 'Opening...', 'HMontBold', 34, '#5E5870') + '</g>')
    g.append(big_phone(520, 540, pw, ph, ''.join(inner)))
    g.append(caption(['She needs a cake by tomorrow,', 'so she opens *your site*.'], lt))
    return ''.join(g)

def scene3(lt, t):
    g = []
    # shake on the hit
    sh = 6 * math.sin(lt * 60) * clamp(1 - lt / 0.6) if lt < 0.6 else 0
    g.append(f'<g transform="translate({sh:.1f},0)">' + addr_bar(70, 540, 940, False, lt) + '</g>')
    g.append(customer(300, 1400, 0.95, 'shock', t, 'shock'))
    # big pulsing warning sign
    pul = 1 + 0.06 * math.sin(lt * 8)
    k = pop(lt, 0.3, 0.35)
    g.append(f'<g opacity="{k:.2f}" transform="translate(760,1040) scale({pul*k:.3f})">'
             f'<circle r="190" fill="{BLOOD}" opacity="0.18"/>'
             f'<path d="M0,-150 L150,110 L-150,110 Z" fill="{BLOOD}" stroke="{BLOOD}" stroke-width="30" stroke-linejoin="round"/>'
             f'<rect x="-14" y="-70" width="28" height="110" rx="12" fill="#FFFFFF"/><circle cx="0" cy="76" r="17" fill="#FFFFFF"/></g>')
    g.append(caption(['Then her browser warns her:', '*Not secure.*'], lt))
    return ''.join(g)

def scene4(lt, t):
    g = []
    cx, cy, cw, chh = 90, 520, 900, 880
    g.append(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{chh}" rx="36" fill="#FBF9FD"/>')
    # back button pulsing
    bk = clamp(lt / 0.8)
    g.append(f'<circle cx="{cx+74}" cy="{cy+74}" r="{40 + 6*math.sin(lt*10)*(1-bk):.1f}" fill="#ECE8F2"/>'
             f'<path d="M{cx+88},{cy+52} L{cx+62},{cy+74} L{cx+88},{cy+96}" stroke="#2A2436" stroke-width="9" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    g.append(T(cx + 136, cy + 88, 'Back to results', 'HMontXB', 40, '#2A2436', 'start'))
    res = [('Maple Street Bakery', 'Not secure', 'bad'), ('Oak Lane Bakery', 'example', 'pick'), ('Sweet Crumb Cafe', 'example', 'meh')]
    for i, (name, sub, kind) in enumerate(res):
        yy = cy + 160 + i * 170
        k = pop(lt, 0.2 + i * 0.15, 0.3)
        fill = '#FDE3E4' if kind == 'bad' else ('#E6F2EC' if kind == 'pick' else '#F1EEF5')
        g.append(f'<g opacity="{k:.2f}"><rect x="{cx+40}" y="{yy}" width="{cw-80}" height="140" rx="24" fill="{fill}"/>')
        g.append(T(cx + 80, yy + 62, name, 'HMontXB', 40, '#2A2436' if kind != 'bad' else '#9A8F9E', 'start'))
        if kind == 'bad':
            g.append(warn_icon(cx + 96, yy + 100, 0.75, BLOOD) + T(cx + 124, yy + 112, sub, 'HMontBold', 32, '#B3262B', 'start'))
            g.append(f'<path d="M{cx+cw-130},{yy+46} l48,48 M{cx+cw-82},{yy+46} l-48,48" stroke="{BLOOD}" stroke-width="10" stroke-linecap="round"/>')
        else:
            g.append(T(cx + 80, yy + 108, sub, 'HMontSemi', 32, '#7A738C', 'start'))
        g.append('</g>')
    # tap on Oak Lane
    tk = clamp((lt - 1.0) / 0.6)
    if 0 < tk < 1:
        g.append(f'<circle cx="{cx+cw-130}" cy="{cy+160+170+70}" r="{16 + 46*tk:.1f}" fill="none" stroke="{GREEN}" stroke-width="7" opacity="{1-tk:.2f}"/>')
    # Oak Lane opens with a padlock
    ok = pop(lt, 1.5, 0.4)
    g.append(f'<g opacity="{ok:.2f}" transform="translate(0,{30*(1-ok):.1f})">' + addr_bar(cx + 40, cy + 690, cw - 80, True, lt, 'oaklanebakery.com', 1.0) + '</g>')
    g.append(caption(['She taps back and goes with', 'the *next bakery* instead.'], lt))
    return ''.join(g)

def frame_portrait(x, y, w, h, inner, plaque, lt, at):
    k = pop(lt, at, 0.4)
    g = [f'<g opacity="{k:.2f}" transform="translate({x},{y + 20*(1-k):.1f})">',
         f'<rect x="0" y="0" width="{w}" height="{h}" rx="12" fill="#B8862E"/>',
         f'<rect x="10" y="10" width="{w-20}" height="{h-20}" rx="8" fill="none" stroke="#E7BE62" stroke-width="5"/>',
         f'<rect x="30" y="30" width="{w-60}" height="{h-60}" rx="6" fill="#EDE7DA"/>', inner,
         f'<rect x="20" y="{h+30}" width="{w-40}" height="76" rx="8" fill="#B8862E"/>',
         f'<rect x="28" y="{h+38}" width="{w-56}" height="60" rx="5" fill="none" stroke="#E7BE62" stroke-width="3"/>']
    fits(plaque, 'HElite', 30, w - 90, 'plaque')
    g.append(T(w / 2, h + 79, plaque, 'HElite', 30, '#2A1A08'))
    g.append('</g>')
    return ''.join(g)

def scene5(lt, t):
    g = []
    w, h = 410, 640
    # left: the ancient footer with cobweb + dangling spider (all inside the canvas)
    sy = 150 + 30 * math.sin(t * 2)
    left = (f'<path d="M30,30 L130,30 Q100,60 30,130 Z" fill="none"/>'
            f'<path d="M30,30 L140,30 M30,30 L30,140 M30,30 L118,118 M30,30 L135,75 M30,30 L75,135" stroke="#9A93A6" stroke-width="2.5"/>'
            f'<path d="M30,70 Q52,64 58,58 Q64,52 70,30 M30,105 Q70,96 82,82 Q96,68 105,30" stroke="#9A93A6" stroke-width="2.5" fill="none"/>'
            f'<line x1="300" y1="30" x2="300" y2="{sy:.1f}" stroke="#6B6478" stroke-width="2.5"/>'
            f'<g transform="translate(300,{sy+14:.1f})"><ellipse rx="14" ry="16" fill="#2A2436"/>'
            + ''.join(f'<path d="M{sg*10},{dy} q{sg*14},-8 {sg*20},6" stroke="#2A2436" stroke-width="3" fill="none"/>' for sg in (-1, 1) for dy in (-6, 0, 6)) +
            '</g>'
            f'<rect x="50" y="400" width="{w-100}" height="180" rx="6" fill="#D8D0C2"/>'
            + T(w / 2, 470, 'Copyright', 'HMontBold', 34, '#6A604F') + T(w / 2, 540, '© 2014', 'HMontBlack', 64, '#4A4136'))
    g.append(frame_portrait(90, 540, w, h, left, 'THE ANCIENT FOOTER', lt, 0.1))
    # right: endless loading
    ang = (t * 300) % 360
    pct = 3 + int(clamp(lt / 3.0) * 1.9)
    right = (f'<g transform="translate({w/2},250) rotate({ang:.0f})"><circle r="70" fill="none" stroke="#D3CBBE" stroke-width="16"/>'
             f'<path d="M0,-70 A70,70 0 0 1 70,0" stroke="{PUMPKIN}" stroke-width="16" fill="none" stroke-linecap="round"/></g>'
             + T(w / 2, 410, 'Loading...', 'HMontXB', 40, '#4A4136') +
             f'<rect x="60" y="460" width="{w-120}" height="34" rx="17" fill="#D3CBBE"/>'
             f'<rect x="60" y="460" width="{(w-120)*pct/100:.1f}" height="34" rx="17" fill="{PUMPKIN}"/>'
             + T(w / 2, 552, f'{pct}%', 'HMontBlack', 40, '#4A4136'))
    g.append(frame_portrait(580, 540, w, h, right, 'THE ENDLESS LOAD', lt, 0.35))
    g.append(caption(['More scares: an *old footer*', 'and a page that *never loads*.'], lt))
    return ''.join(g)

def check_chip(x, y, w, label, icon, lt, at):
    k = pop(lt, at, 0.3)
    fits(label, 'HMontXB', 36, w - 110, 'chip')
    return (f'<g opacity="{k:.2f}" transform="translate({x + 30*(1-k):.1f},{y})"><rect x="0" y="0" width="{w}" height="78" rx="39" fill="#FBF9FD"/>'
            f'<circle cx="40" cy="39" r="26" fill="{GREEN}"/>{icon}'
            + T(84, 52, label, 'HMontXB', 36, '#1E3A2E', 'start') + '</g>')

def scene6(lt, t):
    g = []
    x0, y0, cw, chh = 390, 520, 610, 640
    g.append(f'<rect x="{x0}" y="{y0}" width="{cw}" height="{chh}" rx="34" fill="#FBF9FD"/>')
    g.append(addr_bar(x0 + 24, y0 + 24, cw - 48, True, lt, 'maplestreetbakery.com', 0.78))
    k = pop(lt, 0.25, 0.35)
    g.append(f'<g opacity="{k:.2f}">')
    g.append(f'<rect x="{x0+24}" y="{y0+130}" width="{cw-48}" height="250" rx="20" fill="#FFE9C9"/>')
    # cake
    cxk, cyk = x0 + cw - 140, y0 + 280
    g.append(f'<rect x="{cxk-62}" y="{cyk-10}" width="124" height="60" rx="10" fill="#E58FA8"/><rect x="{cxk-50}" y="{cyk-56}" width="100" height="48" rx="10" fill="#F6C6D3"/>'
             f'<path d="M{cxk-50},{cyk-40} q12,12 25,0 q12,12 25,0 q12,12 25,0 q12,12 25,0" stroke="#FFFFFF" stroke-width="6" fill="none"/>'
             f'<rect x="{cxk-3}" y="{cyk-86}" width="6" height="30" fill="#7AB8F5"/><ellipse cx="{cxk}" cy="{cyk-94 + 2*math.sin(t*12):.1f}" rx="6" ry="10" fill="{AMBER}"/>')
    g.append(T(x0 + 54, y0 + 214, 'Maple Street', 'HMontBlack', 42, '#4A2A12', 'start') + T(x0 + 54, y0 + 262, 'Bakery', 'HMontBlack', 42, '#4A2A12', 'start')
             + T(x0 + 54, y0 + 312, 'example', 'HMontSemi', 30, '#8A6A4A', 'start'))
    bp = 1 + 0.03 * math.sin(t * 6)
    g.append(f'<g transform="translate({x0 + cw/2},{y0 + 450}) scale({bp:.3f})"><rect x="-250" y="-46" width="500" height="92" rx="46" fill="{BLUE}"/>'
             + T(0, 14, 'Call to order', 'HMontXB', 40, '#FFFFFF') + '</g>')
    g.append(f'<line x1="{x0+24}" y1="{y0+540}" x2="{x0+cw-24}" y2="{y0+540}" stroke="#E2DDEA" stroke-width="3"/>')
    g.append(T(x0 + cw / 2, y0 + 594, '© 2026  ·  Updated this month', 'HMontBold', 30, '#6A6380'))
    fits('© 2026  ·  Updated this month', 'HMontBold', 30, cw - 60, 'foot')
    g.append('</g>')
    # checklist chips
    chk = '<path d="M27,39 l9,9 l17,-18" stroke="#FFFFFF" stroke-width="6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
    g.append(check_chip(x0, 1196, cw, 'Padlock (HTTPS)', chk, lt, 0.6))
    g.append(check_chip(x0, 1290, cw, 'Kept up to date', chk, lt, 0.8))
    # customer calling, happy, ringing arcs
    g.append(customer(200, 1400, 0.95, 'call', t, 'happy'))
    for i in range(3):
        ph = (lt * 1.6 + i / 3) % 1
        g.append(f'<path d="M{276 + ph*40:.1f},{846 - ph*30:.1f} a{24 + ph*30:.1f},{24 + ph*30:.1f} 0 0 1 0,{48 + ph*60:.1f}" stroke="{AMBER}" stroke-width="6" fill="none" opacity="{1-ph:.2f}" stroke-linecap="round"/>')
    g.append(caption(['Fix: a *secure site* with a padlock,', 'kept up to date. *She calls.*'], lt, 46))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = [f'<rect x="0" y="0" width="{W}" height="{H}" fill="{BLUE}"/>',
         moon(t, 820, 180, '#FFF6D8'), clouds(t, '#5E95E6', 0.6), bats(t, '#173E7A')]
    k = ease(lt / 0.5)
    lw = 720; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{470 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    fits('Is your website', 'HMontBlack', 80, 940, 'cta'); fits('scaring people off?', 'HMontBlack', 80, 940, 'cta')
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 870, 'Is your website', 'HMontBlack', 80, '#FFFFFF') + T(540, 966, 'scaring people off?', 'HMontBlack', 80, '#FFFFFF') + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,1120) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-300" y="-66" width="600" height="132" rx="66" fill="#0B2A5A" opacity="0.3" transform="translate(6,10)"/>'
             f'<rect x="-300" y="-66" width="600" height="132" rx="66" fill="{AMBER}"/>'
             + T(0, 18, 'Send me a DM', 'HMontXB', 54, '#14213D') + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1268, 'thirdhandai.com', 'HMontBold', 40, '#FFFFFF') + '</g>')
    g.append(bottom(t, dict(far='#2463C2', stone='#1F58B0', eng='#4D86D8', fence='#174A96', ground='#15448A', cat='#0F3670', fog='#DDEBFF')))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

DEFS = ('<defs><radialGradient id="mglow"><stop offset="0.45" stop-color="#FFF4C8" stop-opacity="0.45"/><stop offset="1" stop-color="#FFF4C8" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="vig" cx="0.5" cy="0.5" r="0.75"><stop offset="0.6" stop-color="#000000" stop-opacity="0"/><stop offset="1" stop-color="#000000" stop-opacity="0.55"/></radialGradient>'
        '</defs>')

def sky(i):
    a, b, c = SKY[i]
    return (f'<defs><linearGradient id="sky{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="0.6" stop-color="{b}"/><stop offset="1" stop-color="{c}"/></linearGradient></defs>'
            f'<rect x="0" y="0" width="{W}" height="{H}" fill="url(#sky{i})"/>')

def world_top(t, i):
    dawn = i == 5
    return (moon(t, 820, 180, '#FFE9B8' if dawn else MOON) + clouds(t, '#6C4F86' if dawn else '#3A2C55', 0.8) + bolt(t) + bats(t))

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
    if i < 6:
        if prev is not None: parts.append(sky(prev))
        parts.append(f'<g opacity="{a:.3f}">{sky(i)}</g>')
        parts.append(world_top(t, i))
        parts.append(bottom(t))
        if prev is not None:
            parts.append(f'<g opacity="{1-a:.3f}">{tag(TAGS[prev], t - SCENES[prev][0])}{SCENE_FN[prev](t - SCENES[prev][0], t)}</g>')
        parts.append(f'<g opacity="{a:.3f}">{tag(TAGS[i], t - s)}{SCENE_FN[i](t - s, t)}</g>')
        # film look: vignette, flicker, lightning
        fl = 0.05 + 0.04 * (0.5 + 0.5 * math.sin(t * 37) * math.sin(t * 13))
        parts.append(f'<rect width="{W}" height="{H}" fill="url(#vig)"/><rect width="{W}" height="{H}" fill="#000000" opacity="{fl:.3f}"/>')
        fa = flash_amount(t)
        if fa > 0: parts.append(f'<rect width="{W}" height="{H}" fill="#E8E4FF" opacity="{fa*0.45:.3f}"/>')
    else:
        parts.append(sky(5)); parts.append(world_top(t, 5)); parts.append(bottom(t))
        parts.append(f'<g opacity="{1-a:.3f}">{tag(TAGS[5], t - SCENES[5][0])}{scene6(t - SCENES[5][0], t)}</g>')
        parts.append(f'<g opacity="{a:.3f}">{scene7(t - s, t)}</g>')
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    out = os.path.join(FRAMEDIR, f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return n

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        outdir = sys.argv[2]
        for tt in [float(x) for x in sys.argv[3:]]:
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=frame_svg(tt).encode(), check=True)
        sys.exit()
    os.makedirs(FRAMEDIR, exist_ok=True)
    N = int(round(DUR * FPS))
    with Pool(os.cpu_count() or 4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
