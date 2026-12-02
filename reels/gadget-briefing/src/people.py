"""Full-body flat characters (copied from the garden reel; spy reel adds a lab coat outfit and glasses). Local units: feet at y=0, head top near y=-590."""
import math

INK = '#1B1F33'

def _shade(c, k):
    a = [int(c[i:i+2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(v * k))) for v in a)

def _limb(pts, color, w):
    d = 'M' + ' L'.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    return f'<path d="{d}" stroke="{color}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'

POSES = {
    'idle':   {'L': ((-80, -372), (-74, -292)), 'R': ((80, -372), (74, -292))},
    'point':  {'L': ((-84, -370), (-48, -326)), 'R': ((124, -496), (178, -562))},
    'wave':   {'L': ((-80, -372), (-74, -292)), 'R': ((122, -466), (134, -574))},
    'phone':  {'L': ((-102, -362), (-58, -300)), 'R': ((100, -404), (46, -514))},
    'lowered': {'L': ((-80, -372), (-74, -292)), 'R': ((86, -372), (66, -306))},
    'roller': {'L': ((-84, -372), (-62, -300)), 'R': ((104, -548), (98, -640))},
    'cheer':  {'L': ((-112, -506), (-100, -600)), 'R': ((112, -506), (100, -600))},
    'desk':   {'L': ((-92, -368), (-50, -338)), 'R': ((92, -368), (50, -338))},
    'deskpoint': {'L': ((-92, -368), (-50, -338)), 'R': ((118, -430), (170, -470))},
    'look':   {'L': ((-80, -372), (-74, -292)), 'R': ((84, -366), (34, -400))},
    'carry':  {'L': ((-82, -372), (-80, -300)), 'R': ((80, -372), (74, -292))},
    'can':    {'L': ((-80, -372), (-74, -292)), 'R': ((84, -372), (86, -296))},
    'present': {'L': ((-93, -372), (-36, -322)), 'R': ((127, -397), (196, -428))},
    'look2':  {'L': ((-80, -370), (-76, -292)), 'R': ((94, -378), (22, -400))},
    'phone2': {'L': ((-104, -376), (-58, -312)), 'R': ((132, -404), (70, -460))},
}

# Spy reel arms: upper arm about 84 and forearm about 78 (each about half the torso), elbow and wrist given per side,
# plus a proper hand in proportion to the head. kind: fist, open, remote, phonefront, phoneear.
NEW_ARMS = {
    'present': {'L': 'remote', 'R': 'open'},
    'look2': {'L': 'fist', 'R': 'phonefront'},
    'phone2': {'L': 'fist', 'R': 'phoneear'},
}

def _hand(H, ang, kind, skin, sk2):
    tr = f'translate({H[0]:.1f},{H[1]:.1f}) rotate({ang:.1f})'
    if kind == 'open':
        b = (f'<rect x="0" y="-6.5" width="27" height="13" rx="6.5" fill="{skin}" transform="translate(6,-9) rotate(-44)"/>'
             f'<rect x="-4" y="-16" width="38" height="32" rx="15" fill="{skin}"/>'
             f'<rect x="16" y="-14" width="42" height="25" rx="11" fill="{skin}"/>'
             + ''.join(f'<path d="M37,{yy} H54" stroke="{sk2}" stroke-width="2.5" stroke-linecap="round"/>' for yy in (-8, -2, 4)))
    else:  # fist
        b = (f'<rect x="-4" y="-17" width="40" height="34" rx="16" fill="{skin}"/>'
             f'<path d="M8,-11 Q20,-15 30,-7" stroke="{sk2}" stroke-width="3" fill="none" stroke-linecap="round"/>'
             f'<path d="M26,0 H33 M26,8 H32" stroke="{sk2}" stroke-width="2.5" stroke-linecap="round"/>')
    return f'<g transform="{tr}">{b}</g>'


