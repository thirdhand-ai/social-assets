import json, math, random, subprocess, sys
from PIL import Image, ImageDraw
import frames as F
from frames import (W, H, S, INK, WHITE, BLUE, GREEN, MINT, YEL, RED, BOX, GREY, font, new, layer, stamp, bands,
                    cloud, hills, ground, heart, tag, hero, shop, spark, buried, T)

TM = json.load(open('/home/claude/pixel/timing.json'))
CUTS = TM['cuts']
WT = [[w[1] for w in row] for row in TM['words']]
FPS = 30


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def ease(v):
    v = clamp(v); return 1 - (1 - v) ** 3


def back(v):
    v = clamp(v); c = 2.2
    return 1 + (c + 1) * (v - 1) ** 3 + c * (v - 1) ** 2


def bg_cache(fn):
    c = {}
    def g():
        if 'i' not in c:
            c['i'] = fn()
        return c['i'].copy()
    return g


def shift(base_layer_fn, base, dx=0, dy=0):
    l = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    base_layer_fn(l)
    base.alpha_composite(_off(l, int(dx), int(dy)))


def _off(l, dx, dy):
    o = Image.new('RGBA', (W, H), (0, 0, 0, 0)); o.paste(l, (dx, dy)); return o


def bob_items(im, kinds, seed, t):
    shift(lambda l: buried(l, kinds, seed), im, 0, round(math.sin(t * 3)))


def dialog(im, t):
    d = ImageDraw.Draw(im)
    d.rectangle([9, 241, 204, 299], fill=(0, 0, 0, 90))
    l, ld = layer()
    ld.rectangle([8, 238, 200, 295], fill=BOX)
    ld.rectangle([10, 240, 198, 293], outline=(92, 116, 190))
    stamp(im, l, WHITE)
    if int(t * 3) % 2 == 0:
        d.polygon([(184, 285), (192, 285), (188, 289)], fill=MINT)


def caption(lines, times, t, size=44):
    """words appear as they are spoken; layout never moves"""
    def f(img, d):
        fo = font(size); lh = int(size * 1.62)
        top = 266 * S + 2 - lh * (len(lines) - 1) / 2
        hi = False; k = 0
        for i, line in enumerate(lines):
            x = 104 * S - d.textlength(line.replace('*', ''), font=fo) / 2
            word_open = False
            for j, part in enumerate(line.split('*')):
                if j:
                    hi = not hi
                for ch in part:
                    if ch == ' ':
                        word_open = False
                    elif not word_open:
                        word_open = True; k += 1
                    if ch != ' ' and k <= len(times) and t >= times[k - 1] - .03:
                        pop = -6 if t - times[k - 1] < .07 else 0
                        d.text((x, top + i * lh + pop), ch, font=fo, fill=MINT if hi else WHITE, anchor='lm')
                    x += d.textlength(ch, font=fo)
        assert k == len(times), (lines, k, len(times))
    return f


def compose(im, texts, dx=0, dy=0):
    big = im.convert('RGB').resize((W * S, H * S), Image.NEAREST)
    d = ImageDraw.Draw(big); d.fontmode = '1'
    for fn in texts:
        fn(big, d)
    if dx or dy:
        z = big.resize((1120, 1992), Image.NEAREST)
        big = z.crop((20 + dx, 36 + dy, 20 + dx + 1080, 36 + dy + 1920))
    return big


def quake(t, t0, dur=.4, amp=16):
    if t0 <= t < t0 + dur:
        a = amp * (1 - (t - t0) / dur)
        return int(a * math.sin(t * 90)), int(a * math.cos(t * 71))
    return 0, 0


def level_tag(im, text, t, fill=BOX):
    w = int(font(40).getlength(text) / S) + 12
    x = int(-w - 16 + (w + 28) * back(t / .45))
    tag(im, x, 45, x + w, 60, fill)
    return T((x + w / 2) * S + 2, 53 * S + 2, text, 40, YEL, shadow=None)


def walker(im, t, x0, x1, t0, t1, end_pose='stand', y=214):
    if t < t1:
        p = clamp((t - t0) / (t1 - t0))
        pose = 'walk' if int(t * 8) % 2 else 'stand'
        hero(im, int(x0 + (x1 - x0) * p), y - (1 if pose == 'walk' else 0), pose)
    else:
        hero(im, x1, y, end_pose)


# ---------- 1 new quest ----------
def _bg1():
    im, d = new()
    bands(d, [(58, 150, 236), (82, 172, 244), (112, 194, 250), (152, 216, 252), (196, 236, 253)], 0, 215)
    return im
bg1 = bg_cache(_bg1)


