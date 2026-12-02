#!/usr/bin/env python3
"""Third Hand AI reel: "The Recipe for a Service Area Page" (vintage recipe card).
An example mobile car detailer keeps getting "do you come to me?" messages. The recipe card adds four
ingredients (towns you serve, a simple map with a radius, typical arrival times, what each area gets),
then serves it: locals and out-of-towners both get a quick answer.
Top: kitchen shelf (swinging utensils, recipe tin, four spice jars that fill per ingredient, chalkboard).
Middle: caption box + an index card on a butcher-block counter. Bottom: stove with steam, a flipping
pancake, flickering burners, turning knobs and a glowing oven.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (see fonts.py)."""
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

INK = '#1A1D26'; WHITE = '#FFFFFF'; GREY = '#6B6660'; CREAM = '#FFF8E7'; PEN = '#22356E'
BLUE = '#2A73D9'; BLUED = '#1450A8'; GREEN = '#1A845C'; GREENL = '#2BBF7F'
YEL = '#FFC72C'; RED = '#E5484D'; AMBER = '#E8961E'; RULE = '#B7CFEA'
WOOD = '#E3B47A'; WOODD = '#C98F52'; WOODL = '#EDC796'; MINT = '#D5EDE3'; MINTG = '#B9DCCD'
STEEL = '#AEB6C4'; STEELD = '#7D8698'; CHALK = '#2F4A3E'

SCENES = [(0.0, 3.4), (3.4, 6.8), (6.8, 10.2), (10.2, 13.6), (13.6, 17.0), (17.0, 20.6), (20.6, 24.0)]
DUR = SCENES[-1][1]
FADE = 0.4
TOP_H, BAND_TOP = 300, 1460
CAPY, CAPH = 322, 160
CX0, CY0, CW, CH = 70, 510, 940, 812          # recipe card

SCOL = [RED, BLUE, GREEN, AMBER, '#7B5CD6', GREEN, BLUE]
CAPTIONS = [
    ('Customers shouldn’t have to ask *“do you come to me?”*', 'chat'),
    ('Start with *the towns you actually serve.*', 'list'),
    ('Add *a simple map* with your radius.', 'pin'),
    ('Stir in *typical arrival times.*', 'clock'),
    ('Spell out *what each area gets.*', 'tag'),
    ('Everyone gets *a quick answer, no DM needed.*', 'check'),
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

def popg(inner, cx, cy, k, over=True):
    if k <= 0: return ''
    s = back(k) if over else ease(k)
    return f'<g opacity="{clamp(k*2):.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

def pill(x, y, w, h, fill, text, font, size, tc, stroke=INK, sw=4):
    """rounded pill; asserts the text fits inside with padding"""
    sz = fit(text, font, size, w - 36)
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h/2:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
            + T(x + w / 2, y + h / 2 + sz * 0.35, text, font, sz, tc))

# ---------------- icons (about 48x48, centred) ----------------
def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    sw = f'fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"'
    if kind == 'chat':
        g += f'<path d="M-20,-16 H20 Q24,-16 24,-12 V8 Q24,12 20,12 H-2 L-12,21 V12 H-20 Q-24,12 -24,8 V-12 Q-24,-16 -20,-16 Z" {sw}/><path d="M-4,-6 Q0,-11 4,-6 Q4,-1 0,1 M0,6 v0.5" {sw}/>'
    elif kind == 'list':
        g += ''.join(f'<path d="M-20,{yy} l4,4 l7,-8" {sw}/><path d="M-1,{yy} H22" {sw}/>' for yy in (-14, 0, 14))
    elif kind == 'pin':
        g += f'<path d="M0,22 C-10,8 -18,0 -18,-8 A18,18 0 0 1 18,-8 C18,0 10,8 0,22 Z" {sw}/><circle cx="0" cy="-8" r="6" {sw}/>'
    elif kind == 'clock':
        g += f'<circle cx="0" cy="0" r="20" {sw}/><path d="M0,-11 V0 L8,6" {sw}/>'
    elif kind == 'tag':
        g += f'<path d="M-20,-20 H2 L22,0 L0,22 L-20,2 Z" {sw}/><circle cx="-9" cy="-9" r="3.5" fill="{c}"/>'
    elif kind == 'check':
        g += f'<path d="M-15,1 l10,10 l20,-21" {sw.replace("5", "7", 1)}/>'
    elif kind == 'search':
        g += f'<circle cx="-5" cy="-5" r="12" {sw}/><path d="M4,4 L16,16" {sw}/>'
    elif kind == 'van':
        g += f'<path d="M-22,8 V-10 Q-22,-14 -18,-14 H6 L16,-4 H20 Q24,-4 24,0 V8 Z" {sw}/><circle cx="-11" cy="10" r="5" fill="{c}"/><circle cx="13" cy="10" r="5" fill="{c}"/>'
    return g + '</g>'

def gingham(x, y, w, h, col, sid):
    """red-and-white gingham fill, clipped to a rounded rect"""
    g = [f'<clipPath id="gh{sid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14"/></clipPath>',
         f'<g clip-path="url(#gh{sid})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{WHITE}"/>']
    step = 22
    for k in range(0, int(w) + step, step * 2):
        g.append(f'<rect x="{x+k}" y="{y}" width="{step}" height="{h}" fill="{col}" opacity="0.45"/>')
    for k in range(0, int(h) + step, step * 2):
        g.append(f'<rect x="{x}" y="{y+k}" width="{w}" height="{step}" fill="{col}" opacity="0.45"/>')
    g.append('</g>')
    g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="none" stroke="{INK}" stroke-width="4"/>')
    return ''.join(g)

