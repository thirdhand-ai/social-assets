"""Kid scientist for the science fair reel: about 4.8 heads tall (kid proportions, not a shrunken adult).
Local units: feet at y=0, head top near y=-600. Lab coat over a yellow tee, jeans, red sneakers, safety goggles, ponytail."""
import math

INK = '#1E2433'
SKIN = '#A86B4A'; SKIN2 = '#94593B'
HAIR = '#2A1A12'
COAT = '#FFFFFF'; COAT2 = '#DCE3EE'
TEE = '#FFC93C'
JEANS = '#3B5B92'; JEANS2 = '#2F4A78'
SHOE = '#E5484D'
LENS = '#BFE6FF'; GOG = '#2A73D9'

def _limb(pts, color, w):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'

SH_L, SH_R = (-44, -426), (44, -426)
# (elbow, hand) per arm. Upper arm ~96, forearm ~90 in every pose.
POSES = {
    'idle':    {'L': ((-56, -332), (-60, -242)), 'R': ((56, -332), (60, -242))},
    'eureka':  {'L': ((-56, -332), (-60, -242)), 'R': ((112, -496), (128, -584))},
    'present': {'L': ((-56, -332), (-60, -242)), 'R': ((90, -342), (164, -392))},
    'phone':   {'L': ((-66, -330), (-26, -398)), 'R': ((66, -330), (30, -402))},
    'think':   {'L': ((-66, -340), (2, -322)), 'R': ((66, -338), (26, -428))},
    'cheer':   {'L': ((-92, -500), (-104, -590)), 'R': ((92, -500), (104, -590))},
    'wave':    {'L': ((-56, -332), (-60, -242)), 'R': ((106, -494), (112, -584))},
}

