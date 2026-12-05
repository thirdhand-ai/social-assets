#!/usr/bin/env python3
"""Third Hand AI reel: "Website Rescue" (superhero comic book).
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts: made by fonts.py."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#161616'; YEL = '#FFD23F'; RED = '#E63946'; REDD = '#B3202D'; BLUE = '#2A73D9'; BLUED = '#1B4FA0'
GREEN = '#1A845C'; GREENL = '#2BAA77'; WHITE = '#FFFFFF'; CREAM = '#FFF6DE'; ORANGE = '#F77F00'
PURP = '#6C4AB6'; CYAN = '#4CC9F0'; GREY = '#D9D9D9'

SCENES = [(0.0, 3.37), (3.37, 9.07), (9.07, 13.31), (13.31, 16.24), (16.24, 18.69), (18.69, 24.31), (24.31, 28.36)]
DUR = SCENES[-1][1]
WIPE = 0.38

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
def pop(lt, at, dur=0.3): return ease((lt - at) / dur)
def back(x):
    x = clamp(x); c = 2.2
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{esc(s)}</text>'

def TO(x, y, s, font, size, fill, sw=8, stroke=INK, anchor='middle', shadow=None):
    """Outlined comic lettering: optional drop shadow, ink stroke, then fill."""
    out = []
    if shadow:
        out.append(T(x + shadow, y + shadow, s, font, size, INK, anchor, f'stroke="{INK}" stroke-width="{sw}" stroke-linejoin="round"'))
    out.append(T(x, y, s, font, size, stroke, anchor, f'stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"'))
    out.append(T(x, y, s, font, size, fill, anchor))
    return ''.join(out)

def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

# ---------------------------------------------------------------- shapes
def burst_pts(cx, cy, rx, ry, n, seed, jag=0.62, rot=0):
    rnd = random.Random(seed)
    pts = []
    for i in range(2 * n):
        a = math.radians(rot) + math.pi * i / n
        k = (0.92 + 0.16 * rnd.random()) if i % 2 == 0 else (jag + 0.06 * rnd.random())
        pts.append(f'{cx + rx * k * math.cos(a):.1f},{cy + ry * k * math.sin(a):.1f}')
    return ' '.join(pts)

def sfx(cx, cy, text, size, rx, ry, k, rot=-8, fill=YEL, txt=RED, seed=1, n=14, box=None, avoid=()):
    """Starburst sound effect. The text is checked to sit inside the burst's inner ring."""
    if box or avoid:
        pts = [tuple(map(float, p.split(','))) for p in burst_pts(0, 0, rx, ry, n, seed).split()]
        pts += [tuple(map(float, p.split(','))) for p in burst_pts(8, 10, rx, ry, n, seed).split()]
        a = math.radians(rot)
        wp = [(cx + px * math.cos(a) - py * math.sin(a), cy + px * math.sin(a) + py * math.cos(a)) for px, py in pts]
        if box:
            x0, y0, x1, y1 = box
            for px, py in wp:
                assert x0 + 24 <= px <= x1 - 24 and y0 + 24 <= py <= y1 - 24, ('burst leaves panel', text, round(px), round(py), box)
        for ax0, ay0, ax1, ay1 in avoid:
            for px, py in wp:
                assert not (ax0 - 12 <= px <= ax1 + 12 and ay0 - 12 <= py <= ay1 + 12), ('burst hits object', text, round(px), round(py))
    if k <= 0: return ''
    wt = tw(text, 'CBangers', size)
    inner_x = rx * 0.62
    ex = (wt / 2 + 14) / inner_x; ey = (size * 0.38 + 10) / (ry * 0.62)
    assert ex * ex + ey * ey <= 1.0, (text, wt, rx, ry, ex * ex + ey * ey)
    sc = back(k)
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({rot}) scale({sc:.3f})">'
            f'<polygon points="{burst_pts(8, 10, rx, ry, n, seed)}" fill="{INK}"/>'
            f'<polygon points="{burst_pts(0, 0, rx, ry, n, seed)}" fill="{fill}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>'
            + TO(0, size * 0.36, text, 'CBangers', size, txt, sw=9, shadow=5) + '</g>')

def bubble(cx, cy, lines, size, tail, k=1.0, font='CNeueBold', fill=WHITE, think=False):
    """Speech (or thought) bubble sized from its text; tail points to (tx, ty)."""
    if k <= 0: return ''
    lh = size * 1.12
    wmax = max(tw(l, font, size) for l in lines)
    bw = wmax + size * 2.0; bh = lh * len(lines) + size * 1.25
    tx, ty = tail
    inner = []
    if think:
        dx, dy = tx - cx, ty - cy
        d = math.hypot(dx, dy)
        circ = ''
        for j, (f, r) in enumerate(((0.62, 16), (0.78, 11), (0.9, 7))):
            px, py = cx + dx * f, cy + dy * f
            circ += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r}" fill="{fill}" stroke="{INK}" stroke-width="5"/>'
        # cloud: scalloped ellipse
        pts = []
        nb = 14
        for i in range(nb):
            a = 2 * math.pi * i / nb
            pts.append((cx + bw / 2 * math.cos(a), cy + bh / 2 * math.sin(a)))
        cl_o = ''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{bh*0.26:.1f}" fill="{INK}"/>' for x, y in pts)
        cl_f = ''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{bh*0.26-5:.1f}" fill="{fill}"/>' for x, y in pts)
        body_o = f'<ellipse cx="{cx}" cy="{cy}" rx="{bw/2+3}" ry="{bh/2+3}" fill="{INK}"/>'
        body_f = f'<ellipse cx="{cx}" cy="{cy}" rx="{bw/2-2}" ry="{bh/2-2}" fill="{fill}"/>'
        inner.append(circ + cl_o + body_o + cl_f + body_f)
    else:
        ang = math.atan2(ty - cy, tx - cx)
        bx1 = cx + math.cos(ang + 1.57) * 26; by1 = cy + math.sin(ang + 1.57) * 26
        bx2 = cx + math.cos(ang - 1.57) * 26; by2 = cy + math.sin(ang - 1.57) * 26
        tail_d = f'M{bx1:.1f},{by1:.1f} L{tx:.1f},{ty:.1f} L{bx2:.1f},{by2:.1f} Z'
        el = f'<ellipse cx="{cx}" cy="{cy}" rx="{bw/2:.1f}" ry="{bh/2:.1f}"'
        inner.append(f'<path d="{tail_d}" fill="{INK}" stroke="{INK}" stroke-width="12" stroke-linejoin="round"/>'
                     f'{el} fill="{INK}" stroke="{INK}" stroke-width="12"/>'
                     f'<path d="{tail_d}" fill="{fill}"/>{el} fill="{fill}"/>')
    y0 = cy - lh * (len(lines) - 1) / 2 + size * 0.36
    for i, l in enumerate(lines):
        inner.append(T(cx, y0 + i * lh, l, font, size, INK))
    sc = 0.6 + 0.4 * back(k)
    return f'<g opacity="{clamp(k*3):.2f}" transform="translate({cx},{cy}) scale({sc:.3f}) translate({-cx},{-cy})">' + ''.join(inner) + '</g>'

def narration(x, y, text, size=40, k=1.0, fill=YEL):
    """Classic rectangular narration box, top-left anchored."""
    if k <= 0: return ''
    w = tw(text, 'CNeueBold', size) + 56; h = size + 44
    sc = 0.85 + 0.15 * ease(k)
    return (f'<g opacity="{clamp(k*2):.2f}" transform="translate({x},{y}) scale({sc:.3f})">'
            f'<rect x="8" y="8" width="{w:.1f}" height="{h}" fill="{INK}"/>'
            f'<rect x="0" y="0" width="{w:.1f}" height="{h}" fill="{fill}" stroke="{INK}" stroke-width="6"/>'
            + T(28, h / 2 + size * 0.35, text, 'CNeueBold', size, INK, 'start') + '</g>')

