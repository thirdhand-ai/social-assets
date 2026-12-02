#!/usr/bin/env python3
"""Third Hand AI reel: "Who Owns Your Website?" (tabletop board game).
Story: an example dog groomer's piece lands on bad squares (web guy stopped answering, domain expired,
who has the password, no backup -> back to start), then the safe square: keep the keys in your name.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (GMont*, GTitan, GHand)."""
import math, random, base64, os, sys, subprocess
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
BLUE = '#2A73D9'; BLUED = '#1450A8'; GREEN = '#1A845C'; GREENL = '#2BBF7F'
YEL = '#FFC72C'; RED = '#E5484D'; ORANGE = '#E87D1E'; PURPLE = '#7B5CD6'; SLATE = '#4A5A78'
NAVY = '#262A57'; WOOD = '#C68A52'; WOODD = '#A9703E'

SCENES = [(0.0, 3.2), (3.2, 6.6), (6.6, 10.0), (10.0, 13.4), (13.4, 16.8), (16.8, 20.4), (20.4, 24.0)]
DUR = SCENES[-1][1]
FADE = 0.4
STAGE_TOP, FLOOR_Y, BAND_TOP = 320, 1404, 1460

WALLS = ['#FFF4DC', '#FCE6E1', '#FFEBD6', '#ECE8FA', '#E6EBF3', '#E3F4EC', BLUE]
SCOL = [YEL, RED, ORANGE, PURPLE, SLATE, GREEN, BLUE]
CAPTIONS = [
    ('Who actually holds *the keys to your website?*', 'key'),
    ('Your web guy *stops answering.*', 'chat'),
    ('The renewal notice went to *his email, not yours.*', 'mail'),
    ('Nobody knows *the hosting password.*', 'lock'),
    ('The site crashes with no backup. *Back to start.*', 'back'),
    ('The fix: keep *the keys in your name.*', 'key'),
    None,
]
# top track: 12 squares. index -> fill, icon
TRACK = {0: (WHITE, 'flag'), 1: ('#D6E6FB', None), 2: (RED, 'chat'), 3: ('#FFF0B8', None), 4: ('#FAD7DF', None),
         5: (ORANGE, 'globe'), 6: (GREEN, 'key'), 7: (PURPLE, 'lock'), 8: ('#D6E6FB', None), 9: (SLATE, 'cloud'),
         10: ('#FFF0B8', None), 11: (YEL, 'trophy')}
# per scene: (die value, start square, end square, bounce back to)
ROLLS = [(6, 0, 0, None), (2, 0, 2, None), (3, 2, 5, None), (2, 5, 7, None), (2, 7, 9, 0), (6, 0, 6, None), (5, 6, 11, None)]

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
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

def TF(x, y, s, font, size, fill, maxw, anchor='middle', extra=''):
    return T(x, y, s, font, fit(s, font, size, maxw), fill, anchor, extra)

def popg(inner, cx, cy, k):
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k*2):.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

# ---------------- icons (about 48x48, centred) ----------------
def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    sw = 'fill="none" stroke="%s" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"' % c
    if kind == 'key':
        g += f'<circle cx="-10" cy="0" r="11" {sw}/><path d="M1,0 H22 M15,0 V9 M21,0 V7" {sw}/>'
    elif kind == 'lock':
        g += f'<rect x="-16" y="-4" width="32" height="24" rx="5" fill="{c}"/><path d="M-10,-4 V-11 A10,10 0 0 1 10,-11 V-4" {sw}/>'
    elif kind == 'chat':
        g += f'<path d="M-20,-16 H20 Q24,-16 24,-12 V8 Q24,12 20,12 H-4 L-14,21 V12 H-20 Q-24,12 -24,8 V-12 Q-24,-16 -20,-16 Z" fill="{c}"/>'
    elif kind == 'mail':
        g += f'<rect x="-22" y="-15" width="44" height="30" rx="4" {sw}/><path d="M-20,-12 L0,4 L20,-12" {sw}/>'
    elif kind == 'globe':
        g += f'<circle r="20" {sw}/><ellipse rx="9" ry="20" {sw}/><path d="M-20,0 H20" {sw}/>'
    elif kind == 'cloud':
        g += (f'<path d="M-16,12 H16 A10,10 0 0 0 14,-8 A14,14 0 0 0 -12,-8 A10,10 0 0 0 -16,12 Z" fill="{c}"/>')
    elif kind == 'back':
        g += f'<path d="M14,-14 A16,16 0 1 1 -6,-16" {sw}/><path d="M-14,-24 L-5,-16 L-14,-7" {sw}/>'
    elif kind == 'flag':
        g += f'<path d="M-12,22 V-22" {sw}/><path d="M-12,-20 H16 L10,-10 L16,0 H-12 Z" fill="{c}"/>'
    elif kind == 'trophy':
        g += (f'<path d="M-14,-20 H14 V-6 A14,14 0 0 1 -14,-6 Z" fill="{c}"/><path d="M-14,-16 H-22 Q-22,-2 -10,0 M14,-16 H22 Q22,-2 10,0" {sw}/>'
              f'<rect x="-4" y="6" width="8" height="8" fill="{c}"/><rect x="-12" y="14" width="24" height="7" rx="2" fill="{c}"/>')
    elif kind == 'check':
        g += f'<path d="M-15,0 l10,11 l20,-22" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'list':
        for yy in (-14, 0, 14):
            g += f'<rect x="-21" y="{yy-4}" width="8" height="8" rx="2" fill="{c}"/><rect x="-8" y="{yy-3.5}" width="29" height="7" rx="3.5" fill="{c}"/>'
    elif kind == 'warn':
        g += f'<path d="M0,-20 L22,18 H-22 Z" fill="{c}"/><path d="M0,-6 V5" stroke="{INK}" stroke-width="5" stroke-linecap="round"/><circle cx="0" cy="12" r="3" fill="{INK}"/>'
    elif kind == 'star':
        pts = ' '.join(f'{(20 if k % 2 == 0 else 9)*math.sin(k*math.pi/5):.1f},{-(20 if k % 2 == 0 else 9)*math.cos(k*math.pi/5):.1f}' for k in range(10))
        g += f'<polygon points="{pts}" fill="{c}"/>'
    elif kind == 'phone':
        g += f'<rect x="-13" y="-22" width="26" height="44" rx="6" {sw}/><path d="M-4,15 H4" {sw}/>'
    return g + '</g>'

