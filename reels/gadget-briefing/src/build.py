#!/usr/bin/env python3
"""Third Hand AI reel: "Gadget Briefing" (spy gadget lab).
A lab quartermaster briefs the viewer (the business owner, 'agent') on three phone gadgets for a website:
a tap-to-call number up top, a tap-for-directions address, and a sticky Book now button.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (XMont*, XOps, XType, XTypeB)."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people import figure, QUARTER, CUSTOMER, _shade as shade

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#1B1F33'; NAVY = '#14232B'; PANEL = '#1D303A'; PANEL2 = '#24404C'
BLUE = '#2A73D9'; BLUED = '#1450A8'; GREEN = '#1A845C'; GREENL = '#2BBF7F'; MINT = '#7FE0C0'
YEL = '#FFC72C'; RED = '#E63946'; REDD = '#B8262F'; MANILA = '#F1DDA8'; MANILA2 = '#E2C680'
WHITE = '#FFFFFF'; GREY = '#5F6472'; LGREY = '#9AA0AE'; PALE = '#F4F3F1'; STEEL = '#8E99A8'

SCENES = [(i * 3.4, (i + 1) * 3.4) for i in range(7)]
DUR = SCENES[-1][1]
FADE = 0.35
TOP_H = 300
FLOOR_Y = 1404          # characters' feet
BAND_TOP = 1452

WALLS = ['#D7EEEC', '#F6E9CC', '#E8F0FC', '#E6F2EC', '#ECE8FA', '#FCE9E3', BLUE]
CAPTIONS = [
    ('Turn *phone visitors* into customers.', 'target'),
    ('She found you. Now she has to *copy your number.*', 'copy'),
    ('Gadget 1: a *tap-to-call* number up top.', 'call'),
    ('Gadget 2: *tap your address,* get directions.', 'pin'),
    ('Gadget 3: a *Book now* button that sticks.', 'tap'),
    ('Mission complete: *one tap* and she calls.', 'check'),
    None,
]
SUBTITLES = ['MISSION', 'THE PROBLEM', 'GADGET 01', 'GADGET 02', 'GADGET 03', 'DEBRIEF', 'YOUR MOVE']
BIZ = 'Maple St. Auto'

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def back(x):
    x = clamp(x); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def fit(text, font, size, maxw, floor=30):
    while tw(text, font, size) > maxw and size > floor: size -= 1
    assert tw(text, font, size) <= maxw, (text, size, tw(text, font, size), maxw)
    return size

def popg(inner, cx, cy, k):
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k*2):.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

# ---------------- icons (about 48x48, centred) ----------------
PHONE_D = 'M6.6 10.8c1.4 2.8 3.8 5.1 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1-9.4 0-17-7.6-17-17 0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.3.2 2.5.6 3.6.1.3 0 .7-.2 1z'
PIN_D = 'M12 2C8.1 2 5 5.1 5 9c0 5.2 7 13 7 13s7-7.8 7-13c0-3.9-3.1-7-7-7zm0 9.5a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5z'

def icon(kind, x, y, s=1.0, c=WHITE, rot=0):
    g = f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot}) scale({s:.3f})">'
    if kind == 'call':
        g += f'<path d="{PHONE_D}" transform="translate(-24,-24) scale(2)" fill="{c}"/>'
    elif kind == 'pin':
        g += f'<path d="{PIN_D}" transform="translate(-24,-25) scale(2)" fill="{c}" fill-rule="evenodd"/>'
    elif kind == 'target':
        g += (f'<circle r="20" fill="none" stroke="{c}" stroke-width="5"/><circle r="10" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<circle r="3.5" fill="{c}"/>')
    elif kind == 'copy':
        g += (f'<rect x="-18" y="-20" width="26" height="30" rx="4" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<rect x="-6" y="-8" width="26" height="30" rx="4" fill="{c}"/>')
    elif kind == 'tap':
        g += (f'<path d="M-4,22 L-14,4 Q-17,-1 -12,-3 Q-8,-4 -5,1 L-2,6 L-2,-18 Q-2,-23 3,-23 Q8,-23 8,-18 L8,-4 L16,-2 Q22,0 21,6 L19,22 Z" '
              f'fill="{c}"/>')
    elif kind == 'check':
        g += f'<path d="M-17,0 l11,12 l23,-24" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'x':
        g += f'<path d="M-12,-12 L12,12 M12,-12 L-12,12" stroke="{c}" stroke-width="6" stroke-linecap="round"/>'
    elif kind == 'car':
        g += (f'<path d="M-22,6 L-18,-6 Q-16,-12 -10,-12 L10,-12 Q16,-12 18,-6 L22,6 Z" fill="{c}"/>'
              f'<rect x="-24" y="4" width="48" height="12" rx="4" fill="{c}"/>'
              f'<circle cx="-13" cy="17" r="5" fill="{INK}"/><circle cx="13" cy="17" r="5" fill="{INK}"/>')
    elif kind == 'cal':
        g += (f'<rect x="-20" y="-16" width="40" height="36" rx="5" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M-20,-4 H20 M-10,-22 V-12 M10,-22 V-12" stroke="{c}" stroke-width="5" stroke-linecap="round"/>')
    elif kind == 'menu':
        g += ''.join(f'<rect x="-16" y="{yy-3}" width="32" height="6" rx="3" fill="{c}"/>' for yy in (-10, 0, 10))
    return g + '</g>'

# ---------------- top band: gadget lab console ----------------
TICKER = '  //  TOP SECRET  //  EYES ONLY  //  MISSION: TURN PHONE VISITORS INTO CUSTOMERS  //  3 GADGETS ISSUED  '

def top_band(t, i):
    g = [f'<rect x="0" y="0" width="{W}" height="{TOP_H}" fill="{NAVY}"/>',
         f'<rect x="16" y="14" width="{W-32}" height="{TOP_H-28}" rx="20" fill="{PANEL}" stroke="#0C161C" stroke-width="4"/>']
    # radar scope
    cx, cy, r = 118, 134, 88
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#0E2A22" stroke="{STEEL}" stroke-width="6"/>')
    g.append(f'<clipPath id="radar"><circle cx="{cx}" cy="{cy}" r="{r-4}"/></clipPath>')
    inner = [f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="none" stroke="#1F5C47" stroke-width="2"/>' for rr in (28, 56)]
    inner.append(f'<path d="M{cx-r},{cy} H{cx+r} M{cx},{cy-r} V{cy+r}" stroke="#1F5C47" stroke-width="2"/>')
    ang = (t * 140) % 360
    for k in range(12):
        a0 = math.radians(ang - k * 4); a1 = math.radians(ang - (k + 1) * 4)
        inner.append(f'<path d="M{cx},{cy} L{cx+90*math.cos(a0):.1f},{cy+90*math.sin(a0):.1f} L{cx+90*math.cos(a1):.1f},{cy+90*math.sin(a1):.1f} Z" '
                     f'fill="{GREENL}" opacity="{0.55*(1-k/12):.3f}"/>')
    for bx, by, ba in ((40, -30, 300), (-36, 44, 140), (22, 48, 60)):
        since = (ang - ba) % 360
        op = clamp(1 - since / 300)
        inner.append(f'<circle cx="{cx+bx}" cy="{cy+by}" r="7" fill="{MINT}" opacity="{op:.3f}"/>')
    g.append(f'<g clip-path="url(#radar)">{"".join(inner)}</g>')
    # title + briefing number
    g.append(T(236, 108, 'GADGET LAB', 'XOps', 66, YEL, 'start', 'letter-spacing="2"'))
    sub = f'BRIEF {i+1:02d}/07 · {SUBTITLES[i]}'
    g.append(T(238, 164, sub, 'XTypeB', fit(sub, 'XTypeB', 34, 530), WHITE, 'start'))
    # TOP SECRET plate with blinking lamp (everything inside the plate)
    px, py, pw, ph = 800, 48, 244, 136
    g.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{REDD}" stroke="#0C161C" stroke-width="4"/>')
    g.append(f'<rect x="{px+10}" y="{py+10}" width="{pw-20}" height="{ph-20}" rx="9" fill="none" stroke="#FFD1D4" stroke-width="3"/>')
    on = (t % 0.9) < 0.45
    g.append(f'<circle cx="{px+pw/2}" cy="{py+42}" r="16" fill="{"#FF6B6B" if on else "#6E1B22"}" stroke="#FFD1D4" stroke-width="3"/>')
    if on: g.append(f'<circle cx="{px+pw/2}" cy="{py+42}" r="9" fill="#FFE3E3"/>')
    g.append(T(px + pw / 2, py + 106, 'TOP SECRET', 'XOps', fit('TOP SECRET', 'XOps', 34, pw - 40), WHITE))
    # ticker strip
    g.append('<clipPath id="tick"><rect x="36" y="232" width="1008" height="44" rx="10"/></clipPath>')
    g.append(f'<rect x="36" y="232" width="1008" height="44" rx="10" fill="#0C161C"/>')
    tl = tw(TICKER, 'XTypeB', 30)
    off = -(t * 100) % tl
    g.append('<g clip-path="url(#tick)">' + ''.join(T(36 + off + k * tl, 264, TICKER, 'XTypeB', 30, MINT, 'start', 'xml:space="preserve"') for k in (-1, 0, 1)) + '</g>')
    return ''.join(g)

# ---------------- bottom band: gadget conveyor + control panel ----------------
def belt_item(kind, x, y):
    """small gadget resting on the belt (bottom at y)"""
    if kind == 'phone':
        return (f'<rect x="{x-30}" y="{y-104}" width="60" height="104" rx="12" fill="{INK}"/>'
                f'<rect x="{x-24}" y="{y-96}" width="48" height="84" rx="7" fill="#7FD0FF"/>'
                f'<rect x="{x-17}" y="{y-34}" width="34" height="14" rx="7" fill="{GREEN}"/>')
    if kind == 'pin':
        return (f'<ellipse cx="{x}" cy="{y-5}" rx="26" ry="5" fill="#000" opacity="0.25"/>'
                f'<path d="{PIN_D}" transform="translate({x-36},{y-112}) scale(3)" fill="{RED}" fill-rule="evenodd"/>')
    if kind == 'button':
        return (f'<rect x="{x-44}" y="{y-34}" width="88" height="34" rx="8" fill="{STEEL}"/>'
                f'<path d="M{x-30},{y-34} V{y-58} A30,12 0 0 1 {x+30},{y-58} V{y-34} Z" fill="{REDD}"/>'
                f'<ellipse cx="{x}" cy="{y-58}" rx="30" ry="12" fill="{RED}"/>')
    if kind == 'case':
        return (f'<path d="M{x-16},{y-74} V{y-88} H{x+16} V{y-74}" stroke="{INK}" stroke-width="7" fill="none"/>'
                f'<rect x="{x-54}" y="{y-74}" width="108" height="74" rx="10" fill="#3B3F4C"/>'
                f'<rect x="{x-54}" y="{y-46}" width="108" height="6" fill="#55596A"/>'
                f'<rect x="{x-10}" y="{y-52}" width="20" height="18" rx="3" fill="{YEL}"/>')
    if kind == 'glass':
        return (f'<circle cx="{x-6}" cy="{y-62}" r="28" fill="#CDEBFA" stroke="{INK}" stroke-width="8"/>'
                f'<path d="M{x+14},{y-42} L{x+40},{y-6}" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>')
    return ''

def bottom_band(t):
    g = []
    g.append(f'<rect x="0" y="{BAND_TOP}" width="{W}" height="{H-BAND_TOP}" fill="#25313B"/>')
    g.append(f'<rect x="0" y="{BAND_TOP}" width="{W}" height="16" fill="{STEEL}"/>')
    # items riding on the belt (the belt top is at y=1606)
    belt_top = 1606
    kinds = ['phone', 'pin', 'button', 'case', 'glass', 'pin']
    gap = 216; loop = gap * len(kinds)
    for k, kind in enumerate(kinds):
        x = (k * gap + t * 92) % loop - 108
        g.append(belt_item(kind, x, belt_top))
    # belt body with moving treads
    g.append(f'<rect x="-30" y="{belt_top}" width="{W+60}" height="40" rx="20" fill="#141A20"/>')
    g.append(f'<clipPath id="belt"><rect x="-30" y="{belt_top+6}" width="{W+60}" height="28"/></clipPath>')
    off = (t * 92) % 36
    g.append('<g clip-path="url(#belt)">' + ''.join(f'<rect x="{x:.1f}" y="{belt_top+10}" width="12" height="20" rx="3" fill="#39424E"/>' for x in [off - 36 + k * 36 for k in range(33)]) + '</g>')
    # rollers with turning spokes
    for k in range(7):
        rx = 90 + k * 150; ry = belt_top + 74
        g.append(f'<circle cx="{rx}" cy="{ry}" r="26" fill="#3A4652" stroke="{STEEL}" stroke-width="5"/>')
        a = t * 4.0
        spokes = ''.join(f'<line x1="{rx}" y1="{ry}" x2="{rx+17*math.cos(a+j*2.094):.1f}" y2="{ry+17*math.sin(a+j*2.094):.1f}" stroke="{STEEL}" stroke-width="5" stroke-linecap="round"/>' for j in range(3))
        g.append(spokes + f'<circle cx="{rx}" cy="{ry}" r="5" fill="{YEL}"/>')
    # control panel
    py = 1738
    g.append(f'<rect x="24" y="{py}" width="{W-48}" height="134" rx="16" fill="#1A232B" stroke="#0C161C" stroke-width="4"/>')
    # chaser lights
    for k in range(8):
        lx = 70 + k * 52
        on = int(t * 9 - k) % 8 in (0, 1)
        col = [GREENL, YEL, RED, MINT][k % 4]
        g.append(f'<circle cx="{lx}" cy="{py+40}" r="15" fill="{col if on else "#3A4652"}"/>')
    # sliders moving
    for k in range(4):
        sx = 72 + k * 104
        sy = py + 100
        g.append(f'<rect x="{sx-6}" y="{sy-12}" width="76" height="24" rx="6" fill="#0C161C"/>')
        kx = sx + 4 + 48 * (0.5 + 0.5 * math.sin(t * (1.3 + k * 0.4) + k))
        g.append(f'<rect x="{kx:.1f}" y="{sy-9}" width="12" height="18" rx="3" fill="{[YEL, MINT, WHITE, GREENL][k]}"/>')
    # oscilloscope
    ox, oy, ow, oh = 500, py + 18, 300, 98
    g.append(f'<rect x="{ox}" y="{oy}" width="{ow}" height="{oh}" rx="12" fill="#0E2A22" stroke="{STEEL}" stroke-width="4"/>')
    g.append(f'<clipPath id="osc"><rect x="{ox+6}" y="{oy+6}" width="{ow-12}" height="{oh-12}" rx="8"/></clipPath>')
    pts = ' L'.join(f'{ox+6+j*4:.1f},{oy+oh/2 + 26*math.sin(j*0.21 - t*7)*math.sin(j*0.03+t):.1f}' for j in range(75))
    g.append(f'<g clip-path="url(#osc)"><path d="M{ox+6},{oy+oh/2} H{ox+ow-6}" stroke="#1F5C47" stroke-width="2"/><path d="M{pts}" fill="none" stroke="{GREENL}" stroke-width="4"/></g>')
    # two dials
    for k, dx in enumerate((890, 990)):
        dy = py + 67
        g.append(f'<circle cx="{dx}" cy="{dy}" r="40" fill="#E9EDF2" stroke="{STEEL}" stroke-width="5"/>')
        a = math.radians(-200 + 110 * (0.5 + 0.5 * math.sin(t * (1.6 + k) + k * 2)) + 50)
        g.append(f'<line x1="{dx}" y1="{dy}" x2="{dx+28*math.cos(a):.1f}" y2="{dy+28*math.sin(a):.1f}" stroke="{RED}" stroke-width="5" stroke-linecap="round"/><circle cx="{dx}" cy="{dy}" r="6" fill="{INK}"/>')
    # hazard stripe at the very bottom
    hy = 1888
    g.append(f'<clipPath id="haz"><rect x="0" y="{hy}" width="{W}" height="{H-hy}"/></clipPath>')
    off = (t * 70) % 64
    stripes = ''.join(f'<path d="M{x:.1f},{H} L{x+32:.1f},{hy} L{x+64:.1f},{hy} L{x+32:.1f},{H} Z" fill="{YEL}"/>' for x in [off - 128 + k * 64 for k in range(21)])
    g.append(f'<rect x="0" y="{hy}" width="{W}" height="{H-hy}" fill="{INK}"/><g clip-path="url(#haz)">{stripes}</g>')
    return ''.join(g)

# ---------------- stage pieces ----------------
def stage_bg(i, t):
    wall = WALLS[i]
    g = [f'<rect x="0" y="{TOP_H}" width="{W}" height="{BAND_TOP-TOP_H}" fill="{wall}"/>']
    if i < 6:
        # faint blueprint grid on the wall
        gc = shade(wall, 0.94)
        g.append(''.join(f'<path d="M{x},540 V1340" stroke="{gc}" stroke-width="2"/>' for x in range(60, W, 120)))
        g.append(''.join(f'<path d="M0,{y} H{W}" stroke="{gc}" stroke-width="2"/>' for y in range(600, 1340, 120)))
        fl = shade(wall, 0.86)
        g.append(f'<rect x="0" y="1340" width="{W}" height="{BAND_TOP-1340}" fill="{fl}"/>')
        g.append(f'<path d="M0,1340 H{W}" stroke="{shade(wall,0.7)}" stroke-width="5"/>')
    return ''.join(g)

def caption(text, kind, i, lt):
    if not text: return ''
    k = pop(lt, 0.05, 0.4)
    x0, w = 40, 1000
    tab_y, body_y, body_h = 318, 362, 156
    parts = []; hl = False
    for p in text.split('*'):
        if p: parts.append((p, hl))
        hl = not hl
    words = [(wd, hlb) for seg, hlb in parts for wd in seg.split(' ') if wd]
    maxw = 790
    def wrap(sz):
        lines = [[]]; cur = 0
        for wd, hlb in words:
            ww = tw(wd + ' ', 'XMontXB', sz)
            if cur + ww - tw(' ', 'XMontXB', sz) > maxw and lines[-1]:
                lines.append([]); cur = 0
            lines[-1].append((wd, hlb)); cur += ww
        return lines
    size = 46
    lines = wrap(size)
    while len(lines) > 2: size -= 2; lines = wrap(size)
    if len(lines) == 2:  # balance the two lines so no word is left alone
        best = None
        for cut in range(1, len(words)):
            a, b = words[:cut], words[cut:]
            wa = tw(' '.join(w for w, _ in a), 'XMontXB', size); wb = tw(' '.join(w for w, _ in b), 'XMontXB', size)
            if max(wa, wb) <= maxw and (best is None or max(wa, wb) < best[0]): best = (max(wa, wb), [a, b])
        if best: lines = best[1]
    for ln in lines:
        assert tw(' '.join(w for w, _ in ln), 'XMontXB', size) <= maxw
    folder = (f'M{x0},{body_y+18} Q{x0},{body_y} {x0+18},{body_y} L{x0+20},{body_y} L{x0+20},{tab_y+16} Q{x0+20},{tab_y} {x0+36},{tab_y} '
              f'L{x0+236},{tab_y} Q{x0+252},{tab_y} {x0+256},{tab_y+12} L{x0+266},{body_y} L{x0+w-18},{body_y} Q{x0+w},{body_y} {x0+w},{body_y+18} '
              f'L{x0+w},{body_y+body_h-18} Q{x0+w},{body_y+body_h} {x0+w-18},{body_y+body_h} L{x0+18},{body_y+body_h} Q{x0},{body_y+body_h} {x0},{body_y+body_h-18} Z')
    inner = [f'<path d="{folder}" fill="{MANILA}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>',
             T(x0 + 138, tab_y + 34, f'FILE {i+1:02d}', 'XTypeB', 30, INK)]
    # red seal on the right holding the icon
    sx, sy = x0 + w - 86, body_y + body_h / 2
    inner.append(f'<circle cx="{sx}" cy="{sy}" r="56" fill="{RED}"/><circle cx="{sx}" cy="{sy}" r="47" fill="none" stroke="#FFD1D4" stroke-width="3" stroke-dasharray="7 6"/>')
    inner.append(icon(kind, sx, sy, 1.2, WHITE))
    lh = size * 1.22
    ty = body_y + body_h / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for li, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{REDD if hlb else INK}">{esc(wd)} </tspan>' for wd, hlb in ln)
        inner.append(f'<text x="{x0+40}" y="{ty+li*lh:.1f}" font-family="XMontXB" font-size="{size}" text-anchor="start" xml:space="preserve">{spans}</text>')
    dy = (1 - ease(k)) * -30
    return f'<g opacity="{clamp(k*1.5):.3f}" transform="translate(0,{dy:.1f})">{"".join(inner)}</g>'

def sparkle(x, y, r, t, ph=0, c=YEL):
    k = 0.6 + 0.4 * math.sin(t * 4 + ph)
    rr = r * k
    return f'<path d="M{x},{y-rr:.1f} Q{x},{y} {x+rr:.1f},{y} Q{x},{y} {x},{y+rr:.1f} Q{x},{y} {x-rr:.1f},{y} Q{x},{y} {x},{y-rr:.1f} Z" fill="{c}"/>'

def phone_frame(x, y, w, h, screen, sid):
    """phone body; screen(sw, sh) returns local svg for the screen (0,0 = screen top-left), clipped."""
    sw, sh = w - 32, h - 32
    g = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="54" fill="{INK}"/>',
         f'<rect x="{x+4}" y="{y+4}" width="{w-8}" height="{h-8}" rx="50" fill="none" stroke="#3A4155" stroke-width="3"/>',
         f'<clipPath id="scr{sid}"><rect x="0" y="0" width="{sw}" height="{sh}" rx="38"/></clipPath>',
         f'<g transform="translate({x+16},{y+16})"><g clip-path="url(#scr{sid})"><rect width="{sw}" height="{sh}" fill="{WHITE}"/>{screen(sw, sh)}</g></g>',
         f'<rect x="{x+w/2-50}" y="{y+30}" width="100" height="30" rx="15" fill="{INK}"/>']
    return ''.join(g)

def site_header(sw, title_y=76):
    return (f'<rect x="0" y="0" width="{sw}" height="{title_y+40}" fill="{GREEN}"/>' +
            icon('car', 50, title_y - 2, 1.0, WHITE) +
            T(88, title_y + 12, BIZ, 'XMontXB', fit(BIZ, 'XMontXB', 32, sw - 170), WHITE, 'start') +
            icon('menu', sw - 44, title_y, 1.0, WHITE))

def pedestal(cx, label, t, w=330):
    y0 = 1352
    g = (f'<path d="M{cx-w/2},{FLOOR_Y} L{cx-w/2+22},{y0} L{cx+w/2-22},{y0} L{cx+w/2},{FLOOR_Y} Z" fill="#2E3A46"/>'
         f'<rect x="{cx-w/2+36}" y="{y0+8}" width="{w-72}" height="40" rx="8" fill="#1A232B"/>')
    g += T(cx, y0 + 40, label, 'XOps', fit(label, 'XOps', 32, w - 100), YEL)
    return g

def fingertip(x, y, k):
    """tap ripple centred at x,y (k: 0..1 progress)"""
    if k <= 0 or k >= 1: return ''
    r = 6 + 16 * k
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{WHITE}" opacity="{0.55*(1-k):.3f}"/><circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{WHITE}" opacity="{0.8*(1-k):.3f}"/>'

def gray_lines(x, y, widths, sw_col='#DCE1E8'):
    return ''.join(f'<rect x="{x}" y="{y + k*34}" width="{w_}" height="18" rx="9" fill="{sw_col}"/>' for k, w_ in enumerate(widths))

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    # big title
    k = pop(lt, 0.1, 0.45)
    title = (T(540, 640, 'MISSION', 'XOps', 116, INK) + T(540, 640, 'MISSION', 'XOps', 116, RED, 'middle', 'transform="translate(-5,-5)"') +
             T(540, 770, 'BRIEFING', 'XOps', 116, INK) + T(540, 770, 'BRIEFING', 'XOps', 116, BLUE, 'middle', 'transform="translate(-5,-5)"'))
    g.append(popg(title, 540, 700, k))
    # dossier folder (left)
    k2 = pop(lt, 0.4, 0.45)
    dx, dy, dw, dh = 70, 850, 560, 470
    d = [f'<path d="M{dx},{dy+30} Q{dx},{dy} {dx+30},{dy} L{dx+190},{dy} L{dx+214},{dy+34} L{dx+dw-30},{dy+34} Q{dx+dw},{dy+34} {dx+dw},{dy+64} L{dx+dw},{dy+dh-24} Q{dx+dw},{dy+dh} {dx+dw-24},{dy+dh} L{dx+24},{dy+dh} Q{dx},{dy+dh} {dx},{dy+dh-24} Z" fill="{MANILA2}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>',
         f'<rect x="{dx+24}" y="{dy+56}" width="{dw-48}" height="{dh-80}" rx="10" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>']
    # stamp
    sx, sy = dx + dw / 2, dy + 120
    d.append(f'<g transform="rotate(-6,{sx},{sy})"><rect x="{sx-200}" y="{sy-40}" width="400" height="80" rx="8" fill="none" stroke="{RED}" stroke-width="6"/>' +
             T(sx, sy + 18, 'TOP SECRET', 'XOps', fit('TOP SECRET', 'XOps', 50, 360), RED) + '</g>')
    rows = [('FOR:', 'Local businesses'), ('GOAL:', 'More calls'), ('GEAR:', '3 phone gadgets')]
    for r_, (a, b) in enumerate(rows):
        yy = dy + 222 + r_ * 66
        g_ = T(dx + 52, yy, a, 'XTypeB', 32, GREY, 'start') + T(dx + 168, yy, b, 'XTypeB', fit(b, 'XTypeB', 34, dw - 210), INK, 'start')
        d.append(f'<g opacity="{pop(lt, 0.8 + r_*0.25, 0.3):.3f}">{g_}</g>')
        d.append(f'<path d="M{dx+168},{yy+14} H{dx+dw-52}" stroke="#DCE1E8" stroke-width="3"/>')
    for j, (ic, col) in enumerate((('call', GREEN), ('pin', BLUE), ('cal', REDD))):
        ix = dx + dw / 2 - 90 + j * 90
        d.append(popg(f'<circle cx="{ix}" cy="{dy+408}" r="28" fill="{col}"/>' + icon(ic, ix, dy + 408, 0.62, WHITE), ix, dy + 408, pop(lt, 1.6 + j * 0.15, 0.3)))
    g.append(popg(''.join(d), dx + dw / 2, dy + dh / 2, k2))
    # quartermaster with a remote
    g.append(figure(910, FLOOR_Y, 0.98, QUARTER, 'present', t, 'happy', flip=True))
    g.append(sparkle(990, 880, 22, t)); g.append(sparkle(700, 880, 16, t, 2.2, RED))
    return ''.join(g)

def scene2(lt, t):
    g = []
    px, py, pw, ph = 70, 560, 450, 760
    scroll = ease_io((lt - 0.2) / 1.2) * 470
    def scr(sw, sh):
        s = [f'<g transform="translate(0,{-scroll:.1f})">', site_header(sw)]
        s.append(f'<rect x="24" y="146" width="{sw-48}" height="190" rx="16" fill="#E6F2EC"/>' + icon('car', sw / 2, 236, 2.4, GREEN))
        s.append(T(24, 384, 'Our services', 'XMontXB', 32, INK, 'start'))
        s.append(gray_lines(24, 408, [sw - 48, sw - 110, sw - 70, sw - 140, sw - 60, sw - 120]))
        s.append(T(24, 650, 'Reviews', 'XMontXB', 32, INK, 'start'))
        s.append(gray_lines(24, 674, [sw - 60, sw - 130, sw - 90]))
        # footer with plain-text number + address
        fy = 800
        s.append(f'<rect x="0" y="{fy}" width="{sw}" height="420" fill="#EEF0F3"/>')
        s.append(T(24, fy + 52, 'Call us:', 'XMontSemi', 30, GREY, 'start'))
        sel = pop(lt, 1.7, 0.25)
        nx, ny = 24, fy + 100
        num = '(352) 555-0147'
        nsz = fit(num, 'XMontBold', 34, sw - 60)
        if sel > 0:
            s.append(f'<rect x="{nx-6}" y="{ny-36}" width="{tw(num,"XMontBold",nsz)+12:.1f}" height="48" rx="4" fill="#9CC8F5" opacity="{sel:.3f}"/>')
        s.append(T(nx, ny, num, 'XMontBold', nsz, INK, 'start'))
        s.append(T(24, fy + 250, '214 Maple St.', 'XMontSemi', 30, GREY, 'start'))
        s.append('</g>')
        s.append(f'<rect x="0" y="0" width="{sw}" height="62" fill="{WHITE}"/>')
        # copy popup (fixed above the number once selected)
        k = pop(lt, 1.95, 0.3)
        if k > 0:
            by = fy + 100 - scroll + 34
            pop_ = (f'<rect x="24" y="{by:.1f}" width="300" height="68" rx="14" fill="{INK}"/>' +
                    T(98, by + 46, 'Copy', 'XMontBold', 30, WHITE) + f'<path d="M172,{by+14:.1f} V{by+54:.1f}" stroke="#4A5168" stroke-width="3"/>' +
                    T(248, by + 46, 'Paste', 'XMontBold', 30, '#7A8196'))
            s.append(popg(pop_, 174, by + 34, k))
        return ''.join(s)
    g.append(phone_frame(px, py, pw, ph, scr, 2))
    # customer, worried, with thought bubble
    g.append(figure(830, FLOOR_Y, 1.0, CUSTOMER, 'look2', t, 'worried'))
    k = pop(lt, 2.1, 0.35)
    bub = (f'<rect x="580" y="590" width="460" height="150" rx="75" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>' +
           T(810, 654, 'Copy, switch apps,', 'XMontBold', fit('Copy, switch apps,', 'XMontBold', 34, 380), INK) +
           T(810, 702, 'paste... ugh.', 'XMontBold', 34, INK) +
           f'<circle cx="770" cy="776" r="16" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>' +
           f'<circle cx="792" cy="820" r="9" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>')
    g.append(popg(bub, 810, 680, k))
    return ''.join(g)

def scene3(lt, t):
    g = []
    px, py, pw, ph = 548, 556, 440, 760
    tap_at = 1.0; call_at = 1.45
    def scr(sw, sh):
        s = []
        if lt < call_at + 0.2:
            s.append(site_header(sw))
            # tap-to-call bar, right under the header
            press = 1 - 0.05 * math.exp(-((lt - tap_at) / 0.08) ** 2)
            bx, by_, bw, bh = 20, 134, sw - 40, 84
            btn = (f'<rect x="{bx}" y="{by_}" width="{bw}" height="{bh}" rx="42" fill="{GREENL}"/>' +
                   icon('call', bx + 52, by_ + bh / 2, 0.95, WHITE) +
                   T(bx + 96, by_ + 54, 'Call 555-0147', 'XMontXB', fit('Call 555-0147', 'XMontXB', 30, 206), WHITE, 'start'))
            s.append(f'<g transform="translate({sw/2:.1f},{by_+bh/2:.1f}) scale({press:.3f}) translate({-sw/2:.1f},{-(by_+bh/2):.1f})">{btn}</g>')
            s.append(fingertip(bx + bw - 40, by_ + bh / 2, (lt - tap_at) / 0.45))
            s.append(f'<rect x="20" y="246" width="{sw-40}" height="170" rx="16" fill="#E6F2EC"/>' + icon('car', sw / 2, 330, 2.2, GREEN))
            s.append(T(20, 466, 'Our services', 'XMontXB', 32, INK, 'start'))
            s.append(gray_lines(20, 490, [sw - 40, sw - 100, sw - 70, sw - 130, sw - 50]))
        # calling screen slides up
        kc = ease((lt - call_at) / 0.35)
        if kc > 0:
            oy = (1 - kc) * sh
            c = [f'<rect x="0" y="{oy:.1f}" width="{sw}" height="{sh}" fill="#16302A"/>']
            c.append(T(sw / 2, oy + 170, 'Calling...', 'XMontSemi', 32, MINT))
            c.append(T(sw / 2, oy + 222, BIZ, 'XMontXB', fit(BIZ, 'XMontXB', 40, sw - 60), WHITE))
            pulse = 1 + 0.08 * math.sin(t * 6)
            c.append(f'<circle cx="{sw/2}" cy="{oy+380:.1f}" r="{78*pulse:.1f}" fill="{GREENL}" opacity="0.25"/>')
            c.append(f'<circle cx="{sw/2}" cy="{oy+380:.1f}" r="62" fill="{GREEN}"/>' + icon('car', sw / 2, oy + 378, 1.6, WHITE))
            for j in range(3):
                on = int((lt - call_at) * 4) % 3 == j
                c.append(f'<circle cx="{sw/2-30+j*30}" cy="{oy+500:.1f}" r="9" fill="{WHITE if on else "#4C6B62"}"/>')
            c.append(f'<circle cx="{sw/2}" cy="{oy+sh-110:.1f}" r="46" fill="{RED}"/>' + icon('call', sw / 2, oy + sh - 110, 1.0, WHITE, rot=135))
            s.append(''.join(c))
        return ''.join(s)
    g.append(phone_frame(px, py, pw, ph, scr, 3))
    g.append(pedestal(px + pw / 2, 'GADGET 01', t))
    # quartermaster pointing at it
    g.append(figure(250, FLOOR_Y, 0.98, QUARTER, 'present', t, 'happy'))
    # ringing waves beside the phone (in the gap to the right, clear of the phone)
    if lt > call_at + 0.2:
        for j in range(3):
            ph_ = (t * 1.6 + j / 3) % 1
            op = 0.8 * (1 - ph_)
            r = 18 + j * 0
            g.append(f'<path d="M{1006+ph_*30:.1f},{820-26-ph_*16:.1f} Q{1030+ph_*40:.1f},{820:.1f} {1006+ph_*30:.1f},{820+26+ph_*16:.1f}" stroke="{GREEN}" stroke-width="6" fill="none" stroke-linecap="round" opacity="{op:.3f}"/>')
    return ''.join(g)

def scene4(lt, t):
    g = []
    px, py, pw, ph = 92, 556, 440, 760
    tap_at = 0.95; map_at = 1.35
    def scr(sw, sh):
        s = [site_header(sw)]
        s.append(T(20, 186, 'Find us', 'XMontXB', 34, INK, 'start'))
        s.append(f'<rect x="20" y="214" width="{sw-40}" height="150" rx="16" fill="#E8F0FC"/>')
        s.append(icon('pin', 64, 266, 1.1, RED))
        s.append(T(100, 280, '214 Maple St.', 'XMontBold', 32, BLUED, 'start'))
        s.append(f'<path d="M100,290 H{100+tw("214 Maple St.","XMontBold",32):.1f}" stroke="{BLUED}" stroke-width="3"/>')
        s.append(T(100, 334, 'Gainesville, FL', 'XMontSemi', 30, GREY, 'start'))
        press = 1 - 0.05 * math.exp(-((lt - tap_at) / 0.08) ** 2)
        bx, by_, bw, bh = 20, 390, sw - 40, 84
        btn = (f'<rect x="{bx}" y="{by_}" width="{bw}" height="{bh}" rx="42" fill="{BLUE}"/>' +
               T(bx + 34, by_ + 54, 'Get directions', 'XMontXB', fit('Get directions', 'XMontXB', 32, 240), WHITE, 'start'))
        s.append(f'<g transform="translate({sw/2:.1f},{by_+bh/2:.1f}) scale({press:.3f}) translate({-sw/2:.1f},{-(by_+bh/2):.1f})">{btn}</g>')
        s.append(fingertip(bx + bw - 48, by_ + bh / 2, (lt - tap_at) / 0.45))
        s.append(T(20, 540, 'Hours', 'XMontXB', 32, INK, 'start'))
        s.append(gray_lines(20, 564, [sw - 120, sw - 80, sw - 150]))
        km = ease((lt - map_at) / 0.4)
        if km > 0:
            ox = (1 - km) * sw
            m = [f'<g transform="translate({ox:.1f},0)"><rect width="{sw}" height="{sh}" fill="#E4ECE3"/>']
            m.append(f'<rect x="230" y="112" width="140" height="120" rx="14" fill="#BFE3B4"/><rect x="20" y="268" width="80" height="100" rx="14" fill="#BFE3B4"/>')
            m.append(f'<rect x="232" y="400" width="150" height="80" rx="14" fill="#B9D9F2"/>')
            for xx in (110, 210, 330):
                m.append(f'<path d="M{xx},0 V{sh}" stroke="{WHITE}" stroke-width="22"/>')
            for yy in (90, 250, 380):
                m.append(f'<path d="M0,{yy} H{sw}" stroke="{WHITE}" stroke-width="22"/>')
            route = [(110, 450), (110, 380), (210, 380), (210, 250), (330, 250), (330, 172)]
            seg = [math.dist(route[j], route[j + 1]) for j in range(len(route) - 1)]
            total = sum(seg)
            kd = ease((lt - map_at - 0.3) / 0.9)
            d = 'M' + ' L'.join(f'{x},{y}' for x, y in route)
            m.append(f'<path d="{d}" stroke="{BLUE}" stroke-width="12" fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="{total:.1f}" stroke-dashoffset="{total*(1-kd):.1f}"/>')
            m.append(f'<circle cx="110" cy="450" r="16" fill="{BLUE}" stroke="{WHITE}" stroke-width="5"/>')
            kp = pop(lt, map_at + 1.1, 0.35)
            bounce = -10 * abs(math.sin(t * 5)) if kp >= 1 else 0
            m.append(popg(icon('pin', 330, 140 + bounce, 1.6, RED), 330, 172, kp))
            # bottom card
            cy_ = sh - 226
            m.append(f'<rect x="16" y="{cy_}" width="{sw-32}" height="210" rx="20" fill="{WHITE}"/>')
            m.append(T(40, cy_ + 50, 'Route ready', 'XMontXB', 32, INK, 'start'))
            m.append(T(40, cy_ + 92, BIZ, 'XMontSemi', fit(BIZ, 'XMontSemi', 30, sw - 90), GREY, 'start'))
            m.append(f'<rect x="36" y="{cy_+118}" width="{sw-72}" height="70" rx="35" fill="{GREEN}"/>' + T(sw / 2, cy_ + 164, 'Start', 'XMontXB', 32, WHITE))
            m.append('</g>')
            s.append(''.join(m))
        return ''.join(s)
    g.append(phone_frame(px, py, pw, ph, scr, 4))
    g.append(pedestal(px + pw / 2, 'GADGET 02', t))
    g.append(figure(830, FLOOR_Y, 0.98, QUARTER, 'present', t, 'happy', flip=True))
    g.append(sparkle(620, 640, 18, t, 1)); g.append(sparkle(1000, 700, 22, t, 3))
    return ''.join(g)

def scene5(lt, t):
    g = []
    px, py, pw, ph = 70, 556, 440, 760
    def scr(sw, sh):
        bar_h = 132
        scroll = (lt * 150) % 900  # content block repeats every 900px
        s = [f'<clipPath id="above5"><rect x="0" y="0" width="{sw}" height="{sh-bar_h}"/></clipPath><g clip-path="url(#above5)"><g transform="translate(0,{-scroll:.1f})">']
        items = [('Oil changes', [sw - 40, sw - 110, sw - 80]), ('Brakes', [sw - 70, sw - 130]), ('Tires', [sw - 50, sw - 120, sw - 90]),
                 ('Batteries', [sw - 90, sw - 60]), ('Detailing', [sw - 60, sw - 140, sw - 100])]
        for rep in range(2):
            o = rep * 900 + 90
            for j, (name, lines_) in enumerate(items):
                yy = o + j * 180
                s.append(T(20, yy, name, 'XMontXB', 32, INK, 'start'))
                s.append(gray_lines(20, yy + 24, lines_))
        s.append('</g></g>')
        s.append(f'<linearGradient id="fade5" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="0.55" stop-color="#FFFFFF"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>')
        s.append(f'<rect x="0" y="0" width="{sw}" height="120" fill="url(#fade5)"/>')
        # sticky bar
        s.append(f'<rect x="0" y="{sh-bar_h}" width="{sw}" height="{bar_h}" fill="{WHITE}"/><path d="M0,{sh-bar_h} H{sw}" stroke="#DCE1E8" stroke-width="3"/>')
        glow = 0.5 + 0.5 * math.sin(t * 5)
        s.append(f'<rect x="22" y="{sh-bar_h+20}" width="{sw-44}" height="84" rx="42" fill="{RED}"/>')
        s.append(f'<rect x="22" y="{sh-bar_h+20}" width="{sw-44}" height="84" rx="42" fill="none" stroke="{YEL}" stroke-width="5" opacity="{glow:.3f}"/>')
        s.append(icon('cal', 96, sh - bar_h + 62, 0.9, WHITE) + T(sw / 2 + 24, sh - bar_h + 74, 'Book now', 'XMontXB', 36, WHITE))
        return ''.join(s)
    g.append(phone_frame(px, py, pw, ph, scr, 5))
    g.append(pedestal(px + pw / 2, 'GADGET 03', t))
    # scroll arrows beside the phone (move up and down in their own lane)
    ax = 568
    for j in range(2):
        yy = 760 + j * 150 + 18 * math.sin(t * 4 + j)
        g.append(f'<path d="M{ax},{yy+22:.1f} L{ax+26},{yy-6:.1f} L{ax+52},{yy+22:.1f}" stroke="{BLUE}" stroke-width="9" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    # note card
    k = pop(lt, 0.5, 0.4)
    card = (f'<rect x="660" y="584" width="370" height="178" rx="18" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>' +
            T(845, 648, 'Stays put', 'XMontXB', 38, REDD) + T(845, 698, 'while she', 'XMontBold', 32, INK) + T(845, 738, 'scrolls.', 'XMontBold', 32, INK))
    g.append(popg(card, 845, 673, k))
    g.append(figure(880, FLOOR_Y, 0.94, QUARTER, 'present', t, 'happy', flip=True))
    return ''.join(g)

def scene6(lt, t):
    g = []
    # mission complete card (left)
    cx, cy, cw, ch = 60, 556, 520, 640
    k = pop(lt, 0.1, 0.4)
    card = [f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="24" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
            f'<rect x="{cx+20}" y="{cy+20}" width="{cw-40}" height="128" rx="14" fill="{GREEN}"/>',
            T(cx + cw / 2, cy + 76, 'MISSION', 'XOps', 48, WHITE), T(cx + cw / 2, cy + 128, 'COMPLETE', 'XOps', 48, YEL)]
    items = [('call', 'Tap-to-call', 'up top'), ('pin', 'Tap for', 'directions'), ('cal', 'Sticky', 'Book now')]
    for j, (ic, a, b) in enumerate(items):
        yy = cy + 200 + j * 140
        kk = pop(lt, 0.6 + j * 0.3, 0.3)
        row = (f'<rect x="{cx+24}" y="{yy}" width="{cw-48}" height="116" rx="16" fill="{["#E6F2EC", "#E8F0FC", "#FCE9E3"][j]}"/>' +
               f'<circle cx="{cx+86}" cy="{yy+58}" r="38" fill="{[GREEN, BLUE, RED][j]}"/>' + icon(ic, cx + 86, yy + 58, 0.95, WHITE) +
               T(cx + 144, yy + 50, a, 'XMontXB', 32, INK, 'start') + T(cx + 144, yy + 90, b, 'XMontBold', 30, GREY, 'start'))
        chk = f'<circle cx="{cx+cw-74}" cy="{yy+58}" r="30" fill="{GREENL}"/>' + icon('check', cx + cw - 74, yy + 58, 0.75, WHITE)
        card.append(f'<g opacity="{clamp(kk*2):.3f}">{row}</g>')
        card.append(popg(chk, cx + cw - 74, yy + 58, pop(lt, 0.8 + j * 0.3, 0.3)))
    g.append(popg(''.join(card), cx + cw / 2, cy + ch / 2, k))
    # customer on the call
    g.append(figure(840, FLOOR_Y, 1.0, CUSTOMER, 'phone2', t, 'happy'))
    k2 = pop(lt, 1.4, 0.35)
    bub = (f'<rect x="640" y="590" width="400" height="160" rx="30" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>' +
           f'<path d="M780,748 L800,800 L830,748" fill="{WHITE}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>' +
           f'<rect x="776" y="740" width="60" height="8" fill="{WHITE}"/>' +
           T(840, 656, 'Hi! Can you fit', 'XMontBold', 34, INK) + T(840, 704, 'me in Thursday?', 'XMontBold', 34, INK))
    g.append(popg(bub, 840, 680, k2))
    g.append(sparkle(620, 1240, 20, t)); g.append(sparkle(1020, 880, 18, t, 2))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    # soft rays
    ang = t * 6
    rays = ''.join(f'<path d="M540,860 L{540+1400*math.cos(math.radians(a)):.1f},{860+1400*math.sin(math.radians(a)):.1f} L{540+1400*math.cos(math.radians(a+9)):.1f},{860+1400*math.sin(math.radians(a+9)):.1f} Z" fill="#FFFFFF" opacity="0.06"/>' for a in [ang + k * 24 for k in range(15)])
    g.append(f'<clipPath id="cta"><rect x="0" y="{TOP_H}" width="{W}" height="{BAND_TOP-TOP_H}"/></clipPath><g clip-path="url(#cta)">{rays}</g>')
    lw = 580; lh = lw * 287 / 900
    k = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{k:.3f}"><image x="{540-lw/2}" y="370" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    k2 = pop(lt, 0.25, 0.4)
    s1 = fit('Want these gadgets', 'XMontBlack', 70, 960)
    g.append(f'<g opacity="{k2:.3f}">' + T(540, 660, 'Want these gadgets', 'XMontBlack', s1, WHITE) + T(540, 742, 'on your site?', 'XMontBlack', s1, YEL) + '</g>')
    sub = 'Websites built for the phone in their hand.'
    g.append(f'<g opacity="{k2:.3f}">' + T(540, 812, sub, 'XMontSemi', fit(sub, 'XMontSemi', 36, 940), WHITE) + '</g>')
    # open briefcase with the three gadgets
    k3 = pop(lt, 0.55, 0.45)
    bx, by, bw, bh = 260, 876, 560, 230
    case = [f'<path d="M{bx+220},{by} V{by-26} Q{bx+220},{by-40} {bx+234},{by-40} L{bx+326},{by-40} Q{bx+340},{by-40} {bx+340},{by-26} V{by}" stroke="{INK}" stroke-width="12" fill="none"/>',
            f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="22" fill="#3B3F4C" stroke="{INK}" stroke-width="5"/>',
            f'<rect x="{bx+22}" y="{by+22}" width="{bw-44}" height="{bh-44}" rx="14" fill="#C9302C"/>']
    for j, (ic, col) in enumerate((('call', GREEN), ('pin', BLUE), ('cal', REDD))):
        gx = bx + 120 + j * 160; gy = by + bh / 2
        bob = 5 * math.sin(t * 3 + j)
        case.append(f'<circle cx="{gx}" cy="{gy+bob:.1f}" r="58" fill="{WHITE}"/><circle cx="{gx}" cy="{gy+bob:.1f}" r="46" fill="{col}"/>' + icon(ic, gx, gy + bob, 1.1, WHITE))
    g.append(popg(''.join(case), 540, by + bh / 2, k3))
    k4 = pop(lt, 0.85, 0.4)
    pulse = 1 + 0.035 * math.sin(t * 5) * (lt > 1.3)
    btn = (f'<rect x="270" y="1170" width="540" height="110" rx="55" fill="{YEL}" stroke="{INK}" stroke-width="5"/>' +
           T(540, 1242, 'Send me a DM', 'XMontBlack', 48, INK))
    g.append(popg(f'<g transform="translate(540,1225) scale({pulse:.3f}) translate(-540,-1225)">{btn}</g>', 540, 1225, k4))
    k5 = pop(lt, 1.1, 0.4)
    g.append(f'<g opacity="{k5:.3f}">' + T(540, 1370, 'thirdhandai.com', 'XMontBold', 42, WHITE) + '</g>')
    g.append(sparkle(110, 560, 22, t)); g.append(sparkle(980, 520, 26, t, 1.7)); g.append(sparkle(990, 1340, 20, t, 3.3)); g.append(sparkle(90, 1300, 18, t, 5))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    lt = t - s
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    a = 1.0 if i == 0 else min(1.0, lt / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    if prev is not None:
        parts.append(stage_bg(prev, t))
        pc = caption(*CAPTIONS[prev], prev, 9) if CAPTIONS[prev] else ''
        parts.append(f'<g opacity="{1-a:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}{pc}</g>')
        parts.append(f'<g opacity="{a:.3f}">{stage_bg(i, t)}</g>')
    else:
        parts.append(stage_bg(i, t))
    parts.append(f'<g opacity="{a:.3f}">{SCENE_FN[i](lt, t)}</g>')
    if CAPTIONS[i]: parts.append(caption(*CAPTIONS[i], i, lt))
    parts.append(top_band(t, i))
    parts.append(bottom_band(t))
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    out = os.path.join(FRAMEDIR, f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return n

if __name__ == '__main__':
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