# ---------------- top band: kitchen shelf ----------------
def utensil(kind, px, py, ang):
    g = [f'<g transform="translate({px},{py}) rotate({ang:.2f})">',
         f'<circle cx="0" cy="8" r="7" fill="none" stroke="{STEELD}" stroke-width="4"/>']
    if kind == 'whisk':
        g.append(f'<rect x="-7" y="14" width="14" height="58" rx="6" fill="{WOODD}" stroke="{INK}" stroke-width="3"/>')
        for dx in (-22, -11, 0, 11, 22):
            g.append(f'<path d="M{dx*0.25:.1f},72 C{dx*1.2:.1f},100 {dx*1.4:.1f},140 0,158" fill="none" stroke="{STEELD}" stroke-width="3.5"/>')
    elif kind == 'ladle':
        g.append(f'<path d="M0,14 V118" stroke="{INK}" stroke-width="12" stroke-linecap="round"/><path d="M0,14 V118" stroke="{STEEL}" stroke-width="6" stroke-linecap="round"/>')
        g.append(f'<path d="M-28,118 H28 A28,30 0 0 1 -28,118 Z" fill="{STEEL}" stroke="{INK}" stroke-width="3.5"/>')
    else:  # wooden spoon
        g.append(f'<path d="M0,14 V108" stroke="{INK}" stroke-width="13" stroke-linecap="round"/><path d="M0,14 V108" stroke="{WOOD}" stroke-width="7" stroke-linecap="round"/>')
        g.append(f'<ellipse cx="0" cy="134" rx="20" ry="28" fill="{WOOD}" stroke="{INK}" stroke-width="3.5"/><ellipse cx="0" cy="136" rx="10" ry="16" fill="{WOODD}" opacity="0.5"/>')
    g.append('</g>')
    return ''.join(g)

def jar(x, y, k_fill, n, col, hop, done):
    """spice jar 76 wide x 112 tall, bottom at y. fills to k_fill."""
    yy = y - hop
    g = [f'<g>']
    g.append(f'<rect x="{x}" y="{yy-112}" width="76" height="112" rx="14" fill="#F4FBFF" stroke="{INK}" stroke-width="4"/>')
    if k_fill > 0:
        fh = 92 * k_fill
        g.append(f'<clipPath id="jc{n}"><rect x="{x+4}" y="{yy-108}" width="68" height="104" rx="11"/></clipPath>')
        g.append(f'<g clip-path="url(#jc{n})"><rect x="{x}" y="{yy-4-fh:.1f}" width="76" height="{fh+4:.1f}" fill="{col}"/>'
                 + ''.join(f'<circle cx="{x+12+17*j}" cy="{yy-4-fh+6+ (j%2)*8:.1f}" r="3" fill="{WHITE}" opacity="0.5"/>' for j in range(4)) + '</g>')
    g.append(f'<rect x="{x+6}" y="{yy-132}" width="64" height="24" rx="7" fill="{shade(col,0.8) if done else STEELD}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="{x+12}" y="{yy-82}" width="52" height="46" rx="8" fill="{CREAM}" stroke="{INK}" stroke-width="3"/>')
    g.append(T(x + 38, yy - 46, str(n), 'RFred', 36, INK))
    g.append('</g>')
    return ''.join(g)

def top_band(t, i, lt):
    g = [f'<rect x="0" y="0" width="{W}" height="{TOP_H}" fill="{MINT}"/>']
    # subway tiles
    for r in range(0, 7):
        yy = r * 44
        off = 0 if r % 2 == 0 else 45
        g.append(f'<path d="M0,{yy} H{W}" stroke="{MINTG}" stroke-width="3"/>')
        for c in range(-1, 13):
            xx = c * 90 + off
            g.append(f'<path d="M{xx},{yy} V{yy+44}" stroke="{MINTG}" stroke-width="3"/>')
    # hanging rail + utensils (pivots at y=40)
    g.append(f'<rect x="38" y="34" width="330" height="12" rx="6" fill="{STEEL}" stroke="{INK}" stroke-width="3.5"/>')
    g.append(f'<circle cx="38" cy="40" r="10" fill="{STEELD}" stroke="{INK}" stroke-width="3"/><circle cx="368" cy="40" r="10" fill="{STEELD}" stroke="{INK}" stroke-width="3"/>')
    for k, (kind, px) in enumerate((('whisk', 112), ('ladle', 206), ('spoon', 296))):
        ang = 6 * math.sin(t * 2.1 + k * 1.7)
        g.append(utensil(kind, px, 40, ang))
    # recipe tin (cards peek out the top; the current card lifts)
    tx, ty = 402, 92
    for k in range(5):
        lift = 16 * ease((lt - 0.1) / 0.4) if k == min(i, 4) else 0
        cx = tx + 22 + k * 46
        g.append(f'<rect x="{cx}" y="{ty-30-lift:.1f}" width="60" height="60" rx="6" fill="{[CREAM, "#FFE7A8", "#D8E8FB", "#DDF2E5", "#FCE0DD"][k]}" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<rect x="{tx}" y="{ty}" width="300" height="104" rx="12" fill="{RED}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<path d="M{tx+4},{ty+18} H{tx+296}" stroke="{shade(RED,0.75)}" stroke-width="5"/>')
    g.append(f'<rect x="{tx+60}" y="{ty+34}" width="180" height="56" rx="10" fill="{CREAM}" stroke="{INK}" stroke-width="3.5"/>')
    g.append(T(tx + 150, ty + 74, 'RECIPES', 'RFred', 34, INK))
    # spice jars: ingredient n fills during scene n+1
    cols = [BLUE, GREEN, AMBER, '#7B5CD6']
    for k in range(4):
        sc = k + 1
        if i > sc: kf = 1.0
        elif i == sc: kf = ease((lt - 0.4) / 1.4)
        else: kf = 0.0
        hop = abs(math.sin(lt * 6)) * 8 if (i == sc and lt < 2.0) else 0
        g.append(jar(732 + k * 82, 196, kf, k + 1, cols[k], hop, kf > 0.99))
    # shelf
    g.append(f'<rect x="20" y="196" width="{W-40}" height="22" rx="6" fill="{WOOD}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<path d="M24,210 H{W-24}" stroke="{WOODD}" stroke-width="3"/>')
    # chalkboard strip
    g.append(f'<rect x="40" y="230" width="{W-80}" height="58" rx="12" fill="{CHALK}" stroke="{INK}" stroke-width="4"/>')
    g.append(T(W / 2, 272, "Today’s recipe: a Service Area Page", 'RCaveat', fit("Today’s recipe: a Service Area Page", 'RCaveat', 44, W - 160), '#F4F1E6'))
    return ''.join(g)

