"""People for the courtroom reel (adapted from the airport reel). Figure code adapted from the game show reel (feet at y=0, head top near -610)."""
import math
INK = '#1A1D26'; SILVER = '#C9CEDA'; GOLD = '#FFC72C'; CYAN = '#3CD3F0'; WHITE = '#FFFFFF'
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
    'mic':       ((-88, -364), (-16, -426), (82, -356), (88, -272)),
    'mic_point': ((-88, -364), (-16, -426), (112, -498), (150, -582)),
    'mic_present': ((-88, -364), (-16, -426), (124, -404), (198, -432)),
    'phone_ear': ((-76, -352), (-72, -270), (100, -398), (46, -506)),
    'hold_phone': ((-82, -354), (-30, -380), (82, -354), (28, -384)),
    'cheer':     ((-114, -520), (-136, -610), (114, -520), (136, -610)),
    'lean':      ((-98, -382), (-84, -326), (98, -382), (84, -326)),
    'shrug':     ((-96, -362), (-154, -390), (96, -362), (154, -390)),
    'point':     ((-76, -352), (-72, -270), (118, -426), (196, -462)),
    'gavel':     ((-80, -356), (-40, -318), (100, -470), (112, -560)),
}

def mic(hx, hy):
    dx, dy = 0 - hx, -476 - hy; L = math.hypot(dx, dy) or 1; ux, uy = dx / L, dy / L
    x1, y1 = hx - ux * 18, hy - uy * 18; x2, y2 = hx + ux * (L - 12), hy + uy * (L - 12)
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{INK}" stroke-width="20" stroke-linecap="round"/>'
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#2B2B36" stroke-width="13" stroke-linecap="round"/>'
            f'<circle cx="0" cy="-476" r="16" fill="{SILVER}" stroke="{INK}" stroke-width="4"/>'
            f'<path d="M-14,-476 H14 M0,-490 V-462" stroke="#8A90A0" stroke-width="2.5"/><circle cx="0" cy="-476" r="8.5" fill="none" stroke="#8A90A0" stroke-width="2.5"/>')

def gavel_arm(gk, hdown):
    eR = (104 + 12 * gk, -452 + 48 * gk); hR = (118 + 34 * gk, -530 + (hdown + 530) * gk)
    return eR, hR

def gavel_head(gk, hdown):
    """corners of the gavel head in figure coords"""
    eR, hR = gavel_arm(gk, hdown)
    a = math.atan2(hR[1] - eR[1], hR[0] - eR[0]); ca, sa = math.cos(a), math.sin(a)
    return [(hR[0] + u * ca - v * sa, hR[1] + u * sa + v * ca) for u in (62, 98) for v in (-40, 40)]

