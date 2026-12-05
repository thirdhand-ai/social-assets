#!/usr/bin/env python3
"""Third Hand AI reel: "Who gets the booking?" (TV game show).
One SVG per video frame -> rsvg-convert -> ffmpeg. Fonts (made by fonts.py) (GMont*, GBungee*)."""
import math, random, base64, os, sys, subprocess
from multiprocessing import Pool
from PIL import ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
# Fonts: fonts.py makes them in src/fonts/ (or $FONTDIR) on first run and points rsvg-convert at them.
import fonts as _fonts
FONTDIR = _fonts.setup()
FRAMEDIR = os.environ.get('FRAMEDIR', os.path.join(HERE, 'frames'))

INK = '#1A1033'; NAVY = '#14104A'; GOLD = '#FFC93C'; GOLDD = '#D99A14'; MAG = '#E23E73'; MAGD = '#A9244F'
PURP = '#4B2A9B'; BLUE = '#2A73D9'; GREEN = '#1A845C'; GREENL = '#2BBF7F'; RED = '#E5383B'; CYAN = '#3CD3F0'
WHITE = '#FFFFFF'; CREAM = '#FFF7E6'; SILVER = '#C9CEDA'

SCENES = [(0.0, 5.49), (5.49, 10.94), (10.94, 15.64), (15.64, 22.59), (22.59, 27.96), (27.96, 32.27), (32.27, 35.74)]
DUR = SCENES[-1][1]
FADE = 0.35

# sunburst backdrop tones per scene
BACKS = [('#6A3FC8', '#5732AE'),   # purple
         ('#22A3B4', '#1B8C9C'),   # teal
         ('#2E3C94', '#26317C'),   # night indigo (9:40 PM)
         ('#D0405C', '#B8324D'),   # tension red
         ('#24A06F', '#1C875C'),   # brand green
         ('#F4AE3E', '#E89A22'),   # winner gold
         ('#2F7BE0', '#2468C8')]   # CTA brand blue
SIGNS = ['GAME NIGHT', 'MEET THE SHOPS', 'ROUND 1', 'ROUND 2', 'ROUND 3', 'WINNER!', 'YOUR TURN']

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
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'

def fit(text, font, size, maxw):
    while tw(text, font, size) > maxw and size > 30: size -= 2
    assert tw(text, font, size) <= maxw, (text, size)
    return size

def shade(c, k):
    a = [int(c[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(v * k))) for v in a)

def cap(s):
    out = []; hl = False
    for part in s.split('*'):
        if part: out.append((part, hl))
        hl = not hl
    return out

# ---------------- icons (48x48 box centred on x,y) ----------------
PHONE_D = 'M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z'

def icon(kind, x, y, s=1.0, c=WHITE):
    g = f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
    if kind == 'phone':
        g += f'<path d="{PHONE_D}" transform="translate(-24,-24) scale(2)" fill="{c}"/>'
    elif kind == 'cal':
        g += (f'<rect x="-20" y="-16" width="40" height="36" rx="6" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M-20,-4 H20" stroke="{c}" stroke-width="5"/><path d="M-10,-22 v10 M10,-22 v10" stroke="{c}" stroke-width="5" stroke-linecap="round"/>'
              f'<path d="M-8,8 l6,6 l11,-12" fill="none" stroke="{c}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>')
    elif kind == 'check':
        g += f'<path d="M-14,0 l9,10 l19,-20" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    elif kind == 'scissors':
        g += (f'<circle cx="-12" cy="12" r="8" fill="none" stroke="{c}" stroke-width="5"/><circle cx="12" cy="12" r="8" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M-7,6 L14,-20 M7,6 L-14,-20" stroke="{c}" stroke-width="5" stroke-linecap="round"/>')
    elif kind == 'moon':
        g += f'<path d="M6,-20 A20,20 0 1 0 20,8 A15,15 0 1 1 6,-20 Z" fill="{c}"/>'
    elif kind == 'vm':
        g += (f'<circle cx="-12" cy="0" r="9" fill="none" stroke="{c}" stroke-width="5"/><circle cx="12" cy="0" r="9" fill="none" stroke="{c}" stroke-width="5"/>'
              f'<path d="M-12,9 H12" stroke="{c}" stroke-width="5"/>')
    elif kind == 'missed':
        g += (f'<path d="{PHONE_D}" transform="translate(-20,-16) scale(1.5)" fill="{c}"/>'
              f'<path d="M6,-18 l12,12 M18,-18 l-12,12" stroke="{c}" stroke-width="5" stroke-linecap="round"/>')
    return g + '</g>'

# ---------------- people (feet at y=0, head top near y=-574) ----------------
def limb(pts, color, w):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return (f'<path d="{d}" stroke="{INK}" stroke-width="{w+8}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>')

POSES = {
    'idle':      ((-76, -352), (-72, -270), (76, -352), (72, -270)),
    'mic':       ((-86, -360), (-34, -446), (82, -356), (88, -272)),
    'mic_point': ((-86, -360), (-34, -446), (112, -498), (150, -582)),
    'mic_present': ((-86, -360), (-34, -446), (124, -404), (198, -432)),
    'phone_ear': ((-76, -352), (-72, -270), (100, -398), (46, -506)),
    'hold_phone': ((-82, -354), (-30, -380), (82, -354), (28, -384)),
    'cheer':     ((-114, -520), (-136, -610), (114, -520), (136, -610)),
    'lean':      ((-98, -382), (-84, -326), (98, -382), (84, -326)),
    'shrug':     ((-96, -362), (-154, -390), (96, -362), (154, -390)),
}

def mic(hx, hy):
    dx, dy = 0 - hx, -496 - hy; L = math.hypot(dx, dy) or 1; ux, uy = dx / L, dy / L
    x1, y1 = hx - ux * 16, hy - uy * 16; x2, y2 = hx + ux * 34, hy + uy * 34
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{INK}" stroke-width="20" stroke-linecap="round"/>'
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#2B2B36" stroke-width="13" stroke-linecap="round"/>'
            f'<circle cx="{hx+ux*46:.1f}" cy="{hy+uy*46:.1f}" r="17" fill="{SILVER}" stroke="{INK}" stroke-width="4"/>'
            f'<circle cx="{hx+ux*46:.1f}" cy="{hy+uy*46:.1f}" r="9" fill="none" stroke="#8A90A0" stroke-width="3"/>')