# ---------------- stage background: butcher-block counter ----------------
random.seed(11)
FLOUR = [(random.uniform(90, 990), random.uniform(1346, 1446), random.uniform(1.5, 3.5)) for _ in range(40)]
FLOUR = [(x, y, r) for x, y, r in FLOUR if not (60 < x < 470) and not (790 < x < 1000)]
def stage_bg(i):
    if i == 6:
        return f'<rect x="0" y="{TOP_H}" width="{W}" height="{BAND_TOP-TOP_H}" fill="{GREEN}"/>'
    g = [f'<rect x="0" y="{TOP_H}" width="{W}" height="{BAND_TOP-TOP_H}" fill="{WOODL}"/>']
    for k in range(0, 9):
        x = k * 135
        g.append(f'<path d="M{x},{TOP_H} V{BAND_TOP}" stroke="{WOODD}" stroke-width="3" opacity="0.55"/>')
    for x, y, r in FLOUR:
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#FFFFFF" opacity="0.8"/>')
    return ''.join(g)

def counter_props(t):
    """rolling pin rolling back and forth, measuring cup with a wobbling scoop of flour"""
    g = []
    dx = 34 * math.sin(t * 1.6)
    ang = -dx / 22 * 57.3
    x0 = 120 + dx
    g.append(f'<ellipse cx="{x0+170:.1f}" cy="1438" rx="170" ry="9" fill="#000" opacity="0.12"/>')
    g.append(f'<rect x="{x0:.1f}" y="1396" width="56" height="26" rx="12" fill="{WOODD}" stroke="{INK}" stroke-width="3.5"/>')
    g.append(f'<rect x="{x0+284:.1f}" y="1396" width="56" height="26" rx="12" fill="{WOODD}" stroke="{INK}" stroke-width="3.5"/>')
    g.append(f'<rect x="{x0+52:.1f}" y="1384" width="236" height="50" rx="22" fill="{WOOD}" stroke="{INK}" stroke-width="4"/>')
    for k in range(4):
        ph = (ang / 57.3 * 22 + k * 59) % 236
        g.append(f'<path d="M{x0+52+ph:.1f},1390 v38" stroke="{WOODD}" stroke-width="3" opacity="0.6"/>')
    # measuring cup
    mx = 860
    g.append(f'<ellipse cx="{mx}" cy="1440" rx="70" ry="8" fill="#000" opacity="0.12"/>')
    g.append(f'<path d="M{mx-56},1372 L{mx-46},1436 H{mx+46} L{mx+56},1372 Z" fill="{STEEL}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    g.append(f'<path d="M{mx+56},1384 H{mx+104} Q{mx+114},1384 {mx+114},1394 V1400 Q{mx+114},1410 {mx+104},1410 H{mx+54}" fill="{STEEL}" stroke="{INK}" stroke-width="4"/>')
    bob = 4 * math.sin(t * 3)
    g.append(f'<path d="M{mx-50},1374 Q{mx-26},{1346+bob:.1f} {mx},{1340+bob:.1f} Q{mx+26},{1346+bob:.1f} {mx+50},1374 Z" fill="#FFFFFF" stroke="{INK}" stroke-width="3"/>')
    return ''.join(g)

# ---------------- bottom band: stove ----------------
def flame(cx, cy, t, ph):
    g = []
    for k in range(5):
        x = cx - 64 + k * 32
        h = 14 + 4 * math.sin(t * 13 + k * 2.1 + ph)
        g.append(f'<path d="M{x-8},{cy} Q{x-7},{cy-h*0.6:.1f} {x},{cy-h:.1f} Q{x+7},{cy-h*0.6:.1f} {x+8},{cy} Z" fill="#3D8BFF" stroke="#1B4FB0" stroke-width="2"/>')
    return ''.join(g)

def bottom_band(t):
    B = BAND_TOP
    g = [f'<rect x="0" y="{B}" width="{W}" height="{H-B}" fill="#F3E9D6"/>',
         f'<rect x="0" y="{B}" width="{W}" height="16" fill="{WOODD}"/>',
         f'<path d="M0,{B+16} H{W}" stroke="{INK}" stroke-width="4"/>']
    st = ['<g transform="translate(0,28)">']
    g0 = g; g = st
    # stove top surface
    g.append(f'<rect x="30" y="1650" width="{W-60}" height="26" rx="8" fill="#3A3F4B" stroke="{INK}" stroke-width="4"/>')
    # left: pot with steam and bouncing lid
    px = 210
    g.append(flame(px, 1650, t, 0))
    g.append(f'<path d="M{px-110},1556 H{px+110} V1610 Q{px+110},1628 {px+92},1628 H{px-92} Q{px-110},1628 {px-110},1610 Z" fill="{RED}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="{px-136}" y="1572" width="28" height="16" rx="7" fill="{shade(RED,0.7)}" stroke="{INK}" stroke-width="3"/><rect x="{px+108}" y="1572" width="28" height="16" rx="7" fill="{shade(RED,0.7)}" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<path d="M{px-110},1600 H{px+110}" stroke="{shade(RED,0.8)}" stroke-width="5"/>')
    lid = 6 * max(0, math.sin(t * 9)) if (t % 2.0) < 0.9 else 0
    g.append(f'<g transform="translate(0,{-lid:.1f})"><path d="M{px-116},1556 Q{px},1520 {px+116},1556 Z" fill="{shade(RED,0.85)}" stroke="{INK}" stroke-width="4"/>'
             f'<rect x="{px-18}" y="1524" width="36" height="14" rx="6" fill="{INK}"/></g>')
    # steam wisps (stay inside the band; fade before the counter edge)
    for k in range(3):
        ph = (t * 0.6 + k / 3) % 1.0
        sy = 1506 - ph * 14
        sx = px - 60 + k * 60 + 8 * math.sin(t * 2 + k)
        op = 0.85 * math.sin(math.pi * ph)
        assert sy - 26 + 28 > BAND_TOP + 24
        g.append(f'<path d="M{sx:.1f},{sy:.1f} q-12,-6 0,-13 q12,-7 0,-13" stroke="#FFFFFF" stroke-width="8" fill="none" stroke-linecap="round" opacity="{op:.2f}"/>')
    # middle: frying pan with a flipping map-pin pancake
    fx = 540
    g.append(flame(fx, 1650, t, 1.3))
    g.append(f'<path d="M{fx-100},1606 H{fx+100} Q{fx+96},1632 {fx+70},1632 H{fx-70} Q{fx-96},1632 {fx-100},1606 Z" fill="#2C2F38" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="{fx+96}" y="1604" width="126" height="18" rx="9" fill="{INK}"/>')
    cyc = (t % 1.6) / 1.6
    if cyc < 0.55:
        k = cyc / 0.55; hgt = 76 * 4 * k * (1 - k); rot = 360 * k
    else:
        hgt = 0; rot = 0
    scy = abs(math.cos(math.radians(rot))) * 0.8 + 0.2
    g.append(f'<g transform="translate({fx},{1588-hgt:.1f}) scale(1,{scy:.3f})"><ellipse cx="0" cy="0" rx="62" ry="16" fill="#F2C46D" stroke="{INK}" stroke-width="4"/>'
             f'<ellipse cx="0" cy="-2" rx="40" ry="8" fill="#E2A84A"/></g>')
    # right: kitchen timer with a turning dial
    kx, ky = 880, 1580
    g.append(f'<ellipse cx="{kx}" cy="1648" rx="70" ry="6" fill="#000" opacity="0.2"/>')
    g.append(f'<circle cx="{kx}" cy="{ky}" r="64" fill="{YEL}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="{kx-14}" y="{ky-80}" width="28" height="18" rx="5" fill="{INK}"/>')
    g.append(f'<circle cx="{kx}" cy="{ky}" r="46" fill="{CREAM}" stroke="{INK}" stroke-width="3"/>')
    for a in range(0, 360, 30):
        r1 = 36 if a % 90 else 30
        g.append(f'<path d="M{kx+r1*math.sin(math.radians(a)):.1f},{ky-r1*math.cos(math.radians(a)):.1f} L{kx+42*math.sin(math.radians(a)):.1f},{ky-42*math.cos(math.radians(a)):.1f}" stroke="{INK}" stroke-width="3"/>')
    ha = -t / DUR * 360
    g.append(f'<path d="M{kx},{ky} L{kx+30*math.sin(math.radians(ha)):.1f},{ky-30*math.cos(math.radians(ha)):.1f}" stroke="{RED}" stroke-width="6" stroke-linecap="round"/><circle cx="{kx}" cy="{ky}" r="6" fill="{INK}"/>')
    g.append('</g>')
    g = g0 + st
    # oven front
    g.append(f'<rect x="30" y="1714" width="{W-60}" height="192" rx="18" fill="#FBF6EC" stroke="{INK}" stroke-width="4"/>')
    for k in range(5):
        nx = 130 + k * 205
        a = 40 * math.sin(t * 0.9 + k * 1.3)
        g.append(f'<g transform="translate({nx},1746) rotate({a:.1f})"><circle cx="0" cy="0" r="20" fill="{STEEL}" stroke="{INK}" stroke-width="3.5"/><path d="M0,-16 V-4" stroke="{INK}" stroke-width="5" stroke-linecap="round"/></g>')
    g.append(f'<rect x="200" y="1776" width="680" height="16" rx="8" fill="{STEEL}" stroke="{INK}" stroke-width="3.5"/>')
    glow = 0.55 + 0.25 * math.sin(t * 2.4)
    g.append(f'<rect x="150" y="1806" width="780" height="84" rx="14" fill="#3A2A22" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="160" y="1816" width="760" height="64" rx="10" fill="#FF9A3D" opacity="{glow:.2f}"/>')
    # cookies baking on a tray (they puff up)
    g.append(f'<rect x="200" y="1864" width="680" height="10" rx="4" fill="{STEELD}"/>')
    for k in range(6):
        cx = 260 + k * 112
        puff = 1 + 0.12 * (0.5 + 0.5 * math.sin(t * 1.8 + k))
        g.append(f'<ellipse cx="{cx}" cy="{1864-13*puff:.1f}" rx="36" ry="{13*puff:.1f}" fill="#E9B46A" stroke="{INK}" stroke-width="3"/>')
    return ''.join(g)

# ---------------- caption ----------------
def caption(text, kind, lt, col, sid='a'):
    if not text: return ''
    k = pop(lt, 0.05, 0.4)
    x0, y0, w, h = 40, CAPY, 1000, CAPH
    parts = []; hl = False
    for p in text.split('*'):
        if p: parts.append((p, hl))
        hl = not hl
    size = 46; maxw = w - 210
    words = [(wd, hlb) for seg, hlb in parts for wd in seg.split(' ') if wd]
    def wrap(sz):
        lines = [[]]; cur = 0
        for wd, hlb in words:
            ww = tw(wd + ' ', 'RMontXB', sz)
            if cur + ww - tw(' ', 'RMontXB', sz) > maxw and lines[-1]:
                lines.append([]); cur = 0
            lines[-1].append((wd, hlb)); cur += ww
        return lines
    lines = wrap(size)
    while len(lines) > 2: size -= 2; lines = wrap(size)
    for ln in lines:
        assert tw(' '.join(w for w, _ in ln), 'RMontXB', size) <= maxw
    inner = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="22" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
             gingham(x0 + 18, y0 + 18, 140, h - 36, col, sid),
             f'<circle cx="{x0+88}" cy="{y0+h/2}" r="44" fill="{col}" stroke="{INK}" stroke-width="4"/>',
             icon(kind, x0 + 88, y0 + h / 2, 1.25, WHITE)]
    lh = size * 1.22
    ty = y0 + h / 2 - (len(lines) - 1) * lh / 2 + size * 0.36
    for li, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BLUED if hlb else INK}">{esc(wd)} </tspan>' for wd, hlb in ln)
        inner.append(f'<text x="{x0+188}" y="{ty+li*lh:.1f}" font-family="RMontXB" font-size="{size}" text-anchor="start" xml:space="preserve">{spans}</text>')
    dy = (1 - ease(k)) * -30
    return f'<g opacity="{clamp(k*1.5):.3f}" transform="translate(0,{dy:.1f})">{"".join(inner)}</g>'

