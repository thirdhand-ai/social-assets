#!/usr/bin/env python3
"""Third Hand AI reel: "Final Boss: The No-Show" (modern 3D-cartoon video game boss fight).
Topic: appointment no-shows; fixes = 24-hour reminders, one-tap confirm/reschedule, waitlist.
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

INK = '#151233'; WHITE = '#FFFFFF'; YEL = '#FFD23F'; YELD = '#E8A915'; RED = '#FF4D5E'; REDD = '#C92A3E'
HPG = '#3DDC84'; HPGD = '#1A9E58'; BLUE = '#2A73D9'; BLUEL = '#5B9BF0'; GREEN = '#1A845C'; GREENL = '#2BB37D'
PURP = '#7B4DFF'; PURPD = '#4A22B8'; CYAN = '#36D6E7'; AMBER = '#FF9F1C'; CREAM = '#FFF6E2'; SLATE = '#E9ECF5'
GREY = '#8C90A8'

SCENES = [(0.0, 3.95), (3.95, 7.09), (7.09, 12.33), (12.33, 16.98), (16.98, 22.98), (22.98, 28.63), (28.63, 32.42)]
DUR = SCENES[-1][1]
FADE = 0.35
HUD_H = 290
FLOOR_Y = 1600
GROUND = 1270
STAGES = ['FINAL BOSS', 'STAGE 1: MONDAY', 'ATTACK 1: FORGOT', 'ATTACK 2: COMBO', 'POWER-UPS', 'FINISHER', 'STAGE CLEAR']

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
    """Text vertically centred on cy, checked to fit maxw."""
    fit(s, font, size, maxw)
    return T(cx, cy + size * 0.36, s, font, size, fill, anchor, extra)

def popg(k, cx, cy, inner):
    """Scale-in group around (cx, cy) with back easing."""
    if k <= 0: return ''
    s = back(k)
    return f'<g opacity="{clamp(k * 1.6):.2f}" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f}) translate({-cx:.1f},{-cy:.1f})">{inner}</g>'

# ---------------- 3D-cartoon building blocks ----------------
def panel(x, y, w, h, r, fill, stroke=INK, sw=7, sh=14, hi=True):
    g = [f'<rect x="{x:.1f}" y="{y+sh:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="#000000" opacity="0.28"/>',
         f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>']
    if hi:
        g.append(f'<rect x="{x+14:.1f}" y="{y+10:.1f}" width="{w-28:.1f}" height="{min(h*0.22, 46):.1f}" rx="{min(r, 20)}" fill="#FFFFFF" opacity="0.18"/>')
    return ''.join(g)

def pill(cx, cy, text, fill, color=WHITE, size=36, font='BLilita', pad=30, h=None, sw=6):
    w = tw(text, font, size) + 2 * pad; h = h or size + 30
    return (f'<rect x="{cx-w/2:.1f}" y="{cy-h/2+6:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="#000000" opacity="0.28"/>'
            f'<rect x="{cx-w/2:.1f}" y="{cy-h/2:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{fill}" stroke="{INK}" stroke-width="{sw}"/>'
            + T(cx, cy + size * 0.36, text, font, size, color))

def check_icon(x, y, s=1.0, c=WHITE, w=7):
    return f'<path d="M{x-13*s:.1f},{y:.1f} L{x-4*s:.1f},{y+10*s:.1f} L{x+14*s:.1f},{y-11*s:.1f}" stroke="{c}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'

def star(cx, cy, r1, r2, n=5, rot=-90):
    pts = []
    for k in range(2 * n):
        r = r1 if k % 2 == 0 else r2
        a = math.radians(rot + 180 * k / n)
        pts.append(f'{cx + r*math.cos(a):.1f},{cy + r*math.sin(a):.1f}')
    return ' '.join(pts)

def sparkle(x, y, r, t, ph=0, c=YEL):
    k = 0.55 + 0.45 * math.sin(t * 6 + ph)
    rr = r * k
    return f'<polygon points="{star(x, y, rr, rr*0.32, 4, -90)}" fill="{c}"/>'

def coin(cx, cy, r, t, ph=0):
    sx = abs(math.cos(t * 3 + ph)) * 0.85 + 0.15
    return (f'<g transform="translate({cx:.1f},{cy:.1f}) scale({sx:.3f},1)">'
            f'<circle cx="0" cy="0" r="{r}" fill="{YELD}" stroke="{INK}" stroke-width="5"/>'
            f'<circle cx="0" cy="0" r="{r*0.72:.1f}" fill="{YEL}"/>'
            f'<polygon points="{star(0, 1, r*0.46, r*0.2)}" fill="{YELD}"/></g>')

# ---------------- people ----------------
PEOPLE = {
    # owner of the example barbershop
    'O': dict(skin='#7A4A2C', hair='#16100C', style='fade', beard=True, top='apron', shirt='#F4F1EA', apron='#1F8F86',
              pants='#2B3550', shoes='#F1EEE6', sole='#C9C3B6', short=True),
    # a customer on the waitlist
    'D': dict(skin='#E3B48C', hair='#4A2E1C', style='wavy', beard=False, top='hoodie', shirt='#1A845C', apron=None,
              pants='#C9B48A', shoes='#2B2D36', sole='#15161B', short=False),
}
POSES = {
    'relax': (((-82, -388), (-80, -306)), ((82, -388), (80, -306))),
    'hips':  (((-112, -386), (-64, -318)), ((112, -386), (64, -318))),
}

def arm(sh, el, hd, sleeve, skin, short):
    d = f'M{sh[0]:.1f},{sh[1]:.1f} L{el[0]:.1f},{el[1]:.1f} L{hd[0]:.1f},{hd[1]:.1f}'
    g = [f'<path d="{d}" stroke="{INK}" stroke-width="46" fill="none" stroke-linecap="round" stroke-linejoin="round"/>']
    if short:
        g.append(f'<path d="{d}" stroke="{skin}" stroke-width="36" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
        mx, my = lerp(sh[0], el[0], 0.55), lerp(sh[1], el[1], 0.55)
        ds = f'M{sh[0]:.1f},{sh[1]:.1f} L{mx:.1f},{my:.1f}'
        g.append(f'<path d="{ds}" stroke="{INK}" stroke-width="52" fill="none" stroke-linecap="round"/>'
                 f'<path d="{ds}" stroke="{sleeve}" stroke-width="42" fill="none" stroke-linecap="round"/>')
    else:
        g.append(f'<path d="{d}" stroke="{sleeve}" stroke-width="36" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    g.append(f'<circle cx="{hd[0]:.1f}" cy="{hd[1]:.1f}" r="16" fill="{skin}" stroke="{INK}" stroke-width="5"/>')
    return ''.join(g)

def person(x, y, s, who, t, pose='relax', mouth='smile', ph=0.0, brow='normal', L=None, R=None, shadow=True):
    """Front-facing figure, 600 units tall, origin between the feet on the ground.
    Hips at -300, so the legs are half of the height."""
    p = PEOPLE[who]
    sk = p['skin']
    Lp, Rp = POSES.get(pose, POSES['relax'])
    if pose == 'wave':
        w = 14 * math.sin(t * 7 + ph)
        Lp, Rp = ((-82, -388), (-80, -306)), ((128, -456), (146 + w, -566))
    elif pose == 'cheer':
        w = 8 * math.sin(t * 8 + ph)
        Lp, Rp = ((-122, -498), (-114, -598 - w)), ((122, -498), (114, -598 - w))
    if L: Lp = L
    if R: Rp = R
    bob = 2.5 * math.sin(t * 2.2 + ph)
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">']
    if shadow:
        g.append(f'<ellipse cx="0" cy="4" rx="100" ry="15" fill="#000000" opacity="0.30"/>')
    # legs
    pel = 'M-50,-318 L50,-318 L50,-274 Q30,-254 0,-262 Q-30,-254 -50,-274 Z'
    legs = [((-24, -300), (-26, -152), (-27, -22)), ((24, -300), (26, -152), (27, -22))]
    for pts in legs:
        g.append(f'<path d="M{pts[0][0]},{pts[0][1]} L{pts[1][0]},{pts[1][1]} L{pts[2][0]},{pts[2][1]}" stroke="{INK}" stroke-width="56" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    g.append(f'<path d="{pel}" fill="{p["pants"]}" stroke="{INK}" stroke-width="10" stroke-linejoin="round"/>')
    for pts in legs:
        g.append(f'<path d="M{pts[0][0]},{pts[0][1]} L{pts[1][0]},{pts[1][1]} L{pts[2][0]},{pts[2][1]}" stroke="{p["pants"]}" stroke-width="46" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    g.append(f'<path d="M-46,-152 Q-26,-146 -6,-152 M6,-152 Q26,-146 46,-152" stroke="#000000" stroke-width="3" fill="none" opacity="0.18"/>')
    for sx in (-1, 1):
        ax = 27 * sx
        lo, hi = (ax - 42, ax + 26) if sx < 0 else (ax - 26, ax + 42)
        g.append(f'<path d="M{lo},-4 L{lo},-14 Q{lo},-40 {ax-10},-40 L{ax+10},-40 Q{hi},-40 {hi},-14 L{hi},-4 Z" fill="{p["shoes"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<rect x="{lo-2}" y="-11" width="{hi-lo+4}" height="13" rx="5" fill="{p["sole"]}" stroke="{INK}" stroke-width="4"/>')
    # upper body
    g.append(f'<g transform="translate(0,{bob:.2f})">')
    g.append(f'<rect x="-15" y="-512" width="30" height="44" fill="{sk}" stroke="{INK}" stroke-width="5"/>')
    torso = 'M-58,-480 Q-68,-476 -68,-448 L-58,-288 L58,-288 L68,-448 Q68,-476 58,-480 Q30,-490 0,-490 Q-30,-490 -58,-480 Z'
    if p['top'] == 'apron':
        g.append(f'<path d="{torso}" fill="{p["shirt"]}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
        g.append(f'<path d="M-18,-488 Q0,-470 18,-488" stroke="{INK}" stroke-width="4" fill="none"/>')
        ap = p['apron']
        g.append(f'<path d="M-30,-486 L-40,-440 M30,-486 L40,-440" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>'
                 f'<path d="M-30,-486 L-40,-440 M30,-486 L40,-440" stroke="{hexmix(ap, INK, 0.25)}" stroke-width="6" stroke-linecap="round"/>')
        g.append(f'<path d="M-44,-444 L44,-444 L60,-236 Q0,-226 -60,-236 Z" fill="{ap}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
                 f'<path d="M-62,-360 H62" stroke="{INK}" stroke-width="5" opacity="0.0"/>'
                 f'<rect x="-34" y="-388" width="68" height="50" rx="10" fill="{hexmix(ap, "#FFFFFF", 0.12)}" stroke="{INK}" stroke-width="4"/>'
                 f'<rect x="-22" y="-404" width="10" height="26" rx="3" fill="{YEL}" stroke="{INK}" stroke-width="3"/>'
                 f'<rect x="4" y="-400" width="18" height="22" rx="4" fill="#C9CFDD" stroke="{INK}" stroke-width="3"/>')
    else:
        hc = p['shirt']
        g.append(f'<path d="M-46,-494 Q0,-462 46,-494 Q52,-468 30,-456 Q0,-446 -30,-456 Q-52,-468 -46,-494 Z" fill="{hexmix(hc, INK, 0.25)}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
        g.append(f'<path d="{torso}" fill="{hc}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
        g.append(f'<path d="M-12,-470 L-14,-420 M12,-470 L14,-420" stroke="{WHITE}" stroke-width="4" stroke-linecap="round"/>'
                 f'<path d="M-40,-352 L40,-352 L48,-310 L-48,-310 Z" fill="{hexmix(hc, INK, 0.15)}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                 f'<rect x="-60" y="-306" width="120" height="18" rx="6" fill="{hexmix(hc, INK, 0.3)}" stroke="{INK}" stroke-width="5"/>')
    # head
    for ex in (-42, 42):
        g.append(f'<circle cx="{ex}" cy="-548" r="11" fill="{sk}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<ellipse cx="0" cy="-550" rx="42" ry="48" fill="{sk}" stroke="{INK}" stroke-width="6"/>')
    hc = p['hair']
    if p['style'] == 'fade':
        g.append(f'<path d="M-42,-562 Q-46,-606 0,-608 Q46,-606 42,-562 Q32,-584 0,-586 Q-32,-584 -42,-562 Z" fill="{hc}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                 f'<path d="M-42,-562 L-40,-548 M42,-562 L40,-548" stroke="{hc}" stroke-width="6" opacity="0.55"/>')
    else:
        g.append(f'<path d="M-46,-546 Q-54,-612 0,-614 Q54,-612 46,-546 Q42,-576 18,-584 Q4,-570 -12,-582 Q-30,-572 -38,-584 Q-46,-570 -46,-546 Z" fill="{hc}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    if p['beard']:
        g.append(f'<path d="M-41,-548 Q-42,-500 0,-497 Q42,-500 41,-548 L35,-546 Q32,-510 0,-509 Q-32,-510 -35,-546 Z" fill="{hc}"/>')
    blink = ((t + ph) % 3.3) < 0.12
    if blink:
        g.append(f'<path d="M-22,-546 h12 M10,-546 h12" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    else:
        g.append(f'<ellipse cx="-16" cy="-547" rx="5.5" ry="7.5" fill="{INK}"/><ellipse cx="16" cy="-547" rx="5.5" ry="7.5" fill="{INK}"/>'
                 f'<circle cx="-14.5" cy="-550" r="2" fill="{WHITE}"/><circle cx="17.5" cy="-550" r="2" fill="{WHITE}"/>')
    if brow == 'worried':
        g.append(f'<path d="M-28,-562 L-8,-568 M28,-562 L8,-568" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    elif brow == 'focus':
        g.append(f'<path d="M-28,-570 L-8,-564 M28,-570 L8,-564" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    else:
        g.append(f'<path d="M-27,-565 Q-17,-571 -7,-566 M7,-566 Q17,-571 27,-565" stroke="{INK}" stroke-width="5" stroke-linecap="round" fill="none"/>')
    g.append(f'<path d="M-2,-538 Q4,-530 -2,-526" stroke="{INK}" stroke-width="3.5" fill="none" stroke-linecap="round" opacity="0.6"/>')
    g.append(f'<circle cx="-27" cy="-530" r="7" fill="#E8836A" opacity="0.35"/><circle cx="27" cy="-530" r="7" fill="#E8836A" opacity="0.35"/>')
    if mouth == 'open':
        g.append(f'<path d="M-14,-519 Q0,-500 14,-519 Z" fill="#7A2A1E" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    elif mouth == 'flat':
        g.append(f'<path d="M-10,-516 h20" stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/>')
    else:
        g.append(f'<path d="M-13,-519 Q0,-508 13,-519" stroke="{INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
    sleeve = p['shirt']
    g.append(arm((-56, -470), Lp[0], Lp[1], sleeve, sk, p['short']))
    g.append(arm((56, -470), Rp[0], Rp[1], sleeve, sk, p['short']))
    g.append('</g></g>')
    return ''.join(g)

# ---------------- the boss ----------------
def boss(cx, cy, s, t, mood='angry', flash=0.0, spin=0.0):
    """Cartoon creature, origin = body centre. Body spans x -150..150, y -190 (horns)..150 at s=1.
    Arms reach to x +-195."""
    w1 = 10 * math.sin(t * 5); w2 = 10 * math.sin(t * 5 + 2)
    body = (f'M-150,10 C-150,-190 150,-190 150,10 L150,118 Q113,{150+w1:.1f} 75,118 Q38,{150+w2:.1f} 0,118 '
            f'Q-38,{150+w1:.1f} -75,118 Q-113,{150+w2:.1f} -150,118 Z')
    g = [f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({spin:.1f}) scale({s:.3f})">']
    # arms (stubby, attached to the body)
    for sx in (-1, 1):
        wav = 8 * math.sin(t * 4 + sx)
        g.append(f'<ellipse cx="{sx*168}" cy="{30+wav:.1f}" rx="30" ry="44" fill="url(#bossg)" stroke="{INK}" stroke-width="7"/>')
    for sx in (-1, 1):
        g.append(f'<path d="M{sx*58},-118 Q{sx*70},-168 {sx*96},-188 Q{sx*104},-150 {sx*102},-104 Z" fill="{YEL}" stroke="{INK}" stroke-width="7" stroke-linejoin="round"/>')
    g.append(f'<path d="{body}" fill="url(#bossg)" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>')
    g.append(f'<ellipse cx="-72" cy="-92" rx="44" ry="22" fill="#FFFFFF" opacity="0.33" transform="rotate(-28 -72 -92)"/>')
    # face
    if mood == 'ko':
        for ex in (-52, 52):
            g.append(f'<path d="M{ex-22},-92 L{ex+22},-48 M{ex+22},-92 L{ex-22},-48" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>')
        g.append(f'<path d="M-46,4 Q-30,-10 -15,4 Q0,18 15,4 Q30,-10 46,4" stroke="{INK}" stroke-width="8" fill="none" stroke-linecap="round"/>')
    else:
        look = 6 * math.sin(t * 1.7)
        for ex in (-52, 52):
            g.append(f'<ellipse cx="{ex}" cy="-70" rx="34" ry="38" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>'
                     f'<circle cx="{ex+look-6:.1f}" cy="-64" r="16" fill="{INK}"/><circle cx="{ex+look-12:.1f}" cy="-70" r="5" fill="{WHITE}"/>')
        g.append(f'<path d="M-90,-124 L-28,-106 M90,-124 L28,-106" stroke="{INK}" stroke-width="14" stroke-linecap="round"/>')
        g.append(f'<path d="M-58,-6 Q0,40 58,-6 Q0,14 -58,-6 Z" fill="#2A0E3F" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>'
                 f'<path d="M-36,0 L-26,18 L-16,4 Z M36,0 L26,18 L16,4 Z" fill="{WHITE}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>')
    # belly clock (time it steals)
    a1 = t * 360 * 1.3; a2 = t * 360 * 0.2
    g.append(f'<circle cx="0" cy="72" r="36" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>')
    for k in range(4):
        a = math.radians(90 * k)
        g.append(f'<circle cx="{26*math.cos(a):.1f}" cy="{72+26*math.sin(a):.1f}" r="3.5" fill="{INK}"/>')
    g.append(f'<path d="M0,72 L0,48" stroke="{INK}" stroke-width="6" stroke-linecap="round" transform="rotate({a1:.1f} 0 72)"/>'
             f'<path d="M0,72 L0,56" stroke="{RED}" stroke-width="7" stroke-linecap="round" transform="rotate({a2:.1f} 0 72)"/>'
             f'<circle cx="0" cy="72" r="5" fill="{INK}"/>')
    if flash > 0:
        g.append(f'<path d="{body}" fill="#FFFFFF" opacity="{0.75*flash:.2f}"/>')
    g.append('</g>')
    return ''.join(g)

def ground_shadow(cx, rx, op=0.3):
    return f'<ellipse cx="{cx:.1f}" cy="{GROUND+4}" rx="{rx:.1f}" ry="{rx*0.14:.1f}" fill="#000000" opacity="{op:.2f}"/>'

# ---------------- HUD (top band) ----------------
def hp_owner(t):
    steps = [(7.1, 0.8), (8.1, 0.6), (10.5, 0.45), (11.3, 0.33), (12.1, 0.2), (14.0, 0.5), (14.8, 0.75), (15.6, 1.0)]
    v = 1.0
    for at, val in steps:
        v = lerp(v, val, ease((t - at) / 0.35))
    return v

def hp_boss(t):
    steps = [(17.9, 0.68), (18.4, 0.36), (18.9, 0.0)]
    v = 1.0
    for at, val in steps:
        v = lerp(v, val, ease((t - at) / 0.3))
    return v

def hp_bar(x, y, w, h, frac, t, right=False, cid='a'):
    g = [f'<rect x="{x}" y="{y+6}" width="{w}" height="{h}" rx="{h/2}" fill="#000000" opacity="0.35"/>',
         f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="#2A2452" stroke="{INK}" stroke-width="6"/>']
    iw = (w - 12) * clamp(frac)
    ih = h - 12
    if iw > ih * 0.6:
        ix = x + 6 + ((w - 12) - iw if right else 0)
        low = frac < 0.36 and not right
        c1, c2 = (RED, REDD) if low else ((PURP, PURPD) if right else (HPG, HPGD))
        if low:
            c1 = hexmix(RED, '#FF97A1', 0.5 + 0.5 * math.sin(t * 10))
        g.append(f'<clipPath id="hc{cid}"><rect x="{ix:.1f}" y="{y+6}" width="{iw:.1f}" height="{ih}" rx="{ih/2}"/></clipPath>')
        g.append(f'<g clip-path="url(#hc{cid})"><rect x="{ix:.1f}" y="{y+6}" width="{iw:.1f}" height="{ih}" fill="{c2}"/>'
                 f'<rect x="{ix:.1f}" y="{y+6}" width="{iw:.1f}" height="{ih*0.5:.1f}" fill="{c1}"/>')
        sx = x + ((t * 260) % (w + 160)) - 80
        g.append(f'<polygon points="{sx:.1f},{y+6} {sx+34:.1f},{y+6} {sx+14:.1f},{y+6+ih} {sx-20:.1f},{y+6+ih}" fill="#FFFFFF" opacity="0.35"/></g>')
    return ''.join(g)

def portrait(cx, cy, r, inner, ring, t, cid):
    return (f'<circle cx="{cx}" cy="{cy+6}" r="{r}" fill="#000000" opacity="0.35"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{ring}" stroke="{INK}" stroke-width="6"/>'
            f'<clipPath id="pc{cid}"><circle cx="{cx}" cy="{cy}" r="{r-12}"/></clipPath>'
            f'<circle cx="{cx}" cy="{cy}" r="{r-12}" fill="#2E2766"/>'
            f'<g clip-path="url(#pc{cid})">{inner}</g>')

O_SCN = [(0.0, 3.0), (3.0, 6.5), (6.5, 10.0), (10.0, 13.5), (13.5, 17.5), (17.5, 21.0), (21.0, 24.5)]
def UT(t):
    # map the current (voice-timed) clock back to the original clock the health bars were keyed to
    for (a, b), (oa, ob) in zip(SCENES, O_SCN):
        if t < b: return oa + max(0.0, min(t - a, ob - oa - 0.05))
    return t - SCENES[-1][0] + O_SCN[-1][0]

def hud(t, i):
    t = UT(t)
    g = ['<rect x="0" y="0" width="1080" height="290" fill="url(#hudg)"/>',
         '<rect x="0" y="284" width="1080" height="6" fill="#000000" opacity="0.35"/>']
    # player
    g.append(portrait(96, 122, 66, person(96, 122 + 0.62 * 560, 0.62, 'O', t, shadow=False), HPG, t, 'o'))
    g.append(T(178, 86, 'OWNER', 'BLilita', 40, WHITE, 'start'))
    g.append(hp_bar(178, 104, 288, 42, hp_owner(t), t, False, 'o'))
    # boss
    ko = t >= 19.2
    g.append(portrait(984, 122, 66, boss(984, 136, 0.30, t, 'ko' if ko else 'angry'), PURP, t, 'b'))
    g.append(T(902, 86, 'THE NO-SHOW', 'BLilita', 40, WHITE, 'end'))
    fit('THE NO-SHOW', 'BLilita', 40, 300)
    g.append(hp_bar(614, 104, 288, 42, hp_boss(t), t, True, 'b'))
    # round timer
    secs = max(0, 99 - int(t * 2))
    pul = 1 + 0.04 * math.sin(t * 6)
    g.append(f'<g transform="translate(540,124) scale({pul:.3f})"><circle cx="0" cy="6" r="48" fill="#000000" opacity="0.35"/>'
             f'<circle cx="0" cy="0" r="48" fill="{YEL}" stroke="{INK}" stroke-width="6"/>'
             f'<circle cx="0" cy="0" r="36" fill="none" stroke="{YELD}" stroke-width="4"/>'
             + T(0, 15, f'{secs:02d}', 'BRusso', 40, INK) + '</g>')
    # stage pill
    lab = STAGES[i]
    fit(lab, 'BLilita', 38, 520)
    pc = RED if i in (0, 2, 3) else (GREENL if i in (4, 6) else BLUE)
    g.append(pill(540, 236, lab, pc, WHITE, 38, h=64))
    if 10.3 < t < 13.6:
        k = 0.5 + 0.5 * math.sin(t * 10)
        g.append(f'<g opacity="{0.55 + 0.45*k:.2f}">' + pill(140, 236, 'LOW HP!', RED, WHITE, 34, pad=24, h=58) + '</g>')
    # twinkles in the free corner
    for j, (sx, sy) in enumerate(((850, 214), (930, 256), (1004, 238), (790, 262))):
        g.append(sparkle(sx, sy, 13, t, j * 1.7, '#FFFFFF' if j % 2 else YEL))
    return ''.join(g)

# ---------------- arena floor (bottom band) ----------------
def floor_band(t):
    g = [f'<rect x="0" y="{FLOOR_Y}" width="1080" height="{H-FLOOR_Y}" fill="url(#floorg)"/>',
         f'<clipPath id="flc"><rect x="0" y="1652" width="1080" height="{H-1652}"/></clipPath>',
         '<g clip-path="url(#flc)">']
    vx, vy = 540, 1420
    for k in range(-9, 10):
        bx = 540 + k * 150
        g.append(f'<path d="M{vx},{vy} L{bx},{H}" stroke="{CYAN}" stroke-width="3" opacity="0.35"/>')
    N = 7
    for k in range(N):
        f = ((k + t * 0.9) % N) / N
        y = 1652 + (H - 1652) * f * f
        g.append(f'<path d="M0,{y:.1f} H1080" stroke="{CYAN}" stroke-width="{2 + 3*f:.1f}" opacity="{0.15 + 0.4*f:.2f}"/>')
    g.append('</g>')
    # rail with chasing lights (lights stay inside the rail)
    g.append(f'<rect x="30" y="{FLOOR_Y+8}" width="1020" height="34" rx="17" fill="#241D52" stroke="{INK}" stroke-width="5"/>')
    for k in range(24):
        cx = 62 + k * 41.4
        on = (int(t * 10) - k) % 6 == 0
        g.append(f'<circle cx="{cx:.1f}" cy="{FLOOR_Y+25}" r="7" fill="{YEL if on else "#4B3F8F"}"/>')
    # coins ping-pong in their own lanes, inside the floor
    for j, (lane, spd, ph) in enumerate(((1730, 140, 0), (1806, 190, 300), (1876, 120, 650))):
        span = 1000 - 80
        u = (t * spd + ph) % (2 * span)
        cx = 80 + (u if u < span else 2 * span - u)
        g.append(coin(cx, lane, 24, t, j))
    return ''.join(g)

# ---------------- caption ----------------
def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

CAP_Y0, CAP_Y1 = 1318, 1556
def caption(lines, lt, size=46, hl=BLUE):
    k = pop(lt, 0.15, 0.4)
    if k <= 0: return ''
    x0, x1 = 60, 1020
    g = [panel(x0, CAP_Y0, x1 - x0, CAP_Y1 - CAP_Y0, 34, WHITE, sh=14, hi=False),
         f'<rect x="{x0+18}" y="{CAP_Y0+18}" width="{x1-x0-36}" height="{CAP_Y1-CAP_Y0-36}" rx="22" fill="none" stroke="{SLATE}" stroke-width="4"/>']
    n = len(lines); lh = size * 1.28
    cy = (CAP_Y0 + CAP_Y1) / 2
    for j, parts in enumerate(lines):
        total = sum(tw(p, 'BMontXB', size) for p, h in parts)
        assert total <= x1 - x0 - 90, f'caption too wide: {parts} {total:.0f}'
        y = cy + (j - (n - 1) / 2) * lh + size * 0.36
        spans = ''.join(f'<tspan fill="{hl if h else INK}">{esc(p)}</tspan>' for p, h in parts)
        g.append(f'<text x="540" y="{y:.1f}" font-family="BMontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    off = 30 * (1 - k)
    return f'<g opacity="{clamp(k*1.5):.2f}" transform="translate(0,{off:.1f})">' + ''.join(g) + '</g>'

# ---------------- props ----------------
SLOTS = [('9:00', 'Jordan'), ('10:00', 'Sam'), ('11:00', 'Priya'), ('1:00', 'Marcus'), ('2:00', 'Leah')]
SLOT_H, SLOT_GAP = 116, 16

def slot(x, y, w, time, name, state, t):
    h = SLOT_H
    styles = {'booked': (WHITE, INK), 'noshow': ('#EFEFF5', GREY), 'cancel': ('#FFF1DC', AMBER), 'waitlist': ('#E3F6EC', GREENL)}
    fill, edge = styles[state]
    g = []
    if state == 'noshow':
        g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="{fill}" stroke="{GREY}" stroke-width="5" stroke-dasharray="16 10"/>')
    else:
        g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="{fill}" stroke="{INK if state=="booked" else edge}" stroke-width="5"/>')
    # time pill
    g.append(f'<rect x="{x+12}" y="{y+26}" width="102" height="{h-52}" rx="{(h-52)/2}" fill="{BLUE}"/>')
    g.append(TC(x + 63, y + h / 2, time, 'BRusso', 27, WHITE, 78))
    nx = x + 124; nmax = w - 124 - 12 - 116 - 10
    cx0 = x + w - 12 - 116
    if state == 'booked':
        g.append(TC(nx, y + h / 2, name, 'BMontBold', 34, INK, nmax, 'start'))
        g.append(f'<circle cx="{cx0+58}" cy="{y+h/2}" r="30" fill="{GREENL}" stroke="{INK}" stroke-width="4"/>' + check_icon(cx0 + 58, y + h / 2, 1.1, WHITE, 7))
    elif state == 'noshow':
        g.append(TC(nx, y + h / 2, 'NO-SHOW', 'BLilita', 34, REDD, nmax, 'start'))
        g.append(f'<rect x="{cx0}" y="{y+30}" width="116" height="{h-60}" rx="{(h-60)/2}" fill="{RED}"/>' + TC(cx0 + 58, y + h / 2, '-1 HR', 'BLilita', 30, WHITE, 96))
    elif state == 'cancel':
        g.append(TC(nx, y + h / 2, 'CANCELED', 'BLilita', 32, '#B86A00', nmax, 'start'))
        k = 0.5 + 0.5 * math.sin(t * 9)
        g.append(f'<rect x="{cx0}" y="{y+30}" width="116" height="{h-60}" rx="{(h-60)/2}" fill="{hexmix(AMBER, "#FFC266", k)}"/>' + TC(cx0 + 58, y + h / 2, 'OPEN', 'BLilita', 30, WHITE, 96))
    else:
        g.append(TC(nx, y + h / 2, name, 'BMontBold', 34, INK, nmax, 'start'))
        g.append(f'<rect x="{cx0}" y="{y+30}" width="116" height="{h-60}" rx="{(h-60)/2}" fill="{GREENL}"/>' + TC(cx0 + 58, y + h / 2, 'FILLED', 'BLilita', 30, WHITE, 96))
    return ''.join(g)

CAL_W = 480
def calendar(x, y, states, t, names=None):
    names = names or {}
    w = CAL_W
    h = 120 + 64 + len(SLOTS) * SLOT_H + (len(SLOTS) - 1) * SLOT_GAP + 24
    g = [panel(x, y, w, h, 36, SLATE, sh=16, hi=False)]
    g.append(f'<path d="M{x+3.5},{y+110} V{y+36} Q{x+3.5},{y+3.5} {x+36},{y+3.5} H{x+w-36} Q{x+w-3.5},{y+3.5} {x+w-3.5},{y+36} V{y+110} Z" fill="{BLUE}"/>')
    g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="36" fill="none" stroke="{INK}" stroke-width="7"/>')
    g.append(f'<path d="M{x},{y+110} H{x+w}" stroke="{INK}" stroke-width="6"/>')
    g.append(TC(x + w / 2, y + 57, 'MONDAY', 'BLilita', 52, WHITE, w - 80))
    g.append(TC(x + w / 2, y + 148, 'Fade Factory (example)', 'BMontBold', 30, '#4A4F6A', w - 60))
    sy = y + 184
    for k, (tm, nm) in enumerate(SLOTS):
        g.append(slot(x + 20, sy + k * (SLOT_H + SLOT_GAP), w - 40, tm, names.get(k, nm), states[k], t))
    return ''.join(g), h

def orb(cx, cy, r, t, op=1.0):
    return (f'<g opacity="{op:.2f}"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="url(#orbg)" stroke="{INK}" stroke-width="5"/>'
            f'<circle cx="{cx-r*0.3:.1f}" cy="{cy-r*0.35:.1f}" r="{r*0.28:.1f}" fill="#FFFFFF" opacity="0.6"/></g>')

def phone(x, y, w, h):
    return (f'<rect x="{x}" y="{y+16}" width="{w}" height="{h}" rx="56" fill="#000000" opacity="0.3"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="56" fill="#2B2F45" stroke="{INK}" stroke-width="7"/>'
            f'<rect x="{x+20}" y="{y+20}" width="{w-40}" height="{h-40}" rx="40" fill="{WHITE}"/>'
            f'<rect x="{x+w/2-56}" y="{y+34}" width="112" height="22" rx="11" fill="#2B2F45"/>')

# ---------------- backgrounds ----------------
BGS = [('#2A1B6B', '#120B33'), ('#16336B', '#0D1838'), ('#3B1460', '#170A2E'), ('#5A1630', '#1E0A1A'),
       ('#0F4A52', '#08202A'), ('#3B1460', '#120B33'), ('#2A73D9', '#174A9C')]

def bg(i, t):
    c1, c2 = BGS[i]
    g = [f'<rect x="0" y="0" width="1080" height="1920" fill="url(#bgg{i})"/>']
    if i < 6:
        for j, (x, sw) in enumerate(((180, 0.0), (540, 1.3), (900, 2.6))):
            a = 9 * math.sin(t * 0.8 + sw)
            g.append(f'<polygon points="{x-40},300 {x+40},300 {x+200},1600 {x-200},1600" fill="#FFFFFF" opacity="0.045" transform="rotate({a:.1f} {x} 300)"/>')
    return ''.join(g)

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    # BOSS INCOMING banner with scrolling hazard stripes (clipped inside the banner)
    k = pop(lt, 0.05, 0.4)
    bx, by, bw, bh = 60, 330, 960, 112
    off = (t * 120) % 80
    stripes = ''.join(f'<polygon points="{bx + s - off:.1f},{by} {bx + s + 40 - off:.1f},{by} {bx + s - 20 - off:.1f},{by+bh} {bx + s - 60 - off:.1f},{by+bh}" fill="{INK}"/>' for s in range(0, bw + 160, 80))
    inner = (f'<rect x="{bx}" y="{by+12}" width="{bw}" height="{bh}" rx="28" fill="#000000" opacity="0.3"/>'
             f'<clipPath id="bannerc"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="28"/></clipPath>'
             f'<g clip-path="url(#bannerc)"><rect x="{bx}" y="{by}" width="{bw}" height="{bh}" fill="{YEL}"/>{stripes}</g>'
             f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="28" fill="none" stroke="{INK}" stroke-width="7"/>')
    tw0 = fit('BOSS INCOMING', 'BRusso', 50, 600)
    blink = 1.0
    inner += (f'<rect x="{540-tw0/2-40:.1f}" y="{by+18}" width="{tw0+80:.1f}" height="{bh-36}" rx="{(bh-36)/2}" fill="{hexmix(RED, REDD, 0.5 + 0.5*math.sin(t*9))}" stroke="{INK}" stroke-width="6"/>'
              f'<g opacity="{blink:.2f}">' + T(540, by + bh / 2 + 18, 'BOSS INCOMING', 'BRusso', 50, WHITE) + '</g>')
    g.append(popg(k, 540, by + bh / 2, inner))
    # title
    k2 = pop(lt, 0.3, 0.45)
    title = (T(540, 548, 'TIRED OF', 'BLilita', 96, WHITE, extra=f'stroke="{INK}" stroke-width="12" paint-order="stroke" stroke-linejoin="round"')
             + T(540, 672, 'NO-SHOWS?', 'BLilita', 150, YEL, extra=f'stroke="{INK}" stroke-width="16" paint-order="stroke" stroke-linejoin="round"'))
    fit('NO-SHOWS?', 'BLilita', 150, 960)
    g.append(popg(k2, 540, 610, title))
    # boss + owner
    k3 = pop(lt, 0.55, 0.5)
    bob = 14 * math.sin(t * 2.4)
    g.append(f'<g opacity="{clamp(k3*1.5):.2f}">' + ground_shadow(760, 150 - 0.3 * bob) + boss(760, 960 + bob, 0.92, t) + '</g>')
    k4 = pop(lt, 0.8, 0.45)
    g.append(f'<g opacity="{clamp(k4*1.5):.2f}">' + person(270, GROUND, 0.86, 'O', t, pose='hips', brow='focus', mouth='flat', ph=0.6) + '</g>')
    g.append(caption([cap('Meet the final boss of your'), cap('*appointment book.*')], lt - 0.6, size=52, hl=RED))
    return ''.join(g)

def scene2(lt, t):
    g = []
    k = pop(lt, 0.1, 0.45)
    g.append(f'<g opacity="{clamp(k*1.5):.2f}">' + person(270, GROUND, 0.9, 'O', t, pose='wave', ph=0.2) + '</g>')
    k2 = pop(lt, 0.4, 0.4)
    g.append(popg(k2, 270, 618, pill(270, 618, 'PLAYER 1', GREENL, WHITE, 38, h=64)))
    k3 = pop(lt, 0.3, 0.5)
    cal, ch = calendar(550, 340 + 40 * (1 - k3), ['booked'] * 5, t)
    g.append(f'<g opacity="{clamp(k3*1.5):.2f}">{cal}</g>')
    # sparkles in the gap above the player
    for j, (sx, sy) in enumerate(((150, 450), (390, 480), (270, 400))):
        g.append(f'<g opacity="{clamp(k2):.2f}">' + sparkle(sx, sy, 20, t, j * 2) + '</g>')
    g.append(caption([cap("Monday's book looks full."), cap('Then *the boss* shows up.')], lt))
    return ''.join(g)

def scene3(lt, t):
    g = []
    hits = [(0.6, 1), (1.6, 3)]
    states = ['booked'] * 5
    for at, idx in hits:
        if lt >= at: states[idx] = 'noshow'
    cal, ch = calendar(60, 340, states, t)
    g.append(cal)
    # flash on the hit slot (inside the slot)
    sy0 = 340 + 184
    for at, idx in hits:
        f = clamp(1 - (lt - at) / 0.35) if lt >= at else 0
        if f > 0:
            y = sy0 + idx * (SLOT_H + SLOT_GAP)
            g.append(f'<rect x="83" y="{y+3}" width="{CAL_W-46}" height="{SLOT_H-6}" rx="19" fill="{RED}" opacity="{0.5*f:.2f}"/>')
    # boss on the right, throwing orbs down the lane (orbs vanish before the calendar edge)
    bob = 12 * math.sin(t * 2.4)
    bcx, bcy = 840, 700 + bob
    fl = max([clamp(1 - abs(lt - (at - 0.45)) / 0.15) for at, _ in hits] + [0])
    g.append(boss(bcx, bcy, 0.72, t, flash=0))
    for at, idx in hits:
        u = (lt - (at - 0.45)) / 0.45
        if 0 <= u <= 1:
            y = sy0 + idx * (SLOT_H + SLOT_GAP) + SLOT_H / 2
            x = lerp(640, 580, u)
            yy = lerp(bcy + 20, y, u)
            for tr in (1, 2):
                g.append(orb(x + 18 * tr, yy - (yy - (bcy + 20)) * 0.12 * tr, 22 - 6 * tr, t, 0.4 / tr))
            g.append(orb(x, yy, 22, t))
    # time lost card
    k = pop(lt, 0.2, 0.4)
    lost = sum(1 for at, _ in hits if lt >= at)
    card = (panel(600, 960, 420, 270, 34, WHITE, sh=14)
            + TC(810, 1012, 'TIME LOST', 'BLilita', 42, '#4A4F6A', 360)
            + f'<rect x="636" y="1048" width="348" height="150" rx="28" fill="#FFE3E6"/>'
            + TC(810, 1123, (f'-{lost} HR' + ('S' if lost > 1 else '')) if lost else '0 HRS', 'BRusso', 78, REDD, 320))
    g.append(popg(k, 810, 1095, card))
    g.append(caption([cap('Attack 1: people *forget.*'), cap('The chair sits empty for an hour.')], lt))
    return ''.join(g)

def scene4(lt, t):
    g = []
    hits = [0.5, 1.3, 2.1]
    n = sum(1 for a in hits if lt >= a)
    # paper notepad (left)
    k = pop(lt, 0.0, 0.4)
    x, y, w, h = 60, 340, 470, 660
    pad = [panel(x, y, w, h, 30, CREAM, sh=14, hi=False)]
    pad.append(f'<path d="M{x+3.5},{y+90} V{y+30} Q{x+3.5},{y+3.5} {x+30},{y+3.5} H{x+w-30} Q{x+w-3.5},{y+3.5} {x+w-3.5},{y+30} V{y+90} Z" fill="#B23A48"/>')
    pad.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="30" fill="none" stroke="{INK}" stroke-width="7"/><path d="M{x},{y+90} H{x+w}" stroke="{INK}" stroke-width="6"/>')
    for r in range(8):
        pad.append(f'<circle cx="{x+50+r*53}" cy="{y+45}" r="11" fill="{CREAM}" stroke="{INK}" stroke-width="4"/>')
    pad.append(TC(x + 40, y + 140, 'Monday', 'BMontXB', 40, '#3A3550', 300, 'start'))
    rows = [('11:00', 'Priya'), ('1:00', 'Marcus'), ('2:00', 'Leah')]
    for r, (tm, nm) in enumerate(rows):
        ry = y + 220 + r * 96
        pad.append(f'<path d="M{x+30},{ry+40} H{x+w-30}" stroke="#9FB4D9" stroke-width="3"/>')
        pad.append(TC(x + 40, ry, tm, 'BMontBold', 36, '#3A3550', 120, 'start'))
        pad.append(TC(x + 170, ry, nm, 'BMontSemi', 38, '#3A3550', 200, 'start'))
    # second booking scribbled into the 2:00 line
    if lt >= 1.3:
        kk = clamp((lt - 1.3) / 0.35)
        ry = y + 220 + 2 * 96
        pad.append(f'<clipPath id="scrib"><rect x="{x+290}" y="{ry-30}" width="{150*kk:.1f}" height="60"/></clipPath>')
        pad.append(f'<g clip-path="url(#scrib)">' + TC(x + 300, ry, '+ Dev', 'BMontSemi', 38, REDD, 130, 'start') + '</g>')
    # DOUBLE BOOKED stamp inside the page
    if lt >= 2.1:
        ks = back(clamp((lt - 2.1) / 0.3))
        sx, sy = x + w / 2, y + 570
        tws = fit('DOUBLE BOOKED', 'BRusso', 40, 380)
        pad.append(f'<g transform="translate({sx},{sy}) scale({ks:.3f}) rotate(-4)"><rect x="{-tws/2-26:.1f}" y="-40" width="{tws+52:.1f}" height="80" rx="16" fill="#FFFFFF" opacity="0.6" stroke="{REDD}" stroke-width="7"/>'
                   + T(0, 15, 'DOUBLE BOOKED', 'BRusso', 40, REDD) + '</g>')
    g.append(popg(k, x + w / 2, y + h / 2, ''.join(pad)))
    # phone (right) with last-minute cancel text
    k2 = pop(lt, 0.15, 0.4)
    px, py, pw, ph_ = 570, 340, 450, 660
    ph = [phone(px, py, pw, ph_)]
    ph.append(TC(px + pw / 2, py + 108, 'Priya', 'BMontXB', 36, INK, 300))
    ph.append(TC(px + pw / 2, py + 150, 'Today 10:52 AM', 'BMontSemi', 30, GREY, 300))
    if lt >= 0.5:
        kb = back(clamp((lt - 0.5) / 0.3))
        bx0, by0, bw0, bh0 = px + 44, py + 200, 340, 176
        bub = (f'<rect x="{bx0}" y="{by0}" width="{bw0}" height="{bh0}" rx="30" fill="#E6E8F0"/>'
               + TC(bx0 + 28, by0 + 50, 'So sorry, can\'t', 'BMontSemi', 34, INK, bw0 - 50, 'start')
               + TC(bx0 + 28, by0 + 92, 'make it today!', 'BMontSemi', 34, INK, bw0 - 50, 'start')
               + TC(bx0 + 28, by0 + 136, 'Appt: 11:00', 'BMontBold', 30, GREY, bw0 - 50, 'start'))
        ph.append(f'<g transform="translate({bx0},{by0}) scale({kb:.3f}) translate({-bx0},{-by0})">{bub}</g>')
    if lt >= 0.8:
        kc = pop(lt, 0.8, 0.3)
        ph.append(f'<g opacity="{kc:.2f}"><rect x="{px+60}" y="{py+430}" width="{pw-120}" height="120" rx="30" fill="#FFE3E6" stroke="{RED}" stroke-width="5"/>'
                  + TC(px + pw / 2, py + 470, 'LAST-MINUTE', 'BLilita', 36, REDD, pw - 160)
                  + TC(px + pw / 2, py + 514, 'CANCEL', 'BLilita', 36, REDD, pw - 160) + '</g>')
    g.append(popg(k2, px + pw / 2, py + ph_ / 2, ''.join(ph)))
    # combo counter
    if n > 0:
        hit = clamp(1 - (lt - hits[n - 1]) / 0.3)
        sc = 1 + 0.15 * hit
        txt = f'{n} HIT COMBO!'
        cw = fit(txt, 'BLilita', 64, 700) + 90
        g.append(f'<g transform="translate(540,1124) scale({sc:.3f})"><rect x="{-cw/2:.1f}" y="-58" width="{cw:.1f}" height="128" rx="64" fill="#000000" opacity="0.3"/>'
                 f'<rect x="{-cw/2:.1f}" y="-70" width="{cw:.1f}" height="128" rx="64" fill="{YEL}" stroke="{INK}" stroke-width="7"/>'
                 + T(0, 17, txt, 'BLilita', 64, INK) + '</g>')
    g.append(caption([cap('Attack 2: *last-minute cancels*'), cap('and double bookings on paper.')], lt))
    return ''.join(g)

def pu_icon(kind, cx, cy):
    if kind == 'bell':
        return (f'<path d="M{cx-26},{cy+16} Q{cx-24},{cy-30} {cx},{cy-32} Q{cx+24},{cy-30} {cx+26},{cy+16} L{cx+32},{cy+22} L{cx-32},{cy+22} Z" fill="{WHITE}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                f'<circle cx="{cx}" cy="{cy+30}" r="7" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>')
    if kind == 'tap':
        return (f'<rect x="{cx-22}" y="{cy-36}" width="44" height="72" rx="10" fill="{WHITE}" stroke="{INK}" stroke-width="4"/>'
                + check_icon(cx, cy, 0.9, GREENL, 7))
    # list
    return ''.join(f'<rect x="{cx-30}" y="{cy-28+r*22}" width="60" height="12" rx="6" fill="{WHITE}"/>' for r in range(3))

def scene5(lt, t):
    g = []
    # phone with the reminder text
    k = pop(lt, 0.05, 0.45)
    px, py, pw, ph_ = 60, 340, 470, 900
    p = [phone(px, py, pw, ph_)]
    p.append(f'<circle cx="{px+pw/2}" cy="{py+118}" r="38" fill="{GREENL}" stroke="{INK}" stroke-width="4"/>' + TC(px + pw / 2, py + 118, 'FF', 'BLilita', 34, WHITE, 60))
    p.append(TC(px + pw / 2, py + 190, 'Fade Factory', 'BMontXB', 34, INK, 360))
    p.append(TC(px + pw / 2, py + 230, 'Sunday 10:00 AM', 'BMontSemi', 28, GREY, 360) if False else '')
    if lt >= 0.4:
        kb = back(clamp((lt - 0.4) / 0.3))
        bx0, by0, bw0, bh0 = px + 44, py + 250, 382, 236
        bub = (f'<rect x="{bx0}" y="{by0}" width="{bw0}" height="{bh0}" rx="30" fill="#E6E8F0"/>'
               + ''.join(TC(bx0 + 26, by0 + 46 + r * 48, s, 'BMontSemi', 32, INK, bw0 - 46, 'start') for r, s in
                         enumerate(['Hi Sam! Reminder:', 'your cut is', 'tomorrow at 10 AM.', 'Tap to confirm.'])))
        p.append(f'<g transform="translate({bx0},{by0}) scale({kb:.3f}) translate({-bx0},{-by0})">{bub}</g>')
    if lt >= 0.9:
        kk = pop(lt, 0.9, 0.35)
        press = clamp(1 - abs(lt - 2.3) / 0.15)
        done = lt >= 2.3
        bx, bw = px + 70, pw - 140
        cfill = GREEN if done else GREENL
        sc = 1 - 0.05 * press
        btn1 = (f'<g transform="translate({bx+bw/2},{py+580}) scale({sc:.3f})"><rect x="{-bw/2}" y="-46" width="{bw}" height="92" rx="46" fill="{cfill}" stroke="{INK}" stroke-width="6"/>'
                + (check_icon(-118, 0, 1.0, WHITE, 7) if done else '') + TC(24 if done else 0, 0, 'Confirmed' if done else 'Confirm', 'BMontXB', 36, WHITE, 214) + '</g>')
        btn2 = (f'<rect x="{bx}" y="{py+644}" width="{bw}" height="92" rx="46" fill="{WHITE}" stroke="{BLUE}" stroke-width="6"/>'
                + TC(bx + bw / 2, py + 690, 'Reschedule', 'BMontXB', 36, BLUE, bw - 60))
        p.append(f'<g opacity="{kk:.2f}">{btn1}{btn2}</g>')
    if lt >= 2.6:
        kc = pop(lt, 2.6, 0.3)
        p.append(f'<g opacity="{kc:.2f}">' + TC(px + pw / 2, py + 800, 'See you tomorrow!', 'BMontBold', 30, GREY, pw - 80) + '</g>')
    g.append(popg(k, px + pw / 2, py + ph_ / 2, ''.join(p)))
    # power-ups dropping in
    items = [('bell', 'REMINDER', 'the day before', BLUE, 0.5), ('tap', 'CONFIRM', 'or reschedule', GREENL, 1.3), ('list', 'WAITLIST', 'fills open slots', AMBER, 2.1)]
    for j, (ic, lab, sub, col, at) in enumerate(items):
        kp = pop(lt, at, 0.45)
        if kp <= 0: continue
        x, y, w, h = 580, 340 + j * 300, 440, 256
        cy = y + h / 2
        inner = panel(x, y, w, h, 40, WHITE, sh=14)
        inner += f'<circle cx="{x+92}" cy="{cy}" r="58" fill="{col}" stroke="{INK}" stroke-width="6"/>' + pu_icon(ic, x + 92, cy)
        inner += TC(x + 176, cy - 34, 'POWER-UP', 'BMontBold', 30, GREY, w - 200, 'start')
        inner += TC(x + 176, cy + 10, lab, 'BLilita', 46, INK, w - 200, 'start')
        inner += TC(x + 176, cy + 56, sub, 'BMontBold', 30, '#4A4F6A', w - 200, 'start')
        for s_ in range(2):
            pass
        g.append(popg(kp, x + w / 2, cy, inner))
    g.append(caption([cap('Power-up: a *text reminder*'), cap('the day before, with one tap to'), cap('*confirm or reschedule.*')], lt, size=44))
    return ''.join(g)

def burst(cx, cy, r1, r2, rot, fill):
    return (f'<polygon points="{star(cx, cy+12, r1, r2, 14, rot)}" fill="#000000" opacity="0.3"/>'
            f'<polygon points="{star(cx, cy, r1, r2, 14, rot)}" fill="{fill}" stroke="{INK}" stroke-width="8" stroke-linejoin="round"/>')

def scene6(lt, t):
    g = []
    states = ['booked'] * 5
    names = {}
    if lt < 0.9: states[3] = 'cancel'
    else: states[3] = 'waitlist'; names[3] = 'Dev'
    cal, ch = calendar(60, 340, states, t, names)
    g.append(cal)
    if 0.9 <= lt < 1.25:
        f = 1 - (lt - 0.9) / 0.35
        y = 340 + 184 + 3 * (SLOT_H + SLOT_GAP)
        g.append(f'<rect x="83" y="{y+3}" width="{CAL_W-46}" height="{SLOT_H-6}" rx="19" fill="{GREENL}" opacity="{0.55*f:.2f}"/>')
    # boss takes hits, then K.O.
    hits = [0.4, 0.9, 1.4]
    bcx, bcy = 820, 690
    if lt < 1.6:
        fl = max([clamp(1 - abs(lt - a) / 0.12) for a in hits] + [0])
        shake = 10 * fl * math.sin(t * 60)
        g.append(boss(bcx + shake, bcy + 10 * math.sin(t * 2.4), 0.7, t, 'angry', fl))
        for j, a in enumerate(hits):
            kf = clamp(1 - abs(lt - a - 0.05) / 0.18)
            if kf > 0:
                sx, sy = bcx + (-70, 70, -70)[j] + shake, bcy + 38 + 10 * math.sin(t * 2.4)
                g.append(f'<polygon points="{star(sx, sy, 24*kf, 9*kf, 6)}" fill="{YEL}" stroke="{INK}" stroke-width="3"/>')
    elif lt < 1.85:
        u = (lt - 1.6) / 0.25
        g.append(f'<g opacity="{1-u:.2f}">' + boss(bcx, bcy, 0.7 * (1 - 0.6 * u), t, 'ko', 0, 200 * u) + '</g>')
    if lt >= 1.9:
        kk = back(clamp((lt - 1.9) / 0.35))
        rot = -90 + 8 * t
        ko = burst(0, 0, 175, 140, rot, YEL) + f'<circle cx="0" cy="0" r="118" fill="{RED}" stroke="{INK}" stroke-width="7"/>'
        fit('K.O.!', 'BLilita', 92, 190)
        ko += T(0, 34, 'K.O.!', 'BLilita', 92, WHITE, extra=f'stroke="{INK}" stroke-width="10" paint-order="stroke"')
        g.append(f'<g transform="translate({bcx},{bcy}) scale({kk:.3f})">{ko}</g>')
    # waitlist card
    k = pop(lt, 0.3, 0.4)
    x, y, w, h = 600, 960, 420, 270
    card = [panel(x, y, w, h, 34, WHITE, sh=14, hi=False)]
    card.append(f'<path d="M{x+3.5},{y+76} V{y+34} Q{x+3.5},{y+3.5} {x+34},{y+3.5} H{x+w-34} Q{x+w-3.5},{y+3.5} {x+w-3.5},{y+34} V{y+76} Z" fill="{AMBER}"/>'
                f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="34" fill="none" stroke="{INK}" stroke-width="7"/><path d="M{x},{y+76} H{x+w}" stroke="{INK}" stroke-width="6"/>')
    card.append(TC(x + w / 2, y + 40, 'WAITLIST', 'BLilita', 44, WHITE, w - 60))
    rows = [('Dev', 'GOT 1:00' if lt >= 0.9 else 'TEXTED', GREENL if lt >= 0.9 else BLUE), ('Ana', 'NEXT UP', GREY)]
    for r, (nm, chip, col) in enumerate(rows):
        ry = y + 130 + r * 86
        card.append(f'<circle cx="{x+56}" cy="{ry}" r="28" fill="{["#E3B48C", "#C68E5E"][r]}" stroke="{INK}" stroke-width="4"/>')
        card.append(TC(x + 100, ry, nm, 'BMontXB', 36, INK, 120, 'start'))
        card.append(f'<rect x="{x+w-186}" y="{ry-28}" width="160" height="56" rx="28" fill="{col}"/>' + TC(x + w - 106, ry, chip, 'BLilita', 30, WHITE, 140))
    g.append(popg(k, x + w / 2, y + h / 2, ''.join(card)))
    g.append(caption([cap('Bonus tip: keep a *waitlist.*'), cap('*Boss down!*')], lt))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    k = ease(lt / 0.5)
    lw = 600; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{340 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    fit('Ready to beat', 'BLilita', 92, 960); fit('the no-show?', 'BLilita', 92, 960)
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 680, 'Ready to beat', 'BLilita', 92, WHITE) + T(540, 784, 'the no-show?', 'BLilita', 92, YEL, extra=f'stroke="{INK}" stroke-width="10" paint-order="stroke"') + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    fit('Send me a DM', 'BMontXB', 52, 500)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,886) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-290" y="-60" width="580" height="120" rx="60" fill="#000000" opacity="0.25" transform="translate(0,10)"/>'
             f'<rect x="-290" y="-60" width="580" height="120" rx="60" fill="{YEL}" stroke="{INK}" stroke-width="7"/>'
             + T(0, 18, 'Send me a DM', 'BMontXB', 52, INK) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1016, 'thirdhandai.com', 'BMontBold', 40, WHITE) + '</g>')
    ck = [pop(lt, 0.7 + 0.15 * j, 0.4) for j in range(2)]
    gy = 1540
    g.append(f'<g opacity="{ck[0]:.2f}">' + person(300, gy, 0.74, 'O', t, pose='wave', mouth='open', ph=0.4) + '</g>')
    g.append(f'<g opacity="{ck[1]:.2f}">' + person(780, gy, 0.74, 'D', t, pose='cheer', mouth='open', ph=1.3) + '</g>')
    kw = pop(lt, 1.1, 0.4)
    g.append(popg(kw, 540, 1262, pill(540, 1262, 'YOU WIN!', GREENL, WHITE, 38, h=64)))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

def defs():
    d = ['<defs>']
    for i, (c1, c2) in enumerate(BGS):
        d.append(f'<linearGradient id="bgg{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>')
    d.append('<linearGradient id="hudg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2B2163"/><stop offset="1" stop-color="#1A1442"/></linearGradient>')
    d.append('<linearGradient id="floorg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2E2470"/><stop offset="1" stop-color="#0E0A2A"/></linearGradient>')
    d.append(f'<radialGradient id="bossg" cx="0.38" cy="0.3" r="0.8"><stop offset="0" stop-color="#B591FF"/><stop offset="0.55" stop-color="{PURP}"/><stop offset="1" stop-color="{PURPD}"/></radialGradient>')
    d.append(f'<radialGradient id="orbg" cx="0.4" cy="0.35" r="0.7"><stop offset="0" stop-color="#E2D4FF"/><stop offset="0.5" stop-color="{PURP}"/><stop offset="1" stop-color="{PURPD}"/></radialGradient>')
    d.append('</defs>')
    return ''.join(d)
DEFS = defs()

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
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    if prev is not None: parts.append(bg(prev, t))
    parts.append(f'<g opacity="{a:.3f}">{bg(i, t)}</g>')
    # content dips: the old scene clears before the new one comes in, so nothing double-exposes
    ao = clamp(1 - 2 * a) if prev is not None else 0.0
    ai = clamp(2 * a - 1) if prev is not None else 1.0
    if prev is not None and ao > 0: parts.append(f'<g opacity="{ao:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}</g>')
    if ai > 0: parts.append(f'<g opacity="{ai:.3f}">{SCENE_FN[i](t - s, t)}</g>')
    parts.append(floor_band(t))
    parts.append(hud(t, i if ai > 0 or prev is None else prev))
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