PIPS = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
        5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], 6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}

def die(cx, cy, size, val, rot=0, fill=WHITE, pip=INK, stroke=5):
    h = size / 2; o = size * 0.26
    g = f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({rot:.1f})"><rect x="{-h}" y="{-h}" width="{size}" height="{size}" rx="{size*0.18:.1f}" fill="{fill}" stroke="{INK}" stroke-width="{stroke}"/>'
    for px, py in PIPS[val]:
        g += f'<circle cx="{px*o:.1f}" cy="{py*o:.1f}" r="{size*0.085:.1f}" fill="{pip}"/>'
    return g + '</g>'

def pawn(x, y, s, col):
    """game pawn, base centre at x,y, about 84 tall and 56 wide at s=1"""
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
            f'<rect x="-28" y="-16" width="56" height="16" rx="8" fill="{col}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M-16,-50 Q-10,-30 -22,-16 H22 Q10,-30 16,-50 Z" fill="{col}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
            f'<ellipse cx="0" cy="-52" rx="20" ry="6" fill="{col}" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="0" cy="-70" r="15" fill="{col}" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="-5" cy="-75" r="4" fill="#FFFFFF" opacity="0.7"/></g>')

def sparkle(x, y, r, t, ph=0, c=YEL):
    k = 0.6 + 0.4 * math.sin(t * 5 + ph); rr = r * k
    return f'<path d="M{x},{y-rr:.1f} Q{x},{y} {x+rr:.1f},{y} Q{x},{y} {x},{y+rr:.1f} Q{x},{y} {x-rr:.1f},{y} Q{x},{y} {x},{y-rr:.1f} Z" fill="{c}"/>'

# ---------------- top: game box header + track ----------------
TX0, TSW, TSH, TGAP, TY = 38, 80, 112, 4, 184

def pawn_square(i, lt):
    """which square the top pawn sits in, plus pop scale (0..1)"""
    val, a, b, bounce = ROLLS[i]
    if lt < 0.7: return a, 1.0
    steps = b - a
    k = (lt - 0.7) / 0.2
    n = min(steps, int(k))
    sq = a + n
    frac = k - int(k) if n < steps else 1.0
    s = ease(frac / 0.6) if n > 0 and n <= steps and frac < 0.6 else 1.0
    if bounce is not None and lt > 0.7 + steps * 0.2 + 0.6:
        lt2 = lt - (0.7 + steps * 0.2 + 0.6)
        sq = bounce; s = ease(lt2 / 0.25)
    return sq, s