def caption(lines, lt, y=1388, size=48):
    """Bottom narration caption, centered. *word* = red highlight."""
    k = pop(lt, 0.12, 0.35)
    if k <= 0: return ''
    lh = size * 1.22
    widths = [sum(tw(p, 'CNeueBold', size) for p, _ in cap(l)) for l in lines]
    w = max(widths) + 84; h = lh * len(lines) + 46
    assert w <= 980, (lines, w)
    x0 = 540 - w / 2
    out = [f'<g opacity="{clamp(k*2):.2f}" transform="translate(0,{18*(1-k):.1f})">',
           f'<rect x="{x0+9:.1f}" y="{y+9}" width="{w:.1f}" height="{h:.1f}" fill="{INK}"/>',
           f'<rect x="{x0:.1f}" y="{y}" width="{w:.1f}" height="{h:.1f}" fill="{YEL}" stroke="{INK}" stroke-width="6"/>']
    for i, l in enumerate(lines):
        xx = 540 - widths[i] / 2
        yy = y + 23 + lh * i + size * 0.95
        for part, hl in cap(l):
            out.append(T(xx, yy, part, 'CNeueBold', size, RED if hl else INK, 'start'))
            xx += tw(part, 'CNeueBold', size)
    out.append('</g>')
    return ''.join(out)

def tag(cx, cy, text, size=30, fill=WHITE, col=INK, k=1.0):
    if k <= 0: return ''
    lines = text.split('\n')
    w = max(tw(l, 'CMontXB', size) for l in lines) + 40; lh = size * 1.1; h = lh * len(lines) + 26 - (lh - size)
    rx = min(h / 2, 26)
    out = [f'<g opacity="{clamp(k*2):.2f}"><rect x="{cx-w/2:.1f}" y="{cy-h/2:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx:.1f}" fill="{fill}" stroke="{INK}" stroke-width="5"/>']
    y0 = cy - lh * (len(lines) - 1) / 2 + size * 0.36
    for i, l in enumerate(lines):
        out.append(T(cx, y0 + i * lh, l, 'CMontXB', size, col))
    return ''.join(out) + '</g>'

def tag_w(text, size): return max(tw(l, 'CMontXB', size) for l in text.split('\n')) + 40

def halftone(pid, color, op, r=4, gap=22):
    return (f'<pattern id="{pid}" width="{gap}" height="{gap}" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            f'<circle cx="{gap/2}" cy="{gap/2}" r="{r}" fill="{color}" opacity="{op}"/></pattern>')

def rays(cx, cy, n, R, c, rot, op=1.0):
    g = [f'<g opacity="{op}">']
    for i in range(n):
        a1 = math.radians(rot + 360 * i / n); a2 = math.radians(rot + 360 * (i + 0.5) / n)
        g.append(f'<polygon points="{cx},{cy} {cx+R*math.cos(a1):.1f},{cy+R*math.sin(a1):.1f} {cx+R*math.cos(a2):.1f},{cy+R*math.sin(a2):.1f}" fill="{c}"/>')
    g.append('</g>')
    return ''.join(g)

_clip = [0]
def panel(sid, x, y, w, h, bg, content, rot=0, pattern=None):
    """Comic panel: drop shadow, clipped content, thick ink border."""
    _clip[0] += 1
    cid = f'cp{sid}_{_clip[0]}'
    cx, cy = x + w / 2, y + h / 2
    out = [f'<g transform="rotate({rot} {cx} {cy})">',
           f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>',
           f'<rect x="{x+12}" y="{y+12}" width="{w}" height="{h}" fill="{INK}"/>',
           f'<g clip-path="url(#{cid})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{bg}"/>']
    if pattern:
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#{pattern})"/>')
    out.append(content)
    out.append(f'</g><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{INK}" stroke-width="9"/></g>')
    return ''.join(out)

# ---------------------------------------------------------------- people
def limb(pts, color, w, ow=6):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return (f'<path d="{d}" stroke="{INK}" stroke-width="{w+2*ow}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')

def seg_at(a, b, f): return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)

def sneaker(ax, toe):
    """White sneaker. Ankle at (ax, -24), sole on the ground (y = 0)."""
    x = ax + toe * 12
    return (f'<path d="M{x-30:.1f},-2 C{x-32:.1f},-26 {x-16:.1f},-36 {x:.1f},-34 C{x+18:.1f},-32 {x+34:.1f},-22 {x+36:.1f},-6 L{x+36:.1f},-2 Z" '
            f'fill="{WHITE}" stroke="{INK}" stroke-width="6" stroke-linejoin="round" transform="scale({1 if toe>=0 else -1},1) translate({0 if toe>=0 else -2*x:.1f},0)"/>'
            f'<rect x="{x-32:.1f}" y="-10" width="68" height="10" rx="4" fill="{RED}" stroke="{INK}" stroke-width="4"/>')

def boot_foot(ax, toe, color):
    x = ax + toe * 12
    sgn = 1 if toe >= 0 else -1
    return (f'<g transform="translate({x:.1f},0) scale({sgn},1)"><path d="M-28,-2 C-30,-30 -12,-40 6,-36 C24,-32 36,-20 38,-6 L38,-2 Z" '
            f'fill="{color}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/></g>')

