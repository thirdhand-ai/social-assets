#!/usr/bin/env python3
"""Third Hand AI reel: "Now Departing: Your Customers" (airport terminal).
Story: a 20-field quote form makes customers 'depart' to other businesses; a short quote form gets them on board.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (AMont*, AMono, ABarlow*)."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people import figure, shade, limb

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#1A1D26'; BOARD = '#1B1F27'; TILE = '#2B303C'; TILE2 = '#232733'
BLUE = '#2A73D9'; BLUED = '#1450A8'; GREEN = '#1A845C'; GREENL = '#2BBF7F'
YEL = '#FFC72C'; AMBER = '#FFB020'; RED = '#FF5252'; REDD = '#D63A3A'
WHITE = '#FFFFFF'; GREY = '#5F5C58'; LGREY = '#9AA0AE'; PALE = '#F4F3F1'

SCENES = [(0.0, 3.2), (3.2, 6.6), (6.6, 10.0), (10.0, 13.4), (13.4, 16.8), (16.8, 20.2), (20.2, 23.6)]
DUR = SCENES[-1][1]
FADE = 0.35
STAGE_TOP, FLOOR_Y, BAND_TOP = 320, 1440, 1460

WALLS = ['#E8F0FC', '#E6F2EC', '#FFF4DC', '#FCE6E1', '#ECE8FA', '#E3F4EC', BLUE]
CLOCKS = ['9:40', '9:41', '9:47', '9:55', '10:02', '9:41', 'NOW']
# top board rows per scene: (time, destination, gate, status, status colour)
ROWS = [
    [('09:40', 'YOUR CUSTOMER', 'A1', 'DEPARTING', AMBER), ('09:45', 'NEXT CUSTOMER', 'A1', 'DEPARTING', AMBER)],
    [('09:41', 'ROOF QUOTE', 'A1', 'CHECK IN', GREENL), ('09:42', 'QUOTE FORM', 'A1', 'ON TIME', GREENL)],
    [('09:47', 'QUOTE FORM', 'A1', 'DELAYED', AMBER), ('09:47', 'PASSWORD', 'A1', 'DELAYED', AMBER)],
    [('09:55', 'QUOTE FORM', 'A1', 'DELAYED', AMBER), ('09:55', 'PATIENCE', 'A1', 'CANCELLED', RED)],
    [('10:02', 'OTHER ROOFER', 'B2', 'DEPARTED', LGREY), ('10:02', 'QUOTE FORM', 'A1', 'CANCELLED', RED)],
    [('09:41', 'QUICK QUOTE', 'A1', 'BOARDING', GREENL), ('09:42', 'CONFIRMED', 'A1', 'ON TIME', GREENL)],
    [('NOW', 'YOUR BUSINESS', 'A1', 'BOARDING', GREENL), ('NEXT', 'MORE QUOTES', 'A1', 'ON TIME', GREENL)],
]
CAPTIONS = [
    ('Is your quote form *sending customers away?*', 'plane'),
    ('She needs a roof quote. *Should take a minute.*', 'user'),
    ('A fax number? A password? *A CAPTCHA?*', 'list'),
    ('*Every extra field* is one more reason to quit.', 'clock'),
    ('So she called the *roofer down the street.*', 'exit'),
    ('The fix: *4 quick fields* and an instant confirmation.', 'check'),
    None,
]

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
    """scale-in group around a centre"""
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k*2):.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

# ---------------- icons (about 48x48, centred) ----------------
FLIGHT_D = 'M21 16v-2l-8-5V3.5c0-.83-.67-1.5-1.5-1.5S10 2.67 10 3.5V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5l8 2.5z'

def icon(kind, x, y, s=1.0, c=WHITE, rot=0):
    g = f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot}) scale({s:.3f})">'
    if kind == 'plane':
        g += f'<path d="{FLIGHT_D}" transform="translate(-27,-27) scale(2.25)" fill="{c}"/>'
    elif kind == 'user':
        g += f'<circle cx="0" cy="-10" r="11" fill="{c}"/><path d="M-21,22 C-21,4 21,4 21,22 Z" fill="{c}"/>'
    elif kind == 'list':
        for i, yy in enumerate((-14, 0, 14)):
            g += f'<rect x="-21" y="{yy-4}" width="8" height="8" rx="2" fill="{c}"/><rect x="-8" y="{yy-3.5}" width="29" height="7" rx="3.5" fill="{c}"/>'
    elif kind == 'clock':
        g += (f'<circle r="21" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M0,-12 V0 L9,7" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
    elif kind == 'exit':
        g += (f'<path d="M-6,-20 H-20 V20 H-6" fill="none" stroke="{c}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"/>'
              f'<path d="M-6,0 H20 M10,-10 L20,0 L10,10" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
    elif kind == 'check':
        g += f'<path d="M-15,0 l10,11 l20,-22" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'arrow_left':
        g += f'<path d="M20,0 H-18 M-4,-15 L-19,0 L-4,15" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'speaker':
        g += (f'<path d="M-20,-8 H-9 L4,-19 V19 L-9,8 H-20 Z" fill="{c}"/>')
    elif kind == 'camera':
        g += (f'<path d="M-20,-10 H-9 L-5,-16 H5 L9,-10 H20 V16 H-20 Z" fill="none" stroke="{c}" stroke-width="4.5" stroke-linejoin="round"/>'
              f'<circle cx="0" cy="3" r="7" fill="none" stroke="{c}" stroke-width="4.5"/>')
    return g + '</g>'

# ---------------- split-flap tiles ----------------
FLAPCH = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'

def flap_char(final, lt, settle, idx, seed):
    """character shown on a flap: random while flipping, final after settle"""
    if lt >= settle or final == ' ': return final, True
    if lt < 0: return ' ', True
    step = int(lt / 0.06)
    r = random.Random(seed * 1000 + idx * 37 + step)
    return r.choice(FLAPCH), False

def flap_cells(x, y, text, n, cw, chh, gap, size, color, lt, start, seed, tile=TILE, per=0.035, spin=0.32):
    out = []
    text = text.ljust(n)[:n]
    size = min(size, int(cw * 1.0), int(chh * 0.82))  # keep every glyph well inside its tile
    for i, ch in enumerate(text):
        cx = x + i * (cw + gap)
        out.append(f'<rect x="{cx:.1f}" y="{y:.1f}" width="{cw}" height="{chh}" rx="4" fill="{tile}"/>')
        c, done = flap_char(ch, lt - start, spin + i * per, i, seed)
        if not done:
            # half flap falling: darker top half
            out.append(f'<rect x="{cx:.1f}" y="{y:.1f}" width="{cw}" height="{chh/2:.1f}" rx="4" fill="{TILE2}"/>')
        if c != ' ':
            out.append(T(cx + cw / 2, y + chh / 2 + size * 0.36, c, 'AMono', size, color if done else '#D8DCE6'))
        out.append(f'<path d="M{cx:.1f},{y+chh/2:.1f} h{cw}" stroke="#0E1016" stroke-width="2"/>')
    return ''.join(out)

# ---------------- top: departures board ----------------
TICKER = '  •  NOW BOARDING: CUSTOMERS WHO FINISH YOUR FORM  •  PLEASE KEEP QUOTE FORMS SHORT  •  ALL OTHER CUSTOMERS, SEE GATE B2'

def top_board(t, i, lt):
    g = [f'<rect x="0" y="0" width="{W}" height="{STAGE_TOP}" fill="#10131A"/>',
         f'<rect x="18" y="16" width="{W-36}" height="{STAGE_TOP-30}" rx="18" fill="{BOARD}" stroke="#0A0C10" stroke-width="4"/>']
    # header: plane + DEPARTURES + clock
    bob = 3 * math.sin(t * 2.2)
    g.append(icon('plane', 74, 66 + bob, 0.85, YEL, rot=45))
    g.append(T(112, 86, 'DEPARTURES', 'ABarlowXB', 56, YEL, 'start', 'letter-spacing="2"'))
    clock = CLOCKS[i]
    colon_on = (t % 1.0) < 0.6
    if ':' in clock:
        hh, mm = clock.split(':')
        cx = 1040
        g.append(T(cx, 86, mm, 'AMono', 48, WHITE, 'end'))
        mw = tw(mm, 'AMono', 48)
        g.append(T(cx - mw - 4, 86, ':', 'AMono', 48, WHITE if colon_on else '#3A4050', 'end'))
        g.append(T(cx - mw - 34, 86, hh, 'AMono', 48, WHITE, 'end'))
    else:
        g.append(T(1040, 86, clock, 'AMono', 48, GREENL, 'end'))
    # column heads
    x0, cw, gap, sgap = 50, 31, 1.5, 14
    cols = [(5, 'TIME'), (13, 'DESTINATION'), (2, 'GATE'), (9, 'STATUS')]
    xs = []; xx = x0
    for n, _ in cols:
        xs.append(xx); xx += n * (cw + gap) + sgap
    for (n, lab), xc in zip(cols, xs):
        g.append(T(xc, 130, lab, 'ABarlow', 30, '#8A92A6', 'start', 'letter-spacing="1"'))
    # two flap rows
    for r, row in enumerate(ROWS[i]):
        y = 144 + r * 56
        start = 0.05 + r * 0.25
        for k, ((n, _), xc) in enumerate(zip(cols, xs)):
            col = row[4] if k == 3 else (YEL if k == 1 else WHITE)
            g.append(flap_cells(xc, y, row[k], n, cw, 48, gap, 34, col, lt, start + k * 0.08, i * 10 + r * 4 + k))
    # ticker strip
    g.append('<clipPath id="tick"><rect x="30" y="262" width="1020" height="40" rx="8"/></clipPath>')
    g.append(f'<rect x="30" y="262" width="1020" height="40" rx="8" fill="#0F1218"/>')
    tl = tw(TICKER, 'ABarlow', 30)
    off = -(t * 110) % tl
    g.append(f'<g clip-path="url(#tick)">' + ''.join(T(30 + off + k * tl, 292, TICKER, 'ABarlow', 30, YEL, 'start', 'xml:space="preserve"') for k in (-1, 0, 1)) + '</g>')
    return ''.join(g)

# ---------------- bottom: terminal window + moving walkway ----------------
def side_plane(x, y, s=1.0):
    """airliner side view, nose to the right, wheels touching y"""
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    g += f'<path d="M-150,-46 L-176,-118 L-140,-118 L-96,-58 Z" fill="{BLUE}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
    g += f'<path d="M-150,-62 L-190,-74 L-180,-62 Z" fill="{BLUE}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
    g += (f'<path d="M-168,-56 Q-170,-82 -130,-84 L120,-84 Q170,-84 184,-58 Q188,-46 170,-40 L-130,-40 Q-160,-40 -168,-56 Z" '
          f'fill="{WHITE}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    g += f'<path d="M-150,-54 L176,-54" stroke="{GREEN}" stroke-width="7"/>'
    g += f'<path d="M150,-76 Q168,-74 176,-62 L150,-62 Z" fill="#2B3B55"/>'
    for k in range(11):
        g += f'<rect x="{-118 + k*22}" y="-73" width="11" height="12" rx="4" fill="#2B3B55"/>'
    g += f'<path d="M-30,-44 L46,-44 L-24,-6 L-52,-6 Z" fill="#D7DDE8" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
    g += f'<rect x="-20" y="-36" width="54" height="22" rx="11" fill="#AEB7C6" stroke="{INK}" stroke-width="3"/>'
    for wx in (-90, 120):
        g += f'<path d="M{wx},-40 V-14" stroke="{INK}" stroke-width="5"/><circle cx="{wx}" cy="-9" r="9" fill="{INK}"/>'
    return g + '</g>'

def bottom_band(t):
    g = []
    sky_top, tarmac_top, sill = BAND_TOP + 18, 1742, 1832
    g.append('<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9FD0F5"/><stop offset="1" stop-color="#DDEFFC"/></linearGradient>')
    g.append(f'<rect x="0" y="{BAND_TOP}" width="{W}" height="18" fill="#3A4150"/>')
    g.append(f'<rect x="0" y="{sky_top}" width="{W}" height="{tarmac_top-sky_top}" fill="url(#sky)"/>')
    # drifting clouds (kept in the upper sky, clear of the plane lane)
    for k, (base, yy, sc, sp) in enumerate([(100, 1520, 1.0, 22), (560, 1556, 0.8, 30), (900, 1510, 0.7, 18)]):
        cx = (base - t * sp) % (W + 300) - 150
        g.append(f'<g transform="translate({cx:.1f},{yy}) scale({sc})" opacity="0.95"><ellipse cx="0" cy="0" rx="70" ry="22" fill="#FFFFFF"/>'
                 f'<ellipse cx="-24" cy="-14" rx="34" ry="22" fill="#FFFFFF"/><ellipse cx="22" cy="-18" rx="30" ry="24" fill="#FFFFFF"/></g>')
    # grass + tarmac
    g.append(f'<rect x="0" y="{tarmac_top-22}" width="{W}" height="22" fill="#7FBF7A"/>')
    g.append(f'<rect x="0" y="{tarmac_top}" width="{W}" height="{sill-tarmac_top}" fill="#5B6170"/>')
    # dashed taxi line drifting so the ground reads as moving under the plane
    off = (t * 60) % 80
    g.append(f'<path d="M{-80+off:.1f},{tarmac_top+62} H{W+80}" stroke="{YEL}" stroke-width="6" stroke-dasharray="44 36"/>')
    # runway edge lights: chaser
    for k in range(14):
        lx = 40 + k * 76
        on = int(t * 8 - k) % 7 == 0
        g.append(f'<circle cx="{lx}" cy="{tarmac_top+12}" r="{7 if on else 5}" fill="{YEL if on else "#8E8A70"}"/>')
        if on: g.append(f'<circle cx="{lx}" cy="{tarmac_top+12}" r="14" fill="{YEL}" opacity="0.3"/>')
    # taxiing plane, loops across the window
    period = 9.0
    px = ((t + 2.0) % period) / period * (W + 520) - 260
    g.append(side_plane(px, tarmac_top + 40, 0.95))
    # sill + moving walkway
    g.append(f'<rect x="0" y="{sill}" width="{W}" height="14" fill="#3A4150"/>')
    wy = sill + 14
    g.append(f'<rect x="0" y="{wy}" width="{W}" height="{H-wy}" fill="#2B2F38"/>')
    g.append(f'<rect x="0" y="{wy}" width="{W}" height="8" fill="#B9C0CC"/>')
    g.append(f'<clipPath id="walk"><rect x="0" y="{wy+14}" width="{W}" height="{H-wy-20}"/></clipPath>')
    off = (t * 140) % 90
    chev = ''.join(f'<path d="M{x0:.1f},{wy+24} l22,20 l-22,20" fill="none" stroke="{YEL}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
                   for x0 in [off - 90 + k * 90 for k in range(15)])
    g.append(f'<g clip-path="url(#walk)">{chev}</g>')
    return ''.join(g)

# ---------------- stage pieces ----------------
def stage_bg(i, t):
    wall = WALLS[i]
    g = [f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="{wall}"/>']
    if i < 6:
        fl = shade(wall, 0.9)
        g.append(f'<rect x="0" y="1372" width="{W}" height="{BAND_TOP-1372}" fill="{fl}"/>')
        g.append(f'<path d="M0,1404 H{W}" stroke="{shade(wall,0.95)}" stroke-width="6"/>')
    if i == 0:  # cover: coloured wayfinding stripes for a multi-colour opener
        for k, c in enumerate([YEL, GREEN, BLUE]):
            g.append(f'<rect x="0" y="{1340 + k*10}" width="{W}" height="10" fill="{c}"/>')
    return ''.join(g)

def caption(text, kind, lt):
    if not text: return ''
    k = pop(lt, 0.05, 0.4)
    x0, y0, w, h = 40, 342, 1000, 176
    parts = []; hl = False
    for p in text.split('*'):
        if p: parts.append((p, hl))
        hl = not hl
    size = 46; maxw = w - 196
    words = [(wd, hlb) for seg, hlb in parts for wd in seg.split(' ') if wd]
    def wrap(sz):
        lines = [[]]; cur = 0
        for wd, hlb in words:
            ww = tw(wd + ' ', 'AMontXB', sz)
            if cur + ww - tw(' ', 'AMontXB', sz) > maxw and lines[-1]:
                lines.append([]); cur = 0
            lines[-1].append((wd, hlb)); cur += ww
        return lines
    lines = wrap(size)
    while len(lines) > 2: size -= 2; lines = wrap(size)
    for ln in lines:
        assert tw(' '.join(w for w, _ in ln), 'AMontXB', size) <= maxw
    inner = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="20" fill="{YEL}" stroke="{INK}" stroke-width="5"/>',
             f'<rect x="{x0+18}" y="{y0+18}" width="140" height="{h-36}" rx="14" fill="{INK}"/>',
             icon(kind, x0 + 88, y0 + h / 2, 1.5, YEL)]
    lh = size * 1.22
    ty = y0 + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for li, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BLUED if hlb else INK}">{esc(wd)} </tspan>' for wd, hlb in ln)
        parts_ = f'<text x="{x0+186}" y="{ty+li*lh:.1f}" font-family="AMontXB" font-size="{size}" text-anchor="start" xml:space="preserve">{spans}</text>'
        inner.append(parts_)
    dx = (1 - ease(k)) * -40
    return f'<g opacity="{clamp(k*1.5):.3f}" transform="translate({dx:.1f},0)">{"".join(inner)}</g>'

def suitcase(x, s, col, handle=110, t=0):
    """carry-on standing on the floor (feet line), left edge at local x 62"""
    g = f'<g transform="translate({x:.1f},{FLOOR_Y}) scale({s:.3f})">'
    top = -150
    g += (f'<path d="M80,{top} V{top-handle} M104,{top} V{top-handle}" stroke="#4A5160" stroke-width="7"/>'
          f'<rect x="72" y="{top-handle-10}" width="40" height="14" rx="7" fill="#2E333F" stroke="{INK}" stroke-width="3"/>')
    g += f'<rect x="62" y="{top}" width="116" height="138" rx="16" fill="{col}" stroke="{INK}" stroke-width="5"/>'
    g += f'<path d="M84,{top+12} V-24 M120,{top+12} V-24 M156,{top+12} V-24" stroke="{shade(col,0.8)}" stroke-width="5" stroke-linecap="round"/>'
    g += f'<rect x="100" y="{top+46}" width="40" height="26" rx="5" fill="{WHITE}" stroke="{INK}" stroke-width="3"/>'
    g += f'<circle cx="80" cy="-6" r="7" fill="{INK}"/><circle cx="160" cy="-6" r="7" fill="{INK}"/>'
    return g + '</g>'

CUSTOMER = dict(skin='#C68863', hair='#2B1A12', hairstyle='bun', outfit='jacket', jacket='#3B5A8C', tee='#F7F3E8',
                trousers='#9C7F55', shoes='#FFFFFF', sole=GREENL, earrings=True)
CASE = '#E0533F'

def customer(x, pose, mood, t, s=0.82, case=True, handle=60, glow=False):
    g = ''
    if case: g += suitcase(x, s, CASE, handle, t)
    g += figure(x, FLOOR_Y, s, CUSTOMER, pose, t, mood, phone_glow=glow, sway_amt=0.6)
    return g

def sparkle(x, y, r, t, ph=0, c=YEL):
    k = 0.6 + 0.4 * math.sin(t * 5 + ph)
    rr = r * k
    return f'<path d="M{x},{y-rr:.1f} Q{x},{y} {x+rr:.1f},{y} Q{x},{y} {x},{y+rr:.1f} Q{x},{y} {x-rr:.1f},{y} Q{x},{y} {x},{y-rr:.1f} Z" fill="{c}"/>'

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    # flap title board
    g.append(f'<rect x="50" y="566" width="980" height="300" rx="22" fill="{BOARD}" stroke="{INK}" stroke-width="5"/>')
    cw, gap = 62, 4
    for r, (txt, col) in enumerate([('YOUR CUSTOMERS', WHITE), ('ARE DEPARTING', YEL)]):
        n = 14
        x0 = 540 - (n * (cw + gap) - gap) / 2
        g.append(flap_cells(x0, 592 + r * 126, txt, n, cw, 108, gap, 80, col, lt, 0.1 + r * 0.35, 900 + r, per=0.05, spin=0.4))
    # wayfinding sign pointing the other way
    k = pop(lt, 1.0, 0.45)
    sign = (f'<rect x="50" y="1010" width="560" height="170" rx="20" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="70" y="1030" width="130" height="130" rx="14" fill="{INK}"/>' + icon('arrow_left', 135, 1095, 1.6, YEL) +
            T(226, 1086, 'Other businesses', 'AMontXB', fit('Other businesses', 'AMontXB', 44, 364), INK, 'start') +
            T(226, 1134, 'Gates B1 to B20', 'AMontSemi', 34, INK, 'start'))
    nud = -6 * max(0, math.sin(t * 4)) * (k >= 1)
    g.append(popg(f'<g transform="translate({nud:.1f},0)">{sign}</g>', 330, 1095, k))
    g.append(customer(850, 'hold_phone', 'worried', t, glow=True))
    return ''.join(g)

def kiosk(t, lt):
    g = [f'<rect x="250" y="1384" width="240" height="56" rx="10" fill="#B8BFCC" stroke="{INK}" stroke-width="5"/>',
         f'<rect x="320" y="1136" width="100" height="252" fill="#CDD3DE" stroke="{INK}" stroke-width="5"/>',
         f'<rect x="120" y="596" width="500" height="546" rx="30" fill="#E9ECF2" stroke="{INK}" stroke-width="5"/>',
         f'<rect x="150" y="628" width="440" height="482" rx="14" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>',
         '<clipPath id="kscr"><rect x="152" y="630" width="436" height="478" rx="12"/></clipPath>',
         f'<g clip-path="url(#kscr)"><rect x="150" y="628" width="440" height="78" fill="{BLUE}"/></g>',
         T(176, 680, 'Hillside Roofing', 'AMontBold', fit('Hillside Roofing', 'AMontBold', 34, 380), WHITE, 'start'),
         T(176, 744, 'Example business', 'AMontSemi', 30, GREY, 'start'),
         T(176, 796, 'Request a quote', 'AMontXB', 38, INK, 'start'),
         T(176, 842, 'Step 1 of 20', 'AMontSemi', 30, GREY, 'start')]
    g.append(f'<rect x="176" y="858" width="388" height="16" rx="8" fill="#E3E6EC"/>')
    prog = 0.05 * ease(lt / 1.2)
    g.append(f'<rect x="176" y="858" width="{max(16, 388*prog):.1f}" height="16" rx="8" fill="{GREEN}"/>')
    for k, lab in enumerate(['Full name *', 'Company name *']):
        y = 918 + k * 100
        g.append(T(176, y, lab, 'AMontSemi', 30, INK, 'start'))
        g.append(f'<rect x="176" y="{y+12}" width="388" height="52" rx="10" fill="{PALE}" stroke="#C5CAD3" stroke-width="3"/>')
    # blinking cursor in the first box
    if (t % 0.8) < 0.45:
        g.append(f'<rect x="192" y="942" width="4" height="28" fill="{INK}"/>')
    return ''.join(g)

def scene2(lt, t):
    g = [kiosk(t, lt)]
    g.append(customer(850, 'idle', 'smile', t, handle=112))
    # thought chip: one minute
    k = pop(lt, 1.2, 0.4)
    chip = (f'<rect x="690" y="610" width="320" height="96" rx="48" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>' +
            icon('clock', 744, 658, 1.0, GREEN) + T(784, 670, '1 minute?', 'AMontXB', 36, INK, 'start'))
    bob = 5 * math.sin(t * 2.5)
    g.append(popg(f'<g transform="translate(0,{bob:.1f})">{chip}</g>', 850, 658, k))
    return ''.join(g)

FIELDS3 = ['Fax number *', 'How did you hear about us? *', 'Create a password *', 'Confirm password *']

def scene3(lt, t):
    g = [f'<rect x="50" y="556" width="650" height="874" rx="40" fill="{BOARD}" stroke="{INK}" stroke-width="5"/>',
         f'<rect x="72" y="578" width="606" height="830" rx="24" fill="{WHITE}"/>',
         '<clipPath id="tab"><rect x="72" y="578" width="606" height="830" rx="24"/></clipPath>',
         f'<g clip-path="url(#tab)"><rect x="72" y="578" width="606" height="80" fill="{BLUE}"/></g>',
         T(96, 630, 'Request a quote', 'AMontXB', 36, WHITE, 'start')]
    n = 9 + int(clamp(lt / 2.4) * 6)
    g.append(T(96, 702, f'Field {n} of 20', 'AMontBold', 30, GREY, 'start'))
    g.append(f'<rect x="370" y="684" width="284" height="18" rx="9" fill="#E3E6EC"/>')
    g.append(f'<rect x="370" y="684" width="{284*n/20:.1f}" height="18" rx="9" fill="{AMBER}"/>')
    for k, lab in enumerate(FIELDS3):
        y = 770 + k * 104
        kk = pop(lt, 0.15 + k * 0.32, 0.3)
        if kk <= 0: continue
        sz = fit(lab, 'AMontSemi', 30, 560)
        inner = (T(96, y, lab, 'AMontSemi', sz, INK, 'start') +
                 f'<rect x="96" y="{y+12}" width="558" height="52" rx="10" fill="{PALE}" stroke="#C5CAD3" stroke-width="3"/>')
        if 'password' in lab and lt > 0.15 + k * 0.32 + 0.4:
            dots = int(clamp((lt - 0.55 - k * 0.32) / 0.6) * 8)
            inner += ''.join(f'<circle cx="{120 + d*22}" cy="{y+38}" r="6" fill="{INK}"/>' for d in range(dots))
        g.append(f'<g opacity="{kk:.3f}" transform="translate({(1-kk)*30:.1f},0)">{inner}</g>')
    # captcha
    kc = pop(lt, 1.55, 0.35)
    if kc > 0:
        shake = 6 * math.sin(lt * 40) * clamp(1 - (lt - 1.9) / 0.5) if lt > 1.9 else 0
        cap = [f'<rect x="96" y="1180" width="558" height="208" rx="14" fill="#F7F8FA" stroke="{RED}" stroke-width="4"/>',
               T(118, 1228, 'Tap every square with a plane', 'AMontBold', fit('Tap every square with a plane', 'AMontBold', 30, 514), INK, 'start')]
        planes = {0, 2, 3, 5}
        for q in range(8):
            cx = 118 + (q % 4) * 132; cy = 1250 + (q // 4) * 66
            cap.append(f'<rect x="{cx}" y="{cy}" width="118" height="56" rx="8" fill="#DCE7F5" stroke="#AFC0D8" stroke-width="2"/>')
            if q in planes:
                cap.append(icon('plane', cx + 59, cy + 28, 0.62, '#6C7A92', rot=90))
        g.append(f'<g transform="translate({shake:.1f},0)">{popg("".join(cap), 375, 1284, kc)}</g>')
    g.append(customer(880, 'shrug', 'annoyed', t, handle=40))
    return ''.join(g)

def scene4(lt, t):
    g = [f'<rect x="50" y="556" width="980" height="364" rx="22" fill="{BOARD}" stroke="{INK}" stroke-width="5"/>',
         T(82, 606, 'GATE A1  ·  HILLSIDE ROOFING (EXAMPLE)', 'ABarlowXB', fit('GATE A1  ·  HILLSIDE ROOFING (EXAMPLE)', 'ABarlowXB', 36, 916), YEL, 'start', 'letter-spacing="1"')]
    rows = [('QUOTE FORM', 'DELAYED', AMBER), ('FIELD 15 OF 20', 'DELAYED', AMBER), ('CAPTCHA', 'DELAYED', AMBER), ('HER PATIENCE', 'CANCELLED', RED)]
    cw, gap = 36, 3
    for r, (dest, st, col) in enumerate(rows):
        y = 628 + r * 70
        g.append(flap_cells(82, y, dest, 14, cw, 60, gap, 42, WHITE, lt, 0.15 + r * 0.42, 400 + r))
        g.append(flap_cells(82 + 14 * (cw + gap) + 26, y, st, 9, cw, 60, gap, 42, col, lt, 0.3 + r * 0.42, 450 + r))
    # PA announcement
    k = pop(lt, 1.7, 0.4)
    pa = [f'<rect x="50" y="1000" width="600" height="250" rx="28" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
          f'<circle cx="138" cy="1125" r="56" fill="{BLUE}"/>', icon('speaker', 132, 1125, 1.3, WHITE)]
    for w_ in range(3):
        ph = (lt * 1.6 + w_ / 3) % 1
        pa.append(f'<path d="M{150+ph*14:.1f},{1125-14-ph*6:.1f} Q{160+ph*18:.1f},1125 {150+ph*14:.1f},{1125+14+ph*6:.1f}" fill="none" stroke="{WHITE}" stroke-width="4" stroke-linecap="round" opacity="{1-ph:.2f}"/>')
    pa.append(T(218, 1082, 'Attention passengers:', 'AMontXB', fit('Attention passengers:', 'AMontXB', 34, 410), BLUE, 'start'))
    pa.append(T(218, 1134, 'Please have your', 'AMontBold', 34, INK, 'start'))
    pa.append(T(218, 1180, 'fax number ready.', 'AMontBold', 34, INK, 'start'))
    g.append(popg(''.join(pa), 350, 1125, k))
    g.append(customer(860, 'hold_phone', 'worried', t, s=0.78, handle=40))
    return ''.join(g)

def scene5(lt, t):
    g = [f'<rect x="50" y="556" width="980" height="290" rx="22" fill="{BOARD}" stroke="{INK}" stroke-width="5"/>',
         f'<rect x="78" y="584" width="200" height="234" rx="16" fill="{YEL}"/>',
         T(178, 742, 'B2', 'ABarlowXB', 130, INK),
         T(310, 650, 'Roofer down', 'AMontXB', 50, WHITE, 'start'),
         T(310, 708, 'the street', 'AMontXB', 50, WHITE, 'start')]
    departed = lt > 1.5
    st = 'DEPARTED' if departed else 'BOARDING'
    stc = LGREY if departed else GREENL
    g.append(flap_cells(310, 742, st, 9, 44, 62, 4, 46, stc, lt, 1.5 if departed else -5, 77))
    # A1 sign, gate closed
    k = pop(lt, 0.6, 0.4)
    a1 = (f'<rect x="50" y="960" width="580" height="190" rx="22" fill="#D9DCE3" stroke="{INK}" stroke-width="5"/>'
          f'<rect x="72" y="982" width="146" height="146" rx="14" fill="#9AA0AE"/>' + T(145, 1080, 'A1', 'ABarlowXB', 84, WHITE) +
          T(244, 1040, 'Hillside Roofing', 'AMontXB', fit('Hillside Roofing', 'AMontXB', 38, 366), '#4A4F5C', 'start') +
          T(244, 1092, 'Gate closed', 'AMontBold', 34, '#4A4F5C', 'start'))
    g.append(popg(a1, 340, 1055, k))
    # boarding pass in hand: little tick when scanned
    g.append(customer(850, 'hold_phone', 'happy', t, handle=112, glow=True))
    if lt > 0.9:
        kk = pop(lt, 0.9, 0.3)
        g.append(popg(f'<circle cx="988" cy="1006" r="34" fill="{GREEN}" stroke="{INK}" stroke-width="4"/>' + icon('check', 988, 1006, 1.0, WHITE), 988, 1006, kk))
    return ''.join(g)

FIELDS6 = [('Name', 'Jess M.'), ('Phone', '(352) 555-0142'), ('What do you need?', 'Leak over the garage'), ('Photo (optional)', 'roof.jpg')]

def scene6(lt, t):
    g = [f'<rect x="50" y="556" width="650" height="874" rx="30" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
         '<clipPath id="bp"><rect x="52" y="558" width="646" height="870" rx="28"/></clipPath>',
         f'<g clip-path="url(#bp)"><rect x="50" y="556" width="650" height="116" fill="{BLUE}"/></g>',
         T(90, 632, 'QUICK QUOTE', 'AMontBlack', 46, WHITE, 'start'),
         icon('plane', 640, 614, 1.0, WHITE, rot=90),
         T(90, 724, 'Hillside Roofing (example)', 'AMontSemi', fit('Hillside Roofing (example)', 'AMontSemi', 30, 560), GREY, 'start'),
         f'<path d="M80,750 H670" stroke="#C5CAD3" stroke-width="3" stroke-dasharray="12 10"/>']
    for k, (lab, val) in enumerate(FIELDS6):
        y = 800 + k * 110
        g.append(T(90, y, lab, 'AMontBold', 30, INK, 'start'))
        g.append(f'<rect x="90" y="{y+12}" width="570" height="58" rx="10" fill="{PALE}" stroke="#C5CAD3" stroke-width="3"/>')
        st = 0.15 + k * 0.32
        if k < 3:
            nch = int(clamp((lt - st) / 0.3) * len(val))
            if nch: g.append(T(108, y + 52, val[:nch], 'AMontSemi', fit(val, 'AMontSemi', 32, 530), INK, 'start'))
        elif lt > st:
            kk = pop(lt, st, 0.3)
            g.append(popg(icon('camera', 128, y + 41, 0.9, BLUE) + T(160, y + 52, val, 'AMontSemi', 32, INK, 'start') +
                          f'<circle cx="620" cy="{y+41}" r="17" fill="{GREEN}"/>' + icon('check', 620, y + 41, 0.6, WHITE), 375, y + 41, kk))
    press = 1 - 0.06 * math.exp(-((lt - 1.55) / 0.08) ** 2)
    btn = (f'<rect x="90" y="1252" width="570" height="76" rx="38" fill="{GREEN}"/>' +
           T(375, 1303, 'GET MY QUOTE', 'AMontBlack', 36, WHITE))
    g.append(f'<g transform="translate(375,1290) scale({press:.3f}) translate(-375,-1290)">{btn}</g>')
    k = pop(lt, 1.75, 0.35)
    conf = (f'<rect x="90" y="1342" width="570" height="66" rx="14" fill="#E3F4EC" stroke="{GREEN}" stroke-width="3"/>'
            f'<circle cx="130" cy="1375" r="20" fill="{GREEN}"/>' + icon('check', 130, 1375, 0.65, WHITE) +
            T(166, 1386, "Sent! We'll text you soon.", 'AMontBold', fit("Sent! We'll text you soon.", 'AMontBold', 32, 474), GREEN, 'start'))
    g.append(popg(conf, 375, 1375, k))
    g.append(customer(880, 'hold_phone', 'happy', t, handle=112, glow=True))
    if lt > 1.9:
        g.append(sparkle(770, 980, 20, t)); g.append(sparkle(1000, 1010, 16, t, 2)); g.append(sparkle(890, 940, 14, t, 4))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    lw = 560; lh = lw * 287 / 900
    k = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{k:.3f}"><image x="{540-lw/2}" y="{372}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    s1 = fit('Get your customers', 'AMontBlack', 70, 960)
    k2 = pop(lt, 0.25, 0.4)
    g.append(f'<g opacity="{k2:.3f}">' + T(540, 650, 'Get your customers', 'AMontBlack', s1, WHITE) + T(540, 730, 'on board.', 'AMontBlack', s1, YEL) +
             T(540, 800, 'Short quote forms people actually finish.', 'AMontSemi', fit('Short quote forms people actually finish.', 'AMontSemi', 36, 940), WHITE) + '</g>')
    # boarding pass
    k3 = pop(lt, 0.55, 0.45)
    bp = [f'<rect x="140" y="850" width="800" height="250" rx="24" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
          f'<path d="M720,872 V1078" stroke="#C5CAD3" stroke-width="4" stroke-dasharray="12 10"/>',
          T(180, 906, 'PASSENGER', 'ABarlow', 30, GREY, 'start', 'letter-spacing="1"'),
          T(180, 954, 'Your next customer', 'AMontXB', fit('Your next customer', 'AMontXB', 40, 510), INK, 'start'),
          T(180, 1016, 'GATE', 'ABarlow', 30, GREY, 'start', 'letter-spacing="1"'),
          T(180, 1066, 'A1', 'AMontXB', 40, INK, 'start'),
          T(340, 1016, 'STATUS', 'ABarlow', 30, GREY, 'start', 'letter-spacing="1"'),
          T(340, 1066, 'BOARDING', 'AMontXB', 40, GREEN, 'start'),
          icon('plane', 830, 940 + 4 * math.sin(t * 3), 1.2, BLUE, rot=45),
          T(830, 1026, 'QUOTE', 'ABarlowXB', 34, INK), T(830, 1066, '4 FIELDS', 'ABarlowXB', 34, GREEN)]
    g.append(popg(''.join(bp), 540, 975, k3))
    k4 = pop(lt, 0.85, 0.4)
    pulse = 1 + 0.035 * math.sin(t * 5) * (lt > 1.3)
    btn = (f'<rect x="270" y="1160" width="540" height="110" rx="55" fill="{YEL}" stroke="{INK}" stroke-width="5"/>' +
           T(540, 1232, 'Send me a DM', 'AMontBlack', 48, INK))
    g.append(popg(f'<g transform="translate(540,1215) scale({pulse:.3f}) translate(-540,-1215)">{btn}</g>', 540, 1215, k4))
    k5 = pop(lt, 1.1, 0.4)
    g.append(f'<g opacity="{k5:.3f}">' + T(540, 1356, 'thirdhandai.com', 'AMontBold', 42, WHITE) + '</g>')
    g.append(sparkle(110, 560, 22, t)); g.append(sparkle(980, 520, 26, t, 1.7)); g.append(sparkle(990, 1330, 20, t, 3.3)); g.append(sparkle(90, 1300, 18, t, 5))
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
        parts.append(f'<g opacity="{1-a:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}{caption(*CAPTIONS[prev], 9) if CAPTIONS[prev] else ""}</g>')
        parts.append(f'<g opacity="{a:.3f}">{stage_bg(i, t)}</g>')
    else:
        parts.append(stage_bg(i, t))
    parts.append(f'<g opacity="{a:.3f}">{SCENE_FN[i](lt, t)}</g>')
    if CAPTIONS[i]: parts.append(caption(*CAPTIONS[i], lt))
    parts.append(top_board(t, i, lt))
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