def top_band(t, i, lt):
    g = [f'<rect x="0" y="0" width="{W}" height="{STAGE_TOP}" fill="{NAVY}"/>']
    # title plate with corner stripes
    g.append(f'<rect x="24" y="20" width="736" height="144" rx="20" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>')
    g.append('<clipPath id="plate"><rect x="27" y="23" width="730" height="138" rx="17"/></clipPath>')
    g.append('<g clip-path="url(#plate)">' + ''.join(f'<rect x="{27+k*24}" y="23" width="24" height="138" fill="{c}"/>' for k, c in enumerate([RED, YEL, GREEN, BLUE])) + '</g>')
    g.append(f'<path d="M123,23 V161" stroke="{INK}" stroke-width="4"/>')
    g.append(TF(150, 94, 'OWN YOUR WEBSITE', 'GTitan', 52, INK, 590, 'start'))
    g.append(TF(150, 140, 'THE BOARD GAME  ·  1 PLAYER', 'GMontXB', 30, GREY, 590, 'start', 'xml:space="preserve"'))
    # turn chip
    g.append(f'<rect x="784" y="20" width="126" height="144" rx="20" fill="{YEL}" stroke="{INK}" stroke-width="5"/>')
    if i < 6:
        g.append(T(847, 70, 'TURN', 'GMontXB', 30, INK)); g.append(T(847, 140, str(i + 1), 'GTitan', 64, INK))
    else:
        g.append(T(847, 70, 'YOU', 'GMontXB', 30, INK)); g.append(T(847, 136, 'WIN', 'GTitan', 44, INK))
    # die: tumbles at the start of each scene, then settles with a gentle wobble
    val = ROLLS[i][0]
    if lt < 0.65 and i > 0:
        r = random.Random(int(lt / 0.08) + i * 100)
        rot = lt * 900; v = r.randint(1, 6); cy = 92 - 26 * abs(math.sin(lt * 14)) * (1 - lt / 0.65)
    else:
        rot = 4 * math.sin(t * 2.4); v = val; cy = 92
    g.append(die(996, cy, 96, v, rot))
    # track
    sq, ps = pawn_square(i, lt)
    chase = int(t * 6) % 12
    for k in range(12):
        x = TX0 + k * (TSW + TGAP)
        fill, ic = TRACK[k]
        g.append(f'<rect x="{x}" y="{TY}" width="{TSW}" height="{TSH}" rx="12" fill="{fill}" stroke="{INK}" stroke-width="4"/>')
        if k == chase and k != sq:
            g.append(f'<rect x="{x+8}" y="{TY+8}" width="{TSW-16}" height="{TSH-16}" rx="8" fill="none" stroke="{WHITE if fill not in (WHITE,) else YEL}" stroke-width="4" opacity="0.8"/>')
        if ic and k != sq:
            col = INK if fill in (WHITE, YEL) else WHITE
            g.append(icon(ic, x + TSW / 2, TY + TSH / 2, 1.0, col))
    x = TX0 + sq * (TSW + TGAP) + TSW / 2
    bob = 2 * math.sin(t * 4)
    if ps > 0:
        g.append(f'<g transform="translate({x:.1f},{TY+TSH-12}) scale({back(ps):.3f}) translate({-x:.1f},{-(TY+TSH-12)})">{pawn(x, TY + TSH - 12 + bob * 0, 0.95, GREENL)}</g>')
    return ''.join(g)

# ---------------- bottom: wooden table, scrolling track, spinner, dice ----------------
BSQ, BSP, BY = 136, 152, 1490
BCOLS = [('#D6E6FB', 'key', BLUE), (RED, 'chat', WHITE), ('#FFF0B8', 'globe', ORANGE), (PURPLE, 'lock', WHITE),
         ('#E3F4EC', 'cloud', GREEN), (ORANGE, 'mail', WHITE), ('#FAD7DF', 'star', RED), (GREEN, 'check', WHITE)]