def face(expr, t, mask=False):
    g = []
    blink = (t % 3.7) < 0.12
    if mask:
        g.append(f'<path d="M-36,-514 C-24,-526 -6,-522 0,-516 C6,-522 24,-526 36,-514 C34,-500 22,-494 10,-500 L0,-506 L-10,-500 C-22,-494 -34,-500 -36,-514 Z" fill="{BLUED}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
        if blink:
            g.append(f'<path d="M-20,-509 h14 M6,-509 h14" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
        else:
            g.append(f'<ellipse cx="-13" cy="-510" rx="8" ry="6" fill="{WHITE}"/><ellipse cx="13" cy="-510" rx="8" ry="6" fill="{WHITE}"/>'
                     f'<circle cx="-12" cy="-510" r="3.4" fill="{INK}"/><circle cx="14" cy="-510" r="3.4" fill="{INK}"/>')
    else:
        if expr == 'squint':
            g.append(f'<path d="M-20,-510 q7,-5 14,0 M6,-510 q7,-5 14,0" stroke="{INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>'
                     f'<path d="M-22,-526 l14,5 M22,-526 l-14,5" stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/>')
        elif blink:
            g.append(f'<path d="M-18,-509 h11 M7,-509 h11" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
        else:
            g.append(f'<ellipse cx="-12" cy="-509" rx="4.2" ry="6" fill="{INK}"/><ellipse cx="12" cy="-509" rx="4.2" ry="6" fill="{INK}"/>')
            if expr == 'worried':
                g.append(f'<path d="M-20,-522 l12,-5 M20,-522 l-12,-5" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
            else:
                g.append(f'<path d="M-20,-523 q8,-5 14,-1 M20,-523 q-8,-5 -14,-1" stroke="{INK}" stroke-width="4" fill="none" stroke-linecap="round"/>')
    g.append(f'<path d="M-2,-500 q4,7 -1,10" stroke="{INK}" stroke-width="3.5" fill="none" stroke-linecap="round"/>')
    if expr in ('smile', 'grin'):
        g.append(f'<path d="M-13,-484 Q0,-470 13,-484 Z" fill="#7A2A1E" stroke="{INK}" stroke-width="3.5" stroke-linejoin="round"/>')
    elif expr == 'shout':
        g.append(f'<ellipse cx="0" cy="-480" rx="10" ry="8" fill="#7A2A1E" stroke="{INK}" stroke-width="3.5"/>')
    elif expr == 'worried':
        g.append(f'<path d="M-10,-479 q10,-8 20,0" stroke="{INK}" stroke-width="4" fill="none" stroke-linecap="round"/>')
    else:
        g.append(f'<path d="M-9,-481 h18" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    return ''.join(g)

HERO_SKIN = '#9A6340'; CUST_SKIN = '#EDB98F'; HAIR_H = '#2B1A14'; HAIR_C = '#3B2A20'
OLIVE = '#6F7F3A'; OLIVED = '#56632B'; JEANS = '#2E4F86'

def hero(x, y, s, t, pose='hips', lean_cape=0.0, expr='smile'):
    """Superhero (woman). Origin on the ground between her feet. ~545 units tall: legs are half."""
    P = hero_pose(pose, t)
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">']
    # cape behind everything
    dx = lean_cape
    wv = [12 * math.sin(t * 7 + i * 1.3) for i in range(5)]
    hem = -118
    xs = [-118 + dx, -59 + dx, 0 + dx, 59 + dx, 118 + dx]
    d = f'M-48,-454 C-86,-390 {-104+dx*0.45:.1f},-270 {xs[0]:.1f},{hem+wv[0]:.1f}'
    for i in range(1, 5):
        mx = (xs[i - 1] + xs[i]) / 2
        d += f' Q{mx:.1f},{hem+18+wv[i]:.1f} {xs[i]:.1f},{hem+wv[i]:.1f}'
    d += f' C{104+dx*0.45:.1f},-270 86,-390 48,-454 Z'
    g.append(f'<path d="{d}" fill="{GREEN}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
    g.append(f'<path d="{d}" fill="url(#htGreen)" opacity="0.5"/>')
    # ponytail (behind head)
    sw = 8 * math.sin(t * 5)
    g.append(f'<path d="M14,-542 C52,-552 76,-520 {70+sw:.1f},-478 C{66+sw:.1f},-458 {58+sw:.1f},-446 {50+sw:.1f},-440 C{56+sw*0.6:.1f},-470 44,-510 10,-522 Z" fill="{HAIR_H}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    # legs: suit + boots
    for side in ('l', 'r'):
        hip, knee, ank = P[side + 'hip'], P[side + 'knee'], P[side + 'ank']
        g.append(limb((hip, knee, ank), BLUE, 40))
        b0 = seg_at(knee, ank, 0.32)
        g.append(limb((b0, ank), GREEN, 44))
        g.append(f'<path d="M{b0[0]-24:.1f},{b0[1]:.1f} h48" stroke="{INK}" stroke-width="5"/>')
        g.append(boot_foot(ank[0], P[side + 'toe'], GREEN))
    # torso
    g.append(f'<path d="M-56,-452 C-70,-430 -62,-380 -42,-332 C-46,-304 -52,-290 -52,-270 L52,-270 C52,-290 46,-304 42,-332 C62,-380 70,-430 56,-452 C30,-466 -30,-466 -56,-452 Z" fill="{BLUE}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
    g.append(f'<rect x="-48" y="-312" width="96" height="18" fill="{YEL}" stroke="{INK}" stroke-width="5"/>'
             f'<rect x="-12" y="-316" width="24" height="26" rx="4" fill="{YEL}" stroke="{INK}" stroke-width="5"/>')
    # chest emblem: star in a circle
    import math as _m
    _st=' '.join(f'{(20 if i%2==0 else 8.5)*_m.sin(i*_m.pi/5):.1f},{-394-(20 if i%2==0 else 8.5)*_m.cos(i*_m.pi/5):.1f}' for i in range(10))
    g.append(f'<circle cx="0" cy="-394" r="27" fill="{WHITE}" stroke="{INK}" stroke-width="5"/><polygon points="{_st}" fill="{GREEN}"/>')
    # cape collar
    g.append(f'<path d="M-56,-452 L-38,-432 L-24,-458 Z M56,-452 L38,-432 L24,-458 Z" fill="{GREENL}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    # neck and head
    g.append(f'<rect x="-14" y="-480" width="28" height="34" fill="{HERO_SKIN}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<circle cx="-33" cy="-506" r="8" fill="{HERO_SKIN}" stroke="{INK}" stroke-width="4"/><circle cx="33" cy="-506" r="8" fill="{HERO_SKIN}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<ellipse cx="0" cy="-508" rx="33" ry="38" fill="{HERO_SKIN}" stroke="{INK}" stroke-width="6"/>')
    g.append(f'<path d="M-35,-504 C-40,-552 34,-566 36,-506 C30,-520 20,-532 4,-534 C-10,-524 -24,-518 -35,-504 Z" fill="{HAIR_H}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    g.append(face(expr, t, mask=True))
    # arms: suit upper, glove lower, fist
    for side in ('l', 'r'):
        sh, el, ha = P[side + 'sh'], P[side + 'el'], P[side + 'ha']
        g.append(limb((sh, el, ha), BLUE, 30))
        gl = seg_at(el, ha, 0.38)
        g.append(limb((gl, ha), GREEN, 34))
        g.append(f'<circle cx="{ha[0]:.1f}" cy="{ha[1]:.1f}" r="17" fill="{GREEN}" stroke="{INK}" stroke-width="5"/>')
    g.append('</g>')
    return ''.join(g)

def hero_pose(pose, t):
    if pose == 'hips':
        b = 3 * math.sin(t * 2.4)
        return dict(lsh=(-52, -440), lel=(-118, -356 + b), lha=(-58, -296), rsh=(52, -440), rel=(118, -356 + b), rha=(58, -296),
                    lhip=(-22, -278), lknee=(-38, -138), lank=(-50, -24), ltoe=-1,
                    rhip=(22, -278), rknee=(38, -138), rank=(50, -24), rtoe=1)
    if pose == 'punch':
        return dict(lsh=(-52, -440), lel=(-104, -372), lha=(-66, -330), rsh=(52, -440), rel=(146, -438), rha=(232, -436),
                    lhip=(-22, -278), lknee=(-78, -146), lank=(-132, -24), ltoe=-1,
                    rhip=(22, -278), rknee=(96, -152), rank=(112, -24), rtoe=1)
    raise ValueError(pose)

def customer(x, y, s, t, pose='look', expr='smile', k=0.0):
    """Example customer (man): olive bomber over a white tee, jeans, sneakers. Origin on the ground."""
    A = cust_pose('look', t); B = cust_pose(pose, t)
    P = {key: (lerp(A[key][0], B[key][0], k), lerp(A[key][1], B[key][1], k)) if isinstance(A[key], tuple) else B[key] for key in B}
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">']
    for side in ('l', 'r'):
        g.append(limb((P[side + 'hip'], P[side + 'knee'], P[side + 'ank']), JEANS, 46))
        g.append(sneaker(P[side + 'ank'][0], P[side + 'toe']))
    # tee, then open jacket
    g.append(f'<path d="M-64,-452 C-80,-420 -74,-360 -58,-300 L-56,-270 L56,-270 L58,-300 C74,-360 80,-420 64,-452 C34,-466 -34,-466 -64,-452 Z" fill="{WHITE}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
    g.append(f'<path d="M-64,-452 C-80,-420 -74,-360 -58,-300 L-56,-270 L-16,-270 L-20,-444 C-30,-452 -46,-458 -64,-452 Z" fill="{OLIVE}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
             f'<path d="M64,-452 C80,-420 74,-360 58,-300 L56,-270 L16,-270 L20,-444 C30,-452 46,-458 64,-452 Z" fill="{OLIVE}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
             f'<rect x="-58" y="-292" width="42" height="20" fill="{OLIVED}" stroke="{INK}" stroke-width="4"/><rect x="16" y="-292" width="42" height="20" fill="{OLIVED}" stroke="{INK}" stroke-width="4"/>'
             f'<path d="M-40,-360 v40 M40,-360 v40" stroke="{OLIVED}" stroke-width="5" stroke-linecap="round"/>')
    g.append(f'<rect x="-14" y="-480" width="28" height="34" fill="{CUST_SKIN}" stroke="{INK}" stroke-width="5"/>'
             f'<path d="M-24,-456 L-20,-444 L-8,-454 Z M24,-456 L20,-444 L8,-454 Z" fill="{OLIVED}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    g.append(f'<circle cx="-33" cy="-506" r="8" fill="{CUST_SKIN}" stroke="{INK}" stroke-width="4"/><circle cx="33" cy="-506" r="8" fill="{CUST_SKIN}" stroke="{INK}" stroke-width="4"/>')
    g.append(f'<ellipse cx="0" cy="-508" rx="33" ry="38" fill="{CUST_SKIN}" stroke="{INK}" stroke-width="6"/>')
    g.append(f'<path d="M-35,-508 C-42,-556 40,-562 35,-508 C30,-526 22,-534 10,-536 C-2,-528 -18,-526 -35,-508 Z" fill="{HAIR_C}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    g.append(face(expr, t))
    # left arm (viewer left) hangs, right arm holds the phone
    g.append(limb((P['lsh'], P['lel'], P['lha']), OLIVE, 32))
    g.append(f'<circle cx="{P["lha"][0]:.1f}" cy="{P["lha"][1]:.1f}" r="16" fill="{CUST_SKIN}" stroke="{INK}" stroke-width="5"/>')
    rha = P['rha']
    g.append(limb((P['rsh'], P['rel'], rha), OLIVE, 32))
    ang = lerp(-6, 14, k)
    g.append(f'<g transform="rotate({ang:.1f} {rha[0]:.1f} {rha[1]:.1f})"><rect x="{rha[0]-17:.1f}" y="{rha[1]-58:.1f}" width="34" height="62" rx="7" fill="{INK}"/>'
             f'<rect x="{rha[0]-12:.1f}" y="{rha[1]-52:.1f}" width="24" height="44" rx="4" fill="#7CC4FF"/></g>')
    g.append(f'<circle cx="{rha[0]:.1f}" cy="{rha[1]:.1f}" r="16" fill="{CUST_SKIN}" stroke="{INK}" stroke-width="5"/>')
    g.append('</g>')
    return ''.join(g)

def cust_pose(pose, t):
    base = dict(lsh=(-58, -440), lel=(-70, -344), lha=(-64, -250),
                lhip=(-24, -278), lknee=(-28, -140), lank=(-30, -24), ltoe=-1,
                rhip=(24, -278), rknee=(28, -140), rank=(30, -24), rtoe=1)
    if pose == 'look':      # phone held up in front of his chest
        base.update(rsh=(58, -440), rel=(82, -350), rha=(28, -388))
    elif pose == 'ear':     # phone at his ear, elbow out
        base.update(rsh=(58, -440), rel=(100, -404), rha=(40, -470))
    return base

# ---------------------------------------------------------------- villain
def villain_body(t, mood='grin', glitch=True):
    """'The Outdated Site': an angry old browser window. Local coords, about 440 x 340, centered."""
    g = []
    if glitch:
        j = 6 + 4 * math.sin(t * 23)
        g.append(f'<rect x="{-220-j:.1f}" y="-170" width="440" height="340" rx="14" fill="#FF2E63" opacity="0.55"/>'
                 f'<rect x="{-220+j:.1f}" y="-166" width="440" height="340" rx="14" fill="#2EE6FF" opacity="0.55"/>')
    g.append(f'<rect x="-220" y="-170" width="440" height="340" rx="14" fill="{GREY}" stroke="{INK}" stroke-width="8"/>')
    g.append(f'<rect x="-212" y="-162" width="424" height="44" rx="8" fill="#1E2A8C"/>'
             + ''.join(f'<rect x="{126+i*28}" y="-152" width="22" height="22" fill="{GREY}" stroke="{INK}" stroke-width="3"/>' for i in range(3))
             + T(-196, -132, 'my_homepage_v1.htm', 'CMontBold', 20, WHITE, 'start'))
    # page: tiled old background
    g.append(f'<rect x="-208" y="-112" width="416" height="270" fill="#F3E9FF"/>'
             f'<rect x="-208" y="-112" width="416" height="270" fill="url(#oldTile)"/>')
    # eyes
    look = 6 * math.sin(t * 1.7)
    for ex in (-92, 92):
        g.append(f'<ellipse cx="{ex}" cy="-58" rx="50" ry="36" fill="{WHITE}" stroke="{INK}" stroke-width="7"/>'
                 f'<circle cx="{ex+look:.1f}" cy="-52" r="15" fill="{RED}" stroke="{INK}" stroke-width="5"/><circle cx="{ex+look:.1f}" cy="-52" r="6" fill="{INK}"/>')
    g.append(f'<path d="M-150,-106 L-40,-80 M150,-106 L40,-80" stroke="{INK}" stroke-width="16" stroke-linecap="round"/>')
    # tiny text, dead link, empty call button slot
    g.append(''.join(f'<rect x="-196" y="{-4+i*11}" width="{150-(i%3)*22}" height="4" fill="#8C8C8C"/>' for i in range(5)))
    g.append(T(26, 14, 'book now', 'CMontBold', 20, '#1A3FD9', 'start') + f'<path d="M26,19 h92" stroke="#1A3FD9" stroke-width="3"/>'
             f'<g transform="translate(170,6)"><rect x="-22" y="-10" width="20" height="14" rx="7" fill="none" stroke="{INK}" stroke-width="4" transform="rotate(-20 -12 -3)"/>'
             f'<rect x="4" y="-4" width="20" height="14" rx="7" fill="none" stroke="{INK}" stroke-width="4" transform="rotate(25 14 3)"/></g>')
    g.append(f'<rect x="-196" y="56" width="128" height="40" rx="6" fill="none" stroke="{RED}" stroke-width="4" stroke-dasharray="10 7"/>'
             + T(-132, 86, '?', 'CBangers', 34, RED))
    # mouth
    if mood == 'grin':
        g.append(f'<path d="M-40,62 C0,76 110,66 160,40 C150,96 90,128 30,126 C-10,124 -36,100 -40,62 Z" fill="{INK}"/>'
                 f'<path d="M-30,68 L-14,92 L2,72 L18,96 L34,74 L50,96 L66,72 L82,92 L98,66 L114,86 L130,58 L144,76 L152,46" fill="none" stroke="{WHITE}" stroke-width="7" stroke-linejoin="round"/>')
    else:   # shocked
        g.append(f'<ellipse cx="60" cy="96" rx="58" ry="34" fill="{INK}"/><ellipse cx="60" cy="108" rx="28" ry="14" fill="{RED}"/>')
    # under construction stripe
    g.append(f'<rect x="-208" y="134" width="416" height="24" fill="{YEL}"/>'
             + ''.join(f'<polygon points="{-208+i*36},158 {-190+i*36},134 {-172+i*36},134 {-190+i*36},158" fill="{INK}"/>' for i in range(12))
             + f'<rect x="-208" y="134" width="416" height="24" fill="none" stroke="{INK}" stroke-width="3"/>')
    return ''.join(g)

def villain(x, y, s, t, mood='grin', glitch=True, rot=0):
    return f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot:.1f}) scale({s:.3f})">{villain_body(t, mood, glitch)}</g>'

def villain_shatter(sid, x, y, s, t, k):
    """Villain breaks into 12 pieces that fly apart (k: 0..1)."""
    out = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">']
    body = villain_body(t, 'shock', glitch=False)
    rnd = random.Random(7)
    for i in range(4):
        for j in range(3):
            cid = f'sh{sid}_{i}_{j}'
            px, py = -224 + i * 112, -174 + j * 116
            cx, cy = px + 56, py + 58
            ang = math.atan2(cy, cx + 1e-3)
            dist = (150 + 110 * rnd.random()) * k
            ddx, ddy = math.cos(ang) * dist + 40 * k, math.sin(ang) * dist + 160 * k * k
            r = (rnd.random() - 0.5) * 120 * k
            out.append(f'<clipPath id="{cid}"><rect x="{px}" y="{py}" width="112" height="116"/></clipPath>'
                       f'<g opacity="{1-k:.2f}" transform="translate({ddx:.1f},{ddy:.1f}) rotate({r:.1f} {cx} {cy})"><g clip-path="url(#{cid})">{body}</g></g>')
    out.append('</g>')
    return ''.join(out)

def pixels(x, y, t, k, n=26, seed=3):
    rnd = random.Random(seed); out = []
    cols = [RED, CYAN, YEL, PURP, '#FF2E63']
    for i in range(n):
        a = rnd.random() * 2 * math.pi; sp = 110 + 170 * rnd.random()
        px = x + math.cos(a) * sp * k; py = y + math.sin(a) * sp * k + 120 * k * k
        sz = 10 + 16 * rnd.random()
        out.append(f'<rect x="{px:.1f}" y="{py:.1f}" width="{sz:.1f}" height="{sz:.1f}" fill="{cols[i%5]}" stroke="{INK}" stroke-width="3" opacity="{1-k:.2f}"/>')
    return ''.join(out)

# ---------------------------------------------------------------- phone screens
def phone(cx, cy, w, h, screen, sid, frame=INK):
    _clip[0] += 1
    cid = f'ph{sid}_{_clip[0]}'
    x, y = cx - w / 2, cy - h / 2
    sx, sy, sw, sh = x + 18, y + 54, w - 36, h - 96
    return (f'<rect x="{x+12}" y="{y+12}" width="{w}" height="{h}" rx="44" fill="{INK}" opacity="0.9"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="44" fill="{frame}" stroke="{INK}" stroke-width="6"/>'
            f'<rect x="{cx-40}" y="{y+22}" width="80" height="14" rx="7" fill="#3A3A3A"/>'
            f'<clipPath id="{cid}"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" rx="12"/></clipPath>'
            f'<g clip-path="url(#{cid})"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="{WHITE}"/>{screen(sx, sy, sw, sh)}</g>')

def old_site(x, y, w, h, tapk=0.0, t=0.0):
    g = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#F3E9FF"/><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#oldTile)"/>',
         f'<rect x="{x}" y="{y}" width="{w}" height="44" fill="#1E2A8C"/>',
         T(x + w / 2, y + 108, 'WELCOME!!!', 'CBangers', 46, RED)]
    for i in range(13):
        g.append(f'<rect x="{x+22}" y="{y+140+i*13}" width="{w-44-(i%4)*26}" height="5" fill="#8C8C8C"/>')
    ly = y + 336
    g.append(T(x + 22, ly, 'book now', 'CMontBold', 22, '#1A3FD9', 'start') + f'<path d="M{x+22},{ly+5} h96" stroke="#1A3FD9" stroke-width="3"/>')
    if tapk > 0:
        g.append(f'<circle cx="{x+70}" cy="{ly-8}" r="{12+40*tapk:.1f}" fill="none" stroke="{BLUE}" stroke-width="6" opacity="{1-tapk:.2f}"/>')
    for i in range(7):
        g.append(f'<rect x="{x+22}" y="{ly+34+i*13}" width="{w-44-((i+2)%4)*26}" height="5" fill="#8C8C8C"/>')
    g.append(f'<rect x="{x}" y="{y+h-36}" width="{w}" height="36" fill="{YEL}"/>'
             + ''.join(f'<polygon points="{x+i*34},{y+h} {x+17+i*34},{y+h-36} {x+34+i*34},{y+h-36} {x+17+i*34},{y+h}" fill="{INK}"/>' for i in range(int(w / 34) + 2)))
    return ''.join(g)

def site_404(x, y, w, h):
    cx = x + w / 2
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#EDEDED"/>'
            + TO(cx, y + 200, '404', 'CBangers', 150, RED, sw=10)
            + f'<g transform="translate({cx},{y+300})"><rect x="-70" y="-22" width="64" height="40" rx="20" fill="none" stroke="{INK}" stroke-width="9" transform="rotate(-18 -38 -2)"/>'
            f'<rect x="8" y="-14" width="64" height="40" rx="20" fill="none" stroke="{INK}" stroke-width="9" transform="rotate(22 40 6)"/>'
            f'<path d="M-6,-44 l-8,-18 M6,-46 l2,-20 M18,-40 l12,-14" stroke="{RED}" stroke-width="6" stroke-linecap="round"/></g>'
            + T(cx, y + 420, 'Page not', 'CMontBlack', 40, INK) + T(cx, y + 470, 'found', 'CMontBlack', 40, INK))

def nocall_site(x, y, w, h):
    cx = x + w / 2
    g = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#F3E9FF"/><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#oldTile)"/>',
         f'<rect x="{x}" y="{y}" width="{w}" height="44" fill="#1E2A8C"/>',
         T(cx, y + 104, 'WELCOME!!!', 'CBangers', 46, RED)]
    for i in range(6):
        g.append(f'<rect x="{x+22}" y="{y+132+i*13}" width="{w-44-(i%4)*26}" height="5" fill="#8C8C8C"/>')
    g.append(f'<rect x="{cx-110}" y="{y+226}" width="220" height="92" rx="12" fill="none" stroke="{RED}" stroke-width="5" stroke-dasharray="14 9"/>'
             + TO(cx, y + 296, '?', 'CBangers', 76, RED, sw=6))
    for i in range(6):
        g.append(f'<rect x="{x+22}" y="{y+346+i*13}" width="{w-44-((i+1)%4)*26}" height="5" fill="#8C8C8C"/>')
    return ''.join(g)

def booked_site(x, y, w, h):
    cx = x + w / 2
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#E9F7EF"/>'
            f'<circle cx="{cx}" cy="{y+120}" r="70" fill="{GREEN}" stroke="{INK}" stroke-width="6"/>'
            f'<path d="M{cx-32},{y+122} l23,23 l43,-46" fill="none" stroke="{WHITE}" stroke-width="15" stroke-linecap="round" stroke-linejoin="round"/>'
            + T(cx, y + 252, 'Booked!', 'CMontBlack', 48, INK)
            + T(cx, y + 300, 'with another', 'CMontBold', 32, '#3A3A3A') + T(cx, y + 340, 'business', 'CMontBold', 32, '#3A3A3A'))

def new_site(x, y, w, h, tapk=0.0, calling=0.0, t=0.0):
    cx = x + w / 2
    g = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{WHITE}"/>',
         f'<rect x="{x}" y="{y}" width="{w}" height="70" fill="{BLUE}"/>',
         T(x + 22, y + 46, 'OAKLINE', 'CMontBlack', 30, WHITE, 'start'),
         T(x + 22 + tw('OAKLINE ', 'CMontBlack', 30), y + 46, 'PLUMBING', 'CMontBold', 30, '#CFE2FF', 'start'),
         T(x + 22, y + 136, 'Leaky pipe?', 'CMontBlack', 44, INK, 'start'),
         T(x + 22, y + 188, 'Fixed today.', 'CMontBlack', 44, GREEN, 'start')]
    # illustrated photo tile (wrench on pipe), inset with rounded corners
    px, py, pw, ph = x + 22, y + 216, w - 44, 170
    g.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="16" fill="#DDEBFF" stroke="{INK}" stroke-width="4"/>'
             f'<rect x="{px+30}" y="{py+70}" width="{pw-60}" height="34" rx="6" fill="#9AA7B8" stroke="{INK}" stroke-width="4"/>'
             f'<rect x="{px+pw/2-24}" y="{py+56}" width="48" height="62" rx="6" fill="#B9C4D2" stroke="{INK}" stroke-width="4"/>'
             f'<g transform="rotate(-30 {px+pw/2} {py+60})"><rect x="{px+pw/2-8}" y="{py-6}" width="16" height="80" rx="6" fill="{ORANGE}" stroke="{INK}" stroke-width="4"/>'
             f'<circle cx="{px+pw/2}" cy="{py-12}" r="20" fill="{ORANGE}" stroke="{INK}" stroke-width="4"/><rect x="{px+pw/2-7}" y="{py-36}" width="14" height="24" fill="#DDEBFF"/></g>')
    ly = y + 440
    g.append(f'<circle cx="{x+40}" cy="{ly-10}" r="16" fill="{GREEN}"/><path d="M{x+32},{ly-10} l6,6 l11,-12" stroke="{WHITE}" stroke-width="4.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
             + T(x + 68, ly, 'See our work', 'CMontBold', 32, BLUE, 'start'))
    by = y + h - 120
    pul = 1 + 0.04 * math.sin(t * 7)
    g.append(f'<g transform="translate({cx},{by+40}) scale({pul:.3f})"><rect x="{-(w-44)/2}" y="-46" width="{w-44}" height="92" rx="46" fill="{GREEN}" stroke="{INK}" stroke-width="6"/>'
             f'<g transform="translate(-112,-18) scale(1.5)"><path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z" fill="{WHITE}"/></g>'
             + T(26, 15, 'Call now', 'CMontBlack', 42, WHITE) + '</g>')
    if tapk > 0:
        g.append(f'<circle cx="{cx+60}" cy="{by+40}" r="{16+70*tapk:.1f}" fill="none" stroke="{YEL}" stroke-width="8" opacity="{1-tapk:.2f}"/>')
    if calling > 0:
        g.append(f'<g opacity="{calling:.2f}"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{GREEN}"/>'
                 f'<circle cx="{cx}" cy="{y+240}" r="{70+8*math.sin(t*9):.1f}" fill="{WHITE}" opacity="0.25"/>'
                 f'<circle cx="{cx}" cy="{y+240}" r="56" fill="{WHITE}"/>'
                 f'<g transform="translate({cx-30},{y+210}) scale(2.5)"><path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z" fill="{GREEN}"/></g>'
                 + T(cx, y + 380, 'Calling...', 'CMontBlack', 44, WHITE) + T(cx, y + 430, 'Oakline Plumbing', 'CMontBold', 30, WHITE) + '</g>')
    return ''.join(g)

# ---------------------------------------------------------------- global chrome: masthead (top) + street (bottom)
def masthead(t):
    g = []
    x, y, w, h = 24, 24, 1032, 196
    g.append(f'<rect x="{x+10}" y="{y+10}" width="{w}" height="{h}" fill="{INK}"/>'
             f'<clipPath id="mastClip"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>'
             f'<g clip-path="url(#mastClip)"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{RED}"/>'
             f'<g transform="translate({(t*40)%44:.1f},{(t*22)%44:.1f})"><rect x="-60" y="-40" width="1200" height="320" fill="url(#htMast)"/></g>')
    # speed lines sweeping across
    for i in range(6):
        sx = (i * 230 + t * 520) % 1400 - 200
        g.append(f'<path d="M{sx:.1f},{y+30+i*28} h{120+i*20}" stroke="{YEL}" stroke-width="5" stroke-linecap="round" opacity="0.55"/>')
    g.append('</g>' + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{INK}" stroke-width="8"/>')
    # rotating issue starburst
    rot = t * 30
    g.append(f'<g transform="translate(128,{y+h/2})"><g transform="rotate({rot:.1f})">'
             f'<polygon points="{burst_pts(0, 0, 78, 78, 12, 4, jag=0.74)}" fill="{YEL}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/></g>'
             + T(0, -6, 'ISSUE', 'CBangers', 28, INK) + T(0, 36, '#1', 'CBangers', 46, RED) + '</g>')
    # title
    wob = 1.2 * math.sin(t * 3)
    g.append(T(624, y + 50, 'THIRD HAND COMICS PRESENTS', 'CMontBlack', 24, WHITE))
    g.append(f'<g transform="rotate({wob:.2f} 624 {y+130})">' + TO(624, y + 160, 'WEBSITE RESCUE', 'CBangers', 108, YEL, sw=12, shadow=7) + '</g>')
    return ''.join(g)

SHOPS = [('#FF8FAB', RED), ('#9BE7B8', GREEN), ('#FFD23F', BLUE), ('#BFA8FF', PURP), ('#7FD1FF', ORANGE), ('#FFB86B', BLUED)]

def street(t):
    x, y, w, h = 24, 1676, 1032, 220
    g = [f'<rect x="{x+10}" y="{y+10}" width="{w}" height="{h}" fill="{INK}"/>',
         f'<clipPath id="stClip"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><g clip-path="url(#stClip)">',
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#9EE3F5"/>',
         f'<g transform="translate({-(t*30)%44:.1f},0)"><rect x="0" y="{y}" width="1140" height="{h}" fill="url(#htSky)"/></g>']
    # clouds drifting
    for i in range(3):
        cx = (i * 420 + t * 26) % 1300 - 120
        g.append(f'<g transform="translate({cx:.1f},{y+34+i*8})"><ellipse cx="0" cy="0" rx="46" ry="16" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>'
                 f'<ellipse cx="26" cy="-10" rx="26" ry="16" fill="{WHITE}" stroke="{INK}" stroke-width="4"/><ellipse cx="0" cy="0" rx="42" ry="12" fill="{WHITE}"/></g>')
    # storefronts scrolling left
    for i, (wall, aw) in enumerate(SHOPS):
            bx = (i * 200 - t * 70) % 1200 - 120
            hgt = 96 + (i % 3) * 18
            top = y + h - 50 - hgt
            g.append(f'<rect x="{bx+8:.1f}" y="{top}" width="184" height="{hgt}" fill="{wall}" stroke="{INK}" stroke-width="5"/>'
                     f'<rect x="{bx+24:.1f}" y="{top+44}" width="70" height="{hgt-44}" fill="#CFEFFF" stroke="{INK}" stroke-width="4"/>'
                     f'<rect x="{bx+112:.1f}" y="{top+44}" width="58" height="{hgt-44}" fill="#6B4A2E" stroke="{INK}" stroke-width="4"/>')
            for s in range(6):
                g.append(f'<rect x="{bx+8+s*30.7:.1f}" y="{top+12}" width="30.7" height="22" fill="{aw if s%2==0 else WHITE}" stroke="{INK}" stroke-width="3"/>')
    # sidewalk + road
    g.append(f'<rect x="{x}" y="{y+h-50}" width="{w}" height="12" fill="#CFCFCF" stroke="{INK}" stroke-width="4"/>'
             f'<rect x="{x}" y="{y+h-38}" width="{w}" height="38" fill="#4A4A55"/>')
    lo = -(t * 240) % 80
    g.append(''.join(f'<rect x="{x+lo+i*80:.1f}" y="{y+h-21}" width="44" height="5" fill="{YEL}"/>' for i in range(15)))
    g.append('</g>')
    # cars on top (driving right, wrapping); allowed to pass the border? no: clip them too
    cars = [(BLUE, 210, 0), (RED, 150, 560)]
    g.append('<g clip-path="url(#stClip)">')
    for col, sp, o in cars:
        cx = (o + t * sp) % 1300 - 140
        cy = y + h - 30
        b = 1.5 * math.sin(t * 18 + o)
        g.append(f'<g transform="translate({cx:.1f},{cy+b:.1f})"><path d="M-70,0 L-70,-30 L-40,-30 L-24,-54 L34,-54 L52,-30 L72,-28 L72,0 Z" fill="{col}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<path d="M-18,-48 L-6,-32 L24,-32 L24,-48 Z M30,-48 L30,-32 L44,-32 L34,-48 Z" fill="#CFEFFF" stroke="{INK}" stroke-width="3"/>'
                 + ''.join(f'<g transform="translate({wx},0) rotate({t*500%360:.0f})"><circle r="15" fill="{INK}"/><circle r="6" fill="{GREY}"/><rect x="-1.5" y="-12" width="3" height="8" fill="{GREY}"/></g>' for wx in (-40, 42)) + '</g>')
    g.append('</g>' + f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{INK}" stroke-width="8"/>')
    return ''.join(g)

# ---------------------------------------------------------------- scenes
PAGE = ['#FFD23F', '#7FD1FF', '#FFE08A', '#FFB4C2', '#9BE7B8', '#BFE0FF', BLUE]

def page_bg(i, t):
    g = [f'<rect width="{W}" height="{H}" fill="{PAGE[i]}"/>']
    if i == 0:
        g.append(rays(540, 820, 18, 1400, ORANGE, t * 8, 0.35))
    if i == 6:
        g.append(rays(540, 700, 20, 1500, '#3B86EE', t * 10, 1.0))
    g.append(f'<rect width="{W}" height="{H}" fill="url(#htPage)"/>')
    return ''.join(g)

def scene1(lt, t):
    g = []
    inner = []
    inner.append(f'<defs><linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4B2E83"/><stop offset="1" stop-color="#F06C9B"/></linearGradient></defs>')
    inner.append('<rect x="50" y="262" width="980" height="1050" fill="url(#dusk)"/><rect x="50" y="262" width="980" height="1050" fill="url(#htPink)"/>')
    # skyline
    for i, (bx, bh) in enumerate([(50, 300), (170, 420), (300, 260), (700, 380), (820, 300), (930, 460)]):
        inner.append(f'<rect x="{bx}" y="{1200-bh}" width="{110 if i%2 else 130}" height="{bh+120}" fill="#2B1B4F" stroke="{INK}" stroke-width="5"/>')
        for wy in range(1200 - bh + 30, 1180, 56):
            for wx in (bx + 22, bx + 62):
                on = ((wx * 7 + wy * 3) // 50) % 3 != 0
                inner.append(f'<rect x="{wx}" y="{wy}" width="22" height="26" fill="{YEL if on else "#4A3A7A"}"/>')
    # sidewalk and small shop
    inner.append(f'<rect x="50" y="1210" width="980" height="110" fill="#8E8AA8" stroke="{INK}" stroke-width="5"/>')
    sx = 400
    inner.append(f'<rect x="{sx}" y="1010" width="280" height="200" fill="#FFB86B" stroke="{INK}" stroke-width="6"/>'
                 + ''.join(f'<rect x="{sx+i*40}" y="1010" width="40" height="40" fill="{RED if i%2==0 else WHITE}" stroke="{INK}" stroke-width="4"/>' for i in range(7))
                 + f'<rect x="{sx+24}" y="1070" width="120" height="140" fill="#CFEFFF" stroke="{INK}" stroke-width="5"/>'
                 f'<rect x="{sx+176}" y="1080" width="80" height="130" fill="#6B4A2E" stroke="{INK}" stroke-width="5"/>'
                 f'<rect x="{sx+30}" y="1098" width="108" height="44" rx="6" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>')
    inner.append(T(sx + 84, 1131, 'OPEN', 'CMontBlack', 28, GREEN))
    # the villain looms
    bob = 12 * math.sin(t * 2.6)
    k = ease(lt / 0.6)
    inner.append(f'<g opacity="{k:.2f}">' + villain(630, 660 + bob + 60 * (1 - k), 1.12, t, rot=-3) + '</g>')
    inner.append(sfx(240, 410, 'UH-OH!', 42, 122, 88, pop(lt, 0.7, 0.35), rot=-8, seed=5, box=(50, 262, 1030, 1312), avoid=((384, 470, 876, 850),)))
    g.append(panel(1, 50, 262, 980, 1050, '#4B2E83', ''.join(inner), rot=-1.2))
    a = pop(lt, 0.25, 0.4); b = pop(lt, 0.55, 0.4)
    g.append(f'<g opacity="{a:.2f}" transform="translate(0,{20*(1-a):.1f})">' + TO(540, 1440, 'IS YOUR WEBSITE', 'CBangers', 104, WHITE, sw=12, shadow=7) + '</g>')
    g.append(f'<g opacity="{b:.2f}" transform="translate(540,1580) scale({0.7+0.3*back(b):.3f})">' + TO(0, 0, 'THE VILLAIN?', 'CBangers', 150, RED, sw=14, shadow=8) + '</g>')
    return ''.join(g)

def scene2(lt, t):
    g = []
    inner = [rays(540, 820, 24, 1300, '#B79CFF', t * 6, 1.0)]
    vx, vy, vs = 556, 850, 1.16
    bob = 8 * math.sin(t * 2.6)
    inner.append(villain(vx, vy + bob, vs, t))
    def at(lx, ly): return (vx + lx * vs, vy + bob + ly * vs)
    labels = [('TINY\nTEXT', (168, 760), at(-196, 12), 0.7), ('DEAD\nLINKS', (918, 740), at(184, 2), 1.1), ('NO CALL\nBUTTON', (182, 1150), at(-132, 96), 1.5)]
    for txt, (lx, ly), (ax, ay), when in labels:
        k = pop(lt, when, 0.3)
        if k <= 0: continue
        ex, ey = lerp(lx, ax, 0.88 * k), lerp(ly, ay, 0.88 * k)
        inner.append(f'<path d="M{lx},{ly} L{ex:.1f},{ey:.1f}" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
                     f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="11" fill="{YEL}" stroke="{INK}" stroke-width="5"/>')
        inner.append(tag(lx, ly, txt, 32, WHITE, RED, k))
    g.append(panel(2, 50, 300, 980, 1020, '#CDB8FF', ''.join(inner), pattern='htPurp'))
    g.append(narration(76, 326, 'MEANWHILE, ON YOUR HOMEPAGE...', 34, pop(lt, 0.0, 0.3)))
    g.append(bubble(800, 500, ['MWAHAHA!'], 42, (730, 650), pop(lt, 0.35, 0.3)))
    g.append(caption(['MEET THE VILLAIN:', '*THE OUTDATED SITE.*'], lt))
    return ''.join(g)

def scene3(lt, t):
    g = []
    a = []
    a.append(customer(270, 1286, 1.45, t, 'look', 'squint'))
    a.append(tag(192, 322, 'example customer', 26, WHITE, INK))
    a.append(sfx(378, 432, 'SQUINT', 32, 102, 68, pop(lt, 0.5, 0.3), rot=-8, fill=WHITE, txt=BLUE, seed=9, box=(50, 270, 520, 1330), avoid=((62, 296, 322, 348),)))
    g.append(panel(3, 50, 270, 470, 1060, '#FFC9A8', ''.join(a), pattern='htPeach'))
    b = []
    tapk = clamp((lt - 1.1) / 0.4)
    broken = lt > 1.55
    scr = (lambda x, y, w, h: site_404(x, y, w, h)) if broken else (lambda x, y, w, h: old_site(x, y, w, h, tapk, t))
    shake = 6 * math.sin(lt * 60) * clamp(1 - (lt - 1.55) / 0.3) if broken else 0
    b.append(f'<g transform="translate({shake:.1f},0)">' + phone(785, 736, 380, 640, scr, 3) + '</g>')
    b.append(sfx(785, 1194, 'KLUNK!', 44, 132, 80, pop(lt, 1.55, 0.3), rot=-5, seed=11, box=(540, 270, 1030, 1330), avoid=((595, 416, 987, 1068),)))
    g.append(panel(3, 540, 270, 490, 1060, '#BFF0D4', ''.join(b), pattern='htMint'))
    g.append(caption(['TINY TEXT. A DEAD LINK.', 'HE SQUINTS, TAPS... *NOTHING.*'], lt))
    return ''.join(g)

def scene4(lt, t):
    g = []
    inner = []
    inner.append(customer(250, 1290, 1.42, t, 'look', 'worried'))
    # zoom circle on his phone
    zx, zy, zr = 760, 850, 220
    swipe = clamp((lt - 1.6) / 0.35)
    def scr(x, y, w, h):
        return (f'<g transform="translate({-w*ease(swipe):.1f},0)">{nocall_site(x, y, w, h)}</g>'
                f'<g transform="translate({w*(1-ease(swipe)):.1f},0)">{booked_site(x, y, w, h)}</g>')
    inner.append(f'<circle cx="{zx+10}" cy="{zy+12}" r="{zr}" fill="{INK}"/>'
                 f'<clipPath id="zoom4"><circle cx="{zx}" cy="{zy}" r="{zr}"/></clipPath>'
                 f'<g clip-path="url(#zoom4)"><rect x="{zx-zr}" y="{zy-zr}" width="{2*zr}" height="{2*zr}" fill="#FFE3EA"/>'
                 + phone(zx, zy + 160, 360, 720, scr, 4) + '</g>'
                 f'<circle cx="{zx}" cy="{zy}" r="{zr}" fill="none" stroke="{INK}" stroke-width="9"/>')
    # zoom lines from the phone in his hand to the circle
    inner.append(f'<path d="M{250+28*1.42+30:.0f},{1290-420*1.42:.0f} L{zx-zr+34},{zy-110}" stroke="{INK}" stroke-width="4" stroke-dasharray="12 10"/>')
    inner.append(sfx(790, 1206, 'SWIPE!', 40, 118, 74, pop(lt, 1.6, 0.3), rot=5, fill=WHITE, txt=GREEN, seed=13, box=(50, 270, 1030, 1330), avoid=((540, 630, 980, 1082),)))
    # villain peeks and laughs, top right
    vb = 6 * math.sin(t * 9)
    inner.append(villain(880, 420 + vb, 0.46, t, rot=8))
    hk = pop(lt, 0.9, 0.3)
    if hk > 0:
        inner.append(f'<g opacity="{hk:.2f}">' + TO(880, 572, 'HA HA!', 'CBangers', 46, RED, sw=8) + '</g>')
    g.append(panel(4, 50, 270, 980, 1060, '#FFF1C1', ''.join(inner), pattern='htCream'))
    g.append(bubble(380, 420, ["WHERE'S THE", 'CALL BUTTON?'], 36, (282, 560), pop(lt, 0.3, 0.3), think=True))
    g.append(caption(['NO CALL BUTTON?', 'SO HE *BOOKS SOMEONE ELSE.*'], lt))
    return ''.join(g)

def scene5(lt, t):
    g = []
    inner = []
    hit = 0.55
    inner.append(rays(700, 720, 26, 1400, YEL if lt > hit else '#FFF0B3', t * 12, 0.9))
    inner.append(f'<rect x="50" y="270" width="980" height="1060" fill="url(#htCream)"/>')
    # speed lines while she flies in
    if lt < hit + 0.3:
        for i in range(9):
            yy = 600 + i * 66
            inner.append(f'<path d="M90,{yy} h{200+((i*97)%140)}" stroke="{INK}" stroke-width="6" stroke-linecap="round" opacity="{clamp(1-(lt-hit)/0.3):.2f}"/>')
    vx, vy = 770, 660
    if lt < hit:
        inner.append(villain(vx, vy + 8 * math.sin(t * 3), 0.95, t, rot=4))
    else:
        sk = clamp((lt - hit - 0.12) / 0.8)
        if sk <= 0:
            inner.append(villain(vx + 20, vy, 0.95, t, mood='shock', glitch=False, rot=10))
        else:
            inner.append(villain_shatter(5, vx + 20, vy, 0.95, t, ease(sk)))
            inner.append(pixels(vx, vy, t, ease(sk)))
    hx = lerp(-260, 352, ease(lt / hit))
    inner.append(hero(hx, 1246, 1.24, t, 'punch', lean_cape=-60, expr='shout' if lt < 1.4 else 'smile'))
    if 0 < lt - hit < 0.12:
        inner.append(f'<rect x="50" y="270" width="980" height="1060" fill="{WHITE}" opacity="0.7"/>')
    g.append(panel(5, 50, 270, 980, 1060, WHITE, ''.join(inner), rot=0.8))
    g.append(sfx(726, 462, 'POW!', 92, 184, 128, pop(lt, hit, 0.25), rot=-7, seed=21, n=16, box=(50, 270, 1030, 1330)))
    g.append(bubble(262, 440, ['NOT ON MY', 'WATCH!'], 40, (330, 560), pop(lt, 1.35, 0.3)))
    g.append(caption(['THEN A FRESH REDESIGN', '*SWOOPS IN!*'], lt))
    return ''.join(g)

def scene6(lt, t):
    g = []
    inner = []
    k = ease((lt - 1.65) / 0.45)
    inner.append(customer(290, 1290, 1.46, t, 'ear', 'smile', k))
    tapk = clamp((lt - 1.15) / 0.4)
    calling = clamp((lt - 1.5) / 0.25)
    inner.append(phone(790, 800, 410, 770, lambda x, y, w, h: new_site(x, y, w, h, tapk, calling, t), 6))
    inner.append(tag(790, 1236, 'example site', 26, WHITE, INK))
    g.append(panel(6, 50, 300, 980, 1020, '#FFF6D6', ''.join(inner), pattern='htCream'))
    g.append(narration(76, 326, 'THE NEXT DAY...', 34, pop(lt, 0.0, 0.3)))
    g.append(sfx(470, 488, 'RING!', 34, 92, 62, pop(lt, 1.9, 0.25) * (1 if (lt * 4) % 1 < 0.75 else 0.92), rot=-8, fill=YEL, txt=GREEN, seed=31, box=(50, 300, 1030, 1320), avoid=((76, 326, 380, 404), (585, 415, 1007, 1197))))
    g.append(caption(['BIG TEXT. LINKS THAT WORK.', 'A BIG CALL BUTTON. *HE CALLS YOU.*'], lt))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    k = ease(lt / 0.5)
    lw = 620; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{282 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    a = pop(lt, 0.25, 0.4); b = pop(lt, 0.45, 0.4)
    g.append(f'<g opacity="{a:.2f}" transform="translate(540,640) scale({0.7+0.3*back(a):.3f})">' + TO(0, 0, 'NEED A HERO', 'CBangers', 124, YEL, sw=12, shadow=7) + '</g>')
    g.append(f'<g opacity="{b:.2f}">' + TO(540, 748, 'FOR YOUR WEBSITE?', 'CBangers', 92, WHITE, sw=10, shadow=6) + '</g>')
    bk = pop(lt, 0.7, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    bw = tw('Send me a DM', 'CMontXB', 54) + 120
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,880) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="{-bw/2+9:.1f}" y="-58" width="{bw:.1f}" height="120" rx="60" fill="{INK}"/>'
             f'<rect x="{-bw/2:.1f}" y="-66" width="{bw:.1f}" height="120" rx="60" fill="{YEL}" stroke="{INK}" stroke-width="7"/>'
             + T(0, 13, 'Send me a DM', 'CMontXB', 54, INK) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + TO(540, 1010, 'thirdhandai.com', 'CMontXB', 44, WHITE, sw=8) + '</g>')
    hk = ease((lt - 0.2) / 0.5)
    g.append(hero(540, 1630 + 300 * (1 - hk), 0.98, t, 'hips', lean_cape=6 * math.sin(t * 2)))
    for (sx, sy, r, ph) in ((250, 1260, 22, 0), (830, 1210, 28, 1.3), (180, 1480, 16, 2.2), (900, 1460, 18, 0.7)):
        sc = 0.6 + 0.4 * abs(math.sin(t * 3 + ph))
        g.append(f'<g transform="translate({sx},{sy}) scale({sc:.2f})"><polygon points="{burst_pts(0, 0, r*1.6, r*1.6, 4, 2, jag=0.3)}" fill="{YEL}" stroke="{INK}" stroke-width="4"/></g>')
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

DEFS = ('<defs>'
        + halftone('htPage', INK, 0.08, 3.2, 20)
        + halftone('htMast', '#B3202D', 0.9, 6, 22)
        + halftone('htSky', WHITE, 0.6, 3.5, 22)
        + halftone('htPink', '#FFFFFF', 0.12, 4, 20)
        + halftone('htPurp', '#9E7BFF', 0.5, 5, 24)
        + halftone('htPeach', '#FF9E7A', 0.6, 5, 24)
        + halftone('htMint', '#7FD8A6', 0.6, 5, 24)
        + halftone('htCream', '#FFD98A', 0.6, 5, 24)
        + halftone('htGreen', '#0E5E40', 0.6, 4, 18)
        + '<pattern id="oldTile" width="40" height="40" patternUnits="userSpaceOnUse"><rect width="40" height="40" fill="#F3E9FF"/>'
          '<path d="M0,20 h40 M20,0 v40" stroke="#E2D0FF" stroke-width="3"/></pattern>'
        + '</defs>')

def wipe_clip(sid, k):
    e = lerp(-420, 1500, ease(k))
    return f'<clipPath id="wipe{sid}"><polygon points="-500,0 {e+260:.1f},0 {e-260:.1f},{H} -500,{H}"/></clipPath>', e

TNOW = [9.0]
_cap_orig = caption
def caption(*a, **k):
    s = _cap_orig(*a, **k)
    g = max(0.0, min(1.0, (TNOW[0] - 0.7) / 0.3))
    return s if g >= 1.0 else (f'<g opacity="{g:.3f}">' + s + '</g>' if g > 0 else '')
def frame_svg(t):
    t_real = t
    TNOW[0] = t_real
    S1 = SCENES[0][1]
    OFF = float(os.environ.get('OFF', '1.0'))
    t2 = t_real if t_real >= S1 else OFF + t_real * (S1 - OFF) / S1
    return _frame_svg_orig(t2)
def _frame_svg_orig(t):
    _clip[0] = 0
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    lt = t - s
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
    if i > 0 and lt < WIPE:
        p = i - 1
        parts.append(page_bg(p, t) + SCENE_FN[p](t - SCENES[p][0], t))
        cp, edge = wipe_clip(i, lt / WIPE)
        parts.append(cp + f'<g clip-path="url(#wipe{i})">' + page_bg(i, t) + SCENE_FN[i](lt, t) + '</g>')
        parts.append(f'<path d="M{edge+260:.1f},0 L{edge-260:.1f},{H}" stroke="{INK}" stroke-width="14"/>')
    else:
        parts.append(page_bg(i, t) + SCENE_FN[i](lt, t))
    parts.append(masthead(t))
    parts.append(street(t))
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