def s1(t, w, dur):
    im = bg1()
    cloud(im, 18 + t * 5, 150, .9); cloud(im, 150 - t * 3, 130, 1.0); cloud(im, 172 + t * 2, 24, .7)
    d = ImageDraw.Draw(im)
    hills(d, 184, 8, 21, 1.2, (116, 204, 150)); hills(d, 198, 6, 16, 4, (80, 176, 112))
    ground(d, 214); shop(im, 150, 214)
    l, ld = layer(); f = int(2 * math.sin(t * 9))
    ld.rectangle([171, 140, 172, 162], fill=(200, 200, 215)); ld.polygon([(173, 140), (190, 145 + f), (173, 151)], fill=RED); stamp(im, l)
    cust = w[3]
    walker(im, t, 18, 62, 0, cust, 'stand')
    if t >= cust:
        yy = int(-8 * (1 - back((t - cust) / .3)))
        l, ld = layer(); ld.rectangle([52, 141 + yy, 72, 157 + yy], fill=WHITE); ld.polygon([(58, 157 + yy), (66, 157 + yy), (62, 162 + yy)], fill=WHITE)
        ld.rectangle([60, 143 + yy, 63, 150 + yy], fill=RED); ld.rectangle([60, 153 + yy, 63, 155 + yy], fill=RED); stamp(im, l, shadow=True)
    tag(im, 22, 70, 194, 122, (255, 232, 170), (120, 74, 40))
    for x in (18, 192):
        l, ld = layer(); ld.rectangle([x, 66, x + 6, 126], fill=(224, 176, 100)); stamp(im, l)
    d = ImageDraw.Draw(im)
    for i, (x, y, r) in enumerate(((34, 134, 3), (186, 128, 2), (112, 133, 2))):
        spark(d, x, y, 1 + int((math.sin(t * 6 + i * 2) + 1) * r / 2), WHITE)
    texts = []
    youT = w[7]
    if t >= youT:
        hop = int(3 * abs(math.sin((t - youT) * 8)))
        tag(im, 160, 220, 184, 232)
        l, ld = layer(); ld.polygon([(167, 132 - hop), (178, 132 - hop), (172, 138 - hop)], fill=YEL); stamp(im, l)
        texts.append(T(862, 1133, 'YOU', 32, YEL, shadow=None))
    bob_items(im, ['coin', 'gem', 'coin'], 1, t)
    dialog(im, t); F.hud(im, ['full'] * 3)
    n1 = 1 + .35 * max(0, 1 - abs(t - w[0] - .1) / .12)
    n2 = 1 + .35 * max(0, 1 - abs(t - w[1] - .1) / .12)
    texts += [T(540, 437, 'NEW', int(104 * n1 // 8 * 8), BLUE, shadow=INK, off=7),
              T(540, 555, 'QUEST!', int(104 * min(n2, 1.2) // 8 * 8), (184, 36, 60), shadow=INK, off=7),
              caption(['A *customer* wants', 'to *book* you.'], w[2:], t, 48)]
    return compose(im, texts)


# ---------- 2 broken link ----------
def _bg2():
    im, d = new()
    bands(d, [(66, 44, 122), (112, 56, 136), (170, 70, 130), (226, 100, 108), (248, 150, 94), (254, 196, 110)], 0, 214)
    d.ellipse([86, 150, 138, 202], fill=(255, 226, 140))
    for yy in (178, 186, 193):
        d.rectangle([80, yy, 144, yy + 1], fill=(254, 188, 110))
    hills(d, 196, 10, 14, 2, (132, 62, 112))
    d.rectangle([0, 214, W, H], fill=(52, 28, 74))
    for i, c in enumerate([(66, 36, 88), (44, 22, 66), (32, 16, 52)]):
        hills(d, 262 + i * 40, 9, 11 + i * 3, i * 2, c)
    ground(d, 214, -2, 70, seed=3); ground(d, 214, 150, W + 2, seed=4)
    return im
bg2 = bg_cache(_bg2)


def s2(t, w, dur):
    im = bg2(); d = ImageDraw.Draw(im)
    brk = w[7]
    wood = (196, 134, 78)
    final = [(71, 214, 3), (80, 217, 3), (89, 222, 3), (142, 215, -3), (133, 220, -3), (101, 232, 4), (116, 221, -4), (108, 208, 4)]
    l, ld = layer()
    if t < brk:
        for i in range(10):
            x = 70 + i * 8; y = 213 + int(6 * math.sin(math.pi * (i + .5) / 10) + .6 * math.sin(t * 5 + i))
            ld.rectangle([x, y, x + 6, y + 3], fill=wood)
    else:
        e = t - brk; p = ease(e / .35)
        for i, (fx, fy, a) in enumerate(final):
            x = 70 + i * 10 if i >= 5 else fx
            sx = (x if i < 5 else [96, 112, 104][i - 5])
            y = 214 + (fy - 214) * p
            if i >= 5:
                y = fy - 12 * (1 - p) + 90 * max(0, e - .55 - .08 * (i - 5)) ** 2 * 2
            ld.polygon([(sx, y), (sx + 8, y + a), (sx + 7, y + a + 3), (sx - 1, y + 3)], fill=wood)
    stamp(im, l)
    if t < brk:
        d.line([(69, 202), (90, 209), (110, 212), (130, 209), (150, 202)], fill=(232, 200, 150))
    else:
        d.line([(69, 202), (80, 212), (94, 224), (96, 233)], fill=(232, 200, 150))
        d.line([(150, 202), (140, 213), (130, 220), (128, 230)], fill=(232, 200, 150))
    for x in (66, 149):
        l, ld = layer(); ld.rectangle([x, 196, x + 3, 214], fill=(150, 96, 60)); stamp(im, l)
    shop(im, 164, 214)
    walker(im, t, -14, 40, 0, w[3], 'shock' if t >= brk else 'stand')
    texts = []
    if t >= brk:
        s = back((t - brk) / .35)
        cx, cy = 108, 113; hw, hh = int(46 * s), int(25 * s)
        if hw > 3:
            tag(im, cx - hw, cy - hh, cx + hw, cy + hh, (255, 244, 214), (160, 40, 60))
        if s > .85:
            d = ImageDraw.Draw(im)
            for x in (70, 146):
                spark(d, x, 96, 1 + int(t * 5) % 3, RED)
            texts += [T(542, 532, '404', 96, (190, 34, 58), shadow=(255, 200, 170)),
                      T(542, 634, 'LINK BROKEN', 32, INK, shadow=None)]
    bob_items(im, ['bone', 'coin', 'phone'], 2, t)
    dialog(im, t)
    texts.append(level_tag(im, 'LEVEL 1', t))
    F.hud(im, ['full', 'full', 'break' if t >= brk + .15 else 'full'])
    texts.append(caption(['Level one: your', '*website*. The', 'link is *broken*.'], w, t))
    return compose(im, texts, *quake(t, brk))


# ---------- 3 cave ----------
def _bg3():
    im, d = new()
    d.rectangle([0, 0, W, H], fill=(26, 20, 52))
    r = random.Random(7)
    for y in range(0, 214, 14):
        off = 10 if (y // 14) % 2 else 0
        for x in range(-20 + off, W, 22):
            d.rectangle([x + 1, y + 1, x + 19, y + 11], fill=r.choice([(40, 32, 76), (46, 36, 84), (36, 30, 70)]))
    return im
bg3 = bg_cache(_bg3)


def s3(t, w, dur):
    im = bg3()
    flick = int(t * 10) % 3
    for tx in (22, 194):
        for rad, c in ((34, (255, 150, 60, 28)), (23, (255, 170, 70, 40)), (13, (255, 200, 90, 62))):
            rad += flick
            g, gd = layer(); gd.ellipse([tx - rad, 142 - rad, tx + rad, 142 + rad], fill=c); im.alpha_composite(g)
    d = ImageDraw.Draw(im)
    for x, h in ((2, 28), (24, 14), (50, 22), (96, 12), (150, 18), (178, 30), (204, 16)):
        d.polygon([(x - 9, 0), (x + 9, 0), (x, h + 14)], fill=(72, 56, 112))
    for tx in (22, 194):
        l, ld = layer(); ld.rectangle([tx - 2, 146, tx + 1, 168], fill=(150, 96, 60))
        top = 130 + flick * 2
        ld.polygon([(tx - 5, 146), (tx - 3, 136), (tx + flick - 1, top), (tx + 4, 138), (tx + 4, 146)], fill=(255, 130, 50))
        ld.polygon([(tx - 2, 146), (tx, 137 + flick), (tx + 2, 146)], fill=YEL); stamp(im, l)
    ground(d, 214, top=(128, 108, 176), top_d=(98, 80, 144), dirt=(66, 48, 98), dirt_d=(48, 34, 76), dirt_l=(88, 66, 126), seed=9)
    prices, services, yikes = w[4], w[6], w[7]
    opened = t >= yikes - .05
    l, ld = layer()
    ld.rectangle([128, 190, 180, 213], fill=(168, 102, 60))
    if opened:
        ld.polygon([(128, 178), (180, 178), (176, 162), (132, 162)], fill=(130, 78, 52))
        ld.rectangle([131, 180, 177, 190], fill=(40, 22, 30)); ld.rectangle([136, 164, 172, 176], fill=(92, 52, 42))
    else:
        ld.polygon([(128, 190), (132, 177), (176, 177), (180, 190)], fill=(130, 78, 52))
    for x in (134, 172):
        ld.rectangle([x, 190, x + 2, 213], fill=YEL)
    ld.rectangle([151, 193, 157, 200], fill=YEL); ld.rectangle([153, 195, 155, 198], fill=INK)
    stamp(im, l, shadow=True)
    texts = []
    if opened:
        d.line([(133, 180), (139, 186)], fill=(170, 170, 190)); d.line([(133, 186), (139, 180)], fill=(170, 170, 190))
        e = t - yikes; p = ease(e / .5)
        mx = int(154 + 18 * p + 4 * math.sin(e * 7)); my = int(180 - 30 * p + 3 * math.sin(e * 11))
        wing = 4 if int(t * 12) % 2 else 1
        l, ld = layer(); ld.polygon([(mx - 6, my - wing + 1), (mx, my - 4), (mx - 1, my + 3)], fill=(200, 196, 220)); ld.polygon([(mx + 6, my - wing + 1), (mx + 1, my - 4), (mx + 1, my + 3)], fill=(200, 196, 220)); stamp(im, l)
    for at, box, a, b in ((prices, (20, 72, 104, 102), (312, 410, 'PRICES'), (312, 468)),
                          (services, (112, 100, 196, 130), (772, 550, 'SERVICES'), (772, 608))):
        if t >= at:
            drop = int(-90 * (1 - back((t - at) / .35)))
            x0, y0, x1, y1 = box
            d = ImageDraw.Draw(im)
            for cx in (x0 + 10, x1 - 10):
                d.line([(cx, 0), (cx, max(0, y0 + drop))], fill=(170, 150, 200))
            if y0 + drop > 0:
                tag(im, x0, y0 + drop, x1, y1 + drop, (255, 236, 190), (110, 70, 40))
                texts += [T(a[0], a[1] + drop * S, a[2], 32, INK, shadow=None),
                          T(b[0], b[1] + drop * S, '???', 40, (190, 34, 58), shadow=None)]
    if opened:
        texts.append(T(770, 700 + int(14 * math.sin(t * 6)), '?', 80, YEL))
    walker(im, t, -14, 66, 0, w[3], 'shock' if opened else 'stand')
    bob_items(im, ['gem', 'key', 'bone'], 3, t)
    dialog(im, t)
    texts.insert(0, level_tag(im, 'LEVEL 2', t))
    F.hud(im, ['full', 'break' if t >= yikes + .1 else 'full', 'empty'])
    texts.append(caption(['Level two: find', 'your *prices* and', '*services*. Yikes.'], w, t))
    return compose(im, texts, *quake(t, yikes, .3, 10))


# ---------- 4 boss ----------
def _bg4():
    im, d = new()
    bands(d, [(52, 10, 36), (82, 14, 44), (118, 22, 50), (160, 38, 50), (204, 66, 48)], 0, 214)
    return im
bg4 = bg_cache(_bg4)


def s4(t, w, dur):
    im = bg4(); cx, cy = 140, 160
    for i in range(0, 360, 20):
        a, b = math.radians(i + t * 14), math.radians(i + 8 + t * 14)
        g, gd = layer(); gd.polygon([(cx, cy), (cx + 260 * math.cos(a), cy + 260 * math.sin(a)), (cx + 260 * math.cos(b), cy + 260 * math.sin(b))], fill=(255, 150, 70, 26)); im.alpha_composite(g)
    d = ImageDraw.Draw(im)
    ground(d, 214, top=(120, 60, 70), top_d=(90, 40, 54), dirt=(60, 28, 44), dirt_d=(42, 18, 32), dirt_l=(86, 40, 56), seed=11)
    fl = int(t * 9) % 2
    for k, x in enumerate((12, 30, 96, 196)):
        u = 4 if (fl + k) % 2 else 0
        d.polygon([(x - 5, 214), (x, 200 + u), (x + 2, 207), (x + 5, 196 + u), (x + 8, 214)], fill=(255, 150, 54))
        d.polygon([(x - 1, 214), (x + 2, 206 + u), (x + 4, 214)], fill=YEL)
    land = .42; vm = w[7]; talk = vm <= t < vm + 1.0
    drop = -200 * (1 - clamp(t / land) ** 2)
    if t > land:
        drop = -abs(2.5 * math.sin((t - land) * 3.4))

    def boss(base):
        l, ld = layer()
        body = (120, 126, 160); bd = (88, 92, 126)
        ld.rectangle([102, 132, 190, 202], fill=body); ld.rectangle([174, 132, 190, 202], fill=bd)
        ld.rectangle([108, 202, 124, 213], fill=bd); ld.rectangle([166, 202, 182, 213], fill=bd)
        up = -5 if talk and int(t * 10) % 2 else 0
        ld.rectangle([100, 114 + up, 192, 125 + up], fill=(54, 56, 88))
        ld.rectangle([96, 114 + up, 116, 134 + up], fill=(54, 56, 88)); ld.rectangle([176, 114 + up, 196, 134 + up], fill=(54, 56, 88))
        ld.polygon([(112, 143), (134, 150), (134, 160), (112, 160)], fill=YEL)
        ld.polygon([(170, 143), (148, 150), (148, 160), (170, 160)], fill=YEL)
        look = int(round(math.sin(t * 2)))
        ld.rectangle([125 + look, 152, 130 + look, 158], fill=INK); ld.rectangle([151 + look, 152, 156 + look, 158], fill=INK)
        low = 193 if (not talk or int(t * 10) % 2) else 182
        ld.rectangle([112, 170, 170, low], fill=(34, 10, 26))
        for x in range(112, 170, 10):
            ld.polygon([(x, 170), (x + 9, 170), (x + 4, 177)], fill=WHITE)
            ld.polygon([(x, low), (x + 9, low), (x + 4, low - 7)], fill=WHITE)
        ld.rectangle([180, 140, 185, 145], fill=RED if int(t * 4) % 2 else (110, 30, 50))
        stamp(base, l, shadow=True)
    shift(boss, im, 0, drop)
    d = ImageDraw.Draw(im)
    texts = []
    call = w[2]
    if call <= t < vm:
        k = int((t - call) * 6) % 3
        for j, rad in enumerate((9, 16, 23)):
            if j <= k:
                d.arc([54 - rad, 190 - rad, 54 + rad, 190 + rad], -40, 40, fill=WHITE, width=2)
    if t >= vm:
        k = int((t - vm) * 8) % 3
        for j, rad in enumerate((9, 16, 23)):
            if j <= k or t > vm + 1:
                d.arc([96 - rad, 140 - rad, 96 + rad, 140 + rad], 150, 230, fill=WHITE, width=2)
        if t > vm + 1 or int((t - vm) * 6) % 2 == 0:
            texts.append(T(374, 570, 'BEEP!', 36, YEL))
    hero(im, 42, 214, 'sad' if t >= vm else 'stand')
    if t >= w[5]:
        yy = int(6 * (1 - back((t - w[5]) / .3)))
        l, ld = layer(); ld.rectangle([22, 136 + yy, 68, 154 + yy], fill=WHITE); ld.polygon([(36, 154 + yy), (46, 154 + yy), (42, 160 + yy)], fill=WHITE); stamp(im, l, shadow=True)
        texts.append(T(228, 727 + yy * S, 'UHH..', 32, INK, shadow=None))
    tag(im, 22, 68, 194, 103, BOX)
    d = ImageDraw.Draw(im)
    fill = int(154 * ease((t - land) / .7))
    d.rectangle([30, 90, 186, 97], fill=(60, 30, 50))
    if fill > 0:
        d.rectangle([31, 91, 31 + fill, 96], fill=RED); d.rectangle([31, 91, 31 + fill, 92], fill=(255, 140, 150))
    bob_items(im, ['bone', 'phone', 'bone'], 4, t)
    dialog(im, t)
    texts += [level_tag(im, 'LEVEL 3', t), T(540, 392, 'BOSS: VOICEMAIL', 40, WHITE, shadow=None)]
    F.hud(im, ['break', 'empty', 'empty'] if t >= vm + .15 else ['full', 'empty', 'empty'])
    texts.append(caption(['Level three: call', 'during work hours.', 'Hello, *voicemail*.'], w, t))
    q = quake(t, land, .45, 18)
    if q == (0, 0):
        q = quake(t, vm, .5, 14)
    return compose(im, texts, *q)


# ---------- 5 game over ----------
def _bg5():
    im, d = new()
    bands(d, [(16, 10, 40), (24, 14, 54), (34, 20, 68), (48, 28, 84)], 0, 214)
    hills(d, 196, 9, 18, 3, (58, 36, 96))
    ground(d, 214, top=(92, 74, 138), top_d=(70, 54, 112), dirt=(46, 30, 74), dirt_d=(32, 20, 56), dirt_l=(64, 44, 100), seed=13)
    return im
bg5 = bg_cache(_bg5)


def s5(t, w, dur):
    im = bg5(); d = ImageDraw.Draw(im)
    r = random.Random(5)
    for i in range(70):
        x, y = r.randint(0, W), r.randint(0, 200); c = r.choice([(255, 255, 255), (150, 140, 210)])
        if (int(t * 5) + i) % 9:
            d.point((x, y), fill=c)
    shop(im, 160, 214, roof=(240, 140, 44))
    go = w[3]
    if t >= go:
        g, gd = layer(); gd.polygon([(166, 194), (177, 194), (150, 214), (126, 214)], fill=(255, 214, 120, 70)); im.alpha_composite(g)
    d = ImageDraw.Draw(im)
    p = clamp((t - go) / (dur - go))
    x = int(34 + 108 * p)
    if t < go:
        hero(im, 34, 214, 'sad')
    else:
        pose = 'walk' if int(t * 8) % 2 else 'stand'
        hero(im, x, 214, pose)
        for k in range(1, 6):
            px = x - 12 - k * 13
            if px > 4:
                d.rectangle([px, 213 if k % 2 else 211, px + 3, (213 if k % 2 else 211) + 1], fill=(180, 170, 220))
    l, ld = layer(); ld.rectangle([170, 156, 173, 161], fill=(150, 96, 60)); stamp(im, l)
    tag(im, 140, 138, 204, 154, (255, 236, 190), (110, 70, 40))
    for i in range(3):
        heart(im, 79 + i * 21, 134, 'empty')
    for y in range(int(t * 12) % 3, 232, 3):
        s, sd = layer(); sd.line([0, y, W, y], fill=(0, 0, 0, 38)); im.alpha_composite(s)
    bob_items(im, ['bone', 'phone', 'key'], 5, t)
    dialog(im, t)
    texts = []
    for k, (txt, y) in enumerate((('GAME', 392), ('OVER', 548))):
        if t >= w[k] - .03:
            yy = y - int(260 * (1 - back((t - w[k] + .03) / .28)))
            texts.append(T(540, yy, txt, 128, (255, 92, 116), shadow=(110, 20, 76), off=12))
    texts.append(T(862, 733, 'RIVAL CO', 32, INK, shadow=None))
    if t >= go and int(t * 2.6) % 2 == 0:
        texts.append(T(270, 790, 'CONTINUE?', 40, YEL))
    texts.append(caption(['*Game over.* They', 'may try *someone*', '*else.*'], w, t))
    return compose(im, texts, *quake(t, w[1], .35, 14))


# ---------- 6 easy mode ----------
def _bg6():
    im, d = new()
    bands(d, [(10, 120, 140), (18, 148, 150), (40, 178, 156), (84, 204, 164), (140, 228, 176)], 0, 214)
    return im
bg6 = bg_cache(_bg6)


def s6(t, w, dur):
    im = bg6()
    for i in range(0, 360, 24):
        a, b = math.radians(i + t * 18), math.radians(i + 10 + t * 18)
        g, gd = layer(); gd.polygon([(136, 140), (136 + 300 * math.cos(a), 140 + 300 * math.sin(a)), (136 + 300 * math.cos(b), 140 + 300 * math.sin(b))], fill=(255, 255, 210, 30)); im.alpha_composite(g)
    d = ImageDraw.Draw(im)
    hills(d, 200, 6, 19, 0, (60, 170, 106)); ground(d, 214, seed=17)
    put, svc, hrs, con, first = w[2], w[3], w[4], w[6], w[7]
    up = int(180 * (1 - ease((t - .1) / .5)))
    texts = []

    def phone(base):
        d = ImageDraw.Draw(base)
        l, ld = layer(); ld.rectangle([84, 68, 190, 224], fill=(38, 42, 70)); ld.rectangle([82, 70, 192, 222], fill=(38, 42, 70)); stamp(base, l, shadow=True)
        d.rectangle([87, 74, 187, 218], fill=GREY); d.rectangle([87, 74, 187, 96], fill=BLUE); d.rectangle([124, 70, 150, 72], fill=(100, 106, 140))
        for k, y in enumerate((111, 126, 141)):
            if t >= svc + k * .17:
                d.rectangle([94, y - 4, 102, y + 4], fill=GREEN); d.line([(96, y), (98, y + 2), (101, y - 2)], fill=WHITE)
        if t >= hrs:
            d.rectangle([93, 153, 181, 171], fill=WHITE, outline=(190, 196, 215))
        if t >= con:
            s = back((t - con) / .3); pressed = first + .1 <= t < first + .3
            hw, hh = int(43 * s), int(13 * s); o = 2 if pressed else 0
            if hw > 3:
                l, ld = layer(); ld.rectangle([137 - hw + o, 193 - hh + o, 137 + hw + o, 193 + hh + o], fill=(20, 106, 74) if pressed else GREEN)
                stamp(base, l, (12, 74, 52), shadow=not pressed)
    d = ImageDraw.Draw(im)
    if t >= first + .12:
        r = random.Random(21); e = t - first - .12
        for _ in range(90):
            vx = r.uniform(-90, 60); vy = r.uniform(-170, -30)
            x = int(137 + vx * e * 1.3); y = int(190 + vy * e + 110 * e * e); c = r.choice([RED, YEL, WHITE, BLUE])
            if 0 <= x < W and 62 < y < 232:
                d.rectangle([x, y, x + 1, y + 2], fill=c)
    shift(phone, im, 0, up)
    cx = 137 * S + 2; yo = up * S
    if up < 12:
        texts.append(T(cx, 425 + yo, 'EXAMPLE SITE', 30, WHITE, shadow=None))
    for k, (name, y) in enumerate((('FENCES', 555), ('GATES', 630), ('REPAIRS', 705))):
        if t >= svc + k * .17:
            texts.append(T(530, y + yo, name, 36, INK, anchor='lm', shadow=None))
    if t >= hrs:
        texts.append(T(cx, 812 + yo, 'OPEN 8 TO 5', 28, INK, shadow=None))
    if t >= con + .12:
        o = 10 if first + .1 <= t < first + .3 else 0
        texts.append(T(cx - 14 + o, 966 + o + yo, 'CONTACT', 48, WHITE, shadow=(12, 74, 52)))
    jy = int(9 * abs(math.sin(t * 6))) if t >= first + .1 else 0
    hero(im, 40, (202 - jy) if t >= first + .1 else 214, 'jump' if t >= first + .1 else 'stand')
    d = ImageDraw.Draw(im)
    for i, (x, y, rr) in enumerate(((20, 108, 4), (62, 126, 3), (200, 90, 3), (30, 80, 2), (204, 170, 4), (66, 90, 2))):
        spark(d, x, y, 1 + int((math.sin(t * 5 + i * 1.7) + 1) * rr / 2), YEL)
    if t >= con + .15:
        p = ease((t - con - .15) / max(.1, first - con - .05))
        x = int(206 - 40 * p); y = int(228 - 31 * p)
        l, ld = layer(); ld.polygon([(x, y), (x, y + 18), (x + 5, y + 14), (x + 9, y + 21), (x + 13, y + 19), (x + 9, y + 12), (x + 15, y + 11)], fill=WHITE); stamp(im, l, shadow=True)
    bob_items(im, ['coin', 'gem', 'key'], 6, t)
    dialog(im, t)
    texts.insert(0, level_tag(im, 'EASY MODE', t, GREEN))
    n = 1 + sum(t >= x for x in (svc, hrs))
    F.hud(im, ['full'] * n + ['empty'] * (3 - n))
    texts.append(caption(['*Easy mode:* put', '*services*, *hours*', 'and *contact* first.'], w, t))
    return compose(im, texts, *quake(t, first + .1, .25, 8))


# ---------- 7 end card ----------
LOGO = Image.open(F.LOGO).convert('RGBA'); LOGO = LOGO.crop(LOGO.getbbox())
LOGO = LOGO.resize((860, int(LOGO.height * 860 / LOGO.width)), Image.LANCZOS)


def s7(t, w, dur):
    big = Image.new('RGB', (W * S, H * S), GREY)

    def put(l):
        u = l.resize((W * S, H * S), Image.NEAREST); big.paste(u, (0, 0), u)
    send = w[6]
    l, d = layer()
    for i, (x, y, r, c) in enumerate(((24, 62, 4, BLUE), (190, 70, 3, GREEN), (174, 52, 2, YEL), (26, 144, 2, GREEN))):
        spark(d, x, y, 1 + int((math.sin(t * 5 + i * 2) + 1) * r / 2), c)
    if t >= send:
        s = back((t - send) / .3); hw, hh = int(74 * s), int(13 * s)
        pulse = 1 if int(t * 3) % 2 and t > send + .5 else 0
        if hw > 3:
            b, bd = layer(); bd.rectangle([108 - hw - pulse, 231 - hh - pulse, 108 + hw + pulse, 231 + hh + pulse], fill=GREEN); stamp(l, b, (12, 74, 52), shadow=True)
    icons = []
    for i, (x, c) in enumerate(((33, BLUE), (74, GREEN), (115, BLUE), (156, GREEN))):
        at = send + .35 + i * .16
        if t >= at:
            dy = int(10 * (1 - back((t - at) / .3)))
            tl, td = layer()
            a, ad = layer(); ad.rectangle([x, 268, x + 27, 295], fill=c); stamp(tl, a, INK, shadow=True)
            td = ImageDraw.Draw(tl)
            if i == 0:
                td.rectangle([38, 274, 55, 290], fill=WHITE); td.rectangle([38, 274, 55, 277], fill=YEL); td.rectangle([41, 281, 52, 282], fill=BLUE); td.rectangle([41, 285, 48, 286], fill=BLUE)
            elif i == 1:
                td.rectangle([79, 275, 96, 290], fill=WHITE); td.rectangle([79, 275, 96, 278], fill=RED)
                for xx in (82, 87, 92):
                    for yy in (281, 286):
                        td.rectangle([xx, yy, xx + 1, yy + 1], fill=GREEN)
            elif i == 2:
                td.rectangle([120, 275, 137, 286], fill=WHITE); td.polygon([(123, 286), (128, 286), (123, 291)], fill=WHITE)
                for xx in (123, 128, 133):
                    td.rectangle([xx, 280, xx + 1, 281], fill=BLUE)
            else:
                td.line([(163, 275), (163, 280), (167, 286), (173, 290), (177, 290)], fill=WHITE, width=3)
                td.rectangle([161, 273, 166, 277], fill=WHITE); td.rectangle([174, 287, 179, 292], fill=WHITE)
            l.alpha_composite(_off(tl, 0, dy))
    put(l)
    g, gd = layer(); ground(gd, 355, 0, W, seed=23); put(g)
    h = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    jy = int(4 * abs(math.sin((t - send) * 6))) if t >= send else 0
    hero(h, 108, 354 - jy, 'jump' if t >= send else 'stand'); put(h)
    ly = 390 - int(500 * (1 - back((t) / .5)))
    big.paste(LOGO, (110, ly), LOGO)
    d = ImageDraw.Draw(big); d.fontmode = '1'
    k = 0
    for i, (line, c) in enumerate((('WANT EASY MODE', INK), ('FOR YOUR', INK), ('BUSINESS?', BLUE))):
        x = 540 - d.textlength(line, font=font(56)) / 2
        for word in line.split(' '):
            if t >= w[k] - .03:
                d.text((x, 780 + i * 96 - (8 if t - w[k] < .07 else 0)), word, font=font(56), fill=c, anchor='lm')
            x += d.textlength(word + ' ', font=font(56)); k += 1
    if t >= send + .12:
        d.text((545, 1162), 'SEND ME A DM', font=font(48), fill=(12, 74, 52), anchor='mm')
        d.text((540, 1157), 'SEND ME A DM', font=font(48), fill=WHITE, anchor='mm')
    return big


SC = [s1, s2, s3, s4, s5, s6, s7]
REL = [[x - CUTS[i] for x in WT[i]] for i in range(7)]


def blocks(img, p, seed):
    """game-style block wipe: p = share of the screen covered"""
    if p <= 0:
        return img
    d = ImageDraw.Draw(img)
    r = random.Random(seed)
    for y in range(0, 1920, 120):
        for x in range(0, 1080, 120):
            thr = .45 * r.random() + .55 * (y / 1920)
            if p * 1.05 > thr:
                d.rectangle([x, y, x + 119, y + 119], fill=(18, 26, 56))
    return img


def frame(n):
    t = n / FPS
    i = max(k for k in range(7) if CUTS[k] <= t + 1e-6)
    dur = CUTS[i + 1] - CUTS[i]
    img = SC[i](t - CUTS[i], REL[i], dur)
    OUT, IN = .13, .15
    if i < 6 and CUTS[i + 1] - t < OUT:
        img = blocks(img, 1 - (CUTS[i + 1] - t) / OUT, i)
    elif i > 0 and t - CUTS[i] < IN:
        img = blocks(img, 1 - (t - CUTS[i]) / IN, i + 40)
    return img


if __name__ == '__main__':
    N = int(round(CUTS[-1] * FPS))
    if sys.argv[1:] and sys.argv[1] == 'test':
        ts = [float(x) for x in sys.argv[2].split(',')]
        cols = 5; tw, th = 324, 576
        sh = Image.new('RGB', (cols * (tw + 10) + 10, ((len(ts) + cols - 1) // cols) * (th + 10) + 10), (200, 200, 205))
        for k, t in enumerate(ts):
            sh.paste(frame(min(N - 1, int(t * FPS))).resize((tw, th), Image.LANCZOS), (10 + (k % cols) * (tw + 10), 10 + (k // cols) * (th + 10)))
        sh.save('/home/claude/pixel/out/test.png')
    else:
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(FPS), '-i', '-',
                              '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17',
                              '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '/home/claude/pixel/out/video.mp4'], stdin=subprocess.PIPE)
        for n in range(N):
            p.stdin.write(frame(n).tobytes())
            if n % 100 == 0:
                print(n, N, flush=True)
        p.stdin.close(); assert p.wait() == 0
        print('done', N)