# ---------------- recipe card ----------------
def card(t, heading, body, sub=None):
    """vintage index card: red header rule, blue ruled lines, handwritten heading. body drawn in card coords."""
    rot = -1.0 + 0.35 * math.sin(t * 0.9)
    cx, cy = CX0 + CW / 2, CY0 + CH / 2
    g = [f'<g transform="rotate({rot:.2f},{cx},{cy})">',
         f'<rect x="{CX0+8}" y="{CY0+12}" width="{CW}" height="{CH}" rx="16" fill="#000" opacity="0.14"/>',
         f'<rect x="{CX0}" y="{CY0}" width="{CW}" height="{CH}" rx="16" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>']
    for yy in range(CY0 + 196, CY0 + CH - 30, 62):
        g.append(f'<path d="M{CX0+4},{yy} H{CX0+CW-4}" stroke="{RULE}" stroke-width="2.5"/>')
    g.append(f'<path d="M{CX0+4},{CY0+124} H{CX0+CW-4} M{CX0+4},{CY0+132} H{CX0+CW-4}" stroke="{RED}" stroke-width="2.5"/>')
    g.append(T(CX0 + 50, CY0 + 92, heading, 'RCaveat', fit(heading, 'RCaveat', 74, CW - 100), PEN, 'start'))
    if sub:
        g.append(T(CX0 + 50, CY0 + 180, sub, 'RKalam', fit(sub, 'RKalam', 36, CW - 100), GREY, 'start'))
    g.append(body)
    g.append('</g>')
    return ''.join(g)

