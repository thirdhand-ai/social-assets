#!/usr/bin/env python3
"""Third Hand AI reel: "One Page Per Service" (architect's blueprints).
Story: an example electrician (Ortiz Electric) lists every job in one paragraph on a single Services page.
A customer searching for an EV charger hits a wall of text and backs out. The blueprint redraws the site
with a page per main service: what it is, area served, job photos, a typical timeline and a quote button.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (BMont*, BArch, BMono*)."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people import figure, shade

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#1A1D26'; WHITE = '#FFFFFF'; GREY = '#5F5C58'; PALE = '#F4F3F1'
PAPER = '#174E9E'; PAPER2 = '#1D58AA'; CTA_BG = '#0E3D80'; NAVY = '#0B2C5C'; NAVY2 = '#123A73'
BLUE = '#2A73D9'; BLUED = '#1450A8'; YEL = '#FFC72C'; RED = '#FF7B72'; REDD = '#E5484D'
GREEN = '#1A845C'; GREENL = '#2BBF7F'; ORANGE = '#E87D1E'; PURPLE = '#7B5CD6'
BEIGE = '#F3E7C9'; MAT = '#1E5A4C'; MATL = '#2A6F5E'; SILVER = '#C9CEDA'

SCENES = [(0.0, 3.2), (3.2, 6.6), (6.6, 10.0), (10.0, 13.4), (13.4, 16.8), (16.8, 20.4), (20.4, 24.0)]
DUR = SCENES[-1][1]
FADE = 0.4
STAGE_TOP, BAND_TOP = 320, 1460
GROUND = 1432       # ground line people stand on
FEET = 1428

CAPTIONS = [
    None,
    ("Marco's site crams *every job into one paragraph.*", 'para', REDD),
    ('Someone needs one job and *hits a wall of text.*', 'search', ORANGE),
    ('The fix: give *each main service its own page.*', 'sitemap', GREEN),
    ('Say what it is, *where you work, and show the job.*', 'camera', BLUE),
    ('Add a typical timeline and *one button to get a quote.*', 'clock', PURPLE),
    None,
]
SHEET_TITLES = ['COVER SHEET', 'EXISTING: SERVICES PAGE', 'EXISTING: THE SEARCH', 'PROPOSED: SITE PLAN',
                'DETAIL A: EV CHARGER PAGE', 'DETAIL A: CONTINUED', 'ISSUED FOR BUILD']
STATUS = ['REVIEW', 'EXISTING', 'EXISTING', 'PROPOSED', 'DETAIL A', 'DETAIL A', '']

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def inout(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def back(x):
    x = clamp(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def fit(text, font, size, maxw, floor=30):
    while tw(text, font, size) > maxw and size > floor: size -= 1
    assert tw(text, font, size) <= maxw, (text, size, tw(text, font, size), maxw)
    return size

def TF(x, y, s, font, size, fill, maxw, anchor='middle', extra=''):
    return T(x, y, s, font, fit(s, font, size, maxw), fill, anchor, extra)

def popg(inner, cx, cy, k):
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k*2):.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

def fadein(inner, k, dx=0, dy=0):
    if k <= 0: return ''
    return f'<g opacity="{k:.3f}" transform="translate({(1-k)*dx:.1f},{(1-k)*dy:.1f})">{inner}</g>'

def ppath(pts, k, closed=False):
    """polyline through pts, drawn to fraction k of its length"""
    if closed: pts = pts + [pts[0]]
    segs = [math.dist(pts[j], pts[j + 1]) for j in range(len(pts) - 1)]
    tot = sum(segs); left = tot * clamp(k)
    d = f'M{pts[0][0]:.1f},{pts[0][1]:.1f}'
    for j, L in enumerate(segs):
        if left <= 0: break
        a, b = pts[j], pts[j + 1]
        f = min(1, left / L) if L else 1
        d += f' L{a[0]+(b[0]-a[0])*f:.1f},{a[1]+(b[1]-a[1])*f:.1f}'
        left -= L
    return d

def rectpts(x, y, w, h): return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]

# ---------------- icons (about 48x48, centred; line style) ----------------
def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    sw = 'fill="none" stroke="%s" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"' % c
    if kind == 'bolt':
        g += f'<path d="M4,-24 L-14,4 H0 L-6,24 L14,-6 H0 Z" fill="{c}" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>'
    elif kind == 'plug':      # EV charger
        g += (f'<rect x="-18" y="-22" width="24" height="40" rx="5" {sw}/><path d="M-12,-12 H0" {sw}/>'
              f'<path d="M-6,18 V22 Q-6,26 0,26 H12 Q18,26 18,20 V-2" {sw}/><path d="M13,-2 H23 M15,-10 V-2 M21,-10 V-2" {sw}/>')
    elif kind == 'bulb':
        g += f'<path d="M-8,10 Q-8,2 -14,-4 A15,15 0 1 1 14,-4 Q8,2 8,10 Z" {sw}/><path d="M-7,17 H7 M-4,23 H4" {sw}/>'
    elif kind == 'gen':
        g += (f'<rect x="-22" y="-14" width="44" height="30" rx="5" {sw}/><path d="M-14,-14 V-20 H14 V-14" {sw}/>'
              f'<path d="M2,-8 L-6,2 H2 L-2,10 L7,0 H0 Z" fill="{c}"/><path d="M-16,16 V22 M16,16 V22" {sw}/>')
    elif kind == 'panel':
        g += f'<rect x="-18" y="-24" width="36" height="48" rx="4" {sw}/>' + ''.join(
            f'<path d="M-10,{yy} H-3 M3,{yy} H10" {sw}/>' for yy in (-12, -2, 8)) + f'<path d="M0,-18 V16" stroke="{c}" stroke-width="3"/>'
    elif kind == 'pin':
        g += f'<path d="M0,24 C-8,12 -18,2 -18,-8 A18,18 0 0 1 18,-8 C18,2 8,12 0,24 Z" {sw}/><circle cx="0" cy="-8" r="6" fill="{c}"/>'
    elif kind == 'camera':
        g += f'<rect x="-22" y="-12" width="44" height="32" rx="5" {sw}/><path d="M-10,-12 L-6,-20 H6 L10,-12" {sw}/><circle cx="0" cy="4" r="9" {sw}/>'
    elif kind == 'clock':
        g += f'<circle r="21" {sw}/><path d="M0,-11 V0 L9,6" {sw}/>'
    elif kind == 'search':
        g += f'<circle cx="-5" cy="-5" r="14" {sw}/><path d="M6,6 L18,18" {sw}/>'
    elif kind == 'back':
        g += f'<path d="M16,0 H-16 M-4,-12 L-16,0 L-4,12" {sw}/>'
    elif kind == 'para':
        for yy, ww in ((-16, 40), (-5, 40), (6, 40), (17, 26)):
            g += f'<path d="M-20,{yy} h{ww}" {sw}/>'
    elif kind == 'sitemap':
        g += (f'<rect x="-9" y="-24" width="18" height="13" rx="2" {sw}/><path d="M0,-11 V-2 M-17,-2 H17 M-17,-2 V6 M17,-2 V6" {sw}/>'
              f'<rect x="-25" y="6" width="17" height="13" rx="2" {sw}/><rect x="8" y="6" width="17" height="13" rx="2" {sw}/>')
    elif kind == 'x':
        g += f'<path d="M-11,-11 L11,11 M11,-11 L-11,11" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round"/>'
    elif kind == 'check':
        g += f'<path d="M-14,0 l9,10 l19,-20" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'bell':
        g += f'<path d="M-15,10 V-2 A15,15 0 0 1 15,-2 V10 L20,15 H-20 Z" fill="{c}"/><circle cx="0" cy="20" r="5" fill="{c}"/>'
    elif kind == 'hand':    # pointing hand cursor, fingertip at 0,0
        g += (f'<path d="M-6,4 V-22 A6,6 0 0 1 6,-22 V0 L6,-6 A6,6 0 0 1 18,-6 V2 A6,6 0 0 1 30,2 V8 A6,6 0 0 1 40,10 V30 Q40,52 18,52 H6 Q-8,52 -16,38 L-28,18 A7,7 0 0 1 -16,10 Z"'
              f' fill="{WHITE}" stroke="{INK}" stroke-width="4" stroke-linejoin="round" transform="translate(0,22)"/>')
    return g + '</g>'

# ---------------- background: blueprint paper with grid ----------------
_grid = {}
def grid(y0, y1, op=1.0):
    key = (y0, y1, op)
    if key not in _grid:
        g = []
        for x in range(0, W + 1, 40):
            o = 0.2 if x % 200 == 0 else 0.09
            g.append(f'<path d="M{x},{y0} V{y1}" stroke="#FFFFFF" stroke-width="{2 if x % 200 == 0 else 1.5}" opacity="{o*op:.3f}"/>')
        for y in range(y0 - y0 % 40 + 40, y1, 40):
            o = 0.2 if y % 200 == 0 else 0.09
            g.append(f'<path d="M0,{y} H{W}" stroke="#FFFFFF" stroke-width="{2 if y % 200 == 0 else 1.5}" opacity="{o*op:.3f}"/>')
        _grid[key] = ''.join(g)
    return _grid[key]

def stage_bg(i):
    col = CTA_BG if i == 6 else PAPER
    return f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="{col}"/>' + grid(STAGE_TOP, BAND_TOP)

# ---------------- top band: title plate, sheet counter, compass, scrolling scale ruler ----------------
def compass_top(cx, cy, t):
    ang = t * 120
    g = [f'<circle cx="{cx}" cy="{cy}" r="44" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-dasharray="6 8" opacity="0.5"/>']
    a0 = -90; a1 = a0 + (ang % 360)
    if a1 - a0 > 1:
        large = 1 if a1 - a0 > 180 else 0
        x0 = cx + 44 * math.cos(math.radians(a0)); y0 = cy + 44 * math.sin(math.radians(a0))
        x1 = cx + 44 * math.cos(math.radians(a1)); y1 = cy + 44 * math.sin(math.radians(a1))
        g.append(f'<path d="M{x0:.1f},{y0:.1f} A44,44 0 {large} 1 {x1:.1f},{y1:.1f}" fill="none" stroke="{YEL}" stroke-width="4"/>')
    px = cx + 44 * math.cos(math.radians(a1)); py = cy + 44 * math.sin(math.radians(a1))
    g.append(f'<path d="M{cx},{cy} L{(cx+px)/2:.1f},{(cy+py)/2-30:.1f} L{px:.1f},{py:.1f}" fill="none" stroke="{SILVER}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>')
    g.append(f'<circle cx="{(cx+px)/2:.1f}" cy="{(cy+py)/2-30:.1f}" r="7" fill="{YEL}" stroke="{INK}" stroke-width="2"/>')
    g.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{YEL}"/>')
    return ''.join(g)

def top_band(t, i, lt):
    g = [f'<rect x="0" y="0" width="{W}" height="{STAGE_TOP}" fill="{NAVY}"/>']
    g.append(f'<rect x="24" y="20" width="736" height="152" rx="14" fill="{NAVY2}" stroke="#FFFFFF" stroke-width="4"/>')
    g.append(TF(48, 90, 'ONE PAGE PER SERVICE', 'BMontBlack', 50, WHITE, 690, 'start'))
    k = pop(lt, 0.05, 0.3) if i > 0 else 1
    g.append(f'<g opacity="{k:.3f}">' + TF(48, 146, SHEET_TITLES[i], 'BMono', 32, YEL, 690, 'start') + '</g>')
    g.append(f'<rect x="776" y="20" width="144" height="152" rx="14" fill="{NAVY2}" stroke="#FFFFFF" stroke-width="4"/>')
    g.append(T(848, 64, 'SHEET', 'BMono', 30, '#C9D8F2'))
    g.append(T(848, 142, f'{i+1}/7', 'BMontBlack', 56, WHITE))
    g.append(f'<rect x="936" y="20" width="120" height="152" rx="14" fill="{NAVY2}" stroke="#FFFFFF" stroke-width="4"/>')
    g.append(compass_top(996, 104, t))
    # scale ruler: ticks scroll inside, a red cursor slides
    rx, ry, rw, rh = 24, 192, 1032, 108
    g.append(f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" rx="10" fill="{BEIGE}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<clipPath id="rul"><rect x="{rx+4}" y="{ry+4}" width="{rw-8}" height="{rh-8}" rx="7"/></clipPath>')
    off = (t * 36) % 120
    base = int(t * 36 // 120)
    tk = []
    for n in range(-1, 11):
        x0 = rx + 30 + n * 120 - off
        for m in range(5):
            x = x0 + m * 24
            hgt = 40 if m == 0 else 20
            tk.append(f'<path d="M{x:.1f},{ry+4} V{ry+4+hgt}" stroke="{INK}" stroke-width="{3 if m == 0 else 2}"/>')
        tk.append(T(x0, ry + 86, str((n + base) % 100), 'BMono', 30, INK))
    cx = 540 + 400 * math.sin(t * 0.9)
    tk.append(f'<path d="M{cx:.1f},{ry+8} V{ry+rh-8}" stroke="{REDD}" stroke-width="4"/><path d="M{cx-10:.1f},{ry+4} H{cx+10:.1f} L{cx:.1f},{ry+18} Z" fill="{REDD}"/>')
    g.append(f'<g clip-path="url(#rul)">{"".join(tk)}</g>')
    return ''.join(g)

# ---------------- bottom band: drafting mat, pencil, set square, compass ----------------
def pencil(tx, ty, ang=15):
    return (f'<g transform="translate({tx:.1f},{ty:.1f}) rotate({ang})">'
            f'<path d="M-44,-15 H-210 V15 H-44 Z" fill="{YEL}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M-44,-5 H-210" stroke="#E0A800" stroke-width="3"/><path d="M-44,5 H-210" stroke="#E0A800" stroke-width="3"/>'
            f'<path d="M-44,-15 L-12,-5 L-12,5 L-44,15 Z" fill="#E8C49A" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M-12,-5 L0,0 L-12,5 Z" fill="#33363F" stroke="{INK}" stroke-width="2" stroke-linejoin="round"/>'
            f'<rect x="-226" y="-15" width="16" height="30" fill="{SILVER}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M-226,-15 H-238 Q-246,-15 -246,-7 V7 Q-246,15 -238,15 H-226 Z" fill="#F28FA6" stroke="{INK}" stroke-width="4"/></g>')

def bottom_band(t):
    g = [f'<rect x="0" y="{BAND_TOP}" width="{W}" height="{H-BAND_TOP}" fill="{MAT}"/>']
    for x in range(20, W, 60):
        g.append(f'<path d="M{x},{BAND_TOP+6} V{H}" stroke="{MATL}" stroke-width="2"/>')
    for y in range(BAND_TOP + 40, H, 60):
        g.append(f'<path d="M0,{y} H{W}" stroke="{MATL}" stroke-width="2"/>')
    g.append(f'<rect x="0" y="{BAND_TOP}" width="{W}" height="6" fill="{INK}"/>')
    # pencil drawing a dimension line, then lifting back
    per = 3.0; p = (t % per) / per
    x0, x1, ly = 280, 1030, 1562
    if p < 0.75:
        tip = x0 + (x1 - x0) * inout(p / 0.75); la = 1.0
    else:
        tip = x1 - (x1 - x0) * inout((p - 0.75) / 0.25); la = clamp(1 - (p - 0.75) / 0.12)
    drawn = x0 + (x1 - x0) * inout(min(p, 0.75) / 0.75)
    if la > 0:
        g.append(f'<g opacity="{la:.3f}"><path d="M{x0},{ly-16} V{ly+16}" stroke="#FFFFFF" stroke-width="4"/>'
                 f'<path d="M{x0},{ly} H{drawn:.1f}" stroke="#FFFFFF" stroke-width="4"/>'
                 f'<path d="M{x0},{ly} l18,-9 v18 Z" fill="#FFFFFF"/></g>')
    lift = 0 if p < 0.75 else -10 * math.sin(math.pi * (p - 0.75) / 0.25)
    g.append(pencil(tip, ly + lift))
    # parallel rule with a sliding set square
    g.append(f'<rect x="30" y="1840" width="610" height="44" rx="8" fill="{SILVER}" stroke="{INK}" stroke-width="4"/>')
    for k in range(13):
        g.append(f'<path d="M{60+k*45},1844 V{1858 if k % 2 else 1868}" stroke="{INK}" stroke-width="3"/>')
    sx = 60 + 360 * inout(0.5 + 0.5 * math.sin(t * 0.8))
    g.append(f'<path d="M{sx:.1f},1830 H{sx+210:.1f} L{sx:.1f},1640 Z" fill="#BFE6F7" fill-opacity="0.55" stroke="#E8F7FF" stroke-width="4" stroke-linejoin="round"/>')
    g.append(f'<path d="M{sx+28:.1f},1806 H{sx+120:.1f} L{sx+28:.1f},1722 Z" fill="{MAT}" fill-opacity="0.65" stroke="#E8F7FF" stroke-width="3" stroke-linejoin="round"/>')
    # compass drawing a circle
    ccx, ccy, cr = 860, 1762, 108
    per2 = 4.0; q = (t % per2) / per2
    sweep = 360 * inout(q / 0.8) if q < 0.8 else 360
    fade = clamp(1 - (q - 0.9) / 0.1) if q > 0.9 else 1
    g.append(f'<circle cx="{ccx}" cy="{ccy}" r="{cr}" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-dasharray="8 10" opacity="0.35"/>')
    a0 = -90; a1 = a0 + sweep
    if sweep > 1:
        if sweep >= 359.5:
            g.append(f'<circle cx="{ccx}" cy="{ccy}" r="{cr}" fill="none" stroke="#FFFFFF" stroke-width="4" opacity="{fade:.3f}"/>')
        else:
            large = 1 if sweep > 180 else 0
            xa = ccx + cr * math.cos(math.radians(a0)); ya = ccy + cr * math.sin(math.radians(a0))
            xb = ccx + cr * math.cos(math.radians(a1)); yb = ccy + cr * math.sin(math.radians(a1))
            g.append(f'<path d="M{xa:.1f},{ya:.1f} A{cr},{cr} 0 {large} 1 {xb:.1f},{yb:.1f}" fill="none" stroke="#FFFFFF" stroke-width="4"/>')
    pa = a1 if q < 0.8 else a0 + 360 * inout(1 - (q - 0.8) / 0.2) if q < 1 else a0
    px = ccx + cr * math.cos(math.radians(pa)); py = ccy + cr * math.sin(math.radians(pa))
    hx, hy = (ccx + px) / 2, (ccy + py) / 2 - 108
    for (lx, ly2) in ((ccx, ccy), (px, py)):
        g.append(f'<path d="M{hx:.1f},{hy:.1f} L{lx:.1f},{ly2:.1f}" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>')
        g.append(f'<path d="M{hx:.1f},{hy:.1f} L{lx:.1f},{ly2:.1f}" stroke="{SILVER}" stroke-width="6" stroke-linecap="round"/>')
    g.append(f'<circle cx="{ccx}" cy="{ccy}" r="5" fill="{INK}"/><circle cx="{px:.1f}" cy="{py:.1f}" r="6" fill="#33363F"/>')
    g.append(f'<rect x="{hx-7:.1f}" y="{hy-22:.1f}" width="14" height="18" rx="4" fill="{YEL}" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="10" fill="{YEL}" stroke="{INK}" stroke-width="3"/>')
    return ''.join(g)

# ---------------- stage pieces ----------------
def caption(text, kind, col, lt):
    if not text: return ''
    k = pop(lt, 0.05, 0.4)
    x0, y0, w, h = 40, 342, 1000, 176
    parts = []; hl = False
    for p in text.split('*'):
        if p: parts.append((p, hl))
        hl = not hl
    size = 46; maxw = w - 210
    words = [(wd, hlb) for seg, hlb in parts for wd in seg.split(' ') if wd]
    def wrap(sz):
        lines = [[]]; cur = 0
        for wd, hlb in words:
            ww = tw(wd + ' ', 'BMontXB', sz)
            if cur + ww - tw(' ', 'BMontXB', sz) > maxw and lines[-1]:
                lines.append([]); cur = 0
            lines[-1].append((wd, hlb)); cur += ww
        return lines
    lines = wrap(size)
    while len(lines) > 2: size -= 2; lines = wrap(size)
    for ln in lines:
        assert tw(' '.join(w for w, _ in ln), 'BMontXB', size) <= maxw
    inner = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="20" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
             f'<rect x="{x0+18}" y="{y0+18}" width="140" height="{h-36}" rx="14" fill="{col}"/>',
             icon(kind, x0 + 88, y0 + h / 2, 1.6, WHITE)]
    lh = size * 1.22
    ty = y0 + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for li, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BLUED if hlb else INK}">{esc(wd)} </tspan>' for wd, hlb in ln)
        inner.append(f'<text x="{x0+188}" y="{ty+li*lh:.1f}" font-family="BMontXB" font-size="{size}" text-anchor="start" xml:space="preserve">{spans}</text>')
    dy = (1 - ease(k)) * -30
    return f'<g opacity="{clamp(k*1.5):.3f}" transform="translate(0,{dy:.1f})">{"".join(inner)}</g>'

def title_block(i, lt, t):
    x, y, w, h = 30, 1286, 440, 154
    g = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{NAVY}" stroke="#FFFFFF" stroke-width="4"/>',
         f'<path d="M{x},{y+58} H{x+w} M{x+140},{y+58} V{y+h}" stroke="#FFFFFF" stroke-width="3"/>',
         TF(x + 20, y + 41, 'Ortiz Electric (example)', 'BMontBold', 30, WHITE, w - 40, 'start'),
         T(x + 70, y + 94, 'SHEET', 'BMono', 30, '#C9D8F2'), T(x + 70, y + 138, f'0{i+1}', 'BMonoB', 36, YEL),
         T(x + 160, y + 94, 'STATUS', 'BMono', 30, '#C9D8F2', 'start')]
    if i == 5:
        ks = pop(lt, 2.3, 0.22)
        g[-1] = f'<g opacity="{1-clamp(ks*2):.3f}">' + g[-1] + T(x + 160, y + 138, STATUS[i], 'BMonoB', 36, WHITE, 'start') + '</g>'
        if ks > 0:
            sc = 1.1 - 0.1 * ks
            cx, cy = x + 296, y + 106
            g.append(f'<g opacity="{clamp(ks*1.5):.3f}" transform="translate({cx},{cy}) rotate(-5) scale({sc:.3f})">'
                     f'<rect x="-120" y="-30" width="240" height="60" rx="8" fill="none" stroke="{GREENL}" stroke-width="5"/>'
                     + T(0, 13, 'APPROVED', 'BMonoB', 36, GREENL) + '</g>')
    else:
        g.append(T(x + 160, y + 138, STATUS[i], 'BMonoB', 36, WHITE, 'start'))
    return ''.join(g)

def north_arrow(t, cx=972, cy=1362):
    rot = 6 * math.sin(t * 1.6)
    return (f'<circle cx="{cx}" cy="{cy}" r="58" fill="none" stroke="#FFFFFF" stroke-width="4"/>'
            f'<g transform="translate({cx},{cy}) rotate({rot:.2f})"><path d="M0,-30 L16,22 L0,12 L-16,22 Z" fill="#FFFFFF"/>'
            f'<path d="M0,-30 L0,12 L-16,22 Z" fill="{PAPER}" stroke="#FFFFFF" stroke-width="3" stroke-linejoin="round"/></g>'
            + T(cx - 92, cy + 11, 'N', 'BMontXB', 34, WHITE))

def ground(x0=690, x1=1050):
    g = [f'<path d="M{x0},{GROUND} H{x1}" stroke="#FFFFFF" stroke-width="4"/>']
    for x in range(x0 + 10, x1, 24):
        g.append(f'<path d="M{x},{GROUND+4} l-12,16" stroke="#FFFFFF" stroke-width="2" opacity="0.6"/>')
    return ''.join(g)

def cloud(x0, y0, x1, y1, r=16, col=RED):
    """revision cloud: scallops bulging outward around the rect"""
    def edge(ax, ay, bx, by):
        L = math.dist((ax, ay), (bx, by)); n = max(1, round(L / (2 * r)))
        d = ''
        for k in range(1, n + 1):
            ex = ax + (bx - ax) * k / n; ey = ay + (by - ay) * k / n
            d += f' A{L/n/2:.1f},{L/n/2:.1f} 0 0 1 {ex:.1f},{ey:.1f}'
        return d
    d = f'M{x0},{y0}' + edge(x0, y0, x1, y0) + edge(x1, y0, x1, y1) + edge(x1, y1, x0, y1) + edge(x0, y1, x0, y0)
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="5" stroke-linejoin="round"/>'

def browser(x, y, w, h, addr, k=1.0, fill=PAPER2):
    """white-line wireframe browser window, outline drawn to fraction k"""
    g = []
    if k >= 1:
        g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="#FFFFFF" stroke-width="5"/>')
    else:
        g.append(f'<path d="{ppath(rectpts(x, y, w, h), k, True)}" fill="none" stroke="#FFFFFF" stroke-width="5" stroke-linejoin="round"/>')
    kb = clamp((k - 0.6) / 0.4) if k < 1 else 1
    if kb > 0:
        g.append(f'<g opacity="{kb:.3f}"><path d="M{x},{y+58} H{x+w}" stroke="#FFFFFF" stroke-width="4"/>'
                 + ''.join(f'<circle cx="{x+30+j*26}" cy="{y+29}" r="8" fill="none" stroke="#FFFFFF" stroke-width="3"/>' for j in range(3))
                 + f'<rect x="{x+112}" y="{y+10}" width="{w-130}" height="38" rx="19" fill="{NAVY}" stroke="#FFFFFF" stroke-width="2"/>'
                 + TF(x + 112 + (w - 130) / 2, y + 40, addr, 'BMono', 30, WHITE, w - 160) + '</g>')
    return ''.join(g)

def chip(x, y, w, h, lines, t, size=34, fill=WHITE, tc=INK):
    by = 5 * math.sin(t * 2.5)
    g = f'<g transform="translate(0,{by:.1f})"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="28" fill="{fill}" stroke="{INK}" stroke-width="5"/>'
    n = len(lines); lh = size * 1.2
    for k, l in enumerate(lines):
        yy = y + h / 2 + (k - (n - 1) / 2) * lh + size * 0.36
        g += TF(x + w / 2, yy, l, 'BMontXB', size, tc, w - 44)
    return g + '</g>'

MARCO = dict(skin='#C68E6A', hair='#2A1A12', hairstyle='slick', outfit='jacket', tee='#F4F3F1', jacket=ORANGE,
             trousers='#B89B6A', shoes='#6B4A2E')
SAM = dict(skin='#8D5A3C', hair='#1E1410', hairstyle='bun', outfit='jacket', tee=WHITE, jacket='#2BA3A0',
           trousers='#5A4632', shoes=WHITE, sole='#2BA3A0', earrings=True)

def person(look, pose, mood, t, x=870, s=0.8, glow=False):
    return figure(x, FEET, s, look, pose, t, mood, phone_glow=glow, sway_amt=0.5)

PARA = ('We do panel upgrades, EV chargers, lighting, generators, rewiring, ceiling fans, outlets, '
        'inspections, smoke detectors, surge protection, hot tub wiring and more. Call us today!')

def wrap_text(text, font, size, maxw):
    lines = [[]]
    for wd in text.split(' '):
        trial = ' '.join(lines[-1] + [wd])
        if tw(trial, font, size) > maxw and lines[-1]:
            lines.append([wd])
        else:
            lines[-1].append(wd)
    return [' '.join(l) for l in lines]

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    # crop marks around the title
    for (cx, cy, sx, sy) in ((44, 364, 1, 1), (1036, 364, -1, 1), (44, 812, 1, -1), (1036, 812, -1, -1)):
        g.append(f'<path d="M{cx},{cy+sy*40} V{cy} H{cx+sx*40}" fill="none" stroke="{YEL}" stroke-width="5"/>')
    lines = [('IS YOUR', WHITE, 88), ('SERVICES PAGE', YEL, 104), ('HIDING HALF', WHITE, 88), ('YOUR WORK?', WHITE, 88)]
    ys = [460, 576, 684, 790]
    for n, (l, c, sz) in enumerate(lines):
        k = pop(lt, 0.1 + n * 0.18, 0.35)
        g.append(fadein(TF(540, ys[n], l, 'BMontBlack', sz, c, 940), k, dx=-40))
    # existing page wireframe with a revision cloud
    k = clamp((lt - 0.5) / 0.6)
    g.append(browser(56, 862, 580, 400, '/services', k))
    if k >= 1:
        g.append(T(86, 956, 'Our Services', 'BMontXB', 38, WHITE, 'start'))
        for j in range(6):
            ww = 500 if j < 5 else 300
            g.append(f'<rect x="96" y="{1004+j*36}" width="{ww-20}" height="16" rx="8" fill="#FFFFFF" opacity="0.55"/>')
    kc = pop(lt, 1.25, 0.35)
    g.append(popg(cloud(86, 990, 596, 1228, 15), 341, 1109, kc))
    g.append(ground())
    g.append(person(MARCO, 'idle', 'smile', t))
    kc2 = pop(lt, 1.6, 0.35)
    g.append(popg(chip(676, 808, 310, 100, ['We do all of it!'], t, 34), 831, 858, kc2))
    return ''.join(g)

def scene2(lt, t):
    g = [browser(40, 556, 600, 706, '/services')]
    g.append(T(72, 656, 'Our Services', 'BMontXB', 44, WHITE, 'start'))
    lines = wrap_text(PARA, 'BMontSemi', 30, 516)
    total = len(PARA); shown = int(total * clamp((lt - 0.2) / 1.3))
    used = 0
    for j, ln in enumerate(lines):
        if used >= shown: break
        part = ln[:max(0, shown - used)]
        g.append(T(80, 734 + j * 44, part, 'BMontSemi', 30, WHITE, 'start'))
        used += len(ln) + 1
    ylast = 734 + (len(lines) - 1) * 44
    # faint rest-of-page bars
    for j in range(3):
        g.append(f'<rect x="72" y="{ylast+56+j*34}" width="{420 - j*90}" height="14" rx="7" fill="#FFFFFF" opacity="0.3"/>')
    kc = pop(lt, 1.6, 0.35)
    g.append(popg(cloud(68, 694, 610, ylast + 22, 15), 339, (694 + ylast) / 2, kc))
    k1 = pop(lt, 1.8, 0.35)
    g.append(popg(TF(860, 660, '11 JOBS', 'BMontBlack', 76, YEL, 340) + TF(860, 716, '1 PARAGRAPH', 'BMontXB', 40, WHITE, 340), 860, 680, k1))
    for n, lab in enumerate(['No job photos', 'No service area', 'No quote button']):
        kk = pop(lt, 2.1 + n * 0.3, 0.3)
        y = 800 + n * 104
        inner = (f'<circle cx="704" cy="{y}" r="28" fill="{REDD}" stroke="#FFFFFF" stroke-width="3"/>' + icon('x', 704, y, 0.9, WHITE) +
                 TF(748, y + 11, lab, 'BMontBold', 34, WHITE, 296, 'start'))
        g.append(fadein(inner, kk, dx=30))
    g.append(north_arrow(t))
    return ''.join(g)

def scene3(lt, t):
    g = []
    px, py, pw, ph = 110, 556, 420, 706
    g.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="52" fill="{NAVY}" stroke="#FFFFFF" stroke-width="5"/>')
    sx, sy, sw, sh = px + 24, py + 52, pw - 48, ph - 100
    g.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="24" fill="{PALE}"/>')
    g.append(f'<rect x="{px+pw/2-50}" y="{py+20}" width="100" height="14" rx="7" fill="#FFFFFF" opacity="0.5"/>')
    g.append(f'<clipPath id="scr"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="24"/></clipPath>')
    sc = []
    if lt < 1.6:
        # search screen
        sc.append(f'<rect x="{sx+20}" y="{sy+24}" width="{sw-40}" height="76" rx="38" fill="{WHITE}" stroke="#C5CAD3" stroke-width="3"/>')
        sc.append(icon('search', sx + 62, sy + 62, 0.9, GREY))
        q = 'ev charger install'
        n = int(len(q) * clamp((lt - 0.15) / 0.8))
        caret = '|' if (lt * 3) % 1 < 0.5 and n < len(q) else ''
        sc.append(T(sx + 96, sy + 73, q[:n] + caret, 'BMontSemi', 30, INK, 'start'))
        for r in range(3):
            kk = pop(lt, 0.95 + r * 0.1, 0.25)
            y = sy + 132 + r * 150
            if r == 0:
                inner = (f'<rect x="{sx+20}" y="{y}" width="{sw-40}" height="130" rx="16" fill="{WHITE}" stroke="{BLUE}" stroke-width="4"/>'
                         + T(sx + 44, y + 52, 'Ortiz Electric', 'BMontXB', 32, BLUED, 'start')
                         + T(sx + 44, y + 98, 'Our Services', 'BMontSemi', 30, GREY, 'start'))
                if lt > 1.3:
                    rr = 20 + 60 * clamp((lt - 1.3) / 0.3)
                    inner += f'<circle cx="{sx+sw-80}" cy="{y+65}" r="{min(rr, 58):.1f}" fill="{BLUE}" opacity="{0.35*(1-clamp((lt-1.3)/0.3)):.3f}"/>'
            else:
                inner = (f'<rect x="{sx+20}" y="{y}" width="{sw-40}" height="130" rx="16" fill="{WHITE}" stroke="#C5CAD3" stroke-width="3"/>'
                         f'<rect x="{sx+44}" y="{y+34}" width="200" height="22" rx="11" fill="#C5CAD3"/>'
                         f'<rect x="{sx+44}" y="{y+76}" width="260" height="18" rx="9" fill="#DDE1E7"/>')
            sc.append(fadein(inner, kk, dy=20))
    else:
        # the services page: wall of text
        pressed = lt > 2.55
        sc.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="80" fill="{WHITE}"/><path d="M{sx},{sy+80} H{sx+sw}" stroke="#C5CAD3" stroke-width="3"/>')
        bc = BLUE if pressed else INK
        sc.append(f'<circle cx="{sx+48}" cy="{sy+40}" r="26" fill="{BLUE if pressed else PALE}" opacity="{1 if pressed else 1}"/>' + icon('back', sx + 48, sy + 40, 0.9, WHITE if pressed else bc))
        sc.append(T(sx + 92, sy + 51, 'Our Services', 'BMontXB', 32, INK, 'start'))
        for j in range(12):
            ww = sw - 56 if j % 4 != 3 else sw - 150
            sc.append(f'<rect x="{sx+28}" y="{sy+108+j*34}" width="{ww}" height="16" rx="8" fill="#AEB4C0"/>')
        if lt > 2.7:
            kk = pop(lt, 2.7, 0.3)
            sc.append(popg(f'<rect x="{sx+20}" y="{sy+sh-104}" width="{sw-40}" height="72" rx="36" fill="{INK}"/>'
                           + icon('back', sx + 60, sy + sh - 68, 0.8, YEL) + TF(sx + 92, sy + sh - 57, 'Back to results', 'BMontXB', 30, WHITE, sw - 124, 'start'),
                           sx + sw / 2, sy + sh - 68, kk))
    g.append(f'<g clip-path="url(#scr)">{"".join(sc)}</g>')
    g.append(ground())
    mood = 'smile' if lt < 1.7 else 'worried'
    g.append(person(SAM, 'hold_phone', mood, t, glow=True))
    kc = pop(lt, 1.9, 0.35)
    g.append(popg(chip(684, 776, 372, 132, ['Do they even', 'do EV chargers?'], t, 32), 870, 842, kc))
    return ''.join(g)

SERVICES = [('panel', ['Panel', 'Upgrades']), ('plug', ['EV', 'Chargers']), ('bulb', ['Lighting']), ('gen', ['Generators'])]
def scene4(lt, t):
    g = []
    k = clamp((lt - 0.15) / 0.5)
    def box(x, y, w, h, kk, lab=None, size=36):
        if kk <= 0: return ''
        if kk < 1:
            return f'<path d="{ppath(rectpts(x, y, w, h), kk, True)}" fill="none" stroke="#FFFFFF" stroke-width="5" stroke-linejoin="round"/>'
        out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{PAPER2}" stroke="#FFFFFF" stroke-width="5"/>'
        if lab: out += TF(x + w / 2, y + h / 2 + size * 0.36, lab, 'BMontXB', size, WHITE, w - 40)
        return out
    g.append(box(390, 566, 300, 80, clamp(lt / 0.35), 'HOME'))
    ln = clamp((lt - 0.3) / 0.2)
    if ln > 0: g.append(f'<path d="{ppath([(540, 646), (540, 706)], ln)}" stroke="#FFFFFF" stroke-width="5"/>')
    g.append(box(360, 706, 360, 80, clamp((lt - 0.45) / 0.35), 'SERVICES'))
    bus = clamp((lt - 0.8) / 0.4)
    if bus > 0:
        g.append(f'<path d="{ppath([(540, 786), (540, 830)], bus * 2)}" stroke="#FFFFFF" stroke-width="5"/>')
        if bus > 0.5:
            b2 = (bus - 0.5) * 2
            g.append(f'<path d="M{540-384*b2:.1f},830 H{540+384*b2:.1f}" stroke="#FFFFFF" stroke-width="5"/>')
    for n, (ic, lab) in enumerate(SERVICES):
        x = 41 + n * 256; cxx = x + 115
        kd = clamp((lt - 1.15 - n * 0.12) / 0.15)
        if kd > 0: g.append(f'<path d="{ppath([(cxx, 830), (cxx, 880)], kd)}" stroke="#FFFFFF" stroke-width="5"/>')
        kb = clamp((lt - 1.25 - n * 0.12) / 0.3)
        if kb <= 0: continue
        if kb < 1:
            g.append(f'<path d="{ppath(rectpts(x, 880, 230, 250), kb, True)}" fill="none" stroke="#FFFFFF" stroke-width="5" stroke-linejoin="round"/>')
            continue
        flash = clamp(1 - (lt - 1.55 - n * 0.12) / 0.4)
        g.append(f'<rect x="{x}" y="880" width="230" height="250" rx="14" fill="{PAPER2}" stroke="#FFFFFF" stroke-width="5"/>')
        if flash > 0:
            g.append(f'<rect x="{x+8}" y="888" width="214" height="234" rx="9" fill="{YEL}" opacity="{0.35*flash:.3f}"/>')
        g.append(f'<circle cx="{cxx}" cy="956" r="44" fill="{NAVY}" stroke="{YEL}" stroke-width="4"/>' + icon(ic, cxx, 956, 1.15, YEL))
        if len(lab) == 2:
            g.append(TF(cxx, 1052, lab[0], 'BMontXB', 32, WHITE, 196) + TF(cxx, 1092, lab[1], 'BMontXB', 32, WHITE, 196))
        else:
            g.append(TF(cxx, 1072, lab[0], 'BMontXB', 32, WHITE, 196))
    kdim = clamp((lt - 1.9) / 0.5)
    if kdim > 0:
        yd = 1196; half = 499 * inout(kdim)
        g.append(f'<path d="M{540-half:.1f},{yd} H{540+half:.1f}" stroke="{YEL}" stroke-width="4"/>')
        if kdim >= 1:
            g.append(f'<path d="M41,{yd-18} V{yd+18} M1039,{yd-18} V{yd+18}" stroke="{YEL}" stroke-width="4"/>'
                     f'<path d="M41,{yd} l22,-10 v20 Z M1039,{yd} l-22,-10 v20 Z" fill="{YEL}"/>')
            lab = '1 page for each main service'
            sz = fit(lab, 'BArch', 40, 640); lw = tw(lab, 'BArch', sz) + 40
            g.append(f'<rect x="{540-lw/2:.1f}" y="{yd-30}" width="{lw:.1f}" height="60" fill="{PAPER}"/>' + T(540, yd + 13, lab, 'BArch', sz, YEL))
    g.append(north_arrow(t))
    return ''.join(g)

def photo_sketch(x, y, w, h, kind):
    g = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{NAVY}" stroke="#FFFFFF" stroke-width="4"/>']
    s = 'fill="none" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"'
    if kind == 'wall':   # charger on a garage wall
        g.append(f'<path d="M{x+16},{y+h-30} H{x+w-16}" {s}/>')
        g.append(f'<rect x="{x+w/2-36}" y="{y+40}" width="72" height="96" rx="12" {s}/><rect x="{x+w/2-20}" y="{y+58}" width="40" height="24" rx="4" fill="{GREENL}"/>')
        g.append(f'<path d="M{x+w/2},{y+136} C{x+w/2},{y+170} {x+w/2+60},{y+160} {x+w/2+70},{y+h-40}" {s}/>')
        g.append(f'<path d="M{x+30},{y+60} H{x+70} M{x+30},{y+90} H{x+60}" {s} opacity="0.6"/>')
    else:                # car plugged in
        cy = y + h - 60
        g.append(f'<path d="M{x+20},{cy} V{cy-40} Q{x+20},{cy-56} {x+40},{cy-60} L{x+80},{cy-100} H{x+170} L{x+210},{cy-60} Q{x+w-20},{cy-56} {x+w-20},{cy-40} V{cy} Z" {s}/>')
        g.append(f'<circle cx="{x+70}" cy="{cy}" r="22" fill="{NAVY}" stroke="#FFFFFF" stroke-width="4"/><circle cx="{x+w-70}" cy="{cy}" r="22" fill="{NAVY}" stroke="#FFFFFF" stroke-width="4"/>')
        g.append(icon('bolt', x + w / 2, cy - 64, 0.7, YEL))
    return ''.join(g)

def scene5(lt, t):
    g = [browser(40, 556, 600, 706, '/ev-chargers')]
    g.append(T(72, 682, 'EV Charger', 'BMontXB', 46, WHITE, 'start'))
    g.append(T(72, 736, 'Installation', 'BMontXB', 46, WHITE, 'start'))
    g.append(TF(72, 790, 'Level 2 charger for your garage', 'BMontSemi', 30, '#DCE7F7', 536, 'start'))
    g.append(icon('pin', 92, 858, 0.95, YEL) + TF(124, 869, 'Serving Gainesville & nearby', 'BMontBold', 30, WHITE, 492, 'start'))
    g.append(photo_sketch(66, 912, 262, 226, 'wall') + photo_sketch(352, 912, 262, 226, 'car'))
    g.append(TF(340, 1206, 'continued on sheet 06', 'BArch', 32, '#C9D8F2', 520))
    notes = [(722, 'What the job is', (58, 630, 564, 176)), (858, 'The area you serve', (58, 822, 564, 66)), (1025, 'Photos of this job', (58, 900, 564, 252))]
    for n, (y, lab, (hx, hy, hw, hh)) in enumerate(notes):
        kk = pop(lt, 0.3 + n * 0.7, 0.35)
        if kk <= 0: continue
        g.append(f'<rect x="{hx}" y="{hy}" width="{hw}" height="{hh}" rx="10" fill="none" stroke="{YEL}" stroke-width="4" stroke-dasharray="14 10" opacity="{kk:.3f}"/>')
        g.append(popg(f'<circle cx="684" cy="{y}" r="30" fill="{YEL}" stroke="{INK}" stroke-width="4"/>' + T(684, y + 12, str(n + 1), 'BMontBlack', 34, INK), 684, y, kk))
        g.append(fadein(TF(730, y + 13, lab, 'BArch', 40, WHITE, 316, 'start'), kk, dx=24))
    g.append(north_arrow(t))
    return ''.join(g)

STEPS = ['Visit', 'Quote', 'Permit', 'Install']
def scene6(lt, t):
    g = [browser(40, 556, 600, 706, '/ev-chargers')]
    g.append(f'<circle cx="88" cy="660" r="28" fill="{YEL}" stroke="{INK}" stroke-width="4"/>' + T(88, 672, '4', 'BMontBlack', 34, INK))
    g.append(T(132, 673, 'Typical timeline', 'BMontXB', 38, WHITE, 'start'))
    kl = clamp((lt - 0.2) / 0.9)
    xs = [140, 273, 407, 540]
    if kl > 0:
        g.append(f'<path d="M140,770 H{140+400*kl:.1f}" stroke="#FFFFFF" stroke-width="5"/>')
    for n, lab in enumerate(STEPS):
        kk = pop(lt, 0.2 + n * 0.28, 0.3)
        if kk <= 0: continue
        inner = (f'<circle cx="{xs[n]}" cy="770" r="24" fill="{YEL if n < 3 else GREENL}" stroke="#FFFFFF" stroke-width="4"/>'
                 + T(xs[n], 781, str(n + 1), 'BMontBlack', 30, INK) + TF(xs[n], 842, lab, 'BMontBold', 32, WHITE, 120))
        g.append(popg(inner, xs[n], 790, kk))
    g.append(f'<path d="M64,890 H616" stroke="#FFFFFF" stroke-width="2" opacity="0.4"/>')
    g.append(f'<circle cx="88" cy="950" r="28" fill="{YEL}" stroke="{INK}" stroke-width="4"/>' + T(88, 962, '5', 'BMontBlack', 34, INK))
    g.append(T(132, 963, 'One clear button', 'BMontXB', 38, WHITE, 'start'))
    kb = pop(lt, 0.9, 0.35)
    tap = lt > 1.55
    pulse = 1 + 0.03 * math.sin(t * 5) * (lt > 1.3)
    if tap and lt < 1.75: pulse = 0.96
    btn = (f'<rect x="90" y="1012" width="500" height="112" rx="56" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
           + T(300, 1084, 'Get a quote', 'BMontBlack', 48, INK))
    if lt > 1.55:
        rr = 10 + 40 * clamp((lt - 1.55) / 0.35)
        btn += f'<circle cx="512" cy="1068" r="{rr:.1f}" fill="#FFFFFF" opacity="{0.6*(1-clamp((lt-1.55)/0.35)):.3f}"/>'
    g.append(popg(f'<g transform="translate(340,1068) scale({pulse:.3f}) translate(-340,-1068)">{btn}</g>', 340, 1068, kb))
    kh = pop(lt, 1.2, 0.25)
    if kh > 0:
        press = 0.92 if 1.55 < lt < 1.75 else 1.0
        g.append(f'<g opacity="{kh:.3f}" transform="translate(512,1050) scale({press}) translate(-512,-1050)">{icon("hand", 512, 1040, 0.8)}</g>')
    g.append(TF(340, 1196, 'Same button on every service page', 'BArch', 34, '#C9D8F2', 540))
    g.append(ground())
    happy = lt > 1.9
    g.append(person(MARCO, 'hold_phone', 'happy' if happy else 'smile', t, glow=happy))
    kn = pop(lt, 1.9, 0.35)
    card = (f'<rect x="682" y="748" width="372" height="150" rx="22" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
            f'<circle cx="732" cy="800" r="28" fill="{GREEN}"/>' + icon('bell', 732, 798, 0.85, WHITE)
            + TF(774, 812, 'New request', 'BMontXB', 34, INK, 256, 'start')
            + TF(704, 868, 'EV charger install', 'BMontSemi', 32, GREY, 330, 'start'))
    g.append(popg(card, 868, 823, kn))
    return ''.join(g)

LOGO = None
CHECKS = [('What it is', 0, 0), ('Your area', 0, 1), ('Job photos', 0, 2), ('Timeline', 1, 0), ('Quote button', 1, 1)]
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    lw = 540; lh = lw * 287 / 900
    k = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{k:.3f}"><image x="{540-lw/2}" y="368" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    k2 = pop(lt, 0.25, 0.4)
    s1 = min(fit('Want a page for every', 'BMontBlack', 64, 960), fit('service you offer?', 'BMontBlack', 64, 960))
    g.append(f'<g opacity="{k2:.3f}">' + T(540, 632, 'Want a page for every', 'BMontBlack', s1, WHITE) +
             T(540, 708, 'service you offer?', 'BMontBlack', s1, YEL) + '</g>')
    k3 = pop(lt, 0.55, 0.45)
    card = [f'<rect x="130" y="770" width="820" height="320" rx="24" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
            T(540, 830, 'EVERY SERVICE PAGE GETS', 'BMonoB', 32, BLUED)]
    for n, (lab, col, row) in enumerate(CHECKS):
        cx = 176 + col * 400; cy = 892 + row * 72
        kc = pop(lt, 0.8 + n * 0.12, 0.3)
        card.append(f'<circle cx="{cx+24}" cy="{cy}" r="24" fill="{GREEN if kc >= 1 else PALE}" stroke="{INK}" stroke-width="3"/>')
        if kc > 0: card.append(popg(icon('check', cx + 24, cy, 0.7, WHITE), cx + 24, cy, kc))
        card.append(TF(cx + 64, cy + 12, lab, 'BMontBold', 34, INK, 300, 'start'))
    g.append(popg(''.join(card), 540, 930, k3))
    k4 = pop(lt, 1.0, 0.4)
    pulse = 1 + 0.035 * math.sin(t * 5) * (lt > 1.4)
    btn = (f'<rect x="270" y="1140" width="540" height="110" rx="55" fill="{YEL}" stroke="{INK}" stroke-width="5"/>' +
           T(540, 1212, 'Send me a DM', 'BMontBlack', 48, INK))
    g.append(popg(f'<g transform="translate(540,1195) scale({pulse:.3f}) translate(-540,-1195)">{btn}</g>', 540, 1195, k4))
    k5 = pop(lt, 1.2, 0.4)
    g.append(f'<g opacity="{k5:.3f}">' + T(540, 1336, 'thirdhandai.com', 'BMontBold', 42, WHITE) + '</g>')
    # registration crosses blinking in the corners
    for n, (x, y) in enumerate([(80, 560), (1000, 560), (80, 1380), (1000, 1380)]):
        o = 0.5 + 0.5 * math.sin(t * 4 + n * 1.6)
        g.append(f'<g opacity="{o:.3f}"><circle cx="{x}" cy="{y}" r="18" fill="none" stroke="{YEL}" stroke-width="3"/>'
                 f'<path d="M{x-30},{y} H{x+30} M{x},{y-30} V{y+30}" stroke="{YEL}" stroke-width="3"/></g>')
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def scene_all(i, lt, t):
    out = SCENE_FN[i](lt, t)
    if i < 6: out += title_block(i, lt, t)
    if CAPTIONS[i]: out += caption(*CAPTIONS[i], lt)
    return out

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    lt = t - s
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    half = FADE / 2
    a = 1.0 if i == 0 else clamp((lt - half) / half)
    if i > 0 and lt < FADE:
        p = i - 1
        ao = 1 - clamp(lt / half)
        parts.append(stage_bg(p))
        if ao > 0:
            parts.append(f'<g opacity="{ao:.3f}">{scene_all(p, t - SCENES[p][0], t)}</g>')
        parts.append(f'<g opacity="{clamp(lt / FADE):.3f}">{stage_bg(i)}</g>')
    else:
        parts.append(stage_bg(i))
    if a > 0: parts.append(f'<g opacity="{a:.3f}">{scene_all(i, lt, t)}</g>')
    parts.append(top_band(t, i, lt))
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
    N = int(round(DUR * FPS))
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        for n in range(N): frame_svg(n / FPS)
        print('check ok'); sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == 'stills':
        outdir = os.environ.get('STILLDIR', HERE)
        for tt in [float(x) for x in sys.argv[2:]]:
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=frame_svg(tt).encode(), check=True)
        sys.exit()
    with Pool(os.cpu_count() or 4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 100 == 0: print(k, '/', N, flush=True)
    print('done', N)