def bottom_band(t):
    g = [f'<rect x="0" y="{BAND_TOP}" width="{W}" height="{H-BAND_TOP}" fill="{WOOD}"/>',
         f'<rect x="0" y="{BAND_TOP}" width="{W}" height="12" fill="{WOODD}"/>']
    for k, yy in enumerate((1666, 1734, 1806, 1878)):
        g.append(f'<path d="M0,{yy} C200,{yy-8} 420,{yy+8} 640,{yy} S940,{yy-6} 1080,{yy+2}" stroke="{WOODD}" stroke-width="3" fill="none" opacity="0.6"/>')
    # scrolling track strip
    speed = BSP / 2.6
    off = (t * speed) % BSP
    jbase = int((t * speed) // BSP)
    for k in range(-1, 9):
        x = 20 + k * BSP - off
        j = (k + jbase) % len(BCOLS)
        fill, ic, icc = BCOLS[j]
        g.append(f'<rect x="{x:.1f}" y="{BY}" width="{BSQ}" height="{BSQ}" rx="16" fill="{fill}" stroke="{INK}" stroke-width="4"/>')
        g.append(icon(ic, x + 40, BY + 40, 0.8, icc))
    # pawn hops one square every 2.6 s, so it holds its spot on screen while the strip slides
    ph = t % 2.6
    x = 20 + 4 * BSP - off + BSQ / 2 + 22
    s = back(clamp(ph / 0.3))
    g.append(f'<g transform="translate({x:.1f},{BY+BSQ-14}) scale({s:.3f}) translate({-x:.1f},{-(BY+BSQ-14)})">{pawn(x, BY + BSQ - 14, 0.9, GREENL)}</g>')
    # spinner
    scx, scy, sr = 140, 1784, 104
    cols = [RED, YEL, GREEN, BLUE]
    g.append(f'<circle cx="{scx}" cy="{scy}" r="{sr}" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>')
    for k, c in enumerate(cols):
        a0, a1 = k * math.pi / 2, (k + 1) * math.pi / 2; rr = sr - 10
        g.append(f'<path d="M{scx},{scy} L{scx+rr*math.cos(a0):.1f},{scy+rr*math.sin(a0):.1f} A{rr},{rr} 0 0 1 {scx+rr*math.cos(a1):.1f},{scy+rr*math.sin(a1):.1f} Z" fill="{c}"/>')
    ang = t * 260 + 40 * math.sin(t * 1.3)
    g.append(f'<g transform="translate({scx},{scy}) rotate({ang:.1f})"><path d="M0,-76 L12,-10 L-12,-10 Z" fill="{INK}"/><path d="M-6,0 L0,40 L6,0 Z" fill="{INK}"/></g>')
    g.append(f'<circle cx="{scx}" cy="{scy}" r="14" fill="{INK}"/><circle cx="{scx}" cy="{scy}" r="6" fill="{WHITE}"/>')
    # two dice rolling back and forth
    per = 4.0
    ph = (t % per) / per
    tri = 2 * ph if ph < 0.5 else 2 - 2 * ph
    k = 0.5 - 0.5 * math.cos(math.pi * tri)
    x0 = 330 + k * 500
    dist = x0
    for d, dx in enumerate((0, 140)):
        x = x0 + dx + 40
        rot = dist * 1.2 + d * 30
        v = (int(dist / 60) + d * 3) % 6 + 1
        g.append(f'<ellipse cx="{x:.1f}" cy="1836" rx="44" ry="9" fill="#000000" opacity="0.18"/>')
        g.append(die(x, 1776, 80, v, rot))
    return ''.join(g)

# ---------------- stage pieces ----------------
def stage_bg(i):
    wall = WALLS[i]
    g = [f'<rect x="0" y="{STAGE_TOP}" width="{W}" height="{BAND_TOP-STAGE_TOP}" fill="{wall}"/>']
    if i < 6:
        g.append(f'<rect x="0" y="{FLOOR_Y-24}" width="{W}" height="{BAND_TOP-FLOOR_Y+24}" fill="{shade(wall, 0.9)}"/>')
    return ''.join(g)

def caption(text, kind, lt, col):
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
            ww = tw(wd + ' ', 'GMontXB', sz)
            if cur + ww - tw(' ', 'GMontXB', sz) > maxw and lines[-1]:
                lines.append([]); cur = 0
            lines[-1].append((wd, hlb)); cur += ww
        return lines
    lines = wrap(size)
    while len(lines) > 2: size -= 2; lines = wrap(size)
    for ln in lines:
        assert tw(' '.join(w for w, _ in ln), 'GMontXB', size) <= maxw
    inner = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="22" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
             f'<rect x="{x0+18}" y="{y0+18}" width="140" height="{h-36}" rx="16" fill="{col}"/>',
             icon(kind, x0 + 88, y0 + h / 2, 1.6, INK if col == YEL else WHITE)]
    lh = size * 1.22
    ty = y0 + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for li, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BLUED if hlb else INK}">{esc(wd)} </tspan>' for wd, hlb in ln)
        inner.append(f'<text x="{x0+188}" y="{ty+li*lh:.1f}" font-family="GMontXB" font-size="{size}" text-anchor="start" xml:space="preserve">{spans}</text>')
    dy = (1 - ease(k)) * -30
    return f'<g opacity="{clamp(k*1.5):.3f}" transform="translate(0,{dy:.1f})">{"".join(inner)}</g>'

DANA = dict(skin='#8D5A3C', hair='#1E1410', hairstyle='long', outfit='smock', smock='#2BA3A0',
            trousers='#3C4A66', shoes='#FFFFFF', sole='#2BA3A0', earrings=True)

def dana(pose, mood, t, x=868, s=0.8, glow=False):
    return figure(x, FLOOR_Y, s, DANA, pose, t, mood, phone_glow=glow, sway_amt=0.6)

CX0, CY0, CW, CH = 50, 556, 640, 824   # space card
def space_card(title, col, footer, footer_col=None, sid='c'):
    """board-square card: coloured title band, white body, rule pill at the bottom"""
    g = [f'<rect x="{CX0}" y="{CY0}" width="{CW}" height="{CH}" rx="28" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
         f'<clipPath id="cc{sid}"><rect x="{CX0+3}" y="{CY0+3}" width="{CW-6}" height="{CH-6}" rx="25"/></clipPath>',
         f'<g clip-path="url(#cc{sid})"><rect x="{CX0}" y="{CY0}" width="{CW}" height="164" fill="{col}"/></g>',
         f'<path d="M{CX0},{CY0+164} H{CX0+CW}" stroke="{INK}" stroke-width="5"/>']
    lines = title if isinstance(title, list) else [title]
    sz = min(fit(l, 'GTitan', 56, CW - 80) for l in lines)
    for k, l in enumerate(lines):
        yy = CY0 + 82 + (k - (len(lines) - 1) / 2) * 62 + sz * 0.36
        g.append(T(CX0 + CW / 2, yy, l, 'GTitan', sz, WHITE))
    fc = footer_col or INK
    fy = CY0 + CH - 88
    g.append(f'<rect x="{CX0+40}" y="{fy}" width="{CW-80}" height="64" rx="32" fill="{shade(col,1.0) if footer_col else PALE}" stroke="{INK}" stroke-width="4"/>')
    g.append(TF(CX0 + CW / 2, fy + 45, footer, 'GHand', 44, WHITE if footer_col else INK, CW - 130))
    return ''.join(g)