MARCO = dict(skin='#C98E62', hair='#2A1C14', hairstyle='short', outfit='polo', polo='#1F7A8C',
             trousers='#2F3A4E', shoes='#FFFFFF', sole='#1F7A8C')

def van(x, y, s, t, moving):
    """side view detailing van, wheels at ground y"""
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s})">',
         f'<ellipse cx="190" cy="4" rx="190" ry="10" fill="#000" opacity="0.15"/>',
         f'<path d="M0,-40 V-170 Q0,-186 16,-186 H250 Q266,-186 276,-172 L330,-108 Q336,-100 350,-98 L370,-94 Q384,-92 384,-76 V-40 Q384,-26 370,-26 H14 Q0,-26 0,-40 Z" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>',
         f'<path d="M260,-170 L310,-110 H260 Z" fill="#9FD3F5" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>',
         f'<path d="M4,-88 H380" stroke="{BLUE}" stroke-width="16"/>',
         f'<rect x="368" y="-74" width="16" height="16" rx="4" fill="{YEL}" stroke="{INK}" stroke-width="3"/>',
         T(128, -122, 'SHINE ROUTE', 'RFred', 34, BLUED)]
    spin = -t * 400 if moving else -t * 0
    for wx in (80, 300):
        g.append(f'<circle cx="{wx}" cy="-26" r="30" fill="{INK}"/><g transform="translate({wx},-26) rotate({spin % 360:.1f})"><circle cx="0" cy="0" r="14" fill="{STEEL}"/><path d="M-14,0 H14 M0,-14 V14" stroke="{STEELD}" stroke-width="4"/></g>')
    g.append('</g>')
    return ''.join(g)

def dm_bubble(x, y, text, k):
    sz = 34
    w = tw(text, 'RMontBold', sz) + 96
    inner = (f'<rect x="{x}" y="{y}" width="{w:.1f}" height="66" rx="20" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>'
             f'<circle cx="{x+33}" cy="{y+33}" r="19" fill="{RED}"/>' + icon('chat', x + 33, y + 33, 0.55, WHITE)
             + T(x + 64, y + 45, text, 'RMontBold', sz, INK, 'start'))
    return popg(inner, x + 30, y + 33, k), w

def scene1(lt, t):
    px, py, pw, ph = CX0 + 44, CY0 + 214, CW - 88, CH - 254
    g = [f'<clipPath id="pan1"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="18"/></clipPath>',
         f'<g clip-path="url(#pan1)"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="#DDF0FB"/>',
         f'<rect x="{px}" y="{py+ph-86}" width="{pw}" height="86" fill="#8E96A6"/>']
    roll = ease(lt / 1.0)
    dash_off = (lt * 260 * (1 - roll) + 0) % 80 if lt < 1.0 else 0
    dash_off = (min(lt, 1.0) * 220) % 80
    for k in range(-1, 13):
        xx = px + k * 80 - dash_off
        g.append(f'<rect x="{xx+12:.1f}" y="{py+ph-46}" width="44" height="8" rx="4" fill="#F4F1E6"/>')
    g.append('</g>')
    g.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="18" fill="none" stroke="{INK}" stroke-width="4"/>')
    # van drives in from the left of the panel (fully inside, fades in)
    vx = px + 30 - 24 * (1 - roll)
    g.append(f'<g opacity="{clamp(lt/0.4):.2f}">{van(vx, py + ph - 52, 1.0, t, lt < 1.0)}</g>')
    # Marco with his phone, buzzing with the same question
    mx = px + pw - 140
    mood = 'smile' if lt < 1.0 else 'worried'
    g.append(figure(mx, py + ph - 50, 0.72, MARCO, 'hold_phone', t, mood, phone_glow=True, sway_amt=0.5))
    bx = px + 26
    for k, (txt, at) in enumerate((('Do you come to Alachua?', 0.9), ('Is Newberry too far?', 1.45), ('Do you go to Ocala?', 2.0))):
        b, w = dm_bubble(bx, py + 26 + k * 84, txt, pop(lt, at, 0.3))
        assert bx + w < mx - 70, (txt, bx + w, mx)
        g.append(b)
    return card(t, 'Recipe: Service Area Page', ''.join(g), 'Example: Shine Route Mobile Detailing')

TOWNS = ['Gainesville', 'Alachua', 'Newberry', 'High Springs', 'Micanopy', 'Archer']
def tick_box(x, y, k, col=GREEN):
    g = f'<rect x="{x}" y="{y}" width="50" height="50" rx="10" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>'
    if k > 0:
        L1 = 18; L2 = 34
        p1 = clamp(k / 0.4); p2 = clamp((k - 0.4) / 0.6)
        d = f'M{x+11},{y+26} l{L1*0.62*p1:.1f},{L1*0.78*p1:.1f}'
        if p2 > 0: d += f' l{L2*0.6*p2:.1f},{-L2*0.8*p2:.1f}'
        g += f'<path d="{d}" fill="none" stroke="{col}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    return g