def kid(x, y, s, pose, t, mood='happy'):
    p = POSES[pose]
    (eL, hL), (eR, hR) = p['L'], p['R']
    if pose == 'eureka':
        k = 5 * math.sin(t * 4)
        hR = (hR[0], hR[1] + k)
    g = []; lg = []
    # ponytail behind the head
    sw = 6 * math.sin(t * 3.1)
    g.append(f'<path d="M34,-566 C86,-578 {104+sw:.1f},-536 {96+sw:.1f},-480 C{88+sw:.1f},-500 70,-528 30,-540 Z" fill="{HAIR}"/>')
    g.append(f'<rect x="28" y="-572" width="16" height="26" rx="6" fill="{GOG}" transform="rotate(20,36,-559)"/>')
    # legs
    for sgn in (-1, 1):
        lg.append(_limb([(sgn * 20, -250), (sgn * 23, -140), (sgn * 25, -34)], JEANS, 36))
        lg.append(f'<rect x="{sgn*25-19:.0f}" y="-56" width="38" height="12" rx="4" fill="{JEANS2}"/>')
    for sgn in (-1, 1):
        ax = sgn * 25
        if sgn < 0:
            d = f'M{ax+18},0 L{ax-30},0 Q{ax-34},-20 {ax-10},-28 L{ax+18},-30 Z'
        else:
            d = f'M{ax-18},0 L{ax+30},0 Q{ax+34},-20 {ax+10},-28 L{ax-18},-30 Z'
        lg.append(f'<path d="{d}" fill="{SHOE}"/>')
        lg.append(f'<rect x="{ax-33 if sgn<0 else ax-19}" y="-8" width="52" height="8" rx="3" fill="#FFFFFF"/>')
    # neck
    g.append(f'<rect x="-11" y="-462" width="22" height="34" fill="{SKIN}"/>')
    # tee under the coat
    g.append(f'<path d="M-46,-432 Q-56,-428 -54,-404 L-50,-262 Q0,-254 50,-262 L54,-404 Q56,-428 46,-432 Q24,-440 0,-440 Q-24,-440 -46,-432 Z" fill="{TEE}"/>')
    g.append(f'<path d="M-14,-440 Q0,-428 14,-440" stroke="#D9A21E" stroke-width="5" fill="none"/>')
    # lab coat (open front)
    g.append(f'<path d="M-48,-434 Q-58,-430 -56,-404 L-62,-226 Q-40,-220 -18,-224 L-14,-380 L-20,-438 Q-36,-438 -48,-434 Z" fill="{COAT}" stroke="{COAT2}" stroke-width="3"/>')
    g.append(f'<path d="M48,-434 Q58,-430 56,-404 L62,-226 Q40,-220 18,-224 L14,-380 L20,-438 Q36,-438 48,-434 Z" fill="{COAT}" stroke="{COAT2}" stroke-width="3"/>')
    g.append(f'<path d="M-20,-438 L-30,-410 L-16,-404 L-14,-380 Z" fill="{COAT2}"/><path d="M20,-438 L30,-410 L16,-404 L14,-380 Z" fill="{COAT2}"/>')
    g.append(f'<rect x="24" y="-372" width="26" height="24" rx="4" fill="{COAT2}"/>')
    g.append(f'<rect x="30" y="-392" width="5" height="24" rx="2" fill="{GOG}"/><rect x="39" y="-388" width="5" height="20" rx="2" fill="{SHOE}"/>')
    g.append(f'<circle cx="-24" cy="-330" r="4" fill="{COAT2}"/><circle cx="-24" cy="-290" r="4" fill="{COAT2}"/>')

    def arm(sh, el, hd):
        out = [_limb([sh, el, hd], COAT2, 32), _limb([sh, el, hd], COAT, 26)]
        dx, dy = hd[0] - el[0], hd[1] - el[1]; L = math.hypot(dx, dy) or 1
        out.append(_limb([(hd[0] - dx / L * 18, hd[1] - dy / L * 18), (hd[0] - dx / L * 10, hd[1] - dy / L * 10)], COAT2, 30))
        out.append(f'<circle cx="{hd[0]:.1f}" cy="{hd[1]:.1f}" r="13" fill="{SKIN}"/>')
        return ''.join(out)

    la = arm(SH_L, eL, hL); ra = arm(SH_R, eR, hR)
    ex = ''
    if pose == 'eureka':
        hx, hy = hR
        ex = (f'<rect x="{hx-5:.1f}" y="{hy-34:.1f}" width="10" height="26" rx="5" fill="{SKIN}"/>'
              f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="13" fill="{SKIN}"/>')
    elif pose == 'wave':
        hx, hy = hR
        rot = 16 * math.sin(t * 6)
        fingers = ''.join(f'<rect x="-4" y="-30" width="8" height="20" rx="4" fill="{SKIN}" transform="rotate({a})"/>' for a in (-26, -9, 8, 25))
        ex = (f'<g transform="translate({hx:.1f},{hy:.1f}) rotate({rot:.1f})">{fingers}'
              f'<rect x="-4" y="-22" width="8" height="17" rx="4" fill="{SKIN}" transform="rotate(-80)"/><circle r="14" fill="{SKIN}"/></g>')
    elif pose == 'present':
        hx, hy = hR
        ex = (f'<g transform="translate({hx:.1f},{hy:.1f}) rotate(-20)">'
              + ''.join(f'<rect x="-3" y="{-6+k*7}" width="26" height="8" rx="4" fill="{SKIN}"/>' for k in range(4))
              + f'<circle r="13" fill="{SKIN}"/></g>')
    elif pose == 'phone':
        ex = (f'<g transform="translate(2,-392) rotate(-4)"><rect x="-30" y="-46" width="60" height="96" rx="10" fill="{INK}"/>'
              f'<circle cx="0" cy="-32" r="4" fill="#4A5266"/></g>'
              f'<circle cx="{hL[0]:.1f}" cy="{hL[1]:.1f}" r="13" fill="{SKIN}"/><circle cx="{hR[0]:.1f}" cy="{hR[1]:.1f}" r="13" fill="{SKIN}"/>')
    elif pose == 'cheer':
        ex = ''
    # head
    hd = []
    hd.append(f'<ellipse cx="-56" cy="-516" rx="9" ry="13" fill="{SKIN}"/><ellipse cx="56" cy="-516" rx="9" ry="13" fill="{SKIN}"/>')
    hd.append(f'<ellipse cx="0" cy="-520" rx="56" ry="62" fill="{SKIN}"/>')
    # hair cap with a side part and little bangs
    hd.append(f'<path d="M-57,-522 C-64,-596 62,-604 57,-522 C52,-556 30,-566 12,-562 C-4,-574 -30,-566 -44,-552 C-50,-544 -55,-534 -57,-522 Z" fill="{HAIR}"/>')
    # goggles: strap, frames, clear lenses with the eyes behind them
    blink = (t % 3.1) < 0.12
    hd.append(f'<rect x="-60" y="-536" width="120" height="12" rx="5" fill="{GOG}"/>')
    for sgn in (-1, 1):
        cx = sgn * 22
        hd.append(f'<rect x="{cx-21}" y="-548" width="42" height="36" rx="14" fill="{LENS}" stroke="{GOG}" stroke-width="7"/>')
        if blink:
            hd.append(f'<path d="M{cx-7},-530 h14" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
        else:
            hd.append(f'<ellipse cx="{cx}" cy="-530" rx="5.5" ry="7" fill="{INK}"/><circle cx="{cx+2}" cy="-533" r="2" fill="#FFFFFF"/>')
        hd.append(f'<path d="M{cx-12},-542 l8,-2" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round" opacity="0.8"/>')
    hd.append(f'<rect x="-3" y="-534" width="6" height="8" fill="{GOG}"/>')
    hd.append(f'<path d="M-2,-506 Q4,-498 -2,-496" stroke="{SKIN2}" stroke-width="3" fill="none" stroke-linecap="round"/>')
    if mood == 'happy':
        hd.append(f'<path d="M-16,-486 Q0,-466 16,-486 Z" fill="#7A2E24" stroke="#7A2E24" stroke-width="2" stroke-linejoin="round"/><path d="M-10,-485 h20" stroke="#FFFFFF" stroke-width="3"/>')
    elif mood == 'oops':
        hd.append(f'<ellipse cx="0" cy="-482" rx="8" ry="10" fill="#7A2E24"/>')
    else:
        hd.append(f'<path d="M-12,-486 Q0,-476 12,-486" stroke="#7A2E24" stroke-width="4" fill="none" stroke-linecap="round"/>')
    hd.append(f'<ellipse cx="-34" cy="-494" rx="8" ry="5" fill="#E07A5F" opacity="0.35"/><ellipse cx="34" cy="-494" rx="8" ry="5" fill="#E07A5F" opacity="0.35"/>')
    head = ''.join(hd)
    if pose == 'phone':
        up = ''.join(g) + head + la + ra + ex
    else:
        up = ''.join(g) + la + ra + ex + head
    body = ''.join(lg) + f'<g transform="translate(0,28)">{up}</g>'
    return (f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.3f})">'
            f'<ellipse cx="0" cy="2" rx="62" ry="9" fill="#000000" opacity="0.16"/>'
            f'{body}</g>')