def chip(x, y, w, h, text, t, font='GMontXB', size=34, fill=WHITE, tc=INK, bob=True):
    by = 5 * math.sin(t * 2.5) if bob else 0
    return (f'<g transform="translate(0,{by:.1f})"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="{fill}" stroke="{INK}" stroke-width="5"/>'
            + TF(x + w / 2, y + h / 2 + size * 0.36, text, font, size, tc, w - 50) + '</g>')

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    bx, by, bw, bh = 50, 556, 640, 824
    g.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="30" fill="{NAVY}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<clipPath id="lid"><rect x="{bx+3}" y="{by+3}" width="{bw-6}" height="{bh-6}" rx="27"/></clipPath>')
    stripes = ''.join(f'<path d="M{bx-200+k*120},{by+bh} L{bx+40+k*120},{by} L{bx+100+k*120},{by} L{bx-140+k*120},{by+bh} Z" fill="{c}" opacity="0.9"/>'
                      for k, c in enumerate([RED, YEL, GREEN, BLUE, PURPLE, ORANGE, RED, YEL, GREEN]))
    g.append(f'<g clip-path="url(#lid)">{stripes}</g>')
    k = pop(lt, 0.1, 0.45)
    plate = [f'<rect x="96" y="612" width="548" height="420" rx="26" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>']
    for n, (l, c) in enumerate([('WHO OWNS', INK), ('YOUR', BLUE), ('WEBSITE?', RED)]):
        plate.append(TF(370, 722 + n * 112, l, 'GTitan', 100, c, 470))
    g.append(popg(''.join(plate), 370, 822, k))
    k2 = pop(lt, 0.6, 0.4)
    g.append(popg(f'<rect x="96" y="1060" width="548" height="80" rx="40" fill="{YEL}" stroke="{INK}" stroke-width="5"/>' +
                  TF(370, 1112, 'Don\'t lose this game', 'GMontXB', 36, INK, 480), 370, 1100, k2))
    # dice land on the lid
    for d, (dx, val, ph) in enumerate([(230, 6, 0.9), (420, 4, 1.05)]):
        kk = pop(lt, ph, 0.45)
        if kk <= 0: continue
        rot = (1 - kk) * 220 + (8 if d else -6)
        yy = 1262 - (1 - kk) * 120
        g.append(f'<g opacity="{clamp(kk*2):.3f}">{die(dx + (1 - kk) * -60, yy, 110, val, rot)}</g>')
    g.append(f'<g>{pawn(570, 1326, 1.05, GREENL)}</g>')
    g.append(dana('idle', 'smile', t))
    kc = pop(lt, 1.4, 0.4)
    g.append(popg(chip(724, 600, 320, 96, "It's mine... right?", t), 884, 648, kc))
    return ''.join(g)

def scene2(lt, t):
    g = [space_card(['WEB GUY STOPPED', 'ANSWERING'], RED, 'Lose 2 turns', sid='2')]
    g.append(TF(370, 776, "Dana's Dog Grooming (example)", 'GMontSemi', 30, GREY, 560))
    msgs = [('Mon 9:14 AM', 'Can you update our hours?'), ('Wed 2:30 PM', 'Hey, any update?'), ('Fri 8:05 AM', 'Hello??')]
    for k, (tm, msg) in enumerate(msgs):
        kk = pop(lt, 0.3 + k * 0.5, 0.3)
        if kk <= 0: continue
        y = 806 + k * 138
        sz = fit(msg, 'GMontBold', 32, 470)
        bw = tw(msg, 'GMontBold', sz) + 56
        inner = (T(650, y + 30, tm, 'GMontSemi', 30, GREY, 'end') +
                 f'<rect x="{660-bw:.1f}" y="{y+44}" width="{bw:.1f}" height="72" rx="24" fill="{BLUE}"/>' +
                 T(660 - bw / 2, y + 44 + 36 + sz * 0.36, msg, 'GMontBold', sz, WHITE))
        g.append(popg(inner, 660 - bw / 2, y + 80, kk))
    kk = pop(lt, 2.0, 0.35)
    g.append(popg(f'<rect x="90" y="1222" width="300" height="60" rx="30" fill="{PALE}" stroke="#C5CAD3" stroke-width="3"/>' +
                  f'<circle cx="126" cy="1252" r="11" fill="{RED}"/>' + T(150, 1263, 'No reply yet', 'GMontBold', 30, GREY, 'start'), 240, 1252, kk))
    g.append(dana('hold_phone', 'worried', t, glow=True))
    return ''.join(g)