def figure(x, y, s, look, pose, t, mood='smile', flip=False, phone_glow=False, sway_amt=1.0):
    skin = look['skin']; hair = look['hair']; sk2 = shade(skin, 0.86)
    eL, hL, eR, hR = POSES[pose]
    if pose == 'mic_point':
        k = 6 * math.sin(t * 3.4); eR = (eR[0], eR[1] + k * 0.5); hR = (hR[0] + k * 0.3, hR[1] + k)
    if pose == 'cheer':
        k = 10 * math.sin(t * 7); hL = (hL[0] - k * 0.3, hL[1] + k); hR = (hR[0] + k * 0.3, hR[1] - k)
    if pose == 'point':
        k = 4 * math.sin(t * 3.0); hR = (hR[0], hR[1] + k)
    if pose == 'gavel':
        eR, hR = gavel_arm(look.get('gk', 0.0), look.get('hdown', -400))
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
    elif of == 'robe':
        rb = look['robe']; rb2 = shade(rb, 1.5)
        g.append(f'<path d="{torso}" fill="{rb}" stroke="{INK}" stroke-width="4"/>')
        g.append(f'<path d="M-22,-460 L0,-420 L22,-460 Z" fill="#FFFFFF" stroke="{INK}" stroke-width="3"/>')
        g.append(f'<path d="M-30,-460 L-6,-380 M30,-460 L6,-380" stroke="{rb2}" stroke-width="6" fill="none"/>')
        g.append(f'<path d="M-6,-380 L-6,-250 M6,-380 L6,-250" stroke="{rb2}" stroke-width="4" fill="none"/>')
        sleeve = rb; cuff = None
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
    if pose == 'mic_point':
        dx, dy = hR[0] - eR[0], hR[1] - eR[1]; L = math.hypot(dx, dy)
        extra += limb([hR, (hR[0] + dx / L * 24, hR[1] + dy / L * 24)], skin, 9)
        extra += f'<circle cx="{hR[0]:.1f}" cy="{hR[1]:.1f}" r="15" fill="{skin}" stroke="{INK}" stroke-width="4"/>'
    if pose == 'point':
        dx, dy = hR[0] - eR[0], hR[1] - eR[1]; L = math.hypot(dx, dy)
        extra += limb([hR, (hR[0] + dx / L * 24, hR[1] + dy / L * 24)], skin, 9)
        extra += f'<circle cx="{hR[0]:.1f}" cy="{hR[1]:.1f}" r="15" fill="{skin}" stroke="{INK}" stroke-width="4"/>'
    if pose == 'gavel':
        ang = math.degrees(math.atan2(hR[1] - eR[1], hR[0] - eR[0]))
        extra += (f'<g transform="translate({hR[0]:.1f},{hR[1]:.1f}) rotate({ang:.1f})">'
                  f'<rect x="0" y="-8" width="70" height="16" rx="6" fill="#8A5A34" stroke="{INK}" stroke-width="4"/>'
                  f'<rect x="62" y="-40" width="36" height="80" rx="9" fill="#6B3F22" stroke="{INK}" stroke-width="4"/>'
                  f'<path d="M72,-40 V40 M88,-40 V40" stroke="#C9A24B" stroke-width="4"/>'
                  f'</g><circle cx="{hR[0]:.1f}" cy="{hR[1]:.1f}" r="15" fill="{skin}" stroke="{INK}" stroke-width="4"/>')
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
        hd.append(f'<path d="M-42,-522 C-46,-556 -36,-572 -22,-576 C-30,-560 -34,-546 -36,-526 Z M42,-522 C46,-556 36,-572 22,-576 C30,-560 34,-546 36,-526 Z" fill="{hair}" stroke="{INK}" stroke-width="3"/>'
                  f'<path d="M-24,-574 Q0,-584 24,-574" stroke="{hair}" stroke-width="6" fill="none" stroke-linecap="round"/>')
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
    if pose.startswith('mic'):
        extra += mic(*hL) + f'<circle cx="{hL[0]:.1f}" cy="{hL[1]:.1f}" r="15" fill="{skin}" stroke="{INK}" stroke-width="4"/>'
    if pose == 'phone_ear':
        ph = (f'<g transform="translate({hR[0]:.1f},{hR[1]:.1f}) rotate(-14)"><rect x="-13" y="-54" width="26" height="58" rx="7" fill="{INK}"/><rect x="-8" y="-48" width="16" height="12" rx="3" fill="#5A5A74"/></g>')
        body = ''.join(g) + larm + head + rarm + ph + f'<circle cx="{hR[0]:.1f}" cy="{hR[1]:.1f}" r="15" fill="{skin}" stroke="{INK}" stroke-width="4"/>'
    else:
        body = ''.join(g) + larm + rarm + head + extra
    sway = sway_amt * 1.2 * math.sin(t * 1.4 + x * 0.01)
    fl = ' scale(-1,1)' if flip else ''
    return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({sway:.2f}) scale({s:.3f}){fl}">'
            f'<ellipse cx="0" cy="2" rx="76" ry="12" fill="#000000" opacity="0.25"/>{body}</g>')

