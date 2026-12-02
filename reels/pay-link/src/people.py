"""Folded-paper people for the origami reel. Feet at y=0, top of hair near y=-616 at s=1.
No ink outlines: every part is a flat paper facet with a lighter and a darker side, like a fold."""
import math

INK = '#22223A'

def shade(c, k):
    a = [int(c[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(v * k))) for v in a)

def P(pts):
    return ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)

def poly(pts, fill, extra=''):
    return f'<polygon points="{P(pts)}" fill="{fill}" {extra}/>'

def seg(p, q, w, fill):
    """a flat paper strip from p to q, w wide, with a small octagon joint at q so bends look folded"""
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    quad = [(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny), (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)]
    return poly(quad, fill)

def octo(cx, cy, r, fill, ry=None):
    ry = ry or r
    pts = [(cx + r * math.cos(math.pi / 8 + k * math.pi / 4), cy + ry * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    return poly(pts, fill)

SH = (-64, -458), (64, -458)
POSES = {
    'idle':       ((-80, -350), (-74, -242), (80, -350), (74, -242)),
    'hold_phone': ((-86, -352), (-30, -394), (86, -352), (30, -394)),
    'wave':       ((-80, -350), (-74, -242), (172, -438), (186, -548)),
    'present':    ((-80, -350), (-74, -242), (152, -400), (240, -446)),
}

def person(x, y, s, look, pose, t, mood='smile', flip=False, glow=None):
    skin = look['skin']; sk2 = shade(skin, 0.86); hair = look['hair']
    top = look['top']; top2 = shade(top, 0.84)
    trous = look['trousers']; shoe = look['shoes']
    eL, hL, eR, hR = POSES[pose]
    if pose == 'wave':
        k = 12 * math.sin(t * 6); hR = (hR[0] + k, hR[1] + abs(k) * 0.2)
    g = []
    # soft paper shadow on the floor
    g.append('<ellipse cx="0" cy="4" rx="80" ry="11" fill="#000000" opacity="0.16"/>')
    # shoes
    g.append(poly([(-56, 0), (-10, 0), (-12, -26), (-40, -28)], shoe))
    g.append(poly([(10, 0), (56, 0), (40, -28), (12, -26)], shade(shoe, 0.82)))
    # legs (natural length: hip to ankle about 44% of full height)
    g.append(poly([(-48, -294), (-3, -294), (-14, -24), (-38, -24)], trous))
    g.append(poly([(3, -294), (48, -294), (38, -24), (14, -24)], shade(trous, 0.84)))
    g.append(f'<path d="M-26,-160 L-24,-150 M26,-160 L24,-150" stroke="{shade(trous,0.7)}" stroke-width="3"/>')
    # back hair (bob falls behind the neck)
    hs = look['hairstyle']
    if hs == 'long':
        g.append(poly([(-50, -560), (50, -560), (58, -452), (0, -444), (-58, -452)], shade(hair, 0.85)))
    # neck
    g.append(poly([(-13, -512), (13, -512), (13, -464), (-13, -464)], sk2))
    # torso: left facet lighter, right facet darker, crease down the middle
    of = look['outfit']
    g.append(poly([(-66, -470), (0, -474), (0, -284), (-53, -286)], top))
    g.append(poly([(0, -474), (66, -470), (53, -286), (0, -284)], top2))
    if of == 'cardigan':
        inner = look['inner']
        g.append(poly([(-22, -474), (22, -474), (16, -286), (-16, -286)], inner))
        g.append(poly([(0, -474), (22, -474), (16, -286), (0, -286)], shade(inner, 0.9)))
        g.append(poly([(-22, -474), (0, -474), (-6, -440)], shade(skin, 0.95)))
        g.append(poly([(0, -474), (22, -474), (6, -440)], sk2))
        for yy in (-420, -370, -320):
            g.append(octo(-28, yy, 5, shade(top, 0.7)))
    elif of == 'jacket':
        tee = look['inner']
        g.append(poly([(-20, -474), (20, -474), (0, -436)], tee))
        g.append(poly([(-36, -480), (36, -480), (24, -462), (-24, -462)], shade(top, 0.7)))
        g.append(f'<path d="M0,-440 V-286" stroke="{shade(top,0.62)}" stroke-width="4"/>')
        g.append(poly([(-54, -330), (-20, -330), (-18, -296), (-52, -298)], shade(top, 0.9)))
        g.append(poly([(20, -330), (54, -330), (52, -298), (18, -296)], shade(top2, 0.9)))
    g.append(poly([(-53, -300), (53, -300), (53, -284), (-53, -286)], shade(top2, 0.86)))
    # arms: sleeve upper arm, folded elbow joint, sleeve forearm, paper hand
    sleeve = look.get('sleeve', top)
    def arm(sh, el, hd, side):
        c1 = sleeve if side < 0 else shade(sleeve, 0.9)
        c2 = shade(c1, 0.9)
        out = seg(sh, el, 32, c1) + octo(el[0], el[1], 15, c1) + seg(el, hd, 28, c2)
        out += octo(sh[0], sh[1], 17, c1)
        return out
    def hand(hd, side):
        return octo(hd[0], hd[1], 15, skin if side < 0 else sk2)
    larm = arm(SH[0], eL, hL, -1); rarm = arm(SH[1], eR, hR, 1)
    lh = hand(hL, -1); rh = hand(hR, 1)
    # head: eight-sided folded paper face, darker right half
    hd = []
    hd.append(octo(-42, -556, 9, sk2, 12)); hd.append(octo(42, -556, 9, sk2, 12))
    pts = [(0, -608), (30, -598), (43, -566), (40, -536), (24, -514), (0, -508), (-24, -514), (-40, -536), (-43, -566), (-30, -598)]
    hd.append(poly(pts, skin))
    hd.append(poly([(0, -608), (30, -598), (43, -566), (40, -536), (24, -514), (0, -508)], shade(skin, 0.93)))
    if hs == 'bob' or hs == 'long':
        hd.append(poly([(-50, -526), (-52, -578), (-34, -610), (0, -620), (34, -610), (52, -578), (50, -526), (40, -528), (36, -572), (12, -588), (-18, -582), (-38, -562), (-40, -528)], hair))
        hd.append(poly([(0, -620), (34, -610), (52, -578), (50, -526), (40, -528), (36, -572), (12, -588)], shade(hair, 0.8)))
    elif hs == 'short':
        hd.append(poly([(-45, -556), (-42, -596), (-18, -618), (18, -618), (42, -598), (45, -558), (36, -574), (10, -588), (-22, -584), (-37, -572)], hair))
        hd.append(poly([(0, -618), (18, -618), (42, -598), (45, -558), (36, -574), (10, -588), (0, -586)], shade(hair, 0.8)))
    blink = ((t + x * 0.003) % 3.4) < 0.12
    if blink:
        hd.append(f'<path d="M-22,-558 h13 M9,-558 h13" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    else:
        hd.append(f'<ellipse cx="-15" cy="-558" rx="5" ry="6.5" fill="{INK}"/><ellipse cx="15" cy="-558" rx="5" ry="6.5" fill="{INK}"/>'
                  '<circle cx="-13.5" cy="-560" r="1.8" fill="#FFFFFF"/><circle cx="16.5" cy="-560" r="1.8" fill="#FFFFFF"/>')
    bc = shade(hair, 0.75)
    if mood == 'worried':
        hd.append(f'<path d="M-25,-570 L-8,-577 M25,-570 L8,-577" stroke="{bc}" stroke-width="4.5" stroke-linecap="round"/>')
    else:
        hd.append(f'<path d="M-24,-573 Q-16,-580 -7,-575 M24,-573 Q16,-580 7,-575" stroke="{bc}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
    if mood == 'happy':
        hd.append(f'<path d="M-15,-532 Q0,-514 15,-532 Z" fill="#7A2E24"/><path d="M-9,-531 h18" stroke="#FFFFFF" stroke-width="3"/>')
    elif mood == 'worried':
        hd.append(f'<path d="M-10,-524 Q0,-532 10,-524" stroke="#7A2E24" stroke-width="4" fill="none" stroke-linecap="round"/>')
    elif mood == 'talk':
        o = 4 + 5 * abs(math.sin(t * 9))
        hd.append(f'<ellipse cx="0" cy="-528" rx="10" ry="{o:.1f}" fill="#7A2E24"/>')
    else:
        hd.append(f'<path d="M-12,-532 Q0,-522 12,-532" stroke="#7A2E24" stroke-width="4" fill="none" stroke-linecap="round"/>')
    hd.append(f'<ellipse cx="-26" cy="-538" rx="7" ry="4.5" fill="#E07A5F" opacity="0.35"/><ellipse cx="26" cy="-538" rx="7" ry="4.5" fill="#E07A5F" opacity="0.35"/>')
    head = ''.join(hd)
    extra = ''
    if pose == 'hold_phone':
        gl = f'<rect x="-34" y="-446" width="68" height="104" rx="12" fill="{glow}" opacity="0.35"/>' if glow else ''
        extra = gl + poly([(-26, -440), (26, -440), (26, -348), (-26, -348)], '#2B2B3F') + poly([(-20, -432), (20, -432), (20, -358), (-20, -358)], '#9FD3FF')
    body = ''.join(g) + larm + rarm + head + extra + lh + rh
    sway = 1.0 * math.sin(t * 1.4 + x * 0.01)
    fl = ' scale(-1,1)' if flip else ''
    return f'<g transform="translate({x:.1f},{y:.1f}) rotate({sway:.2f}) scale({s:.3f}){fl}">{body}</g>'
