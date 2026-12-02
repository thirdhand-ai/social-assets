#!/usr/bin/env python3
"""Third Hand AI reel: "The Museum of Questions You've Answered 1,000 Times" (museum exhibit tour).
Topic: the same customer questions answered by hand; fix = FAQ on the site + auto-replies for common emails/DMs.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts: made by fonts.py."""
import math, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#1C1512'; GOLD = '#C9962E'; GOLDL = '#F2CF6B'; GOLDD = '#8A6418'; CREAM = '#FBF4E4'
MARBLE = '#EDE8E1'; BURG = '#6B1F2E'; WHITE = '#FFFFFF'; VELVET = '#A3182F'; VELVETD = '#6E0F1F'
BLUE = '#2A73D9'; GREEN = '#1A845C'; AMBER = '#E59A1C'; GREY = '#5F5C58'; BRASS = '#D4A847'

SCENES = [(0.0, 3.2), (3.2, 6.8), (6.8, 10.2), (10.2, 13.6), (13.6, 17.6), (17.6, 21.4), (21.4, 24.8)]
DUR = SCENES[-1][1]
FADE = 0.4
TOP, FLOOR = 300, 1620          # top band 0..300, bottom band 1620..1920
FLOORLINE = 1322                # wall meets the gallery floor (scenes 1-6)
FEET = 1392                     # where people stand (above the caption card)
CHAPTERS = ['NOW OPEN', 'GALLERY 1: THE CLASSICS', 'GALLERY 2: THE PRICE WING', 'GALLERY 3: LOST TIME',
            'NEW WING: THE FAQ', 'NEW WING: AUTO-REPLIES', 'EXIT THIS WAY']

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def easeio(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def hexmix(c1, c2, k):
    a = [int(c1[i:i+2], 16) for i in (1, 3, 5)]; b = [int(c2[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(round(lerp(x, y, clamp(k)))) for x, y in zip(a, b))

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'

def fits(text, font, size, width, gap=24):
    w = tw(text, font, size)
    assert w <= width - 2 * gap, (text, round(w), width)
    return w

def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

def popin(inner, cx, cy, k):
    """Fade + slight scale around a centre point."""
    sc = 0.92 + 0.08 * k
    return f'<g opacity="{k:.3f}" transform="translate({cx:.1f},{cy:.1f}) scale({sc:.4f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

# ---------------- museum furniture ----------------
def gold_frame(x, y, w, h, b=28, mat=0, matc=CREAM):
    """Ornate gilt frame. Returns (svg, inner box)."""
    g = [f'<rect x="{x+8}" y="{y+14}" width="{w}" height="{h}" rx="6" fill="#000000" opacity="0.30"/>',
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="url(#gilt)" stroke="{GOLDD}" stroke-width="4"/>',
         f'<rect x="{x+b*0.38:.1f}" y="{y+b*0.38:.1f}" width="{w-b*0.76:.1f}" height="{h-b*0.76:.1f}" rx="3" fill="none" stroke="{GOLDL}" stroke-width="3" opacity="0.8"/>',
         f'<rect x="{x+b-5}" y="{y+b-5}" width="{w-2*b+10}" height="{h-2*b+10}" fill="{GOLDD}"/>']
    for cx, cy in ((x + b/2, y + b/2), (x + w - b/2, y + b/2), (x + b/2, y + h - b/2), (x + w - b/2, y + h - b/2)):
        g.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{b*0.26:.1f}" fill="{GOLDL}" stroke="{GOLDD}" stroke-width="2.5"/>')
    ix, iy, iw, ih = x + b, y + b, w - 2 * b, h - 2 * b
    if mat:
        g.append(f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="{matc}"/>')
        g.append(f'<rect x="{ix+mat-3}" y="{iy+mat-3}" width="{iw-2*mat+6}" height="{ih-2*mat+6}" fill="none" stroke="#D9CBB0" stroke-width="3"/>')
        ix, iy, iw, ih = ix + mat, iy + mat, iw - 2 * mat, ih - 2 * mat
    return ''.join(g), (ix, iy, iw, ih)

def placard(cx, y, w, lines, fill=CREAM, pad=26):
    """Museum label. lines = [(text, font, size, color)]. Every line is asserted to fit with a margin."""
    h = pad * 2 + sum(int(s * 1.22) for _, _, s, _ in lines) - int(lines[-1][2] * 0.22)
    x = cx - w / 2
    g = [f'<rect x="{x+4:.1f}" y="{y+8}" width="{w}" height="{h}" rx="8" fill="#000000" opacity="0.25"/>',
         f'<rect x="{x:.1f}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="#CDB98F" stroke-width="3"/>',
         f'<circle cx="{x+14:.1f}" cy="{y+14}" r="4" fill="#B7A27A"/><circle cx="{x+w-14:.1f}" cy="{y+14}" r="4" fill="#B7A27A"/>'
         f'<circle cx="{x+14:.1f}" cy="{y+h-14}" r="4" fill="#B7A27A"/><circle cx="{x+w-14:.1f}" cy="{y+h-14}" r="4" fill="#B7A27A"/>']
    yy = y + pad
    for text, font, size, col in lines:
        fits(text, font, size, w, 30)
        yy += size
        g.append(T(f'{cx:.1f}', f'{yy - size*0.2:.1f}', esc(text), font, size, col))
        yy += int(size * 0.22)
    return ''.join(g), h

def bubble(cx, cy, lines, font, size, fill, color, box, tail='left', pad=30):
    """Speech bubble that must sit fully inside `box` (x,y,w,h) with a 20px gap."""
    lh = size * 1.25
    wmax = max(tw(s, font, size) for s in lines)
    bw = wmax + 2 * pad; bh = lh * len(lines) + 2 * pad - (lh - size) + 6
    x0, y0 = cx - bw / 2, cy - bh / 2
    bx, by, bwid, bht = box
    tl = 30 if tail else 0
    assert x0 >= bx + 20 and x0 + bw <= bx + bwid - 20 and y0 >= by + 20 and y0 + bh + tl <= by + bht - 20, ('bubble', lines, x0, y0, bw, bh, box)
    tx = x0 + bw * (0.28 if tail == 'left' else 0.72)
    g = [f'<rect x="{x0+5:.1f}" y="{y0+8:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="{min(36, bh/2):.1f}" fill="#000000" opacity="0.18"/>']
    if tail:
        d = -1 if tail == 'left' else 1
        g.append(f'<path d="M{tx-22:.1f},{y0+bh-4:.1f} L{tx+d*6:.1f},{y0+bh+tl:.1f} L{tx+22:.1f},{y0+bh-4:.1f} Z" fill="{fill}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    g.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="{min(36, bh/2):.1f}" fill="{fill}" stroke="{INK}" stroke-width="4"/>')
    if tail:
        g.append(f'<path d="M{tx-18:.1f},{y0+bh-2:.1f} H{tx+18:.1f}" stroke="{fill}" stroke-width="6"/>')
    for i, s in enumerate(lines):
        g.append(T(f'{cx:.1f}', f'{y0 + pad + size*0.86 + i*lh:.1f}', esc(s), font, size, color))
    return ''.join(g)

def pedestal(x, y, w, h, top_extra=18):
    return (f'<rect x="{x-top_extra}" y="{y}" width="{w+2*top_extra}" height="30" rx="5" fill="#F4F0EA" stroke="#B9B1A6" stroke-width="3"/>'
            f'<rect x="{x}" y="{y+30}" width="{w}" height="{h-56}" fill="url(#marbleg)" stroke="#B9B1A6" stroke-width="3"/>'
            f'<path d="M{x+w*0.3:.1f},{y+50} q30,60 -6,130 q-20,50 18,110" stroke="#CFC7BC" stroke-width="3" fill="none"/>'
            f'<rect x="{x-top_extra}" y="{y+h-28}" width="{w+2*top_extra}" height="28" rx="5" fill="#E2DCD3" stroke="#B9B1A6" stroke-width="3"/>')

def glass_case(x, y, w, h):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="#DDEEF2" opacity="0.18" stroke="#CFE6EC" stroke-width="4"/>'
            f'<path d="M{x+22},{y+20} L{x+62},{y+20} L{x+22},{y+90} Z" fill="#FFFFFF" opacity="0.22"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="12" fill="{BRASS}" stroke="{GOLDD}" stroke-width="2"/>')

def spot_cone(cx, top, bottom, wtop=60, wbot=520, op=0.35):
    return (f'<path d="M{cx-wtop/2:.1f},{top} L{cx+wtop/2:.1f},{top} L{cx+wbot/2:.1f},{bottom} L{cx-wbot/2:.1f},{bottom} Z" '
            f'fill="url(#beam)" opacity="{op:.2f}"/>')

# ---------------- icons ----------------
def check_icon(x, y, s=1.0, c=WHITE, w=6):
    return f'<path d="M{x-12*s:.1f},{y:.1f} L{x-4*s:.1f},{y+9*s:.1f} L{x+13*s:.1f},{y-10*s:.1f}" stroke="{c}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'

def dm_icon(x, y, c=WHITE):  # paper plane
    return (f'<g transform="translate({x},{y})"><path d="M-16,-2 L16,-14 L6,16 L0,4 Z" fill="none" stroke="{c}" stroke-width="4" stroke-linejoin="round"/>'
            f'<path d="M0,4 L16,-14" stroke="{c}" stroke-width="3.5"/></g>')

def mail_icon(x, y, c=WHITE):
    return (f'<g transform="translate({x},{y})"><rect x="-17" y="-12" width="34" height="24" rx="4" fill="none" stroke="{c}" stroke-width="4"/>'
            f'<path d="M-15,-9 L0,3 L15,-9" fill="none" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/></g>')

def bolt_icon(x, y, c=WHITE):
    return f'<path d="M{x+3},{y-14} L{x-9},{y+2} L{x-1},{y+2} L{x-4},{y+14} L{x+9},{y-3} L{x+1},{y-3} Z" fill="{c}"/>'

def person_icon(x, y, c=INK):
    return (f'<g transform="translate({x},{y})"><circle cx="0" cy="-7" r="7" fill="{c}"/>'
            f'<path d="M-12,13 Q-12,1 0,1 Q12,1 12,13 Z" fill="{c}"/></g>')

# ---------------- people ----------------
CAST = {
    'docent': dict(skin='#F0C7A4', hair='#A9A6A0', style='side', jacket='#22304F', shirt='#EAF0F8', tie=BURG,
                   pants='#3A3D46', shoes='#5A3A22', sole='#3A2516', glasses=True, badge=True),
    'owner': dict(skin='#A86B45', hair='#2B1A12', style='bun', jacket=GREEN, shirt='#F6F1E6', stripes='#2E4566', tie=None,
                  pants='#3E5A86', shoes='#F5F3EE', sole='#C9C4BA', glasses=False, badge=False),
}
SH_L, SH_R = (-58, -462), (58, -462)
RELAX_L = ((-80, -380), (-78, -292))
RELAX_R = ((80, -380), (78, -292))
POINT_R = ((104, -396), (150, -446))      # forearm raised forward, pointer up-right
PHONE_R = ((84, -372), (30, -408))        # phone held in front of the chest
MUG_R = ((92, -374), (84, -420))
WAVE_R = ((110, -536), (124, -630))

def limb(pts, color, w=34):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return (f'<path d="{d}" stroke="{INK}" stroke-width="{w+9}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')

def person(x, y, s, who, t, R=RELAX_R, L=RELAX_L, mouth='smile', brow='normal', prop=None, ph=0.0, look=0):
    """Front-facing figure about 625 units tall; origin is between the feet on the floor.
    Hips at -290, so the legs are a bit under half of the height (natural proportions)."""
    p = CAST[who]; sk = p['skin']
    bob = 2.2 * math.sin(t * 2.0 + ph)
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">',
         f'<ellipse cx="0" cy="4" rx="92" ry="14" fill="#000000" opacity="0.25"/>']
    # legs
    legs = [((-25, -292), (-27, -150), (-28, -24)), ((25, -292), (27, -150), (28, -24))]
    for pts in legs:
        g.append(f'<path d="M{pts[0][0]},{pts[0][1]} L{pts[1][0]},{pts[1][1]} L{pts[2][0]},{pts[2][1]}" stroke="{INK}" stroke-width="54" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    pel = 'M-50,-312 L50,-312 L51,-268 Q30,-250 0,-258 Q-30,-250 -51,-268 Z'
    g.append(f'<path d="{pel}" fill="{p["pants"]}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>')
    for pts in legs:
        g.append(f'<path d="M{pts[0][0]},{pts[0][1]} L{pts[1][0]},{pts[1][1]} L{pts[2][0]},{pts[2][1]}" stroke="{p["pants"]}" stroke-width="44" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    g.append(f'<path d="{pel}" fill="{p["pants"]}"/>')
    g.append(f'<path d="M0,-258 L0,-196" stroke="{INK}" stroke-width="3.5" opacity="0.35"/>')
    if who == 'owner':  # jean cuffs
        for sx in (-1, 1):
            g.append(f'<rect x="{28*sx-23}" y="-56" width="46" height="12" rx="4" fill="{hexmix(p["pants"], WHITE, 0.25)}" stroke="{INK}" stroke-width="3.5"/>')
    for sx in (-1, 1):
        ax = 28 * sx
        lo, hi = (ax - 44, ax + 24) if sx < 0 else (ax - 24, ax + 44)
        g.append(f'<path d="M{lo},-4 L{lo},-14 Q{lo},-38 {ax-10},-38 L{ax+10},-38 Q{hi},-38 {hi},-14 L{hi},-4 Z" fill="{p["shoes"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<rect x="{lo-2}" y="-10" width="{hi-lo+4}" height="11" rx="5" fill="{p["sole"]}" stroke="{INK}" stroke-width="4"/>')
    # upper body
    g.append(f'<g transform="translate(0,{bob:.2f})">')
    if p['style'] == 'bun':
        g.append(f'<circle cx="0" cy="-626" r="26" fill="{p["hair"]}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<rect x="-15" y="-510" width="30" height="42" fill="{sk}" stroke="{INK}" stroke-width="5"/>')
    torso = 'M-56,-478 Q-68,-474 -68,-446 L-60,-292 L60,-292 L68,-446 Q68,-474 56,-478 Q30,-488 0,-488 Q-30,-488 -56,-478 Z'
    if who == 'docent':
        g.append(f'<path d="{torso}" fill="{p["jacket"]}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
        g.append(f'<path d="M-24,-486 L24,-486 L14,-380 L0,-366 L-14,-380 Z" fill="{p["shirt"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<path d="M-7,-480 L7,-480 L10,-466 L5,-392 L0,-382 L-5,-392 L-10,-466 Z" fill="{p["tie"]}" stroke="{INK}" stroke-width="3.5" stroke-linejoin="round"/>'
                 f'<path d="M-24,-486 L-42,-410 L-12,-372 Z" fill="{hexmix(p["jacket"], WHITE, 0.08)}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<path d="M24,-486 L42,-410 L12,-372 Z" fill="{hexmix(p["jacket"], WHITE, 0.08)}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<circle cx="0" cy="-346" r="5" fill="{GOLD}" stroke="{INK}" stroke-width="2"/><circle cx="0" cy="-318" r="5" fill="{GOLD}" stroke="{INK}" stroke-width="2"/>'
                 f'<path d="M0,-366 L0,-292" stroke="{INK}" stroke-width="3" opacity="0.5"/>'
                 f'<rect x="-50" y="-436" width="30" height="16" rx="3" fill="{GOLD}" stroke="{INK}" stroke-width="2.5"/>'
                 f'<path d="M30,-402 L54,-402" stroke="{INK}" stroke-width="3" opacity="0.6"/>')
    else:
        # striped tee under an open cardigan
        g.append(f'<path d="{torso}" fill="{p["shirt"]}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
        g.append(f'<g clip-path="url(#teeclip)">' + ''.join(f'<rect x="-70" y="{yy}" width="140" height="9" fill="{p["stripes"]}"/>' for yy in range(-462, -300, 26)) + '</g>')
        g.append(f'<path d="M-56,-478 Q-68,-474 -68,-446 L-60,-292 L-22,-292 L-20,-470 Q-30,-484 -56,-478 Z" fill="{p["jacket"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<path d="M56,-478 Q68,-474 68,-446 L60,-292 L22,-292 L20,-470 Q30,-484 56,-478 Z" fill="{p["jacket"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<circle cx="-30" cy="-400" r="4" fill="{CREAM}"/><circle cx="-30" cy="-356" r="4" fill="{CREAM}"/>'
                 f'<path d="M-24,-488 Q0,-470 24,-488" fill="none" stroke="{INK}" stroke-width="4"/>')
    # head
    for ex in (-42, 42):
        g.append(f'<circle cx="{ex}" cy="-546" r="11" fill="{sk}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<ellipse cx="0" cy="-548" rx="42" ry="48" fill="{sk}" stroke="{INK}" stroke-width="6"/>')
    hc = p['hair']
    if p['style'] == 'side':   # neat side part, short
        g.append(f'<path d="M-45,-552 Q-50,-604 -4,-606 Q46,-606 45,-556 Q40,-572 30,-578 Q6,-590 -16,-578 Q-30,-584 -38,-570 Q-42,-560 -45,-552 Z" fill="{hc}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<path d="M-16,-600 Q-12,-588 -16,-578" stroke="{INK}" stroke-width="3" fill="none" opacity="0.6"/>')
    else:                      # pulled back into a bun, soft fringe
        g.append(f'<path d="M-44,-548 Q-50,-604 0,-604 Q50,-604 44,-548 Q40,-576 20,-582 Q-2,-572 -18,-584 Q-38,-578 -44,-548 Z" fill="{hc}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    # face
    ex = 3 * look
    if ((t + ph) % 3.4) < 0.12:
        g.append(f'<path d="M{-22+ex},-542 h12 M{10+ex},-542 h12" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    else:
        g.append(f'<ellipse cx="{-16+ex}" cy="-543" rx="5.5" ry="7.5" fill="{INK}"/><ellipse cx="{16+ex}" cy="-543" rx="5.5" ry="7.5" fill="{INK}"/>'
                 f'<circle cx="{-14.5+ex}" cy="-546" r="2" fill="{WHITE}"/><circle cx="{17.5+ex}" cy="-546" r="2" fill="{WHITE}"/>')
    if brow == 'tired':
        g.append(f'<path d="M-28,-560 L-8,-566 M28,-560 L8,-566" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>'
                 f'<path d="M-24,-528 Q-16,-524 -8,-528 M8,-528 Q16,-524 24,-528" stroke="{INK}" stroke-width="3" fill="none" opacity="0.45"/>')
    else:
        g.append(f'<path d="M-27,-561 Q-17,-567 -7,-562 M7,-562 Q17,-567 27,-561" stroke="{INK}" stroke-width="5" stroke-linecap="round" fill="none"/>')
    g.append(f'<path d="M-2,-534 Q4,-526 -2,-522" stroke="{INK}" stroke-width="3.5" fill="none" stroke-linecap="round" opacity="0.6"/>')
    g.append(f'<circle cx="-27" cy="-526" r="7" fill="#E8836A" opacity="0.35"/><circle cx="27" cy="-526" r="7" fill="#E8836A" opacity="0.35"/>')
    if mouth == 'open':
        g.append(f'<path d="M-14,-515 Q0,-496 14,-515 Z" fill="#7A2A1E" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    elif mouth == 'flat':
        g.append(f'<path d="M-10,-511 Q0,-514 10,-511" stroke="{INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
    else:
        g.append(f'<path d="M-13,-515 Q0,-504 13,-515" stroke="{INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
    if p['glasses']:
        g.append(f'<rect x="-31" y="-556" width="28" height="24" rx="8" fill="none" stroke="{INK}" stroke-width="4"/>'
                 f'<rect x="3" y="-556" width="28" height="24" rx="8" fill="none" stroke="{INK}" stroke-width="4"/>'
                 f'<path d="M-3,-546 h6 M-31,-548 L-42,-552 M31,-548 L42,-552" stroke="{INK}" stroke-width="4"/>')
    # arms + props
    sleeve = p['jacket']
    g.append(limb((SH_L, L[0], L[1]), sleeve))
    if prop == 'pointer':
        hx, hy = R[1]
        a = math.radians(-36)
        ex2, ey2 = hx + 230 * math.cos(a), hy + 230 * math.sin(a)
        g.append(f'<path d="M{hx-14*math.cos(a):.1f},{hy-14*math.sin(a):.1f} L{ex2:.1f},{ey2:.1f}" stroke="{INK}" stroke-width="13" stroke-linecap="round"/>'
                 f'<path d="M{hx-14*math.cos(a):.1f},{hy-14*math.sin(a):.1f} L{ex2:.1f},{ey2:.1f}" stroke="#8B5A2B" stroke-width="7" stroke-linecap="round"/>'
                 f'<circle cx="{ex2:.1f}" cy="{ey2:.1f}" r="8" fill="{GOLD}" stroke="{INK}" stroke-width="3"/>')
    g.append(limb((SH_R, R[0], R[1]), sleeve))
    if prop == 'phone':
        hx, hy = R[1]
        g.append(f'<g transform="rotate(-8 {hx:.1f} {hy:.1f})"><rect x="{hx-20:.1f}" y="{hy-58:.1f}" width="40" height="70" rx="8" fill="{INK}"/>'
                 f'<rect x="{hx-15:.1f}" y="{hy-52:.1f}" width="30" height="52" rx="4" fill="#9CC8F5"/></g>')
    if prop == 'mug':
        hx, hy = R[1]
        g.append(f'<path d="M{hx+24:.1f},{hy-40:.1f} q24,0 24,20 q0,20 -24,20" fill="none" stroke="{INK}" stroke-width="7"/>'
                 f'<rect x="{hx-26:.1f}" y="{hy-54:.1f}" width="52" height="64" rx="9" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
                 f'<rect x="{hx-26:.1f}" y="{hy-36:.1f}" width="52" height="14" fill="{BLUE}"/>')
        for k in range(2):
            o = 0.5 + 0.5 * math.sin(t * 3 + k * 2)
            g.append(f'<path d="M{hx-8+k*14:.1f},{hy-62:.1f} q-8,-14 0,-28" stroke="#FFFFFF" stroke-width="4" fill="none" stroke-linecap="round" opacity="{0.5*o:.2f}"/>')
    g.append(f'<circle cx="{L[1][0]:.1f}" cy="{L[1][1]:.1f}" r="16" fill="{sk}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<circle cx="{R[1][0]:.1f}" cy="{R[1][1]:.1f}" r="16" fill="{sk}" stroke="{INK}" stroke-width="5"/>')
    g.append('</g></g>')
    return ''.join(g)

# ---------------- constant bands ----------------
def top_band(t):
    g = [f'<rect x="0" y="0" width="{W}" height="{TOP}" fill="url(#ceil)"/>']
    # coffered ceiling panels
    g.append(f'<rect x="0" y="172" width="{W}" height="6" fill="#5A2A33"/>')
    for k in range(27):
        g.append(f'<rect x="{12 + k*40}" y="180" width="22" height="14" fill="#4A2129"/>')
    # brass track rail and two swiveling gallery spotlights with beams (clipped to the band)
    g.append(f'<rect x="30" y="30" width="1020" height="14" rx="7" fill="{BRASS}" stroke="{GOLDD}" stroke-width="3"/>')
    for k, (sx, base) in enumerate(((150, 22), (930, -22))):
        ang = base + 14 * math.sin(t * 0.9 + k * 1.7)
        a = math.radians(90 + ang)
        hx, hy = sx + 62 * math.cos(a), 44 + 62 * math.sin(a)
        L = 330; sp = math.radians(13)
        p1 = (hx + L * math.cos(a - sp), hy + L * math.sin(a - sp)); p2 = (hx + L * math.cos(a + sp), hy + L * math.sin(a + sp))
        g.append(f'<g clip-path="url(#topclip)"><path d="M{hx:.1f},{hy:.1f} L{p1[0]:.1f},{p1[1]:.1f} L{p2[0]:.1f},{p2[1]:.1f} Z" fill="url(#beamT)"/></g>')
        g.append(f'<rect x="{sx-12}" y="40" width="24" height="16" rx="4" fill="{GOLDD}"/>'
                 f'<g transform="rotate({ang:.2f} {sx} 52)"><rect x="{sx-5}" y="52" width="10" height="26" fill="#2A2224"/>'
                 f'<path d="M{sx-24},76 L{sx+24},76 L{sx+30},122 L{sx-30},122 Z" fill="#2A2224" stroke="#0E0A0B" stroke-width="3"/>'
                 f'<ellipse cx="{sx}" cy="122" rx="30" ry="7" fill="#FFF1C4"/></g>')
    # name plaque
    pw = fits('THE MUSEUM OF QUESTIONS', 'MCormBold', 38, 580, 26)
    g.append(f'<rect x="{540-290}" y="80" width="580" height="66" rx="10" fill="#22100F" stroke="{GOLD}" stroke-width="4"/>'
             + T(540, 124, 'THE MUSEUM OF QUESTIONS', 'MCormBold', 38, GOLDL))
    tw_ = 0.5 + 0.5 * math.sin(t * 4.0)
    sx = 540 - 290 + (t * 120) % 620
    g.append(f'<clipPath id="plq"><rect x="252" y="82" width="576" height="62" rx="9"/></clipPath>'
             f'<g clip-path="url(#plq)"><rect x="{sx:.1f}" y="82" width="40" height="62" fill="#FFFFFF" opacity="{0.10+0.06*tw_:.2f}" transform="skewX(-20)"/></g>')
    g.append(f'<rect x="0" y="{TOP-8}" width="{W}" height="8" fill="url(#gilt)"/>')
    return ''.join(g)

def chapter(i, o):
    text = CHAPTERS[i]
    w = tw(text, 'MPlayBold', 44)
    x0, x1 = 540 - w / 2 - 26, 540 + w / 2 + 26
    assert x0 > 90, text
    return (f'<g opacity="{o:.3f}">' + T(540, 246, esc(text), 'MPlayBold', 44, WHITE) +
            f'<path d="M60,229 H{x0:.1f} M{x1:.1f},229 H1020" stroke="{GOLD}" stroke-width="3"/>'
            f'<circle cx="60" cy="229" r="6" fill="{GOLD}"/><circle cx="1020" cy="229" r="6" fill="{GOLD}"/></g>')

POSTS = (80, 380, 700, 1000)
def floor_band(t):
    g = [f'<rect x="0" y="{FLOOR}" width="{W}" height="{H-FLOOR}" fill="url(#parquet)"/>',
         f'<rect x="0" y="{FLOOR}" width="{W}" height="10" fill="url(#gilt)"/>']
    # light sweeping across the polished floor
    gx = (t * 260) % 1700 - 300
    g.append(f'<g clip-path="url(#botclip)"><path d="M{gx:.1f},{FLOOR+10} L{gx+110:.1f},{FLOOR+10} L{gx-40:.1f},{H} L{gx-150:.1f},{H} Z" fill="#FFFFFF" opacity="0.07"/></g>')
    # velvet ropes (swaying) between brass stanchions
    for k in range(3):
        xa, xb = POSTS[k] + 16, POSTS[k + 1] - 16
        sag = 46 + 16 * math.sin(t * 2.1 + k * 1.3)
        mx = (xa + xb) / 2 + 14 * math.sin(t * 1.6 + k)
        d = f'M{xa},1672 Q{mx:.1f},{1672 + 2*sag:.1f} {xb},1672'
        g.append(f'<path d="{d}" stroke="{VELVETD}" stroke-width="20" fill="none" stroke-linecap="round"/>'
                 f'<path d="{d}" stroke="{VELVET}" stroke-width="13" fill="none" stroke-linecap="round"/>'
                 f'<path d="{d}" stroke="#E0566C" stroke-width="3" fill="none" opacity="0.55" transform="translate(0,-3)"/>')
    for px in POSTS:
        g.append(f'<ellipse cx="{px}" cy="1792" rx="42" ry="11" fill="#000000" opacity="0.35"/>'
                 f'<ellipse cx="{px}" cy="1786" rx="40" ry="12" fill="{BRASS}" stroke="{GOLDD}" stroke-width="3"/>'
                 f'<rect x="{px-8}" y="1672" width="16" height="114" fill="url(#brassv)" stroke="{GOLDD}" stroke-width="2.5"/>'
                 f'<circle cx="{px}" cy="1664" r="17" fill="{BRASS}" stroke="{GOLDD}" stroke-width="3"/>'
                 f'<circle cx="{px-6}" cy="1658" r="5" fill="#FFF3C8" opacity="{0.5+0.4*math.sin(t*3+px):.2f}"/>')
    # floor-polisher robot gliding in its own lane under the ropes
    u = t * 0.33
    xs = 540 + 380 * math.sin(u * 2 * math.pi / 1.6)
    vel = math.cos(u * 2 * math.pi / 1.6)
    dirn = 1 if vel >= 0 else -1
    for k in range(1, 7):  # shine swirls left behind
        tt = t - k * 0.18
        xk = 540 + 380 * math.sin(tt * 0.33 * 2 * math.pi / 1.6)
        g.append(f'<ellipse cx="{xk:.1f}" cy="1888" rx="{56-k*4}" ry="9" fill="none" stroke="#FFF3D6" stroke-width="3" opacity="{0.32-k*0.045:.2f}"/>')
    spin = (t * 160) % 52
    g.append(f'<g transform="translate({xs:.1f},1880) scale({dirn},1)">'
             f'<ellipse cx="0" cy="22" rx="92" ry="10" fill="#000000" opacity="0.35"/>'
             f'<ellipse cx="0" cy="8" rx="80" ry="15" fill="#3B3436" stroke="{INK}" stroke-width="4"/>'
             f'<ellipse cx="0" cy="8" rx="64" ry="9" fill="none" stroke="#9A9094" stroke-width="4" stroke-dasharray="14 12" stroke-dashoffset="{-spin:.1f}"/>'
             f'<rect x="-80" y="-6" width="160" height="12" rx="6" fill="#2A2224"/>'
             f'<path d="M-72,-4 L-72,-26 Q-72,-62 -30,-66 L30,-66 Q72,-62 72,-26 L72,-4 Z" fill="{BURG}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
             f'<rect x="-58" y="-34" width="116" height="10" rx="5" fill="{GOLD}"/>'
             f'<path d="M-40,-56 Q-20,-62 0,-60" stroke="#FFFFFF" stroke-width="4" fill="none" opacity="0.35" stroke-linecap="round"/>'
             f'<circle cx="44" cy="-48" r="9" fill="{GOLDL if int(t*3)%2 else "#FFFFFF"}" stroke="{INK}" stroke-width="3"/></g>')
    return ''.join(g)

# ---------------- caption card ----------------
def caption(lines, lt):
    size = 46; lh = 62
    for ln in lines:
        wl = sum(tw(s, 'MMontXB', size) for s, _ in ln)
        assert wl <= 860, (ln, wl)
    bh = 60 + lh * len(lines)
    o = ease((lt - 0.12) / 0.4)
    bx, bw = 60, 960
    y0 = 1588 - bh + 26 * (1 - o)
    txt = []
    for i, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{BURG if hl else INK}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 78 + i*lh:.1f}" font-family="MMontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    return (f'<g opacity="{o:.2f}"><rect x="{bx+6}" y="{y0+12:.1f}" width="{bw}" height="{bh}" rx="10" fill="#000000" opacity="0.35"/>'
            f'<rect x="{bx}" y="{y0:.1f}" width="{bw}" height="{bh}" rx="10" fill="{CREAM}" stroke="{GOLD}" stroke-width="7"/>'
            f'<rect x="{bx+14}" y="{y0+14:.1f}" width="{bw-28}" height="{bh-28}" rx="5" fill="none" stroke="#D9C38E" stroke-width="2.5"/>'
            + ''.join(txt) + '</g>')

def pill(cx, cy, text, fill, color=WHITE, size=30, font='MMontXB', icon=None, box=None):
    w = tw(text, font, size) + 44 + (40 if icon else 0)
    h = size + 26
    x0 = cx - w / 2
    if box:
        bx, by, bw_, bh_ = box
        assert x0 >= bx + 16 and x0 + w <= bx + bw_ - 16 and cy - h / 2 >= by + 10 and cy + h / 2 <= by + bh_ - 10, ('pill', text)
    ic = ''; tx = cx
    if icon:
        ic = icon(x0 + 38, cy, color); tx = cx + 20
    return (f'<rect x="{x0:.1f}" y="{cy-h/2:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{fill}"/>'
            + ic + T(f'{tx:.1f}', f'{cy + size*0.36:.1f}', esc(text), font, size, color)), w

def sparkle(x, y, r, t, ph=0, c=GOLDL):
    k = 0.55 + 0.45 * math.sin(t * 5 + ph); rr = r * k
    return f'<path d="M{x},{y-rr:.1f} Q{x},{y} {x+rr:.1f},{y} Q{x},{y} {x},{y+rr:.1f} Q{x},{y} {x-rr:.1f},{y} Q{x},{y} {x},{y-rr:.1f} Z" fill="{c}"/>'

# ---------------- backgrounds ----------------
WALLS = ['wall0', 'wall1', 'wall2', 'wall3', 'wall4', 'wall5', None]
def bg(i, t):
    if i == 6:
        return (f'<rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}" fill="{BLUE}"/>'
                f'<rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}" fill="url(#damaskW)"/>'
                f'<rect x="0" y="1500" width="{W}" height="{FLOOR-1500}" fill="#2463BE"/>'
                f'<rect x="0" y="1494" width="{W}" height="8" fill="#5C95E6"/>')
    light = i == 4
    g = [f'<rect x="0" y="{TOP}" width="{W}" height="{FLOORLINE-TOP}" fill="url(#{WALLS[i]})"/>',
         f'<rect x="0" y="{TOP}" width="{W}" height="{FLOORLINE-TOP}" fill="url(#{"damaskL" if light else "damask"})"/>',
         f'<rect x="0" y="{FLOORLINE}" width="{W}" height="{FLOOR-FLOORLINE}" fill="url(#checker)"/>',
         f'<rect x="0" y="{FLOORLINE}" width="{W}" height="{FLOOR-FLOORLINE}" fill="url(#floorfade)"/>',
         f'<rect x="0" y="{FLOORLINE-14}" width="{W}" height="14" fill="{"#CFC6B8" if light else "#1A1214"}" opacity="0.8"/>']
    return ''.join(g)

# ---------------- scenes ----------------
def scene1(lt, t):
    g = [spot_cone(540, TOP, 980, 80, 980, 0.30)]
    k = pop(lt, 0.0, 0.5)
    fr, (ix, iy, iw, ih) = gold_frame(96, 346, 888, 600, b=32, mat=24)
    inner = [fr]
    rows = [('THE MUSEUM OF', 'MCormBold', 58, GOLDD), ('QUESTIONS', 'MPlayBlack', 116, INK),
            ("YOU'VE ANSWERED", 'MCormBold', 58, GOLDD), ('1,000 TIMES', 'MPlayBlack', 112, BURG)]
    ys = [iy + 92, iy + 220, iy + 306, iy + 434]
    for (s, f, z, c), yy in zip(rows, ys):
        fits(s, f, z, iw, 30)
        inner.append(T(540, yy, esc(s), f, z, c))
    assert ys[-1] + 10 < iy + ih
    inner.append(f'<path d="M{540-150},{iy+246} H{540+150}" stroke="{GOLD}" stroke-width="3"/>')
    g.append(popin(''.join(inner), 540, 646, k))
    # marble question-mark sculpture on a pedestal
    pk = pop(lt, 0.45, 0.45)
    ped = pedestal(665, 1130, 250, 262)
    ped += (f'<text x="790" y="1104" font-family="MPlayBlack" font-size="186" text-anchor="middle" fill="url(#marbleg)" stroke="#9E968B" stroke-width="3">?</text>')
    pl, ph_ = placard(790, 1196, 226, [('The Classic', 'MCormBold', 36, INK)], pad=18)
    g.append(popin(ped + pl, 790, 1250, pk))
    g.append(sparkle(880, 1000, 16, t, 1.0, WHITE) if pk > 0.9 else '')
    # docent with pointer
    dk = pop(lt, 0.25, 0.45)
    g.append(f'<g opacity="{dk:.2f}">' + person(300, FEET, 0.62, 'docent', t, R=POINT_R, prop='pointer', mouth='open') + '</g>')
    g.append(caption([cap('Step inside. You\'ve seen'), cap('*every exhibit* before.')], lt))
    return ''.join(g)

S2 = [  # (frame box, bubble lines, placard side, placard lines, painting gradient)
    ((70, 346, 490, 290), ['Do you take', 'walk-ins?'], 'right', [('Medium: Instagram DM', 'MCormBold', 38, INK), ('On view: daily', 'MCormItal', 38, GREY)], 'paintA'),
    ((520, 670, 490, 290), ['Is there', 'parking?'], 'left', [('Medium: email', 'MCormBold', 38, INK), ('On view: all week', 'MCormItal', 38, GREY)], 'paintB'),
    ((70, 994, 490, 290), ['Are you open', 'Sunday?'], 'right', [('Medium: voicemail', 'MCormBold', 38, INK), ('On view: on repeat', 'MCormItal', 38, GREY)], 'paintC'),
]
def scene2(lt, t):
    g = []
    for j, ((x, y, w, h), q, side, pl, paint) in enumerate(S2):
        k = pop(lt, 0.1 + 0.45 * j, 0.45)
        fr, box = gold_frame(x, y, w, h, b=24)
        ix, iy, iw, ih = box
        art = [fr, f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="url(#{paint})"/>',
               f'<path d="M{ix},{iy+ih-50} Q{ix+iw*0.3},{iy+ih-90} {ix+iw*0.6},{iy+ih-60} T{ix+iw},{iy+ih-70} V{iy+ih} H{ix} Z" fill="#000000" opacity="0.12"/>']
        bob = 4 * math.sin(t * 2.4 + j)
        art.append(bubble(ix + iw / 2, iy + ih / 2 - 16 + bob, q, 'MPlayBold', 40, WHITE, INK, box, tail='left' if j != 1 else 'right', pad=24))
        g.append(popin(''.join(art), x + w / 2, y + h / 2, k))
        pcx = 805 if side == 'right' else 275
        pel, ph_ = placard(pcx, 0, 430, pl)
        py = y + h / 2 - ph_ / 2
        pk = pop(lt, 0.3 + 0.45 * j, 0.4)
        g.append(f'<g opacity="{pk:.2f}" transform="translate({(1-pk)*(30 if side=="right" else -30):.1f},{py:.1f})">{pel}</g>')
    g.append(caption([cap('Same questions. *Every single day.*'), cap('By DM, email and phone.')], lt))
    return ''.join(g)

def mini_phone(x, y, w, h, t, lt):
    """Phone inside the glass case; little question bubbles keep stacking up (clipped to the screen)."""
    g = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="{INK}"/>',
         f'<rect x="{x+10}" y="{y+14}" width="{w-20}" height="{h-28}" rx="12" fill="#F4F1EC"/>']
    sx, sy, sw, shh = x + 10, y + 14, w - 20, h - 28
    g.append(f'<clipPath id="phclip"><rect x="{sx}" y="{sy}" width="{sw}" height="{shh}" rx="12"/></clipPath><g clip-path="url(#phclip)">')
    step = 46
    n = int(lt / 0.42)
    frac = ease((lt % 0.42) / 0.25)
    for k in range(n + 1):
        yy = sy + shh - 22 - (n - k) * step + (1 - frac) * step
        if yy < sy - 40: continue
        left = k % 2 == 0
        bw = 92 + 22 * ((k * 7) % 3)
        bx = sx + 14 if left else sx + sw - 14 - bw
        o = 1
        g.append(f'<g opacity="{o:.2f}"><rect x="{bx}" y="{yy-34:.1f}" width="{bw}" height="38" rx="19" fill="{"#D6DEE8" if left else "#CFE3D7"}"/>'
                 f'<text x="{bx+bw/2:.1f}" y="{yy-6:.1f}" font-family="MPlayBlack" font-size="30" text-anchor="middle" fill="{INK}">?</text></g>')
    g.append('</g>')
    g.append(f'<rect x="{x+w/2-22:.1f}" y="{y+5}" width="44" height="6" rx="3" fill="#3A3436"/>')
    return ''.join(g)

def scene3(lt, t):
    g = [spot_cone(540, TOP, 800, 70, 860, 0.25)]
    k = pop(lt, 0.0, 0.5)
    fr, box = gold_frame(110, 346, 860, 400, b=30)
    ix, iy, iw, ih = box
    art = [fr, f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="url(#paintD)"/>']
    for j in range(5):  # little painted price tags in the background
        tx, ty = ix + 60 + j * 170, iy + ih - 60 - 20 * (j % 2)
        art.append(f'<g transform="rotate({-12 + 8*j} {tx} {ty})" opacity="0.5"><path d="M{tx-26},{ty-16} H{tx+16} L{tx+30},{ty} L{tx+16},{ty+16} H{tx-26} Z" fill="#F7E7C0"/><circle cx="{tx+12}" cy="{ty}" r="4" fill="#8A7650"/></g>')
    art.append(bubble(ix + iw / 2, iy + ih / 2 - 26 + 3 * math.sin(t * 2.5), ['How much for a', 'basic cleaning?'], 'MPlayBold', 60, WHITE, INK, box))
    g.append(popin(''.join(art), 540, 546, k))
    pk = pop(lt, 0.35, 0.4)
    pl, ph_ = placard(540, 776, 620, [('Untitled (Price Check)', 'MPlayBold', 40, INK),
                                       ('Asked by email, DM and phone.', 'MCormSemi', 38, GREY),
                                       ('Answered by hand. Again.', 'MCormItal', 38, BURG)])
    assert 776 + ph_ < 990
    g.append(f'<g opacity="{pk:.2f}">{pl}</g>')
    # display case with a phone that keeps filling with questions
    ck = pop(lt, 0.6, 0.4)
    case = pedestal(640, 1210, 320, 182, 14) + mini_phone(715, 1012, 170, 186, t, max(0, lt - 0.6)) + glass_case(640, 994, 320, 216)
    pl2, _ = placard(800, 1262, 284, [('Inbox, on repeat', 'MCormBold', 34, INK)], pad=16)
    g.append(f'<g opacity="{ck:.2f}">{case}{pl2}</g>')
    ok = pop(lt, 0.3, 0.45)
    g.append(f'<g opacity="{ok:.2f}">' + person(320, FEET, 0.6, 'owner', t, R=PHONE_R, prop='phone', mouth='flat', brow='tired', ph=0.8) + '</g>')
    g.append(caption([cap('Each answer takes a minute.'), cap('*Then it\'s asked again.*')], lt))
    return ''.join(g)

def clock_painting(box, t, lt):
    ix, iy, iw, ih = box
    cx, cy = ix + iw / 2, iy + ih / 2 + 10
    g = [f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="url(#paintN)"/>']
    for sx_, sy_ in ((ix + 50, iy + 50), (ix + iw - 60, iy + 70), (ix + 80, iy + ih - 60), (ix + iw - 50, iy + ih - 50)):
        g.append(sparkle(sx_, sy_, 9, t, sx_, '#F5E7B5'))
    g.append(f'<circle cx="{ix+iw-74}" cy="{iy+74}" r="34" fill="#F5E7B5"/><circle cx="{ix+iw-60}" cy="{iy+64}" r="30" fill="#2C2547"/>')
    r = 148
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r+16}" fill="{BRASS}" stroke="{GOLDD}" stroke-width="5"/>'
             f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>')
    for h in range(12):
        a = math.radians(h * 30)
        r1 = r - 14; r2 = r - (36 if h % 3 == 0 else 26)
        g.append(f'<path d="M{cx + r1*math.sin(a):.1f},{cy - r1*math.cos(a):.1f} L{cx + r2*math.sin(a):.1f},{cy - r2*math.cos(a):.1f}" stroke="{INK}" stroke-width="{6 if h%3==0 else 3}" stroke-linecap="round"/>')
    mins = 47 + lt * 2.2          # minutes slip by fast
    ha = math.radians((9 + mins / 60) * 30); ma = math.radians(mins * 6); sa = math.radians(lt * 220)
    g.append(f'<path d="M{cx},{cy} L{cx + 80*math.sin(ha):.1f},{cy - 80*math.cos(ha):.1f}" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>'
             f'<path d="M{cx},{cy} L{cx + 118*math.sin(ma):.1f},{cy - 118*math.cos(ma):.1f}" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
             f'<path d="M{cx},{cy} L{cx + 124*math.sin(sa):.1f},{cy - 124*math.cos(sa):.1f}" stroke="{VELVET}" stroke-width="3.5" stroke-linecap="round"/>'
             f'<circle cx="{cx}" cy="{cy}" r="10" fill="{VELVET}" stroke="{INK}" stroke-width="3"/>')
    return ''.join(g)

def hourglass(cx, top, h, t, lt):
    w = 150; mid = top + h / 2
    g = [f'<rect x="{cx-w/2-14}" y="{top-16}" width="{w+28}" height="18" rx="6" fill="#7A4B26" stroke="{INK}" stroke-width="4"/>',
         f'<rect x="{cx-w/2-14}" y="{top+h-2}" width="{w+28}" height="18" rx="6" fill="#7A4B26" stroke="{INK}" stroke-width="4"/>']
    for sx in (-1, 1):
        g.append(f'<rect x="{cx + sx*(w/2+4) - 5}" y="{top}" width="10" height="{h}" fill="#8E5A2E" stroke="{INK}" stroke-width="3"/>')
    glass = f'M{cx-w/2+12},{top+4} L{cx+w/2-12},{top+4} Q{cx+w/2-12},{mid-30} {cx+8},{mid} Q{cx+w/2-12},{mid+30} {cx+w/2-12},{top+h-4} L{cx-w/2+12},{top+h-4} Q{cx-w/2+12},{mid+30} {cx-8},{mid} Q{cx-w/2+12},{mid-30} {cx-w/2+12},{top+4} Z'
    f = clamp(0.25 + lt / 4.2, 0, 0.9)
    g.append(f'<clipPath id="hgclip"><path d="{glass}"/></clipPath>')
    g.append(f'<g clip-path="url(#hgclip)"><rect x="{cx-w/2}" y="{top + 4 + (mid-top-4)*f:.1f}" width="{w}" height="{(mid-top)*(1-f):.1f}" fill="{GOLDL}"/>'
             f'<path d="M{cx-w/2},{top+h} L{cx-w/2},{top+h-(h/2-10)*f*0.95:.1f} Q{cx},{top+h-(h/2-6)*f*1.15:.1f} {cx+w/2},{top+h-(h/2-10)*f*0.95:.1f} L{cx+w/2},{top+h} Z" fill="{GOLD}"/>'
             f'<path d="M{cx},{mid} L{cx},{top+h-6}" stroke="{GOLDL}" stroke-width="4" stroke-dasharray="6 6" stroke-dashoffset="{-t*60:.1f}"/></g>')
    g.append(f'<path d="{glass}" fill="#FFFFFF" fill-opacity="0.12" stroke="#E8F2F4" stroke-width="4"/>')
    return ''.join(g)

def scene4(lt, t):
    g = []
    k = pop(lt, 0.0, 0.5)
    fr, box = gold_frame(80, 346, 470, 470, b=30)
    g.append(popin(fr + clock_painting(box, t, lt), 315, 581, k))
    pk = pop(lt, 0.3, 0.4)
    pl, ph_ = placard(315, 848, 470, [('Still Replying, 9:47 PM', 'MPlayBold', 36, INK), ('Medium: your evening', 'MCormItal', 38, GREY)])
    assert 848 + ph_ < 990
    g.append(f'<g opacity="{pk:.2f}">{pl}</g>')
    ck = pop(lt, 0.45, 0.45)
    case = pedestal(650, 960, 300, 432, 18) + hourglass(800, 470, 400, t, lt) + glass_case(650, 380, 300, 580)
    pl2, _ = placard(800, 1040, 260, [('The Minutes', 'MPlayBold', 32, INK), ('They add up.', 'MCormItal', 36, GREY)], pad=18)
    g.append(f'<g opacity="{ck:.2f}">{case}{pl2}</g>')
    ok = pop(lt, 0.2, 0.45)
    g.append(f'<g opacity="{ok:.2f}">' + person(315, FEET, 0.6, 'owner', t, R=PHONE_R, prop='phone', mouth='flat', brow='tired', ph=1.6) + '</g>')
    g.append(caption([cap('Those minutes add up to'), cap('*your whole evening.*')], lt))
    return ''.join(g)

FAQ = [('Do you take walk-ins?', 'Yes! Weekdays, 9 to 5.'), ('Is there parking?', 'Free lot right out back.'),
       ('Are you open Sunday?', 'Yep, 10 to 4.'), ('How much for a cleaning?', 'Full price list is right here.')]
def scene5(lt, t):
    g = [spot_cone(540, TOP, 1120, 90, 1000, 0.20)]
    k = pop(lt, 0.0, 0.5)
    fr, (ix, iy, iw, ih) = gold_frame(66, 340, 948, 790, b=30)
    site = [fr, f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="#FFFFFF"/>',
            f'<rect x="{ix}" y="{iy}" width="{iw}" height="58" fill="#E9E6E1"/>']
    for j, c in enumerate(('#E5614E', '#E5B53A', '#4CB56D')):
        site.append(f'<circle cx="{ix+32+j*30}" cy="{iy+29}" r="9" fill="{c}"/>')
    site.append(f'<rect x="{ix+150}" y="{iy+10}" width="{iw-180}" height="38" rx="19" fill="#FFFFFF"/>')
    fits('example site / faq', 'MMontSemi', 30, iw - 180, 20)
    site.append(T(ix + 150 + (iw - 180) / 2, iy + 40, 'example site / faq', 'MMontSemi', 30, GREY))
    site.append(T(ix + 40, iy + 128, 'Questions? Answered.', 'MPlayBlack', 52, INK, 'start'))
    fits('Questions? Answered.', 'MPlayBlack', 52, iw, 40)
    rh = 124; ry0 = iy + 160
    for j, (q, a) in enumerate(FAQ):
        y = ry0 + j * (rh + 10)
        open_k = pop(lt, 0.5 + 0.42 * j, 0.35)
        site.append(f'<rect x="{ix+30}" y="{y}" width="{iw-60}" height="{rh}" rx="16" fill="{hexmix("#F3F1ED", "#E6F2EC", open_k)}" stroke="{hexmix("#DDD8D0", GREEN, open_k)}" stroke-width="3"/>')
        fits(q, 'MMontBold', 36, iw - 60 - 90, 30)
        fits(a, 'MMontSemi', 32, iw - 60 - 90, 30)
        site.append(T(ix + 62, y + 50, esc(q), 'MMontBold', 36, INK, 'start'))
        site.append(f'<g opacity="{open_k:.2f}">' + T(ix + 62, y + 98, esc(a), 'MMontSemi', 32, GREEN, 'start') + '</g>')
        ccx, ccy = ix + iw - 74, y + 42
        site.append(f'<circle cx="{ccx}" cy="{ccy}" r="22" fill="{hexmix("#D9D4CC", GREEN, open_k)}"/>'
                    f'<g transform="rotate({180*open_k:.1f} {ccx} {ccy})"><path d="M{ccx-9},{ccy-4} L{ccx},{ccy+6} L{ccx+9},{ccy-4}" stroke="{WHITE}" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></g>')
    assert ry0 + 4 * (rh + 10) - 10 <= iy + ih - 20, 'faq rows'
    g.append(popin(''.join(site), 540, 735, k))
    pk = pop(lt, 0.35, 0.4)
    pl, ph_ = placard(540, 1158, 680, [('New Acquisition: The FAQ', 'MPlayBold', 38, INK), ('Your top 10 questions, answered once.', 'MPlayItal', 36, GREY)])
    assert 1158 + ph_ < FLOORLINE - 20
    g.append(f'<g opacity="{pk:.2f}">{pl}</g>')
    for j, (sx_, sy_) in enumerate(((60, 1200), (1020, 1220), (1030, 360))):
        if pk > 0.9: g.append(sparkle(sx_, sy_, 14, t, j, GOLD))
    g.append(caption([cap('Write down your *top 10 questions.*'), cap('Then answer them on your site.')], lt))
    return ''.join(g)

def scene6(lt, t):
    g = []
    k = pop(lt, 0.0, 0.5)
    fr, box = gold_frame(66, 340, 948, 640, b=30)
    ix, iy, iw, ih = box
    ui = [fr, f'<rect x="{ix}" y="{iy}" width="{iw}" height="{ih}" fill="#F6F3EE"/>']
    # row 1: DM, answered automatically
    r1 = pop(lt, 0.35, 0.35); r2 = pop(lt, 0.9, 0.35); r3 = pop(lt, 1.55, 0.35); r4 = pop(lt, 2.1, 0.35)
    p1, w1 = pill(ix + 120, iy + 54, 'DM', '#8C4FD1', icon=dm_icon)
    ui.append(f'<g opacity="{r1:.2f}">{p1}</g>')
    ui.append(f'<g opacity="{r1:.2f}">' + bubble(ix + 330, iy + 140, ['Is there parking?'], 'MMontBold', 34, WHITE, INK, box, tail=None, pad=24) + '</g>')
    ui.append(f'<g opacity="{r2:.2f}">' + bubble(ix + iw - 290, iy + 236, ['Yes! Free lot out back.'], 'MMontBold', 34, BLUE, WHITE, box, tail=None, pad=24) + '</g>')
    p2, w2 = pill(ix + 150, iy + 236, 'Auto-reply', GREEN, icon=bolt_icon, box=box)
    ui.append(f'<g opacity="{r2:.2f}">{p2}</g>')
    ui.append(f'<path d="M{ix+30},{iy+306} H{ix+iw-30}" stroke="#DDD6CA" stroke-width="3"/>')
    # row 2: email that needs the owner
    p3, w3 = pill(ix + 136, iy + 356, 'Email', '#C2563A', icon=mail_icon)
    ui.append(f'<g opacity="{r3:.2f}">{p3}</g>')
    ui.append(f'<g opacity="{r3:.2f}">' + bubble(ix + 360, iy + 462, ['Can you fit a group', 'of 12 on Saturday?'], 'MMontBold', 32, WHITE, INK, box, tail=None, pad=22) + '</g>')
    p4, w4 = pill(ix + iw - 170, iy + 462, 'Needs you', AMBER, color=INK, icon=lambda x, y, c: person_icon(x, y, c), box=box)
    ui.append(f'<g opacity="{r4:.2f}">{p4}</g>')
    g.append(popin(''.join(ui), 540, 660, k))
    dk = pop(lt, 0.2, 0.45)
    g.append(f'<g opacity="{dk:.2f}">' + person(270, FEET, 0.6, 'docent', t, R=POINT_R, prop='pointer', mouth='smile', ph=0.3) + '</g>')
    ok = pop(lt, 0.4, 0.45)
    g.append(f'<g opacity="{ok:.2f}">' + person(800, FEET, 0.6, 'owner', t, R=MUG_R, prop='mug', mouth='smile', ph=2.2) + '</g>')
    g.append(caption([cap('Auto-replies take the easy ones.'), cap('*You get the ones that need you.*')], lt))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    k = ease(lt / 0.5)
    lw = 640; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{370 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    fits('Want your', 'MMontBlack', 80, W, 60); fits('evenings back?', 'MMontBlack', 80, W, 60)
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 700, 'Want your', 'MMontBlack', 80, WHITE) + T(540, 792, 'evenings back?', 'MMontBlack', 80, GOLDL) + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    fits('Send me a DM', 'MMontXB', 52, 580, 40)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,920) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-290" y="-60" width="580" height="120" rx="60" fill="#000000" opacity="0.22" transform="translate(6,10)"/>'
             f'<rect x="-290" y="-60" width="580" height="120" rx="60" fill="{GOLDL}" stroke="{INK}" stroke-width="6"/>'
             + T(0, 18, 'Send me a DM', 'MMontXB', 52, INK) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1060, 'thirdhandai.com', 'MMontBold', 42, WHITE) + '</g>')
    ck = [pop(lt, 0.7 + 0.15 * j, 0.4) for j in range(2)]
    wave = 14 * math.sin(t * 8)
    g.append(f'<g opacity="{ck[0]:.2f}">' + person(330, 1560, 0.64, 'docent', t, R=((110, -536), (124 + wave, -630)), mouth='open', ph=0.4) + '</g>')
    g.append(f'<g opacity="{ck[1]:.2f}">' + person(750, 1560, 0.64, 'owner', t, R=MUG_R, prop='mug', mouth='open', ph=1.7) + '</g>')
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

DEFS = ('<defs>'
        f'<clipPath id="topclip"><rect x="0" y="0" width="{W}" height="{TOP-8}"/></clipPath>'
        f'<clipPath id="botclip"><rect x="0" y="{FLOOR+10}" width="{W}" height="{H-FLOOR-10}"/></clipPath>'
        '<clipPath id="teeclip"><path d="M-56,-478 Q-68,-474 -68,-446 L-60,-292 L60,-292 L68,-446 Q68,-474 56,-478 Q30,-488 0,-488 Q-30,-488 -56,-478 Z"/></clipPath>'
        '<linearGradient id="gilt" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F3D27A"/><stop offset="0.45" stop-color="#C9962E"/><stop offset="0.7" stop-color="#E8C15F"/><stop offset="1" stop-color="#9A6E1E"/></linearGradient>'
        '<linearGradient id="brassv" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#9A7425"/><stop offset="0.4" stop-color="#F2D27A"/><stop offset="1" stop-color="#A57B26"/></linearGradient>'
        '<linearGradient id="marbleg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FBF9F6"/><stop offset="1" stop-color="#DCD5CB"/></linearGradient>'
        '<linearGradient id="ceil" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1E0D10"/><stop offset="1" stop-color="#3B171E"/></linearGradient>'
        '<linearGradient id="beamT" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF1C4" stop-opacity="0.55"/><stop offset="1" stop-color="#FFF1C4" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFF1C4" stop-opacity="0.8"/><stop offset="1" stop-color="#FFF1C4" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="wall0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4A1520"/><stop offset="1" stop-color="#6E2333"/></linearGradient>'
        '<linearGradient id="wall1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#173A2E"/><stop offset="1" stop-color="#245243"/></linearGradient>'
        '<linearGradient id="wall2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#18233F"/><stop offset="1" stop-color="#26365C"/></linearGradient>'
        '<linearGradient id="wall3" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2E2340"/><stop offset="1" stop-color="#45335E"/></linearGradient>'
        '<linearGradient id="wall4" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F1ECE4"/><stop offset="1" stop-color="#E3DCD0"/></linearGradient>'
        '<linearGradient id="wall5" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#18403E"/><stop offset="1" stop-color="#22585A"/></linearGradient>'
        '<linearGradient id="floorfade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000000" stop-opacity="0.35"/><stop offset="1" stop-color="#000000" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="paintA" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F2B08A"/><stop offset="1" stop-color="#C9677A"/></linearGradient>'
        '<linearGradient id="paintB" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8FC6D8"/><stop offset="1" stop-color="#3F7FA6"/></linearGradient>'
        '<linearGradient id="paintC" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#E7D27C"/><stop offset="1" stop-color="#8FA65A"/></linearGradient>'
        '<linearGradient id="paintD" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#D98B6A"/><stop offset="0.5" stop-color="#B95A5A"/><stop offset="1" stop-color="#6E3550"/></linearGradient>'
        '<linearGradient id="paintN" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1F1B3A"/><stop offset="1" stop-color="#3D3468"/></linearGradient>'
        '<pattern id="damask" width="90" height="90" patternUnits="userSpaceOnUse"><path d="M45,18 Q56,34 45,50 Q34,34 45,18 Z M45,50 Q60,58 72,72 M45,50 Q30,58 18,72" stroke="#FFFFFF" stroke-width="2" fill="none" opacity="0.07"/></pattern>'
        '<pattern id="damaskL" width="90" height="90" patternUnits="userSpaceOnUse"><path d="M45,18 Q56,34 45,50 Q34,34 45,18 Z M45,50 Q60,58 72,72 M45,50 Q30,58 18,72" stroke="#B9A98C" stroke-width="2" fill="none" opacity="0.35"/></pattern>'
        '<pattern id="damaskW" width="90" height="90" patternUnits="userSpaceOnUse"><path d="M45,18 Q56,34 45,50 Q34,34 45,18 Z M45,50 Q60,58 72,72 M45,50 Q30,58 18,72" stroke="#FFFFFF" stroke-width="2" fill="none" opacity="0.10"/></pattern>'
        '<pattern id="checker" width="120" height="120" patternUnits="userSpaceOnUse"><rect width="120" height="120" fill="#E9E3D8"/><rect width="60" height="60" fill="#3A3133"/><rect x="60" y="60" width="60" height="60" fill="#3A3133"/></pattern>'
        '<pattern id="parquet" width="80" height="80" patternUnits="userSpaceOnUse"><rect width="80" height="80" fill="#4A2E1C"/>'
        '<path d="M0,40 L40,0 M40,80 L80,40 M0,0 L40,40 M40,40 L80,80" stroke="#3A2214" stroke-width="5"/><path d="M0,40 L40,0" stroke="#5C3A24" stroke-width="2" transform="translate(6,6)"/></pattern>'
        '</defs>')

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    if prev is not None: parts.append(bg(prev, t))
    parts.append(f'<g opacity="{a:.3f}">{bg(i, t)}</g>')
    ao = clamp(1 - 2 * a) if prev is not None else 0.0
    ai = clamp(2 * a - 1) if prev is not None else 1.0
    if prev is not None and ao > 0: parts.append(f'<g opacity="{ao:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}</g>')
    if ai > 0: parts.append(f'<g opacity="{ai:.3f}">{SCENE_FN[i](t - s, t)}</g>')
    parts.append(floor_band(t))
    parts.append(top_band(t))
    if prev is not None and ao > 0: parts.append(chapter(prev, ao))
    if ai > 0: parts.append(chapter(i, ai))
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
        outdir = os.environ.get('STILLDIR', HERE)
        os.makedirs(outdir, exist_ok=True)
        for tt in [float(x) for x in sys.argv[2:]]:
            subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', os.path.join(outdir, f'still_{tt:05.2f}.png')], input=frame_svg(tt).encode(), check=True)
        sys.exit()
    os.makedirs(FRAMEDIR, exist_ok=True)
    N = int(round(DUR * FPS))
    with Pool(os.cpu_count() or 4) as pool:
        for k, _ in enumerate(pool.imap_unordered(render, range(N), chunksize=8)):
            if k % 150 == 0: print(k, '/', N, flush=True)
    print('done', N)