def scene2(lt, t):
    g = []
    for k, town in enumerate(TOWNS):
        col, row = k % 2, k // 2
        x = CX0 + 60 + col * 440; y = CY0 + 248 + row * 124
        kk = pop(lt, 0.35 + k * 0.28, 0.3)
        g.append(f'<g opacity="{clamp(kk*2):.2f}">' + tick_box(x, y, ease((lt - 0.55 - k * 0.28) / 0.35))
                 + T(x + 72, y + 40, town, 'RKalam', fit(town, 'RKalam', 46, 340), PEN, 'start') + '</g>')
    # tip note
    nk = pop(lt, 2.1, 0.35)
    nx, ny, nw, nh = CX0 + 50, CY0 + 630, CW - 100, 130
    tip = (f'<rect x="{nx}" y="{ny}" width="{nw}" height="{nh}" rx="16" fill="#FFF0B3" stroke="{INK}" stroke-width="4"/>'
           + icon('pin', nx + 58, ny + nh / 2, 1.1, AMBER)
           + T(nx + 112, ny + 56, 'Tip: add the neighborhoods people', 'RKalam', fit('Tip: add the neighborhoods people', 'RKalam', 36, nw - 140), INK, 'start')
           + T(nx + 112, ny + 100, 'search, like Haile Plantation.', 'RKalam', fit('Tip: add the neighborhoods people', 'RKalam', 36, nw - 140), INK, 'start'))
    g.append(popg(tip, nx + nw / 2, ny + nh / 2, nk))
    return card(t, 'Ingredient 1: Your towns', ''.join(g), 'List every town you’ll actually drive to.')

# map: offsets from the home pin, in px
MAPC = (CX0 + 380, CY0 + 466); MAPR = 270
MAP_TOWNS = [('Alachua', -60, -180, 'r'), ('High Springs', -170, -110, 'r'), ('Newberry', -230, -30, 'r'),
             ('Archer', -120, 150, 'r'), ('Micanopy', 30, 112, 'r')]