def scene3(lt, t):
    g = [space_card(['DOMAIN', 'EXPIRED'], ORANGE, 'Scramble to win it back', sid='3')]
    # browser
    g.append(f'<rect x="86" y="756" width="568" height="268" rx="18" fill="{PALE}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<path d="M86,812 H654" stroke="{INK}" stroke-width="4"/>')
    for k, c in enumerate([RED, YEL, GREENL]):
        g.append(f'<circle cx="{116+k*28}" cy="784" r="9" fill="{c}"/>')
    g.append(f'<rect x="210" y="766" width="428" height="36" rx="18" fill="{WHITE}" stroke="#C5CAD3" stroke-width="2"/>')
    g.append(TF(424, 794, 'danasgrooming.com', 'GMontSemi', 30, GREY, 400))
    k = pop(lt, 0.35, 0.35)
    shake = 5 * math.sin(lt * 38) * clamp(1 - (lt - 0.7) / 0.4) if lt > 0.7 else 0
    g.append(f'<g transform="translate({shake:.1f},0)">' + popg(icon('warn', 370, 870, 1.5, ORANGE) +
             T(370, 950, 'This domain has expired.', 'GMontXB', fit('This domain has expired.', 'GMontXB', 36, 520), INK) +
             T(370, 996, 'Renew it to bring it back.', 'GMontSemi', fit('Renew it to bring it back.', 'GMontSemi', 30, 520), GREY), 370, 920, k) + '</g>')
    # renewal email
    k2 = pop(lt, 1.2, 0.4)
    mail = (f'<rect x="86" y="1052" width="568" height="214" rx="18" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>'
            f'<rect x="108" y="1074" width="96" height="96" rx="16" fill="{ORANGE}"/>' + icon('mail', 156, 1122, 1.3, WHITE) +
            T(226, 1110, 'Renewal reminder', 'GMontXB', fit('Renewal reminder', 'GMontXB', 34, 410), INK, 'start') +
            T(226, 1152, 'Sent 30 days ago', 'GMontSemi', 30, GREY, 'start') +
            f'<rect x="108" y="1188" width="524" height="56" rx="12" fill="#FFEBD6"/>' +
            T(370, 1227, 'To: your old web guy', 'GMontBold', fit('To: your old web guy', 'GMontBold', 32, 490), INK))
    g.append(popg(mail, 370, 1159, k2))
    g.append(dana('shrug', 'annoyed', t))
    return ''.join(g)

def scene4(lt, t):
    g = [space_card(['WHO HAS THE', 'PASSWORD?'], PURPLE, 'Locked out. Skip a turn.', sid='4')]
    g.append(T(90, 800, 'Hosting account', 'GMontXB', 36, INK, 'start'))
    g.append(f'<rect x="90" y="822" width="560" height="60" rx="12" fill="{PALE}" stroke="#C5CAD3" stroke-width="3"/>')
    g.append(T(112, 863, 'Email:', 'GMontBold', 30, GREY, 'start'))
    g.append(T(220, 863, '???', 'GMontXB', 30, INK, 'start'))
    g.append(f'<rect x="90" y="898" width="560" height="60" rx="12" fill="{PALE}" stroke="#C5CAD3" stroke-width="3"/>')
    g.append(T(112, 939, 'Password:', 'GMontBold', 30, GREY, 'start'))
    att = int(clamp((lt - 0.2) / 2.2) * 3) if lt > 0.2 else 0
    dots = int(((lt - 0.2) % 0.73) / 0.73 * 9) if lt > 0.2 and att < 3 else 8
    g.append(''.join(f'<circle cx="{296+d*24}" cy="928" r="7" fill="{INK}"/>' for d in range(dots)))
    if lt > 0.9:
        sh = 6 * math.sin(lt * 40) * clamp(1 - ((lt - 0.9) % 0.73) / 0.3)
        g.append(f'<g transform="translate({sh:.1f},0)"><rect x="90" y="976" width="560" height="64" rx="12" fill="#FDE3E4" stroke="{RED}" stroke-width="3"/>' +
                 f'<circle cx="126" cy="1008" r="16" fill="{RED}"/><path d="M119,1001 l14,14 M133,1001 l-14,14" stroke="{WHITE}" stroke-width="4" stroke-linecap="round"/>' +
                 T(156, 1019, 'Wrong password', 'GMontBold', 32, RED, 'start') + '</g>')
    guesses = ['dana123', 'Grooming1', 'Password!']
    for k, gs in enumerate(guesses):
        kk = pop(lt, 0.5 + k * 0.6, 0.3)
        if kk <= 0: continue
        x = 92 + k * 190; y = 1086; rot = (-3, 2, -2)[k]
        sz = fit(gs, 'GHand', 40, 136)
        inner = (f'<g transform="rotate({rot},{x+86},{y+76})"><rect x="{x}" y="{y}" width="172" height="150" rx="6" fill="{("#FFF0B8", "#D6F5E3", "#FAD7DF")[k]}" stroke="{INK}" stroke-width="3"/>' +
                 T(x + 86, y + 86, gs, 'GHand', sz, INK))
        if lt > 0.85 + k * 0.6:
            wl = tw(gs, 'GHand', sz) * clamp((lt - 0.85 - k * 0.6) / 0.2)
            inner += f'<path d="M{x+86-tw(gs,"GHand",sz)/2:.1f},{y+74} h{wl:.1f}" stroke="{RED}" stroke-width="5" stroke-linecap="round"/>'
        g.append(popg(inner + '</g>', x + 86, y + 76, kk))
    g.append(dana('phone_ear', 'worried', t))
    kc = pop(lt, 1.6, 0.35)
    g.append(popg(chip(724, 620, 320, 96, 'Ring... ring...', t, size=34), 884, 668, kc))
    return ''.join(g)