def figure(x, y, s, look, pose, t, mood='calm', flip=False):
    """look: dict(skin, hair, hairstyle, outfit, colors...)."""
    skin = look['skin']; hair = look['hair']; outfit = look['outfit']
    sk2 = _shade(skin, 0.86)
    sway = 1.2 * math.sin(t * 1.3 + x * 0.01)
    p = POSES[pose]
    (eL, hL), (eR, hR) = p['L'], p['R']
    if pose == 'point':
        k = 6 * math.sin(t * 3)
        eR = (eR[0], eR[1] + k * 0.5); hR = (hR[0] + k * 0.4, hR[1] + k)
    if pose == 'present':
        k = math.sin(t * 2.6)
        eR = (eR[0] + 2 * k, eR[1] + 3 * k); hR = (hR[0] + 3 * k, hR[1] + 6 * k)
    if pose == 'roller':
        k = 34 * math.sin(t * 4)
        eR = (eR[0], eR[1] + k * 0.6); hR = (hR[0] + 4 * math.sin(t * 4), hR[1] + k)
    D = 90  # upper body sits this much lower than before: shorter legs
    g = []; lg = []
    # ----- back hair -----
    if look['hairstyle'] == 'curly':
        g.append(f'<circle cx="-46" cy="-514" r="18" fill="{hair}"/><circle cx="46" cy="-514" r="18" fill="{hair}"/>')
    if look['hairstyle'] == 'long':
        g.append(f'<path d="M-46,-540 C-54,-604 54,-604 46,-540 C50,-498 54,-462 62,-426 Q0,-410 -62,-426 C-54,-462 -50,-498 -46,-540 Z" fill="{hair}"/>')
    # ----- legs and shoes -----
    if outfit == 'suit':
        trous, shoe = look.get('trousers', '#2E3445'), look.get('shoes', '#4A2E1E')
    elif outfit == 'overalls':
        trous, shoe = look.get('overall', '#F2F1EC'), look.get('shoes', '#5B4636')
    elif outfit == 'apron':
        trous, shoe = look.get('trousers', '#B89B72'), look.get('shoes', '#6B4423')
    elif outfit == 'labcoat':
        trous, shoe = look.get('trousers', '#3A4256'), look.get('shoes', '#2B2B36')
    elif outfit in ('polo', 'blazer'):
        trous, shoe = look.get('trousers', '#C8B28A'), look.get('shoes', '#FFFFFF')
    else:
        trous, shoe = look.get('jeans', '#3B5B92'), look.get('shoes', '#FFFFFF')
    for sgn in (-1, 1):
        lg.append(_limb([(sgn * 26, -205), (sgn * 30, -110), (sgn * 32, -30)], trous, 46))
    if outfit == 'cardigan':  # cuffed jeans
        for sgn in (-1, 1):
            lg.append(f'<rect x="{sgn*32-23:.0f}" y="-52" width="46" height="14" rx="5" fill="{_shade(trous,1.25)}"/>')
    elif outfit == 'suit':
        g.append(f'<line x1="0" y1="-286" x2="0" y2="-250" stroke="{_shade(trous,0.8)}" stroke-width="4"/>')
    for sgn in (-1, 1):
        ax = sgn * 32
        if sgn < 0:
            d = f'M{ax+20},0 L{ax-34},0 Q{ax-38},-22 {ax-12},-30 L{ax+20},-32 Z'
        else:
            d = f'M{ax-20},0 L{ax+34},0 Q{ax+38},-22 {ax+12},-30 L{ax-20},-32 Z'
        lg.append(f'<path d="{d}" fill="{shoe}" stroke="{INK if shoe == "#FFFFFF" else shoe}" stroke-width="{3 if shoe == "#FFFFFF" else 0}" stroke-linejoin="round"/>')
        if outfit == 'cardigan':
            lg.append(f'<rect x="{ax-36 if sgn<0 else ax-22}" y="-8" width="58" height="8" rx="3" fill="#D9DCE3"/>')
    # ----- neck -----
    g.append(f'<rect x="-12" y="-494" width="24" height="40" fill="{skin}"/><rect x="-12" y="-478" width="24" height="10" fill="{sk2}"/>')
    # ----- torso / outfit -----
    torso = 'M-66,-462 Q-82,-458 -80,-428 L-70,-288 Q0,-276 70,-288 L80,-428 Q82,-458 66,-462 Q40,-470 18,-470 L0,-450 L-18,-470 Q-40,-470 -66,-462 Z'
    if outfit == 'suit':
        jk = look.get('jacket', '#233D73'); jk2 = _shade(jk, 0.78)
        g.append(f'<path d="{torso}" fill="{jk}"/>')
        g.append(f'<path d="M-20,-470 L0,-400 L20,-470 Z" fill="{look.get("shirt", "#FFFFFF")}"/>')
        if look.get('tie', '#E63946'):
            g.append(f'<path d="M-6,-462 L6,-462 L9,-448 L5,-372 L0,-360 L-5,-372 L-9,-448 Z" fill="{look.get("tie", "#E63946")}"/>')
        else:
            g.append(f'<path d="M-20,-470 L0,-440 L20,-470" stroke="{skin}" stroke-width="8" fill="none"/>')
        g.append(f'<path d="M-22,-470 L-38,-440 L-26,-436 L-4,-382 L-2,-392 Z" fill="{jk2}"/><path d="M22,-470 L38,-440 L26,-436 L4,-382 L2,-392 Z" fill="{jk2}"/>')
        g.append(f'<path d="M-4,-382 L0,-292" stroke="{jk2}" stroke-width="3"/>')
        g.append(f'<circle cx="0" cy="-352" r="4.5" fill="{jk2}"/><circle cx="0" cy="-322" r="4.5" fill="{jk2}"/>')
        g.append(f'<path d="M34,-420 L58,-420 L56,-412 L36,-412 Z" fill="{look.get("pocket", "#FFD23F")}"/><path d="M37,-420 L44,-431 L52,-420 Z" fill="{look.get("pocket", "#FFD23F")}"/>')
        g.append(f'<path d="M-60,-330 H-30" stroke="{jk2}" stroke-width="3"/><path d="M30,-330 H60" stroke="{jk2}" stroke-width="3"/>')
        sleeve = jk; fore = jk; cuff = '#FFFFFF'
    elif outfit == 'labcoat':
        coat = look.get('coat', '#F4F6F9'); edge = look.get('coat_edge', '#AEB6C4')
        g.append(f'<path d="{torso}" fill="{look.get("shirt", "#CFE3F7")}"/>')
        if look.get('tie'):
            g.append(f'<path d="M-6,-462 L6,-462 L9,-448 L5,-380 L0,-368 L-5,-380 L-9,-448 Z" fill="{look["tie"]}"/>')
        for sgn in (-1, 1):
            d = (f'M{sgn*66},-462 Q{sgn*82},-458 {sgn*80},-428 L{sgn*84},-226 Q{sgn*50},-218 {sgn*20},-222 '
                 f'L{sgn*22},-400 L{sgn*24},-470 Q{sgn*44},-470 {sgn*66},-462 Z')
            g.append(f'<path d="{d}" fill="{coat}" stroke="{edge}" stroke-width="3" stroke-linejoin="round"/>')
            g.append(f'<path d="M{sgn*24},-470 L{sgn*44},-430 L{sgn*30},-424 L{sgn*22},-400" fill="none" stroke="{edge}" stroke-width="3" stroke-linejoin="round"/>')
            g.append(f'<path d="M{sgn*40},-300 H{sgn*70}" stroke="{edge}" stroke-width="3"/>')
        g.append(f'<rect x="32" y="-424" width="30" height="8" rx="2" fill="{edge}"/>')
        g.append(f'<rect x="38" y="-438" width="6" height="18" rx="2" fill="{look.get("pen", "#E63946")}"/><rect x="48" y="-436" width="6" height="16" rx="2" fill="{look.get("pen2", "#2A73D9")}"/>')
        g.append(f'<circle cx="-30" cy="-360" r="4" fill="{edge}"/><circle cx="-30" cy="-300" r="4" fill="{edge}"/>')
        sleeve = coat; fore = coat; cuff = edge
    elif outfit == 'polo':
        tee = look.get('tee', '#1A845C'); t2 = _shade(tee, 0.8)
        g.append(f'<path d="{torso}" fill="{tee}"/>')
        g.append(f'<path d="M-24,-470 L-6,-440 L0,-452 L6,-440 L24,-470 L14,-474 L0,-456 L-14,-474 Z" fill="{_shade(tee,1.15)}" stroke="{t2}" stroke-width="2"/>')
        g.append(f'<path d="M0,-452 L0,-412" stroke="{t2}" stroke-width="3"/><circle cx="0" cy="-436" r="3" fill="{t2}"/><circle cx="0" cy="-420" r="3" fill="{t2}"/>')
        if look.get('logo'):
            g.append(f'<circle cx="38" cy="-424" r="9" fill="{look["logo"]}"/>')
        g.append(f'<rect x="-70" y="-300" width="140" height="14" rx="4" fill="{_shade(trous,0.8)}"/>')
        sleeve = tee; fore = skin; cuff = None
    elif outfit == 'overalls':
        tee = look.get('tee', '#1A845C'); ov = look.get('overall', '#F2F1EC'); ov2 = _shade(ov, 0.88)
        g.append(f'<path d="{torso}" fill="{tee}"/>')
        g.append(f'<path d="M-18,-470 Q0,-452 18,-470" stroke="{_shade(tee,0.8)}" stroke-width="6" fill="none"/>')
        g.append(f'<path d="M-50,-410 H50 L58,-288 Q0,-276 -58,-288 Z" fill="{ov}"/>')
        g.append(f'<path d="M-46,-410 L-58,-462 M46,-410 L58,-462" stroke="{ov}" stroke-width="16" stroke-linecap="round"/>')
        g.append(f'<circle cx="-44" cy="-404" r="6" fill="{look.get("accent", "#2A73D9")}"/><circle cx="44" cy="-404" r="6" fill="{look.get("accent", "#2A73D9")}"/>')
        g.append(f'<rect x="-26" y="-392" width="52" height="40" rx="6" fill="{ov2}"/>')
        g.append(f'<rect x="-64" y="-300" width="128" height="16" fill="{ov2}"/>')
        for cx_, cy_, r_, c_ in ((-30, -330, 6, '#2A73D9'), (24, -312, 5, '#FFD23F'), (18, -370, 4, '#9FD3C7')):
            g.append(f'<circle cx="{cx_}" cy="{cy_}" r="{r_}" fill="{c_}"/>')
        for cx_, cy_, r_, c_ in ((-24, -120, 6, '#2A73D9'), (36, -70, 5, '#9FD3C7'), (-36, -48, 4, '#FFD23F')):
            lg.append(f'<circle cx="{cx_}" cy="{cy_}" r="{r_}" fill="{c_}"/>')
        sleeve = tee; fore = skin; cuff = None
    elif outfit == 'apron':
        tee = look.get('tee', '#F4E9D8'); ap = look.get('apron', '#1A845C'); ap2 = _shade(ap, 0.8)
        g.append(f'<path d="{torso}" fill="{tee}"/>')
        g.append(f'<path d="M-18,-470 Q0,-450 18,-470" stroke="{_shade(tee,0.8)}" stroke-width="6" fill="none"/>')
        g.append(f'<path d="M-44,-430 H44 L56,-292 Q0,-280 -56,-292 Z" fill="{ap}"/>')
        g.append(f'<path d="M-40,-430 L-28,-468 M40,-430 L28,-468" stroke="{ap}" stroke-width="10" stroke-linecap="round"/>')
        g.append(f'<rect x="-32" y="-372" width="64" height="44" rx="8" fill="{ap2}"/>')
        g.append(f'<path d="M-6,-372 V-388 M6,-372 V-394" stroke="#C8A15A" stroke-width="6" stroke-linecap="round"/>')
        g.append(f'<path d="M-60,-398 Q0,-388 60,-398" stroke="{ap2}" stroke-width="5" fill="none"/>')
        sleeve = tee; fore = skin; cuff = None
    else:  # cardigan over a white top
        top = look.get('top', '#FFFFFF'); cd = look.get('cardigan', '#E9A23B'); cd2 = _shade(cd, 0.82)
        g.append(f'<path d="{torso}" fill="{top}"/>')
        g.append(f'<path d="M-20,-470 Q0,-440 20,-470" stroke="{skin}" stroke-width="10" fill="none"/>')
        g.append(f'<path d="M-66,-462 Q-82,-458 -80,-428 L-70,-288 Q-46,-282 -26,-284 L-22,-440 L-26,-468 Q-44,-470 -66,-462 Z" fill="{cd}"/>')
        g.append(f'<path d="M66,-462 Q82,-458 80,-428 L70,-288 Q46,-282 26,-284 L22,-440 L26,-468 Q44,-470 66,-462 Z" fill="{cd}"/>')
        g.append(f'<rect x="-72" y="-306" width="50" height="20" rx="4" fill="{cd2}"/><rect x="22" y="-306" width="50" height="20" rx="4" fill="{cd2}"/>')
        g.append(f'<circle cx="-30" cy="-420" r="4" fill="{cd2}"/><circle cx="-30" cy="-380" r="4" fill="{cd2}"/><circle cx="-30" cy="-340" r="4" fill="{cd2}"/>')
        sleeve = cd; fore = cd; cuff = cd2
    # ----- arms -----
    def arm(sh, el, hd, front_pose):
        out = []
        if fore == skin:  # short sleeve
            mid = ((sh[0] + el[0]) / 2, (sh[1] + el[1]) / 2)
            out.append(_limb([sh, el, hd], skin, 26))
            out.append(_limb([sh, mid], sleeve, 36))
        else:
            if look.get('outfit') == 'labcoat':
                out.append(_limb([sh, el, hd], look.get('coat_edge', '#AEB6C4'), 38))
            out.append(_limb([sh, el, hd], sleeve, 32))
            if cuff:
                dx, dy = hd[0] - el[0], hd[1] - el[1]; L = math.hypot(dx, dy) or 1
                cx_, cy_ = hd[0] - dx / L * 12, hd[1] - dy / L * 12
                out.append(_limb([(hd[0] - dx / L * 16, hd[1] - dy / L * 16), (hd[0] - dx / L * 8, hd[1] - dy / L * 8)], cuff, 28))
        out.append(f'<circle cx="{hd[0]:.1f}" cy="{hd[1]:.1f}" r="14" fill="{skin}"/>')
        return ''.join(out)
    shL, shR = (-62, -450), (62, -450)
    left_arm = arm(shL, eL, hL, pose)
    right_arm = arm(shR, eR, hR, pose)
    extras_l = extras_r = ''
    if pose in NEW_ARMS:
        def arm2(sh, el, hd, kind):
            out = []
            if look.get('outfit') == 'labcoat':
                out.append(_limb([sh, el, hd], look.get('coat_edge', '#AEB6C4'), 44))
                out.append(_limb([sh, el, hd], sleeve, 38))
            else:
                out.append(_limb([sh, el, hd], sleeve, 36))
            dx, dy = hd[0] - el[0], hd[1] - el[1]; L = math.hypot(dx, dy) or 1; ux, uy = dx / L, dy / L
            if cuff:
                cc = '#DDE2EA' if look.get('outfit') == 'labcoat' else cuff
                out.append(_limb([(hd[0] - ux * 14, hd[1] - uy * 14), (hd[0] - ux * 4, hd[1] - uy * 4)], cc, 36))
            ang = math.degrees(math.atan2(dy, dx))
            if kind == 'open':
                out.append(_hand(hd, ang, 'open', skin, sk2))
            elif kind == 'remote':
                fx, fy = hd[0] + ux * 16, hd[1] + uy * 16
                out.append(f'<rect x="{fx-11:.1f}" y="{fy-46:.1f}" width="22" height="46" rx="6" fill="{INK}"/><circle cx="{fx:.1f}" cy="{fy-35:.1f}" r="5" fill="#E63946"/>')
                out.append(_hand(hd, ang, 'fist', skin, sk2))
            elif kind == 'phonefront':
                fx, fy = hd[0] + ux * 16, hd[1] + uy * 16
                out.append(f'<g transform="translate({fx:.1f},{fy-30:.1f}) rotate(-6)"><rect x="-17" y="-32" width="34" height="62" rx="7" fill="{INK}"/><rect x="-13" y="-27" width="26" height="48" rx="3" fill="#7FD0FF"/></g>')
                out.append(_hand(hd, ang, 'fist', skin, sk2))
            elif kind == 'phoneear':
                out.append(_hand(hd, -96, 'fist', skin, sk2))
            else:
                out.append(_hand(hd, ang, 'fist', skin, sk2))
            return ''.join(out)
        kinds = NEW_ARMS[pose]
        left_arm = arm2(shL, eL, hL, kinds['L'])
        right_arm = arm2(shR, eR, hR, kinds['R'])
    if pose == 'point':
        extras_l = f'<rect x="{hL[0]-10:.1f}" y="{hL[1]-30:.1f}" width="20" height="36" rx="5" fill="{INK}"/><circle cx="{hL[0]:.1f}" cy="{hL[1]-22:.1f}" r="4" fill="#E63946"/><circle cx="{hL[0]:.1f}" cy="{hL[1]:.1f}" r="13" fill="{skin}"/>'
        dx, dy = hR[0] - eR[0], hR[1] - eR[1]; L = math.hypot(dx, dy)
        extras_r = _limb([hR, (hR[0] + dx / L * 26, hR[1] + dy / L * 26)], skin, 10)
    elif pose in ('wave', 'deskpoint'):
        rot = 16 * math.sin(t * 6) if pose == 'wave' else 8 * math.sin(t * 3) + 10
        fingers = ''.join(f'<rect x="-4.5" y="-34" width="9" height="24" rx="4.5" fill="{skin}" transform="rotate({a})"/>' for a in (-26, -9, 8, 25))
        extras_r = (f'<g transform="translate({hR[0]:.1f},{hR[1]:.1f}) rotate({rot:.1f})">{fingers}'
                    f'<rect x="-4.5" y="-26" width="9" height="20" rx="4.5" fill="{skin}" transform="rotate(-80)"/><circle r="16" fill="{skin}"/></g>')
    elif pose == 'lowered':
        extras_r = f'<rect x="{hR[0]-12:.1f}" y="{hR[1]-8:.1f}" width="24" height="42" rx="5" fill="{INK}"/><circle cx="{hR[0]:.1f}" cy="{hR[1]:.1f}" r="13" fill="{skin}"/>'
    elif pose == 'roller':
        hx, hy = hR
        extras_r = (f'<line x1="{hx:.1f}" y1="{hy+26:.1f}" x2="{hx+14:.1f}" y2="{hy-90:.1f}" stroke="#7A5230" stroke-width="9" stroke-linecap="round"/>'
                    f'<path d="M{hx+14:.1f},{hy-90:.1f} h34 v-16" stroke="#9AA0AD" stroke-width="6" fill="none"/>'
                    f'<rect x="{hx+26:.1f}" y="{hy-136:.1f}" width="64" height="32" rx="12" fill="{look.get("paint", "#9FD3C7")}" stroke="{INK}" stroke-width="4"/>'
                    f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="14" fill="{skin}"/>')
    # ----- head -----
    hd = []
    hd.append(f'<ellipse cx="-38" cy="-528" rx="7" ry="11" fill="{skin}"/><ellipse cx="38" cy="-528" rx="7" ry="11" fill="{skin}"/>')
    hd.append(f'<ellipse cx="0" cy="-528" rx="38" ry="45" fill="{skin}"/>')
    hs = look['hairstyle']
    if hs == 'side':
        hd.append(f'<path d="M-40,-528 C-46,-578 -14,-592 6,-588 C32,-586 46,-566 40,-526 C38,-548 28,-558 12,-560 C-6,-564 -26,-556 -34,-546 C-37,-540 -39,-534 -40,-528 Z" fill="{hair}"/>'
                  f'<path d="M-14,-586 C-8,-572 6,-564 26,-562" stroke="{_shade(hair,1.6)}" stroke-width="3" fill="none" opacity="0.6"/>')
    elif hs == 'long':
        hd.append(f'<path d="M-42,-524 C-48,-586 42,-596 42,-526 C36,-556 12,-568 -6,-562 C-22,-558 -36,-546 -42,-524 Z" fill="{hair}"/>'
                  f'<path d="M-42,-530 C-46,-500 -44,-480 -50,-460 L-36,-470 C-38,-490 -36,-510 -36,-526 Z" fill="{hair}"/>'
                  f'<path d="M42,-530 C46,-500 44,-480 50,-460 L36,-470 C38,-490 36,-510 36,-526 Z" fill="{hair}"/>')
    elif hs == 'curly':
        for cx_, cy_, r_ in ((-34, -556, 22), (-14, -578, 24), (12, -580, 24), (34, -560, 22), (44, -536, 16), (-44, -536, 16), (0, -566, 22)):
            hd.append(f'<circle cx="{cx_}" cy="{cy_}" r="{r_}" fill="{hair}"/>')
    elif hs == 'hat':
        hd.append(f'<path d="M-40,-528 C-44,-560 -30,-570 0,-570 C30,-570 44,-560 40,-528 C34,-546 20,-552 0,-552 C-20,-552 -34,-546 -40,-528 Z" fill="{hair}"/>')
        hd.append(f'<path d="M-40,-524 C-46,-508 -44,-494 -36,-484 L-32,-512 Z" fill="{hair}"/><path d="M40,-524 C46,-508 44,-494 36,-484 L32,-512 Z" fill="{hair}"/>')
        hb = look.get('hat', '#E8C77A')
        hd.append(f'<ellipse cx="0" cy="-562" rx="84" ry="16" fill="{_shade(hb,0.9)}"/>')
        hd.append(f'<path d="M-42,-562 C-42,-618 42,-618 42,-562 Z" fill="{hb}"/>')
        hd.append(f'<path d="M-42,-570 C-20,-578 20,-578 42,-570 L42,-560 C20,-568 -20,-568 -42,-560 Z" fill="{look.get("band", "#1A845C")}"/>')
    elif hs == 'short':
        hd.append(f'<path d="M-40,-534 C-44,-584 44,-584 40,-534 C36,-552 22,-560 0,-560 C-22,-560 -36,-552 -40,-534 Z" fill="{hair}"/>')
    elif hs == 'cap':
        cap = look.get('accent', '#2A73D9')
        hd.append(f'<path d="M-42,-542 C-44,-596 44,-596 42,-542 Z" fill="{cap}"/>'
                  f'<path d="M26,-548 Q66,-552 76,-538 Q52,-532 26,-540 Z" fill="{_shade(cap,0.8)}"/>'
                  f'<rect x="-42" y="-548" width="84" height="8" rx="3" fill="{_shade(cap,0.8)}"/>')
    # face
    blink = (t % 3.3) < 0.12
    if blink:
        hd.append(f'<path d="M-21,-530 h12 M9,-530 h12" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>')
    else:
        hd.append(f'<ellipse cx="-15" cy="-530" rx="4.6" ry="6" fill="{INK}"/><ellipse cx="15" cy="-530" rx="4.6" ry="6" fill="{INK}"/>'
                  '<circle cx="-13.5" cy="-532" r="1.6" fill="#FFFFFF"/><circle cx="16.5" cy="-532" r="1.6" fill="#FFFFFF"/>')
    bc = _shade(hair, 0.9)
    if mood == 'worried':
        hd.append(f'<path d="M-24,-541 L-8,-548 M24,-541 L8,-548" stroke="{bc}" stroke-width="4" stroke-linecap="round"/>')
    elif mood == 'annoyed':
        hd.append(f'<path d="M-23,-548 L-8,-544 M23,-548 L8,-544" stroke="{bc}" stroke-width="4" stroke-linecap="round"/>')
    else:
        hd.append(f'<path d="M-23,-544 Q-15,-551 -7,-546 M23,-544 Q15,-551 7,-546" stroke="{bc}" stroke-width="4" fill="none" stroke-linecap="round"/>')
    hd.append(f'<path d="M-1,-524 Q5,-512 -2,-510" stroke="{_shade(skin,0.75)}" stroke-width="3" fill="none" stroke-linecap="round"/>')
    if mood == 'happy':
        hd.append(f'<path d="M-14,-500 Q0,-484 14,-500 Z" fill="#7A2E24" stroke="#7A2E24" stroke-width="2" stroke-linejoin="round"/><path d="M-9,-499 h18" stroke="#FFFFFF" stroke-width="3"/>')
    elif mood == 'worried':
        hd.append(f'<path d="M-9,-494 Q0,-502 9,-494" stroke="#7A2E24" stroke-width="4" fill="none" stroke-linecap="round"/>')
    elif mood == 'annoyed':
        hd.append(f'<path d="M-10,-497 Q0,-499 10,-495" stroke="#7A2E24" stroke-width="4" fill="none" stroke-linecap="round"/>')
    else:
        hd.append(f'<path d="M-11,-500 Q0,-490 11,-500" stroke="#7A2E24" stroke-width="4" fill="none" stroke-linecap="round"/>')
    hd.append(f'<ellipse cx="-24" cy="-510" rx="7" ry="4.5" fill="#E07A5F" opacity="0.3"/><ellipse cx="24" cy="-510" rx="7" ry="4.5" fill="#E07A5F" opacity="0.3"/>')
    if look.get('glasses'):
        gc = look['glasses']
        hd.append(f'<circle cx="-15" cy="-530" r="13" fill="#FFFFFF" fill-opacity="0.25" stroke="{gc}" stroke-width="4"/>'
                  f'<circle cx="15" cy="-530" r="13" fill="#FFFFFF" fill-opacity="0.25" stroke="{gc}" stroke-width="4"/>'
                  f'<path d="M-2,-532 Q0,-536 2,-532 M-28,-532 L-38,-534 M28,-532 L38,-534" stroke="{gc}" stroke-width="4" fill="none"/>')
    if look.get('earrings'):
        hd.append(f'<circle cx="-40" cy="-512" r="4" fill="#FFD23F"/><circle cx="40" cy="-512" r="4" fill="#FFD23F"/>')
    if look.get('headset'):
        hs_c = look['headset']
        hd.append(f'<path d="M-44,-532 C-48,-604 48,-604 44,-532" stroke="{hs_c}" stroke-width="8" fill="none"/>')
        hd.append(f'<rect x="-54" y="-548" width="18" height="36" rx="8" fill="{hs_c}"/><rect x="36" y="-548" width="18" height="36" rx="8" fill="{hs_c}"/>')
        hd.append(f'<path d="M-46,-518 Q-44,-492 -18,-494" stroke="{hs_c}" stroke-width="5" fill="none" stroke-linecap="round"/><circle cx="-16" cy="-494" r="7" fill="#3A3F52"/>')
    head = ''.join(hd)
    if pose == 'look':
        hx, hy = hR
        extras_r = (f'<g transform="translate({hx:.1f},{hy:.1f}) rotate(-8)"><rect x="-14" y="-30" width="28" height="50" rx="6" fill="{INK}"/>'
                    f'<rect x="-10" y="-25" width="20" height="38" rx="3" fill="#7FD0FF"/></g><circle cx="{hx+4:.1f}" cy="{hy+10:.1f}" r="13" fill="{skin}"/>')
    elif pose == 'can':
        hx, hy = hR
        cc = look.get('can', '#2A73D9')
        extras_r = (f'<g transform="translate({hx:.1f},{hy+16:.1f})">'
                    f'<path d="M-30,-4 L30,-4 L26,62 Q0,70 -26,62 Z" fill="{cc}" stroke="{_shade(cc,0.7)}" stroke-width="3"/>'
                    f'<path d="M26,14 L74,-22 L80,-14 L30,30 Z" fill="{cc}"/><ellipse cx="78" cy="-20" rx="8" ry="11" fill="{_shade(cc,0.7)}" transform="rotate(-38,78,-20)"/>'
                    f'<path d="M-30,6 Q-54,24 -28,48" stroke="{_shade(cc,0.7)}" stroke-width="6" fill="none"/>'
                    f'<path d="M-16,-4 Q0,-22 16,-4" stroke="{_shade(cc,0.7)}" stroke-width="6" fill="none"/></g>'
                    f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="14" fill="{skin}"/>')
    elif pose == 'carry':
        hx, hy = hR
        bag = look.get('bag', '#FFFFFF')
        extras_r = (f'<path d="M{hx-16:.1f},{hy+8:.1f} Q{hx:.1f},{hy-22:.1f} {hx+16:.1f},{hy+8:.1f}" stroke="{_shade(bag,0.7)}" stroke-width="5" fill="none"/>'
                    f'<rect x="{hx-30:.1f}" y="{hy+6:.1f}" width="60" height="66" rx="6" fill="{bag}" stroke="{_shade(bag,0.7)}" stroke-width="3"/>'
                    f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="14" fill="{skin}"/>')
    phone_hand = ''
    if pose == 'phone2':
        phone_hand = (f'<g transform="translate(56,-520) rotate(-8)"><rect x="-13" y="-36" width="26" height="64" rx="6" fill="{INK}"/></g>' + right_arm)
        right_arm = ''
    if pose == 'phone':
        phone_hand = (f'<g transform="translate({hR[0]:.1f},{hR[1]:.1f}) rotate(-12)"><rect x="-10" y="-34" width="22" height="46" rx="5" fill="{INK}"/></g>'
                      + right_arm)
        right_arm = ''
    flipT = ' scale(-1,1)' if flip else ''
    body = ''.join(lg) + f'<g transform="translate(0,{D})">' + ''.join(g) + left_arm + extras_l + right_arm + extras_r + head + phone_hand + '</g>'
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({sway:.2f}) scale({s:.3f}){flipT}">'
            f'<ellipse cx="0" cy="2" rx="70" ry="10" fill="#000000" opacity="0.18"/>{body}</g>')

FORECASTER = dict(skin='#C68863', hair='#2B1A12', hairstyle='side', outfit='suit', jacket='#233D73', tie='#E63946', pocket='#FFD23F', trousers='#3A4256', shoes='#4A2E1E')
PAINTER = dict(skin='#8D5A3B', hair='#1E1410', hairstyle='cap', outfit='overalls', tee='#1A845C', overall='#F2F1EC', accent='#2A73D9', shoes='#5B4636', paint='#9FD3C7')
CALLER = dict(skin='#F1C7A3', hair='#7A4325', hairstyle='long', outfit='cardigan', top='#FFFFFF', cardigan='#E9A23B', jeans='#3B5B92', shoes='#FFFFFF', earrings=True)

QUARTER = dict(skin='#D9A07A', hair='#A7ADB8', hairstyle='side', outfit='labcoat', shirt='#CFE3F7', tie='#1A845C', trousers='#3A4256', shoes='#2B2B36', glasses='#1B1F33', coat='#F4F6F9', coat_edge='#9AA4B4')
CUSTOMER = dict(skin='#8D5A3B', hair='#1E1410', hairstyle='curly', outfit='cardigan', top='#FFFFFF', cardigan='#E85D4A', jeans='#33507F', shoes='#FFFFFF', earrings=True)
