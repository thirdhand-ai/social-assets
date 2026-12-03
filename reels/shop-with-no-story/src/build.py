#!/usr/bin/env python3
"""Third Hand AI reel: "The Shop With No Story" (fairy tale storybook, About pages).
One SVG per video frame -> rsvg-convert -> PNG frames -> ffmpeg."""
import math, base64, os, sys, subprocess, re
from multiprocessing import Pool
from PIL import ImageFont
from people import figure, COBBLER, SHOPPER, SHOPPER2, RIVAL

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMES = os.environ.get('FRAMES_DIR', os.path.join(HERE, 'frames'))

INK = '#3B2A1E'; PARCH = '#F5E9CF'; PARCH2 = '#EAD9B5'; GOLD = '#B8913A'; GOLD2 = '#D9B65E'
BLUE = '#2A73D9'; GREEN = '#1A845C'; ROSE = '#B2443A'; CREAM = '#FFF8E8'; WHITE = '#FFFFFF'
NAVY = '#14315F'; GREY = '#8A8378'; SKY = '#BFDDF0'

SCENES = [(0.0, 3.2), (3.2, 6.4), (6.4, 9.6), (9.6, 13.0), (13.0, 16.2), (16.2, 20.0), (20.0, 24.0)]
DUR = SCENES[-1][1]
TURN = 0.55  # page turn length

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x):
    x = clamp(x); return 1 - (1 - x) ** 3
def smooth(x):
    x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'

# ---------------- small drawings ----------------
def heart(x, y, s=1.0, fill=ROSE, op=1.0):
    return (f'<path d="M0,12 C-26,-6 -22,-28 -8,-28 C-2,-28 0,-22 0,-18 C0,-22 2,-28 8,-28 C22,-28 26,-6 0,12 Z" '
            f'transform="translate({x:.1f},{y:.1f}) scale({s:.2f})" fill="{fill}" opacity="{op:.2f}"/>')

def sparkle(x, y, L, color=GOLD2, op=1.0, sw=5):
    return (f'<path d="M{x-L:.1f},{y:.1f} Q{x},{y} {x},{y-L:.1f} Q{x},{y} {x+L:.1f},{y:.1f} Q{x},{y} {x},{y+L:.1f} Q{x},{y} {x-L:.1f},{y:.1f} Z" '
            f'fill="{color}" opacity="{op:.2f}"/>')

def cloud(x, y, s=1.0, fill=WHITE, op=1.0):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.2f})" opacity="{op:.2f}" fill="{fill}">'
            '<circle cx="-40" cy="6" r="30"/><circle cx="-4" cy="-14" r="40"/><circle cx="36" cy="0" r="32"/>'
            '<rect x="-70" y="6" width="140" height="30" rx="15"/></g>')

def sun(x, y, r, t, op=1.0):
    rays = ''.join(f'<path d="M-6,{-r-12} L0,{-r-38} L6,{-r-12} Z" fill="#F2B33D" transform="rotate({i*30 + t*12:.1f})"/>' for i in range(12))
    return f'<g transform="translate({x:.1f},{y:.1f})" opacity="{op:.2f}">{rays}<circle r="{r}" fill="#F7C85A" stroke="#E5A23A" stroke-width="4"/></g>'

def bird(x, y, t, s=1.0, color='#3E7FD8', op=1.0):
    f = math.sin(t * 14)
    wy = -22 * f
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.2f})" opacity="{op:.2f}">'
            f'<path d="M-4,-2 Q-18,{wy-6:.1f} -30,{wy:.1f} Q-16,{wy*0.4+4:.1f} -2,6 Z" fill="{color}"/>'
            f'<ellipse cx="0" cy="4" rx="22" ry="12" fill="{color}"/><ellipse cx="4" cy="8" rx="12" ry="6" fill="#F2B6A0"/>'
            f'<circle cx="18" cy="-2" r="9" fill="{color}"/><circle cx="21" cy="-4" r="2.4" fill="{INK}"/>'
            f'<path d="M26,-2 L34,0 L26,3 Z" fill="#E5A23A"/><path d="M-20,2 L-34,-4 L-32,8 Z" fill="{color}"/>'
            f'<path d="M4,-2 Q16,{wy-4:.1f} 26,{wy+2:.1f} Q14,{wy*0.4+4:.1f} 6,6 Z" fill="#5E9BEA"/></g>')

def sprig(x, y, t, flip=1, ph=0.0):
    """small leafy vine sprig that sways; local size about 110 x 120."""
    a = 4 * math.sin(t * 1.6 + ph)
    leaves = ''
    for k, (lx, ly, ang) in enumerate(((18, 26, -40), (40, 50, 30), (58, 74, -30), (76, 96, 40))):
        leaves += f'<ellipse cx="{lx}" cy="{ly}" rx="14" ry="7" fill="{GREEN if k % 2 else "#4E9A6C"}" transform="rotate({ang} {lx} {ly})"/>'
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({flip},1) rotate({a:.2f})">'
            f'<path d="M0,0 C20,30 40,50 90,110" stroke="#5B7B4A" stroke-width="4" fill="none" stroke-linecap="round"/>{leaves}'
            f'<circle cx="92" cy="112" r="9" fill="{ROSE}"/><circle cx="92" cy="112" r="4" fill="{GOLD2}"/></g>')

# ---------------- the book: page frame shared by all pages ----------------
PX0, PX1, PY0, PY1 = 44, 1030, 64, 1856          # paper
BX0, BX1, BY0, BY1 = 76, 1000, 96, 1824          # gold border
VX0, VX1, VY0, VY1 = 122, 958, 276, 1150         # illustration vignette
CX0, CX1, CY0, CY1 = 122, 958, 1180, 1518        # caption panel
SX0, SX1, SY0, SY1 = 122, 958, 1552, 1784        # bottom lane strip

def desk():
    g = [f'<rect x="0" y="0" width="{W}" height="{H}" fill="#3A2A1E"/>']
    for k in range(9):
        y = 40 + k * 230
        g.append(f'<path d="M0,{y} C300,{y+30} 700,{y-30} {W},{y+12}" stroke="#4A3626" stroke-width="10" fill="none" opacity="0.7"/>')
    # stacked page edges on the right and bottom
    for k in range(5):
        g.append(f'<rect x="{PX0+6+k*3}" y="{PY0+6+k*3}" width="{PX1-PX0}" height="{PY1-PY0}" rx="10" fill="{"#E3D2AE" if k % 2 else "#D6C29A"}"/>')
    return ''.join(g)