def scene5(lt, t):
    g = [space_card(['NO BACKUP'], SLATE, 'Rebuild from scratch', sid='5')]
    # crashed site
    g.append(f'<rect x="86" y="756" width="568" height="290" rx="18" fill="{PALE}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<path d="M86,812 H654" stroke="{INK}" stroke-width="4"/>')
    for k, c in enumerate([RED, YEL, GREENL]):
        g.append(f'<circle cx="{116+k*28}" cy="784" r="9" fill="{c}"/>')
    g.append(f'<rect x="210" y="766" width="428" height="36" rx="18" fill="{WHITE}" stroke="#C5CAD3" stroke-width="2"/>')
    g.append(TF(424, 794, 'danasgrooming.com', 'GMontSemi', 30, GREY, 400))
    crash = lt > 0.6
    blocks = [(116, 836, 250, 34), (116, 886, 508, 20), (116, 920, 460, 20), (116, 954, 380, 20), (116, 996, 200, 30)]
    for k, (x, y, w, h) in enumerate(blocks):
        if crash:
            dy = min(40, (lt - 0.6) * 60 * (k + 1) * 0.4); a = clamp(1 - (lt - 0.6) / 0.6)
            g.append(f'<rect x="{x}" y="{y+dy:.1f}" width="{w}" height="{h}" rx="8" fill="#C5CAD3" opacity="{a:.2f}"/>')
        else:
            g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#C5CAD3"/>')
    k = pop(lt, 0.9, 0.35)
    g.append(popg(f'<rect x="166" y="866" width="408" height="130" rx="18" fill="{WHITE}" stroke="{RED}" stroke-width="4"/>' +
                  icon('warn', 220, 931, 1.2, RED) + T(266, 922, 'Site crashed', 'GMontXB', 36, INK, 'start') +
                  T(266, 964, 'Error 500', 'GMontSemi', 30, GREY, 'start'), 370, 931, k))
    k2 = pop(lt, 1.4, 0.35)
    g.append(popg(f'<rect x="86" y="1068" width="568" height="80" rx="18" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>' +
                  icon('cloud', 140, 1108, 1.3, '#9AA0AE') + T(186, 1120, 'Backups found:', 'GMontBold', 32, INK, 'start') +
                  T(620, 1120, '0', 'GMontBlack', 40, RED, 'end'), 370, 1108, k2))
    k3 = pop(lt, 1.9, 0.35)
    nud = -8 * max(0, math.sin(t * 5)) * (k3 >= 1)
    g.append(popg(f'<g transform="translate({nud:.1f},0)"><rect x="86" y="1170" width="568" height="96" rx="48" fill="{INK}"/>' +
                  icon('back', 150, 1218, 1.1, YEL) + T(196, 1230, 'Back to START', 'GTitan', 40, YEL, 'start') +
                  icon('flag', 600, 1218, 1.0, WHITE) + '</g>', 370, 1218, k3))
    g.append(dana('idle', 'worried', t))
    kc = pop(lt, 1.0, 0.35)
    g.append(popg(chip(744, 620, 280, 96, 'Wait, what?', t), 884, 668, kc))
    return ''.join(g)

KEYS = [('globe', 'Domain in your name', BLUE), ('cloud', 'Hosting in your name', ORANGE),
        ('list', 'Shared login list', PURPLE), ('key', 'Backups you can grab', RED)]

