#!/usr/bin/env python3
"""Third Hand AI reel: "The Website Heist" (heist movie, website accessibility).
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts: made by fonts.py."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()

INK = '#141218'; GOLD = '#F2B33D'; GOLDL = '#FFD77A'; LASER = '#FF2E4D'; CREAM = '#FFF4DD'
BLUE = '#2A73D9'; GREEN = '#1A845C'; GREENL = '#2BB37D'; WHITE = '#FFFFFF'
STEEL = '#9AA3B5'; STEELD = '#566079'; STEELL = '#C9D0DD'; DARK = '#0C0B12'

SCENES = [(0.0, 3.0), (3.0, 6.2), (6.2, 10.0), (10.0, 13.6), (13.6, 17.0), (17.0, 21.0), (21.0, 24.5)]
DUR = SCENES[-1][1]
FADE = 0.35
TOP, FLOOR = 300, 1620          # top band 0..300, floor band 1620..1920
CHAPTERS = ["TONIGHT'S JOB", 'ACT 1: THE TARGET', 'TRAP 1: THE LASERS', 'TRAP 2: THE LOCKS',
            'ALARM: LOCKED OUT', 'THE INSIDE JOB', 'OPEN FOR EVERYONE']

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
def back(x):
    x = clamp(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def hexmix(c1, c2, k):
    a = [int(c1[i:i+2], 16) for i in (1, 3, 5)]; b = [int(c2[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(round(lerp(x, y, clamp(k)))) for x, y in zip(a, b))

def T(x, y, s, font, size, fill, anchor='middle', extra=''):
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'

def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

# ---------------- icons ----------------
def check_icon(x, y, s=1.0, c=WHITE, w=7):
    return f'<path d="M{x-13*s:.1f},{y:.1f} L{x-4*s:.1f},{y+10*s:.1f} L{x+14*s:.1f},{y-11*s:.1f}" stroke="{c}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'

def lock_icon(x, y, s=1.0, c=WHITE, body=None):
    body = body or c
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
            f'<path d="M-11,-2 V-12 A11,11 0 0 1 11,-12 V-2" fill="none" stroke="{c}" stroke-width="6"/>'
            f'<rect x="-17" y="-4" width="34" height="26" rx="5" fill="{body}"/>'
            f'<circle cx="0" cy="8" r="4" fill="{INK}"/></g>')

def broken_img(x, y, w, h):
    cx, cy = x + w / 2, y + h / 2
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#D9DDE3" stroke="#C2C8D1" stroke-width="4"/>'
            f'<g transform="translate({cx:.1f},{cy:.1f})">'
            f'<rect x="-62" y="-46" width="124" height="92" rx="10" fill="none" stroke="#9AA3B0" stroke-width="7"/>'
            f'<circle cx="26" cy="-18" r="11" fill="#9AA3B0"/>'
            f'<path d="M-52,36 L-18,-4 L8,24 L22,10 L52,36 Z" fill="#9AA3B0"/>'
            f'<path d="M-50,-44 L50,44" stroke="#D9DDE3" stroke-width="16"/>'
            f'<path d="M-50,-44 L50,44" stroke="{LASER}" stroke-width="7" stroke-linecap="round"/></g>')

# ---------------- people ----------------
def limb(pts, color, w=36):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return (f'<path d="{d}" stroke="{INK}" stroke-width="{w+10}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')

def hand(x, y, sk):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="16" fill="{sk}" stroke="{INK}" stroke-width="5"/>'

RELAX_L = ((-76, -364), (-74, -262))
RELAX_R = ((76, -364), (74, -262))

CREW = {
    # the listener: screen reader user, headphones
    'A': dict(skin='#8D5A3B', hair='#1C120C', style='curly', top='turtle', shirt='#2A9D8F', jacket=None,
              pants='#5E6B3A', shoes='#F1EEE6', sole='#C9C3B6', extra='headphones'),
    # the keyboard pro: bomber, beanie, glasses
    'B': dict(skin='#E6B992', hair='#6B4426', style='beanie', top='jacket', shirt='#E4E8F0', jacket='#4A7BD0',
              pants='#8A90A6', shoes='#3B3F4A', sole='#1E2027', extra='glasses', beanie='#C8423A'),
    # the thumb: phone user, leather jacket, ponytail
    'C': dict(skin='#C68E5E', hair='#2A1A14', style='pony', top='jacket', shirt='#F2E6D0', jacket='#E08A45',
              pants='#2E4566', shoes='#E9E4DA', sole='#B9B2A5', extra=None),
}

def person(x, y, s, who, t, L=RELAX_L, R=RELAX_R, mouth='smile', prop=None, ph=0.0, brow='normal'):
    """Front-facing figure, 600 units tall. Origin = between the feet on the ground.
    Legs run from the hips at -300 to the ground (half of the height)."""
    p = CREW[who]
    sk = p['skin']
    sleeve = p['jacket'] or p['shirt']
    bob = 2.5 * math.sin(t * 2.2 + ph)
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">']
    g.append(f'<ellipse cx="0" cy="4" rx="96" ry="14" fill="#000000" opacity="0.28"/>')
    # ---- legs + shoes
    pel = 'M-50,-318 L50,-318 L50,-274 Q30,-254 0,-262 Q-30,-254 -50,-274 Z'
    g.append(f'<path d="{pel}" fill="none" stroke="{INK}" stroke-width="10"/>')
    legs = [((-24, -300), (-26, -152), (-27, -22)), ((24, -300), (26, -152), (27, -22))]
    for pts in legs:
        g.append(f'<path d="M{pts[0][0]},{pts[0][1]} L{pts[1][0]},{pts[1][1]} L{pts[2][0]},{pts[2][1]}" stroke="{INK}" stroke-width="56" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    g.append(f'<path d="{pel}" fill="{p["pants"]}"/>')
    for pts in legs:
        g.append(f'<path d="M{pts[0][0]},{pts[0][1]} L{pts[1][0]},{pts[1][1]} L{pts[2][0]},{pts[2][1]}" stroke="{p["pants"]}" stroke-width="46" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')
    g.append(f'<path d="M0,-262 L0,-200" stroke="{INK}" stroke-width="4" opacity="0.35"/>')
    for sx in (-1, 1):
        ax = 27 * sx
        lo, hi = (ax - 42, ax + 26) if sx < 0 else (ax - 26, ax + 42)
        g.append(f'<path d="M{lo},-4 L{lo},-14 Q{lo},-38 {ax-10},-38 L{ax+10},-38 Q{hi},-38 {hi},-14 L{hi},-4 Z" fill="{p["shoes"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<rect x="{lo-2}" y="-10" width="{hi-lo+4}" height="12" rx="5" fill="{p["sole"]}" stroke="{INK}" stroke-width="4"/>')
    # ---- upper body (bobs a little)
    g.append(f'<g transform="translate(0,{bob:.2f})">')
    if p['style'] == 'pony':  # ponytail behind the head
        g.append(f'<path d="M30,-586 C86,-584 92,-520 74,-470 C66,-492 60,-520 44,-548 Z" fill="{p["hair"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>')
    g.append(f'<rect x="-15" y="-512" width="30" height="44" fill="{sk}" stroke="{INK}" stroke-width="5"/>')
    torso = 'M-58,-480 Q-68,-476 -68,-448 L-58,-288 L58,-288 L68,-448 Q68,-476 58,-480 Q30,-490 0,-490 Q-30,-490 -58,-480 Z'
    if p['top'] == 'turtle':
        g.append(f'<path d="{torso}" fill="{p["shirt"]}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
        g.append(f'<rect x="-26" y="-500" width="52" height="30" rx="12" fill="{p["shirt"]}" stroke="{INK}" stroke-width="5"/>'
                 f'<path d="M-20,-486 H20" stroke="#4A4958" stroke-width="4"/>'
                 f'<path d="M-46,-360 Q0,-352 46,-360" stroke="#4A4958" stroke-width="4" fill="none"/>'
                 f'<path d="M-56,-300 H56" stroke="#4A4958" stroke-width="5"/>')
    else:
        g.append(f'<path d="{torso}" fill="{p["jacket"]}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
        g.append(f'<path d="M-24,-488 L24,-488 L20,-290 L-20,-290 Z" fill="{p["shirt"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<path d="M-24,-488 L-40,-420 L-22,-410 Z" fill="{p["jacket"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<path d="M24,-488 L40,-420 L22,-410 Z" fill="{p["jacket"]}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<rect x="-60" y="-306" width="120" height="20" rx="6" fill="{hexmix(p["jacket"], INK, 0.35)}" stroke="{INK}" stroke-width="5"/>')
        if who == 'B':
            g.append(f'<rect x="-52" y="-380" width="24" height="10" rx="3" fill="{GOLD}"/>')
    # head
    for ex in (-42, 42):
        g.append(f'<circle cx="{ex}" cy="-548" r="11" fill="{sk}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<ellipse cx="0" cy="-550" rx="42" ry="48" fill="{sk}" stroke="{INK}" stroke-width="6"/>')
    hc = p['hair']
    if p['style'] == 'curly':
        for cx, cy, r in ((-34, -574, 17), (-20, -592, 19), (0, -600, 20), (20, -594, 19), (35, -576, 17), (-40, -560, 10), (40, -560, 10)):
            g.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{hc}" stroke="{INK}" stroke-width="4"/>')
        g.append(f'<path d="M-40,-574 Q0,-604 40,-574 L36,-566 Q0,-588 -36,-566 Z" fill="{hc}"/>')
    elif p['style'] == 'beanie':
        bc = p['beanie']
        g.append(f'<path d="M-40,-566 Q-42,-560 -42,-552 L-36,-552 Z" fill="{hc}"/>')
        g.append(f'<circle cx="0" cy="-624" r="13" fill="{bc}" stroke="{INK}" stroke-width="4"/>'
                 f'<path d="M-44,-576 Q-44,-616 0,-618 Q44,-616 44,-576 Z" fill="{bc}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<rect x="-48" y="-584" width="96" height="20" rx="7" fill="{hexmix(bc, INK, 0.2)}" stroke="{INK}" stroke-width="5"/>'
                 + ''.join(f'<path d="M{xx},-582 V-566" stroke="{INK}" stroke-width="2.5" opacity="0.4"/>' for xx in range(-38, 40, 12)))
    else:
        g.append(f'<path d="M-44,-552 Q-48,-604 0,-604 Q48,-604 44,-552 Q36,-580 6,-582 Q-24,-584 -44,-552 Z" fill="{hc}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                 f'<rect x="30" y="-596" width="12" height="20" rx="4" fill="{GOLD}" stroke="{INK}" stroke-width="3" transform="rotate(30 36 -586)"/>')
    # face
    blink = ((t + ph) % 3.3) < 0.12
    if blink:
        g.append(f'<path d="M-22,-544 h12 M10,-544 h12" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    else:
        g.append(f'<ellipse cx="-16" cy="-545" rx="5.5" ry="7.5" fill="{INK}"/><ellipse cx="16" cy="-545" rx="5.5" ry="7.5" fill="{INK}"/>'
                 f'<circle cx="-14.5" cy="-548" r="2" fill="{WHITE}"/><circle cx="17.5" cy="-548" r="2" fill="{WHITE}"/>')
    if brow == 'sad':
        g.append(f'<path d="M-28,-560 L-8,-566 M28,-560 L8,-566" stroke="{INK}" stroke-width="5" stroke-linecap="round"/>')
    elif brow == 'puzzled':
        g.append(f'<path d="M-28,-564 L-8,-562 M8,-570 Q18,-576 28,-570" stroke="{INK}" stroke-width="5" stroke-linecap="round" fill="none"/>')
    else:
        g.append(f'<path d="M-27,-563 Q-17,-569 -7,-564 M7,-564 Q17,-569 27,-563" stroke="{INK}" stroke-width="5" stroke-linecap="round" fill="none"/>')
    g.append(f'<path d="M-2,-536 Q4,-528 -2,-524" stroke="{INK}" stroke-width="3.5" fill="none" stroke-linecap="round" opacity="0.6"/>')
    g.append(f'<circle cx="-27" cy="-528" r="7" fill="#E8836A" opacity="0.35"/><circle cx="27" cy="-528" r="7" fill="#E8836A" opacity="0.35"/>')
    if mouth == 'open':
        g.append(f'<path d="M-14,-517 Q0,-498 14,-517 Z" fill="#7A2A1E" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    elif mouth == 'sad':
        g.append(f'<path d="M-12,-510 Q0,-520 12,-510" stroke="{INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
    elif mouth == 'flat':
        g.append(f'<path d="M-10,-514 h20" stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/>')
    else:
        g.append(f'<path d="M-13,-517 Q0,-506 13,-517" stroke="{INK}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
    if p['extra'] == 'glasses':
        g.append(f'<circle cx="-16" cy="-545" r="14" fill="none" stroke="{INK}" stroke-width="4"/><circle cx="16" cy="-545" r="14" fill="none" stroke="{INK}" stroke-width="4"/>'
                 f'<path d="M-2,-546 h4 M-30,-547 L-42,-551 M30,-547 L42,-551" stroke="{INK}" stroke-width="4"/>')
    if p['extra'] == 'headphones':
        g.append(f'<path d="M-50,-552 C-54,-628 54,-628 50,-552" fill="none" stroke="{INK}" stroke-width="14"/>'
                 f'<path d="M-50,-552 C-54,-628 54,-628 50,-552" fill="none" stroke="{GOLD}" stroke-width="7"/>'
                 f'<rect x="-62" y="-572" width="22" height="46" rx="9" fill="{GOLD}" stroke="{INK}" stroke-width="5"/>'
                 f'<rect x="40" y="-572" width="22" height="46" rx="9" fill="{GOLD}" stroke="{INK}" stroke-width="5"/>')
    # props held in front of the body (drawn before hands)
    if prop == 'laptop':
        g.append(f'<rect x="-72" y="-430" width="144" height="92" rx="8" fill="{STEELL}" stroke="{INK}" stroke-width="5"/>'
                 f'<circle cx="0" cy="-384" r="10" fill="{STEEL}"/>')
    # arms
    g.append(limb(((-56, -468), L[0], L[1]), sleeve))
    g.append(limb(((56, -468), R[0], R[1]), sleeve))
    if prop == 'phone':
        hx, hy = R[1]
        g.append(f'<g transform="rotate(-10 {hx:.1f} {hy:.1f})"><rect x="{hx-18:.1f}" y="{hy-50:.1f}" width="36" height="62" rx="8" fill="{INK}"/>'
                 f'<rect x="{hx-13:.1f}" y="{hy-44:.1f}" width="26" height="46" rx="4" fill="#7CC4FF"/></g>')
    g.append(hand(*L[1], sk))
    g.append(hand(*R[1], sk))
    g.append('</g></g>')
    return ''.join(g)

# ---------------- constant bands ----------------
def top_band(t, i):
    g = [f'<rect x="0" y="0" width="{W}" height="{TOP}" fill="{DARK}"/>',
         f'<rect x="0" y="{TOP-6}" width="{W}" height="6" fill="{GOLD}" opacity="0.85"/>']
    # security camera with a sweeping view cone (kept inside the top-left corner)
    ang = 26 + 12 * math.sin(t * 0.8)
    a = math.radians(ang)
    tipx, tipy = 120 + 176 * math.cos(a), 96 + 176 * math.sin(a)
    spread = math.radians(17)
    L = 300
    p1 = (tipx + L * math.cos(a - spread), tipy + L * math.sin(a - spread))
    p2 = (tipx + L * math.cos(a + spread), tipy + L * math.sin(a + spread))
    g.append(f'<g clip-path="url(#camclip)"><path d="M{tipx:.1f},{tipy:.1f} L{p1[0]:.1f},{p1[1]:.1f} L{p2[0]:.1f},{p2[1]:.1f} Z" fill="url(#cone)"/></g>')
    g.append(f'<rect x="34" y="52" width="34" height="90" rx="8" fill="{STEELD}" stroke="#2A2F3D" stroke-width="4"/>'
             f'<rect x="64" y="86" width="58" height="18" rx="6" fill="{STEEL}"/>'
             f'<g transform="rotate({ang:.2f} 120 96)">'
             f'<rect x="108" y="70" width="150" height="52" rx="14" fill="{STEELL}" stroke="#2A2F3D" stroke-width="4"/>'
             f'<rect x="118" y="62" width="130" height="14" rx="6" fill="{STEEL}"/>'
             f'<rect x="254" y="74" width="26" height="44" rx="6" fill="#2A2F3D"/>'
             f'<circle cx="282" cy="96" r="14" fill="#11131A" stroke="#596278" stroke-width="3"/><circle cx="286" cy="92" r="4" fill="{WHITE}" opacity="0.8"/>'
             f'<circle cx="138" cy="96" r="7" fill="{LASER if int(t * 2) % 2 == 0 else "#55222A"}"/></g>')
    # REC indicator
    on = int(t * 2) % 2 == 0
    g.append(f'<circle cx="420" cy="104" r="13" fill="{LASER if on else "#4A1A22"}"/>' + T(446, 116, 'REC', 'HMono', 36, CREAM, 'start'))
    # countdown
    g.append(f'<rect x="776" y="44" width="262" height="112" rx="16" fill="#1A0709" stroke="#4A141B" stroke-width="4"/>')
    if i >= 5:
        g.append(T(907, 128, 'OPEN', 'HMono', 72, GREENL))
    else:
        rem = max(0, int(math.ceil(DUR - t)))
        g.append(T(907, 128, f'00:{rem:02d}', 'HMono', 72, LASER))
    return ''.join(g)

def chapter(i, o):
    text = CHAPTERS[i]
    w = tw(text, 'HBebas', 66)
    x0, x1 = 540 - w / 2 - 28, 540 + w / 2 + 28
    return (f'<g opacity="{o:.3f}">' + T(540, 266, esc(text), 'HBebas', 66, GOLD) +
            f'<path d="M60,243 H{x0:.1f} M{x1:.1f},243 H1020" stroke="{GOLD}" stroke-width="3" opacity="0.6"/></g>')

def floor_band(t, dis):
    g = [f'<rect x="0" y="{FLOOR}" width="{W}" height="{H-FLOOR}" fill="url(#wallg)"/>',
         f'<rect x="0" y="{FLOOR}" width="{W}" height="16" fill="#2C2A36"/>',
         f'<rect x="0" y="1832" width="{W}" height="{H-1832}" fill="url(#floorg)"/>',
         f'<rect x="0" y="1828" width="{W}" height="6" fill="#3A3846"/>']
    for k in range(1, 6):
        g.append(f'<path d="M{k*180},{FLOOR+16} V1828" stroke="#22212B" stroke-width="4"/>')
    sh = (t * 60) % 120
    for k in range(-1, 11):
        x = k * 120 - sh
        g.append(f'<path d="M{x:.1f},1834 L{x-60:.1f},1920" stroke="#2C2B36" stroke-width="3"/>')
    # flashlight spot sweeping the floor
    fx = 540 + 400 * math.sin(t * 0.55 + 1.0)
    g.append(f'<ellipse cx="{fx:.1f}" cy="1878" rx="130" ry="30" fill="url(#spot)"/>')
    # emitter posts and beams
    for px in (30, 1010):
        g.append(f'<rect x="{px}" y="1650" width="40" height="178" rx="8" fill="{STEELD}" stroke="#2A2F3D" stroke-width="4"/>')
    for k, base in enumerate((1690, 1732, 1772)):
        y1 = base + 16 * math.sin(t * 1.7 + k * 2.1)
        y2 = base + 16 * math.sin(t * 1.7 + k * 2.1 + 1.2)
        col = hexmix(LASER, GREENL, dis)
        dash = '' if dis < 0.5 else 'stroke-dasharray="18 14"'
        op = 1 - 0.45 * dis
        g.append(f'<g opacity="{op:.2f}"><path d="M70,{y1:.1f} L1010,{y2:.1f}" stroke="{col}" stroke-width="16" opacity="0.22" {dash}/>'
                 f'<path d="M70,{y1:.1f} L1010,{y2:.1f}" stroke="{col}" stroke-width="5" {dash}/></g>'
                 f'<circle cx="50" cy="{y1:.1f}" r="9" fill="{col}"/><circle cx="1030" cy="{y2:.1f}" r="9" fill="{col}"/>')
    # little RC car with a gadget, driving back and forth under the beams
    u = t * 0.42
    xs = 540 + 330 * math.sin(u * 2 * math.pi / 2.2)
    dirn = 1 if math.cos(u * 2 * math.pi / 2.2) >= 0 else -1
    wa = (t * 600) % 360
    car = (f'<g transform="translate({xs:.1f},1890) scale({dirn},1)">'
           f'<path d="M-30,-44 L-30,-84" stroke="{STEELL}" stroke-width="4"/><circle cx="-30" cy="-86" r="6" fill="{LASER if int(t*3)%2 else GOLD}"/>'
           f'<rect x="-66" y="-46" width="132" height="40" rx="12" fill="{GOLD}" stroke="{INK}" stroke-width="5"/>'
           f'<rect x="-8" y="-60" width="52" height="20" rx="6" fill="#2A2F3D" stroke="{INK}" stroke-width="4"/>'
           f'<circle cx="54" cy="-26" r="6" fill="{CREAM}"/>'
           + ''.join(f'<g transform="translate({wx},-4) rotate({wa:.0f})"><circle r="18" fill="{INK}"/><circle r="7" fill="{STEEL}"/><path d="M-14,0 H14 M0,-14 V14" stroke="{STEEL}" stroke-width="3"/></g>' for wx in (-40, 40))
           + '</g>')
    g.append(car)
    return ''.join(g)

# ---------------- caption card ----------------
def caption(lines, lt):
    size = 46; lh = 62
    for ln in lines:
        wl = sum(tw(s, 'HMontXB', size) for s, _ in ln)
        assert wl <= 860, (ln, wl)
    bh = 58 + lh * len(lines)
    o = ease((lt - 0.12) / 0.4)
    bx, bw = 60, 960
    y0 = 1588 - bh + 26 * (1 - o)
    txt = []
    for i, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{GOLD if hl else WHITE}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 76 + i*lh:.1f}" font-family="HMontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    return (f'<g opacity="{o:.2f}"><rect x="{bx}" y="{y0+10:.1f}" width="{bw}" height="{bh}" rx="24" fill="#000000" opacity="0.35"/>'
            f'<rect x="{bx}" y="{y0:.1f}" width="{bw}" height="{bh}" rx="24" fill="#111018" stroke="{GOLD}" stroke-width="5"/>'
            f'<path d="M{bx+22},{y0+40:.1f} V{y0+22:.1f} H{bx+40} M{bx+bw-40},{y0+22:.1f} H{bx+bw-22} V{y0+40:.1f} M{bx+22},{y0+bh-40:.1f} V{y0+bh-22:.1f} H{bx+40} M{bx+bw-40},{y0+bh-22:.1f} H{bx+bw-22} V{y0+bh-40:.1f}" stroke="{GOLD}" stroke-width="4" fill="none" opacity="0.7"/>'
            + ''.join(txt) + '</g>')

def pill(cx, cy, text, fill, color=WHITE, size=32, font='HMontXB', icon=None):
    w = tw(text, font, size) + 48 + (44 if icon else 0)
    h = size + 32
    x0 = cx - w / 2
    ic = ''
    tx = cx
    if icon == 'x':
        ic = f'<path d="M{x0+26:.1f},{cy-10:.1f} l20,20 M{x0+46:.1f},{cy-10:.1f} l-20,20" stroke="{color}" stroke-width="6" stroke-linecap="round"/>'
        tx = cx + 22
    return (f'<rect x="{x0:.1f}" y="{cy-h/2:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{fill}" stroke="{INK}" stroke-width="4"/>'
            + ic + T(f'{tx:.1f}', f'{cy + size*0.36:.1f}', esc(text), font, size, color))

def sparkle(x, y, r, t, ph=0, c=GOLDL):
    k = 0.55 + 0.45 * math.sin(t * 5 + ph)
    rr = r * k
    return f'<path d="M{x},{y-rr:.1f} Q{x},{y} {x+rr:.1f},{y} Q{x},{y} {x},{y+rr:.1f} Q{x},{y} {x-rr:.1f},{y} Q{x},{y} {x},{y-rr:.1f} Z" fill="{c}"/>'

# ---------------- backgrounds ----------------
def bg(i, t):
    if i == 0:
        g = [f'<rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}" fill="url(#bg0)"/>']
        for sx, base in ((120, 14), (960, -14)):
            a = math.radians(base + 6 * math.sin(t * 0.9 + sx))
            # spotlight cone from a fixture at the top edge, toward the crew
            tx = 540 + 700 * math.sin(a); ty = TOP + 1100
            g.append(f'<path d="M{sx-20},{TOP} L{sx+20},{TOP} L{tx+230:.1f},{ty:.1f} L{tx-230:.1f},{ty:.1f} Z" fill="url(#beam)" opacity="0.55"/>')
        g.append(f'<ellipse cx="540" cy="1362" rx="440" ry="70" fill="url(#pool)"/>')
        return ''.join(g)
    if i == 1:
        return (f'<rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}" fill="#15467F"/>'
                f'<rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}" fill="url(#grid)"/>')
    if i == 2:
        return (f'<rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}" fill="url(#bg2)"/>'
                f'<circle cx="870" cy="1250" r="250" fill="url(#pool2)"/>')
    if i == 3:
        return f'<rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}" fill="url(#bg3)"/>'
    if i == 4:
        fl = 0.5 + 0.5 * math.sin(t * 7)
        return (f'<rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}" fill="url(#bg4)"/>'
                f'<rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}" fill="{LASER}" opacity="{0.10*fl:.3f}"/>')
    if i == 5:
        g = [f'<rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}" fill="url(#bg5)"/>']
        rot = t * 8
        g.append(f'<g clip-path="url(#midclip)"><g transform="translate(540,960) rotate({rot:.1f})" opacity="0.16">'
                 + ''.join(f'<path d="M0,0 L{900*math.cos(math.radians(a-5)):.1f},{900*math.sin(math.radians(a-5)):.1f} L{900*math.cos(math.radians(a+5)):.1f},{900*math.sin(math.radians(a+5)):.1f} Z" fill="{GOLDL}"/>' for a in range(0, 360, 30))
                 + '</g></g>')
        return ''.join(g)
    return (f'<rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}" fill="{BLUE}"/>'
            f'<rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}" fill="url(#gridw)"/>')

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    k1, k2 = pop(lt, 0.05, 0.4), pop(lt, 0.25, 0.5)
    g.append(f'<g opacity="{k1:.2f}">' + T(540, 610 - 24 * (1 - k1), 'IS YOUR WEBSITE LOCKING', 'HBebas', 100, WHITE) + '</g>')
    sc = back(k2)
    shim = 0.5 + 0.5 * math.sin(t * 3)
    g.append(f'<g opacity="{k2:.2f}" transform="translate(540,800) scale({sc:.3f})">'
             + T(6, 10, 'CUSTOMERS OUT?', 'HBebas', 176, '#000000', extra='opacity="0.35"')
             + T(0, 0, 'CUSTOMERS OUT?', 'HBebas', 176, hexmix(GOLD, GOLDL, shim)) + '</g>')
    g.append(sparkle(180, 600, 26, t)); g.append(sparkle(905, 690, 30, t, 2.0))
    ck = [pop(lt, 0.45 + 0.15 * j, 0.4) for j in range(3)]
    g.append(f'<g opacity="{ck[0]:.2f}">' + person(290, 1370, 0.86, 'A', t, mouth='smile', ph=0.4) + '</g>')
    g.append(f'<g opacity="{ck[1]:.2f}">' + person(540, 1370, 0.86, 'B', t, L=((-78, -370), (-42, -386)), R=((78, -370), (42, -386)), prop='laptop', ph=1.3) + '</g>')
    g.append(f'<g opacity="{ck[2]:.2f}">' + person(790, 1370, 0.86, 'C', t, R=((80, -372), (36, -410)), prop='phone', ph=2.1) + '</g>')
    g.append(caption([cap('Is your website locking'), cap('customers out? *Here\'s the heist.*')], lt))
    return ''.join(g)

PATH2 = [(305, 628), (305, 790), (725, 790), (725, 846)]
def scene2(lt, t):
    g = []
    k = pop(lt, 0.0, 0.5)
    ln = CREAM
    g.append(f'<g opacity="{k:.2f}">')
    g.append(f'<rect x="100" y="370" width="880" height="990" rx="22" fill="none" stroke="{ln}" stroke-width="6"/>'
             f'<path d="M100,452 H980" stroke="{ln}" stroke-width="5"/>'
             + ''.join(f'<circle cx="{140+j*40}" cy="411" r="11" fill="none" stroke="{ln}" stroke-width="4"/>' for j in range(3))
             + T(560, 423, 'OAK &amp; IVY SALON (EXAMPLE SITE)', 'HMono', 32, ln))
    rooms = [(140, 490, 330, 270, 'HOME'), (510, 490, 430, 270, 'SERVICES'), (140, 820, 330, 230, 'GALLERY'), (140, 1090, 330, 230, 'CONTACT')]
    for x, y, w, h, name in rooms:
        g.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#1C5596" stroke="{ln}" stroke-width="4"/>' + T(x + w / 2, y + 56, name, 'HMono', 36, ln))
    g.append(T(305, 606, 'START', 'HMono', 30, GOLDL))
    # the vault room
    g.append(f'<rect x="510" y="820" width="430" height="500" rx="10" fill="#1C5596" stroke="{GOLDL}" stroke-width="5"/>')
    # doorways the path walks through
    g.append(f'<path d="M282,760 H328" stroke="#1C5596" stroke-width="10"/><path d="M702,820 H748" stroke="#1C5596" stroke-width="10"/>')
    rot = lt * 40
    g.append(f'<g transform="translate(725,1080)"><circle r="120" fill="none" stroke="{ln}" stroke-width="5"/><circle r="96" fill="none" stroke="{ln}" stroke-width="3" stroke-dasharray="10 9"/>'
             f'<g transform="rotate({rot:.1f})"><circle r="40" fill="none" stroke="{ln}" stroke-width="5"/>'
             + ''.join(f'<path d="M{40*math.cos(math.radians(a)):.1f},{40*math.sin(math.radians(a)):.1f} L{84*math.cos(math.radians(a)):.1f},{84*math.sin(math.radians(a)):.1f}" stroke="{ln}" stroke-width="5"/>' for a in range(0, 360, 60))
             + '</g></g>')
    g.append(pill(725, 1265, 'BOOK NOW', GREEN, WHITE, 34))
    g.append('</g>')
    # footsteps path
    pk = clamp((lt - 0.5) / 1.3)
    segs = [(PATH2[j], PATH2[j + 1]) for j in range(len(PATH2) - 1)]
    total = sum(math.dist(a, b) for a, b in segs)
    d = 0.0; step = 34; s_ = 0.0
    dots = []
    for a, b in segs:
        L = math.dist(a, b)
        while s_ <= d + L:
            u = (s_ - d) / L
            if s_ <= total * pk:
                dots.append((lerp(a[0], b[0], u), lerp(a[1], b[1], u)))
            s_ += step
        d += L
    for n, (x, y) in enumerate(dots):
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="7" fill="{GOLDL}"/>')
    # marker circle + note
    mk = clamp((lt - 1.6) / 0.6)
    Lc = 2 * math.pi * 150
    if mk > 0:
        g.append(f'<ellipse cx="725" cy="1080" rx="160" ry="150" fill="none" stroke="{LASER}" stroke-width="9" stroke-linecap="round" stroke-dasharray="{Lc:.0f} {Lc:.0f}" stroke-dashoffset="{Lc*(1-mk):.1f}" transform="rotate(-80 725 1080)"/>')
    nk = pop(lt, 2.0, 0.4)
    g.append(f'<g opacity="{nk:.2f}">' + T(725, 904, 'THE GOAL', 'HMarker', 50, GOLDL) + '</g>')
    g.append(caption([cap('The goal: get to the *Book* button.'), cap('Should be easy, right?')], lt))
    return ''.join(g)

def laser_row(t, y0, y1):
    g = []
    for px in (24, 1026):
        g.append(f'<rect x="{px}" y="{y0-10}" width="30" height="{y1-y0+20}" rx="8" fill="{STEELD}" stroke="#2A2F3D" stroke-width="4"/>')
    for k in range(3):
        a = y0 + 16 + k * (y1 - y0 - 32) / 2 + 12 * math.sin(t * 2 + k * 1.9)
        b = y0 + 16 + (2 - k) * (y1 - y0 - 32) / 2 + 12 * math.sin(t * 2 + k * 1.9 + 1.4)
        g.append(f'<path d="M54,{a:.1f} L1026,{b:.1f}" stroke="{LASER}" stroke-width="16" opacity="0.22"/>'
                 f'<path d="M54,{a:.1f} L1026,{b:.1f}" stroke="{LASER}" stroke-width="5"/>')
    return ''.join(g)

def browser(x, y, w, h, label):
    return (f'<rect x="{x+8}" y="{y+12}" width="{w}" height="{h}" rx="22" fill="#000000" opacity="0.35"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="22" fill="{WHITE}" stroke="{INK}" stroke-width="6"/>'
            f'<path d="M{x+3},{y+76} V{y+22} Q{x+3},{y+3} {x+22},{y+3} H{x+w-22} Q{x+w-3},{y+3} {x+w-3},{y+22} V{y+76} Z" fill="#2E3440"/>'
            f'<path d="M{x},{y+76} H{x+w}" stroke="{INK}" stroke-width="5"/>'
            + ''.join(f'<circle cx="{x+36+j*30}" cy="{y+39}" r="9" fill="{c}"/>' for j, c in enumerate(('#FF6159', '#FFBD2E', '#28C940')))
            + T(x + w / 2 + 40, y + 50, label, 'HMono', 30, CREAM))

def scene3(lt, t):
    g = [laser_row(t, 360, 470)]
    bk = pop(lt, 0.0, 0.4)
    bx, by, bw, bh = 70, 510, 610, 860
    g.append(f'<g opacity="{bk:.2f}">' + browser(bx, by, bw, bh, 'example site'))
    g.append(T(110, 652, 'Book your visit', 'HMontXB', 52, '#E2E2E2', 'start'))
    for j, wv in enumerate((520, 470, 500)):
        g.append(f'<rect x="110" y="{684 + j*30}" width="{wv}" height="14" rx="7" fill="#EFEFEF"/>')
    fk = pop(lt, 0.6, 0.35)
    g.append(f'<g opacity="{fk:.2f}">' + pill(260, 812, "Can't read it", LASER, WHITE, 32, icon='x') + '</g>')
    g.append(broken_img(110, 870, 250, 230) + broken_img(390, 870, 250, 230))
    ak = pop(lt, 1.2, 0.35)
    g.append(f'<g opacity="{ak:.2f}">' + pill(375, 1160, 'No alt text', LASER, WHITE, 32, icon='x') + '</g>')
    g.append(f'<rect x="110" y="1240" width="530" height="90" rx="45" fill="#F3F3F3" stroke="#E6E6E6" stroke-width="4"/>'
             + T(375, 1298, 'Book now', 'HMontXB', 40, '#DADADA'))
    g.append('</g>')
    # listener with a hand on the headphones
    pk = pop(lt, 0.3, 0.4)
    g.append(f'<g opacity="{pk:.2f}">' + person(872, 1370, 0.84, 'A', t, R=((118, -448), (54, -536)), mouth='flat', brow='puzzled', ph=0.4) + '</g>')
    # what the screen reader says
    sk_ = pop(lt, 0.9, 0.35)
    n = 4821 + int(max(0, lt - 0.9) / 0.7) % 3
    sx0, sy0, sw, sh = 710, 640, 340, 150
    g.append(f'<g opacity="{sk_:.2f}"><rect x="{sx0}" y="{sy0}" width="{sw}" height="{sh}" rx="26" fill="{CREAM}" stroke="{INK}" stroke-width="5"/>'
             f'<path d="M{sx0+128},{sy0+sh-3} L{sx0+150},{sy0+sh+34} L{sx0+172},{sy0+sh-3} Z" fill="{CREAM}" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
             f'<rect x="{sx0+122}" y="{sy0+sh-12}" width="56" height="10" fill="{CREAM}"/>'
             + T(sx0 + sw / 2, sy0 + 56, 'Screen reader:', 'HMontBold', 30, '#5A5A66')
             + T(sx0 + sw / 2, sy0 + 112, f'IMG_{n}.jpg', 'HMono', 38, INK) + '</g>')
    g.append(caption([cap('Trap 1: text too *faint* to read.'), cap('Photos with *no alt text*.')], lt))
    return ''.join(g)

def keycap(x, y, w, h, label, press):
    d = 10 * press
    return (f'<rect x="{x}" y="{y+12}" width="{w}" height="{h}" rx="18" fill="#3A4255" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="{x}" y="{y+d:.1f}" width="{w}" height="{h}" rx="18" fill="#E9ECF2" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="{x+12}" y="{y+d+10:.1f}" width="{w-24}" height="{h-30}" rx="12" fill="{WHITE}"/>'
            + T(x + w / 2, f'{y + d + h/2 + 8:.1f}', label, 'HMontXB', 40, INK))

def scene4(lt, t):
    g = []
    ka = pop(lt, 0.0, 0.4)
    g.append(f'<g opacity="{ka:.2f}"><rect x="70" y="350" width="940" height="480" rx="28" fill="#121826" stroke="{STEEL}" stroke-width="4"/>'
             + T(110, 420, 'MOUSE-ONLY BUTTON', 'HBebas', 56, GOLD, 'start'))
    pr1 = 1 if (lt % 0.9) < 0.22 else 0
    pr2 = 1 if ((lt + 0.45) % 0.9) < 0.22 else 0
    g.append(keycap(120, 470, 220, 120, 'Tab', pr1) + keycap(120, 640, 220, 120, 'Enter', pr2))
    # dashed path blocked
    g.append(f'<path d="M370,620 H560" stroke="{STEEL}" stroke-width="6" stroke-dasharray="14 12"/>'
             f'<circle cx="465" cy="620" r="34" fill="{LASER}" stroke="{INK}" stroke-width="4"/>'
             f'<path d="M452,607 l26,26 M478,607 l-26,26" stroke="{WHITE}" stroke-width="7" stroke-linecap="round"/>')
    g.append(f'<rect x="600" y="540" width="350" height="110" rx="55" fill="#3B4A63" stroke="{INK}" stroke-width="5"/>'
             + T(735, 611, 'Book now', 'HMontXB', 42, '#C9D0DD') + lock_icon(890, 593, 1.15, GOLD, GOLD))
    g.append(pill(775, 730, "Keyboard can't reach it", LASER, WHITE, 30))
    g.append('</g>')
    kb = pop(lt, 0.5, 0.4)
    g.append(f'<g opacity="{kb:.2f}"><rect x="70" y="860" width="940" height="510" rx="28" fill="#121826" stroke="{STEEL}" stroke-width="4"/>'
             + T(110, 930, 'TINY TAP TARGETS', 'HBebas', 56, GOLD, 'start'))
    # phone
    px, py, pw, ph_ = 130, 960, 290, 390
    g.append(f'<rect x="{px}" y="{py}" width="{pw}" height="{ph_}" rx="40" fill="{INK}" stroke="#3A4255" stroke-width="4"/>'
             f'<rect x="{px+16}" y="{py+40}" width="{pw-32}" height="{ph_-80}" rx="18" fill="{WHITE}"/>'
             f'<rect x="{px+110}" y="{py+14}" width="70" height="12" rx="6" fill="#3A4255"/>')
    for j, wv in enumerate((200, 160, 190, 140)):
        g.append(f'<rect x="{px+40}" y="{py+70+j*34}" width="{wv}" height="16" rx="8" fill="#DADFE6"/>')
    bxc, byc = px + 190, py + 240
    g.append(f'<rect x="{bxc-24}" y="{byc-10}" width="48" height="20" rx="10" fill="{GREEN}"/>')
    # thumb tap attempts that land beside the tiny button
    cyc = (lt % 1.1) / 1.1
    spots = [(-58, -40), (46, 52), (-50, 48)]
    sx, sy = spots[int(lt / 1.1) % 3]
    tx, ty = bxc + sx, byc + sy
    rk = ease(cyc / 0.35)
    g.append(f'<g clip-path="url(#phoneclip)"><circle cx="{tx:.1f}" cy="{ty:.1f}" r="{44*rk:.1f}" fill="{LASER}" opacity="{0.25*(1-cyc):.2f}"/>'
             f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="40" fill="none" stroke="{LASER}" stroke-width="5" stroke-dasharray="10 8" opacity="{rk*(1-0.6*cyc):.2f}"/></g>')
    # size comparison
    g.append(f'<circle cx="610" cy="1130" r="92" fill="{CREAM}" fill-opacity="0.10" stroke="{CREAM}" stroke-width="5" stroke-dasharray="14 10"/>'
             + ''.join(f'<ellipse cx="610" cy="{1136 - 2*k}" rx="{12+11*k}" ry="{16+13*k}" fill="none" stroke="{CREAM}" stroke-width="5" stroke-linecap="round" stroke-dasharray="{40+30*k} 14" transform="rotate({-8+6*k} 610 1136)"/>' for k in range(5))
             + T(610, 1290, 'Your thumb', 'HMontXB', 32, CREAM))
    pulse = 1 + 0.08 * math.sin(t * 6)
    g.append(f'<g transform="translate(860,1130) scale({pulse:.3f})"><rect x="-26" y="-11" width="52" height="22" rx="11" fill="{GREEN}" stroke="{CREAM}" stroke-width="3"/></g>'
             + T(860, 1290, 'The button', 'HMontXB', 32, CREAM))
    g.append('</g>')
    g.append(caption([cap('Trap 2: buttons that need a *mouse*.'), cap('And tap targets way too *tiny*.')], lt))
    return ''.join(g)

def vault_door(cx, cy, r, wheel_rot, t, plate=None):
    g = [f'<circle cx="{cx}" cy="{cy}" r="{r+22}" fill="#4A5266" stroke="{INK}" stroke-width="6"/>',
         f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#steel)" stroke="{INK}" stroke-width="6"/>',
         f'<circle cx="{cx}" cy="{cy}" r="{r-26}" fill="none" stroke="#7E879B" stroke-width="5"/>']
    for k in range(12):
        a = math.radians(k * 30 + 15)
        g.append(f'<circle cx="{cx + (r-13)*math.cos(a):.1f}" cy="{cy + (r-13)*math.sin(a):.1f}" r="7" fill="#5C657A"/>')
    if plate:
        g.append(plate)
    wy = cy + 50
    g.append(f'<g transform="translate({cx},{wy}) rotate({wheel_rot:.1f})"><circle r="104" fill="none" stroke="{INK}" stroke-width="22"/><circle r="104" fill="none" stroke="#D7DCE6" stroke-width="12"/>'
             + ''.join(f'<path d="M0,0 L{104*math.cos(math.radians(a)):.1f},{104*math.sin(math.radians(a)):.1f}" stroke="{INK}" stroke-width="20" stroke-linecap="round"/><path d="M0,0 L{104*math.cos(math.radians(a)):.1f},{104*math.sin(math.radians(a)):.1f}" stroke="#D7DCE6" stroke-width="10" stroke-linecap="round"/>' for a in (0, 60, 120, 180, 240, 300))
             + f'<circle r="30" fill="#D7DCE6" stroke="{INK}" stroke-width="6"/></g>')
    return ''.join(g)

def beacon(x, y, t, ph=0):
    a = (t * 300 + ph) % 360
    on = math.cos(math.radians(a))
    g = [f'<g clip-path="url(#beaconclip{0 if x < 540 else 1})"><g transform="translate({x},{y-20}) rotate({a:.0f})">'
         f'<path d="M0,0 L120,-34 L120,34 Z" fill="{LASER}" opacity="0.35"/><path d="M0,0 L-120,-34 L-120,34 Z" fill="{LASER}" opacity="0.35"/></g></g>',
         f'<rect x="{x-46}" y="{y}" width="92" height="24" rx="6" fill="#2A2F3D" stroke="{INK}" stroke-width="4"/>',
         f'<path d="M{x-36},{y} V{y-26} A36,36 0 0 1 {x+36},{y-26} V{y} Z" fill="{hexmix("#8A1424", LASER, 0.5+0.5*on)}" stroke="{INK}" stroke-width="5"/>',
         f'<rect x="{x-20}" y="{y-50}" width="12" height="30" rx="6" fill="{WHITE}" opacity="0.45"/>']
    return ''.join(g)

def scene5(lt, t):
    g = []
    k = pop(lt, 0.0, 0.4)
    jig = 7 * math.sin(t * 22) * clamp(1 - abs(((lt % 1.2) - 0.3) / 0.3))
    plate = (f'<rect x="440" y="440" width="200" height="74" rx="12" fill="#14050A" stroke="{INK}" stroke-width="5"/>'
             + T(540, 499, 'LOCKED', 'HBebas', 64, LASER))
    g.append(f'<g opacity="{k:.2f}">' + vault_door(540, 640, 228, jig, t, plate) + '</g>')
    g.append(beacon(196, 470, t) + beacon(884, 470, t, 180))
    ck = [pop(lt, 0.3 + 0.12 * j, 0.4) for j in range(3)]
    g.append(f'<g opacity="{ck[0]:.2f}">' + person(300, 1370, 0.72, 'A', t, mouth='sad', brow='sad', ph=0.4) + '</g>')
    g.append(f'<g opacity="{ck[1]:.2f}">' + person(540, 1370, 0.72, 'B', t, L=((-78, -370), (-42, -386)), R=((78, -370), (42, -386)), prop='laptop', mouth='sad', brow='sad', ph=1.3) + '</g>')
    g.append(f'<g opacity="{ck[2]:.2f}">' + person(780, 1370, 0.72, 'C', t, R=((80, -372), (36, -410)), prop='phone', mouth='sad', brow='sad', ph=2.1) + '</g>')
    g.append(caption([cap('So real people get *locked out*.'), cap('And they book *somewhere else*.')], lt))
    return ''.join(g)

FIXES = [('Readable text', 'contrast'), ('Alt text on photos', 'img'), ('Keyboard friendly', 'key'), ('Bigger tap targets', 'tap')]
def scene6(lt, t):
    g = []
    for j, (label, _) in enumerate(FIXES):
        row, col = divmod(j, 2)
        x0 = 70 + col * 480; y0 = 350 + row * 118; w = 460; h = 96
        on = clamp((lt - (0.35 + 0.38 * j)) / 0.2)
        ap = pop(lt, 0.05 * j, 0.35)
        fill = hexmix('#3A2E1A', GREEN, on)
        sc = 1 + 0.08 * math.sin(math.pi * on)
        g.append(f'<g opacity="{ap:.2f}" transform="translate({x0+w/2},{y0+h/2}) scale({sc:.3f}) translate({-x0-w/2},{-y0-h/2})">'
                 f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="48" fill="{fill}" stroke="{GOLD}" stroke-width="4"/>'
                 f'<circle cx="{x0+50}" cy="{y0+h/2}" r="30" fill="{WHITE if on > 0.5 else "#5A4A2A"}"/>'
                 + (check_icon(x0 + 50, y0 + h / 2, 1.0, GREEN, 7) if on > 0.5 else lock_icon(x0 + 50, y0 + h / 2 + 2, 0.9, GOLD, GOLD))
                 + T(x0 + 96, y0 + h / 2 + 11, label, 'HMontXB', 31, WHITE, 'start') + '</g>')
    # vault opens: the door swings out to the left on its hinge
    cx, cy, r = 640, 985, 230
    op = easeio((lt - 1.95) / 1.1)
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r+22}" fill="#4A5266" stroke="{INK}" stroke-width="6"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#vaultin)" stroke="{INK}" stroke-width="6"/>')
    bk = pop(lt, 2.5, 0.4)
    bs = back(bk) * (1 + 0.03 * math.sin(t * 5))
    g.append(f'<g opacity="{bk:.2f}" transform="translate({cx},{cy}) scale({bs:.3f})"><rect x="-160" y="-52" width="320" height="104" rx="52" fill="{GREEN}" stroke="{INK}" stroke-width="5"/>'
             + check_icon(-112, 0, 1.0, WHITE, 7) + T(26, 15, 'Book now', 'HMontXB', 42, WHITE) + '</g>')
    th = math.radians(op * 130)
    c = math.cos(th)
    rx = r * abs(c)
    if op < 0.01:
        g.append(vault_door(cx, cy, r, lt * 30, t)[len(f'<circle cx="{cx}" cy="{cy}" r="{r+22}" fill="#4A5266" stroke="{INK}" stroke-width="6"/>'):])
    elif c > 0:
        dcx = (cx - r) + rx
        g.append(f'<g transform="translate({dcx:.1f},{cy}) scale({max(rx/r, 0.02):.3f},1) translate({-cx},{-cy})">'
                 + vault_door(cx, cy, r, lt * 30, t)[len(f'<circle cx="{cx}" cy="{cy}" r="{r+22}" fill="#4A5266" stroke="{INK}" stroke-width="6"/>'):] + '</g>')
    else:
        hinge = cx - r - 46
        dcx = hinge - rx
        back_side = (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#8F98AB" stroke="{INK}" stroke-width="6"/>'
                     f'<circle cx="{cx}" cy="{cy}" r="{r-30}" fill="none" stroke="#6C7488" stroke-width="6"/>'
                     + ''.join(f'<rect x="{cx-r+40}" y="{cy-90+k*70}" width="{2*r-80}" height="18" rx="9" fill="#6C7488"/>' for k in range(3)))
        g.append(f'<rect x="{hinge+3}" y="{cy-120}" width="13" height="70" rx="5" fill="#3A4152" stroke="{INK}" stroke-width="4"/>'
                 f'<rect x="{hinge+3}" y="{cy+50}" width="13" height="70" rx="5" fill="#3A4152" stroke="{INK}" stroke-width="4"/>')
        g.append(f'<g transform="translate({dcx:.1f},{cy}) scale({max(rx/r, 0.02):.3f},1) translate({-cx},{-cy})">' + back_side + '</g>')
    if op > 0.6:
        for j in range(8):
            ph = j * 0.7
            u = ((lt * 0.9 + ph) % 1.2) / 1.2
            ang = math.radians(-150 + j * 20)
            x = 640 + 250 * u * math.cos(ang) * 1.2
            y = 950 + 250 * u * math.sin(ang)
            if y < 1200:
                g.append(sparkle(round(x, 1), round(y, 1), 16, t, j, GOLDL))
    g.append(caption([cap('The fix: clear text, bigger targets.'), cap('*Everyone gets in!*')], lt))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    k = ease(lt / 0.5)
    lw = 640; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{360 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    g.append(f'<g opacity="{hk:.2f}">' + T(540, 692, 'Is your site', 'HMontBlack', 76, WHITE) + T(540, 784, 'locking people out?', 'HMontBlack', 64, GOLDL) + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(540,900) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-290" y="-60" width="580" height="120" rx="60" fill="#000000" opacity="0.25" transform="translate(6,10)"/>'
             f'<rect x="-290" y="-60" width="580" height="120" rx="60" fill="{GOLD}" stroke="{INK}" stroke-width="6"/>'
             + T(0, 18, 'Send me a DM', 'HMontXB', 52, INK) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(540, 1036, 'thirdhandai.com', 'HMontBold', 40, WHITE) + '</g>')
    ck = [pop(lt, 0.7 + 0.12 * j, 0.4) for j in range(3)]
    wave = 14 * math.sin(t * 8)
    g.append(f'<g opacity="{ck[0]:.2f}">' + person(290, 1590, 0.76, 'A', t, mouth='open', ph=0.4) + '</g>')
    g.append(f'<g opacity="{ck[1]:.2f}">' + person(540, 1590, 0.76, 'B', t, L=((-78, -370), (-42, -386)), R=((78, -370), (42, -386)), prop='laptop', mouth='smile', ph=1.3) + '</g>')
    g.append(f'<g opacity="{ck[2]:.2f}">' + person(790, 1590, 0.76, 'C', t, R=((106, -520), (122 + wave, -622)), mouth='open', ph=2.1) + '</g>')
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

DEFS = ('<defs>'
        f'<clipPath id="camclip"><rect x="0" y="0" width="370" height="212"/></clipPath>'
        f'<clipPath id="midclip"><rect x="0" y="{TOP}" width="{W}" height="{FLOOR-TOP}"/></clipPath>'
        f'<clipPath id="phoneclip"><rect x="146" y="1000" width="258" height="310" rx="18"/></clipPath>'
        f'<clipPath id="beaconclip0"><rect x="60" y="330" width="250" height="190"/></clipPath>'
        f'<clipPath id="beaconclip1"><rect x="770" y="330" width="250" height="190"/></clipPath>'
        '<linearGradient id="cone" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFFFFF" stop-opacity="0.35"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'
        '<linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FFE7B0" stop-opacity="0.45"/><stop offset="1" stop-color="#FFE7B0" stop-opacity="0.05"/></linearGradient>'
        '<radialGradient id="pool"><stop offset="0" stop-color="#FFE7B0" stop-opacity="0.35"/><stop offset="1" stop-color="#FFE7B0" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="pool2"><stop offset="0" stop-color="#7FE0D2" stop-opacity="0.30"/><stop offset="1" stop-color="#7FE0D2" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="spot"><stop offset="0" stop-color="#FFF4D0" stop-opacity="0.28"/><stop offset="1" stop-color="#FFF4D0" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="bg0" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1B1628"/><stop offset="1" stop-color="#3A2B52"/></linearGradient>'
        '<linearGradient id="bg2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0C1F24"/><stop offset="1" stop-color="#17383F"/></linearGradient>'
        '<linearGradient id="bg3" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1B2436"/><stop offset="1" stop-color="#2C3A55"/></linearGradient>'
        '<linearGradient id="bg4" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4A0E18"/><stop offset="1" stop-color="#7A1A28"/></linearGradient>'
        '<linearGradient id="bg5" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A1F0E"/><stop offset="1" stop-color="#4E3713"/></linearGradient>'
        '<linearGradient id="wallg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1B1A24"/><stop offset="1" stop-color="#14131B"/></linearGradient>'
        '<linearGradient id="floorg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A2934"/><stop offset="1" stop-color="#1A1921"/></linearGradient>'
        '<radialGradient id="steel" cx="0.4" cy="0.35" r="0.8"><stop offset="0" stop-color="#C6CDDA"/><stop offset="1" stop-color="#7A8397"/></radialGradient>'
        '<radialGradient id="vaultin" cx="0.55" cy="0.5" r="0.6"><stop offset="0" stop-color="#FFE9A8"/><stop offset="0.6" stop-color="#F2B33D"/><stop offset="1" stop-color="#9A6A12"/></radialGradient>'
        '<pattern id="grid" width="60" height="60" patternUnits="userSpaceOnUse"><path d="M0,0.5 H60 M0.5,0 V60" stroke="#3A6EAD" stroke-width="2"/><path d="M0,30.5 H60 M30.5,0 V60" stroke="#2A5C98" stroke-width="1"/></pattern>'
        '<pattern id="gridw" width="60" height="60" patternUnits="userSpaceOnUse"><path d="M0,0.5 H60 M0.5,0 V60" stroke="#FFFFFF" stroke-width="2" opacity="0.10"/></pattern>'
        '</defs>')

def frame_svg(t):
    i = max(j for j, (s, e) in enumerate(SCENES) if t >= s)
    s, e = SCENES[i]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', DEFS]
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    if prev is not None: parts.append(bg(prev, t))
    parts.append(f'<g opacity="{a:.3f}">{bg(i, t)}</g>')
    dis = clamp((t - (SCENES[5][0] + 1.9)) / 0.8)
    parts.append(floor_band(t, dis))
    # content dips: the old scene clears out before the new one comes in, so text never double-exposes
    ao = clamp(1 - 2 * a) if prev is not None else 0.0
    ai = clamp(2 * a - 1) if prev is not None else 1.0
    if prev is not None and ao > 0: parts.append(f'<g opacity="{ao:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}</g>')
    if ai > 0: parts.append(f'<g opacity="{ai:.3f}">{SCENE_FN[i](t - s, t)}</g>')
    parts.append(top_band(t, i))
    if prev is not None and ao > 0: parts.append(chapter(prev, ao))
    if ai > 0: parts.append(chapter(i, ai))
    parts.append('</svg>')
    return ''.join(parts)

def render(n):
    t = n / FPS
    out = os.path.join(HERE, 'frames', f'f{n:04d}.png')
    p = subprocess.run(['rsvg-convert', '-w', str(W), '-h', str(H), '-o', out], input=frame_svg(t).encode(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())
    return n

if __name__ == '__main__':
    os.makedirs(os.path.join(HERE, 'frames'), exist_ok=True)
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