def scene3(lt, t):
    px, py, pw, ph = CX0 + 44, CY0 + 152, CW - 88, CH - 192
    cx, cy = MAPC
    g = [f'<clipPath id="map3"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="18"/></clipPath>',
         f'<g clip-path="url(#map3)"><rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="#E4F2DC"/>',
         f'<path d="M{px+pw-150},{py+40} q60,-10 100,30 q20,50 -30,70 q-60,10 -80,-40 q-10,-40 10,-60 Z" fill="#A9D8F2" stroke="#7FB9DE" stroke-width="3"/>',
         f'<path d="M{px},{cy+20} C{cx-150},{cy-30} {cx+120},{cy+50} {px+pw},{cy-10}" stroke="#F6EBD2" stroke-width="16" fill="none"/>',
         f'<path d="M{cx-30},{py} C{cx-10},{cy-100} {cx+40},{cy+120} {cx+10},{py+ph}" stroke="#F6EBD2" stroke-width="16" fill="none"/>',
         '</g>', f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="18" fill="none" stroke="{INK}" stroke-width="4"/>']
    # radius grows
    rk = ease((lt - 0.7) / 0.9)
    if rk > 0:
        g.append(f'<circle cx="{cx}" cy="{cy}" r="{MAPR*rk:.1f}" fill="{GREEN}" fill-opacity="0.12" stroke="{GREEN}" stroke-width="5" stroke-dasharray="18 12"/>')
    # towns
    for k, (name, dx, dy, side) in enumerate(MAP_TOWNS):
        kk = pop(lt, 1.0 + k * 0.18, 0.3)
        tx, ty = cx + dx, cy + dy
        sz = 34; w = tw(name, 'RKalam', sz) + 30
        if side == 'r': lx, ly = tx + 20, ty - 24
        else: lx, ly = tx - w / 2, ty + 18
        for (qx, qy) in ((lx, ly), (lx + w, ly), (lx, ly + 48), (lx + w, ly + 48)):
            assert math.hypot(qx - cx, qy - cy) < MAPR - 8, (name, qx - cx, qy - cy)
        rpx, rpy, rpw, rph = cx + 40, cy - 70, 176, 48
        assert lx > rpx + rpw + 12 or lx + w < rpx - 12 or ly > rpy + rph + 12 or ly + 48 < rpy - 12, ('label hits radius pill', name)
        assert ly > cy + 10 or ly + 48 < cy - 10 or lx > cx + MAPR or lx + w < cx, ('label on radius line', name)
        inner = (f'<circle cx="{tx}" cy="{ty}" r="11" fill="{GREEN}" stroke="{INK}" stroke-width="3"/>'
                 f'<rect x="{lx:.1f}" y="{ly}" width="{w:.1f}" height="48" rx="12" fill="{WHITE}" stroke="{INK}" stroke-width="3"/>'
                 + T(lx + w / 2, ly + 35, name, 'RKalam', sz, INK))
        g.append(popg(inner, tx, ty, kk, over=False))   # no overshoot: labels sit near the dashed border
    # outside town
    ok = pop(lt, 2.1, 0.3)
    ox, oy = cx + 360, cy + 120
    assert math.hypot(ox - cx, oy - cy) > MAPR + 60
    olx, oly, olw = cx + 258, cy + 140, 230
    oinner = (f'<circle cx="{ox}" cy="{oy}" r="11" fill="{RED}" stroke="{INK}" stroke-width="3"/>'
              + pill(olx, oly, olw, 56, '#FCE0DD', 'Ocala: outside', 'RKalam', 34, INK, INK, 3))
    assert olx + olw < px + pw - 10 and oly + 56 < py + ph - 10
    for qx, qy in ((olx, oly), (olx, oly + 56)):
        assert math.hypot(qx - cx, qy - cy) > MAPR + 8
    g.append(popg(oinner, ox, oy, ok))
    # radius label (right of the pin, inside the circle)
    lk = pop(lt, 1.6, 0.3)
    if lk > 0:
        g.append(f'<g opacity="{lk:.2f}"><path d="M{cx},{cy} H{cx+MAPR-6}" stroke="{GREEN}" stroke-width="4"/></g>')
        rpx, rpy, rpw, rph = cx + 40, cy - 70, 176, 48
        for qx, qy in ((rpx, rpy), (rpx + rpw, rpy), (rpx + rpw, rpy + rph)):
            assert math.hypot(qx - cx, qy - cy) < MAPR - 16, ('radius pill near border', qx - cx, qy - cy)
        assert rpy + rph < cy - 14   # clear of the radius line
        g.append(popg(pill(rpx, rpy, rpw, rph, GREEN, '25 miles', 'RKalam', 34, WHITE, INK, 3), rpx + rpw / 2, rpy + rph / 2, lk))
    # home pin drops in
    dk = ease(lt / 0.6)
    bounce = 6 * abs(math.sin(lt * 4)) if lt > 0.6 else 0
    pyy = cy - 140 * (1 - dk) - bounce
    g.append(f'<g opacity="{clamp(lt/0.3):.2f}"><path d="M{cx},{pyy:.1f} C{cx-12},{pyy-18:.1f} {cx-26},{pyy-30:.1f} {cx-26},{pyy-46:.1f} A26,26 0 0 1 {cx+26},{pyy-46:.1f} C{cx+26},{pyy-30:.1f} {cx+12},{pyy-18:.1f} {cx},{pyy:.1f} Z" fill="{RED}" stroke="{INK}" stroke-width="4"/>'
             f'<circle cx="{cx}" cy="{pyy-46:.1f}" r="9" fill="{WHITE}"/></g>')
    g.append(popg(pill(cx - 112, cy + 14, 224, 50, WHITE, 'Gainesville', 'RKalam', 34, INK, INK, 3), cx, cy + 40, pop(lt, 0.5, 0.3)))
    return card(t, 'Ingredient 2: A simple map', ''.join(g))

ARRIVE = [('Gainesville', 'Next day', GREEN), ('Alachua, Archer, Micanopy', '1 to 2 days', BLUE),
          ('Newberry, High Springs', 'Tue and Thu', AMBER)]
def scene4(lt, t):
    g = []
    for k, (towns, when, col) in enumerate(ARRIVE):
        y = CY0 + 196 + k * 186
        kk = pop(lt, 0.3 + k * 0.45, 0.3)
        if kk <= 0: continue
        inner = [T(CX0 + 60, y + 52, towns, 'RKalam', fit(towns, 'RKalam', 44, CW - 120), PEN, 'start')]
        ry = y + 116
        rx0, rx1 = CX0 + 60, CX0 + CW - 330
        inner.append(f'<path d="M{rx0},{ry} H{rx1}" stroke="#9AA2B2" stroke-width="6" stroke-dasharray="14 12" stroke-linecap="round"/>')
        prog = ease((lt - 0.4 - k * 0.45) / 1.1)
        vx = rx0 + 26 + (rx1 - rx0 - 52) * prog
        inner.append(f'<circle cx="{vx:.1f}" cy="{ry}" r="28" fill="{col}" stroke="{INK}" stroke-width="3.5"/>' + icon('van', vx, ry, 0.82, WHITE))
        inner.append(pill(CX0 + CW - 300, ry - 34, 250, 68, col, when, 'RMontXB', 34, WHITE, INK, 4))
        g.append(f'<g opacity="{clamp(kk*2):.2f}">{"".join(inner)}</g>')
    nk = pop(lt, 2.2, 0.3)
    g.append(f'<g opacity="{nk:.2f}">' + T(CX0 + CW / 2, CY0 + CH - 52, 'Say “typical” so nobody feels let down.', 'RKalam',
                                          fit('Say “typical” so nobody feels let down.', 'RKalam', 38, CW - 120), GREY) + '</g>')
    return card(t, 'Ingredient 3: Arrival times', ''.join(g))

ZONES = [('In Gainesville', 'Every package, inside and out', GREEN),
         ('Up to 25 miles out', 'Full details only', BLUE),
         ('Farther than that', 'Not yet. Join the waitlist.', AMBER)]
def scene5(lt, t):
    g = []
    for k, (title, line, col) in enumerate(ZONES):
        x, y, w, h = CX0 + 50, CY0 + 168 + k * 196, CW - 100, 168
        kk = pop(lt, 0.3 + k * 0.45, 0.35)
        rings = ''.join(f'<circle cx="{x+80}" cy="{y+h/2}" r="{r}" fill="none" stroke="{col if r <= 18 + 16*(2-k) + 2 else "#CFC9BE"}" stroke-width="5"/>' for r in (18, 34, 50))
        dot = f'<circle cx="{x+80}" cy="{y+h/2}" r="7" fill="{RED}"/>'
        inner = (f'<clipPath id="zt{k}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20"/></clipPath>'
                 f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" fill="{WHITE}"/>'
                 f'<g clip-path="url(#zt{k})"><rect x="{x}" y="{y}" width="160" height="{h}" fill="{col}" opacity="0.14"/></g>'
                 f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" fill="none" stroke="{INK}" stroke-width="4"/>'
                 + rings + dot
                 + T(x + 190, y + 68, title, 'RMontXB', fit(title, 'RMontXB', 40, w - 220), col if col != AMBER else '#B76A00', 'start')
                 + T(x + 190, y + 124, line, 'RKalam', fit(line, 'RKalam', 40, w - 220), INK, 'start'))
        g.append(popg(inner, x + w / 2, y + h / 2, kk))
    return card(t, 'Ingredient 4: What each area gets', ''.join(g))

def phone(x, y, w, h, query, lt, at, good):
    """phone mock: types a search, then shows the service area answer"""
    g = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="40" fill="{INK}"/>',
         f'<rect x="{x+16}" y="{y+16}" width="{w-32}" height="{h-32}" rx="28" fill="{WHITE}"/>',
         f'<rect x="{x+w/2-40}" y="{y+28}" width="80" height="14" rx="7" fill="{INK}"/>']
    sx, sw_ = x + 28, w - 56
    n = int(len(query) * clamp((lt - at) / 0.9))
    typed = query[:n]
    g.append(f'<rect x="{sx}" y="{y+66}" width="{sw_}" height="64" rx="32" fill="#EEF1F6" stroke="#C9CEDA" stroke-width="3"/>')
    g.append(icon('search', sx + 32, y + 98, 0.72, GREY))
    qsz = fit(query, 'RMontSemi', 32, sw_ - 76)
    g.append(T(sx + 58, y + 109, typed, 'RMontSemi', qsz, INK, 'start'))
    if (lt * 2) % 1 < 0.5 and n < len(query) and lt > at:
        cx_ = sx + 58 + tw(typed, 'RMontSemi', qsz) + 3
        g.append(f'<path d="M{cx_:.1f},{y+80} V{y+118}" stroke="{BLUE}" stroke-width="3"/>')
    rk = pop(lt, at + 1.1, 0.35)
    col = GREEN if good else AMBER
    ry = y + 154
    res = [f'<rect x="{sx}" y="{ry}" width="{sw_}" height="{h-ry+y-40}" rx="20" fill="{"#E3F4EC" if good else "#FFF1DC"}" stroke="{col}" stroke-width="4"/>',
           T(sx + 24, ry + 50, 'Shine Route', 'RMontXB', 32, INK, 'start'),
           T(sx + 24, ry + 90, 'Service Area page', 'RMontSemi', fit('Service Area page', 'RMontSemi', 30, sw_ - 48), GREY, 'start')]
    ly = ry + 150
    lines = (['Yes! We come to', 'Alachua. Usually', 'within 1 to 2 days.'] if good else ['Ocala isn’t in', 'our area yet.', 'Here’s our waitlist.'])
    lsz = min(fit(ln, 'RMontBold', 32, sw_ - 48) for ln in lines)
    for k, ln in enumerate(lines):
        res.append(T(sx + 24, ly + k * 46, ln, 'RMontBold', lsz, INK, 'start'))
    btn = 'Book a detail' if good else 'Join waitlist'
    res.append(pill(sx + 20, y + h - 136, sw_ - 40, 66, col, btn, 'RMontXB', 32, WHITE, INK, 3))
    g.append(popg(''.join(res), sx + sw_ / 2, ry + 200, rk))
    return ''.join(g)