def paper(fill=PARCH, border=GOLD, spine=True):
    g = [f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" rx="10" fill="{fill}"/>']
    if spine:
        g.append(f'<rect x="{PX0}" y="{PY0}" width="70" height="{PY1-PY0}" rx="10" fill="url(#spine)"/>')
    g.append(f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" rx="10" fill="url(#vign)"/>')
    g.append(f'<rect x="{BX0}" y="{BY0}" width="{BX1-BX0}" height="{BY1-BY0}" rx="18" fill="none" stroke="{border}" stroke-width="6"/>')
    g.append(f'<rect x="{BX0+12}" y="{BY0+12}" width="{BX1-BX0-24}" height="{BY1-BY0-24}" rx="12" fill="none" stroke="{border}" stroke-width="2"/>')
    # corner dots (inside the inner line, not touching it)
    for cx, cy in ((BX0 + 30, BY0 + 30), (BX1 - 30, BY0 + 30), (BX0 + 30, BY1 - 30), (BX1 - 30, BY1 - 30)):
        g.append(f'<circle cx="{cx}" cy="{cy}" r="6" fill="{border}"/>')
    return ''.join(g)

def header(title, t, color=INK, ornament=GOLD):
    g = []
    tw_ = tw(title, 'SCinzel', 46)
    cx = 540
    g.append(T(cx, 238, esc(title), 'SCinzel', 46, color, extra='letter-spacing="2"'))
    # flourishes either side of the title
    lx = cx - tw_ / 2 - 30; rx = cx + tw_ / 2 + 30
    L = max(40, min(150, lx - 262))
    for sgn, x in ((-1, lx), (1, rx)):
        g.append(f'<path d="M{x},{222} q{sgn*L/4:.1f},-14 {sgn*L/2:.1f},0 t{sgn*L/2:.1f},0" stroke="{ornament}" stroke-width="4" fill="none" stroke-linecap="round"/>'
                 f'<circle cx="{x + sgn*(L+12):.1f}" cy="222" r="6" fill="{ornament}"/>')
    # swaying sprigs in the top corners
    g.append(f'<g transform="translate(124,124) scale(0.8) translate(-124,-124)">{sprig(124, 124, t, 1, 0.0)}</g>')
    g.append(f'<g transform="translate(956,124) scale(0.8) translate(-956,-124)">{sprig(956, 124, t, -1, 1.3)}</g>')
    # bluebird flying across above the title, fading at the ends
    span0, span1 = 270, 810
    u = (t * 0.22) % 1.0
    bx = lerp(span0, span1, u)
    by = 150 + 8 * math.sin(t * 3)
    op = smooth(u / 0.15) * smooth((1 - u) / 0.15)
    g.append(bird(bx, by, t, 0.9, op=op))
    return ''.join(g)

# ---- bottom lane strip: shadow-puppet townsfolk always walking under string lights ----
# all walkers share one speed and direction, evenly spaced, so they never touch each other
WALKERS = [  # phase (fraction of span), height, kind
    (0.0, 124, 'dress'), (0.2, 132, 'hat'), (0.4, 112, 'plain'), (0.6, 128, 'pony'), (0.8, 118, 'plain')]
WALK_SPEED = 62

def walker(x, yf, h, ph, kind, color, op):
    sw = math.sin(ph)
    hip = yf - h * 0.5; sh = yf - h * 0.8
    lw = h * 0.065; aw = h * 0.055
    def limb(x0_, y0_, ang, ln, w):
        r = math.radians(ang)
        return (f'<line x1="{x0_:.1f}" y1="{y0_:.1f}" x2="{x0_ + ln*math.sin(r):.1f}" y2="{y0_ + ln*math.cos(r):.1f}" '
                f'stroke="{color}" stroke-width="{w:.1f}" stroke-linecap="round"/>')
    # legs: an always-open V (front leg 2..22 deg forward, back leg 2..22 deg back, 24 deg apart at all times)
    fa = 12 + 10 * sw
    ba = -(12 - 10 * sw)
    g = [limb(x - h*0.03, hip, ba, h*0.5, lw), limb(x + h*0.03, hip, fa, h*0.5, lw)]
    # arms from the shoulder edges, always angled out past the body, swinging opposite the legs
    g.append(limb(x - h*0.095, sh + h*0.03, -(22 - 8 * sw), h*0.3, aw))
    g.append(limb(x + h*0.095, sh + h*0.03, 22 + 8 * sw, h*0.3, aw))
    if kind == 'dress':
        g.append(f'<path d="M{x-h*0.1:.1f},{sh:.1f} L{x+h*0.1:.1f},{sh:.1f} L{x+h*0.14:.1f},{yf-h*0.4:.1f} L{x-h*0.14:.1f},{yf-h*0.4:.1f} Z" fill="{color}"/>')
    else:
        g.append(f'<rect x="{x-h*0.1:.1f}" y="{sh-2:.1f}" width="{h*0.2:.1f}" height="{h*0.34:.1f}" rx="{h*0.06:.1f}" fill="{color}"/>')
    # neck + head
    hy = yf - h * 0.9
    g.append(f'<rect x="{x-h*0.03:.1f}" y="{hy:.1f}" width="{h*0.06:.1f}" height="{h*0.1:.1f}" fill="{color}"/>')
    g.append(f'<circle cx="{x:.1f}" cy="{hy:.1f}" r="{h*0.09:.1f}" fill="{color}"/>')
    if kind == 'hat':
        g.append(f'<rect x="{x-h*0.13:.1f}" y="{hy-h*0.085:.1f}" width="{h*0.26:.1f}" height="{h*0.03:.1f}" rx="2" fill="{color}"/>'
                 f'<rect x="{x-h*0.075:.1f}" y="{hy-h*0.18:.1f}" width="{h*0.15:.1f}" height="{h*0.11:.1f}" rx="2" fill="{color}"/>')
    if kind == 'pony':
        g.append(f'<ellipse cx="{x-h*0.11:.1f}" cy="{hy+h*0.02:.1f}" rx="{h*0.045:.1f}" ry="{h*0.08:.1f}" fill="{color}" '
                 f'transform="rotate({-18 + 6*sw:.1f} {x-h*0.07:.1f} {hy-h*0.04:.1f})"/>')
    return f'<g opacity="{op:.2f}">' + ''.join(g) + '</g>'

def string_lights(t, x0, x1, y0, dusk):
    # three swags of bulbs hanging from the strip's top edge, swaying gently, twinkling; all above head height
    g = []
    pts = [x0 - 10, x0 + 290, x0 + 560, x1 + 10]
    wire = '#5A4030'
    cols = ['#FFD36B', '#F7A8A0', '#A8D8F0', '#C8E6A0'] if not dusk else ['#FFE3A0', '#FFB8A8', '#BFE4FF', '#D8F0B0']
    k = 0
    for s in range(3):
        ax, bx = pts[s], pts[s + 1]
        ya = y0 + 18
        sag = 24 + 3 * math.sin(t * 1.4 + s * 1.7)
        # quadratic sag: midpoint control so the curve's lowest point is ya + sag
        cx = (ax + bx) / 2; cy = ya + 2 * sag
        g.append(f'<path d="M{ax:.1f},{ya:.1f} Q{cx:.1f},{cy:.1f} {bx:.1f},{ya:.1f}" fill="none" stroke="{wire}" stroke-width="3" opacity="0.8"/>')
        n = 6
        for i in range(1, n):
            u = i / n
            px = (1-u)**2*ax + 2*(1-u)*u*cx + u**2*bx
            py = (1-u)**2*ya + 2*(1-u)*u*cy + u**2*ya
            tw = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(t * 3.1 + k * 1.37))
            c = cols[k % 4]
            g.append(f'<circle cx="{px:.1f}" cy="{py+9:.1f}" r="13" fill="{c}" opacity="{0.28*tw:.2f}"/>'
                     f'<rect x="{px-2.5:.1f}" y="{py:.1f}" width="5" height="4" fill="{wire}"/>'
                     f'<ellipse cx="{px:.1f}" cy="{py+9:.1f}" rx="5.5" ry="7" fill="{c}" opacity="{0.5+0.5*tw:.2f}"/>')
            k += 1
    return ''.join(g)

def lane(t, frame=GOLD, dusk=False):
    x0, x1, y0, y1 = SX0, SX1, SY0, SY1
    g = [f'<defs><clipPath id="laneclip"><rect x="{x0+6}" y="{y0+6}" width="{x1-x0-12}" height="{y1-y0-12}" rx="22"/></clipPath>'
         f'<linearGradient id="lanesky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{"#F4B88A" if not dusk else "#7D6BB0"}"/><stop offset="1" stop-color="{"#F9DDB0" if not dusk else "#E9A77C"}"/></linearGradient></defs>']
    g.append(f'<g clip-path="url(#laneclip)"><rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" fill="url(#lanesky)"/>')
    # rooftops (static backdrop), kept low so the string lights hang in clear sky above them
    roof = '#C98F6A' if not dusk else '#9A6F8C'
    def R(dy):
        return y0 + 72 + (dy - 20) * 0.5
    pts = [(0,120),(60,70),(120,120),(150,120),(150,60),(200,30),(250,60),(250,120),(330,120),(390,80),(450,120),(520,120),
           (520,50),(580,20),(640,50),(640,120),(700,120),(760,70),(836,120)]
    d = 'M' + ' L'.join(f'{x0+px},{R(py):.1f}' for px, py in pts) + f' L{x1},{R(120):.1f} L{x1},{y1} L{x0},{y1} Z'
    g.append(f'<path d="{d}" fill="{roof}" opacity="0.55"/>')
    # cobbles
    g.append(f'<rect x="{x0}" y="{y1-58}" width="{x1-x0}" height="58" fill="#B79A78"/>')
    for row in range(2):
        for k in range(16):
            cxp = x0 + 30 + k * 54 + (27 if row else 0)
            g.append(f'<ellipse cx="{cxp}" cy="{y1-42+row*24}" rx="22" ry="8" fill="#9E8160"/>')
    g.append(string_lights(t, x0, x1, y0, dusk))
    # walkers
    yf = y1 - 30
    inner0, inner1 = x0 + 50, x1 - 50
    span = inner1 - inner0 + 200
    for k, (ph, h, kind) in enumerate(WALKERS):
        p = (t * WALK_SPEED + ph * span) % span
        x = inner0 - 100 + p
        u = (x - inner0) / (inner1 - inner0)
        op = smooth(u / 0.12) * smooth((1 - u) / 0.12)
        if op <= 0.01:
            continue
        hh = h * 0.8
        step = t * WALK_SPEED / (hh * 0.3) * 1.0 + k * 1.3
        g.append(walker(x, yf, hh, step, kind, '#3B2A1E', op * 0.92))
    g.append('</g>')
    g.append(f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="26" fill="none" stroke="{frame}" stroke-width="7"/>')
    return ''.join(g)

# ---- illustration vignette with arched top ----
ARCH = f'M{VX0},{VY1} V{VY0+150} Q{VX0},{VY0} 540,{VY0} Q{VX1},{VY0} {VX1},{VY0+150} V{VY1} Z'

def vignette(content, ring):
    return (f'<defs><clipPath id="arch"><path d="{ARCH}"/></clipPath></defs>'
            f'<g clip-path="url(#arch)">{content}</g>'
            f'<path d="{ARCH}" fill="none" stroke="{ring}" stroke-width="16" stroke-linejoin="round"/>'
            f'<path d="{ARCH}" fill="none" stroke="{GOLD2}" stroke-width="5" stroke-linejoin="round"/>')

# ---- caption panel with drop cap ----
def wrap(text, font, size, width):
    words = text.split(' '); lines = []; cur = ''
    for w_ in words:
        test = (cur + ' ' + w_).strip()
        if tw(test.replace('*', ''), font, size) <= width:
            cur = test
        else:
            lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines

def styled(line, base, hi):
    out = []; on = False
    for part in re.split(r'(\*)', line):
        if part == '*': on = not on; continue
        if part:
            out.append(f'<tspan fill="{hi if on else base}">{esc(part)}</tspan>')
    return ''.join(out)

def caption(text, lt, cap_bg, hi=ROSE):
    first, rest = text[0], text[1:]
    g = [f'<rect x="{CX0}" y="{CY0}" width="{CX1-CX0}" height="{CY1-CY0}" rx="22" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>']
    k = pop(lt, 0.15, 0.4)
    # drop cap block
    bs = 170; bx, by = CX0 + 34, CY0 + (CY1 - CY0 - bs) / 2
    g.append(f'<g opacity="{k:.2f}" transform="translate({bx+bs/2},{by+bs/2}) scale({0.85+0.15*k:.3f}) translate({-bs/2},{-bs/2})">'
             f'<rect x="0" y="0" width="{bs}" height="{bs}" rx="14" fill="{cap_bg}"/>'
             f'<rect x="10" y="10" width="{bs-20}" height="{bs-20}" rx="8" fill="none" stroke="{GOLD2}" stroke-width="3"/>'
             + T(bs / 2, bs / 2 + 44, esc(first), 'SCinzelB', 124, GOLD2) + '</g>')
    tx = bx + bs + 34
    width = CX1 - 40 - tx
    for size in (50, 47, 44):
        lines = wrap(rest, 'SFell', size, width)
        if len(lines) <= 3: break
    lh = int(size * 1.32)
    total = (len(lines) - 1) * lh
    y0 = CY0 + (CY1 - CY0 - total) / 2 + size * 0.3
    for j, ln in enumerate(lines):
        o = pop(lt, 0.3 + j * 0.25, 0.4)
        g.append(f'<g opacity="{o:.2f}" transform="translate({(1-o)*14:.1f},0)">'
                 f'<text xml:space="preserve" x="{tx}" y="{y0 + j*lh:.1f}" font-family="SFell" font-size="{size}" fill="{INK}">{styled(ln, INK, hi)}</text></g>')
    return ''.join(g)

# ---- illustration pieces ----
def ground_scene(t, sky=('#F6C9A0', '#FBE7C6'), hills=('#9CC58E', '#7FB07A')):
    g = [f'<defs><linearGradient id="vsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{sky[0]}"/><stop offset="1" stop-color="{sky[1]}"/></linearGradient></defs>',
         f'<rect x="{VX0}" y="{VY0}" width="{VX1-VX0}" height="{VY1-VY0}" fill="url(#vsky)"/>']
    g.append(f'<path d="M{VX0},720 C300,620 420,700 560,650 C700,600 820,660 {VX1},620 V{VY1} H{VX0} Z" fill="{hills[0]}"/>')
    g.append(f'<path d="M{VX0},800 C260,740 420,790 600,750 C760,715 860,760 {VX1},740 V{VY1} H{VX0} Z" fill="{hills[1]}"/>')
    return ''.join(g)

def drift_clouds(t, ys=((420, 0.9, 18, 0.0), (520, 0.65, 12, 0.5)), fill=WHITE, op=0.95):
    g = []
    a, b = VX0 + 110, VX1 - 110
    for y, s, sp, ph in ys:
        u = ((t * sp) / (b - a) + ph) % 1.0
        x = lerp(a, b, u)
        o = smooth(u / 0.15) * smooth((1 - u) / 0.15)
        g.append(cloud(x, y, s, fill, op * o))
    return ''.join(g)

def shop(x, yg, w, h, wall, roof, trim, lit=True, t=0.0, sign_icon=True, awning=(GREEN, CREAM)):
    """storybook shopfront, ground at yg, centered on x."""
    l = x - w / 2; r = x + w / 2; top = yg - h
    g = []
    g.append(f'<rect x="{l}" y="{top}" width="{w}" height="{h}" fill="{wall}" stroke="{INK}" stroke-width="5"/>')
    # timber beams
    g.append(f'<path d="M{l},{top+h*0.42} H{r}" stroke="{trim}" stroke-width="10"/>')
    g.append(f'<path d="M{l+12},{top+8} L{l+w*0.3},{top+h*0.4} M{r-12},{top+8} L{r-w*0.3},{top+h*0.4}" stroke="{trim}" stroke-width="8"/>')
    # gable roof
    g.append(f'<path d="M{l-30},{top+6} L{x},{top-h*0.48} L{r+30},{top+6} Z" fill="{roof}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    g.append(f'<circle cx="{x}" cy="{top-h*0.2}" r="{w*0.07:.1f}" fill="{"#FFE3A0" if lit else "#C7C2B8"}" stroke="{INK}" stroke-width="4"/>')
    # chimney with smoke
    cx_ = r - w * 0.22
    g.append(f'<rect x="{cx_}" y="{top-h*0.42}" width="{w*0.1:.1f}" height="{h*0.3:.1f}" fill="{roof}" stroke="{INK}" stroke-width="4"/>')
    for k in range(3):
        u = (t * 0.5 + k / 3) % 1.0
        g.append(f'<circle cx="{cx_ + w*0.05 + 18*math.sin(u*5+k):.1f}" cy="{top-h*0.46 - u*90:.1f}" r="{10+u*14:.1f}" fill="#E8E2D8" opacity="{(1-u)*0.8:.2f}"/>')
    # awning
    aw0 = top + h * 0.47; aw1 = aw0 + 46
    n = 6; sw = w / n
    for k in range(n):
        g.append(f'<path d="M{l+k*sw:.1f},{aw0} H{l+(k+1)*sw:.1f} V{aw1} Q{l+(k+0.5)*sw:.1f},{aw1+18} {l+k*sw:.1f},{aw1} Z" fill="{awning[k % 2]}" stroke="{INK}" stroke-width="3"/>')
    # window with shoes + door
    wy = aw1 + 30; wh = yg - wy - 20
    ww = w * 0.48
    glow = '#FFE9B8' if lit else '#C9CCD0'
    g.append(f'<rect x="{l+22}" y="{wy}" width="{ww:.1f}" height="{wh:.1f}" rx="8" fill="{glow}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<path d="M{l+22},{wy+wh*0.55:.1f} H{l+22+ww:.1f}" stroke="{trim}" stroke-width="6"/>')
    for k in range(3):
        bxp = l + 22 + ww * (0.2 + 0.3 * k)
        g.append(boot(bxp, wy + wh * 0.55 - 4, 0.55, ['#8A5A34', ROSE, '#3E6B5A'][k]))
    dw = w * 0.26; dx = r - 26 - dw
    g.append(f'<path d="M{dx},{yg} V{wy+dw*0.4:.1f} Q{dx+dw/2:.1f},{wy-dw*0.1:.1f} {dx+dw:.1f},{wy+dw*0.4:.1f} V{yg} Z" fill="{trim}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<circle cx="{dx+dw*0.78:.1f}" cy="{yg-wh*0.42:.1f}" r="6" fill="{GOLD2}"/>')
    # hanging sign that swings
    if sign_icon:
        sx = l; sy = top + h * 0.18
        a = 6 * math.sin(t * 2.2)
        g.append(f'<path d="M{sx},{sy} h-58" stroke="{INK}" stroke-width="6"/>')
        g.append(f'<g transform="translate({sx-44},{sy}) rotate({a:.1f})">'
                 f'<line x1="-14" y1="0" x2="-14" y2="20" stroke="{INK}" stroke-width="3"/><line x1="14" y1="0" x2="14" y2="20" stroke="{INK}" stroke-width="3"/>'
                 f'<rect x="-40" y="20" width="80" height="64" rx="10" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>'
                 f'{boot(0, 70, 0.5, "#8A5A34")}</g>')
    return ''.join(g)

def boot(x, yb, s, color):
    return (f'<g transform="translate({x:.1f},{yb:.1f}) scale({s:.2f})">'
            f'<path d="M-30,0 L-30,-70 L4,-70 L4,-26 L40,-18 Q52,-14 50,0 Z" fill="{color}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<path d="M-30,-60 H4" stroke="{INK}" stroke-width="4"/></g>')

def portrait(cx, cy, r, look, mood, t, bg):
    s = r / 95.0
    fy = (cy - 0.1 * r) + 473 * s  # head centre sits a little above the circle centre
    cid = f'p{int(cx)}{int(cy)}'
    return (f'<defs><clipPath id="{cid}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath></defs>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{bg}"/>'
            f'<g clip-path="url(#{cid})">{figure(cx, fy, s, look, "idle", t, mood)}</g>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{INK}" stroke-width="4"/>')

def browser(x, y, w, h, inner, bar=GREY, addr='example'):
    return (f'<g><rect x="{x+8}" y="{y+10}" width="{w}" height="{h}" rx="20" fill="{INK}" opacity="0.18"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M{x},{y+20} Q{x},{y} {x+20},{y} H{x+w-20} Q{x+w},{y} {x+w},{y+20} V{y+72} H{x} Z" fill="{bar}"/>'
            f'<line x1="{x}" y1="{y+72}" x2="{x+w}" y2="{y+72}" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="{x+32}" cy="{y+37}" r="9" fill="#F2A08F"/><circle cx="{x+60}" cy="{y+37}" r="9" fill="#F7D27A"/><circle cx="{x+88}" cy="{y+37}" r="9" fill="#9AD3A8"/>'
            f'<rect x="{x+116}" y="{y+13}" width="{w-140}" height="48" rx="24" fill="{WHITE}" opacity="0.9"/>'
            + T(x + 116 + (w - 140) / 2, y + 48, addr, 'SMontSemi', 30, '#7A746A')
            + f'<g transform="translate({x},{y+72})">{inner}</g></g>')

def pill(x, y, text, fill, color, size=30, font='SMontBold'):
    wpx = tw(text, font, size) + 40
    return (f'<rect x="{x-wpx/2:.1f}" y="{y}" width="{wpx:.1f}" height="{size+22}" rx="{(size+22)/2:.1f}" fill="{fill}"/>'
            + T(x, y + size + 3, esc(text), font, size, color))

def footprints(path_pts, lt, start, every, color=INK, op=0.5):
    g = []
    for k, (x, y, ang) in enumerate(path_pts):
        o = pop(lt, start + k * every, 0.25)
        if o <= 0: continue
        side = -1 if k % 2 else 1
        g.append(f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang})" opacity="{o*op:.2f}">'
                 f'<ellipse cx="{side*8}" cy="0" rx="9" ry="15" fill="{color}"/><ellipse cx="{side*8}" cy="20" rx="7" ry="7" fill="{color}"/></g>')
    return ''.join(g)

# ---------------- scenes ----------------
def scene_cover(lt, t):
    g = [f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" rx="16" fill="url(#leather)"/>',
         f'<rect x="{PX0}" y="{PY0}" width="58" height="{PY1-PY0}" rx="16" fill="#0D2550" opacity="0.55"/>',
         f'<rect x="{BX0}" y="{BY0}" width="{BX1-BX0}" height="{BY1-BY0}" rx="18" fill="none" stroke="{GOLD2}" stroke-width="6"/>',
         f'<rect x="{BX0+14}" y="{BY0+14}" width="{BX1-BX0-28}" height="{BY1-BY0-28}" rx="12" fill="none" stroke="{GOLD2}" stroke-width="2"/>']
    for cx, cy in ((BX0 + 34, BY0 + 34), (BX1 - 34, BY0 + 34), (BX0 + 34, BY1 - 34), (BX1 - 34, BY1 - 34)):
        g.append(f'<path d="M{cx-14},{cy} L{cx},{cy-14} L{cx+14},{cy} L{cx},{cy+14} Z" fill="{GOLD2}"/>')
    # top: bird + twinkling stars
    for k, (sx, sy) in enumerate(((190, 180), (330, 140), (760, 150), (890, 200), (540, 128))):
        o = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 3 + k * 1.7))
        g.append(sparkle(sx, sy, 16 * o + 6, GOLD2, o))
    u = (t * 0.22 + 0.4) % 1.0
    g.append(bird(lerp(260, 820, u), 210 + 8 * math.sin(t * 3), t, 0.9, '#F3E6C4', smooth(u / 0.15) * smooth((1 - u) / 0.15)))
    # title
    k1 = pop(lt, 0.05, 0.45)
    g.append(f'<g opacity="{k1:.2f}">' + T(540, 340, 'THE SHOP', 'SCinzelB', 96, GOLD2, extra='letter-spacing="4"')
             + T(540, 452, 'WITH  NO  STORY', 'SCinzelB', 76, GOLD2, extra='letter-spacing="2" xml:space="preserve"') + '</g>')
    g.append(f'<g opacity="{k1:.2f}">' + T(540, 524, 'a made-up tale about About pages', 'SFellIt', 44, '#F3E6C4') + '</g>')
    # medallion with the cobbler's shop
    mx, my, mr = 540, 880, 280
    k2 = pop(lt, 0.25, 0.5)
    inner = (f'<rect x="{mx-mr}" y="{my-mr}" width="{2*mr}" height="{2*mr}" fill="url(#medsky)"/>'
             f'<path d="M{mx-mr},{my+60} C{mx-140},{my+10} {mx+60},{my+70} {mx+mr},{my+30} V{my+mr} H{mx-mr} Z" fill="#7FB07A"/>'
             + shop(mx, my + 200, 300, 250, '#F3E3C3', '#8C4A3A', '#6E4A2E', True, t)
             + f'<rect x="{mx-mr}" y="{my+200}" width="{2*mr}" height="{mr}" fill="#9C8A6E"/>')
    g.append(f'<g opacity="{k2:.2f}"><defs><clipPath id="med"><circle cx="{mx}" cy="{my}" r="{mr}"/></clipPath></defs>'
             f'<g clip-path="url(#med)">{inner}</g>'
             f'<circle cx="{mx}" cy="{my}" r="{mr}" fill="none" stroke="{GOLD2}" stroke-width="12"/>'
             f'<circle cx="{mx}" cy="{my}" r="{mr+22}" fill="none" stroke="{GOLD2}" stroke-width="3"/></g>')
    # hook ribbon
    k3 = pop(lt, 0.6, 0.45)
    ry = 1236; rw = 700
    g.append(f'<g opacity="{k3:.2f}" transform="translate(0,{(1-k3)*20:.1f})">'
             f'<path d="M{540-rw/2-60},{ry+24} L{540-rw/2},{ry+24} L{540-rw/2},{ry+138} L{540-rw/2-60},{ry+138} L{540-rw/2-34},{ry+81} Z" fill="#8E2F27"/>'
             f'<path d="M{540+rw/2+60},{ry+24} L{540+rw/2},{ry+24} L{540+rw/2},{ry+138} L{540+rw/2+60},{ry+138} L{540+rw/2+34},{ry+81} Z" fill="#8E2F27"/>'
             f'<rect x="{540-rw/2}" y="{ry}" width="{rw}" height="130" rx="8" fill="{ROSE}"/>'
             + T(540, ry + 58, 'Why do folks pick', 'SMontXB', 44, CREAM) + T(540, ry + 108, 'the other shop?', 'SMontXB', 44, CREAM) + '</g>')
    g.append(T(540, 1468, 'Once upon a time...', 'SFellIt', 48, '#F3E6C4', extra=f'opacity="{pop(lt, 0.9, 0.4):.2f}"'))
    return ''.join(g)

def scene2(lt, t):
    c = ground_scene(t)
    c += sun(830, 420, 44, t)
    c += drift_clouds(t)
    c += f'<rect x="{VX0}" y="1040" width="{VX1-VX0}" height="{VY1-1040}" fill="#B79A78"/>'
    c += shop(440, 1060, 400, 360, '#F3E3C3', '#8C4A3A', '#6E4A2E', True, t)
    # anvil with bouncing hammer, beside the cobbler
    hx, hy = 760, 1030
    c += f'<path d="M{hx-50},{hy-40} H{hx+50} L{hx+30},{hy-14} H{hx-30} Z" fill="#5E6470" stroke="{INK}" stroke-width="4"/><rect x="{hx-18}" y="{hy-14}" width="36" height="34" fill="#5E6470" stroke="{INK}" stroke-width="4"/>'
    c += boot(hx, hy - 40, 0.55, '#8A5A34')
    # hammer leans against the left side of the anvil (static, not held)
    bx_, by_ = hx - 104, hy + 22; tx_, ty_ = hx - 60, hy - 36
    ang = math.degrees(math.atan2(ty_ - by_, tx_ - bx_))
    c += (f'<line x1="{bx_}" y1="{by_}" x2="{tx_}" y2="{ty_}" stroke="{INK}" stroke-width="13" stroke-linecap="round"/>'
          f'<line x1="{bx_}" y1="{by_}" x2="{tx_}" y2="{ty_}" stroke="#7A5230" stroke-width="8" stroke-linecap="round"/>'
          f'<g transform="translate({tx_},{ty_}) rotate({ang:.1f})"><rect x="-4" y="-22" width="22" height="44" rx="4" fill="#5E6470" stroke="{INK}" stroke-width="3"/></g>')
    c += figure(850, 1092, 0.58, COBBLER, 'wave', t, 'happy')
    g = [vignette(c, GREEN), caption('Once upon a time, a cobbler fixed shoes for the *whole town*.', lt, GREEN)]
    return ''.join(g)

def scene3(lt, t):
    c = f'<rect x="{VX0}" y="{VY0}" width="{VX1-VX0}" height="{VY1-VY0}" fill="#D9D3C7"/>'
    # wallpaper stripes
    for k in range(10):
        c += f'<rect x="{VX0 + k*90}" y="{VY0}" width="40" height="{VY1-VY0}" fill="#CFC8BA"/>'
    c += f'<rect x="{VX0}" y="1070" width="{VX1-VX0}" height="{VY1-1070}" fill="#9C8A6E"/>'
    bx, by, bw, bh = 200, 390, 680, 600
    k = pop(lt, 0.1, 0.4)
    inner = (T(bw / 2, 92, 'About Us', 'SMontXB', 48, '#6E6A63')
             + f'<rect x="{bw/2-170}" y="130" width="340" height="190" rx="12" fill="#E4E2DE"/>'
             + f'<path d="M{bw/2-100},290 L{bw/2-30},210 L{bw/2+20},260 L{bw/2+60},225 L{bw/2+120},290 Z" fill="#C9C6C0"/><circle cx="{bw/2+80}" cy="180" r="18" fill="#C9C6C0"/>'
             + T(bw / 2, 390, 'We are a business.', 'SMontBold', 38, '#8A867E')
             + T(bw / 2, 446, 'Contact us.', 'SMontBold', 38, '#8A867E'))
    c += f'<g opacity="{k:.2f}" transform="translate(0,{(1-k)*24:.1f})">' + browser(bx, by, bw, bh, inner) + '</g>'
    # cobwebs in browser corners + a dangling spider
    def web(x, y, sx, sy):
        return (f'<g transform="translate({x},{y}) scale({sx},{sy})" stroke="#8A867E" stroke-width="2.5" fill="none" opacity="0.8">'
                '<path d="M0,0 L70,0 M0,0 L0,70 M0,0 L55,40 M0,0 L40,55"/>'
                '<path d="M24,0 Q20,12 18,14 Q12,20 0,24 M46,0 Q40,24 34,26 Q24,40 0,46"/></g>')
    c += web(bx + 12, by + 72, 1, 1) + web(bx + bw - 12, by + 72, -1, 1)
    sy_ = by + bh + 30 + 18 * math.sin(t * 2)
    c += f'<line x1="{bx+bw-80}" y1="{by+bh}" x2="{bx+bw-80}" y2="{sy_:.1f}" stroke="#8A867E" stroke-width="2"/><circle cx="{bx+bw-80}" cy="{sy_+8:.1f}" r="10" fill="{INK}"/>'
    # dust motes drifting
    for j in range(8):
        u = (t * 0.12 + j / 8) % 1.0
        c += f'<circle cx="{170 + j*92 + 20*math.sin(t+j):.1f}" cy="{1060 - u*640:.1f}" r="4" fill="#FFFFFF" opacity="{0.6*math.sin(u*math.pi):.2f}"/>'
    g = [vignette(c, BLUE), caption('But his About page just said: *“We are a business.”*', lt, BLUE)]
    return ''.join(g)

def about_inner(bw, look, name, name_col, l1, l2, sub, extra, t):
    return (T(bw / 2, 62, 'Our Story', 'SCinzel', 44, INK)
            + portrait(bw / 2, 176, 84, look, 'happy', t, '#F7D98B')
            + T(bw / 2, 316, name, 'SMontXB', 40, name_col)
            + T(bw / 2, 360, l1, 'SMontSemi', 30, INK)
            + T(bw / 2, 398, l2, 'SMontSemi', 30, INK)
            + f'<line x1="40" y1="424" x2="{bw-40}" y2="424" stroke="#E4DCCB" stroke-width="3"/>'
            + T(bw / 2, 466, sub, 'SMontBold', 30, INK)
            + extra)

def scene4(lt, t):
    c = ground_scene(t, ('#BFE0F2', '#E9F5FB'), ('#A9D19A', '#8CBF84'))
    c += drift_clouds(t, ((360, 0.6, 12, 0.7),))
    bx, by, bw, bh = 164, 404, 540, 640
    k = pop(lt, 0.1, 0.4)
    team = (portrait(bw / 2 - 110, 524, 38, SHOPPER2, 'happy', t, '#CDE3F7')
            + portrait(bw / 2, 524, 38, COBBLER | dict(beard=False, glasses=False, hair='#3A2618', skin='#D9A07A'), 'happy', t, '#D6EBDD')
            + portrait(bw / 2 + 110, 524, 38, SHOPPER, 'happy', t, '#F6D3CC'))
    inner = about_inner(bw, RIVAL, "Hi, I'm Sam!", GREEN, 'I opened this shop to', 'keep my town walking.', 'Meet the team', team, t)
    c += f'<g opacity="{k:.2f}" transform="translate(0,{(1-k)*24:.1f})">' + browser(bx, by, bw, bh, inner, '#9AC3A9') + '</g>'
    c += figure(840, 1118, 0.56, SHOPPER, 'phone', t, 'happy')
    for j in range(3):
        u = (lt * 0.6 + j / 3) % 1.0
        c += heart(810 + 26 * math.sin(u * 6 + j), 760 - u * 200, 0.9, ROSE, math.sin(u * math.pi))
    g = [vignette(c, GREEN), caption('Down the lane, another shop\'s About page had a *face* and a *why*.', lt, GREEN)]
    return ''.join(g)

def scene5(lt, t):
    c = ground_scene(t, ('#F3C6A2', '#FCE6CB'), ('#A6C98F', '#88B57E'))
    c += drift_clouds(t, ((340, 0.55, 12, 0.1),))
    c += f'<rect x="{VX0}" y="850" width="{VX1-VX0}" height="{VY1-850}" fill="#B79A78"/>'
    c += shop(300, 860, 240, 250, '#D8D2C6', '#7D7468', '#6B6358', False, t, sign_icon=False, awning=('#9A958C', '#E2DED6'))
    c += shop(730, 860, 280, 270, '#F7E3BC', '#B2443A', '#6E4A2E', True, t, sign_icon=False, awning=(ROSE, CREAM))
    q = 0.5 + 0.5 * math.sin(t * 3)
    c += T(300, 462, '?', 'SCinzelB', 76, '#7D7468', extra=f'opacity="{0.4+0.6*q:.2f}"')
    c += figure(205, 1110, 0.44, COBBLER, 'idle', t, 'worried')
    pts = [(290 + k * 40, 1000 - (10 if k % 2 else 0), 90) for k in range(11)]
    c += footprints(pts, lt, 0.4, 0.14, INK, 0.45)
    c += figure(770, 1118, 0.44, SHOPPER2, 'idle', t, 'happy')
    c += figure(890, 1118, 0.44, SHOPPER, 'idle', t, 'happy')
    for j in range(2):
        u = (lt * 0.5 + j / 2) % 1.0
        c += heart(620 + 30 * math.sin(u * 5 + j), 470 - u * 80, 0.9, ROSE, math.sin(u * math.pi))
    g = [vignette(c, BLUE), caption('So folks walked right past and went with the shop they *felt they knew*.', lt, BLUE)]
    return ''.join(g)

def scene6(lt, t):
    c = ground_scene(t, ('#BFE0F2', '#F3F9FC'), ('#9CCB8C', '#7DB673'))
    c += sun(862, 410, 38, t)
    bx, by, bw, bh = 164, 404, 540, 640
    k = pop(lt, 0.1, 0.4)
    why = T(bw / 2, 508, 'My dad taught me', 'SMontSemi', 30, INK) + T(bw / 2, 546, 'in this same shop.', 'SMontSemi', 30, INK)
    rk = pop(lt, 0.7, 0.35)
    badge = (f'<g opacity="{rk:.2f}" transform="translate({bw/2+178},176) rotate({6*math.sin(t*2):.1f})">'
             f'<path d="M-22,40 L-32,92 L-10,80 L0,98 L12,46 Z" fill="{ROSE}"/>'
             f'<circle r="62" fill="{GOLD2}" stroke="{INK}" stroke-width="4"/>' + T(0, -4, 'SINCE', 'SMontBold', 30, INK)
             + T(0, 32, '1996', 'SMontBlack', 34, INK) + '</g>')
    inner = about_inner(bw, COBBLER, "Hi, I'm Luis!", BLUE, "I've fixed this town's", 'shoes for 30 years.', 'Why I started', why, t) + badge
    c += f'<g opacity="{k:.2f}" transform="translate(0,{(1-k)*24:.1f})">' + browser(bx, by, bw, bh, inner, '#9DBFEA') + '</g>'
    c += figure(846, 1118, 0.56, COBBLER, 'wave', t, 'happy')
    for j in range(4):
        u = (lt * 0.55 + j / 4) % 1.0
        c += heart(800 + 40 * math.sin(u * 5 + j * 1.6), 760 - u * 220, 0.85, ROSE, math.sin(u * math.pi))
    for j, (sx, sy) in enumerate(((760, 520), (930, 560), (760, 1000))):
        o = 0.5 + 0.5 * math.sin(t * 4 + j * 2)
        c += sparkle(sx, sy, 14 * o + 6, GOLD2, o)
    g = [vignette(c, GREEN), caption('So he told his story: his face, his why, his years in town. *Folks came to him.*', lt, GREEN, GREEN)]
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = [f'<rect x="{PX0}" y="{PY0}" width="{PX1-PX0}" height="{PY1-PY0}" rx="10" fill="{BLUE}"/>',
         f'<rect x="{PX0}" y="{PY0}" width="70" height="{PY1-PY0}" rx="10" fill="url(#spine)"/>',
         f'<rect x="{BX0}" y="{BY0}" width="{BX1-BX0}" height="{BY1-BY0}" rx="18" fill="none" stroke="{GOLD2}" stroke-width="6"/>',
         f'<rect x="{BX0+12}" y="{BY0+12}" width="{BX1-BX0-24}" height="{BY1-BY0-24}" rx="12" fill="none" stroke="{GOLD2}" stroke-width="2"/>']
    for cx, cy in ((BX0 + 30, BY0 + 30), (BX1 - 30, BY0 + 30), (BX0 + 30, BY1 - 30), (BX1 - 30, BY1 - 30)):
        g.append(f'<circle cx="{cx}" cy="{cy}" r="6" fill="{GOLD2}"/>')
    g.append(header('The End', t, GOLD2, GOLD2))
    k = ease(lt / 0.5)
    lw = 720; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{356 - 16*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    mk = pop(lt, 0.25, 0.45)
    g.append(f'<g opacity="{mk:.2f}">' + T(540, 740, 'The moral: people go with', 'SFellIt', 52, '#FFF1C9')
             + T(540, 806, 'people they feel they know.', 'SFellIt', 52, '#FFF1C9') + '</g>')
    g.append(f'<g opacity="{mk:.2f}"><path d="M380,858 q40,-14 80,0 t80,0 t80,0 t80,0" stroke="{GOLD2}" stroke-width="4" fill="none" stroke-linecap="round"/></g>')
    hk = pop(lt, 0.45, 0.45)
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 990, 'Want an About page', 'SMontBlack', 70, WHITE) + T(540, 1078, 'that tells your story?', 'SMontBlack', 70, WHITE) + '</g>')
    bk = pop(lt, 0.7, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,1240) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-290" y="-64" width="580" height="128" rx="64" fill="{NAVY}" opacity="0.35" transform="translate(6,10)"/>'
             f'<rect x="-290" y="-64" width="580" height="128" rx="64" fill="{GOLD2}"/>'
             + T(0, 18, 'Send me a DM', 'SMontXB', 54, NAVY) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1410, 'thirdhandai.com', 'SMontBold', 40, WHITE) + '</g>')
    for j, (sx, sy) in enumerate(((190, 1240), (890, 1240), (250, 1480), (830, 1480))):
        o = 0.4 + 0.6 * (0.5 + 0.5 * math.sin(t * 3.5 + j * 1.8))
        g.append(sparkle(sx, sy, 16 * o + 6, GOLD2, o))
    g.append(lane(t, GOLD2, dusk=True))
    return ''.join(g)

