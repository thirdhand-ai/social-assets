#!/usr/bin/env python3
"""Third Hand AI reel: "Singing the Same Song" (karaoke night).
An example nail studio owner answers the same DMs all day ("Are you open Sunday?", "How much for a gel fill?",
"Do you take walk-ins?", "Where do I park?"), typing each one from scratch. Fix 1: saved replies with shortcuts.
Fix 2: AI drafts the odd ones and she approves before anything sends.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts: made by fonts.py."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from people import figure

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#14152B'; WHITE = '#FFFFFF'; BLUE = '#2A73D9'; BLUED = '#1D5BB5'; GREEN = '#1A845C'; GREENL = '#2BB37D'
PINK = '#FF4FA3'; CYAN = '#3CD3F0'; GOLD = '#FFC72C'; PURP = '#7A4FD6'; RED = '#E5484D'; ORNG = '#FF8A3D'
WALL1 = '#16183A'; WALL2 = '#23204C'; CURT1 = '#5B1D4E'; CURT2 = '#3F1238'; WOOD = '#B57A45'; WOOD2 = '#9A6234'
DISP1 = '#1C2266'; DISP2 = '#3E1D72'; PALE = '#EEF0FF'

SCENES = [(0.0, 3.2), (3.2, 6.8), (6.8, 10.4), (10.4, 13.8), (13.8, 17.4), (17.4, 21.0), (21.0, 24.5)]
DUR = SCENES[-1][1]
FADE = 0.4
STILLS = [2.95, 6.55, 10.15, 13.55, 17.15, 20.75, 24.2]

DX0, DY0, DX1, DY1 = 62, 234, 1018, 966      # display (inside the screen bezel)
CAP_Y0, CAP_Y1 = 1012, 1150
CURT_Y0, FLOOR_Y0, EDGE_Y0, EDGE_Y1 = 1172, 1572, 1690, 1716
FEET = 1660
SINGER_X = 320

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def fit(text, font, size, maxw):
    w = tw(text, font, size)
    assert w <= maxw, f'text too wide: {text!r} {w:.0f} > {maxw}'
    return w

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def easeio(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def back(x):
    x = clamp(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def hexmix(c1, c2, k):
    a = [int(c1[i:i+2], 16) for i in (1, 3, 5)]; b = [int(c2[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(round(lerp(x, y, clamp(k)))) for x, y in zip(a, b))

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def TC(cx, cy, s, font, size, fill, maxw, anchor='middle', extra=''):
    fit(s, font, size, maxw)
    return T(cx, cy + size * 0.36, s, font, size, fill, anchor, extra)

def popg(k, cx, cy, inner):
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k * 1.6):.2f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

BEAT = 60 / 112

# ---------------- icons (48x48 box centred on 0,0) ----------------
def icon(kind, x, y, s=1.0, c=WHITE, w=5):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round">'
    if kind == 'note':
        g += f'<path d="M-6,14 V-20 L18,-24 V8"/><ellipse cx="-13" cy="15" rx="8" ry="6" fill="{c}"/><ellipse cx="11" cy="9" rx="8" ry="6" fill="{c}"/>'
    elif kind == 'loop':
        g += '<path d="M16,-6 A17,17 0 1 0 14,10"/><path d="M18,-18 L17,-5 L5,-7"/>'
    elif kind == 'check':
        g += '<path d="M-14,0 l9,10 l19,-20"/>'
    elif kind == 'spark':
        g += '<path d="M0,-20 Q3,-3 20,0 Q3,3 0,20 Q-3,3 -20,0 Q-3,-3 0,-20 Z" fill="{c}"/>'.replace('{c}', c)
    elif kind == 'pencil':
        g += '<path d="M-16,16 L-14,6 L10,-18 L18,-10 L-6,14 Z"/><path d="M5,-13 L13,-5"/>'
    elif kind == 'bolt':
        g += f'<path d="M4,-22 L-12,4 H0 L-4,22 L12,-4 H0 Z" fill="{c}"/>'
    elif kind == 'chat':
        g += '<path d="M-20,-16 H20 Q24,-16 24,-12 V8 Q24,12 20,12 H-2 L-12,21 L-11,12 H-20 Q-24,12 -24,8 V-12 Q-24,-16 -20,-16 Z"/>'
    return g + '</g>'

# ---------------- top: truss, lights, disco ball ----------------
def truss(t):
    g = [f'<rect x="28" y="24" width="1024" height="30" rx="6" fill="#3A3D52" stroke="{INK}" stroke-width="4"/>']
    zz = ' '.join(f'L{40 + 24 * k},{30 if k % 2 == 0 else 48}' for k in range(42))
    g.append(f'<path d="M40,30 {zz[1:]}" stroke="#6E7390" stroke-width="3" fill="none"/>')
    cols = [PINK, CYAN, GOLD, PURP, GREENL]
    for k in range(25):
        x = 60 + 40 * k
        if abs(x - 540) < 30: continue
        on = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 5 + k * 1.3))
        g.append(f'<circle cx="{x}" cy="39" r="6" fill="{cols[k % 5]}" opacity="{on:.2f}"/>')
    return ''.join(g)

def disco(t):
    cx, cy, r = 540, 138, 54
    g = [f'<line x1="{cx}" y1="54" x2="{cx}" y2="{cy-r}" stroke="#8A8FA8" stroke-width="4"/>',
         f'<clipPath id="ball"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>',
         f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#9AA0B8"/>', '<g clip-path="url(#ball)">']
    rows = 9; cols = 12
    for i in range(rows):
        lat = -math.pi / 2 + (i + 0.5) * math.pi / rows
        ry = cy + r * math.sin(lat); hh = r * math.pi / rows * math.cos(lat) * 0.92 + 1
        rr = r * math.cos(lat)
        for j in range(cols):
            lon = (j / cols) * 2 * math.pi + t * 1.1
            if math.cos(lon) <= 0: continue
            x0 = cx + rr * math.sin(lon - math.pi / cols); x1 = cx + rr * math.sin(lon + math.pi / cols)
            if x1 < x0: x0, x1 = x1, x0
            sh = 0.55 + 0.45 * math.cos(lon) * (0.6 + 0.4 * math.cos(lat))
            seed = (i * 7 + j * 13) % 9
            col = hexmix('#5E6380', '#F4F6FF', sh)
            if seed == 0: col = hexmix(col, CYAN, 0.5)
            if seed == 4: col = hexmix(col, PINK, 0.45)
            g.append(f'<rect x="{x0+1:.1f}" y="{ry-hh/2:.1f}" width="{max(0.5,x1-x0-2):.1f}" height="{hh-2:.1f}" fill="{col}"/>')
    g.append('</g>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{INK}" stroke-width="4"/>')
    for k, (dx, dy, ph) in enumerate([(-22, -20, 0.0), (18, 10, 1.7), (-8, 26, 3.1)]):
        a = max(0.0, math.sin(t * 3.2 + ph)) ** 3
        if a > 0.05:
            g.append(f'<g opacity="{a:.2f}">' + icon('spark', cx + dx, cy + dy, 0.45, WHITE, 0) + '</g>')
    return ''.join(g)

def can(x, t, ph, col):
    ang = 14 * math.sin(t * 1.3 + ph)
    lens = hexmix(col, WHITE, 0.25 + 0.25 * math.sin(t * 4 + ph))
    return (f'<path d="M{x-16},54 V70 M{x+16},54 V70" stroke="#6E7390" stroke-width="5"/>'
            f'<g transform="translate({x},74) rotate({ang:.2f})">'
            f'<path d="M-26,-8 H26 V0 H-26 Z" fill="#555A73" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M-30,0 H30 L36,70 H-36 Z" fill="#2A2C3E" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M-22,10 H22" stroke="#4A4E66" stroke-width="4"/><path d="M-24,24 H24" stroke="#4A4E66" stroke-width="4"/>'
            f'<ellipse cx="0" cy="72" rx="34" ry="10" fill="{lens}" stroke="{INK}" stroke-width="3"/>'
            f'<ellipse cx="0" cy="71" rx="18" ry="4" fill="{WHITE}" opacity="0.7"/></g>')

def top_band(t):
    return truss(t) + can(150, t, 0.0, PINK) + can(330, t, 1.8, CYAN) + can(750, t, 3.3, GOLD) + can(930, t, 4.9, PURP) + disco(t)

# ---------------- screen ----------------
def screen(t, blue):
    g = [f'<rect x="40" y="{212+10}" width="1000" height="776" rx="28" fill="#000000" opacity="0.35"/>',
         f'<rect x="40" y="212" width="1000" height="776" rx="28" fill="#0B0C18" stroke="{INK}" stroke-width="6"/>',
         f'<rect x="{DX0}" y="{DY0}" width="{DX1-DX0}" height="{DY1-DY0}" rx="14" fill="url(#disp)"/>']
    if blue > 0:
        g.append(f'<rect x="{DX0}" y="{DY0}" width="{DX1-DX0}" height="{DY1-DY0}" rx="14" fill="{BLUE}" opacity="{blue:.3f}"/>')
    return ''.join(g)

def header(left, right, col=PINK, k=1.0):
    if k <= 0: return ''
    fit(left, 'KMontBlack', 30, 300)
    w = tw(left, 'KMontBlack', 30) + 56
    g = [f'<g opacity="{k:.2f}">',
         f'<rect x="{DX0+28}" y="{DY0+24}" width="{w:.0f}" height="54" rx="27" fill="{col}"/>',
         T(DX0 + 28 + w / 2, DY0 + 24 + 27 + 11, left, 'KMontBlack', 30, WHITE if col != GOLD else INK)]
    if right:
        fit(right, 'KMontBold', 30, (DX1 - 40) - (DX0 + 28 + w + 40))
        g.append(T(DX1 - 34, DY0 + 24 + 27 + 11, right, 'KMontBold', 30, '#C9CCF2', anchor='end'))
    g.append(f'<path d="M{DX0+28},{DY0+100} H{DX1-28}" stroke="#FFFFFF" stroke-opacity="0.16" stroke-width="3"/></g>')
    return ''.join(g)

_clip = [0]
def lyric(text, cx, base, size, p, hi=GOLD, font='KRubikBlack', maxw=880, ball=False):
    """One karaoke line: white text that fills left to right with the highlight colour as p goes 0 -> 1."""
    w = fit(text, font, size, maxw)
    x0 = cx - w / 2
    _clip[0] += 1; cid = f'lc{_clip[0]}'
    sw = size * 0.16
    g = [T(cx, base, text, font, size, '#0B0C18', extra=f'stroke="#0B0C18" stroke-width="{sw:.1f}" stroke-linejoin="round"'),
         T(cx, base, text, font, size, WHITE)]
    if p > 0:
        g.append(f'<clipPath id="{cid}"><rect x="{x0-4:.1f}" y="{base-size*1.1:.1f}" width="{(w+8)*clamp(p):.1f}" height="{size*1.5:.1f}"/></clipPath>')
        g.append(f'<g clip-path="url(#{cid})">' + T(cx, base, text, font, size, hi) + '</g>')
    if ball and 0 < p < 1:
        # the ball hops once per word, landing on each word as it lights up
        words = text.split(' ')
        starts = []; xx = x0
        for wd in words:
            ww = tw(wd, font, size); starts.append((xx, xx + ww)); xx += ww + tw(' ', font, size)
        bx = x0 + w * p
        seg = next((s for s in starts if s[0] - 1 <= bx <= s[1] + tw(' ', font, size)), starts[-1])
        f = clamp((bx - seg[0]) / max(1, seg[1] - seg[0]))
        by = base - size * 0.72 - 35 - 26 * math.sin(math.pi * f)
        g.append(f'<circle cx="{bx:.1f}" cy="{by+3:.1f}" r="15" fill="#000000" opacity="0.3"/>'
                 f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="15" fill="{PINK}" stroke="{WHITE}" stroke-width="4"/>'
                 f'<circle cx="{bx-5:.1f}" cy="{by-5:.1f}" r="4" fill="{WHITE}"/>')
    return ''.join(g)

def sweep(lt, a, b): return clamp((lt - a) / (b - a))

def sung(t, text, font, size, times):
    """Fill amount that follows the voiceover: one (start, end) in video seconds per word."""
    now = globals().get('TNOW', [t])[0]
    words = text.split(' '); assert len(words) == len(times), text
    total = tw(text, font, size); p = 0.0
    for i, (a, b) in enumerate(times):
        if now < a: break
        x0 = tw(' '.join(words[:i]) + ' ', font, size) if i else 0.0
        x1 = tw(' '.join(words[:i + 1]), font, size)
        p = lerp(x0, x1, clamp((now - a) / (b - a))) / total
        if i == len(words) - 1 and now >= b: p = 1.0
    return p

def kline(t, text, base, size, times, **kw):
    return lyric(text, 540, base, size, sung(t, text, kw.get('font', 'KRubikBlack'), size, times), **kw)

# ---------------- captions ----------------
def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

def caption(lines, k, size=44, hl=PINK):
    if k <= 0: return ''
    font = 'KMontXB'
    n = len(lines); lh = size * 1.24
    g = [f'<g opacity="{clamp(k*1.4):.2f}" transform="translate(0,{16*(1-ease(k)):.1f})">',
         f'<rect x="60" y="{CAP_Y0+8}" width="960" height="{CAP_Y1-CAP_Y0}" rx="28" fill="#000000" opacity="0.3"/>',
         f'<rect x="60" y="{CAP_Y0}" width="960" height="{CAP_Y1-CAP_Y0}" rx="28" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>']
    cy = (CAP_Y0 + CAP_Y1) / 2
    y0 = cy - (n - 1) * lh / 2
    for j, ln in enumerate(lines):
        segs = cap(ln)
        tot = sum(tw(s, font, size) for s, _ in segs)
        assert tot <= 890, (ln, tot)
        x = 540 - tot / 2
        spans = ''.join(f'<tspan fill="{hl if h else INK}">{esc(s)}</tspan>' for s, h in segs)
        g.append(f'<text x="{x:.1f}" y="{y0 + j*lh + size*0.36:.1f}" font-family="{font}" font-size="{size}" xml:space="preserve">{spans}</text>')
    g.append('</g>')
    return ''.join(g)

# ---------------- stage ----------------
def curtain(t):
    g = [f'<rect x="0" y="{CURT_Y0}" width="{W}" height="{FLOOR_Y0-CURT_Y0}" fill="url(#curt)"/>']
    for k in range(13):
        x = 40 + 84 * k
        g.append(f'<path d="M{x},{CURT_Y0+30} Q{x+10},{(CURT_Y0+FLOOR_Y0)/2} {x},{FLOOR_Y0}" stroke="{CURT2}" stroke-width="10" fill="none" opacity="0.8"/>')
    # valance scallops
    sc = ''.join(f'Q{60*k+30},{CURT_Y0+46} {60*k+60},{CURT_Y0+22} ' for k in range(18))
    g.append(f'<path d="M0,{CURT_Y0} H{W} V{CURT_Y0+22} H1080 L1080,{CURT_Y0+22} L0,{CURT_Y0+22} Z" fill="#7A2766"/>')
    g.append(f'<path d="M0,{CURT_Y0+22} {sc} V{CURT_Y0} H0 Z" fill="#7A2766" stroke="#4A1640" stroke-width="3"/>')
    g.append(f'<path d="M0,{CURT_Y0+12} H{W}" stroke="{GOLD}" stroke-width="4" opacity="0.8"/>')
    return ''.join(g)

def neon(t):
    x0, y0, x1, y1 = 470, 1236, 870, 1324
    fl = 1.0
    if 1.3 < (t % 4.1) < 1.42 or 2.0 < (t % 6.3) < 2.08: fl = 0.35
    g = [f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="22" fill="#1A0E24" stroke="#2A1838" stroke-width="4"/>',
         f'<g opacity="{fl:.2f}">',
         f'<rect x="{x0+10}" y="{y0+10}" width="{x1-x0-20}" height="{y1-y0-20}" rx="14" fill="none" stroke="{CYAN}" stroke-width="10" opacity="0.25"/>',
         f'<rect x="{x0+10}" y="{y0+10}" width="{x1-x0-20}" height="{y1-y0-20}" rx="14" fill="none" stroke="{CYAN}" stroke-width="4"/>']
    fit('Karaoke Night', 'KTail', 58, x1 - x0 - 70)
    base = (y0 + y1) / 2 + 20
    g.append(T((x0 + x1) / 2, base, 'Karaoke Night', 'KTail', 58, PINK, extra=f'stroke="{PINK}" stroke-width="8" stroke-opacity="0.3" stroke-linejoin="round"'))
    g.append(T((x0 + x1) / 2, base, 'Karaoke Night', 'KTail', 58, '#FFD3EA'))
    g.append('</g>')
    return ''.join(g)

def floor_and_edge(t):
    g = [f'<rect x="0" y="{FLOOR_Y0}" width="{W}" height="{EDGE_Y0-FLOOR_Y0}" fill="{WOOD}"/>']
    for k, y in enumerate([FLOOR_Y0 + 30, FLOOR_Y0 + 66, FLOOR_Y0 + 100]):
        g.append(f'<path d="M0,{y} H{W}" stroke="{WOOD2}" stroke-width="3"/>')
    g.append(f'<rect x="0" y="{EDGE_Y0}" width="{W}" height="{EDGE_Y1-EDGE_Y0}" fill="#20212F"/>')
    g.append(f'<path d="M0,{EDGE_Y0} H{W}" stroke="{INK}" stroke-width="4"/>')
    cols = [PINK, CYAN, GOLD, PURP]
    for k in range(30):
        x = 18 + 36 * k
        ph = (t * 8 - k) % 10
        a = 0.25 + 0.75 * max(0.0, 1 - ph / 3)
        g.append(f'<circle cx="{x}" cy="{(EDGE_Y0+EDGE_Y1)/2:.0f}" r="7" fill="{cols[(k // 3) % 4]}" opacity="{a:.2f}"/>')
    # crowd floor
    g.append(f'<rect x="0" y="{EDGE_Y1}" width="{W}" height="{H-EDGE_Y1}" fill="#191A2C"/>')
    return ''.join(g)

def spot_pool(t):
    col = [PINK, CYAN, GOLD, PURP][int(t / (BEAT * 4)) % 4]
    return (f'<ellipse cx="{SINGER_X}" cy="{FEET+4}" rx="140" ry="26" fill="{col}" opacity="0.28"/>'
            f'<ellipse cx="{SINGER_X}" cy="{FEET+4}" rx="90" ry="15" fill="{WHITE}" opacity="0.18"/>')

def speaker(x, t):
    w, h = 130, 250; y = FEET - h
    pulse = abs(math.sin(math.pi * t / BEAT))
    g = [f'<rect x="{x-w/2+6}" y="{y+8}" width="{w}" height="{h}" rx="12" fill="#000000" opacity="0.3"/>',
         f'<rect x="{x-w/2}" y="{y}" width="{w}" height="{h}" rx="12" fill="#2B2D3E" stroke="{INK}" stroke-width="5"/>',
         f'<circle cx="{x}" cy="{y+60}" r="28" fill="#1A1B26" stroke="#4A4E66" stroke-width="4"/>',
         f'<circle cx="{x}" cy="{y+60}" r="{10+3*pulse:.1f}" fill="#555A73"/>',
         f'<circle cx="{x}" cy="{y+164}" r="48" fill="#1A1B26" stroke="#4A4E66" stroke-width="5"/>',
         f'<circle cx="{x}" cy="{y+164}" r="{30+6*pulse:.1f}" fill="#2F3245" stroke="#4A4E66" stroke-width="3"/>',
         f'<circle cx="{x}" cy="{y+164}" r="{11+3*pulse:.1f}" fill="#6E7390"/>']
    return ''.join(g)

def notes_rising(x, t, ph):
    g = []
    for k in range(3):
        u = ((t * 0.55 + ph + k / 3) % 1.0)
        y = FEET - 262 - 12 - u * 120
        xx = x + 16 * math.sin(u * 6 + k)
        a = math.sin(math.pi * u)
        col = [PINK, CYAN, GOLD][k]
        g.append(f'<g opacity="{a:.2f}">' + icon('note', xx, y, 0.7, col, 4) + '</g>')
    return ''.join(g)

def mic_stand(x):
    top = 1410
    return (f'<path d="M{x},{FEET-8} L{x-46},{FEET} M{x},{FEET-8} L{x+46},{FEET} M{x},{FEET-8} L{x},{FEET}" stroke="#3A3D52" stroke-width="8" stroke-linecap="round"/>'
            f'<rect x="{x-6}" y="{top}" width="12" height="{FEET-8-top}" fill="#555A73" stroke="{INK}" stroke-width="3"/>'
            f'<rect x="{x-10}" y="{top+120}" width="20" height="16" rx="4" fill="#3A3D52"/>'
            f'<g transform="translate({x},{top}) rotate(-28)"><rect x="-8" y="-58" width="16" height="50" rx="6" fill="#2B2B36" stroke="{INK}" stroke-width="3"/>'
            f'<circle cx="0" cy="-66" r="16" fill="#C9CEDA" stroke="{INK}" stroke-width="4"/><circle cx="0" cy="-66" r="8" fill="none" stroke="#8A90A0" stroke-width="3"/></g>')

def wedge(x, t):
    sc = ''.join(f'<rect x="{x-40+18*k}" y="{FEET-38}" width="12" height="{6+10*abs(math.sin(t*6+k)):.1f}" rx="3" fill="{[CYAN,PINK,GOLD,CYAN][k]}" opacity="0.9"/>' for k in range(4))
    return (f'<path d="M{x-80},{FEET} L{x-62},{FEET-62} H{x+62} L{x+80},{FEET} Z" fill="#2B2D3E" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<rect x="{x-52}" y="{FEET-54}" width="104" height="36" rx="6" fill="#0B0C18"/>' + sc)

LILY = dict(skin='#C98A62', hair='#221A2E', hairstyle='long', outfit='jacket', tee='#FF7DB8', jacket='#6A42C4',
            trousers='#2A2E4A', shoes='#FFFFFF', sole='#C9CEDA', earrings=True)

def singer(t, pose, mood, glow=False):
    return figure(SINGER_X, FEET, 0.72, LILY, pose, t, mood=mood, phone_glow=glow, sway_amt=1.4)

def stage(t, i):
    poses = [('mic', 'talk'), ('mic', 'talk'), ('mic', 'talk'), ('hold_phone', 'worried'), ('mic', 'happy'),
             ('hold_phone', 'happy'), ('mic_present', 'happy')]
    pose, mood = poses[i]
    return (curtain(t) + neon(t) + floor_and_edge(t) + spot_pool(t) + speaker(100, t) + speaker(980, t)
            + notes_rising(100, t, 0.0) + notes_rising(980, t, 0.5) + mic_stand(800) + wedge(590, t)
            + singer(t, pose, mood, glow=(pose == 'hold_phone')))

# ---------------- crowd (seen from behind, below the stage edge) ----------------
CROWD = [(108, '#3B2A20', 'short', '#E5484D', '#B57A55'), (324, '#D9A85C', 'short', '#2A73D9', '#E2B08C'),
         (540, '#17151F', 'bun', '#1A845C', '#8A5A3C'), (756, '#6B3E24', 'curly', '#FFC72C', '#C98A62'),
         (972, '#2B1C14', 'short', '#7A4FD6', '#6E4630')]

def crowd(t, energy):
    g = []
    for k, (x, hair, style, shirt, skin) in enumerate(CROWD):
        ph = k * 0.9
        bob = (3 + 5 * energy) * abs(math.sin(math.pi * t / BEAT + ph))
        tilt = (2 + 3 * energy) * math.sin(t * 2.1 + ph)
        cy = 1798 - bob
        g.append(f'<g transform="rotate({tilt:.2f},{x},{1900})">')
        g.append(f'<path d="M{x-92},{H+10} V1890 Q{x-92},{1852-bob*0.3:.1f} {x-46},{1846-bob*0.3:.1f} H{x+46} Q{x+92},{1852-bob*0.3:.1f} {x+92},1890 V{H+10} Z" fill="{shirt}" stroke="{INK}" stroke-width="4"/>')
        g.append(f'<rect x="{x-17}" y="{cy+36:.1f}" width="34" height="{1850-cy-36:.1f}" fill="{skin}" stroke="{INK}" stroke-width="4"/>')
        g.append(f'<ellipse cx="{x-46}" cy="{cy+6:.1f}" rx="9" ry="14" fill="{skin}" stroke="{INK}" stroke-width="4"/><ellipse cx="{x+46}" cy="{cy+6:.1f}" rx="9" ry="14" fill="{skin}" stroke="{INK}" stroke-width="4"/>')
        if style == 'curly':
            bumps = ' '.join(f'{x+50*math.cos(a):.1f},{cy-4+54*math.sin(a):.1f}' for a in [math.pi + j * math.pi / 7 for j in range(8)])
            g.append(f'<ellipse cx="{x}" cy="{cy:.1f}" rx="47" ry="52" fill="{hair}" stroke="{INK}" stroke-width="4"/>')
            for j in range(8):
                a = math.pi + j * math.pi / 7
                g.append(f'<circle cx="{x+40*math.cos(a):.1f}" cy="{cy-2+44*math.sin(a):.1f}" r="13" fill="{hair}"/>')
            g.append(f'<path d="M{x-30},{cy+20:.1f} Q{x},{cy+32:.1f} {x+30},{cy+20:.1f}" stroke="{hexmix(hair, INK, 0.4)}" stroke-width="4" fill="none"/>')
        else:
            g.append(f'<ellipse cx="{x}" cy="{cy:.1f}" rx="46" ry="52" fill="{hair}" stroke="{INK}" stroke-width="4"/>')
            g.append(f'<path d="M{x-24},{cy-30:.1f} Q{x-6},{cy-44:.1f} {x+16},{cy-38:.1f}" stroke="{hexmix(hair, WHITE, 0.25)}" stroke-width="5" fill="none" stroke-linecap="round"/>')
            dk = hexmix(hair, INK, 0.28)
            g.append(f'<path d="M{x},{cy-46:.1f} Q{x-30},{cy-20:.1f} {x-28},{cy+26:.1f} M{x},{cy-46:.1f} Q{x+30},{cy-20:.1f} {x+28},{cy+26:.1f} M{x},{cy-46:.1f} V{cy+2:.1f}" stroke="{dk}" stroke-width="3.5" fill="none" stroke-linecap="round"/>')
            if style == 'pony':
                sw = 6 * math.sin(t * 4 + ph)
                g.append(f'<path d="M{x-12},{cy+6:.1f} C{x-34+sw*0.4:.1f},{cy+40:.1f} {x-26+sw:.1f},{cy+76:.1f} {x+sw:.1f},{cy+92:.1f} C{x+26+sw:.1f},{cy+76:.1f} {x+34+sw*0.4:.1f},{cy+40:.1f} {x+12},{cy+6:.1f} Z" fill="{hair}" stroke="{INK}" stroke-width="4"/>')
                g.append(f'<path d="M{x},{cy+18:.1f} Q{x+sw*0.6:.1f},{cy+50:.1f} {x+sw:.1f},{cy+76:.1f}" stroke="{dk}" stroke-width="3.5" fill="none" stroke-linecap="round"/>')
                g.append(f'<rect x="{x-15}" y="{cy+1:.1f}" width="30" height="11" rx="5" fill="{PINK}" stroke="{INK}" stroke-width="3"/>')
            if style == 'bun':
                g.append(f'<circle cx="{x}" cy="{cy-24:.1f}" r="21" fill="{hexmix(hair, WHITE, 0.08)}" stroke="{INK}" stroke-width="4"/>')
        g.append('</g>')
    return ''.join(g)

# ---------------- display content per scene ----------------
CHIPS = [('Open Sunday?', PINK), ('Gel fill price?', CYAN), ('Walk-ins?', GOLD), ('Parking?', GREENL)]

def chip(cx, cy, text, col, size=32, font='KMontXB', pad=56):
    w = tw(text, font, size) + pad
    tc = INK if col in (GOLD, CYAN, GREENL) else WHITE
    return (f'<rect x="{cx-w/2:.1f}" y="{cy-30+6}" width="{w:.1f}" height="60" rx="30" fill="#000000" opacity="0.3"/>'
            f'<rect x="{cx-w/2:.1f}" y="{cy-30}" width="{w:.1f}" height="60" rx="30" fill="{col}" stroke="{WHITE}" stroke-width="3"/>'
            + T(cx, cy + size * 0.36, text, font, size, tc))

def scene1(lt, t):
    g = [header('NOW PLAYING', 'Small business edition', PINK)]
    g.append(kline(t, 'Same DMs', 482, 104, [(1.24, 1.50), (1.52, 1.96)], ball=True))
    g.append(kline(t, 'all day', 644, 104, [(1.98, 2.26), (2.28, 2.48)], ball=True))
    g.append(kline(t, 'long?', 806, 104, [(2.50, 2.90)], hi=CYAN, ball=True))
    # the four questions it is about, one row
    row = [('Sunday?', PINK), ('Gel fill price?', CYAN), ('Walk-ins?', GOLD), ('Parking?', GREENL)]
    gap = 14
    tot = sum(tw(c[0], 'KMontXB', 30) + 44 for c in row) + gap * 3
    assert tot <= 880, tot
    x = 540 - tot / 2
    for j, (txt, col) in enumerate(row):
        w = tw(txt, 'KMontXB', 30) + 44
        g.append(popg(pop(lt, 0.5 + 0.16 * j, 0.35), x + w / 2, 900, chip(x + w / 2, 900, txt, col, 30, pad=44)))
        x += w + gap
    g.append(caption(['Do you answer the *same DMs*', 'all day long?'], 1.0))
    return ''.join(g)

def dm_card(y, time, text, k, col):
    if k <= 0: return ''
    x0, x1 = 112, 968
    inner = (f'<rect x="{x0}" y="{y-36+6}" width="{x1-x0}" height="72" rx="20" fill="#000000" opacity="0.3"/>'
             f'<rect x="{x0}" y="{y-36}" width="{x1-x0}" height="72" rx="20" fill="{PALE}" stroke="{WHITE}" stroke-width="3"/>'
             f'<circle cx="{x0+44}" cy="{y}" r="24" fill="{col}"/>' + icon('chat', x0 + 44, y + 1, 0.62, WHITE, 5)
             + TC(x0 + 88, y, text, 'KMontXB', 34, INK, 560, anchor='start')
             + TC(x1 - 24, y, time, 'KMontBold', 30, '#5A5F86', 170, anchor='end'))
    return popg(k, (x0 + x1) / 2, y, inner)

def scene2(lt, t):
    g = [header('TRACK 01', "Lily's Nail Studio (example)", PINK)]
    g.append(kline(t, '"Are you open', 482, 100, [(5.12, 5.20), (5.20, 5.30), (5.30, 5.55)], ball=True))
    g.append(kline(t, 'Sunday?"', 644, 100, [(5.57, 5.96)], ball=True))
    for j, (tm, txt, col) in enumerate([('9:02 AM', 'Are you open Sunday?', PINK), ('10:15 AM', 'you guys open sunday??', CYAN),
                                        ('11:48 AM', 'Open on Sunday?', PURP)]):
        g.append(dm_card(726 + 84 * j, tm, txt, pop(lt, 0.9 + 0.6 * j, 0.35), col))
    g.append(caption(['Same question,', '*three times before noon.*'], 1.0))
    return ''.join(g)

def scene3(lt, t):
    g = [header('TRACK 02', 'The chorus', CYAN)]
    g.append(kline(t, 'How much for a gel fill?', 462, 70, [(9.36, 9.40), (9.42, 9.56), (9.56, 9.78), (9.78, 9.90), (9.90, 10.10), (10.10, 10.36)], hi=GOLD, maxw=880, ball=True))
    g.append(kline(t, 'Do you take walk-ins?', 602, 70, [(10.84, 10.92), (10.92, 11.02), (11.02, 11.16), (11.16, 11.68)], hi=CYAN, maxw=880, ball=True))
    g.append(kline(t, 'Where do I park?', 742, 70, [(12.20, 12.30), (12.30, 12.40), (12.40, 12.54), (12.54, 12.82)], hi=PINK, maxw=880, ball=True))
    k = pop(lt, 4.62, 0.35)
    if k > 0:
        rot = (lt - 4.62) * 220
        inner = (f'<rect x="330" y="818" width="420" height="92" rx="46" fill="{GOLD}" stroke="{WHITE}" stroke-width="4"/>'
                 f'<g transform="rotate({rot:.1f},388,864)">' + icon('loop', 388, 864, 1.1, INK, 6) + '</g>'
                 + TC(578, 864, 'ON REPEAT', 'KMontBlack', 40, INK, 280))
        g.append(popg(k, 540, 864, inner))
    g.append(caption(['Then the chorus.', '*Again. And again.*'], 1.0))
    return ''.join(g)

def scene4(lt, t):
    g = [header('TRACK 03', 'Mid-appointment', PURP)]
    g.append(popg(pop(lt, 0.2, 0.35), 540, 400, TC(540, 400, 'Replies typed from scratch today', 'KMontXB', 42, WHITE, 860)))
    n = max(1, int(round(lerp(1, 24, easeio((lt - 0.3) / 2.3)))))
    k = pop(lt, 0.3, 0.3)
    if k > 0:
        s = 1 + 0.06 * max(0.0, 1 - ((lt - 0.3) * 10 % 1.0) * 3) if lt < 2.6 else 1.0
        num = str(n)
        g.append(f'<g opacity="{k:.2f}" transform="translate(540,640) scale({s:.3f})">'
                 + T(0, 90, num, 'KRubikBlack', 250, '#0B0C18', extra='stroke="#0B0C18" stroke-width="34" stroke-linejoin="round"')
                 + T(0, 90, num, 'KRubikBlack', 250, GOLD) + '</g>')
    g.append(popg(pop(lt, 0.5, 0.3), 540, 790, TC(540, 790, '(example count)', 'KMontBold', 30, '#C9CCF2', 400)))
    # typing bubble
    tk = pop(lt, 0.8, 0.35)
    if tk > 0:
        dots = ''.join(f'<circle cx="{512+28*j}" cy="888" r="9" fill="#5A5F86" opacity="{0.35+0.65*max(0, math.sin(t*8-j*0.9)):.2f}"/>' for j in range(3))
        dots = ''.join(f'<circle cx="{614+26*j}" cy="888" r="9" fill="#5A5F86" opacity="{0.35+0.65*max(0, math.sin(t*8-j*0.9)):.2f}"/>' for j in range(3))
        inner = (f'<rect x="340" y="852" width="400" height="72" rx="36" fill="{PALE}" stroke="{WHITE}" stroke-width="3"/>'
                 + icon('pencil', 400, 888, 0.75, '#5A5F86', 5) + TC(436, 888, 'typing', 'KMontBold', 32, '#5A5F86', 150, anchor='start') + dots)
        g.append(popg(tk, 540, 888, inner))
    g.append(caption(['Every answer typed *from scratch*,', 'usually mid-appointment.'], 1.0))
    return ''.join(g)

SAVED = [('/sunday', 'Open Sundays, 11 AM to 5 PM', PINK), ('/prices', "Here's our full price list", CYAN),
         ('/walkin', 'Walk-ins welcome until 6 PM', GOLD), ('/park', 'Free lot behind the studio', GREENL)]

def scene5(lt, t):
    g = [header('FIX 01', 'Saved replies', GREENL)]
    g.append(kline(t, 'Write it once.', 482, 100, [(18.62, 18.86), (18.88, 19.30), (19.34, 19.68)], hi=GREENL, ball=True))
    for j, (sc, ans, col) in enumerate(SAVED):
        y = 574 + 92 * j
        k = pop(lt, 0.9 + 0.32 * j, 0.35)
        if k <= 0: continue
        hl = 0.0
        if j == 3: hl = max(0.0, math.sin(clamp((lt - 2.55) / 0.6) * math.pi))
        sw = tw(sc, 'KMontBlack', 32) + 44
        inner = (f'<rect x="112" y="{y-38+6}" width="856" height="76" rx="18" fill="#000000" opacity="0.3"/>'
                 f'<rect x="112" y="{y-38}" width="856" height="76" rx="18" fill="{hexmix(PALE, GOLD, hl*0.5)}" stroke="{WHITE}" stroke-width="3"/>'
                 f'<rect x="128" y="{y-26}" width="{sw:.0f}" height="52" rx="14" fill="{col}"/>'
                 + T(128 + sw / 2, y + 12, sc, 'KMontBlack', 32, INK if col != PINK else WHITE)
                 + TC(128 + sw + 22, y, ans, 'KMontBold', 32, INK, 948 - (128 + sw + 22), anchor='start'))
        g.append(popg(k, 540, y, inner))
    g.append(caption(['Fix 1: *save each answer once.*', 'Then just type a shortcut.'], 1.0, hl=GREEN))
    return ''.join(g)

def bubble_lines(lines, x, y0, size, col, font='KMontBold', lh=None, maxw=600):
    lh = lh or size * 1.3
    return ''.join(TC(x, y0 + j * lh, ln, font, size, col, maxw, anchor='start') for j, ln in enumerate(lines))

def scene6(lt, t):
    g = [header('FIX 02', 'AI drafts, you approve', GOLD)]
    # customer DM (left)
    k1 = pop(lt, 0.25, 0.35)
    if k1 > 0:
        inner = (f'<path d="M128,356 H736 Q760,356 760,380 V482 Q760,506 736,506 H172 L118,536 L134,506 H128 Q104,506 104,482 V380 Q104,356 128,356 Z" fill="{PALE}" stroke="{WHITE}" stroke-width="3" stroke-linejoin="round"/>'
                 + bubble_lines(['Can 4 of us come Saturday', "for my sister's birthday?"], 132, 404, 36, INK, maxw=600))
        g.append(popg(k1, 430, 434, inner))
    # AI draft (right)
    k2 = pop(lt, 0.95, 0.35)
    sent = clamp((lt - 2.45) / 0.25)
    if k2 > 0:
        fill = hexmix('#E7E0FF', BLUE, sent)
        tc = INK if sent < 0.5 else WHITE
        dash = '' if sent > 0.5 else 'stroke-dasharray="14 10"'
        lab_col = PURP if sent < 0.5 else GREENL
        lab = 'AI draft' if sent < 0.5 else 'Sent'
        lw = tw(lab, 'KMontBlack', 30) + 40 + (34 if sent >= 0.5 else 0)
        inner = (f'<path d="M324,566 H952 Q976,566 976,590 V762 Q976,786 952,786 H946 L962,816 L908,786 H324 Q300,786 300,762 V590 Q300,566 324,566 Z" fill="{fill}" stroke="{WHITE if sent>0.5 else PURP}" stroke-width="4" stroke-linejoin="round" {dash}/>'
                 f'<rect x="326" y="586" width="{lw:.0f}" height="48" rx="24" fill="{lab_col}"/>'
                 + T(326 + 20 + (34 if sent >= 0.5 else 0) + (lw - 40 - (34 if sent >= 0.5 else 0)) / 2, 621, lab, 'KMontBlack', 30, WHITE)
                 + (icon('check', 326 + 34, 610, 0.7, WHITE, 7) if sent >= 0.5 else '')
                 + bubble_lines(["We'd love to! Saturday at 2 PM", 'works for 4. Want me to book it?'], 330, 680, 36, tc, maxw=630))
        g.append(popg(k2, 638, 676, inner))
    # buttons
    kb = pop(lt, 1.5, 0.35) * (1 - clamp((lt - 2.6) / 0.3))
    if kb > 0:
        press = clamp((lt - 2.2) / 0.15) * (1 - clamp((lt - 2.4) / 0.2))
        rip = clamp((lt - 2.2) / 0.5)
        inner = (f'<rect x="376" y="848" width="240" height="84" rx="42" fill="none" stroke="{WHITE}" stroke-width="5"/>'
                 + icon('pencil', 436, 890, 0.8, WHITE, 5) + TC(530, 890, 'Edit', 'KMontBlack', 36, WHITE, 120)
                 + f'<g transform="translate(796,890) scale({1-0.06*press:.3f})"><rect x="-164" y="-42" width="328" height="84" rx="42" fill="{hexmix(GREENL, WHITE, press*0.45)}" stroke="{WHITE}" stroke-width="5"/>'
                 + icon('check', -98, 0, 0.9, INK, 7) + TC(20, 0, 'Send', 'KMontBlack', 36, INK, 200) + '</g>')
        g.append(f'<g opacity="{kb:.2f}">{inner}</g>')
    ks = pop(lt, 2.75, 0.35)
    if ks > 0:
        g.append(popg(ks, 540, 890, f'<rect x="300" y="850" width="480" height="80" rx="40" fill="{GOLD}"/>'
                      + TC(540, 890, 'Checked, then sent', 'KMontBlack', 34, INK, 440)))
    g.append(caption(['Odd question? *AI drafts it.*', 'You read it and hit send.'], 1.0, hl=PURP))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    k = ease(lt / 0.5)
    lw = 560; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{276 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    g.append(f'<g opacity="{pop(lt, 0.25, 0.4):.2f}">'
             + kline(t, 'Tired of singing', 576, 78, [(28.72, 29.00), (29.00, 29.16), (29.16, 29.44)], hi=GOLD, maxw=860)
             + kline(t, 'the same old song?', 672, 78, [(29.46, 29.74), (29.74, 29.96), (29.96, 30.20), (30.20, 30.62)], hi=GOLD, maxw=860) + '</g>')
    bk = pop(lt, 0.7, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    fit('Send me a DM', 'KMontXB', 52, 500)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,806) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-290" y="-58" width="580" height="116" rx="58" fill="#000000" opacity="0.25" transform="translate(0,10)"/>'
             f'<rect x="-290" y="-58" width="580" height="116" rx="58" fill="{GOLD}" stroke="{INK}" stroke-width="6"/>'
             + T(0, 18, 'Send me a DM', 'KMontXB', 52, INK) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + TC(540, 914, 'thirdhandai.com', 'KMontBold', 40, WHITE, 600) + '</g>')
    g.append(caption(['Saved replies + AI drafts.', '*You stay in charge.*'], 1.0, hl=BLUE))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def defs():
    return ('<defs>'
            f'<linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{WALL1}"/><stop offset="1" stop-color="{WALL2}"/></linearGradient>'
            f'<linearGradient id="disp" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{DISP1}"/><stop offset="1" stop-color="{DISP2}"/></linearGradient>'
            f'<linearGradient id="curt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CURT1}"/><stop offset="1" stop-color="{CURT2}"/></linearGradient>'
            '</defs>')
DEFS = defs()

def frame_svg(t):
    _clip[0] = 0
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    blue = ease(a) if i == 6 else 0.0
    pose_i = i if (prev is None or a >= 0.5) else prev
    energy = 1.0 if i in (0, 5, 6) else (0.6 if i == 4 else 0.3)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS,
             f'<rect width="{W}" height="{H}" fill="url(#wall)"/>', top_band(t), screen(t, blue), stage(t, pose_i), crowd(t, energy)]
    ao = clamp(1 - 2 * a) if prev is not None else 0.0
    ai = clamp(2 * a - 1) if prev is not None else 1.0
    if prev is not None and ao > 0:
        parts.append(f'<g opacity="{ao:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}</g>')
    if ai > 0:
        parts.append(f'<g opacity="{ai:.3f}">{SCENE_FN[i](t - s, t)}</g>')
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    out = os.path.join(FRAMEDIR, f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        outdir = os.environ.get('STILLDIR', HERE)
        os.makedirs(outdir, exist_ok=True)
        ts = [float(x) for x in sys.argv[2:]] or STILLS
        for tt in ts:
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=frame_svg(tt).encode(), check=True)
        sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        for n in range(int(round(DUR * FPS))):
            frame_svg(n / FPS)
        print('all frames build'); sys.exit()
    os.makedirs(FRAMEDIR, exist_ok=True)
    N = int(round(DUR * FPS))
    with Pool(os.cpu_count() or 4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