def scene6(lt, t):
    g = [space_card(['SAFE SQUARE:', 'KEEP THE KEYS'], GREEN, 'Bonus: you call the shots', footer_col=GREEN, sid='6')]
    for k, (ic, lab, c) in enumerate(KEYS):
        y = 754 + k * 128
        kk = pop(lt, 0.25 + k * 0.45, 0.35)
        if kk <= 0: continue
        inner = (f'<rect x="86" y="{y}" width="568" height="108" rx="20" fill="{PALE}" stroke="{INK}" stroke-width="4"/>'
                 f'<rect x="104" y="{y+16}" width="76" height="76" rx="16" fill="{c}"/>' + icon(ic, 142, y + 54, 1.15, WHITE) +
                 T(202, y + 66, lab, 'GMontBold', fit(lab, 'GMontBold', 32, 366), INK, 'start'))
        kc = pop(lt, 0.5 + k * 0.45, 0.3)
        if kc > 0:
            inner += popg(f'<circle cx="614" cy="{y+54}" r="24" fill="{GREEN}"/>' + icon('check', 614, y + 54, 0.72, WHITE), 614, y + 54, kc)
        g.append(f'<g opacity="{kk:.3f}" transform="translate({(1-kk)*-30:.1f},0)">{inner}</g>')
    g.append(dana('cheer', 'happy', t))
    if lt > 2.0:
        g.append(sparkle(760, 760, 22, t)); g.append(sparkle(1000, 800, 18, t, 2)); g.append(sparkle(990, 1000, 14, t, 4))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    lw = 540; lh = lw * 287 / 900
    k = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{k:.3f}"><image x="{540-lw/2}" y="372" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    k2 = pop(lt, 0.25, 0.4)
    s1 = fit('Not sure who holds', 'GMontBlack', 68, 960)
    g.append(f'<g opacity="{k2:.3f}">' + T(540, 640, 'Not sure who holds', 'GMontBlack', s1, WHITE) +
             T(540, 718, 'your keys?', 'GMontBlack', s1, YEL) + '</g>')
    # winner card
    k3 = pop(lt, 0.55, 0.45)
    card = [f'<rect x="150" y="770" width="780" height="300" rx="28" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
            f'<clipPath id="win"><rect x="153" y="773" width="774" height="294" rx="25"/></clipPath>',
            f'<g clip-path="url(#win)"><rect x="150" y="770" width="200" height="300" fill="{YEL}"/></g>',
            f'<path d="M350,770 V1070" stroke="{INK}" stroke-width="5"/>',
            icon('trophy', 250, 900, 2.6, INK)]
    card.append(T(250, 1030, 'WIN', 'GTitan', 44, INK))
    for n, (ic, lab, c) in enumerate([('globe', 'Domain', BLUE), ('cloud', 'Hosting', ORANGE), ('list', 'Logins', PURPLE), ('key', 'Backups', RED)]):
        cx = 390 + (n % 2) * 270; cy = 806 + (n // 2) * 132
        card.append(f'<rect x="{cx}" y="{cy}" width="244" height="104" rx="18" fill="{PALE}" stroke="{INK}" stroke-width="3"/>')
        card.append(f'<circle cx="{cx+46}" cy="{cy+52}" r="28" fill="{c}"/>' + icon(ic, cx + 46, cy + 52, 0.85, WHITE))
        card.append(T(cx + 88, cy + 63, lab, 'GMontXB', fit(lab, 'GMontXB', 32, 140), INK, 'start'))
    g.append(popg(''.join(card), 540, 920, k3))
    k4 = pop(lt, 0.85, 0.4)
    pulse = 1 + 0.035 * math.sin(t * 5) * (lt > 1.3)
    btn = (f'<rect x="270" y="1124" width="540" height="110" rx="55" fill="{YEL}" stroke="{INK}" stroke-width="5"/>' +
           T(540, 1196, 'Send me a DM', 'GMontBlack', 48, INK))
    g.append(popg(f'<g transform="translate(540,1179) scale({pulse:.3f}) translate(-540,-1179)">{btn}</g>', 540, 1179, k4))
    k5 = pop(lt, 1.1, 0.4)
    g.append(f'<g opacity="{k5:.3f}">' + T(540, 1320, 'thirdhandai.com', 'GMontBold', 42, WHITE) + '</g>')
    g.append(sparkle(100, 560, 22, t)); g.append(sparkle(985, 520, 26, t, 1.7)); g.append(sparkle(990, 1300, 20, t, 3.3)); g.append(sparkle(90, 1290, 18, t, 5))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    lt = t - s
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    # dip transition: the old scene fades out, then the new one fades in, so text never double-exposes
    half = FADE / 2
    a = 1.0 if i == 0 else clamp((lt - half) / half)
    if i > 0 and lt < FADE:
        p = i - 1
        ao = 1 - clamp(lt / half)
        parts.append(stage_bg(p))
        if ao > 0:
            parts.append(f'<g opacity="{ao:.3f}">{SCENE_FN[p](t - SCENES[p][0], t)}{caption(*CAPTIONS[p], 9, SCOL[p]) if CAPTIONS[p] else ""}</g>')
        parts.append(f'<g opacity="{clamp(lt / FADE):.3f}">{stage_bg(i)}</g>')
    else:
        parts.append(stage_bg(i))
    parts.append(f'<g opacity="{a:.3f}">{SCENE_FN[i](lt, t)}</g>')
    if CAPTIONS[i]: parts.append(f'<g opacity="{a:.3f}">{caption(*CAPTIONS[i], lt, SCOL[i])}</g>')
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