TITLES = [None, 'Chapter One', 'Chapter Two', 'Chapter Three', 'Chapter Four', 'Chapter Five', None]
SCENE_FN = [scene_cover, scene2, scene3, scene4, scene5, scene6, scene7]

GLOBAL_IDS = {'spine', 'vign', 'leather', 'medsky', 'curl', 'shade'}
def _uniq(svg, i):
    svg = re.sub(r'id="(\w+)"', lambda m: m.group(0) if m.group(1) in GLOBAL_IDS else f'id="{m.group(1)}_{i}"', svg)
    return re.sub(r'url\(#(\w+)\)', lambda m: m.group(0) if m.group(1) in GLOBAL_IDS else f'url(#{m.group(1)}_{i})', svg)

def page(i, t):
    return _uniq(_page(i, t), i)

def _page(i, t):
    """full page i at time t (everything inside the book block)."""
    lt = t - SCENES[i][0]
    if i == 0:
        return scene_cover(lt, t) + lane(t, GOLD2)
    if i == 6:
        return scene7(lt, t)
    return paper() + header(TITLES[i], t) + SCENE_FN[i](lt, t) + lane(t, GOLD)

DEFS = ('<defs>'
        '<linearGradient id="spine" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7A6040" stop-opacity="0.45"/><stop offset="1" stop-color="#7A6040" stop-opacity="0"/></linearGradient>'
        '<radialGradient id="vign" cx="0.5" cy="0.5" r="0.75"><stop offset="0.7" stop-color="#C9A86E" stop-opacity="0"/><stop offset="1" stop-color="#C9A86E" stop-opacity="0.35"/></radialGradient>'
        '<linearGradient id="leather" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2A73D9"/><stop offset="0.55" stop-color="#1D56AE"/><stop offset="1" stop-color="#143F86"/></linearGradient>'
        '<linearGradient id="medsky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F6C9A0"/><stop offset="1" stop-color="#FBE7C6"/></linearGradient>'
        '<linearGradient id="curl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#E8D8B4"/><stop offset="0.6" stop-color="#FFF6E2"/><stop offset="1" stop-color="#D9C49A"/></linearGradient>'
        '<linearGradient id="shade" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000000" stop-opacity="0.35"/><stop offset="1" stop-color="#000000" stop-opacity="0"/></linearGradient>'
        '</defs>')

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS, desk()]
    k = (t - s) / TURN if i > 0 else 1.0
    if k < 1.0:
        # page turn: the old page is lifted from the right edge and swept to the left
        u = smooth(k)
        xe = lerp(PX1 + 2, PX0 - 2, u)
        flap = min(170, (PX1 - xe) * 0.45)
        parts.append(page(i, t))
        parts.append(f'<rect x="{xe:.1f}" y="{PY0}" width="60" height="{PY1-PY0}" fill="url(#shade)"/>')
        parts.append(f'<defs><clipPath id="old"><rect x="0" y="0" width="{max(0, xe - flap):.1f}" height="{H}"/></clipPath></defs>')
        parts.append(f'<g clip-path="url(#old)">{page(i-1, t)}</g>')
        if flap > 2:
            x0 = xe - flap
            parts.append(f'<path d="M{x0:.1f},{PY0} Q{xe+30:.1f},{PY0+40} {xe:.1f},{PY0+20} V{PY1-20} Q{xe+30:.1f},{PY1-40} {x0:.1f},{PY1} Z" fill="url(#curl)" stroke="#C9B48A" stroke-width="2"/>')
    else:
        parts.append(page(i, t))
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
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        outdir = os.environ.get('STILLS_DIR', HERE)
        os.makedirs(outdir, exist_ok=True)
        for tt in [float(x) for x in sys.argv[2:]]:
            svg = frame_svg(tt)
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=svg.encode(), check=True)
        sys.exit()
    os.makedirs(FRAMES, exist_ok=True)
    N = int(round(DUR * FPS))
    with Pool(4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
