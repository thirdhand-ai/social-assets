#!/usr/bin/env python3
"""Third Hand AI reel: "The People v. Your Google Profile" (courtroom drama).
Story: an example bike shop's half-empty Google Business Profile goes on trial; exhibits show what's missing;
the verdict is the fix list. One SVG per video frame -> rsvg-convert -> ffmpeg.
Fonts (made by fonts.py) (CMont6/7/8/9, CPlay7/9, CPlayI, CMono)."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people import figure, shade, limb, gavel_head

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#1A1D26'; BLUE = '#2A73D9'; BLUED = '#1450A8'; GREEN = '#1A845C'; GREENL = '#2BBF7F'
YEL = '#FFC72C'; RED = '#E0453A'; REDD = '#B8302A'; WHITE = '#FFFFFF'; GREY = '#5F5C58'; LGREY = '#C9CDD4'
CREAM = '#F6EDD8'; BRASS = '#E9D9B5'; WOOD = '#7A4E30'; WOODD = '#4A2E1E'; WOODDD = '#2A180E'; WOODL = '#9C6A44'
PAPER = '#FFF0A8'

SCENES = [(0.0, 3.3), (3.3, 6.8), (6.8, 10.3), (10.3, 13.8), (13.8, 17.4), (17.4, 21.0), (21.0, 24.4)]
DUR = SCENES[-1][1]
FADE = 0.35
STAGE_TOP, FLOOR_Y, BAR_TOP, BAND_TOP = 290, 1140, 1170, 1420
WALLS = ['#F3E6CF', '#E8F0FC', '#E6F2EC', '#FCE9DF', '#ECE8FA', '#E8F0FC', BLUE]
LABELS = ['IN SESSION', 'THE SEARCH', 'EXHIBITS A + B', 'EXHIBITS C + D', 'EXHIBIT E', 'THE VERDICT', 'CASE CLOSED']
CAPTIONS = [
    ('Would your Google profile *win this case?*', 'gavel'),
    ('She searched *bike repair near me.* This shop came up.', 'search'),
    ('Exhibit A: *no photos.* Exhibit B: *no hours.*', 'camera'),
    ('Exhibit C: *an old phone number.* D: *the wrong category.*', 'phone'),
    ('Exhibit E: *no replies, no website.* She picked the next shop.', 'chat'),
    ('The verdict: *a profile with nothing missing.*', 'check'),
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
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k*2):.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

# gavel strike timing: returns (gk 0..1 down, impact flash 0..1)
def gavel_k(lt, hits):
    gk = 0.0; flash = 0.0
    for h in hits:
        d = lt - h
        if -0.22 <= d < 0: gk = max(gk, ease((d + 0.22) / 0.22) ** 2)
        elif 0 <= d < 0.25: gk = max(gk, 1 - ease(d / 0.25)); flash = max(flash, 1 - d / 0.25)
    return gk, flash

# ---------------- icons (48x48 box centred) ----------------
PHONE_D = 'M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z'
STAR_D = 'M0,-22 L6.5,-7 L22,-6.8 L10,3.6 L13.6,19 L0,10.8 L-13.6,19 L-10,3.6 L-22,-6.8 L-6.5,-7 Z'

def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    if kind == 'phone':
        g += f'<path d="{PHONE_D}" transform="translate(-24,-24) scale(2)" fill="{c}"/>'
    elif kind == 'check':
        g += f'<path d="M-14,0 l9,10 l19,-20" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'search':
        g += f'<circle cx="-5" cy="-5" r="13" fill="none" stroke="{c}" stroke-width="6"/><path d="M5,5 L17,17" stroke="{c}" stroke-width="7" stroke-linecap="round"/>'
    elif kind == 'camera':
        g += (f'<rect x="-20" y="-12" width="40" height="28" rx="6" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M-8,-12 l4,-7 h8 l4,7" fill="none" stroke="{c}" stroke-width="5" stroke-linejoin="round"/><circle cx="0" cy="2" r="7" fill="none" stroke="{c}" stroke-width="4.5"/>')
    elif kind == 'nocam':
        g += (f'<rect x="-20" y="-12" width="40" height="28" rx="6" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M-8,-12 l4,-7 h8 l4,7" fill="none" stroke="{c}" stroke-width="5" stroke-linejoin="round"/><circle cx="0" cy="2" r="7" fill="none" stroke="{c}" stroke-width="4.5"/>'
              f'<path d="M-22,-22 L22,22" stroke="{c}" stroke-width="5" stroke-linecap="round"/>')
    elif kind == 'clock':
        g += f'<circle cx="0" cy="0" r="20" fill="none" stroke="{c}" stroke-width="5"/><path d="M0,-11 V0 L8,6" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'tag':
        g += (f'<path d="M-20,-20 H2 L22,0 L2,20 L-20,-2 Z" fill="none" stroke="{c}" stroke-width="5" stroke-linejoin="round"/><circle cx="-9" cy="-9" r="4" fill="{c}"/>')
    elif kind == 'link':
        g += (f'<path d="M-4,8 l-6,6 a8,8 0 0 1 -11,-11 l6,-6 a8,8 0 0 1 11,0" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round"/>'
              f'<path d="M4,-8 l6,-6 a8,8 0 0 1 11,11 l-6,6 a8,8 0 0 1 -11,0" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round"/><path d="M-7,7 L7,-7" stroke="{c}" stroke-width="5" stroke-linecap="round"/>')
    elif kind == 'chat':
        g += f'<path d="M-20,-16 H20 Q24,-16 24,-12 V8 Q24,12 20,12 H-2 L-12,21 V12 H-20 Q-24,12 -24,8 V-12 Q-24,-16 -20,-16 Z" fill="none" stroke="{c}" stroke-width="5" stroke-linejoin="round"/>'
    elif kind == 'star':
        g += f'<path d="{STAR_D}" fill="{c}"/>'
    elif kind == 'pin':
        g += f'<path d="M0,22 C-6,10 -17,2 -17,-7 A17,17 0 0 1 17,-7 C17,2 6,10 0,22 Z" fill="none" stroke="{c}" stroke-width="5" stroke-linejoin="round"/><circle cx="0" cy="-7" r="5" fill="{c}"/>'
    elif kind == 'gavel':
        g += (f'<g transform="rotate(-35)"><rect x="-18" y="-16" width="36" height="16" rx="4" fill="{c}"/>'
              f'<rect x="-3" y="0" width="6" height="24" rx="3" fill="{c}"/></g><rect x="-20" y="16" width="30" height="6" rx="3" fill="{c}"/>')
    return g + '</g>'

# ---------------- top header (0-290) ----------------
def scales(cx, cy, t):
    a = math.radians(7 * math.sin(t * 1.7))
    g = [f'<rect x="{cx-6}" y="{cy-60}" width="12" height="128" rx="5" fill="{WOODD}"/>',
         f'<path d="M{cx-40},{cy+82} L{cx+40},{cy+82} L{cx+26},{cy+66} L{cx-26},{cy+66} Z" fill="{WOODD}"/>',
         f'<circle cx="{cx}" cy="{cy-66}" r="9" fill="{YEL}" stroke="{WOODD}" stroke-width="4"/>']
    px, py = cx, cy - 50
    ends = [(px - 70 * math.cos(a), py - 70 * math.sin(a)), (px + 70 * math.cos(a), py + 70 * math.sin(a))]
    g.append(f'<line x1="{ends[0][0]:.1f}" y1="{ends[0][1]:.1f}" x2="{ends[1][0]:.1f}" y2="{ends[1][1]:.1f}" stroke="{WOODD}" stroke-width="9" stroke-linecap="round"/>')
    for ex, ey in ends:
        g.append(f'<path d="M{ex:.1f},{ey:.1f} L{ex-22:.1f},{ey+52:.1f} M{ex:.1f},{ey:.1f} L{ex+22:.1f},{ey+52:.1f}" stroke="{WOODD}" stroke-width="3"/>')
        g.append(f'<path d="M{ex-28:.1f},{ey+52:.1f} H{ex+28:.1f} A28,16 0 0 1 {ex-28:.1f},{ey+52:.1f} Z" fill="{YEL}" stroke="{WOODD}" stroke-width="4"/>')
    g.append(f'<circle cx="{px}" cy="{py}" r="7" fill="{WOODD}"/>')
    return ''.join(g)

def header(t, i, lt):
    g = [f'<rect x="0" y="0" width="{W}" height="{STAGE_TOP}" fill="{WOODD}"/>',
         f'<rect x="16" y="16" width="{W-32}" height="{STAGE_TOP-46}" rx="18" fill="{WOOD}" stroke="{WOODDD}" stroke-width="6"/>',
         f'<rect x="0" y="{STAGE_TOP-16}" width="{W}" height="16" fill="{WOODDD}"/>']
    # left plaque with docket label
    px, py, pw, ph = 44, 44, 366, 186
    g.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="14" fill="{BRASS}" stroke="{WOODDD}" stroke-width="5"/>')
    g.append(T(px + pw / 2, py + 52, 'PEOPLE v. PROFILE', 'CMono', 30, WOOD))
    g.append(f'<path d="M{px+30},{py+74} H{px+pw-30}" stroke="{WOOD}" stroke-width="3"/>')
    g.append(f'<clipPath id="plq"><rect x="{px+8}" y="{py+82}" width="{pw-16}" height="{ph-90}"/></clipPath>')
    k = pop(lt, 0.0, 0.4)
    lab = LABELS[i]; sz = fit(lab, 'CPlay9', 48, pw - 56)
    g.append(f'<g clip-path="url(#plq)"><g transform="translate(0,{(1-k)*60:.1f})" opacity="{k:.3f}">{T(px+pw/2, py+148, lab, "CPlay9", sz, WOODDD)}</g></g>')
    # medallion with swinging scales
    g.append(f'<ellipse cx="540" cy="135" rx="112" ry="104" fill="{BRASS}" stroke="{WOODDD}" stroke-width="6"/>')
    g.append(scales(540, 130, t))
    # wall clock
    cx, cy, r = 855, 135, 92
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{CREAM}" stroke="{WOODDD}" stroke-width="7"/>')
    for k2 in range(12):
        a = k2 * math.pi / 6; l = 14 if k2 % 3 == 0 else 8
        g.append(f'<line x1="{cx+(r-16)*math.sin(a):.1f}" y1="{cy-(r-16)*math.cos(a):.1f}" x2="{cx+(r-16-l)*math.sin(a):.1f}" y2="{cy-(r-16-l)*math.cos(a):.1f}" stroke="{WOODDD}" stroke-width="{5 if k2%3==0 else 3}" stroke-linecap="round"/>')
    mh = math.radians(-60 + t * 2.5); hh = math.radians(290 + t * 0.2); sh = math.radians(t * 36)
    g.append(f'<line x1="{cx}" y1="{cy}" x2="{cx+40*math.sin(hh):.1f}" y2="{cy-40*math.cos(hh):.1f}" stroke="{WOODDD}" stroke-width="9" stroke-linecap="round"/>')
    g.append(f'<line x1="{cx}" y1="{cy}" x2="{cx+60*math.sin(mh):.1f}" y2="{cy-60*math.cos(mh):.1f}" stroke="{WOODDD}" stroke-width="6" stroke-linecap="round"/>')
    g.append(f'<line x1="{cx-12*math.sin(sh):.1f}" y1="{cy+12*math.cos(sh):.1f}" x2="{cx+66*math.sin(sh):.1f}" y2="{cy-66*math.cos(sh):.1f}" stroke="{RED}" stroke-width="3" stroke-linecap="round"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="7" fill="{RED}"/>')
    return ''.join(g)

# ---------------- stage + bar backgrounds ----------------
def stage_bg(i, t):
    if i == 6:
        return f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="{BLUE}"/>'
    g = [f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{FLOOR_Y-40-STAGE_TOP}" fill="{WALLS[i]}"/>']
    # wainscot
    wy = 840
    g.append(f'<rect x="0" y="{wy}" width="{W}" height="{FLOOR_Y-wy}" fill="{WOODL}"/>')
    g.append(f'<rect x="0" y="{wy-14}" width="{W}" height="16" fill="{WOOD}"/>')
    for k in range(6):
        x = 20 + k * 180
        g.append(f'<rect x="{x}" y="{wy+26}" width="140" height="{FLOOR_Y-wy-56}" rx="6" fill="none" stroke="{WOOD}" stroke-width="4"/>')
    g.append(f'<rect x="0" y="{FLOOR_Y}" width="{W}" height="{BAR_TOP-FLOOR_Y}" fill="{WOOD}"/>')
    g.append(f'<rect x="0" y="{BAR_TOP}" width="{W}" height="18" fill="{WOODL}"/>')
    g.append(f'<rect x="0" y="{BAR_TOP+18}" width="{W}" height="{BAND_TOP-BAR_TOP-18}" fill="{WOODD}"/>')
    return ''.join(g)

def shadow(x, y, rx):
    return f'<ellipse cx="{x}" cy="{y+2}" rx="{rx}" ry="10" fill="#000000" opacity="0.22"/>'

# ---------------- caption: legal pad ----------------
def caption(text, kind, lt):
    if not text: return ''
    k = pop(lt, 0.05, 0.4)
    x0, y0, w, h = 50, 1196, 980, 200
    parts = []; hl = False
    for p in text.split('*'):
        if p: parts.append((p, hl))
        hl = not hl
    tx = x0 + 160; maxw = x0 + w - 34 - tx
    size = 46
    words = [(wd, hlb) for seg, hlb in parts for wd in seg.split(' ') if wd]
    def wrap(sz):
        lines = [[]]; cur = 0
        for wd, hlb in words:
            ww = tw(wd + ' ', 'CMont8', sz)
            if cur + ww - tw(' ', 'CMont8', sz) > maxw and lines[-1]:
                lines.append([]); cur = 0
            lines[-1].append((wd, hlb)); cur += ww
        return lines
    lines = wrap(size)
    while len(lines) > 2: size -= 2; lines = wrap(size)
    for ln in lines:
        assert tw(' '.join(w_ for w_, _ in ln), 'CMont8', size) <= maxw, ln
    inner = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="14" fill="{PAPER}" stroke="{INK}" stroke-width="5"/>',
             f'<path d="M{x0+2.5},{y0+44} H{x0+w-2.5}" stroke="#E2A93B" stroke-width="3"/>',
             f'<path d="M{x0+5},{y0+14} Q{x0+5},{y0+5} {x0+14},{y0+5} H{x0+w-14} Q{x0+w-5},{y0+5} {x0+w-5},{y0+14} V{y0+38} H{x0+5} Z" fill="{REDD}"/>',
             f'<path d="M{x0+130},{y0+46} V{y0+h-3}" stroke="#E57A72" stroke-width="3"/>']
    inner.append(f'<circle cx="{x0+66}" cy="{y0+122}" r="44" fill="{INK}"/>' + icon(kind, x0 + 66, y0 + 122, 1.35, PAPER))
    lh = size * 1.18
    ty = y0 + 44 + (h - 44) / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for li in range(len(lines)):
        ly = ty + li * lh + 14
        inner.append(f'<path d="M{x0+136},{ly:.1f} H{x0+w-12}" stroke="#B9D2EE" stroke-width="2"/>')
    for li, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BLUED if hlb else INK}">{esc(wd)} </tspan>' for wd, hlb in ln)
        inner.append(f'<text x="{tx}" y="{ty+li*lh:.1f}" font-family="CMont8" font-size="{size}" text-anchor="start" xml:space="preserve">{spans}</text>')
    dy = (1 - ease(k)) * 30
    return f'<g opacity="{clamp(k*1.5):.3f}" transform="translate(0,{dy:.1f})">{"".join(inner)}</g>'

# ---------------- bottom gallery (1420-1920) ----------------
SPECS = [  # (x, row, hair, hairstyle, shirt)
    (110, 0, '#2B1A12', 'short', '#D9534F'), (330, 0, '#C9A15E', 'long', '#3E7CB1'), (550, 0, '#1A1110', 'curly', '#F2B134'),
    (770, 0, '#6B4226', 'short', '#4CAF7A'), (980, 0, '#8E8A99', 'short', '#8E6CC0'),
    (200, 1, '#1A1110', 'bun', '#2E9C8F'), (460, 1, '#7A3B1E', 'short', '#E07A5F'), (720, 1, '#2B1A12', 'long', '#5B6CC9'), (950, 1, '#D8B46A', 'curly', '#C94F7C'),
]
SKINS = ['#E8B48F', '#8D5A3B', '#C68863', '#F1C7A5', '#6B4328', '#D9A07A', '#A86E4B', '#F0C8A0', '#7F5236']

def spectator(x, by, s, hair, hs, shirt, skin, t, ph):
    bob = 3 * math.sin(t * 2.1 + ph)
    tilt = 5 * math.sin(t * 0.9 + ph * 1.7)
    g = [f'<g transform="translate({x:.1f},{by:.1f}) scale({s:.3f})">',
         f'<path d="M-84,28 L-80,-62 Q-76,-100 -34,-106 L34,-106 Q76,-100 80,-62 L84,28 Z" fill="{shirt}" stroke="{INK}" stroke-width="5"/>',
         f'<path d="M-14,-106 L-14,-122 L14,-122 L14,-106 Z" fill="{shade(skin,0.85)}" stroke="{INK}" stroke-width="4"/>',
         f'<g transform="translate(0,{bob:.1f}) rotate({tilt:.1f},0,-120)">',
         f'<ellipse cx="-36" cy="-158" rx="8" ry="12" fill="{skin}" stroke="{INK}" stroke-width="4"/><ellipse cx="36" cy="-158" rx="8" ry="12" fill="{skin}" stroke="{INK}" stroke-width="4"/>',
         f'<ellipse cx="0" cy="-158" rx="36" ry="42" fill="{skin}" stroke="{INK}" stroke-width="4"/>']
    if hs == 'short':
        g.append(f'<path d="M-37,-162 C-38,-206 38,-206 37,-162 C38,-140 28,-122 14,-118 Q0,-114 -14,-118 C-28,-122 -38,-140 -37,-162 Z" fill="{hair}" stroke="{INK}" stroke-width="4"/>')
    elif hs == 'long':
        g.append(f'<path d="M-38,-168 C-40,-210 40,-210 38,-168 L40,-112 Q0,-104 -40,-112 Z" fill="{hair}" stroke="{INK}" stroke-width="4"/>')
    elif hs == 'curly':
        g.append(''.join(f'<circle cx="{cx}" cy="{cy}" r="15" fill="{hair}" stroke="{INK}" stroke-width="3"/>' for cx, cy in
                         [(-24, -178), (0, -188), (24, -178), (-30, -156), (30, -156), (-12, -160), (12, -160), (-16, -136), (16, -136), (0, -146)]))
    elif hs == 'bun':
        g.append(f'<path d="M-37,-162 C-38,-206 38,-206 37,-162 C38,-140 28,-122 14,-118 Q0,-114 -14,-118 C-28,-122 -38,-140 -37,-162 Z" fill="{hair}" stroke="{INK}" stroke-width="4"/>'
                 f'<circle cx="0" cy="-168" r="16" fill="{shade(hair,1.25)}" stroke="{INK}" stroke-width="4"/>')
    g.append('</g></g>')
    return ''.join(g)

TAPE = ('Q: ANY PHOTOS?  A: NO.   Q: ANY HOURS?  A: NOT LISTED.   Q: DID THE NUMBER WORK?  A: NO.   '
        'Q: WAS THERE A WEBSITE LINK?  A: NO.   Q: DID THE OWNER REPLY?  A: NO.   ')

def bottom_band(t):
    g = [f'<rect x="0" y="{BAND_TOP}" width="{W}" height="{H-BAND_TOP}" fill="#5B6475"/>',
         f'<rect x="0" y="{BAND_TOP}" width="{W}" height="10" fill="{WOODDD}"/>']
    rows = [(1588, 0.72, 1568, 52), (1806, 0.9, 1786, 54)]
    for row, (by, s, bt, bh) in enumerate(rows):
        for n, (x, r, hair, hs, shirt) in enumerate(SPECS):
            if r != row: continue
            g.append(spectator(x, by, s, hair, hs, shirt, SKINS[n], t, n * 1.3))
        g.append(f'<rect x="0" y="{bt}" width="{W}" height="{bh}" fill="{WOOD}"/>'
                 f'<rect x="0" y="{bt}" width="{W}" height="12" fill="{WOODL}"/>')
    # stenotype tape
    ty, th = 1856, 52
    g.append(f'<rect x="0" y="{ty}" width="{W}" height="{th}" fill="{CREAM}"/>')
    g.append(f'<path d="M0,{ty+3} H{W} M0,{ty+th-3} H{W}" stroke="#D8C9A6" stroke-width="2"/>')
    tl = tw(TAPE, 'CMono', 30)
    off = -((t * 120) % tl)
    g.append(f'<clipPath id="tape"><rect x="0" y="{ty}" width="{W}" height="{th}"/></clipPath><g clip-path="url(#tape)">')
    for k in range(3):
        g.append(T(off + k * tl, ty + 36, TAPE, 'CMono', 30, WOODD, 'start', 'xml:space="preserve"'))
    g.append('</g>')
    return ''.join(g)

# ---------------- props ----------------
def bench(x0, x1, top, bottom, seal=True):
    g = [f'<rect x="{x0-14}" y="{top-18}" width="{x1-x0+28}" height="22" rx="6" fill="{WOODL}" stroke="{WOODDD}" stroke-width="5"/>',
         f'<rect x="{x0}" y="{top}" width="{x1-x0}" height="{bottom-top}" fill="{WOOD}" stroke="{WOODDD}" stroke-width="5"/>']
    pw = (x1 - x0 - 60) / 3
    for k in range(3):
        if seal and k == 1: continue
        g.append(f'<rect x="{x0+20+k*(pw+10):.1f}" y="{top+22}" width="{pw:.1f}" height="{bottom-top-44}" rx="8" fill="none" stroke="{WOODDD}" stroke-width="4"/>')
    if seal:
        cx = (x0 + x1) / 2; cy = (top + bottom) / 2
        r = min(pw / 2 - 8, (bottom - top) / 2 - 22)
        g.append(f'<circle cx="{cx}" cy="{cy}" r="{r:.1f}" fill="{BRASS}" stroke="{WOODDD}" stroke-width="5"/>')
        g.append(f'<g transform="translate({cx},{cy}) scale({r/95:.3f}) translate({-cx},{-cy-8})">{scales(cx, cy, 0)}</g>')
    return ''.join(g)

def solve_hdown(feet, s, ledge):
    target = (ledge - feet) / s
    lo, hi = -530.0, -200.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if max(y for _, y in gavel_head(1.0, mid)) > target: hi = mid
        else: lo = mid
    return lo

def strike_point(x, feet, s, hdown):
    pts = gavel_head(1.0, hdown)
    bx = sum(p[0] for p in pts) / 4; by = max(p[1] for p in pts)
    return x + bx * s, feet + by * s

def judge(x, feet, s, gk, hdown, t, clip_y):
    look = dict(skin='#E8B48F', hair='#D7D3DC', hairstyle='gray', outfit='robe', robe='#22232E', trousers='#22232E',
                shoes='#1A1D26', gk=gk, hdown=hdown, mustache=True)
    cid = f'jc{int(clip_y)}'
    return (f'<clipPath id="{cid}"><rect x="0" y="{STAGE_TOP}" width="{W}" height="{clip_y-STAGE_TOP}"/></clipPath>'
            f'<g clip-path="url(#{cid})">{figure(x, feet, s, look, "gavel", t, "annoyed", sway_amt=0.3)}</g>')

def impact(x, y, k):
    if k <= 0: return ''
    g = []
    for a in (-52, -30, -8):
        r = math.radians(a); r0 = 34 + 8 * (1 - k); r1 = r0 + 30 * k
        g.append(f'<line x1="{x+r0*math.cos(r):.1f}" y1="{y-6+r0*math.sin(r):.1f}" x2="{x+r1*math.cos(r):.1f}" y2="{y-6+r1*math.sin(r):.1f}" stroke="{RED}" stroke-width="6" stroke-linecap="round" opacity="{k:.2f}"/>')
    return ''.join(g)

def easel(x0, x1, top, bottom):
    cx = (x0 + x1) / 2
    return (f'<path d="M{cx},{top+40} L{cx},{FLOOR_Y-6}" stroke="{WOODDD}" stroke-width="16" stroke-linecap="round"/>'
            f'<path d="M{x0+70},{bottom} L{x0+30},{FLOOR_Y-6} M{x1-70},{bottom} L{x1-30},{FLOOR_Y-6}" stroke="{WOODDD}" stroke-width="24" stroke-linecap="round"/>'
            f'<path d="M{x0+70},{bottom} L{x0+30},{FLOOR_Y-6} M{x1-70},{bottom} L{x1-30},{FLOOR_Y-6}" stroke="{WOODL}" stroke-width="14" stroke-linecap="round"/>'
            f'<rect x="{x0+40}" y="{bottom-4}" width="{x1-x0-80}" height="20" rx="6" fill="{WOODL}" stroke="{WOODDD}" stroke-width="5"/>')

def board(x0, y0, x1, y1):
    return (f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="14" fill="{WOOD}" stroke="{WOODDD}" stroke-width="5"/>'
            f'<rect x="{x0+18}" y="{y0+18}" width="{x1-x0-36}" height="{y1-y0-36}" rx="8" fill="{CREAM}"/>')

def exhibit_tag(x, y, letter, k=1):
    w = 250
    inner = (f'<rect x="{x}" y="{y}" width="{w}" height="58" rx="10" fill="{YEL}" stroke="{INK}" stroke-width="4"/>'
             f'<circle cx="{x+30}" cy="{y+29}" r="8" fill="{INK}"/>' + T(x + 142, y + 41, f'EXHIBIT {letter}', 'CMont9', 32, INK))
    return popg(inner, x + w / 2, y + 29, k)

def highlight(x, y, w, h, k, color=RED):
    if k <= 0: return ''
    per = 2 * (w + h)
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="none" stroke="{color}" stroke-width="7" '
            f'stroke-dasharray="{per*k:.1f} {per:.1f}" stroke-linecap="round"/>')

CUSTOMER = dict(skin='#C68863', hair='#2B1A12', hairstyle='bun', outfit='jacket', jacket='#3B5A8C', tee='#F7F3E8',
                trousers='#9C7F55', shoes='#FFFFFF', sole=GREENL, earrings=True)
LAWYER = dict(skin='#8D5A3B', hair='#1A1110', hairstyle='slick', outfit='blazer', jacket='#3A4766', trousers='#3A4766',
              shoes='#1A1D26')

def map_pin(x, y, s, c=RED, face=False, t=0):
    g = (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
         f'<path d="M0,0 C-12,-26 -48,-56 -48,-92 A48,48 0 0 1 48,-92 C48,-56 12,-26 0,0 Z" fill="{c}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    if face:
        bl = (t % 2.7) < 0.12
        eyes = ('<path d="M-22,-100 h12 M10,-100 h12" stroke="#1A1D26" stroke-width="5" stroke-linecap="round"/>' if bl else
                '<ellipse cx="-16" cy="-100" rx="6" ry="8" fill="#1A1D26"/><ellipse cx="16" cy="-100" rx="6" ry="8" fill="#1A1D26"/>')
        g += (eyes + '<path d="M-26,-116 L-10,-122 M26,-116 L10,-122" stroke="#1A1D26" stroke-width="4.5" stroke-linecap="round"/>'
              '<path d="M-12,-74 Q0,-82 12,-74" stroke="#1A1D26" stroke-width="5" fill="none" stroke-linecap="round"/>')
    else:
        g += f'<circle cx="0" cy="-92" r="18" fill="{WHITE}"/>'
    return g + '</g>'

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    # title card
    k = pop(lt, 0.0, 0.45)
    card = [f'<rect x="80" y="316" width="920" height="312" rx="20" fill="{CREAM}" stroke="{INK}" stroke-width="6"/>',
            f'<rect x="100" y="336" width="880" height="272" rx="12" fill="none" stroke="{WOOD}" stroke-width="3"/>',
            T(540, 392, 'THE PEOPLE v.', 'CPlay7', 46, WOOD, extra='letter-spacing="3"'),
            T(540, 472, 'YOUR GOOGLE PROFILE', 'CPlay9', fit('YOUR GOOGLE PROFILE', 'CPlay9', 82, 820), INK)]
    g.append(popg(''.join(card), 540, 472, k))
    k2 = pop(lt, 0.55, 0.3)
    if k2 > 0:
        s = 1 + 0.12 * (1 - k2)
        stamp = (f'<rect x="365" y="502" width="350" height="76" rx="14" fill="none" stroke="{RED}" stroke-width="7"/>'
                 + T(540, 560, 'ON TRIAL', 'CMont9', 54, RED, extra='letter-spacing="4"'))
        g.append(f'<g opacity="{k2:.2f}" transform="translate(540,540) rotate(-4) scale({s:.3f}) translate(-540,-540)">{stamp}</g>')
    # judge + bench
    gk, fl = gavel_k(lt, [0.55, 1.45, 2.35])
    hd = solve_hdown(1190, 0.82, 862)
    g.append(judge(540, 1190, 0.82, gk, hd, t, 880))
    g.append(bench(260, 820, 880, FLOOR_Y))
    g.append(impact(*strike_point(540, 1190, 0.82, hd), fl))
    # defendant: nervous map pin
    by = FLOOR_Y - 6 - 12 * abs(math.sin(t * 5))
    g.append(shadow(130, FLOOR_Y - 4, 44))
    g.append(map_pin(130, by, 1.12, RED, True, t))
    dr = (lt * 0.8) % 1
    g.append(f'<path d="M{186},{by-178+dr*30:.1f} q8,14 0,20 q-8,-6 0,-20 Z" fill="#7CC4F2" opacity="{1-dr:.2f}"/>')
    # evidence box
    bx = 852; bw = 206
    g.append(shadow(bx + bw / 2, FLOOR_Y - 4, 90))
    g.append(f'<rect x="{bx}" y="1004" width="{bw}" height="{FLOOR_Y-6-1004}" rx="6" fill="#C9965E" stroke="{INK}" stroke-width="5"/>'
             f'<path d="M{bx},1030 H{bx+bw}" stroke="{INK}" stroke-width="4"/>'
             f'<rect x="{bx+12}" y="1052" width="{bw-24}" height="52" rx="6" fill="{CREAM}" stroke="{INK}" stroke-width="3"/>'
             + T(bx + bw / 2, 1089, 'EVIDENCE', 'CMont8', fit('EVIDENCE', 'CMont8', 30, bw - 36), INK))
    # papers poking out, rustling
    for n in range(3):
        a = 4 * math.sin(t * 3 + n)
        g.append(f'<g transform="rotate({a:.1f},{bx+40+n*50},1004)"><rect x="{bx+20+n*50}" y="{964}" width="40" height="40" fill="{WHITE}" stroke="{INK}" stroke-width="3"/></g>')
    return ''.join(g)

def phone_mock(x0, y0, w, h, lt, t):
    g = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="56" fill="{INK}"/>']
    sx, sy, sw, sh = x0 + 18, y0 + 18, w - 36, h - 36
    g.append(f'<clipPath id="scr"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="40"/></clipPath><g clip-path="url(#scr)">')
    g.append(f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="#E8EEE4"/>')
    # map
    g.append(f'<path d="M{sx+40},{sy+520} C{sx+120},{sy+430} {sx+90},{sy+300} {sx+180},{sy+250} L{sx+260},{sy+200} L{sx+sw},{sy+180} L{sx+sw},{sy+300} C{sx+300},{sy+330} {sx+250},{sy+420} {sx+200},{sy+520} Z" fill="#CFE6C6"/>')
    g.append(f'<path d="M{sx},{sy+360} H{sx+sw} M{sx+110},{sy+120} V{sy+sh} M{sx+300},{sy+120} L{sx+220},{sy+sh} M{sx},{sy+230} L{sx+sw},{sy+470}" stroke="{WHITE}" stroke-width="16"/>')
    g.append(f'<path d="M{sx+sw-110},{sy+120} C{sx+sw-60},{sy+200} {sx+sw-70},{sy+300} {sx+sw-10},{sy+380} L{sx+sw},{sy+380} L{sx+sw},{sy+120} Z" fill="#BFDDF5"/>')
    # pins
    for n, (px, py, ph) in enumerate([(sx + 80, sy + 300, 0), (sx + 340, sy + 270, 1.4), (sx + 230, sy + 430, 2.6)]):
        g.append(map_pin(px, py + 2 * math.sin(t * 3 + ph), 0.42, '#B5B9C2'))
    bounce = abs(math.sin(t * 4)) * 14
    g.append(map_pin(sx + 190, sy + 360 - bounce, 0.62, RED))
    # search bar
    g.append(f'<rect x="{sx+20}" y="{sy+36}" width="{sw-40}" height="72" rx="36" fill="{WHITE}" stroke="{LGREY}" stroke-width="3"/>')
    g.append(icon('search', sx + 64, sy + 72, 1.0, GREY))
    q = 'bike repair near me'
    n = int(clamp((lt - 0.2) / 0.9) * len(q))
    cur = '|' if (t * 2) % 1 < 0.5 and n < len(q) else ''
    g.append(T(sx + 100, sy + 83, q[:n] + cur, 'CMont6', fit(q, 'CMont6', 32, sw - 150), INK, 'start'))
    # result sheet
    ry = sy + 470 + (1 - pop(lt, 1.0, 0.5)) * 330
    g.append(f'<rect x="{sx}" y="{ry:.1f}" width="{sw}" height="{sh}" rx="34" fill="{WHITE}"/>')
    g.append(f'<rect x="{sx+sw/2-40}" y="{ry+16:.1f}" width="80" height="8" rx="4" fill="{LGREY}"/>')
    g.append(T(sx + 30, ry + 82, 'Pedal Point Bikes', 'CMont8', fit('Pedal Point Bikes', 'CMont8', 40, sw - 60), INK, 'start'))
    g.append(T(sx + 30, ry + 128, 'Bike shop', 'CMont6', 30, GREY, 'start'))
    g.append(f'<rect x="{sx+sw-170}" y="{ry+100:.1f}" width="140" height="40" rx="20" fill="#EEF0F3"/>' + T(sx + sw - 100, ry + 130, 'example', 'CMont6', 30, GREY))
    for k in range(5):
        g.append(icon('star', sx + 46 + k * 44, ry + 178, 0.78, YEL if k < 3 else LGREY))
    g.append(T(sx + 262, ry + 190, '(4)', 'CMont6', 30, GREY, 'start'))
    for k, lab in enumerate(['Call', 'Directions']):
        bw = 150 if k == 0 else 210; bx = sx + 30 + k * 170
        g.append(f'<rect x="{bx}" y="{ry+218:.1f}" width="{bw}" height="56" rx="28" fill="#E8F0FC"/>' + T(bx + bw / 2, ry + 256, lab, 'CMont7', 30, BLUED))
    # tap ripple
    rk = clamp((lt - 1.9) / 0.6)
    if 0 < rk < 1:
        g.append(f'<circle cx="{sx+sw/2}" cy="{ry+90:.1f}" r="{20+60*rk:.1f}" fill="{BLUE}" opacity="{0.35*(1-rk):.2f}"/>')
    g.append('</g>')
    g.append(f'<rect x="{x0+w/2-60}" y="{y0+30}" width="120" height="22" rx="11" fill="{INK}"/>')
    return ''.join(g)

def scene2(lt, t):
    g = [shadow(250, FLOOR_Y, 70), figure(250, FLOOR_Y, 0.9, CUSTOMER, 'hold_phone', t, 'smile', phone_glow=True, sway_amt=0.6)]
    k = pop(lt, 0.15, 0.45)
    g.append(popg(phone_mock(500, 330, 500, 790, lt, t), 750, 725, k))
    return ''.join(g)

def scene3(lt, t):
    x0, y0, x1, y1 = 440, 326, 1030, 1000
    g = [easel(x0, x1, y0, y1), board(x0, y0, x1, y1)]
    # panel A
    g.append(exhibit_tag(470, 352, 'A', pop(lt, 0.2)))
    ka = pop(lt, 0.4, 0.4)
    for n in range(3):
        tx = 478 + n * 180
        tile = (f'<rect x="{tx}" y="440" width="160" height="130" rx="12" fill="#D9DCE1" stroke="{GREY}" stroke-width="3"/>'
                + icon('nocam', tx + 80, 505, 1.3, '#8C919B'))
        g.append(popg(tile, tx + 80, 505, pop(lt, 0.4 + n * 0.12)))
    g.append(f'<g opacity="{ka:.2f}">' + T(735, 632, '0 photos', 'CMont9', 44, RED) + '</g>')
    g.append(highlight(466, 424, 538, 228, clamp((lt - 1.0) / 0.5)))
    g.append(f'<path d="M462,672 H1008" stroke="{LGREY}" stroke-width="3"/>')
    # panel B
    g.append(exhibit_tag(470, 694, 'B', pop(lt, 1.2)))
    kb = pop(lt, 1.4, 0.4)
    clock = (f'<circle cx="560" cy="860" r="62" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
             + T(560, 884, '?', 'CMont9', 70, RED))
    g.append(popg(clock, 560, 860, kb))
    hand = math.radians(t * 220)
    g.append(f'<g opacity="{kb:.2f}"><line x1="560" y1="860" x2="{560+40*math.sin(hand):.1f}" y2="{860-40*math.cos(hand):.1f}" stroke="{GREY}" stroke-width="4" stroke-linecap="round" opacity="0.5"/></g>')
    g.append(f'<g opacity="{kb:.2f}">' + T(650, 846, 'Hours:', 'CMont8', 42, INK, 'start') + T(650, 900, 'not listed', 'CMont9', 44, RED, 'start') + '</g>')
    g.append(highlight(476, 780, 524, 162, clamp((lt - 2.0) / 0.5)))
    # lawyer
    g.append(shadow(205, FLOOR_Y, 70))
    g.append(figure(205, FLOOR_Y, 0.86, LAWYER, 'point', t, 'talk', sway_amt=0.4))
    return ''.join(g)

def scene4(lt, t):
    x0, y0, x1, y1 = 50, 326, 640, 1000
    g = [easel(x0, x1, y0, y1), board(x0, y0, x1, y1)]
    g.append(exhibit_tag(80, 352, 'C', pop(lt, 0.2)))
    kc = pop(lt, 0.4, 0.4)
    g.append(popg(f'<circle cx="140" cy="490" r="44" fill="{INK}"/>' + icon('phone', 140, 490, 1.15, WHITE), 140, 490, kc))
    g.append(f'<g opacity="{kc:.2f}">' + T(206, 506, '(352) 555-0147', 'CMono', fit('(352) 555-0147', 'CMono', 46, 396), INK, 'start') + '</g>')
    ks = pop(lt, 0.9, 0.25)
    if ks > 0:
        s = 1 + 0.12 * (1 - ks)
        stamp = (f'<rect x="150" y="560" width="390" height="76" rx="12" fill="none" stroke="{RED}" stroke-width="6"/>'
                 + T(345, 613, 'NOT IN SERVICE', 'CMont9', fit('NOT IN SERVICE', 'CMont9', 44, 350), RED))
        g.append(f'<g opacity="{ks:.2f}" transform="translate(345,598) rotate(-4) scale({s:.3f}) translate(-345,-598)">{stamp}</g>')
    g.append(f'<path d="M72,672 H618" stroke="{LGREY}" stroke-width="3"/>')
    g.append(exhibit_tag(80, 694, 'D', pop(lt, 1.3)))
    kd = pop(lt, 1.5, 0.4)
    g.append(popg(f'<circle cx="140" cy="826" r="40" fill="{INK}"/>' + icon('tag', 140, 826, 1.1, WHITE), 140, 826, kd))
    lab = 'Clothing store'; sz = fit(lab, 'CMont8', 44, 400)
    g.append(f'<g opacity="{kd:.2f}">' + T(200, 842, lab, 'CMont8', sz, INK, 'start') + '</g>')
    kx = clamp((lt - 2.0) / 0.35)
    if kx > 0:
        lw = tw(lab, 'CMont8', sz)
        g.append(f'<path d="M196,826 H{196+(lw+8)*kx:.1f}" stroke="{RED}" stroke-width="7" stroke-linecap="round"/>')
    kg = pop(lt, 2.3, 0.35)
    g.append(f'<g opacity="{kg:.2f}">' + T(200, 912, "It's a bike shop.", 'CMont9', fit("It's a bike shop.", 'CMont9', 42, 400), GREEN, 'start') + '</g>')
    # lawyer, flipped, pointing left
    g.append(shadow(875, FLOOR_Y, 70))
    g.append(figure(875, FLOOR_Y, 0.86, LAWYER, 'point', t, 'talk', flip=True, sway_amt=0.4))
    return ''.join(g)

def scene5(lt, t):
    x0, y0, x1, y1 = 50, 326, 560, 1000
    g = [easel(x0, x1, y0, y1), board(x0, y0, x1, y1)]
    g.append(exhibit_tag(80, 352, 'E', pop(lt, 0.2)))
    k1 = pop(lt, 0.35, 0.4)
    rv = [f'<rect x="82" y="438" width="446" height="250" rx="16" fill="{WHITE}" stroke="{LGREY}" stroke-width="3"/>',
          f'<circle cx="128" cy="484" r="26" fill="#8E6CC0"/>' + T(128, 495, 'J', 'CMont8', 30, WHITE),
          T(170, 496, 'Jordan, example', 'CMont7', 30, INK, 'start')]
    for k in range(5):
        rv.append(icon('star', 118 + k * 40, 546, 0.68, YEL if k < 3 else LGREY))
    rv.append(T(104, 604, '"Great fix. Tough to', 'CMont6', 30, GREY, 'start'))
    rv.append(T(104, 644, 'reach on weekends."', 'CMont6', 30, GREY, 'start'))
    g.append(popg(''.join(rv), 305, 563, k1))
    k2 = pop(lt, 0.9, 0.35)
    g.append(f'<g opacity="{k2:.2f}">' + icon('chat', 116, 740, 1.0, RED) + T(156, 752, 'No reply from owner', 'CMont8', fit('No reply from owner', 'CMont8', 34, 380), RED, 'start') + '</g>')
    k3 = pop(lt, 1.3, 0.35)
    btns = [f'<rect x="82" y="800" width="140" height="58" rx="29" fill="#E8F0FC"/>' + T(152, 839, 'Call', 'CMont7', 30, BLUED),
            f'<rect x="236" y="800" width="186" height="58" rx="29" fill="#E8F0FC"/>' + T(329, 839, 'Directions', 'CMont7', 30, BLUED),
            f'<rect x="82" y="878" width="446" height="70" rx="35" fill="none" stroke="{RED}" stroke-width="4" stroke-dasharray="14 10"/>',
            icon('link', 136, 913, 0.9, RED), T(176, 924, 'No website link', 'CMont8', fit('No website link', 'CMont8', 34, 330), RED, 'start')]
    g.append(f'<g opacity="{k3:.2f}">{"".join(btns)}</g>')
    # witness
    g.append(figure(815, 1112, 0.86, CUSTOMER, 'idle', t, 'talk' if 1.6 < lt < 3.2 else 'smile', sway_amt=0.4))
    g.append(f'<rect x="608" y="846" width="420" height="{FLOOR_Y-846}" fill="{WOOD}" stroke="{WOODDD}" stroke-width="5"/>'
             f'<rect x="594" y="830" width="448" height="22" rx="6" fill="{WOODL}" stroke="{WOODDD}" stroke-width="5"/>'
             f'<rect x="632" y="876" width="372" height="{FLOOR_Y-906}" rx="8" fill="none" stroke="{WOODDD}" stroke-width="4"/>'
             + T(818, 1008, 'WITNESS', 'CPlay9', 44, BRASS, extra='letter-spacing="4"'))
    # speech bubble
    kb = pop(lt, 1.6, 0.4)
    bub = (f'<path d="M620,340 H1030 Q1046,340 1046,356 V520 Q1046,536 1030,536 H850 L818,558 L800,536 H620 Q604,536 604,520 V356 Q604,340 620,340 Z" fill="{WHITE}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
           + T(825, 404, 'The next shop had', 'CMont8', fit('The next shop had', 'CMont8', 38, 400), INK)
           + T(825, 452, 'photos, hours AND', 'CMont8', fit('photos, hours AND', 'CMont8', 38, 400), INK)
           + T(825, 500, 'a website.', 'CMont9', 38, BLUED))
    g.append(popg(bub, 825, 450, kb))
    return ''.join(g)

VERDICT = [('camera', 'Real photos of your shop'), ('clock', 'Correct hours and phone'), ('tag', 'The right category'),
           ('link', 'A link to your website'), ('chat', 'Replies to your reviews')]

def scene6(lt, t):
    g = []
    k = pop(lt, 0.0, 0.45)
    sc = [f'<rect x="96" y="336" width="888" height="438" fill="{CREAM}" stroke="{INK}" stroke-width="5"/>',
          f'<rect x="76" y="318" width="928" height="34" rx="17" fill="{WOODL}" stroke="{INK}" stroke-width="5"/>',
          f'<rect x="76" y="758" width="928" height="34" rx="17" fill="{WOODL}" stroke="{INK}" stroke-width="5"/>',
          T(540, 416, 'THE VERDICT', 'CPlay9', 58, INK, extra='letter-spacing="3"')]
    g.append(popg(''.join(sc), 540, 555, k))
    for n, (ic, lab) in enumerate(VERDICT):
        cy = 472 + n * 60
        kk = pop(lt, 0.45 + n * 0.32, 0.3)
        row = (f'<circle cx="176" cy="{cy}" r="25" fill="{GREEN}"/>' + icon('check', 176, cy + 2, 0.8, WHITE)
               + icon(ic, 240, cy, 0.85, BLUED)
               + T(284, cy + 13, lab, 'CMont8', fit(lab, 'CMont8', 38, 660), INK, 'start'))
        g.append(popg(row, 176, cy, kk))
    gk, fl = gavel_k(lt, [2.25, 2.85])
    hd = solve_hdown(1262, 0.7, 1004)
    g.append(judge(540, 1262, 0.7, gk, hd, t, 1022))
    g.append(bench(240, 840, 1022, FLOOR_Y, seal=True))
    g.append(impact(*strike_point(540, 1262, 0.7, hd), fl))
    # little stack of fixed papers on the bench ledge corners
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    lw = 520; lh = lw * 287 / 900
    k = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{k:.3f}"><image x="{540-lw/2}" y="340" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    k2 = pop(lt, 0.25, 0.4)
    l2 = 'Your Google profile is your'; l3 = 'storefront on Maps.'
    s2 = fit(l2, 'CMont7', 42, 900)
    g.append(f'<g opacity="{k2:.3f}">' + T(540, 640, 'Case closed.', 'CPlay9', 96, WHITE)
             + T(540, 720, l2, 'CMont7', s2, WHITE) + T(540, 774, l3, 'CMont7', s2, WHITE) + '</g>')
    k3 = pop(lt, 0.5, 0.4)
    box = (f'<rect x="150" y="824" width="780" height="120" rx="24" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
           + T(540, 872, 'Make sure it links to a', 'CMont7', 36, INK) + T(540, 918, 'website worth visiting.', 'CMont9', 38, BLUED))
    g.append(popg(box, 540, 884, k3))
    k4 = pop(lt, 0.8, 0.4)
    pulse = 1 + 0.035 * math.sin(t * 5) * (lt > 1.3)
    btn = (f'<rect x="270" y="1000" width="540" height="110" rx="55" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
           + T(540, 1072, 'Send me a DM', 'CMont9', 50, INK))
    g.append(popg(f'<g transform="translate(540,1055) scale({pulse:.3f}) translate(-540,-1055)">{btn}</g>', 540, 1055, k4))
    k5 = pop(lt, 1.05, 0.4)
    g.append(f'<g opacity="{k5:.3f}">' + T(540, 1196, 'thirdhandai.com', 'CMont7', 44, WHITE) + '</g>')
    # gavel tapping in the corners and a sweeping verdict icon row
    for n, (ic, _) in enumerate(VERDICT):
        cx = 220 + n * 160; cy = 1310 + 8 * math.sin(t * 3 + n)
        chip = f'<circle cx="{cx}" cy="{cy:.1f}" r="44" fill="{BLUED}" stroke="{WHITE}" stroke-width="4"/>' + icon(ic, cx, cy, 1.05, WHITE)
        g.append(popg(chip, cx, cy, pop(lt, 1.2 + n * 0.12)))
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
    parts.append(header(t, i, lt))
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
