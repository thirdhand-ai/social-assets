#!/usr/bin/env python3
"""Third Hand AI reel: "Nobody watered them." (garden through the seasons).
One customer is a seed. No follow-up and it dries up; automatic follow-ups water it into a regular.
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts: made by fonts.py."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont
from people import figure

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()

INK = '#1E2B22'; WHITE = '#FFFFFF'; GREEN = '#1A845C'; GREEND = '#126645'; BLUE = '#2A73D9'
LEAF = '#58B24A'; LEAFD = '#3A8A34'; LEAFL = '#8ED36F'; DRY = '#B59A4A'; DRYD = '#8C7432'; BROWN = '#9A6B3C'
SOIL = '#6B4A2E'; SOILD = '#4E3420'; WOOD = '#C08552'; WOODD = '#8E5B30'; WOODL = '#D9A46F'
KRAFT = '#F5E6C8'; PAPER = '#FFF8EA'; TOMATO = '#E5484D'; RED = '#C8322F'; SUN = '#FFC93C'; SUND = '#F29F05'
PINK = '#FF8FB1'; LILAC = '#B79CFF'; ORANGE = '#F28C28'; YEL = '#FFE066'; WATER = '#5DB7F0'

SCENES = [(0.0, 3.0), (3.0, 6.2), (6.2, 9.6), (9.6, 12.8), (12.8, 17.4), (17.4, 20.6), (20.6, 24.0)]
DUR = SCENES[-1][1]
FADE = 0.35

SKY = [('#9ED8FF', '#E9F7FF'), ('#A9DCFF', '#ECF8FF'), ('#FFC874', '#FFF0CF'), ('#F4B183', '#FCE4D2'),
       ('#B6E0F7', '#EEF9F1'), ('#86CCFB', '#E2F5FF')]
LAWN = ['#86C766', '#8BCB6A', '#C3BE66', '#B4A65C', '#86C766', '#74BF57']
TAGS = ['GARDEN TIP', 'SPRING', 'SUMMER', 'FALL', 'THE FIX', 'FULL BLOOM']
BED = ['mixed', 'sprout', 'dry', 'fall', 'drip', 'bloom', 'bloom']

_fonts = {}
def tw(text, font, size):
    key = (font, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONTDIR + font + '.ttf', size)
    return _fonts[key].getlength(text)

def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def inout(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, k): return a + (b - a) * k
def pop(lt, at, dur=0.35): return ease((lt - at) / dur)
def back(x):
    x = clamp(x); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def mix(c1, c2, k):
    a = [int(c1[i:i+2], 16) for i in (1, 3, 5)]; b = [int(c2[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(lerp(a[j], b[j], clamp(k))) for j in range(3))
def pingpong(t, lo, hi, speed, ph=0.0):
    span = hi - lo; d = (t * speed + ph) % (2 * span)
    return (lo + d, 1) if d < span else (hi - (d - span), -1)

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'

def fit(text, font, size, maxw):
    w = tw(text, font, size)
    assert w <= maxw, (text, w, maxw)
    return w

# ---------------- icons ----------------
def star_pts(cx, cy, R, r=None, rot=-90):
    r = r or R * 0.45
    pts = []
    for k in range(10):
        a = math.radians(rot + k * 36); rr = R if k % 2 == 0 else r
        pts.append(f'{cx + rr*math.cos(a):.1f},{cy + rr*math.sin(a):.1f}')
    return ' '.join(pts)

def heart(x, y, s, c=TOMATO):
    return (f'<path transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" d="M0,14 C-22,-2 -26,-20 -12,-26 C-4,-29 0,-22 0,-18 C0,-22 4,-29 12,-26 C26,-20 22,-2 0,14 Z" '
            f'fill="{c}" stroke="{INK}" stroke-width="{3/s:.2f}"/>')

# ---------------- top band: sky, sun, clouds, bees, season sign ----------------
def sky(i):
    a, b = SKY[i]
    return (f'<defs><linearGradient id="sk{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>'
            f'<rect x="0" y="0" width="{W}" height="1000" fill="url(#sk{i})"/>')

def sun(t, hot=False, cx=950, cy=112):
    r = 50 + (6 * math.sin(t * 3) if hot else 0)
    col = SUND if hot else SUN
    rays = ''.join(f'<rect x="-7" y="{-r-38:.1f}" width="14" height="26" rx="7" fill="{col}" transform="rotate({a})"/>' for a in range(0, 360, 30))
    face = ('<circle cx="-16" cy="-6" r="5" fill="#7A4A00"/><circle cx="16" cy="-6" r="5" fill="#7A4A00"/>'
            '<path d="M-14,12 Q0,24 14,12" stroke="#7A4A00" stroke-width="5" fill="none" stroke-linecap="round"/>')
    if hot:
        face = ('<path d="M-24,-8 h14 M10,-8 h14" stroke="#7A4A00" stroke-width="5" stroke-linecap="round"/>'
                '<path d="M-12,16 Q0,8 12,16" stroke="#7A4A00" stroke-width="5" fill="none" stroke-linecap="round"/>')
    return (f'<g transform="translate({cx},{cy})"><g transform="rotate({t*24:.1f})">{rays}</g>'
            f'<circle r="{r:.1f}" fill="{col}" stroke="{INK}" stroke-width="5"/>{face}</g>')

def cloud(x, y, s, c=WHITE):
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})" fill="{c}">'
            '<ellipse cx="0" cy="10" rx="90" ry="30"/><circle cx="-38" cy="0" r="34"/><circle cx="12" cy="-16" r="44"/><circle cx="52" cy="4" r="30"/></g>')

def clouds(t, op=1.0):
    # clouds drift back and forth between the season sign and the sun (never behind either)
    x1, _ = pingpong(t, 500, 640, 22)
    x2, _ = pingpong(t, 560, 760, 16, 120)
    return f'<g opacity="{op}">' + cloud(x1, 78, 0.62) + cloud(x2, 140, 0.45) + '</g>'

def bee(x, y, s, t, ph=0, flip=1):
    wing = 0.55 + 0.45 * abs(math.sin(t * 40 + ph))
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s*flip:.3f},{s:.3f})">'
            f'<ellipse cx="-4" cy="-18" rx="13" ry="{16*wing:.1f}" fill="#E8F6FF" stroke="{INK}" stroke-width="3" opacity="0.95"/>'
            f'<ellipse cx="8" cy="-18" rx="11" ry="{14*wing:.1f}" fill="#E8F6FF" stroke="{INK}" stroke-width="3" opacity="0.95"/>'
            f'<ellipse cx="0" cy="0" rx="24" ry="17" fill="{SUN}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M-6,-15 V15 M6,-15 V15" stroke="{INK}" stroke-width="6"/>'
            f'<circle cx="16" cy="-3" r="3.5" fill="{INK}"/><path d="M-24,0 L-32,0" stroke="{INK}" stroke-width="4" stroke-linecap="round"/></g>')

def bees(t, zone=(70, 840, 215, 252), n=2):
    """bees wander inside a free band of the sky"""
    x0, x1, y0, y1 = zone
    out = []
    for k in range(n):
        x, d = pingpong(t, x0 + 40, x1 - 40, 150 + 40 * k, k * 400)
        y = (y0 + y1) / 2 + (y1 - y0) / 2 * 0.8 * math.sin(t * 3.2 + k * 2)
        out.append(bee(x, y, 0.9, t, k, d))
    return ''.join(out)

def butterfly(x, y, s, t, c=PINK, ph=0):
    f = 0.35 + 0.65 * abs(math.sin(t * 9 + ph))
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
            f'<g transform="scale({f:.3f},1)"><path d="M0,0 C-30,-40 -56,-20 -40,2 C-54,20 -26,34 0,6 Z" fill="{c}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M0,0 C30,-40 56,-20 40,2 C54,20 26,34 0,6 Z" fill="{c}" stroke="{INK}" stroke-width="4"/></g>'
            f'<rect x="-4" y="-16" width="8" height="32" rx="4" fill="{INK}"/></g>')

def season_sign(tag, lt):
    size = 50
    w = tw(tag, 'GChewy', size) + 110
    k = back((lt - 0.05) / 0.5)
    x0, y0, h = 40, 40, 90
    leaf = (f'<g transform="translate({x0+46},{y0+h/2})"><path d="M0,14 C-4,-4 -18,-12 -22,-18 C-6,-20 2,-8 0,14 Z" fill="{LEAF}" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M0,14 C4,-4 18,-14 24,-20 C6,-22 -2,-8 0,14 Z" fill="{LEAFL}" stroke="{INK}" stroke-width="3"/></g>')
    return (f'<g transform="translate({x0},{y0+h/2}) scale({k:.3f}) translate({-x0},{-(y0+h/2)})">'
            f'<rect x="{x0}" y="{y0}" width="{w:.0f}" height="{h}" rx="18" fill="{WOOD}" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M{x0+18},{y0+30} H{x0+w-18:.0f} M{x0+18},{y0+62} H{x0+w*0.6:.0f}" stroke="{WOODD}" stroke-width="3" opacity="0.5"/>'
            + leaf + T(f'{x0+82}', f'{y0+h/2+18}', esc(tag), 'GChewy', size, WHITE, 'start', f'stroke="{INK}" stroke-width="6" paint-order="stroke"')
            + '</g>')

# ---------------- middle: fence and lawn ----------------
def fence(y=770, h=190, c=WHITE):
    out = [f'<rect x="0" y="{y+44}" width="{W}" height="20" fill="{c}" stroke="{INK}" stroke-width="4"/>',
           f'<rect x="0" y="{y+h-70}" width="{W}" height="20" fill="{c}" stroke="{INK}" stroke-width="4"/>']
    for x in range(10, W, 76):
        out.append(f'<path d="M{x},{y+h} V{y+22} L{x+26},{y} L{x+52},{y+22} V{y+h} Z" fill="{c}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    return ''.join(out)

def lawn(i, y=940):
    c = LAWN[i]
    tufts = ''.join(f'<path d="M{x},{yy} l8,-18 l6,16 l7,-14 l5,16" stroke="{mix(c, "#2E6B2A", 0.45)}" stroke-width="4" fill="none" stroke-linejoin="round" stroke-linecap="round"/>'
                    for x, yy in ((80, 1030), (330, 1080), (610, 1010), (900, 1060), (180, 1180), (980, 1190), (470, 1300), (780, 1290)))
    return f'<rect x="0" y="{y}" width="{W}" height="{1550-y}" fill="{c}"/>' + tufts

def mound(x, base, w=150, dry=0.0):
    c = mix(SOIL, '#A88257', dry)
    out = f'<path d="M{x-w/2},{base+6} Q{x},{base-34} {x+w/2},{base+6} Z" fill="{c}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
    if dry > 0.3:
        out += (f'<path d="M{x-30},{base-6} l10,-6 l8,6 M{x+10},{base-10} l10,6 l10,-4 M{x-50},{base+2} l10,-4" '
                f'stroke="{SOILD}" stroke-width="3" fill="none" opacity="{clamp((dry-0.3)/0.4):.2f}"/>')
    return out

# ---------------- plants (customers) ----------------
def leafshape(x, y, ang, L, c, cd):
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({ang:.1f})">'
            f'<path d="M0,0 C{L*0.3:.1f},{-L*0.36:.1f} {L*0.8:.1f},{-L*0.32:.1f} {L:.1f},0 C{L*0.8:.1f},{L*0.3:.1f} {L*0.3:.1f},{L*0.3:.1f} 0,0 Z" fill="{c}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M4,0 L{L*0.8:.1f},0" stroke="{cd}" stroke-width="3"/></g>')

def face(x, y, s, mood):
    out = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">']
    if mood == 'sad':
        out.append(f'<path d="M-16,-5 L-6,-10 M16,-5 L6,-10" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>'
                   f'<circle cx="-11" cy="2" r="4.5" fill="{INK}"/><circle cx="11" cy="2" r="4.5" fill="{INK}"/>'
                   f'<path d="M-8,18 Q0,10 8,18" stroke="{INK}" stroke-width="4" fill="none" stroke-linecap="round"/>')
    elif mood == 'sleep':
        out.append(f'<path d="M-16,0 Q-11,4 -6,0 M6,0 Q11,4 16,0" stroke="{INK}" stroke-width="4" fill="none" stroke-linecap="round"/>'
                   f'<path d="M-6,16 h12" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    else:
        out.append(f'<circle cx="-11" cy="0" r="4.5" fill="{INK}"/><circle cx="11" cy="0" r="4.5" fill="{INK}"/>'
                   f'<path d="M-9,10 Q0,20 9,10" stroke="{INK}" stroke-width="4" fill="none" stroke-linecap="round"/>'
                   f'<ellipse cx="-18" cy="9" rx="5" ry="3" fill="{TOMATO}" opacity="0.4"/><ellipse cx="18" cy="9" rx="5" ry="3" fill="{TOMATO}" opacity="0.4"/>')
    out.append('</g>')
    return ''.join(out)

def sprout(x, base, s, t, health=1.0, grow=1.0, ph=0.0):
    """a seedling with a little face. health 1 = green and upright, 0 = brown and drooped."""
    if grow <= 0.01: return ''
    h = 170 * s * grow
    droop = 1 - health
    sway = 4 * math.sin(t * 2.2 + ph) * health
    tipx = x + sway + 70 * s * droop * grow
    tipy = base - h + 60 * s * droop * grow
    c = mix(LEAF, DRY, droop * 1.15); cd = mix(LEAFD, DRYD, droop)
    cx_, cy_ = x + sway * 0.4, base - h * 0.55
    out = [f'<path d="M{x},{base} Q{cx_:.1f},{cy_:.1f} {tipx:.1f},{tipy:.1f}" stroke="{cd}" stroke-width="{12*s:.1f}" fill="none" stroke-linecap="round"/>']
    la = -150 + 70 * droop; ra = -30 - 70 * droop
    out.append(leafshape(tipx, tipy, la, 86 * s * grow, c, cd))
    out.append(leafshape(tipx, tipy, ra, 86 * s * grow, c, cd))
    br = 30 * s * grow
    out.append(f'<circle cx="{tipx:.1f}" cy="{tipy:.1f}" r="{br:.1f}" fill="{mix(LEAFL, "#D8C27A", droop)}" stroke="{INK}" stroke-width="4"/>')
    mood = 'happy' if health > 0.62 else ('sad' if health > 0.12 else 'sleep')
    if grow > 0.6:
        out.append(face(tipx, tipy, s * grow * 0.95, mood))
    return ''.join(out)

def flower(x, y, r, c, t, ph=0, center=SUN):
    rot = 8 * math.sin(t * 1.6 + ph)
    pet = ''.join(f'<ellipse cx="0" cy="{-r*0.9:.1f}" rx="{r*0.48:.1f}" ry="{r*0.72:.1f}" fill="{c}" stroke="{INK}" stroke-width="3.5" transform="rotate({a})"/>' for a in range(0, 360, 60))
    return f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f})">{pet}<circle r="{r*0.55:.1f}" fill="{center}" stroke="{INK}" stroke-width="3.5"/></g>'

def bloom_plant(x, base, h, t, grow=1.0, faces=True):
    """the customer grown into a regular: tall stem, leaves, three flowers."""
    hh = h * grow
    sway = 5 * math.sin(t * 1.5)
    top = (x + sway, base - hh)
    out = [f'<path d="M{x},{base} C{x-20},{base-hh*0.35:.1f} {x+24+sway:.1f},{base-hh*0.7:.1f} {top[0]:.1f},{top[1]:.1f}" stroke="{LEAFD}" stroke-width="14" fill="none" stroke-linecap="round"/>']
    for k, (fy, side) in enumerate(((0.22, -1), (0.38, 1), (0.55, -1), (0.7, 1))):
        if grow * h * fy < 30: continue
        lx = x + sway * fy + (4 if side > 0 else -4); ly = base - hh * fy
        out.append(leafshape(lx, ly, (-160 if side < 0 else -20) + 6 * math.sin(t * 2 + k), 92 * min(1, grow + 0.2), LEAF, LEAFD))
    if grow > 0.55:
        k = clamp((grow - 0.55) / 0.45)
        bx1 = (x - 70 + sway * 0.8, base - hh * 0.8); bx2 = (x + 76 + sway * 0.8, base - hh * 0.86)
        out.append(f'<path d="M{x+sway*0.75:.1f},{base-hh*0.72:.1f} Q{bx1[0]+10:.1f},{bx1[1]+30:.1f} {bx1[0]:.1f},{bx1[1]:.1f}" stroke="{LEAFD}" stroke-width="9" fill="none" stroke-linecap="round"/>')
        out.append(f'<path d="M{x+sway*0.8:.1f},{base-hh*0.76:.1f} Q{bx2[0]-10:.1f},{bx2[1]+30:.1f} {bx2[0]:.1f},{bx2[1]:.1f}" stroke="{LEAFD}" stroke-width="9" fill="none" stroke-linecap="round"/>')
        out.append(flower(bx1[0], bx1[1], 34 * k, PINK, t, 1))
        out.append(flower(bx2[0], bx2[1], 34 * k, LILAC, t, 2))
        out.append(flower(top[0], top[1], 50 * k, TOMATO, t, 0))
        if faces and k > 0.7:
            out.append(face(top[0], top[1] + 2, 0.95, 'happy'))
    else:
        out.append(f'<circle cx="{top[0]:.1f}" cy="{top[1]:.1f}" r="26" fill="{LEAFL}" stroke="{INK}" stroke-width="4"/>')
        out.append(face(top[0], top[1], 0.8, 'happy'))
    return ''.join(out)

def stake_card(x, y, lines, size=30, fill=WHITE, txt=INK, post_to=None, font='GMontXB'):
    """a plant marker: card on a wooden stake. card sized from the text so it always fits."""
    w = max(tw(l, font, size) for l in lines) + 44
    h = 30 + len(lines) * (size + 8)
    out = ''
    if post_to:
        out += f'<rect x="{x-7}" y="{y}" width="14" height="{post_to-y}" rx="4" fill="{WOOD}" stroke="{INK}" stroke-width="3"/>'
    out += f'<rect x="{x-w/2:.1f}" y="{y-h:.1f}" width="{w:.1f}" height="{h}" rx="12" fill="{fill}" stroke="{INK}" stroke-width="4"/>'
    for i, l in enumerate(lines):
        out += T(f'{x:.1f}', f'{y-h+15+size*0.86+i*(size+8):.1f}', esc(l), font, size, txt)
    return out, w, h

# ---------------- bottom: raised garden bed (always moving) ----------------
RNG = random.Random(5)
BLADES = [(RNG.uniform(0, W), RNG.uniform(48, 92), RNG.uniform(0, 6), RNG.choice(('#4E9A3A', '#5DAF45', '#3F8A32'))) for _ in range(90)]
SOILDOTS = [(RNG.uniform(20, W - 20), RNG.uniform(1590, 1690), RNG.uniform(3, 7)) for _ in range(60)]
LEAVES_FALL = [(RNG.uniform(60, 1020), RNG.uniform(0, 1), RNG.choice((ORANGE, '#D9480F', SUN, BROWN)), RNG.uniform(0, 6)) for _ in range(14)]

def ladybug(x, y, s, d, t):
    leg = 5 * math.sin(t * 16)
    legs = ''.join(f'<path d="M{dx},0 l{-8 if k%2 else 8},{14+leg*(1 if k%2 else -1):.1f}" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>' for k, dx in enumerate((-12, 0, 12)))
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s*d:.3f},{s:.3f})">{legs}'
            f'<circle cx="26" cy="-6" r="12" fill="{INK}"/>'
            f'<ellipse cx="0" cy="-8" rx="28" ry="22" fill="{TOMATO}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M0,-30 V14" stroke="{INK}" stroke-width="3"/>'
            f'<circle cx="-12" cy="-14" r="5" fill="{INK}"/><circle cx="12" cy="-2" r="5" fill="{INK}"/><circle cx="-8" cy="4" r="4" fill="{INK}"/><circle cx="14" cy="-18" r="4" fill="{INK}"/></g>')

def snail(x, y, s, d, t):
    stretch = 1 + 0.08 * math.sin(t * 4)
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s*d:.3f},{s:.3f})">'
            f'<path d="M-40,0 Q-46,-14 -30,-16 L{36*stretch:.1f},-14 Q{50*stretch:.1f},-14 {50*stretch:.1f},-30 L{56*stretch:.1f},-48 M{44*stretch:.1f},-28 L{44*stretch:.1f},-50" stroke="{INK}" stroke-width="4" fill="#F2C9A0" stroke-linecap="round"/>'
            f'<path d="M-40,0 L{50*stretch:.1f},0 Q{56*stretch:.1f},-8 {50*stretch:.1f},-16 L-30,-16 Z" fill="#F2C9A0" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="{56*stretch:.1f}" cy="-50" r="4" fill="{INK}"/><circle cx="{44*stretch:.1f}" cy="-52" r="4" fill="{INK}"/>'
            f'<circle cx="0" cy="-34" r="28" fill="#C07A4A" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M0,-34 m-14,0 a14,14 0 1 1 14,14 a8,8 0 1 1 -8,-8" stroke="{INK}" stroke-width="3.5" fill="none"/></g>')

def bed_plant(kind, x, t, k):
    base = 1690
    ph = k * 0.9
    if kind == 'mixed':
        if k % 2 == 0:  # lettuce
            sq = 1 + 0.06 * math.sin(t * 3 + ph)
            return (f'<g transform="translate({x:.1f},{base}) scale({sq:.3f},{2-sq:.3f})">'
                    f'<path d="M-34,0 C-46,-30 -20,-56 0,-40 C20,-56 46,-30 34,0 Z" fill="{LEAFL}" stroke="{INK}" stroke-width="4"/>'
                    f'<path d="M-18,0 C-24,-24 -6,-34 0,-22 C6,-34 24,-24 18,0" fill="{LEAF}" stroke="{INK}" stroke-width="4"/></g>')
        rot = 7 * math.sin(t * 2.6 + ph)  # carrot top
        fr = ''.join(f'<path d="M0,0 Q{a*0.4:.1f},-40 {a:.1f},-78" stroke="{LEAFD}" stroke-width="6" fill="none" stroke-linecap="round"/>' for a in (-26, -8, 10, 26))
        return (f'<g transform="translate({x:.1f},{base}) rotate({rot:.1f})">{fr}'
                f'<path d="M-14,4 L14,4 L6,-10 L-6,-10 Z" fill="{ORANGE}" stroke="{INK}" stroke-width="3"/></g>')
    if kind in ('sprout', 'drip'):
        return sprout(x, base, 0.42, t * 1.3, 1.0, 1.0, ph)
    if kind == 'dry':
        return sprout(x, base, 0.42, t, 0.25 + 0.06 * math.sin(t * 2 + ph), 1.0, ph)
    if kind == 'fall':
        return sprout(x, base, 0.42, t, 0.05, 1.0, ph)
    if kind == 'bloom':
        sway = 6 * math.sin(t * 2 + ph)
        c = (PINK, LILAC, SUN, TOMATO, ORANGE)[k % 5]
        return (f'<path d="M{x:.1f},{base} Q{x-4:.1f},{base-40} {x+sway:.1f},{base-78}" stroke="{LEAFD}" stroke-width="7" fill="none" stroke-linecap="round"/>'
                + leafshape(x, base - 26, -160 + sway, 34, LEAF, LEAFD) + leafshape(x, base - 34, -20 + sway, 34, LEAF, LEAFD)
                + flower(x + sway, base - 82, 20, c, t, ph, YEL if c == SUN else SUN))
    return ''

def bed(t, kind):
    g = []
    g.append(f'<rect x="0" y="1550" width="{W}" height="22" fill="{WOODD}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<rect x="0" y="1572" width="{W}" height="140" fill="{SOIL}"/>')
    g.append(''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{SOILD}"/>' for x, y, r in SOILDOTS))
    if kind == 'dry':
        g.append(''.join(f'<path d="M{x},1650 l14,-10 l10,12 l16,-8" stroke="#3A2616" stroke-width="3" fill="none"/>' for x in range(60, 1040, 160)))
    if kind == 'drip':
        g.append(f'<path d="M0,1596 H{W}" stroke="#2F5D3A" stroke-width="10"/>')
        for k, x in enumerate(range(118, 1000, 120)):
            ph = (t * 0.9 + k * 0.37) % 1
            g.append(f'<rect x="{x-6}" y="1590" width="12" height="14" rx="3" fill="#2F5D3A"/>')
            g.append(f'<path transform="translate({x},{1612 + ph*70:.1f})" d="M0,-10 C6,-2 8,4 0,8 C-8,4 -6,-2 0,-10 Z" fill="{WATER}" stroke="{INK}" stroke-width="2.5" opacity="{1-ph*0.6:.2f}"/>')
    xs = list(range(80, 1010, 85))
    for k, x in enumerate(xs):
        if kind == 'drip' and k % 2 == 1:
            g.append(bed_plant('sprout', x + 22, t, k))
        else:
            g.append(bed_plant(kind, x + (22 if kind == 'drip' else 0), t, k))
    if kind == 'fall':
        for k, (x, ph, c, rph) in enumerate(LEAVES_FALL[:8]):
            dx = 10 * math.sin(t * 1.4 + rph)
            g.append(f'<ellipse cx="{x + dx:.1f}" cy="{1680 - (k%3)*8}" rx="16" ry="8" fill="{c}" stroke="{INK}" stroke-width="3" transform="rotate({20*math.sin(t*1.4+rph):.1f},{x+dx:.1f},{1680-(k%3)*8})"/>')
    # worm peeking out of the soil, between plants
    wp = max(0.0, math.sin(t * 1.7))
    wx = 980 if kind != 'drip' else 950
    wx = 1036 if kind == 'drip' else wx
    if wp > 0.05:
        g.append(f'<g transform="translate({wx},1700)"><clipPath id="wc"><rect x="-30" y="-80" width="60" height="78"/></clipPath><g clip-path="url(#wc)">'
                 f'<rect x="-11" y="{-60*wp:.1f}" width="22" height="70" rx="11" fill="#E89A9A" stroke="{INK}" stroke-width="3"/>'
                 f'<circle cx="-4" cy="{-60*wp+12:.1f}" r="3" fill="{INK}"/><circle cx="5" cy="{-60*wp+12:.1f}" r="3" fill="{INK}"/></g></g>')
    # front plank with a ladybug walking on its face
    g.append(f'<rect x="0" y="1706" width="{W}" height="104" fill="{WOOD}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<path d="M0,1740 C200,1734 400,1748 640,1738 S960,1744 {W},1736 M0,1778 C260,1784 520,1770 760,1780 S980,1774 {W},1780" stroke="{WOODD}" stroke-width="3" fill="none" opacity="0.6"/>')
    for x in range(40, W, 250):
        g.append(f'<circle cx="{x}" cy="1726" r="5" fill="{WOODD}"/><circle cx="{x}" cy="1790" r="5" fill="{WOODD}"/>')
    lx, ld = pingpong(t, 110, 970, 70, 300)
    g.append(ladybug(lx, 1768, 0.9, ld, t))
    # grass strip with a snail
    g.append(f'<rect x="0" y="1810" width="{W}" height="110" fill="#6DB456"/>')
    blades = []
    for x, hgt, ph, c in BLADES:
        sw = 9 * math.sin(t * 2.4 + ph + x * 0.01)
        blades.append(f'<path d="M{x-6:.1f},1920 Q{x+sw*0.3:.1f},{1920-hgt*0.6:.1f} {x+sw:.1f},{1920-hgt:.1f} Q{x+3+sw*0.3:.1f},{1920-hgt*0.6:.1f} {x+6:.1f},1920 Z" fill="{c}"/>')
    g.append(''.join(blades[:45]))
    sx, sd = pingpong(t, 140, 940, 34, 700)
    g.append(snail(sx, 1886, 0.8, sd, t))
    g.append(''.join(blades[45:]))
    return ''.join(g)

# ---------------- caption: a seed-packet label ----------------
CAP_SIZE = 50
def caption(lines, lt):
    size = CAP_SIZE; lh = 64
    for ln in lines:
        wl = sum(tw(s, 'GMontXB', size) for s, _ in ln)
        assert wl <= 850, (ln, wl)
    bh = 76 + lh * len(lines)
    o = ease((lt - 0.12) / 0.45)
    bx, bw = 70, 940
    y0 = 1330 + (196 - bh) / 2 + 30 * (1 - o)
    txt = []
    for i, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{RED if hl else INK}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 72 + i*lh:.1f}" font-family="GMontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    dots = ''.join(f'<ellipse cx="{x}" cy="{y0+16:.1f}" rx="7" ry="4" fill="#E2C68E"/>' for x in range(130, 960, 60))
    return (f'<g opacity="{o:.2f}"><rect x="{bx+8}" y="{y0+12:.1f}" width="{bw}" height="{bh}" rx="26" fill="#2E3B22" opacity="0.25"/>'
            f'<rect x="{bx}" y="{y0:.1f}" width="{bw}" height="{bh}" rx="26" fill="{KRAFT}" stroke="{INK}" stroke-width="6"/>'
            + dots + ''.join(txt) + '</g>')

def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

CAPTIONS = [
    ['Short answer:', '*nobody watered them.*'],
    ['Great work, happy customer.', '*A new seed is planted.*'],
    ['Then... *no follow-up.*', 'No thank-you. No check-in.'],
    ['Next time they need you,', '*they book someone else.*'],
    ['The fix: *automatic follow-ups*', 'that water every customer.'],
    ['They come back as regulars,', '*and bring their friends.*'],
]

# ---------------- scenes ----------------
GARDENER = dict(skin='#B9785A', hair='#3B2416', hairstyle='hat', outfit='apron', tee='#F4E9D8', apron=GREEN,
                trousers='#7A6A55', shoes='#6B4423', hat='#E8C77A', band=TOMATO, can=BLUE)

def seed_packet(cx, top, t, lt):
    w, h = 470, 560
    rot = 1.6 * math.sin(t * 1.3)
    k = 0.85 + 0.15 * ease(lt / 0.5)
    x0 = cx - w / 2
    g = [f'<g transform="translate({cx},{top+h}) rotate({rot:.2f}) scale({k:.3f}) translate({-cx},{-(top+h)})">']
    g.append(f'<rect x="{x0+12}" y="{top+16}" width="{w}" height="{h}" rx="16" fill="#2E3B22" opacity="0.22"/>')
    g.append(f'<rect x="{x0}" y="{top}" width="{w}" height="{h}" rx="16" fill="{PAPER}" stroke="{INK}" stroke-width="6"/>')
    zz = ' '.join(f'{x0 + 10 + i*15:.1f},{top + (22 if i % 2 else 10)}' for i in range(31))
    g.append(f'<polyline points="{zz}" fill="none" stroke="{INK}" stroke-width="3" opacity="0.5"/>')
    g.append(f'<rect x="{x0+24}" y="{top+40}" width="{w-48}" height="70" rx="12" fill="{GREEN}"/>')
    fit('SEEDS FOR', 'GMontXB', 36, w - 80)
    g.append(T(cx, top + 88, 'SEEDS FOR', 'GMontXB', 36, WHITE, extra='letter-spacing="3"'))
    fit('REGULARS', 'GChewy', 92, w - 50)
    g.append(T(cx, top + 196, 'REGULARS', 'GChewy', 92, RED))
    # illustration window, clipped
    wx, wy, ww, wh = x0 + 34, top + 226, w - 68, 230
    g.append(f'<clipPath id="pw"><rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="14"/></clipPath>')
    g.append(f'<g clip-path="url(#pw)"><rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" fill="#DFF3FF"/>'
             f'<rect x="{wx}" y="{wy+wh-48}" width="{ww}" height="48" fill="{SOIL}"/>'
             + bloom_plant(cx, wy + wh - 40, 170, t, 1.0, faces=True).replace('stroke-width="14"', 'stroke-width="10"')
             + '</g>')
    g.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="14" fill="none" stroke="{INK}" stroke-width="4"/>')
    fit('Just add water.', 'GHand', 50, w - 60)
    g.append(T(cx, top + 520, 'Just add water.', 'GHand', 50, INK))
    g.append('</g>')
    return ''.join(g)

def watering_can(x, y, s, rot=0, c=BLUE):
    cd = '#1D56A8'
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({s:.3f})">'
            f'<path d="M-50,-10 L50,-10 L44,80 Q0,92 -44,80 Z" fill="{c}" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M44,20 L120,-40 L130,-28 L50,48 Z" fill="{c}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
            f'<ellipse cx="128" cy="-36" rx="12" ry="18" fill="{cd}" stroke="{INK}" stroke-width="4" transform="rotate(-38,128,-36)"/>'
            f'<path d="M-50,4 Q-92,30 -46,68" stroke="{INK}" stroke-width="9" fill="none"/>'
            f'<path d="M-30,-10 Q0,-46 30,-10" stroke="{INK}" stroke-width="9" fill="none"/>'
            f'<rect x="-50" y="20" width="94" height="14" fill="{cd}"/></g>')

def scene1(lt, t):
    g = [bees(t)]
    k = [pop(lt, 0.0 + 0.12 * i, 0.4) for i in range(3)]
    for i, (s, y) in enumerate((('Why don\'t', 372), ('customers', 490), ('come back?', 608))):
        fit(s, 'GChewy', 124, 980)
        g.append(f'<g opacity="{k[i]:.2f}" transform="translate(0,{24*(1-k[i]):.1f})">' + T(540, y, esc(s), 'GChewy', 124, WHITE if i < 2 else YEL,
                 extra=f'stroke="{INK}" stroke-width="12" stroke-linejoin="round" paint-order="stroke"') + '</g>')
    g.append(fence())
    g.append(lawn(0))
    g.append(f'<g opacity="{ease((lt-0.3)/0.4):.2f}">' + seed_packet(540, 700, t, lt - 0.3) + '</g>')
    g.append(watering_can(150, 1180, 0.8, 4 * math.sin(t * 2)))
    g.append(sprout(930, 1262, 0.6, t, 1.0, 1.0, 1.0))
    g.append(caption([cap(s) for s in CAPTIONS[0]], lt))
    return ''.join(g)

def bubble(x0, y0, text, size, fill, txt, tail='left', tx=None):
    w = tw(text, 'GMontXB', size) + 56; h = size + 44
    tx = tx if tx is not None else x0 + 40
    tailp = (f'<path d="M{tx-16},{y0+h-3} L{tx-28},{y0+h+30} L{tx+20},{y0+h-3} Z" fill="{fill}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
             f'<path d="M{tx-14},{y0+h-6} L{tx+16},{y0+h-6}" stroke="{fill}" stroke-width="8"/>')
    return (f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{fill}" stroke="{INK}" stroke-width="5"/>' + tailp
            + T(f'{x0+w/2:.1f}', f'{y0+h/2+size*0.35:.1f}', esc(text), 'GMontXB', size, txt)), w

def scene2(lt, t):
    g = [bees(t), fence(), lawn(1)]
    g.append(figure(270, 1272, 1.0, GARDENER, 'wave', t, 'happy'))
    k = pop(lt, 0.5, 0.4)
    b, bw = bubble(370, 560, 'Thanks! See you!', 44, WHITE, INK, tx=400)
    g.append(f'<g opacity="{k:.2f}" transform="translate(370,650) scale({0.8+0.2*k:.3f}) translate(-370,-650)">{b}</g>')
    assert 370 + bw < 1040
    g.append(mound(700, 1262, 170))
    gk = back((lt - 0.4) / 0.7)
    g.append(sprout(700, 1248, 0.95, t, 1.0, gk))
    if 0.4 < lt < 1.2:  # dirt flying as it pops up
        p = (lt - 0.4) / 0.8
        for j in range(6):
            a = math.radians(-160 + j * 28)
            g.append(f'<circle cx="{700 + math.cos(a)*90*p:.1f}" cy="{1220 + math.sin(a)*70*p + 120*p*p:.1f}" r="7" fill="{SOIL}" opacity="{1-p:.2f}"/>')
    card, w, h = stake_card(915, 1080, ['NEW', 'CUSTOMER'], 32, WHITE, INK, post_to=1258)
    sk = pop(lt, 0.9, 0.35)
    g.append(f'<g opacity="{sk:.2f}">{card}</g>')
    g.append(caption([cap(s) for s in CAPTIONS[1]], lt))
    return ''.join(g)

def scene3(lt, t):
    g = [bees(t, n=1), fence(), lawn(2)]
    health = 1 - inout((lt - 0.3) / 2.6) * 0.85
    g.append(mound(540, 1262, 170, 1 - health))
    g.append(sprout(540, 1248, 0.95, t, health, 1.0))
    # watering can left out, gathering dust (snoozing)
    g.append(watering_can(190, 1196, 0.85, -8))
    for j in range(3):
        p = ((lt * 0.6 + j / 3) % 1)
        zx = 250 + 30 * j + 18 * math.sin(p * 6); zy = 1090 - 100 * p
        g.append(T(f'{zx:.1f}', f'{zy:.1f}', 'z', 'GChewy', 40 + 8 * j, '#5A6B8C', extra=f'opacity="{math.sin(p*math.pi):.2f}"'))
    # calendar on a stake: weeks flip by
    weeks = ['WEEK 2', 'WEEK 6', 'WEEK 12']
    idx = 0 if lt < 1.0 else (1 if lt < 1.9 else 2)
    cx, cy, cw, ch = 860, 880, 300, 230
    g.append(f'<rect x="{cx-7}" y="{cy+ch-10}" width="14" height="{1262-cy-ch+10}" rx="4" fill="{WOOD}" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<rect x="{cx-cw/2}" y="{cy}" width="{cw}" height="{ch}" rx="16" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<path d="M{cx-cw/2+3},{cy+64} V{cy+16} Q{cx-cw/2+3},{cy+3} {cx-cw/2+16},{cy+3} H{cx+cw/2-16} Q{cx+cw/2-3},{cy+3} {cx+cw/2-3},{cy+16} V{cy+64} Z" fill="{TOMATO}"/>')
    g.append(f'<path d="M{cx-cw/2},{cy+64} H{cx+cw/2}" stroke="{INK}" stroke-width="4"/>')
    for dx in (-80, 80):
        g.append(f'<circle cx="{cx+dx}" cy="{cy+32}" r="9" fill="{WHITE}" stroke="{INK}" stroke-width="3"/>')
    fl = (lt - [0, 1.0, 1.9][idx]) / 0.25
    sc = clamp(fl, 0.2, 1)
    for wtxt in weeks: fit(wtxt, 'GChewy', 70, cw - 30)
    g.append(f'<g transform="translate({cx},{cy+140}) scale(1,{sc:.2f})">' + T(0, 24, weeks[idx], 'GChewy', 70, INK) + '</g>')
    fit('since the visit', 'GMontBold', 30, cw - 24)
    g.append(T(cx, cy + 205, 'since the visit', 'GMontBold', 30, '#4A4A4A'))
    g.append(caption([cap(s) for s in CAPTIONS[2]], lt))
    return ''.join(g)

def fluff(x, y, s, rot):
    rays = ''.join(f'<path d="M0,0 L{20*math.cos(math.radians(a)):.1f},{-20*math.sin(math.radians(a)):.1f}" stroke="{INK}" stroke-width="2.5"/>'
                   f'<circle cx="{20*math.cos(math.radians(a)):.1f}" cy="{-20*math.sin(math.radians(a)):.1f}" r="4" fill="{WHITE}" stroke="{INK}" stroke-width="2"/>' for a in range(20, 170, 25))
    return f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({s:.3f})">{rays}<path d="M0,0 V26" stroke="{INK}" stroke-width="3"/><ellipse cx="0" cy="30" rx="4" ry="7" fill="{BROWN}" stroke="{INK}" stroke-width="2"/></g>'

def scene4(lt, t):
    g = []
    # falling leaves stay in open sky, behind the fence
    for k, (x, ph, c, rph) in enumerate(LEAVES_FALL):
        p = (t * 0.22 + ph) % 1
        y = 300 + 430 * p
        xx = x + 30 * math.sin(t * 2 + rph)
        g.append(f'<ellipse cx="{xx:.1f}" cy="{y:.1f}" rx="16" ry="8" fill="{c}" stroke="{INK}" stroke-width="3" opacity="{min(1, (1-p)*4):.2f}" transform="rotate({40*math.sin(t*3+rph):.1f},{xx:.1f},{y:.1f})"/>')
    g += [bees(t, n=1), fence(), lawn(3)]
    # stepping stones between the two beds
    for j, (sx, sy) in enumerate(((540, 1120), (520, 1190), (548, 1260))):
        g.append(f'<ellipse cx="{sx}" cy="{sy}" rx="44" ry="16" fill="#C9C2B4" stroke="{INK}" stroke-width="3"/>')
    # your bed: dried up
    g.append(mound(300, 1262, 170, 0.8))
    g.append(sprout(300, 1248, 0.9, t, 0.02, 1.0))
    yc, w, h = stake_card(128, 1040, ['YOUR SHOP'], 32, '#EDE6D6', '#6B6255', post_to=1250)
    g.append(yc)
    # someone else's bed: sprinkler on
    g.append(mound(800, 1262, 170))
    oc, w2, h2 = stake_card(905, 1030, ['OTHER SHOP'], 32, WHITE, INK, post_to=1250)
    g.append(oc)
    for j in range(7):
        p = ((t * 0.8 + j / 7) % 1)
        dx = -120 * p; dy = -90 * p + 200 * p * p
        g.append(f'<circle cx="{690 + dx + 260*p:.1f}" cy="{1220 + dy:.1f}" r="6" fill="{WATER}" stroke="{INK}" stroke-width="2" opacity="{1-p*0.7:.2f}"/>')
    g.append(f'<rect x="680" y="1222" width="20" height="40" rx="5" fill="#6C7A89" stroke="{INK}" stroke-width="3"/>')
    # the seed drifts over to the other bed and sprouts there
    fp = inout((lt - 0.4) / 1.6)
    if 0.4 < lt < 2.1:
        fx = lerp(310, 790, fp); fy = 1040 - 240 * math.sin(fp * math.pi) + 150 * fp
        g.append(fluff(fx, fy, 1.4, 12 * math.sin(t * 4)))
    gk = back((lt - 2.0) / 0.6)
    g.append(sprout(790, 1248, 0.85, t, 1.0, gk))
    g.append(caption([cap(s) for s in CAPTIONS[3]], lt))
    return ''.join(g)

def scene5(lt, t):
    g = [bees(t, (70, 840, 205, 232), 1)]
    # chip that says these are example texts
    fit('EXAMPLE TEXTS', 'GMontXB', 32, 400)
    cw = tw('EXAMPLE TEXTS', 'GMontXB', 32) + 50
    g.append(f'<rect x="{540-cw/2:.1f}" y="262" width="{cw:.1f}" height="54" rx="27" fill="{INK}"/>' + T(540, 300, 'EXAMPLE TEXTS', 'GMontXB', 32, WHITE))
    msgs = [('Day 1', 'Thanks for coming in today!'), ('Week 3', "How's everything holding up?"), ('Month 3', 'Time for your next visit!')]
    for j, (lab, m) in enumerate(msgs):
        at = 0.5 + j * 1.0
        k = back((lt - at) / 0.4)
        y0 = 352 + j * 128
        w = tw(m, 'GMontBold', 36) + 60
        x1 = 965; x0 = x1 - w
        assert x0 > 270, (m, x0)
        g.append(f'<g opacity="{clamp(k):.2f}" transform="translate({x1},{y0+48}) scale({0.6+0.4*k:.3f}) translate({-x1},{-(y0+48)})">'
                 f'<rect x="{x0:.1f}" y="{y0}" width="{w:.1f}" height="96" rx="38" fill="{BLUE}" stroke="{INK}" stroke-width="5"/>'
                 + T(f'{x0+w/2:.1f}', f'{y0+61}', esc(m), 'GMontBold', 36, WHITE)
                 + T(118, f'{y0+61}', lab, 'GMontXB', 34, INK, 'start') + '</g>')
    g += [fence(), lawn(4)]
    # timer box on a stake, hose to a dripper over the sprout
    bx, by, bw, bh = 860, 860, 320, 156
    g.append(f'<rect x="{bx-8}" y="{by+bh-6}" width="16" height="{1268-by-bh}" rx="4" fill="{WOOD}" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<path d="M{bx+40},{by+bh} V1294 H470 V1030 H522" stroke="#2F5D3A" stroke-width="12" fill="none" stroke-linejoin="round"/>')
    g.append(f'<rect x="{bx-bw/2}" y="{by}" width="{bw}" height="{bh}" rx="20" fill="{GREEN}" stroke="{INK}" stroke-width="5"/>')
    for s, y in (('AUTO', by + 58), ('FOLLOW-UPS', by + 104)):
        fit(s, "GMontXB", 34, bw - 60)
        g.append(T(bx, y, s, 'GMontXB', 34, WHITE))
    on = (t * 2) % 1 < 0.6
    g.append(f'<circle cx="{bx+bw/2-26}" cy="{by+26}" r="9" fill="{"#7CFC9A" if on else "#2D6B45"}" stroke="{INK}" stroke-width="3"/>')
    g.append(f'<g transform="translate({bx-bw/2+30},{by+28}) rotate({t*120:.1f})"><circle r="14" fill="{WHITE}" stroke="{INK}" stroke-width="3"/><path d="M0,0 V-10" stroke="{INK}" stroke-width="3"/></g>')
    # drops fall onto the sprout's soil
    g.append(f'<rect x="518" y="1020" width="20" height="22" rx="5" fill="#2F5D3A" stroke="{INK}" stroke-width="3"/>')
    for j in range(3):
        p = ((t * 1.1 + j / 3) % 1)
        g.append(f'<path transform="translate(528,{1056 + p*176:.1f})" d="M0,-12 C7,-2 10,5 0,10 C-10,5 -7,-2 0,-12 Z" fill="{WATER}" stroke="{INK}" stroke-width="2.5"/>')
    health = 0.2 + 0.8 * inout((lt - 0.6) / 2.4)
    g.append(mound(650, 1262, 250, 0.6 * (1 - health)))
    g.append(sprout(650, 1248, 0.95, t, health, 1.0))
    g.append(figure(215, 1272, 0.85, GARDENER, 'look', t, 'happy'))
    g.append(caption([cap(s) for s in CAPTIONS[4]], lt))
    return ''.join(g)

def scene6(lt, t):
    g = [bees(t, n=2), fence(), lawn(5)]
    # growth chart ruler
    rx, rtop, rw = 860, 600, 240
    rb = 1262
    g.append(f'<rect x="{rx-rw/2}" y="{rtop}" width="{rw}" height="{rb-rtop}" rx="14" fill="{WOODL}" stroke="{INK}" stroke-width="5"/>')
    for y in range(rtop + 30, rb - 10, 30):
        L = 34 if (y - rtop) % 90 == 0 else 18
        g.append(f'<path d="M{rx-rw/2+5},{y} h{L}" stroke="{INK}" stroke-width="3"/>')
    marks = [('1st visit', 1120, 0.6), ('2nd visit', 950, 1.2), ('REGULAR', 770, 1.9)]
    grow = 0.35 + 0.65 * inout((lt - 0.3) / 1.9)
    plant_h = 540
    topy = 1250 - plant_h * grow
    for lab, y, at in marks:
        fit(lab, 'GMontXB', 32, 172)
        hit = topy <= y + 10
        col = GREEN if hit else '#7A5A3A'
        g.append(T(rx + 20, y + 11, lab, 'GMontXB', 32, col))
        if lab == 'REGULAR' and hit:
            sk = pop(lt, 2.0, 0.4)
            g.append(f'<polygon points="{star_pts(rx, y - 70, 34*sk)}" fill="{SUN}" stroke="{INK}" stroke-width="4" transform="rotate({t*40:.1f},{rx},{y-70})"/>')
    ay = max(topy, rtop + 120)
    g.append(f'<path d="M{rx-rw/2+6},{ay-14:.1f} l28,14 l-28,14 Z" fill="{TOMATO}" stroke="{INK}" stroke-width="3"/>')
    g.append(mound(500, 1262, 190))
    g.append(bloom_plant(500, 1250, plant_h, t, grow))
    # a friend sprouts nearby
    fk = back((lt - 1.4) / 0.6)
    g.append(sprout(668, 1250, 0.6, t, 1.0, fk, 2))
    if fk > 0.5:
        hk = 6 * math.sin(t * 3)
        g.append(heart(668, 1100 + hk, 1.0 * clamp(fk)))
    # butterflies visit the flowers (kept clear of the ruler)
    # open sky above the flowers: clear of the fence, the growth chart, the bees and each other
    bx1 = 300 + 120 * math.sin(t * 0.9); by1 = 380 + 40 * math.sin(t * 1.7)
    bx2 = 560 + 90 * math.sin(t * 1.1 + 2); by2 = 540 + 30 * math.sin(t * 1.4 + 1)
    if grow > 0.7:
        g.append(butterfly(bx1, by1, 0.8, t, PINK))
        g.append(butterfly(bx2, by2, 0.7, t, '#7CC4FF', 1.4))
    g.append(figure(190, 1272, 0.9, GARDENER, 'can', t, 'happy'))
    # water from the can's spout onto the soil
    for j in range(4):
        p = ((t * 1.4 + j / 4) % 1)
        g.append(f'<circle cx="{358 + 40*p:.1f}" cy="{1080 + 170*p*p + 20*p:.1f}" r="6" fill="{WATER}" stroke="{INK}" stroke-width="2"/>')
    g.append(caption([cap(s) for s in CAPTIONS[5]], lt))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = [f'<rect x="0" y="0" width="{W}" height="{H}" fill="{GREEN}"/>']
    # slow sunburst behind everything
    rays = ''.join(f'<polygon points="0,0 {1400*math.cos(math.radians(a-5)):.0f},{1400*math.sin(math.radians(a-5)):.0f} {1400*math.cos(math.radians(a+5)):.0f},{1400*math.sin(math.radians(a+5)):.0f}" fill="#239467"/>' for a in range(0, 360, 20))
    g.append(f'<g transform="translate(540,720) rotate({t*8:.1f})">{rays}</g>')
    g.append(sun(t, False, 960, 118))
    g.append(bees(t, (60, 860, 120, 200), 2))
    k = ease(lt / 0.5)
    lw = 640; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{270 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    for s in ("Let's grow your", 'regulars.'): fit(s, 'GChewy', 108, 980)
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 750, "Let's grow your", 'GChewy', 108, WHITE, extra=f'stroke="{GREEND}" stroke-width="10" paint-order="stroke"')
             + T(540, 870, 'regulars.', 'GChewy', 120, YEL, extra=f'stroke="{GREEND}" stroke-width="10" paint-order="stroke"') + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    fit('Send me a DM', 'GMontXB', 56, 520)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,1030) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-300" y="-64" width="600" height="128" rx="64" fill="#0B3D2A" opacity="0.35" transform="translate(6,10)"/>'
             f'<rect x="-300" y="-64" width="600" height="128" rx="64" fill="{YEL}" stroke="{INK}" stroke-width="6"/>'
             + T(0, 20, 'Send me a DM', 'GMontXB', 56, INK) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1178, 'thirdhandai.com', 'GMontBold', 46, WHITE) + '</g>')
    # lawn strip with the gardener and a full-grown plant, then the bed
    g.append(f'<path d="M0,1290 Q540,1250 {W},1290 V1550 H0 Z" fill="#74BF57"/>')
    g.append(mound(900, 1520, 170))
    g.append(bloom_plant(900, 1508, 270, t, 1.0))
    g.append(figure(180, 1530, 0.62, GARDENER, 'wave', t, 'happy'))
    g.append(butterfly(520 + 60 * math.sin(t * 1.2), 1390 + 25 * math.sin(t * 2), 0.7, t, PINK))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def draw_scene(i, lt, t):
    body = SCENE_FN[i](lt, t)
    if i == 6:
        return body + bed(t, BED[i])
    top = sky(i) + clouds(t) + sun(t, hot=(i == 2))
    return top + body + bed(t, BED[i]) + season_sign(TAGS[i], lt)

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    if i > 0 and a < 1:
        parts.append(draw_scene(i - 1, t - SCENES[i - 1][0], t))
    parts.append(f'<g opacity="{a:.3f}">{draw_scene(i, t - s, t)}</g>')
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    out = os.path.join(FRAMEDIR, f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return n

FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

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