def figure(x, y, s, look, pose, t, mood='smile', flip=False, phone_glow=False, sway_amt=1.0):
    skin = look['skin']; hair = look['hair']; sk2 = shade(skin, 0.86)
    eL, hL, eR, hR = POSES[pose]
    if pose == 'mic_point':
        k = 6 * math.sin(t * 3.4); eR = (eR[0], eR[1] + k * 0.5); hR = (hR[0] + k * 0.3, hR[1] + k)
    if pose == 'cheer':
        k = 10 * math.sin(t * 7); hL = (hL[0] - k * 0.3, hL[1] + k); hR = (hR[0] + k * 0.3, hR[1] - k)
    if pose == 'mic_present':
        k = 5 * math.sin(t * 3); hR = (hR[0], hR[1] + k)
    g = []
    # legs
    trous = look['trousers']; shoe = look['shoes']
    for sg in (-1, 1):
        g.append(limb([(sg * 26, -252), (sg * 29, -134), (sg * 31, -30)], trous, 44))
    for sg in (-1, 1):
        ax = sg * 31
        if sg < 0: d = f'M{ax+22},0 L{ax-34},0 Q{ax-38},-24 {ax-12},-32 L{ax+22},-34 Z'
        else: d = f'M{ax-22},0 L{ax+34},0 Q{ax+38},-24 {ax+12},-32 L{ax-22},-34 Z'
        g.append(f'<path d="{d}" fill="{shoe}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
        if look.get('sole'):
            g.append(f'<path d="M{ax-34 if sg<0 else ax-22},-6 H{ax+22 if sg<0 else ax+34}" stroke="{look["sole"]}" stroke-width="7"/>')
    # back hair (long hair falls behind the neck and shoulders)
    hs = look['hairstyle']
    if hs == 'long':
        g.append(f'<path d="M-46,-540 C-56,-600 56,-600 46,-540 C50,-500 54,-472 60,-446 Q0,-436 -60,-446 C-54,-472 -50,-500 -46,-540 Z" fill="{hair}" stroke="{INK}" stroke-width="4"/>')
    # neck
    g.append(f'<rect x="-13" y="-484" width="26" height="42" fill="{skin}" stroke="{INK}" stroke-width="4"/><rect x="-11" y="-470" width="22" height="10" fill="{sk2}"/>')
    # torso
    torso = 'M-64,-452 Q-80,-448 -78,-420 L-70,-244 Q0,-234 70,-244 L78,-420 Q80,-448 64,-452 Q40,-460 18,-460 L0,-442 L-18,-460 Q-40,-460 -64,-452 Z'
    of = look['outfit']
    if of == 'blazer':
        jk = look['jacket']; jk2 = shade(jk, 0.7)
        g.append(f'<path d="{torso}" fill="{jk}" stroke="{INK}" stroke-width="4"/>')
        g.append('<path d="M-22,-460 L0,-372 L22,-460 Z" fill="#FFFFFF"/>')
        g.append(f'<path d="M-24,-460 L-40,-428 L-28,-424 L-4,-370 L-2,-384 Z" fill="#1C1830"/><path d="M24,-460 L40,-428 L28,-424 L4,-370 L2,-384 Z" fill="#1C1830"/>')
        g.append(f'<path d="M-2,-454 L-20,-464 L-20,-442 Z M2,-454 L20,-464 L20,-442 Z" fill="#1C1830"/><circle cx="0" cy="-454" r="5" fill="#1C1830"/>')
        g.append(f'<circle cx="0" cy="-342" r="5" fill="{GOLD}"/><circle cx="0" cy="-312" r="5" fill="{GOLD}"/>')
        g.append(f'<path d="M36,-410 L60,-410 L58,-402 L38,-402 Z" fill="{GOLD}"/><path d="M39,-410 L46,-421 L54,-410 Z" fill="{GOLD}"/>')
        g.append(f'<path d="M-62,-330 H-32 M32,-330 H62" stroke="{jk2}" stroke-width="4"/>')
        sleeve = jk; cuff = '#FFFFFF'
    elif of == 'jacket':
        tee = look['tee']; jk = look['jacket']; jk2 = shade(jk, 0.8)
        g.append(f'<path d="{torso}" fill="{tee}" stroke="{INK}" stroke-width="4"/>')
        g.append(f'<path d="M-18,-460 Q0,-440 18,-460" stroke="{shade(tee,0.8)}" stroke-width="6" fill="none"/>')
        g.append(f'<path d="M-64,-452 Q-80,-448 -78,-420 L-70,-244 Q-48,-238 -30,-240 L-26,-430 L-24,-460 Q-44,-460 -64,-452 Z" fill="{jk}" stroke="{INK}" stroke-width="4"/>')
        g.append(f'<path d="M64,-452 Q80,-448 78,-420 L70,-244 Q48,-238 30,-240 L26,-430 L24,-460 Q44,-460 64,-452 Z" fill="{jk}" stroke="{INK}" stroke-width="4"/>')
        g.append(f'<path d="M-66,-268 H-30 M30,-268 H66" stroke="{jk2}" stroke-width="8"/>')
        g.append(f'<rect x="-62" y="-404" width="26" height="24" rx="4" fill="none" stroke="{jk2}" stroke-width="4"/><rect x="36" y="-404" width="26" height="24" rx="4" fill="none" stroke="{jk2}" stroke-width="4"/>')
        sleeve = jk; cuff = jk2
    else:  # barber smock
        sm = look['smock']; sm2 = shade(sm, 0.8)
        g.append(f'<path d="{torso}" fill="{sm}" stroke="{INK}" stroke-width="4"/>')
        g.append(f'<path d="M-24,-460 L0,-420 L24,-460" fill="none" stroke="{sm2}" stroke-width="8" stroke-linejoin="round"/>')
        g.append(f'<path d="M-4,-420 L-4,-250" stroke="{sm2}" stroke-width="4"/>')
        for yy in (-400, -360, -320, -280): g.append(f'<circle cx="8" cy="{yy}" r="4.5" fill="{WHITE}"/>')
        g.append(f'<rect x="-60" y="-380" width="40" height="44" rx="6" fill="{sm2}"/>' + icon('scissors', -40, -366, 0.55, WHITE))
        sleeve = sm; cuff = sm2
    def arm(sh, el, hd):
        out = limb([sh, el, hd], sleeve, 30)
        if cuff:
            dx, dy = hd[0] - el[0], hd[1] - el[1]; L = math.hypot(dx, dy) or 1
            out += f'<path d="M{hd[0]-dx/L*20:.1f},{hd[1]-dy/L*20:.1f} L{hd[0]-dx/L*10:.1f},{hd[1]-dy/L*10:.1f}" stroke="{cuff}" stroke-width="30" stroke-linecap="butt"/>'
        out += f'<circle cx="{hd[0]:.1f}" cy="{hd[1]:.1f}" r="15" fill="{skin}" stroke="{INK}" stroke-width="4"/>'
        return out
    shL, shR = (-60, -440), (60, -440)
    larm = arm(shL, eL, hL); rarm = arm(shR, eR, hR)
    extra = ''
    if pose.startswith('mic'):
        larm = arm(shL, eL, hL) + mic(*hL) + f'<circle cx="{hL[0]:.1f}" cy="{hL[1]:.1f}" r="15" fill="{skin}" stroke="{INK}" stroke-width="4"/>'
    if pose == 'mic_point':
        dx, dy = hR[0] - eR[0], hR[1] - eR[1]; L = math.hypot(dx, dy)
        extra += f'<circle cx="{hR[0]:.1f}" cy="{hR[1]:.1f}" r="15" fill="{skin}" stroke="{INK}" stroke-width="4"/>'
    if pose == 'hold_phone':
        glow = f'<rect x="-30" y="-430" width="60" height="96" rx="12" fill="{CYAN}" opacity="0.35"/>' if phone_glow else ''
        extra += (glow + f'<rect x="-24" y="-424" width="48" height="84" rx="9" fill="{INK}"/><rect x="-19" y="-416" width="38" height="66" rx="5" fill="#8FD8FF"/>'
                  f'<circle cx="-30" cy="-380" r="15" fill="{skin}" stroke="{INK}" stroke-width="4"/><circle cx="28" cy="-384" r="15" fill="{skin}" stroke="{INK}" stroke-width="4"/>')
    # head
    hd = [f'<ellipse cx="-40" cy="-524" rx="8" ry="12" fill="{skin}" stroke="{INK}" stroke-width="4"/><ellipse cx="40" cy="-524" rx="8" ry="12" fill="{skin}" stroke="{INK}" stroke-width="4"/>',
          f'<ellipse cx="0" cy="-526" rx="40" ry="47" fill="{skin}" stroke="{INK}" stroke-width="4"/>']
    if hs == 'slick':
        hd.append(f'<path d="M-42,-530 C-48,-586 -6,-596 14,-590 C40,-584 48,-560 42,-528 C38,-550 30,-560 16,-564 C2,-568 -10,-566 -18,-560 C-28,-554 -36,-544 -42,-530 Z" fill="{hair}" stroke="{INK}" stroke-width="4"/>'
                  f'<path d="M-16,-586 C-4,-576 12,-570 30,-568" stroke="#B9B4C8" stroke-width="5" fill="none" stroke-linecap="round"/>')
    elif hs == 'long':
        hd.append(f'<path d="M-42,-522 C-50,-588 44,-596 42,-524 C34,-552 18,-560 0,-556 C-4,-546 -16,-540 -26,-542 C-32,-536 -38,-530 -42,-522 Z" fill="{hair}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>')
    elif hs == 'gray':
        hd.append(f'<path d="M-43,-522 C-52,-592 -22,-597 0,-595 C22,-597 52,-592 43,-522 C38,-546 30,-556 16,-560 C2,-552 -20,-562 -30,-552 C-37,-544 -40,-534 -43,-522 Z" fill="{hair}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                  f'<path d="M-22,-578 C-8,-568 10,-570 26,-576" stroke="#8E8A99" stroke-width="3.5" fill="none" stroke-linecap="round"/>')
    elif hs == 'bun':
        hd.append(f'<circle cx="0" cy="-588" r="22" fill="{hair}" stroke="{INK}" stroke-width="4"/>'
                  f'<path d="M-42,-524 C-48,-584 48,-584 42,-524 C36,-548 24,-562 4,-562 C-14,-562 -34,-552 -42,-524 Z" fill="{hair}" stroke="{INK}" stroke-width="4"/>')
    blink = ((t + x * 0.003) % 3.3) < 0.12
    if blink:
        hd.append(f'<path d="M-22,-530 h13 M9,-530 h13" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    else:
        hd.append(f'<ellipse cx="-15" cy="-530" rx="5" ry="6.5" fill="{INK}"/><ellipse cx="15" cy="-530" rx="5" ry="6.5" fill="{INK}"/>'
                  '<circle cx="-13.5" cy="-532" r="1.8" fill="#FFFFFF"/><circle cx="16.5" cy="-532" r="1.8" fill="#FFFFFF"/>')
    bc = shade(hair, 0.8) if hs != 'gray' else '#8E8A99'
    if mood == 'worried':
        hd.append(f'<path d="M-25,-542 L-8,-549 M25,-542 L8,-549" stroke="{bc}" stroke-width="4.5" stroke-linecap="round"/>')
    elif mood == 'annoyed':
        hd.append(f'<path d="M-24,-550 L-8,-545 M24,-550 L8,-545" stroke="{bc}" stroke-width="4.5" stroke-linecap="round"/>')
    else:
        hd.append(f'<path d="M-24,-545 Q-16,-552 -7,-547 M24,-545 Q16,-552 7,-547" stroke="{bc}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
    hd.append(f'<path d="M-1,-524 Q6,-512 -2,-510" stroke="{shade(skin,0.72)}" stroke-width="3.5" fill="none" stroke-linecap="round"/>')
    if look.get('mustache'):
        hd.append(f'<path d="M-20,-500 Q-10,-510 0,-504 Q10,-510 20,-500 Q10,-498 0,-500 Q-10,-498 -20,-500 Z" fill="#8E8A99" stroke="{INK}" stroke-width="2"/>')
    if mood in ('happy', 'cheer'):
        hd.append(f'<path d="M-16,-496 Q0,-476 16,-496 Z" fill="#7A2E24" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/><path d="M-10,-495 h20" stroke="#FFFFFF" stroke-width="3"/>')
    elif mood == 'worried':
        hd.append(f'<path d="M-10,-488 Q0,-497 10,-488" stroke="#7A2E24" stroke-width="4" fill="none" stroke-linecap="round"/>')
    elif mood == 'annoyed':
        hd.append(f'<path d="M-11,-493 Q0,-495 11,-491" stroke="#7A2E24" stroke-width="4" fill="none" stroke-linecap="round"/>')
    elif mood == 'talk':
        o = 5 + 5 * abs(math.sin(t * 9))
        hd.append(f'<ellipse cx="0" cy="-492" rx="11" ry="{o:.1f}" fill="#7A2E24" stroke="{INK}" stroke-width="3"/>')
    else:
        hd.append(f'<path d="M-12,-497 Q0,-487 12,-497" stroke="#7A2E24" stroke-width="4" fill="none" stroke-linecap="round"/>')
    hd.append(f'<ellipse cx="-25" cy="-508" rx="7" ry="4.5" fill="#E07A5F" opacity="0.35"/><ellipse cx="25" cy="-508" rx="7" ry="4.5" fill="#E07A5F" opacity="0.35"/>')
    if look.get('earrings'):
        hd.append(f'<circle cx="-41" cy="-509" r="4.5" fill="{GOLD}" stroke="{INK}" stroke-width="2"/><circle cx="41" cy="-509" r="4.5" fill="{GOLD}" stroke="{INK}" stroke-width="2"/>')
    head = ''.join(hd)
    if pose == 'phone_ear':
        ph = (f'<g transform="translate({hR[0]:.1f},{hR[1]:.1f}) rotate(-14)"><rect x="-13" y="-54" width="26" height="58" rx="7" fill="{INK}"/><rect x="-8" y="-48" width="16" height="12" rx="3" fill="#5A5A74"/></g>')
        body = ''.join(g) + larm + head + rarm + ph + f'<circle cx="{hR[0]:.1f}" cy="{hR[1]:.1f}" r="15" fill="{skin}" stroke="{INK}" stroke-width="4"/>'
    else:
        body = ''.join(g) + larm + rarm + head + extra
    sway = sway_amt * 1.2 * math.sin(t * 1.4 + x * 0.01)
    fl = ' scale(-1,1)' if flip else ''
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({sway:.2f}) scale({s:.3f}){fl}">'
            f'<ellipse cx="0" cy="2" rx="76" ry="12" fill="#000000" opacity="0.25"/>{body}</g>')

HOST = dict(skin='#D9A07A', hair='#2B1A12', hairstyle='slick', outfit='blazer', jacket='#8A1E4A', trousers='#1E1B2E', shoes='#14121C')
CUSTOMER = dict(skin='#8D5A3B', hair='#1E1410', hairstyle='long', outfit='jacket', jacket='#4E7AC7', tee='#FF8A65', trousers='#2F3550', shoes='#FFFFFF', sole=GREENL, earrings=True)
OWNER1 = dict(skin='#F1C7A3', hair='#C9C5D3', hairstyle='gray', outfit='smock', smock='#3A3F52', trousers='#2E3445', shoes='#14121C', mustache=True)
OWNER2 = dict(skin='#C68863', hair='#2B1A12', hairstyle='bun', outfit='smock', smock='#1E8A7A', trousers='#2E3445', shoes='#14121C', earrings=True)

# ---------------- set pieces ----------------
def bulb(x, y, on, r=9, col=GOLD):
    if on:
        return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r*1.9:.1f}" fill="{col}" opacity="0.28"/>'
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#FFF4C2" stroke="{col}" stroke-width="3"/>')
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{shade(col,0.55)}"/>'

def bulb_ring(x0, y0, x1, y1, step, t, speed=8, r=9, col=GOLD):
    pts = []
    w, h = x1 - x0, y1 - y0
    nx, ny = max(2, int(w / step)), max(2, int(h / step))
    for i in range(nx): pts.append((x0 + i * w / nx, y0))
    for i in range(ny): pts.append((x1, y0 + i * h / ny))
    for i in range(nx): pts.append((x1 - i * w / nx, y1))
    for i in range(ny): pts.append((x0, y1 - i * h / ny))
    ph = int(t * speed)
    return ''.join(bulb(px, py, (k + ph) % 3 == 0, r, col) for k, (px, py) in enumerate(pts))

def header(t, label, sc_i):
    g = [f'<rect x="0" y="0" width="{W}" height="306" fill="#170F3A"/>']
    rnd = random.Random(7)
    for k in range(26):
        sx, sy = rnd.uniform(20, 1060), rnd.uniform(14, 290)
        tw_ = 0.3 + 0.7 * abs(math.sin(t * 2.2 + k * 1.3))
        g.append(f'<circle cx="{sx:.0f}" cy="{sy:.0f}" r="{rnd.uniform(2,4):.1f}" fill="#FFFFFF" opacity="{tw_*0.7:.2f}"/>')
    g.append(f'<rect x="90" y="52" width="900" height="206" rx="46" fill="{GOLD}" stroke="{INK}" stroke-width="6"/>')
    g.append(bulb_ring(116, 78, 964, 232, 46, t, 8, 9, '#FFFFFF'))
    g.append(f'<rect x="146" y="104" width="788" height="102" rx="22" fill="{MAG}" stroke="{INK}" stroke-width="5"/>')
    size = fit(label, 'GBungee', 74, 700)
    g.append(T(540, 155 + size * 0.36, esc(label), 'GBungee', size, WHITE))
    return ''.join(g)

def backdrop(i, t):
    a, b = BACKS[i]
    cx, cy = 540, 800; rot = (t * 7) % 30
    wedges = []
    for k in range(12):
        a0 = math.radians(rot + k * 30); a1 = math.radians(rot + k * 30 + 15)
        R = 1500
        wedges.append(f'M{cx},{cy} L{cx+R*math.cos(a0):.0f},{cy+R*math.sin(a0):.0f} L{cx+R*math.cos(a1):.0f},{cy+R*math.sin(a1):.0f} Z')
    return (f'<rect x="0" y="306" width="{W}" height="1300" fill="{b}"/>'
            f'<path d="{" ".join(wedges)}" fill="{a}"/>'
            f'<defs><radialGradient id="vig{i}" cx="0.5" cy="0.45" r="0.7"><stop offset="0.55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.32"/></radialGradient></defs>'
            f'<rect x="0" y="306" width="{W}" height="1300" fill="url(#vig{i})"/>')

def stage_frame(t, flo=1.0):
    g = [f'<g opacity="{flo:.3f}">']
    # floor
    g.append(f'<rect x="0" y="1262" width="{W}" height="330" fill="#2A1C5E"/>'
             f'<rect x="0" y="1262" width="{W}" height="10" fill="#4A35A0"/>')
    for k in range(-6, 7):
        g.append(f'<line x1="{540+k*70}" y1="1272" x2="{540+k*190}" y2="1592" stroke="#3B2A80" stroke-width="3"/>')
    g.append(f'<ellipse cx="540" cy="1300" rx="420" ry="40" fill="#FFFFFF" opacity="0.07"/>')
    g.append('</g>')
    # curtains (velvet with gold trim) at the sides
    for side in (0, 1):
        x0 = 0 if side == 0 else W - 64
        g.append(f'<rect x="{x0}" y="306" width="64" height="956" fill="#3B1F86"/>')
        for f in range(3):
            fx = x0 + 10 + f * 20
            g.append(f'<rect x="{fx}" y="306" width="8" height="956" fill="#2B1566"/>')
        tx = 64 if side == 0 else W - 64
        g.append(f'<line x1="{tx}" y1="306" x2="{tx}" y2="1262" stroke="{GOLD}" stroke-width="6"/>')
        if flo < 1:  # curtains run down to the stage lip when there is no floor
            g.append(f'<g opacity="{1-flo:.3f}"><rect x="{x0}" y="1258" width="64" height="334" fill="#3B1F86"/>'
                     + ''.join(f'<rect x="{x0 + 10 + f * 20}" y="1258" width="8" height="334" fill="#2B1566"/>' for f in range(3))
                     + f'<line x1="{tx}" y1="1258" x2="{tx}" y2="1592" stroke="{GOLD}" stroke-width="6"/></g>')
    g.append(f'<rect x="0" y="306" width="{W}" height="34" fill="#3B1F86"/>'
             + ''.join(f'<path d="M{k*90},340 q45,40 90,0" fill="#3B1F86" stroke="{GOLD}" stroke-width="5"/>' for k in range(12))
             + f'<line x1="0" y1="306" x2="{W}" y2="306" stroke="{GOLD}" stroke-width="6"/>')
    return ''.join(g)

def spotlights(t):
    g = []
    for side, ph in ((0, 0.0), (1, 1.7)):
        fx = 120 if side == 0 else 960
        ang = (18 if side == 0 else -18) + 14 * math.sin(t * 0.9 + ph)
        a = math.radians(90 - ang)
        L = 1150; spread = math.radians(9)
        p1 = (fx + L * math.cos(a - spread), 380 + L * math.sin(a - spread))
        p2 = (fx + L * math.cos(a + spread), 380 + L * math.sin(a + spread))
        g.append(f'<path d="M{fx},380 L{p1[0]:.0f},{p1[1]:.0f} L{p2[0]:.0f},{p2[1]:.0f} Z" fill="#FFF6D0" opacity="0.13"/>')
        g.append(f'<g transform="translate({fx},376) rotate({-ang:.1f})"><rect x="-26" y="-22" width="52" height="46" rx="10" fill="#2B2B36" stroke="{INK}" stroke-width="4"/>'
                 f'<ellipse cx="0" cy="24" rx="22" ry="8" fill="#FFF6D0"/></g>')
    return ''.join(g)

def lip_and_audience(t, cheer=False):
    g = [f'<rect x="0" y="1592" width="{W}" height="{H-1592}" fill="#100A28"/>',
         f'<rect x="0" y="1592" width="{W}" height="58" fill="#1E1650"/><rect x="0" y="1592" width="{W}" height="6" fill="{GOLD}"/>']
    cols = [GOLD, MAG, CYAN]
    ph = int(t * 10)
    for k in range(27):
        x = 20 + k * 40
        on = (k + ph) % 4 == 0 or (k - ph) % 9 == 0
        g.append(bulb(x, 1624, on, 8, cols[(k // 3 + int(t * 1.5)) % 3]))
    # audience: two rows of silhouettes facing the stage
    rnd = random.Random(11)
    for row, (yb, col, n, rs) in enumerate(((1748, '#2C2163', 9, 1.0), (1846, '#1B1442', 8, 1.18))):
        for k in range(n):
            x = (k + (0.5 if row else 0.1)) * W / n + rnd.uniform(-18, 18)
            p = rnd.uniform(0, 6.28)
            bob = 7 * math.sin(t * 5.5 + p) if not cheer else 12 * abs(math.sin(t * 7 + p))
            hr = 36 * rs
            g.append(f'<g transform="translate({x:.0f},{yb + bob:.1f})">'
                     f'<path d="M{-74*rs:.0f},{150*rs:.0f} Q{-74*rs:.0f},{40*rs:.0f} 0,{36*rs:.0f} Q{74*rs:.0f},{40*rs:.0f} {74*rs:.0f},{150*rs:.0f} Z" fill="{col}"/>'
                     f'<circle cx="0" cy="0" r="{hr:.0f}" fill="{col}"/>'
                     f'<path d="M{-hr*0.8:.0f},{-hr*0.55:.0f} A{hr:.0f},{hr:.0f} 0 0 1 {hr*0.8:.0f},{-hr*0.55:.0f}" stroke="#7A63D6" stroke-width="4" fill="none" opacity="0.7"/></g>')
            up = cheer or (k + row) % 3 == 0
            if up:
                side = 1 if (k % 2) else -1
                lift = 30 * abs(math.sin(t * 6 + p)) if cheer else 14 * abs(math.sin(t * 3 + p))
                hx = x + side * 58 * rs; hy = yb - 40 * rs - lift
                g.append(f'<path d="M{x+side*40*rs:.0f},{yb+50*rs:.0f} L{hx:.0f},{hy:.0f}" stroke="{col}" stroke-width="{22*rs:.0f}" stroke-linecap="round"/>'
                         f'<circle cx="{hx:.0f}" cy="{hy:.0f}" r="{15*rs:.0f}" fill="{col}"/>')
    return ''.join(g)

def podium(x, y, s, num, label, kind, col, t, buzz=None, dim=False, owner=None, owner_pose='lean', owner_mood='smile', screen=None):
    g = []
    if owner:
        g.append(figure(x, y - 18 * s, s, owner, owner_pose, t, owner_mood, sway_amt=0.4))
    g.append(f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">')
    g.append(f'<ellipse cx="0" cy="4" rx="175" ry="16" fill="#000" opacity="0.3"/>')
    g.append(f'<path d="M-172,-292 L172,-292 L152,0 L-152,0 Z" fill="{col}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>')
    g.append(f'<path d="M-140,-292 L-124,0 M140,-292 L124,0" stroke="{shade(col,0.75)}" stroke-width="6"/>')
    # screen with the shop number
    scr = '#0E0B2C'
    g.append(f'<rect x="-122" y="-272" width="244" height="114" rx="16" fill="{scr}" stroke="{INK}" stroke-width="5"/>')
    if not dim:
        g.append(f'<rect x="-114" y="-264" width="228" height="98" rx="12" fill="{col}" opacity="0.22"/>')
    scr_txt = screen or f'SHOP {num}'
    nsz = fit(scr_txt, 'GBungee', 56, 214)
    g.append(T(0, -194, scr_txt, 'GBungee', nsz, '#6C6890' if dim else WHITE))
    # label strip
    lsz = max(42, math.ceil(30.5 / s))
    lw = tw(label, 'GMontXB', lsz) + 62
    assert lw <= 306, (label, lw)
    g.append(f'<rect x="-155" y="-142" width="310" height="68" rx="34" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>')
    g.append(f'<circle cx="{-lw/2+20:.1f}" cy="-108" r="22" fill="{shade(col,0.85)}"/>' + icon(kind, -lw / 2 + 20, -108, 0.66, WHITE))
    g.append(T(f'{-lw/2+52:.1f}', -93, esc(label), 'GMontXB', lsz, INK, 'start'))
    # chaser stripe
    ph = int(t * 9)
    for k in range(7):
        bx = -120 + k * 40
        g.append(bulb(bx, -38, (not dim) and (k + ph) % 3 == 0, 8, GOLD))
    # desk slab + buzzer
    g.append(f'<rect x="-180" y="-312" width="360" height="26" rx="13" fill="{GOLD}" stroke="{INK}" stroke-width="6"/>')
    if buzz == 'red':
        on = int(t * 8) % 2 == 0
        bc = RED if on else '#8A1E20'
    elif buzz == 'green':
        on = int(t * 8) % 2 == 0
        bc = GREENL if on else GREEN
    else:
        on = False; bc = '#8A1E20' if dim else RED
    if on:
        g.append(f'<circle cx="140" cy="-316" r="52" fill="{bc}" opacity="0.35"/>')
    g.append(f'<rect x="114" y="-326" width="52" height="16" rx="5" fill="#2B2B36" stroke="{INK}" stroke-width="4"/>'
             f'<path d="M118,-326 A22,20 0 0 1 162,-326 Z" fill="{bc}" stroke="{INK}" stroke-width="4"/>')
    g.append('</g>')
    return ''.join(g)

def caption(lines, lt, size=48):
    lh = 64
    for ln in lines:
        wl = sum(tw(s, 'GMontXB', size) for s, _ in ln)
        assert wl <= 850, (ln, wl)
    bh = 66 + lh * len(lines)
    o = ease((lt - 0.15) / 0.45)
    bx, bw = 80, 920
    y0 = 1335 + (200 - bh) / 2 + 30 * (1 - o)
    txt = []
    for i, ln in enumerate(lines):
        spans = ''.join(f'<tspan fill="{GOLD if hl else WHITE}">{esc(s)}</tspan>' for s, hl in ln)
        txt.append(f'<text x="540" y="{y0 + 74 + i*lh:.1f}" font-family="GMontXB" font-size="{size}" text-anchor="middle" xml:space="preserve">{spans}</text>')
    return (f'<g opacity="{o:.2f}"><rect x="{bx+8}" y="{y0+10:.1f}" width="{bw}" height="{bh}" rx="30" fill="#000" opacity="0.3"/>'
            f'<rect x="{bx}" y="{y0:.1f}" width="{bw}" height="{bh}" rx="30" fill="{NAVY}" stroke="{GOLD}" stroke-width="7"/>'
            f'<rect x="{bx+14}" y="{y0+14:.1f}" width="{bw-28}" height="{bh-28}" rx="20" fill="none" stroke="#3B3490" stroke-width="3"/>'
            + ''.join(txt) + '</g>')

def pill(x, y, text, size=30, fill=WHITE, col=INK, o=1.0):
    w = tw(text, 'GMontBold', size) + 40
    return (f'<g opacity="{o:.2f}"><rect x="{x-w/2:.1f}" y="{y-size*0.95:.1f}" width="{w:.1f}" height="{size*1.5:.1f}" rx="{size*0.75:.1f}" fill="{fill}" stroke="{INK}" stroke-width="4"/>'
            + T(x, f'{y:.1f}', esc(text), 'GMontBold', size, col) + '</g>')

def sparkle(x, y, r, t, ph=0, c=GOLD):
    k = 0.6 + 0.4 * math.sin(t * 5 + ph); rr = r * k
    return (f'<path d="M{x},{y-rr:.1f} Q{x},{y} {x+rr:.1f},{y} Q{x},{y} {x},{y+rr:.1f} Q{x},{y} {x-rr:.1f},{y} Q{x},{y} {x},{y-rr:.1f} Z" fill="{c}" stroke="{INK}" stroke-width="3"/>')

def big_x(x, y, sc, o=1.0):
    return (f'<g opacity="{o:.2f}" transform="translate({x:.1f},{y:.1f}) scale({sc:.3f})">'
            f'<rect x="-86" y="-86" width="172" height="172" rx="26" fill="{NAVY}" stroke="{GOLD}" stroke-width="7"/>'
            f'<path d="M-46,-46 L46,46 M46,-46 L-46,46" stroke="{INK}" stroke-width="40" stroke-linecap="round"/>'
            f'<path d="M-46,-46 L46,46 M46,-46 L-46,46" stroke="{RED}" stroke-width="28" stroke-linecap="round"/></g>')

# ---------------- scenes ----------------
def scene1(lt, t):
    g = []
    k1, k2 = pop(lt, 0.05, 0.45), pop(lt, 0.25, 0.5)
    s1, s2 = 84, 104
    assert tw('WHO GETS', 'GBungee', s1) < 900 and tw('THE BOOKING?', 'GBungee', s2) < 930
    for txt, y, sz, col, k in (('WHO GETS', 500, s1, WHITE, k1), ('THE BOOKING?', 630, s2, GOLD, k2)):
        sc = back(k)
        g.append(f'<g opacity="{k:.2f}" transform="translate(540,{y}) scale({sc:.3f})">'
                 + T(6, 8, txt, 'GBungee', sz, INK) + T(0, 0, txt, 'GBungee', sz, col, extra=f'stroke="{INK}" stroke-width="6" paint-order="stroke"') + '</g>')
    g.append(podium(545, 1262, 0.7, 1, 'Call 9 to 5', 'phone', MAG, t, owner=OWNER1))
    g.append(podium(840, 1262, 0.7, 2, 'Book 24/7', 'cal', BLUE, t, owner=OWNER2))
    g.append(figure(220, 1290, 1.0, HOST, 'mic_point', t, 'talk'))
    g.append(sparkle(470, 760, 26, t)); g.append(sparkle(540, 420, 22, t, 2))
    g.append(caption([cap('9:40 PM. A customer wants to book.'), cap('*Who gets them?*')], lt, 44))
    return ''.join(g)

def bubble(x, y, w, h, tail_x, inner, o=1.0, sc=1.0, fill=WHITE):
    return (f'<g opacity="{o:.2f}" transform="translate({x:.1f},{y:.1f}) scale({sc:.3f})">'
            f'<path d="M{-w/2},{-h/2+24} Q{-w/2},{-h/2} {-w/2+24},{-h/2} L{w/2-24},{-h/2} Q{w/2},{-h/2} {w/2},{-h/2+24} L{w/2},{h/2-24} Q{w/2},{h/2} {w/2-24},{h/2} '
            f'L{tail_x+22},{h/2} L{tail_x},{h/2+40} L{tail_x-6},{h/2} L{-w/2+24},{h/2} Q{-w/2},{h/2} {-w/2},{h/2-24} Z" fill="{fill}" stroke="{INK}" stroke-width="5"/>'
            + inner + '</g>')

def scene2(lt, t):
    g = []
    g.append(pill(540, 420, 'example shops + customer', 30, GOLD, INK, pop(lt, 0.1)))
    k1, k2 = pop(lt, 0.2, 0.4), pop(lt, 0.45, 0.4)
    g.append(f'<g opacity="{k1:.2f}">' + podium(250, 1262, 0.8, 1, 'Call 9 to 5', 'phone', MAG, t, owner=OWNER1, owner_mood='happy') + '</g>')
    g.append(f'<g opacity="{k2:.2f}">' + podium(830, 1262, 0.8, 2, 'Book 24/7', 'cal', BLUE, t, owner=OWNER2, owner_mood='happy') + '</g>')
    g.append(figure(540, 1300, 0.98, CUSTOMER, 'idle', t, 'smile'))
    kb = pop(lt, 0.8, 0.4)
    bw_ = tw('Need a haircut!', 'GMontXB', 38) + 48 + 22 + 64
    x0_ = -bw_ / 2 + 32
    inner = icon('scissors', x0_ + 24, 0, 1.0, INK) + T(f'{x0_+70:.1f}', 14, 'Need a haircut!', 'GMontXB', 38, INK, 'start')
    g.append(bubble(540, 600, bw_, 100, -40, inner, kb, 0.9 + 0.1 * kb))
    g.append(caption([cap('Two barbershops. *Same street.*'), cap('Same great cuts.')], lt))
    return ''.join(g)

def scene3(lt, t):
    g = []
    kc = pop(lt, 0.05, 0.4)
    cw_ = tw('9:40 PM', 'GBungee', 52)
    pw_ = cw_ + 56 + 20 + 72
    g.append(f'<g opacity="{kc:.2f}" transform="translate(290,470)">'
             f'<rect x="{-pw_/2:.1f}" y="-62" width="{pw_:.1f}" height="124" rx="24" fill="{NAVY}" stroke="{GOLD}" stroke-width="6"/>'
             + icon('moon', -pw_ / 2 + 36 + 28, 0, 1.15, GOLD) + T(f'{-pw_/2+36+56+20:.1f}', 20, '9:40 PM', 'GBungee', 52, WHITE, 'start') + '</g>')
    g.append(figure(250, 1290, 1.0, CUSTOMER, 'phone_ear', t, 'worried'))
    kv = pop(lt, 0.5, 0.4)
    inner = (f'<rect x="-200" y="-104" width="400" height="58" rx="14" fill="{MAG}"/>' + icon('vm', -158, -75, 0.8, WHITE)
             + T(-124, -62, 'Shop 1 voicemail', 'GMontXB', 32, WHITE, 'start')
             + T(0, 4, 'We\'re closed.', 'GMontXB', 38, INK) + T(0, 54, 'Call back 9 to 5.', 'GMontXB', 38, INK)
             + T(0, 98, 'example', 'GMontSemi', 30, '#6C6890'))
    g.append(bubble(740, 560, 440, 250, -170, inner, kv, 0.9 + 0.1 * kv))
    g.append(podium(810, 1262, 0.84, 1, 'Call 9 to 5', 'phone', MAG, t, buzz='red' if lt > 1.0 else None, dim=True))
    kx = pop(lt, 1.0, 0.3)
    g.append(big_x(810, 860, back(kx) * 0.9, kx))
    g.append(caption([cap('Round one. Shop 1? Voicemail.'), cap('*Call back 9 to 5.*')], lt))
    return ''.join(g)

def missed_pill(x, y, o=1.0):
    w = tw('Missed call', 'GMontXB', 32) + 92
    return (f'<g opacity="{o:.2f}" transform="translate({x:.1f},{y:.1f})"><rect x="{-w/2:.1f}" y="-34" width="{w:.1f}" height="68" rx="34" fill="{WHITE}" stroke="{INK}" stroke-width="5"/>'
            f'<circle cx="{-w/2+36:.1f}" cy="0" r="24" fill="{RED}"/>' + icon('missed', -w / 2 + 36, 2, 0.62, WHITE)
            + T(f'{-w/2+68:.1f}', 11, 'Missed call', 'GMontXB', 32, INK, 'start') + '</g>')

def scene4(lt, t):
    g = []
    for k in range(3):
        at = 0.4 + k * 0.8
        kk = pop(lt, at, 0.3)
        x = 330 + k * 210
        g.append(f'<rect x="{x-86}" y="{510-86}" width="172" height="172" rx="26" fill="{NAVY}" stroke="#6C6890" stroke-width="5" opacity="0.8"/>')
        if kk > 0: g.append(big_x(x, 510, back(kk), kk))
    g.append(figure(210, 1290, 0.98, CUSTOMER, 'phone_ear', t, 'annoyed'))
    g.append(podium(830, 1262, 0.8, 1, 'Call 9 to 5', 'phone', MAG, t, owner=OWNER1, owner_pose='phone_ear', owner_mood='worried'))
    # missed calls bouncing between them
    for k in range(2):
        ph = ((lt * 0.75) + k * 0.5) % 1.0
        dirn = 1 if (int(lt * 0.75 + k * 0.5) % 2 == 0) else -1
        xx = lerp(400, 600, ph if dirn > 0 else 1 - ph)
        yy = 740 + k * 150 - 90 * math.sin(ph * math.pi)
        o = clamp(math.sin(ph * math.pi) * 2.2)
        g.append(missed_pill(xx, yy, o * pop(lt, 0.3)))
    g.append(caption([cap('Next day, another missed call.'), cap('And another. *Three strikes!*')], lt))
    return ''.join(g)

def phone_ui(cx, cy, lt, t):
    pw, ph = 440, 800
    x0, y0 = cx - pw / 2, cy - ph / 2
    g = [f'<rect x="{x0+10}" y="{y0+14}" width="{pw}" height="{ph}" rx="56" fill="#000" opacity="0.3"/>',
         f'<rect x="{x0}" y="{y0}" width="{pw}" height="{ph}" rx="56" fill="{INK}" stroke="{GOLD}" stroke-width="6"/>',
         f'<rect x="{x0+18}" y="{y0+18}" width="{pw-36}" height="{ph-36}" rx="42" fill="#F6F4FF"/>',
         f'<rect x="{cx-50}" y="{y0+30}" width="100" height="22" rx="11" fill="{INK}"/>']
    ix = x0 + 44; iw = pw - 88
    g.append(T(f'{ix:.0f}', f'{y0+100:.0f}', '9:41 PM', 'GMontBold', 30, INK, 'start'))
    g.append(f'<rect x="{ix}" y="{y0+124}" width="{iw}" height="78" rx="18" fill="{BLUE}"/>'
             + T(f'{ix+24:.0f}', f'{y0+176:.0f}', 'Shop 2', 'GMontXB', 40, WHITE, 'start')
             + pill(ix + iw - 76, y0 + 174, 'example', 30, WHITE, BLUE))
    g.append(T(f'{ix:.0f}', f'{y0+262:.0f}', 'Pick a day', 'GMontXB', 32, INK, 'start'))
    tap1, tap2, tap3 = lt > 0.75, lt > 1.35, lt > 1.95
    days = ['Wed', 'Thu', 'Fri']
    for k, d in enumerate(days):
        bx = ix + k * (iw / 3) + 4; bw = iw / 3 - 8
        sel = (k == 1 and tap1)
        g.append(f'<rect x="{bx:.1f}" y="{y0+284}" width="{bw:.1f}" height="70" rx="16" fill="{BLUE if sel else WHITE}" stroke="{BLUE}" stroke-width="4"/>'
                 + T(f'{bx+bw/2:.1f}', f'{y0+331}', d, 'GMontXB', 32, WHITE if sel else BLUE))
    g.append(T(f'{ix:.0f}', f'{y0+410:.0f}', 'Pick a time', 'GMontXB', 32, INK, 'start'))
    slots = ['10:00 AM', '11:30 AM', '2:15 PM', '4:30 PM']
    for k, sl in enumerate(slots):
        bx = ix + (k % 2) * (iw / 2) + 4; by = y0 + 432 + (k // 2) * 86; bw = iw / 2 - 8
        sel = (k == 0 and tap2)
        assert tw(sl, 'GMontXB', 30) < bw - 16
        g.append(f'<rect x="{bx:.1f}" y="{by}" width="{bw:.1f}" height="70" rx="16" fill="{BLUE if sel else WHITE}" stroke="{BLUE}" stroke-width="4"/>'
                 + T(f'{bx+bw/2:.1f}', f'{by+46}', sl, 'GMontXB', 30, WHITE if sel else BLUE))
    bk = 1 + (0.06 * math.sin(t * 6) if not tap3 else 0)
    g.append(f'<g transform="translate({cx},{y0+680}) scale({bk:.3f})"><rect x="{-iw/2}" y="-42" width="{iw}" height="84" rx="42" fill="{GREEN if not tap3 else GREENL}"/>'
             + T(0, 14, 'Book it', 'GMontXB', 40, WHITE) + '</g>')
    # booked overlay
    kd = pop(lt, 2.15, 0.35)
    if kd > 0:
        g.append(f'<g opacity="{kd:.2f}"><rect x="{x0+18}" y="{y0+18}" width="{pw-36}" height="{ph-36}" rx="42" fill="{GREEN}"/>'
                 f'<g transform="translate({cx},{cy-90}) scale({back(kd):.3f})"><circle r="84" fill="{WHITE}"/>' + icon('check', 0, 4, 3.0, GREEN) + '</g>'
                 + T(cx, cy + 60, 'Booked!', 'GBungee', 62, WHITE) + T(cx, cy + 120, 'Thu, 10:00 AM', 'GMontXB', 36, WHITE) + '</g>')
    # tapping finger + tap badges
    taps = [(0.75, ix + iw / 2, y0 + 320), (1.35, ix + iw / 4, y0 + 468), (1.95, cx, y0 + 680)]
    if False:
        cur = next((p for p in taps if lt < p[0] + 0.15), taps[-1])
        prv = taps[max(0, taps.index(cur) - 1)]
        mv = ease((lt - (cur[0] - 0.5)) / 0.4)
        fx, fy = lerp(prv[1], cur[1], mv), lerp(prv[2], cur[2], mv)
        press = 1 - 0.15 * clamp(1 - abs(lt - cur[0]) / 0.1)
        g.append(f'<g transform="translate({fx+20:.1f},{fy+30:.1f}) scale({press:.2f}) rotate(-20)">'
                 f'<rect x="-20" y="-6" width="40" height="110" rx="20" fill="#C68863" stroke="{INK}" stroke-width="5"/>'
                 f'<rect x="-14" y="-6" width="28" height="22" rx="10" fill="#F2D2BE"/></g>')
    for k, (at, tx, ty) in enumerate(taps):
        kt = pop(lt, at, 0.25)
        if kt > 0 and lt < at + 0.9:
            o = kt * clamp((at + 0.9 - lt) / 0.3)
            g.append(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="{30+40*kt:.1f}" fill="none" stroke="{GOLD}" stroke-width="6" opacity="{o:.2f}"/>')
    return ''.join(g)

def tap_counter(x, y, n, o=1.0):
    return (f'<g opacity="{o:.2f}" transform="translate({x},{y})"><rect x="-96" y="-60" width="192" height="120" rx="24" fill="{NAVY}" stroke="{GOLD}" stroke-width="6"/>'
            + T(0, -12, 'TAPS', 'GMontXB', 30, GOLD) + T(0, 44, str(n), 'GBungee', 56, WHITE) + '</g>')

def scene5(lt, t):
    g = []
    kp = pop(lt, 0.05, 0.4)
    g.append(f'<g opacity="{kp:.2f}" transform="translate(0,{40*(1-kp):.1f})">' + phone_ui(400, 800, lt, t) + '</g>')
    n = sum(1 for a in (0.75, 1.35, 1.95) if lt >= a)
    g.append(tap_counter(855, 500, n, pop(lt, 0.3)))
    g.append(podium(840, 1262, 0.7, 2, 'Book 24/7', 'cal', BLUE, t, buzz='green' if lt > 1.95 else None, owner=OWNER2, owner_mood='happy' if lt > 1.95 else 'smile'))
    kd = pop(lt, 1.95, 0.3)
    if kd > 0:
        g.append(f'<g opacity="{kd:.2f}" transform="translate(855,660) scale({back(kd):.3f})"><rect x="-92" y="-48" width="184" height="96" rx="48" fill="{GREENL}" stroke="{INK}" stroke-width="6"/>'
                 + T(0, 20, 'DING!', 'GBungee', 52, WHITE) + '</g>')
    g.append(caption([cap('Shop 2? *Three taps* and booked.'), cap('Day or night.')], lt))
    return ''.join(g)

def confetti(t, lt, n=70, seed=5):
    rnd = random.Random(seed); out = []
    cols = [GOLD, MAG, CYAN, WHITE, GREENL, BLUE]
    for k in range(n):
        x0 = rnd.uniform(110, 970); sp = rnd.uniform(160, 300); ph = rnd.uniform(0, 1)
        y = 330 + ((lt * sp + ph * 980) % 940)
        x = x0 + 26 * math.sin(t * 3 + k)
        r = (t * 260 + k * 37) % 360
        c = cols[k % len(cols)]
        out.append(f'<rect x="{x-9:.1f}" y="{y-5:.1f}" width="18" height="10" rx="2" fill="{c}" transform="rotate({r:.0f} {x:.1f} {y:.1f})"/>')
    return ''.join(out)

def scene6(lt, t):
    g = []
    kw = pop(lt, 0.05, 0.5)
    sw = 3 * math.sin(t * 2.5)
    sy = 480 - 260 * (1 - kw)
    g.append(f'<g transform="translate(775,{sy:.1f}) rotate({sw:.2f})">'
             f'<line x1="-110" y1="{330-sy:.1f}" x2="-110" y2="-40" stroke="{INK}" stroke-width="5"/><line x1="110" y1="{330-sy:.1f}" x2="110" y2="-40" stroke="{INK}" stroke-width="5"/>'
             f'<rect x="-180" y="-50" width="360" height="170" rx="32" fill="{MAG}" stroke="{INK}" stroke-width="6"/>'
             + bulb_ring(-156, -26, 156, 96, 39, t, 10, 8, GOLD)
             + T(0, 35 + fit('WINNER', 'GBungee', 64, 250) * 0.36, 'WINNER', 'GBungee', fit('WINNER', 'GBungee', 64, 250), WHITE) + '</g>')
    g.append(podium(760, 1262, 0.86, 2, 'Book 24/7', 'cal', BLUE, t, buzz='green', owner=OWNER2, owner_pose='cheer', owner_mood='happy'))
    g.append(figure(320, 1290, 0.95, CUSTOMER, 'hold_phone', t, 'happy', phone_glow=True))
    kt = pop(lt, 0.5, 0.4)
    inner = (f'<rect x="-200" y="-96" width="400" height="54" rx="14" fill="{GREEN}"/>' + T(0, -58, 'Text from Shop 2', 'GMontXB', 32, WHITE)
             + T(0, 0, 'You\'re booked!', 'GMontXB', 38, INK) + T(0, 50, 'Thu, 10:00 AM', 'GMontXB', 38, BLUE)
             + T(0, 94, 'auto text, example', 'GMontSemi', 30, '#6C6890'))
    g.append(bubble(330, 560, 440, 236, -10, inner, kt, 0.9 + 0.1 * kt))
    g.append(caption([cap('Booked, with a confirmation text.'), cap('*Shop 2* wins the customer!')], lt, 46))
    return ''.join(g)

LOGO = None
def scene7(lt, t):
    global LOGO
    if LOGO is None:
        LOGO = base64.b64encode(open(os.path.join(HERE, 'logo-white-sm.png'), 'rb').read()).decode()
    g = []
    k = ease(lt / 0.5)
    lw = 660; lh = lw * 287 / 900
    g.append(f'<g opacity="{k:.2f}"><image x="{540-lw/2:.1f}" y="{390 - 20*(1-k):.1f}" width="{lw}" height="{lh:.1f}" href="data:image/png;base64,{LOGO}"/></g>')
    hk = pop(lt, 0.25, 0.45)
    hs = 118
    assert tw('BE SHOP 2.', 'GBungee', hs) < 900
    g.append(f'<g opacity="{hk:.2f}" transform="translate(540,770) scale({back(hk):.3f})">' + T(6, 8, 'BE SHOP 2.', 'GBungee', hs, INK)
             + T(0, 0, 'BE SHOP 2.', 'GBungee', hs, GOLD, extra=f'stroke="{INK}" stroke-width="6" paint-order="stroke"') + '</g>')
    sk = pop(lt, 0.4, 0.4)
    for i, ln in enumerate(('Online booking that works', 'while you sleep.')):
        assert tw(ln, 'GMontBold', 44) < 900
        g.append(f'<g opacity="{sk:.2f}">' + T(540, 860 + i * 58, ln, 'GMontBold', 44, WHITE) + '</g>')
    bk = pop(lt, 0.55, 0.4)
    pul = 1 + 0.03 * math.sin(t * 5)
    g.append(f'<g opacity="{bk:.2f}" transform="translate(410,1030) scale({pul*(0.9+0.1*bk):.3f})">'
             f'<rect x="-270" y="-60" width="540" height="120" rx="60" fill="#000" opacity="0.3" transform="translate(6,10)"/>'
             f'<rect x="-270" y="-60" width="540" height="120" rx="60" fill="{GOLD}" stroke="{INK}" stroke-width="6"/>'
             + T(0, 18, 'Send me a DM', 'GMontXB', 52, INK) + '</g>')
    g.append(f'<g opacity="{bk:.2f}">' + T(410, 1150, 'thirdhandai.com', 'GMontBold', 40, WHITE) + '</g>')
    g.append(podium(265, 1560, 0.78, 0, 'Book 24/7', 'cal', BLUE, t, buzz='green', screen='YOUR SHOP'))
    g.append(figure(840, 1560, 0.9, HOST, 'mic_present', t, 'talk', flip=True))
    g.append(sparkle(150, 640, 24, t)); g.append(sparkle(940, 400, 28, t, 1.5)); g.append(sparkle(560, 1300, 24, t, 4))
    return ''.join(g)

SCENE_FN = [scene1, scene2, scene3, scene4, scene5, scene6, scene7]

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
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    a = 1.0 if i == 0 else min(1.0, (t - s) / FADE)
    prev = i - 1 if (i > 0 and a < 1) else None
    if prev is not None: parts.append(backdrop(prev, t))
    parts.append(f'<g opacity="{a:.3f}">{backdrop(i, t)}</g>')
    parts.append(spotlights(t))
    if i == 5 or prev == 5:
        ca = a if i == 5 else 1 - a
        parts.append(f'<g opacity="{ca:.3f}">{confetti(t, t - SCENES[5][0])}</g>')
    flo = (1 - a) if i == 6 else 1.0
    parts.append(stage_frame(t, flo))
    if prev is not None: parts.append(f'<g opacity="{1-a:.3f}">{SCENE_FN[prev](t - SCENES[prev][0], t)}</g>')
    parts.append(f'<g opacity="{a:.3f}">{SCENE_FN[i](t - s, t)}</g>')
    lab = SIGNS[i] if a > 0.5 or prev is None else SIGNS[prev]
    parts.append(header(t, lab, i))
    parts.append(lip_and_audience(t, cheer=i in (0, 5, 6)))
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
