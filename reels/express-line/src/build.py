#!/usr/bin/env python3
"""Third Hand AI reel: "Take the Express Line" (subway map).
Story: the Local line to a quote request has 9 stops; the Express line has 3 (button up top + sticky on mobile,
starting price + 3-field form, instant reply). Example business: Clearwater Pool Care (labelled example).
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (SMont*, SBarlow*, SMono)."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people import figure, shade, limb

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#1A1D26'; NAVY = '#1B2340'; NAVY2 = '#283257'; NAVYL = '#3A4466'
BLUE = '#2A73D9'; BLUED = '#1450A8'; GREEN = '#1A845C'; GREEND = '#12684A'; GREENL = '#2BBF7F'
RED = '#E0452B'; REDD = '#B8321C'; YEL = '#FFC72C'; ORANGE = '#F28C28'; PURPLE = '#7B5CD6'
WHITE = '#FFFFFF'; GREY = '#5F5C58'; LGREY = '#B8C0D8'; PALE = '#F4F3F1'; STEEL = '#E3E8EF'

SCENE_LEN = 3.5
SCENES = [(k * SCENE_LEN, (k + 1) * SCENE_LEN) for k in range(7)]
DUR = SCENES[-1][1]
FADE = 0.35
STAGE_TOP, BAND_TOP = 516, 1456
FLOOR_Y = 1432

PAPERS = ['#F4F1E8', '#FCEDE8', '#E6F2EC', '#E8F0FC', '#FFF4DC', '#ECE8FA', BLUE]
# top strip per scene: (roundel letters, title, pill text, line colour, stops, progress function of lt -> stops passed)
def _p_loop(lt): return ((lt * 1.4) % 5.0)
TOP = [
    (['E', 'L'], 'Route to a quote', '3 OR 9?', GREEN, 3, lambda lt: min(4.0, lt * 1.6)),
    (['L'], 'LOCAL to Quote request', None, RED, 9, lambda lt: min(9.0, 0.2 + lt * 2.3)),
    (['E'], 'EXPRESS to Quote request', 'STOP 1 OF 3', GREEN, 3, lambda lt: min(1.0, lt * 1.6)),
    (['E'], 'EXPRESS to Quote request', 'STOP 2 OF 3', GREEN, 3, lambda lt: min(2.0, 1.0 + lt * 1.6)),
    (['E'], 'EXPRESS to Quote request', 'STOP 3 OF 3', GREEN, 3, lambda lt: min(3.0, 2.0 + lt * 1.6)),
    (['E'], 'EXPRESS to Quote request', 'ARRIVED', GREEN, 3, lambda lt: min(4.0, 3.0 + lt * 1.6)),
    (['E'], 'EXPRESS by Third Hand AI', 'NOW BOARDING', GREEN, 3, lambda lt: min(4.0, lt * 1.6)),
]
ROUNDEL_COL = {'E': GREEN, 'L': RED}
CAPTIONS = [
    ('How many stops between *your site* and *a quote request?*', 'route', BLUE, BLUED),
    ('She wants a pool quote. *The Local line: 9 stops.*', 'pool', RED, REDD),
    ('Stop 1: a *Get a quote* button up top. *Sticky on mobile.*', 'tap', GREEN, GREEND),
    ('Stop 2: a *starting price* and a *3-field form.*', 'form', GREEN, GREEND),
    ('Stop 3: an *instant reply* that says when you\'ll call.', 'chat', GREEN, GREEND),
    ('Fewer stops, *fewer chances to get off* the train.', 'train', PURPLE, '#5A3EB0'),
    ('Fewer stops between *hello* and *a quote request.*', 'route', YEL, BLUED),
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
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k*2):.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

# ---------------- icons (about 48x48, centred) ----------------
def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    sw = 'fill="none" stroke="%s" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"' % c
    if kind == 'route':
        g += (f'<path d="M-14,14 L-14,-2 L2,-18 L16,-18" {sw}/><circle cx="-14" cy="16" r="7" fill="{c}"/>'
              f'<circle cx="17" cy="-18" r="7" fill="{c}"/>')
    elif kind == 'pool':
        for yy in (-10, 4, 18):
            g += f'<path d="M-22,{yy} q5.5,-7 11,0 t11,0 t11,0 t11,0" {sw}/>'
        g += f'<path d="M-8,-12 V-24 H6" {sw}/>'
    elif kind == 'tap':
        g += (f'<path d="M-4,20 L-16,4 Q-19,-1 -13,-2 L-6,6 V-18 Q-6,-23 -1,-23 Q4,-23 4,-18 V-4 L16,-1 Q21,1 20,7 L17,20 Z" '
              f'fill="none" stroke="{c}" stroke-width="4.5" stroke-linejoin="round"/>')
    elif kind == 'form':
        g += f'<rect x="-18" y="-22" width="36" height="44" rx="5" {sw}/>'
        for yy in (-10, 2, 13):
            g += f'<path d="M-9,{yy} H9" {sw}/>'
    elif kind == 'chat':
        g += (f'<path d="M-20,-16 H20 Q24,-16 24,-12 V8 Q24,12 20,12 H-4 L-14,21 V12 H-20 Q-24,12 -24,8 V-12 Q-24,-16 -20,-16 Z" '
              f'fill="none" stroke="{c}" stroke-width="4.5" stroke-linejoin="round"/>'
              f'<circle cx="-10" cy="-2" r="3.5" fill="{c}"/><circle cx="0" cy="-2" r="3.5" fill="{c}"/><circle cx="10" cy="-2" r="3.5" fill="{c}"/>')
    elif kind == 'train':
        g += (f'<rect x="-16" y="-22" width="32" height="34" rx="8" {sw}/><path d="M-16,-6 H16" {sw}/>'
              f'<circle cx="-8" cy="4" r="3" fill="{c}"/><circle cx="8" cy="4" r="3" fill="{c}"/>'
              f'<path d="M-10,13 L-16,22 M10,13 L16,22" {sw}/>')
    elif kind == 'check':
        g += f'<path d="M-15,0 l10,11 l20,-22" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'phone':
        g += (f'<path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z" '
              f'transform="translate(-24,-24) scale(2)" fill="{c}"/>')
    elif kind == 'eye':
        g += (f'<path d="M-24,0 Q0,-24 24,0 Q0,24 -24,0 Z" fill="none" stroke="{c}" stroke-width="4.5" stroke-linejoin="round"/>'
              f'<circle cx="0" cy="0" r="8" fill="{c}"/>')
    elif kind == 'pin':
        g += (f'<path d="M0,22 Q-18,2 -18,-6 A18,18 0 1 1 18,-6 Q18,2 0,22 Z" fill="none" stroke="{c}" stroke-width="4.5" stroke-linejoin="round"/>'
              f'<circle cx="0" cy="-6" r="6" fill="{c}"/>')
    elif kind == 'tag':
        g += (f'<path d="M-20,-18 H2 L22,2 L2,22 L-20,0 Z" fill="none" stroke="{c}" stroke-width="4.5" stroke-linejoin="round"/>'
              f'<circle cx="-9" cy="-7" r="4" fill="{c}"/>')
    elif kind == 'clock':
        g += (f'<circle r="21" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M0,-12 V0 L9,7" {sw}/>')
    return g + '</g>'

def roundel(x, y, r, letter, col, ring=WHITE):
    sz = int(r * 1.25)
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{col}" stroke="{ring}" stroke-width="{max(3, r*0.09):.1f}"/>'
            + T(x, y + sz * 0.36, letter, 'SBarlowXB', sz, WHITE))

def pill(xc, y, text, font, size, fill, col, pad=26, h=None, stroke=None, anchor='middle'):
    """text pill; returns (svg, width). y = vertical centre"""
    w = tw(text, font, size) + pad * 2
    h = h or size * 1.5
    x0 = xc - w / 2 if anchor == 'middle' else (xc - w if anchor == 'end' else xc)
    st = f' stroke="{stroke}" stroke-width="4"' if stroke else ''
    return (f'<rect x="{x0:.1f}" y="{y-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{fill}"{st}/>'
            + T(x0 + w / 2, y + size * 0.35, text, font, size, col)), w

# ---------------- generic route (horizontal) ----------------
def route_h(x0, x1, y, n, col, prog, base, lw=16, dot=14, ends=True, end_fill=WHITE, pulse_t=0.0):
    """n stops between two end stations. prog in stops passed (0..n+1)."""
    g = [f'<path d="M{x0},{y} H{x1}" stroke="{base}" stroke-width="{lw}" stroke-linecap="round"/>']
    seg = (x1 - x0) / (n + 1)
    px = x0 + seg * clamp(prog, 0, n + 1)
    if prog > 0:
        g.append(f'<path d="M{x0},{y} H{px:.1f}" stroke="{col}" stroke-width="{lw}" stroke-linecap="round"/>')
    cur = int(math.floor(prog + 1e-6))
    for k in range(1, n + 1):
        xx = x0 + seg * k
        passed = prog >= k - 1e-6
        if passed and k == cur and prog < n + 1:
            pr = dot + 6 + 6 * (0.5 + 0.5 * math.sin(pulse_t * 7))
            g.append(f'<circle cx="{xx:.1f}" cy="{y}" r="{pr:.1f}" fill="{col}" opacity="0.3"/>')
        g.append(f'<circle cx="{xx:.1f}" cy="{y}" r="{dot}" fill="{col if passed else WHITE}" stroke="{col if passed else base}" stroke-width="5"/>')
        if passed:
            g.append(f'<circle cx="{xx:.1f}" cy="{y}" r="{dot*0.4:.1f}" fill="{WHITE}"/>')
    if ends:
        for k, xx in ((0, x0), (n + 1, x1)):
            done = prog >= k - 1e-6
            g.append(f'<rect x="{xx-dot-6}" y="{y-dot-6}" width="{2*dot+12}" height="{2*dot+12}" rx="{dot*0.6:.1f}" '
                     f'fill="{end_fill}" stroke="{col if done else base}" stroke-width="6"/>')
    return ''.join(g)

# ---------------- top: line diagram strip (like the map above train doors) ----------------
def top_strip(t, i, lt):
    letters, title, ptxt, col, n, pf = TOP[i]
    prog = pf(lt)
    g = [f'<rect x="0" y="0" width="{W}" height="{STAGE_TOP}" fill="{NAVY}"/>',
         f'<rect x="18" y="16" width="{W-36}" height="282" rx="22" fill="{NAVY2}" stroke="#121830" stroke-width="4"/>']
    x = 82
    for L in letters:
        g.append(roundel(x, 88, 42, L, ROUNDEL_COL[L]))
        x += 96
    if i == 1:  # live counter on the local line
        ptxt = f'STOP {min(9, max(1, int(prog)))} OF 9'
    pw_max = 300
    tx = x - 28
    tsize = fit(title, 'SBarlowXB', 54, 1044 - pw_max - 30 - tx)
    g.append(T(tx, 106, title, 'SBarlowXB', tsize, WHITE, 'start', 'letter-spacing="1"'))
    if ptxt:
        pc = GREENL if ptxt in ('ARRIVED', 'NOW BOARDING') else YEL
        p, pw = pill(1040, 88, ptxt, 'SBarlowXB', 40, '#121830', pc, pad=24, h=64, stroke=pc, anchor='end')
        assert pw <= pw_max + 1, (ptxt, pw)
        g.append(p)
    # route
    g.append(route_h(100, 980, 192, n, col, prog, NAVYL, lw=14, dot=13, end_fill=NAVY2, pulse_t=t))
    g.append(T(64, 264, 'Your site', 'SMontSemi', 30, LGREY, 'start'))
    g.append(T(1016, 264, 'Quote request', 'SMontSemi', 30, LGREY, 'end'))
    # thin coloured rule under the panel (multi-colour, static)
    for k, c in enumerate([GREEN, RED, YEL, BLUE, PURPLE]):
        g.append(f'<rect x="{18 + k*208.8:.1f}" y="306" width="208.8" height="10" fill="{c}"/>')
    return ''.join(g)

# ---------------- caption: station name sign ----------------
def caption(cap, lt):
    if not cap: return ''
    text, kind, col, hlc = cap
    k = pop(lt, 0.05, 0.4)
    x0, y0, w, h = 40, 334, 1000, 166
    parts = []; hl = False
    for p in text.split('*'):
        if p: parts.append((p, hl))
        hl = not hl
    size = 46; maxw = w - 186 - 30
    words = [(wd, hlb) for seg, hlb in parts for wd in seg.split(' ') if wd]
    def wrap(sz):
        lines = [[]]; cur = 0
        for wd, hlb in words:
            ww = tw(wd + ' ', 'SMontXB', sz)
            if cur + ww - tw(' ', 'SMontXB', sz) > maxw and lines[-1]:
                lines.append([]); cur = 0
            lines[-1].append((wd, hlb)); cur += ww
        return lines
    lines = wrap(size)
    while len(lines) > 2: size -= 1; lines = wrap(size)
    assert size >= 40, (text, size)
    for ln in lines:
        assert tw(' '.join(w_ for w_, _ in ln), 'SMontXB', size) <= maxw
    cid = f'capclip{abs(hash(text)) % 100000}'
    inner = [f'<clipPath id="{cid}"><rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="22"/></clipPath>',
             f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="22" fill="{WHITE}"/>',
             f'<g clip-path="url(#{cid})"><rect x="{x0}" y="{y0+h-16}" width="{w}" height="16" fill="{col}"/></g>',
             f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="22" fill="none" stroke="{INK}" stroke-width="5"/>',
             f'<circle cx="{x0+92}" cy="{y0+(h-12)/2+2}" r="56" fill="{col}"/>',
             icon(kind, x0 + 92, y0 + (h - 12) / 2 + 2, 1.45, WHITE)]
    lh = size * 1.22
    cy = y0 + (h - 12) / 2 + 2
    ty = cy - (len(lines) - 1) * lh / 2 + size * 0.36
    for li, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{hlc if hlb else INK}">{esc(wd)} </tspan>' for wd, hlb in ln)
        inner.append(f'<text x="{x0+176}" y="{ty+li*lh:.1f}" font-family="SMontXB" font-size="{size}" text-anchor="start" xml:space="preserve">{spans}</text>')
    dy = (1 - ease(k)) * 30
    return f'<g opacity="{clamp(k*1.5):.3f}" transform="translate(0,{dy:.1f})">{"".join(inner)}</g>'

# ---------------- bottom: platform with a train passing through ----------------
def train_car(x, y, w, col, letter, t, seed):
    """car body from (x, y) width w, height 190"""
    h = 176
    g = [f'<rect x="{x:.1f}" y="{y}" width="{w}" height="{h}" rx="26" fill="{STEEL}" stroke="{INK}" stroke-width="5"/>',
         f'<rect x="{x+6:.1f}" y="{y+128}" width="{w-12}" height="20" fill="{col}"/>']
    # windows with riders
    for k, wx in enumerate((x + 28, x + 138, x + 248)):
        if wx + 90 > x + w - 24: break
        wid = f'w{seed}_{k}'
        g.append(f'<clipPath id="{wid}"><rect x="{wx:.1f}" y="{y+26}" width="90" height="78" rx="12"/></clipPath>')
        g.append(f'<rect x="{wx:.1f}" y="{y+26}" width="90" height="78" rx="12" fill="#3B4A68"/>')
        if (seed + k) % 3 != 1:
            hx = wx + 45 + ((seed * 7 + k * 13) % 20 - 10)
            hc = ['#C68863', '#8D5A3B', '#E8B892', '#5C3A24'][(seed + k) % 4]
            sc = [ORANGE, BLUE, GREENL, YEL, PURPLE][(seed * 3 + k) % 5]
            g.append(f'<g clip-path="url(#{wid})"><path d="M{hx-30:.1f},{y+110} Q{hx-30:.1f},{y+80} {hx:.1f},{y+80} Q{hx+30:.1f},{y+80} {hx+30:.1f},{y+110} Z" fill="{sc}"/>'
                     f'<circle cx="{hx:.1f}" cy="{y+62}" r="16" fill="{hc}"/></g>')
        g.append(f'<rect x="{wx:.1f}" y="{y+26}" width="90" height="78" rx="12" fill="none" stroke="{INK}" stroke-width="4"/>')
    # roundel on the car side (inside the body, clear of the windows)
    rx_ = x + w - 38
    g.append(roundel(rx_, y + 66, 22, letter, ROUNDEL_COL[letter]))
    # wheels (bogies) inside the band
    for bx in (x + 70, x + w - 70):
        g.append(f'<circle cx="{bx-22:.1f}" cy="{y+h+16}" r="12" fill="{INK}"/><circle cx="{bx+22:.1f}" cy="{y+h+16}" r="12" fill="{INK}"/>')
    return ''.join(g)

def bottom_band(t, i):
    g = []
    wall_top, tun_top, tun_bot = BAND_TOP + 14, 1560, 1810
    g.append(f'<rect x="0" y="{BAND_TOP}" width="{W}" height="14" fill="{NAVY}"/>')
    # tiled wall with a line stripe and station plaques
    g.append(f'<rect x="0" y="{wall_top}" width="{W}" height="{tun_top-wall_top}" fill="#F2F0EA"/>')
    for yy in range(wall_top + 22, tun_top, 22):
        g.append(f'<path d="M0,{yy} H{W}" stroke="#DCD8CE" stroke-width="2"/>')
    for r_, yy in enumerate(range(wall_top, tun_top, 22)):
        off = 0 if r_ % 2 == 0 else 22
        for xx in range(off, W, 44):
            g.append(f'<path d="M{xx},{yy} V{min(yy+22, tun_top)}" stroke="#DCD8CE" stroke-width="2"/>')
    g.append(f'<rect x="0" y="{wall_top+30}" width="{W}" height="16" fill="{GREEN if i != 1 else RED}"/>')
    for px in (110, 680):
        g.append(f'<rect x="{px}" y="{wall_top+10}" width="290" height="58" rx="10" fill="{NAVY}" stroke="{INK}" stroke-width="3"/>')
        g.append(T(px + 145, wall_top + 51, 'QUOTE REQUEST', 'SBarlowXB', 34, WHITE, 'middle', 'letter-spacing="1"'))
    g.append(f'<rect x="0" y="{tun_top-8}" width="{W}" height="8" fill="#B9B4A6"/>')
    # tunnel
    g.append(f'<rect x="0" y="{tun_top}" width="{W}" height="{tun_bot-tun_top}" fill="#2A2F3A"/>')
    for k in range(12):   # chase lights along the tunnel wall
        lx = 45 + k * 90
        on = int(t * 9 - k) % 6 == 0
        g.append(f'<rect x="{lx-14}" y="{tun_top+10}" width="28" height="10" rx="5" fill="{YEL if on else "#4A5060"}"/>')
    # rail
    g.append(f'<rect x="0" y="{tun_bot-10}" width="{W}" height="8" fill="#8C93A3"/>')
    # train: endless line of cars scrolling right
    cw, gap, speed = 420, 36, 260
    period = cw + gap
    off = (t * speed) % period
    letter = 'L' if i == 1 else 'E'
    col = RED if i == 1 else GREEN
    g.append(f'<clipPath id="tun"><rect x="0" y="{tun_top+26}" width="{W}" height="{tun_bot-tun_top-26}"/></clipPath><g clip-path="url(#tun)">')
    base_idx = int((t * speed) // period)
    for k in range(-1, 4):
        cx = off - period + k * period
        g.append(f'<rect x="{cx+cw-8:.1f}" y="{tun_top+120}" width="{gap+16}" height="20" fill="#4A5060"/>')
        g.append(train_car(cx, tun_top + 36, cw, col, letter, t, (base_idx - k) % 97))
    g.append('</g>')
    # platform with a tactile edge
    g.append(f'<rect x="0" y="{tun_bot}" width="{W}" height="{H-tun_bot}" fill="#A6ACB6"/>')
    g.append(f'<rect x="0" y="{tun_bot}" width="{W}" height="10" fill="#6B7280"/>')
    g.append(f'<rect x="0" y="{tun_bot+10}" width="{W}" height="40" fill="{YEL}"/>')
    for xx in range(14, W, 28):
        for yy in (tun_bot + 21, tun_bot + 39):
            g.append(f'<circle cx="{xx}" cy="{yy}" r="5" fill="#E0A800"/>')
    # platform floor: moving direction arrows (painted, scrolling with the train)
    fy = tun_bot + 50
    g.append(f'<clipPath id="plat"><rect x="0" y="{fy+14}" width="{W}" height="{H-fy-24}"/></clipPath>')
    off2 = (t * 120) % 120
    arr = ''.join(f'<path d="M{x0:.1f},{fy+22} l20,18 l-20,18" fill="none" stroke="#7E8592" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
                  for x0 in [off2 - 120 + k * 120 for k in range(11)])
    g.append(f'<g clip-path="url(#plat)">{arr}</g>')
    return ''.join(g)

# ---------------- stage pieces ----------------
def stage_bg(i, t):
    p = PAPERS[i]
    g = [f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="{p}"/>']
    if i < 6:
        gl = shade(p, 0.95)
        for xx in range(60, W, 60):
            g.append(f'<path d="M{xx},{STAGE_TOP} V{BAND_TOP}" stroke="{gl}" stroke-width="2"/>')
        for yy in range(STAGE_TOP + 44, BAND_TOP, 60):
            g.append(f'<path d="M0,{yy} H{W}" stroke="{gl}" stroke-width="2"/>')
    return ''.join(g)

CUSTOMER = dict(skin='#8D5A3B', hair='#1E1410', hairstyle='long', outfit='jacket', jacket='#E0702F', tee='#F7F3E8',
                trousers='#2F3E5C', shoes='#FFFFFF', sole=GREENL, earrings=True)

def customer(x, pose, mood, t, s=0.8, glow=False):
    return figure(x, FLOOR_Y, s, CUSTOMER, pose, t, mood, phone_glow=glow, sway_amt=0.6)

def sparkle(x, y, r, t, ph=0, c=YEL):
    k = 0.6 + 0.4 * math.sin(t * 5 + ph)
    rr = r * k
    return f'<path d="M{x},{y-rr:.1f} Q{x},{y} {x+rr:.1f},{y} Q{x},{y} {x},{y+rr:.1f} Q{x},{y} {x-rr:.1f},{y} Q{x},{y} {x},{y-rr:.1f} Z" fill="{c}"/>'

def poly_len(pts):
    return sum(math.hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(pts, pts[1:]))

def poly_at(pts, d):
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0]-a[0], b[1]-a[1])
        if d <= L: return (a[0] + (b[0]-a[0]) * d / L, a[1] + (b[1]-a[1]) * d / L)
        d -= L
    return pts[-1]

def poly_upto(pts, d):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        L = math.hypot(b[0]-a[0], b[1]-a[1])
        if d <= L:
            out.append((a[0] + (b[0]-a[0]) * d / L, a[1] + (b[1]-a[1]) * d / L)); return out
        out.append(b); d -= L
    return out

def pathd(pts): return 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)

# ---------------- scenes ----------------
EXP_Y = 790
LOCAL_PTS = [(140, EXP_Y), (140, 1000), (260, 1120), (440, 1120), (560, 1240), (720, 1240), (840, 1120), (940, 1120), (940, EXP_Y)]

def map_line(pts, col, prog_frac, n, t, lw=26, dot=15):
    """a line on the big map: grey base, coloured fill up to prog_frac, n evenly spaced stops"""
    Ltot = poly_len(pts)
    g = [f'<path d="{pathd(pts)}" stroke="{shade(col,1.0)}" stroke-opacity="0.25" stroke-width="{lw}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>']
    d = Ltot * clamp(prog_frac)
    if d > 1:
        g.append(f'<path d="{pathd(poly_upto(pts, d))}" stroke="{col}" stroke-width="{lw}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    for k in range(1, n + 1):
        dk = Ltot * k / (n + 1)
        x, y = poly_at(pts, dk)
        passed = d >= dk
        if passed and d - dk < Ltot / (n + 1):
            pr = dot + 8 + 5 * (0.5 + 0.5 * math.sin(t * 7))
            g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{pr:.1f}" fill="{col}" opacity="0.28"/>')
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{dot}" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>')
    return ''.join(g)

def scene1(lt, t):
    g = []
    # decorative corner lines (not touching anything)
    g.append(f'<path d="M1080,1330 H1010 L960,1380 H860" stroke="{BLUE}" stroke-width="22" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
             f'<circle cx="860" cy="1380" r="15" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<path d="M0,1380 H120 L170,1330 H230" stroke="{ORANGE}" stroke-width="22" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
             f'<circle cx="230" cy="1330" r="15" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>')
    # local (slow) and express (fast) lines
    lp = (lt * 0.16) % 1.0 if lt > 0.2 else 0
    ep = clamp((lt - 0.2) * 0.75) if lt < 2.2 else ((lt - 2.2) * 0.75) % 1.0
    g.append(map_line(LOCAL_PTS, RED, lp, 9, t))
    g.append(map_line([(140, EXP_Y), (940, EXP_Y)], GREEN, ep, 3, t))
    # terminal stations
    for x in (140, 940):
        g.append(f'<circle cx="{x}" cy="{EXP_Y}" r="34" fill="{WHITE}" stroke="{INK}" stroke-width="7"/>')
    g.append(icon('pin', 140, EXP_Y, 0.9, INK))
    g.append(icon('form', 940, EXP_Y, 0.8, INK))
    g.append(T(140, EXP_Y - 62, 'Your site', 'SMontXB', 36, INK))
    g.append(T(1040, EXP_Y - 62, 'Quote request', 'SMontXB', 36, INK, 'end'))
    # line tags
    k1 = pop(lt, 0.3, 0.4); k2 = pop(lt, 0.6, 0.4)
    tag_e = roundel(400, 630, 30, 'E', GREEN, INK) + T(444, 642, 'Express: 3 stops', 'SMontXB', 36, GREEND, 'start')
    g.append(f'<g opacity="{k1:.3f}">{tag_e}</g>')
    tag_l = roundel(400, 960, 30, 'L', RED, INK) + T(444, 972, 'Local: 9 stops', 'SMontXB', 36, REDD, 'start')
    g.append(f'<g opacity="{k2:.3f}">{tag_l}</g>')
    return ''.join(g)

LOCAL_STOPS = ['Homepage', 'Scroll', 'Menu', 'Services', 'Scroll again', 'Contact page', 'Find the form', 'Fill 12 fields', 'Wait and wonder']

def scene2(lt, t):
    g = []
    # vertical local line
    lx, y0, step = 620, 578, 100
    y1 = y0 + step * 8
    prog = min(9.0, 0.2 + lt * 2.3)
    g.append(f'<path d="M{lx},{y0} V{y1}" stroke="{RED}" stroke-opacity="0.25" stroke-width="22" stroke-linecap="round"/>')
    py = y0 + step * clamp(prog - 1, 0, 8)
    if prog >= 1:
        g.append(f'<path d="M{lx},{y0} V{py:.1f}" stroke="{RED}" stroke-width="22" stroke-linecap="round"/>')
    for k, lab in enumerate(LOCAL_STOPS):
        yy = y0 + step * k
        passed = prog >= k + 1
        cur = passed and prog < k + 2 and prog < 9
        if cur or (k == 8 and passed):
            pr = 24 + 5 * (0.5 + 0.5 * math.sin(t * 7))
            g.append(f'<circle cx="{lx}" cy="{yy}" r="{pr:.1f}" fill="{RED}" opacity="0.28"/>')
        g.append(f'<circle cx="{lx}" cy="{yy}" r="16" fill="{RED if passed else WHITE}" stroke="{INK}" stroke-width="5"/>')
        g.append(T(lx - 42, yy + 11, str(k + 1), 'SBarlowXB', 32, REDD if passed else GREY, 'end'))
        g.append(T(lx + 40, yy + 12, lab, 'SMontBold' if passed else 'SMontSemi', 34, INK if passed else GREY, 'start'))
    # thought bubble
    k = pop(lt, 0.9, 0.4)
    bub = (f'<rect x="50" y="600" width="440" height="200" rx="40" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>' +
           T(270, 686, 'I just want', 'SMontXB', 44, INK) + T(270, 744, 'a pool quote!', 'SMontXB', 44, REDD) +
           f'<circle cx="262" cy="840" r="14" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>'
           f'<circle cx="246" cy="880" r="9" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>')
    g.append(popg(bub, 270, 700, k))
    g.append(customer(230, 'hold_phone', 'worried', t, s=0.78, glow=True))
    return ''.join(g)

PHONE = (70, 556, 450, 870)   # x, y, w, h

def site_screen(sx, sy, sw, sh, scroll, t, sticky=True, pressed=0.0):
    """mock Clearwater Pool Care mobile page, clipped to the screen"""
    g = [f'<clipPath id="scr"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="34"/></clipPath><g clip-path="url(#scr)">',
         f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{WHITE}"/>']
    c = f'<clipPath id="scr2"><rect x="{sx}" y="{sy+48}" width="{sw}" height="{sh-48}"/></clipPath><g clip-path="url(#scr2)"><g transform="translate(0,{44-scroll:.1f})">'
    cx = sx + sw / 2
    c += f'<rect x="{sx}" y="{sy}" width="{sw}" height="136" fill="{WHITE}"/>'
    c += T(cx, sy + 66, 'Clearwater Pool Care', 'SMontXB', fit('Clearwater Pool Care', 'SMontXB', 32, sw - 40), BLUED)
    p, _ = pill(cx, sy + 108, 'EXAMPLE', 'SBarlowXB', 30, '#FFF4DC', '#8A5A00', pad=16, h=40)
    c += p
    # hero: pool water with moving waves
    hy = sy + 140
    c += f'<rect x="{sx}" y="{hy}" width="{sw}" height="230" fill="#4FB3E8"/>'
    for k, yy in enumerate((hy + 30, hy + 206)):  # waves above and below the headline, never behind it
        o = (t * 40 + k * 30) % 60
        c += f'<path d="M{sx-60+o:.1f},{yy} ' + ' '.join(f'q15,-12 30,0 t30,0' for _ in range(10)) + '" fill="none" stroke="#BFE7FA" stroke-width="5" stroke-linecap="round"/>'
    c += T(cx, hy + 104, 'Clean pool,', 'SMontBlack', 44, WHITE) + T(cx, hy + 158, 'zero work.', 'SMontBlack', 44, WHITE)
    # above-the-fold buttons
    by = hy + 260
    bw = sw - 60
    sc = 1 - 0.05 * clamp(pressed)
    btn = (f'<rect x="{sx+30}" y="{by}" width="{bw}" height="84" rx="42" fill="{GREEN}"/>' +
           T(cx, by + 55, 'Get a quote', 'SMontXB', 38, WHITE))
    c += f'<g transform="translate({cx},{by+42}) scale({sc:.3f}) translate({-cx},{-by-42})">{btn}</g>'
    c += (f'<rect x="{sx+30}" y="{by+104}" width="{bw}" height="76" rx="38" fill="{WHITE}" stroke="{GREEN}" stroke-width="5"/>' +
          icon('phone', sx + 110, by + 142, 0.6, GREEN) + T(cx + 20, by + 154, 'Call now', 'SMontXB', 34, GREEN))
    # below the fold: placeholder service cards
    yy = by + 220
    for k, colr in enumerate(['#E8F0FC', '#E6F2EC', '#FFF4DC', '#E8F0FC', '#E6F2EC', '#FFF4DC']):
        c += f'<rect x="{sx+24}" y="{yy}" width="{sw-48}" height="150" rx="18" fill="{colr}"/>'
        c += f'<rect x="{sx+48}" y="{yy+30}" width="90" height="90" rx="14" fill="{[BLUE, GREEN, YEL][k%3]}"/>'
        c += f'<rect x="{sx+160}" y="{yy+42}" width="{sw-240}" height="20" rx="10" fill="#BCC4D2"/><rect x="{sx+160}" y="{yy+84}" width="{sw-300}" height="20" rx="10" fill="#D5DAE3"/>'
        yy += 172
    c += '</g></g>'
    g.append(c)
    g.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="48" fill="{PALE}"/>'
             + T(sx + 34, sy + 38, '9:41', 'SMontBold', 30, INK, 'start')
             + ''.join(f'<rect x="{sx+sw-96+k*14}" y="{sy+34-k*6}" width="9" height="{8+k*6}" rx="2" fill="{INK}"/>' for k in range(3))
             + f'<rect x="{sx+sw-48}" y="{sy+18}" width="30" height="18" rx="4" fill="none" stroke="{INK}" stroke-width="3"/><rect x="{sx+sw-45}" y="{sy+21}" width="20" height="12" rx="2" fill="{INK}"/>')
    if sticky:
        k = clamp(scroll / 120)
        stb = sy + sh - 120
        g.append(f'<g opacity="{k:.3f}"><rect x="{sx}" y="{stb}" width="{sw}" height="120" fill="{NAVY}"/>'
                 f'<rect x="{sx+24}" y="{stb+20}" width="96" height="72" rx="36" fill="{WHITE}"/>' +
                 icon('phone', sx + 72, stb + 56, 0.62, GREEN) +
                 f'<rect x="{sx+136}" y="{stb+20}" width="{sw-160}" height="72" rx="36" fill="{GREEN}"/>' +
                 T(sx + 136 + (sw - 160) / 2, stb + 67, 'Get a quote', 'SMontXB', fit('Get a quote', 'SMontXB', 32, sw - 200), WHITE) + '</g>')
    g.append('</g>')
    return ''.join(g)

def phone_frame(x, y, w, h, inner):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="56" fill="{INK}"/>' + inner +
            f'<rect x="{x+w/2-60:.0f}" y="{y+29}" width="120" height="22" rx="11" fill="#000000"/>')

def stop_sign(cx, y, num, lines, col, size=52):
    g = roundel(cx, y, 58, str(num), col, INK)
    for k, ln in enumerate(lines):
        g += T(cx, y + 120 + k * size * 1.12, ln, 'SMontBlack', size, INK)
    return g

def chip(x, y, w, h, ic, lines, col, size=36):
    g = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="24" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
         f'<circle cx="{x+62}" cy="{y+h/2:.1f}" r="38" fill="{col}"/>' + icon(ic, x + 62, y + h / 2, 1.05, WHITE))
    lh = size * 1.18
    ty = y + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for k, ln in enumerate(lines):
        assert tw(ln, 'SMontXB', size) <= w - 130, ln
        g += T(x + 118, ty + k * lh, ln, 'SMontXB', size, INK, 'start')
    return g

def scene3(lt, t):
    g = []
    x, y, w, h = PHONE
    scroll = 0 if lt < 1.3 else ease((lt - 1.3) / 1.2) * 380
    pressed = 0
    inner = site_screen(x + 16, y + 16, w - 32, h - 32, scroll, t)
    g.append(phone_frame(x, y, w, h, inner))
    k = pop(lt, 0.25, 0.4)
    g.append(popg(stop_sign(800, 640, 1, ['Button', 'up top'], GREEN), 800, 700, k))
    k2 = pop(lt, 0.6, 0.4)
    g.append(f'<g opacity="{k2:.3f}" transform="translate({(1-k2)*40:.1f},0)">' + chip(570, 900, 470, 170, 'eye', ['Seen without', 'scrolling'], BLUE) + '</g>')
    k3 = pop(lt, 1.6, 0.4)
    g.append(f'<g opacity="{k3:.3f}" transform="translate({(1-k3)*40:.1f},0)">' + chip(570, 1120, 470, 170, 'phone', ['Sticky on', 'mobile'], GREEN) + '</g>')
    g.append(sparkle(1010, 1350, 18, t))
    return ''.join(g)

FIELDS = [('Name', 'Maria'), ('Phone', '(352) 555-0142'), ('What you need', 'Weekly cleaning')]

def scene4(lt, t):
    g = []
    x0, y0, w, h = 50, 556, 600, 860
    g.append(f'<rect x="{x0+10}" y="{y0+12}" width="{w}" height="{h}" rx="32" fill="#00000022"/>')
    g.append(f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="32" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>')
    cx = x0 + w / 2
    g.append(T(x0 + 40, y0 + 78, 'Get a quote', 'SMontBlack', 48, INK, 'start'))
    p, pw = pill(x0 + w - 40, y0 + 62, 'EXAMPLE', 'SBarlowXB', 30, '#FFF4DC', '#8A5A00', pad=16, h=42, anchor='end')
    g.append(p)
    g.append(T(x0 + 40, y0 + 126, 'Clearwater Pool Care', 'SMontSemi', 32, GREY, 'start'))
    # price box
    kp = pop(lt, 0.3, 0.4)
    pb = (f'<rect x="{x0+40}" y="{y0+158}" width="{w-80}" height="124" rx="22" fill="#E6F2EC" stroke="{GREEN}" stroke-width="4"/>' +
          f'<circle cx="{x0+108}" cy="{y0+220}" r="38" fill="{GREEN}"/>' + icon('tag', x0 + 108, y0 + 220, 1.0, WHITE) +
          T(x0 + 166, y0 + 208, 'Weekly cleaning', 'SMontSemi', 32, GREEND, 'start') +
          T(x0 + 166, y0 + 254, 'from $40 a visit', 'SMontXB', 38, INK, 'start'))
    g.append(popg(pb, cx, y0 + 220, kp))
    # three fields, typed in one after another
    fy = y0 + 306
    for k, (lab, val) in enumerate(FIELDS):
        g.append(T(x0 + 40, fy + 34, lab, 'SMontBold', 32, INK, 'start'))
        g.append(f'<rect x="{x0+40}" y="{fy+48}" width="{w-80}" height="80" rx="16" fill="{PALE}" stroke="#9AA0AE" stroke-width="4"/>')
        st = 0.7 + k * 0.75
        n = int(clamp((lt - st) / 0.55) * len(val))
        txt = val[:n]
        if txt:
            g.append(T(x0 + 64, fy + 100, txt, 'SMontSemi', 34, INK, 'start'))
        if st <= lt < st + 0.75 and (t % 0.5) < 0.3:
            cxp = x0 + 66 + tw(txt, 'SMontSemi', 34)
            g.append(f'<rect x="{cxp:.1f}" y="{fy+68}" width="4" height="40" fill="{BLUE}"/>')
        if lt >= st + 0.6:
            g.append(f'<circle cx="{x0+w-82}" cy="{fy+88}" r="22" fill="{GREEN}"/>' + icon('check', x0 + w - 82, fy + 88, 0.6, WHITE))
        fy += 136
    # send button
    kb = pop(lt, 3.0, 0.3)
    bcol = GREEN
    g.append(f'<rect x="{x0+40}" y="{y0+h-118}" width="{w-80}" height="84" rx="42" fill="{bcol}"/>' +
             T(cx, y0 + h - 62, 'Send request', 'SMontXB', 38, WHITE))
    # sign + customer on the right
    k = pop(lt, 0.2, 0.4)
    g.append(popg(stop_sign(862, 636, 2, ['Price +', '3 fields'], GREEN, 46), 862, 700, k))
    g.append(customer(862, 'hold_phone', 'happy', t, s=0.8, glow=True))
    return ''.join(g)

def scene5(lt, t):
    g = []
    k0 = pop(lt, 0.3, 0.4)
    g.append(popg(stop_sign(220, 640, 3, ['Instant', 'reply'], GREEN, 50), 220, 700, k0))
    g.append(customer(220, 'hold_phone', 'happy', t, s=0.8, glow=True))
    # message card
    x0, y0, w, h = 420, 570, 620, 380
    k = pop(lt, 0.1, 0.4)
    card = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="34" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
            f'<circle cx="{x0+66}" cy="{y0+68}" r="36" fill="{BLUE}"/>' + icon('pool', x0 + 66, y0 + 68, 0.95, WHITE),
            T(x0 + 120, y0 + 64, 'Clearwater Pool Care', 'SMontXB', fit('Clearwater Pool Care', 'SMontXB', 32, w - 150), INK, 'start'),
            T(x0 + 120, y0 + 102, 'Text message, just now', 'SMontSemi', 30, GREY, 'start')]
    bx, by, bw, bh = x0 + 30, y0 + 140, w - 60, 210
    if lt < 1.0:
        card.append(f'<rect x="{bx}" y="{by}" width="190" height="90" rx="40" fill="#E9EDF3"/>')
        for d in range(3):
            yy = by + 45 - 8 * max(0, math.sin(t * 9 - d * 0.8))
            card.append(f'<circle cx="{bx+55+d*40}" cy="{yy:.1f}" r="11" fill="#8A92A6"/>')
    else:
        kk = pop(lt, 1.0, 0.3)
        msg = [f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="30" fill="#E8F0FC"/>']
        for li, ln in enumerate(['Thanks, Maria! Got your', 'request. We\'ll call you', 'by 3 PM today.']):
            assert tw(ln, 'SMontBold', 34) <= bw - 50, ln
            msg.append(T(bx + 26, by + 62 + li * 56, ln, 'SMontBold', 34, INK if li < 2 else BLUED, 'start'))
        card.append(popg(''.join(msg), bx + bw / 2, by + bh / 2, kk))
    g.append(popg(''.join(card), x0 + w / 2, y0 + h / 2, k))
    k2 = pop(lt, 1.4, 0.4)
    g.append(f'<g opacity="{k2:.3f}" transform="translate({(1-k2)*40:.1f},0)">' + chip(460, 1000, 580, 160, 'clock', ['Sent automatically,', 'day or night'], BLUE, 34) + '</g>')
    k3 = pop(lt, 1.9, 0.4)
    arr, aw = pill(750, 1290, 'Arrived: Quote request', 'SMontXB', 36, GREEN, WHITE, pad=34, h=96)
    g.append(popg(arr, 750, 1290, k3))
    g.append(sparkle(1015, 1220, 16, t, 1.3)); g.append(sparkle(480, 1225, 14, t, 2.6))
    return ''.join(g)

def compare_card(y0, letter, name, n, prog, col, dcol, pill_txt, pill_col, t):
    x0, w, h = 50, 980, 390
    g = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="32" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
         roundel(x0 + 80, y0 + 80, 44, letter, col, INK),
         T(x0 + 144, y0 + 100, name, 'SMontBlack', 52, dcol, 'start'),
         T(x0 + 144, y0 + 150, f'{n} stops to a quote request', 'SMontSemi', 32, GREY, 'start')]
    p, pw = pill(x0 + w - 36, y0 + 80, pill_txt, 'SBarlowXB', 40, pill_col, WHITE, pad=24, h=66, anchor='end')
    g.append(p)
    g.append(route_h(x0 + 80, x0 + w - 80, y0 + 246, n, col, prog, '#CFD5E0', lw=18, dot=17 if n == 3 else 15, pulse_t=t))
    g.append(T(x0 + 50, y0 + 330, 'Your site', 'SMontSemi', 32, GREY, 'start'))
    g.append(T(x0 + w - 50, y0 + 330, 'Quote request', 'SMontSemi', 32, GREY, 'end'))
    return ''.join(g)

def scene6(lt, t):
    g = []
    pe = min(4.0, lt * 2.2)
    pl = min(9.0, lt * 1.0)
    pt_e = 'ARRIVED' if pe >= 4.0 else f'STOP {max(1, int(pe))} OF 3'
    pt_l = f'STOP {max(1, int(pl))} OF 9'
    g.append(compare_card(570, 'E', 'Express', 3, pe, GREEN, GREEND, pt_e, GREEN if pe >= 4 else NAVY, t))
    g.append(compare_card(1010, 'L', 'Local', 9, pl, RED, REDD, pt_l, NAVY, t))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    lw = 540; lh = lw * 287 / 900
    k = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{k:.3f}"><image x="{540-lw/2}" y="{560}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    k2 = pop(lt, 0.25, 0.4)
    s1 = fit('Put your website', 'SMontBlack', 70, 960)
    g.append(f'<g opacity="{k2:.3f}">' + T(540, 840, 'Put your website', 'SMontBlack', s1, WHITE) +
             T(540, 922, 'on the express line.', 'SMontBlack', fit('on the express line.', 'SMontBlack', s1, 960), YEL) + '</g>')
    # mini express route
    k3 = pop(lt, 0.5, 0.4)
    prog = min(4.0, max(0, (lt - 0.6) * 1.8))
    rt = route_h(150, 930, 1040, 3, YEL, prog, '#5C93E3', lw=16, dot=16, end_fill=BLUE, pulse_t=t)
    seg = (930 - 150) / 4
    for kk, lab in enumerate(['Button', '3 fields', 'Reply']):
        rt += T(150 + seg * (kk + 1), 1104, lab, 'SMontBold', 32, WHITE)
    g.append(f'<g opacity="{k3:.3f}">{rt}</g>')
    k4 = pop(lt, 0.85, 0.4)
    pulse = 1 + 0.035 * math.sin(t * 5) * (lt > 1.3)
    btn = (f'<rect x="270" y="1158" width="540" height="110" rx="55" fill="{YEL}" stroke="{INK}" stroke-width="5"/>' +
           T(540, 1230, 'Send me a DM', 'SMontBlack', 48, INK))
    g.append(popg(f'<g transform="translate(540,1213) scale({pulse:.3f}) translate(-540,-1213)">{btn}</g>', 540, 1213, k4))
    k5 = pop(lt, 1.1, 0.4)
    g.append(f'<g opacity="{k5:.3f}">' + T(540, 1352, 'thirdhandai.com', 'SMontBold', 42, WHITE) + '</g>')
    g.append(sparkle(110, 760, 22, t)); g.append(sparkle(975, 720, 26, t, 1.7)); g.append(sparkle(985, 1330, 20, t, 3.3)); g.append(sparkle(95, 1300, 18, t, 5))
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
        # fade through: the old scene fades out fully before the new one fades in, so nothing overlaps
        out_a = clamp(1 - a * 2); a = clamp(a * 2 - 1)
        parts.append(stage_bg(prev, t))
        if out_a > 0:
            parts.append(f'<g opacity="{out_a:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}</g>')
        parts.append(f'<g opacity="{a:.3f}">{stage_bg(i, t)}</g>')
    else:
        parts.append(stage_bg(i, t))
    if a > 0: parts.append(f'<g opacity="{a:.3f}">{SCENE_FN[i](lt, t)}</g>')
    parts.append(top_strip(t, i, lt))
    if prev is not None:
        if out_a > 0: parts.append(f'<g opacity="{out_a:.3f}">{caption(CAPTIONS[prev], 9)}</g>')
    if a > 0: parts.append(caption(CAPTIONS[i], lt) if a >= 1 else f'<g opacity="{a:.3f}">{caption(CAPTIONS[i], lt)}</g>')
    parts.append(bottom_band(t, i))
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