def scene6(lt, t):
    g = []
    pw, ph = 404, 610
    for k, (q, good, lab) in enumerate((('detailing alachua', True, 'Local'), ('detailing ocala', False, 'Out of town'))):
        x = CX0 + 46 + k * (pw + 40)
        y = CY0 + 160
        g.append(phone(x, y, pw, ph, q, lt, 0.3 + k * 0.5, good))
    return card(t, 'Serve: one quick answer', ''.join(g))

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    lk = pop(lt, 0.0, 0.5)
    lw = 520; lh = lw * 0.42
    g.append(f'<g opacity="{lk:.2f}"><image x="{W/2-lw/2}" y="{TOP_H+44}" width="{lw}" height="{lh:.0f}" xlink:href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.3, 0.4)
    g.append(f'<g opacity="{hk:.2f}">' + T(W / 2, TOP_H + 330, 'Want this recipe cooked', 'RMontXB', 60, WHITE)
             + T(W / 2, TOP_H + 404, 'into your website?', 'RMontXB', 60, YEL) + '</g>')
    # mini finished card
    x, y, w, h = 150, TOP_H + 456, 780, 404
    items = ['Towns you serve', 'A simple map', 'Arrival times', 'What each area gets']
    ck = pop(lt, 0.6, 0.4)
    inner = [f'<rect x="{x+8}" y="{y+10}" width="{w}" height="{h}" rx="16" fill="#000" opacity="0.18"/>',
             f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>',
             f'<path d="M{x+4},{y+92} H{x+w-4} M{x+4},{y+100} H{x+w-4}" stroke="{RED}" stroke-width="2.5"/>',
             T(x + 40, y + 70, 'Service Area Page', 'RCaveat', 64, PEN, 'start')]
    for k, it in enumerate(items):
        yy = y + 130 + k * 66
        inner.append(tick_box(x + 44, yy, ease((lt - 0.9 - k * 0.2) / 0.3)))
        inner.append(T(x + 116, yy + 40, it, 'RKalam', 42, INK, 'start'))
    g.append(popg(''.join(inner), x + w / 2, y + h / 2, ck))
    bk = pop(lt, 1.4, 0.4)
    bw, bh = 520, 112; bx, by = W / 2 - bw / 2, TOP_H + 912
    pulse = 1 + 0.03 * math.sin(lt * 6) if lt > 1.8 else 1
    btn = (f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="{bh/2}" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
           + T(W / 2, by + 74, 'Send me a DM', 'RMontXB', 54, INK))
    g.append(f'<g transform="translate({W/2},{by+bh/2}) scale({pulse:.3f}) translate({-W/2},{-(by+bh/2)})">{popg(btn, W/2, by+bh/2, bk)}</g>')
    g.append(f'<g opacity="{pop(lt, 1.8, 0.4):.2f}">' + T(W / 2, TOP_H + 1102, 'thirdhandai.com', 'RMontBold', 42, WHITE) + '</g>')
    # sparkles
    for k, (sx, sy) in enumerate(((110, TOP_H + 120), (980, TOP_H + 200), (90, TOP_H + 980), (990, TOP_H + 1060))):
        r = 10 + 4 * math.sin(lt * 4 + k)
        g.append(f'<path d="M{sx},{sy-r:.1f} L{sx+r*0.3:.1f},{sy-r*0.3:.1f} L{sx+r:.1f},{sy} L{sx+r*0.3:.1f},{sy+r*0.3:.1f} L{sx},{sy+r:.1f} L{sx-r*0.3:.1f},{sy+r*0.3:.1f} L{sx-r:.1f},{sy} L{sx-r*0.3:.1f},{sy-r*0.3:.1f} Z" fill="{YEL}" opacity="0.9"/>')
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def stage_extras(i, t):
    return '' if i == 6 else counter_props(t)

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
        parts.append(stage_bg(p) + stage_extras(p, t))
        if ao > 0:
            parts.append(f'<g opacity="{ao:.3f}">{SCENE_FN[p](t - SCENES[p][0], t)}{caption(*CAPTIONS[p], 9, SCOL[p], "p") if CAPTIONS[p] else ""}</g>')
        parts.append(f'<g opacity="{clamp(lt / FADE):.3f}">{stage_bg(i)}{stage_extras(i, t)}</g>')
    else:
        parts.append(stage_bg(i) + stage_extras(i, t))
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
