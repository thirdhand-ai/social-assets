import math, random
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter

W, H, S = 216, 384, 5
LOGO = '/home/claude/thirdhand-ai/social-assets/tools/logos/logo-color.png'
FONT = '/home/claude/pixel/press-start-2p.ttf'

INK = (22, 18, 40)
WHITE = (255, 255, 255)
BLUE = (42, 115, 217)
GREEN = (26, 132, 92)
MINT = (126, 240, 170)
YEL = (255, 214, 74)
RED = (232, 62, 84)
SKIN = (233, 176, 132)
SKIN_D = (200, 136, 100)
BOX = (18, 26, 56)
GREY = (244, 243, 241)


def font(n):
    return ImageFont.truetype(FONT, n)


# ---------- pixel helpers (low res) ----------
def new():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    return im, ImageDraw.Draw(im)


def layer():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def stamp(base, lay, col=INK, shadow=False):
    """paste a layer with a 1px outline around it"""
    a = lay.getchannel('A').point(lambda v: 255 if v > 127 else 0)
    grown = a.filter(ImageFilter.MaxFilter(3))
    if shadow:
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        sh.paste((0, 0, 0, 70), (2, 3), grown)
        base.alpha_composite(sh)
    o = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    o.paste(col + (255,), (0, 0), grown)
    base.alpha_composite(o)
    base.alpha_composite(lay)


def bands(d, cols, y0, y1):
    """banded sky with checker dithering between bands"""
    n = len(cols)
    h = (y1 - y0) / n
    for i, c in enumerate(cols):
        a, b = int(y0 + i * h), int(y0 + (i + 1) * h)
        d.rectangle([0, a, W, b], fill=c)
    for i in range(1, n):
        a = int(y0 + i * h)
        for k, step in ((-1, 2), (-3, 4), (-5, 8)):
            for x in range((k % 2), W, step):
                d.point((x, a + k), fill=cols[i])


def cloud(base, x, y, s=1.0, col=WHITE, shade=(198, 226, 250)):
    l, d = layer()
    for dx, dy, r in ((0, 4, 6), (9, 0, 9), (20, 3, 7), (28, 6, 4)):
        r = int(r * s)
        d.ellipse([x + dx * s - r, y + dy * s - r, x + dx * s + r, y + dy * s + r], fill=col)
    d.rectangle([x - 4 * s, y + 6 * s, x + 30 * s, y + 10 * s], fill=shade)
    base.alpha_composite(l)


def hills(d, y, amp, per, phase, col, bottom=H):
    for x in range(0, W, 2):
        yy = int(y + amp * math.sin(x / per + phase) + amp * .4 * math.sin(x / (per * .37) + phase * 2))
        d.rectangle([x, yy, x + 1, bottom], fill=col)


def ground(d, y, x0=0, x1=W, top=(86, 196, 92), top_d=(52, 150, 78), dirt=(150, 92, 62), dirt_d=(116, 68, 52), dirt_l=(180, 120, 78), seed=1, bottom=H):
    r = random.Random(seed)
    d.rectangle([x0, y, x1, bottom], fill=dirt)
    for ty in range(y + 8, bottom, 12):
        off = 8 if (ty // 12) % 2 else 0
        for tx in range(x0 - 16 + off, x1, 16):
            if r.random() < .75:
                a = max(x0, tx + r.randint(0, 6)); b = ty + r.randint(0, 5)
                w = r.randint(3, 7)
                if a + w < x1:
                    d.rectangle([a, b, a + w, b + 2], fill=dirt_d)
                    d.line([a, b - 1, a + w - 1, b - 1], fill=dirt_l)
    d.rectangle([x0, y, x1, y + 5], fill=top)
    d.line([x0, y, x1, y], fill=INK)
    for x in range(x0, x1, 4):
        d.rectangle([x, y + 6, min(x + 1, x1), y + 7 + (x // 4) % 3], fill=top)
        d.point((x + 2, y + 5), fill=top_d)
    for x in range(x0 + 3, x1, 11):
        d.line([x, y + 1, x, y + 2], fill=top_d)


def heart(base, x, y, state='full'):
    rows = ['.XX...XX.', 'XXXX.XXXX', 'XXXXXXXXX', 'XXXXXXXXX', '.XXXXXXX.', '..XXXXX..', '...XXX...', '....X....']
    l, d = layer()
    col = RED if state != 'empty' else (74, 66, 96)
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == 'X':
                shift = 0
                if state == 'break' and i + (j % 2) >= 5:
                    shift = 3
                d.point((x + i + shift, y + j + (2 if shift else 0)), fill=col)
    if state == 'full':
        d.point((x + 2, y + 1), fill=WHITE); d.point((x + 1, y + 2), fill=WHITE)
    stamp(base, l)


def hud(base, states):
    l, d = layer()
    d.rectangle([138, 45, 200, 60], fill=BOX)
    stamp(base, l, WHITE)
    for i, s in enumerate(states):
        heart(base, 143 + i * 19, 49, s)


def tag(base, x0, y0, x1, y1, fill=BOX, edge=WHITE):
    l, d = layer()
    d.rectangle([x0 + 1, y0, x1 - 1, y1], fill=fill)
    d.rectangle([x0, y0 + 1, x1, y1 - 1], fill=fill)
    stamp(base, l, edge)


def dialog(base):
    d = ImageDraw.Draw(base)
    d.rectangle([9, 241, 204, 299], fill=(0, 0, 0, 90))
    l, ld = layer()
    ld.rectangle([8, 238, 200, 295], fill=BOX)
    ld.rectangle([10, 240, 198, 293], outline=(92, 116, 190))
    stamp(base, l, WHITE)
    d.polygon([(184, 285), (192, 285), (188, 289)], fill=MINT)


def hero(base, x, y, pose='stand', flip=False, shirt=BLUE):
    """original character, about 26x44, no ears. x,y = feet centre"""
    l, d = layer()
    pants = (58, 62, 110); shoe = (240, 240, 244); hair = (74, 44, 40)
    # legs
    if pose in ('walk',):
        d.polygon([(x - 6, y - 15), (x - 1, y - 15), (x - 7, y - 3), (x - 12, y - 3)], fill=pants)
        d.polygon([(x + 1, y - 15), (x + 6, y - 15), (x + 11, y - 3), (x + 6, y - 3)], fill=pants)
        d.rectangle([x - 14, y - 3, x - 7, y], fill=shoe); d.rectangle([x + 6, y - 3, x + 14, y], fill=shoe)
    elif pose == 'jump':
        d.polygon([(x - 6, y - 15), (x - 1, y - 15), (x - 5, y - 8), (x - 11, y - 6)], fill=pants)
        d.polygon([(x + 1, y - 15), (x + 6, y - 15), (x + 11, y - 6), (x + 5, y - 8)], fill=pants)
        d.rectangle([x - 13, y - 7, x - 7, y - 3], fill=shoe); d.rectangle([x + 7, y - 7, x + 13, y - 3], fill=shoe)
    else:
        d.rectangle([x - 6, y - 15, x - 2, y - 3], fill=pants); d.rectangle([x + 2, y - 15, x + 6, y - 3], fill=pants)
        d.rectangle([x - 8, y - 3, x - 2, y], fill=shoe); d.rectangle([x + 2, y - 3, x + 8, y], fill=shoe)
    # body
    d.rectangle([x - 7, y - 28, x + 7, y - 14], fill=shirt)
    d.rectangle([x + 3, y - 28, x + 7, y - 14], fill=tuple(int(c * .78) for c in shirt))
    d.rectangle([x - 2, y - 29, x + 2, y - 27], fill=SKIN_D)
    # head
    d.rectangle([x - 8, y - 44, x + 8, y - 30], fill=SKIN)
    d.rectangle([x - 7, y - 30, x + 7, y - 29], fill=SKIN)
    d.rectangle([x - 8, y - 47, x + 8, y - 41], fill=hair)
    d.rectangle([x - 6, y - 49, x + 5, y - 47], fill=hair)
    d.rectangle([x - 8, y - 41, x - 7, y - 38], fill=hair)
    d.rectangle([x + 2, y - 41, x + 8, y - 40], fill=hair)
    ex = 2
    if pose == 'shock':
        for sx in (-4, 3):
            d.rectangle([x + sx + ex - 1, y - 39, x + sx + ex + 1, y - 35], fill=WHITE)
            d.rectangle([x + sx + ex, y - 37, x + sx + ex, y - 36], fill=INK)
        d.rectangle([x, y - 33, x + 3, y - 30], fill=INK)
    elif pose == 'jump':
        for sx in (-4, 3):
            d.line([x + sx + ex - 1, y - 36, x + sx + ex, y - 38], fill=INK)
            d.line([x + sx + ex, y - 38, x + sx + ex + 1, y - 36], fill=INK)
        d.rectangle([x - 1, y - 34, x + 5, y - 33], fill=INK); d.rectangle([x, y - 32, x + 4, y - 31], fill=(200, 60, 70))
    else:
        for sx in (-4, 3):
            d.rectangle([x + sx + ex, y - 38, x + sx + ex + 1, y - 36], fill=INK)
        if pose == 'sad':
            d.line([x, y - 32, x + 4, y - 32], fill=INK); d.point((x - 1, y - 31), fill=INK); d.point((x + 5, y - 31), fill=INK)
        else:
            d.line([x, y - 32, x + 4, y - 32], fill=INK); d.point((x - 1, y - 33), fill=INK); d.point((x + 5, y - 33), fill=INK)
    d.point((x - 3, y - 34), fill=(236, 130, 120)); d.point((x + 7, y - 34), fill=(236, 130, 120))
    # arms
    def arm(pts, hand):
        d.line(pts, fill=shirt, width=4)
        d.rectangle([hand[0] - 2, hand[1] - 2, hand[0] + 1, hand[1] + 1], fill=SKIN)
    if pose == 'jump':
        arm([(x - 7, y - 26), (x - 13, y - 35)], (x - 13, y - 37))
        arm([(x + 7, y - 26), (x + 13, y - 35)], (x + 14, y - 37))
    elif pose == 'shock':
        arm([(x - 7, y - 26), (x - 14, y - 28)], (x - 15, y - 29))
        arm([(x + 7, y - 26), (x + 14, y - 28)], (x + 15, y - 29))
    elif pose == 'sad':
        arm([(x - 8, y - 26), (x - 10, y - 17)], (x - 10, y - 16))
        arm([(x + 8, y - 26), (x + 10, y - 17)], (x + 11, y - 16))
    else:
        arm([(x - 8, y - 26), (x - 11, y - 18)], (x - 11, y - 17))
        arm([(x + 7, y - 24), (x + 13, y - 24)], (x + 14, y - 24))
        d.rectangle([x + 12, y - 33, x + 18, y - 22], fill=(40, 44, 66))
        d.rectangle([x + 13, y - 31, x + 17, y - 25], fill=(130, 220, 255))
        d.rectangle([x + 11, y - 25, x + 13, y - 22], fill=SKIN)
    if flip:
        box = (x - 24, y - 56, x + 24, y + 4)
        crop = l.crop(box).transpose(Image.FLIP_LEFT_RIGHT)
        l, _ = layer(); l.paste(crop, box[:2])
    stamp(base, l, shadow=False)


def shop(base, x, y, roof=GREEN, wall=(255, 236, 196)):
    l, d = layer()
    d.rectangle([x, y - 38, x + 44, y], fill=wall)
    d.rectangle([x + 32, y - 38, x + 44, y], fill=(232, 204, 160))
    d.polygon([(x - 4, y - 38), (x + 6, y - 52), (x + 38, y - 52), (x + 48, y - 38)], fill=roof)
    for i in range(6):
        d.rectangle([x - 2 + i * 8, y - 38, x + 2 + i * 8, y - 33], fill=WHITE if i % 2 else roof)
    d.rectangle([x + 6, y - 20, x + 17, y], fill=(120, 74, 56))
    d.point((x + 15, y - 10), fill=YEL)
    d.rectangle([x + 23, y - 26, x + 38, y - 12], fill=(140, 214, 255))
    d.line([x + 30, y - 26, x + 30, y - 12], fill=INK); d.line([x + 23, y - 19, x + 38, y - 19], fill=INK)
    stamp(base, l)


def spark(d, x, y, r, col):
    d.line([x - r, y, x + r, y], fill=col); d.line([x, y - r, x, y + r], fill=col)
    d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=col)


def buried(base, kinds, seed=1):
    spots = [(30, 320), (82, 348), (132, 316), (178, 344), (46, 368), (150, 372)]
    r = random.Random(seed)
    for n, (x, y) in enumerate(spots):
        x += r.randint(-6, 6); y += r.randint(-3, 3)
        k = kinds[n % len(kinds)]
        l, d = layer()
        if k == 'coin':
            d.ellipse([x - 5, y - 6, x + 5, y + 6], fill=YEL); d.rectangle([x - 1, y - 3, x, y + 3], fill=(196, 140, 40))
        elif k == 'gem':
            d.polygon([(x - 7, y - 2), (x - 3, y - 6), (x + 3, y - 6), (x + 7, y - 2), (x, y + 7)], fill=(90, 214, 240))
            d.polygon([(x - 3, y - 6), (x, y - 2), (x - 7, y - 2)], fill=(200, 246, 255))
        elif k == 'bone':
            d.line([(x - 6, y + 3), (x + 6, y - 3)], fill=(236, 228, 206), width=3)
            for ex, ey in ((-7, 2), (-6, 5), (6, -5), (7, -2)):
                d.ellipse([x + ex - 2, y + ey - 2, x + ex + 2, y + ey + 2], fill=(236, 228, 206))
        elif k == 'key':
            d.ellipse([x - 9, y - 4, x - 1, y + 4], fill=YEL); d.rectangle([x - 6, y - 1, x - 4, y + 1], fill=INK)
            d.rectangle([x - 1, y - 1, x + 9, y + 1], fill=YEL); d.rectangle([x + 5, y + 2, x + 6, y + 4], fill=YEL); d.rectangle([x + 8, y + 2, x + 9, y + 4], fill=YEL)
        elif k == 'phone':
            d.rectangle([x - 4, y - 7, x + 4, y + 7], fill=(60, 66, 96)); d.rectangle([x - 2, y - 5, x + 2, y + 3], fill=(130, 220, 255))
        stamp(base, l)


# ---------- hi-res text ----------
def finish(base, texts, name):
    big = base.convert('RGB').resize((W * S, H * S), Image.NEAREST)
    d = ImageDraw.Draw(big)
    d.fontmode = '1'
    for fn in texts:
        fn(big, d)
    big.save(f'/home/claude/pixel/out/{name}.png')
    return big


def T(x, y, s, size=40, col=WHITE, anchor='mm', shadow=INK, off=None, stroke=0):
    def f(img, d):
        o = off if off is not None else max(4, size // 10)
        if shadow:
            d.text((x + o, y + o), s, font=font(size), fill=shadow, anchor=anchor, stroke_width=stroke, stroke_fill=shadow)
        d.text((x, y), s, font=font(size), fill=col, anchor=anchor, stroke_width=stroke, stroke_fill=INK)
    return f


def caption(lines, size=44):
    """lines: list of lines, words wrapped in *stars* are highlighted"""
    def f(img, d):
        fo = font(size)
        lh = int(size * 1.62)
        cy = 266 * S + 2
        top = cy - lh * (len(lines) - 1) / 2
        hi = False
        for i, line in enumerate(lines):
            plain = line.replace('*', '')
            wdt = d.textlength(plain, font=fo)
            x = 104 * S - wdt / 2
            assert wdt <= 186 * S, (plain, wdt)
            for j, part in enumerate(line.split('*')):
                if j:
                    hi = not hi
                if part:
                    d.text((x, top + i * lh), part, font=fo, fill=MINT if hi else WHITE, anchor='lm')
                    x += d.textlength(part, font=fo)
    return f


def level_tag(base, text, fill=BOX):
    w = int(font(40).getlength(text) / S) + 12
    tag(base, 12, 45, 12 + w, 60, fill)
    return T((12 + w / 2) * S + 2, 53 * S + 2, text, 40, YEL, shadow=None)


# ---------- scenes ----------
def s1():
    im, d = new()
    bands(d, [(58, 150, 236), (82, 172, 244), (112, 194, 250), (152, 216, 252), (196, 236, 253)], 0, 215)
    cloud(im, 18, 150, .9); cloud(im, 150, 130, 1.0); cloud(im, 172, 24, .7)
    hills(d, 184, 8, 21, 1.2, (116, 204, 150)); hills(d, 198, 6, 16, 4, (80, 176, 112))
    ground(d, 214)
    shop(im, 150, 214)
    # flag
    l, ld = layer(); ld.rectangle([171, 140, 172, 162], fill=(200, 200, 215)); ld.polygon([(173, 140), (190, 145), (173, 151)], fill=RED); stamp(im, l)
    hero(im, 62, 214, 'stand')
    l, ld = layer(); ld.rectangle([52, 141, 72, 157], fill=WHITE); ld.polygon([(58, 157), (66, 157), (62, 162)], fill=WHITE)
    ld.rectangle([60, 143, 63, 150], fill=RED); ld.rectangle([60, 153, 63, 155], fill=RED); stamp(im, l, shadow=True)
    # title scroll
    tag(im, 22, 70, 194, 122, (255, 232, 170), (120, 74, 40))
    for x in (18, 192):
        l, ld = layer(); ld.rectangle([x, 66, x + 6, 126], fill=(224, 176, 100)); stamp(im, l)
    for x, y, r in ((34, 134, 3), (186, 128, 2), (112, 133, 2)):
        spark(d, x, y, r, WHITE)
    tag(im, 160, 220, 184, 232)
    buried(im, ['coin', 'gem', 'coin'], 1)
    dialog(im)
    hud(im, ['full'] * 3)
    return finish(im, [
        T(540, 437, 'NEW', 104, BLUE, shadow=INK, off=7),
        T(540, 555, 'QUEST!', 104, (184, 36, 60), shadow=INK, off=7),
        T(862, 1133, 'YOU', 32, YEL, shadow=None),
        caption(['A *customer* wants', 'to *book* you.'], 48)], 'f1')


def s2():
    im, d = new()
    bands(d, [(66, 44, 122), (112, 56, 136), (170, 70, 130), (226, 100, 108), (248, 150, 94), (254, 196, 110)], 0, 214)
    d.ellipse([86, 150, 138, 202], fill=(255, 226, 140))
    for yy in (178, 186, 193):
        d.rectangle([80, yy, 144, yy + 1], fill=(254, 188, 110))
    hills(d, 196, 10, 14, 2, (132, 62, 112))
    # chasm
    d.rectangle([0, 214, W, H], fill=(52, 28, 74))
    for i, c in enumerate([(66, 36, 88), (44, 22, 66), (32, 16, 52)]):
        hills(d, 262 + i * 40, 9, 11 + i * 3, i * 2, c)
    ground(d, 214, -2, 70, seed=3)
    ground(d, 214, 150, W + 2, seed=4)
    # broken bridge
    l, ld = layer()
    wood = (196, 134, 78)
    for i, (x, y) in enumerate([(71, 214), (80, 217), (89, 222)]):
        ld.polygon([(x, y), (x + 7, y + 2), (x + 6, y + 5), (x - 1, y + 3)], fill=wood)
    for x, y in [(142, 215), (133, 220)]:
        ld.polygon([(x, y + 2), (x + 7, y), (x + 8, y + 3), (x + 1, y + 5)], fill=wood)
    for x, y, a in [(101, 232, 1), (116, 221, -1), (108, 208, 1)]:
        ld.polygon([(x, y), (x + 8, y + 4 * a), (x + 7, y + 4 * a + 3), (x - 1, y + 3)], fill=wood)
    stamp(im, l)
    d.line([(69, 202), (80, 212), (94, 224), (96, 233)], fill=(232, 200, 150))
    d.line([(150, 202), (140, 213), (130, 220), (128, 230)], fill=(232, 200, 150))
    for x in (66, 149):
        l, ld = layer(); ld.rectangle([x, 196, x + 3, 214], fill=(150, 96, 60)); stamp(im, l)
    shop(im, 164, 214)
    hero(im, 40, 214, 'shock')
    # sign
    l, ld = layer()
    ld.rectangle([106, 128, 109, 175], fill=(0, 0, 0, 0)); stamp(im, l)
    tag(im, 62, 88, 154, 138, (255, 244, 214), (160, 40, 60))
    for x in (70, 146):
        spark(d, x, 96, 2, (232, 62, 84))
    buried(im, ['bone', 'coin', 'phone'], 2)
    dialog(im)
    lv = level_tag(im, 'LEVEL 1')
    hud(im, ['full', 'full', 'break'])
    return finish(im, [lv,
        T(542, 532, '404', 96, (190, 34, 58), shadow=(255, 200, 170)),
        T(542, 634, 'LINK BROKEN', 32, INK, shadow=None),
        caption(['Level one: your', '*website*. The', 'link is *broken*.'])], 'f2')


def s3():
    im, d = new()
    d.rectangle([0, 0, W, H], fill=(26, 20, 52))
    r = random.Random(7)
    for y in range(0, 214, 14):
        off = 10 if (y // 14) % 2 else 0
        for x in range(-20 + off, W, 22):
            c = r.choice([(40, 32, 76), (46, 36, 84), (36, 30, 70)])
            d.rectangle([x + 1, y + 1, x + 19, y + 11], fill=c)
    # torch glow
    for tx in (22, 194):
        for rad, c in ((34, (255, 150, 60, 28)), (23, (255, 170, 70, 40)), (13, (255, 200, 90, 62))):
            g, gd = layer(); gd.ellipse([tx - rad, 142 - rad, tx + rad, 142 + rad], fill=c); im.alpha_composite(g)
    d = ImageDraw.Draw(im)
    for x, h in ((2, 28), (24, 14), (50, 22), (96, 12), (150, 18), (178, 30), (204, 16)):
        d.polygon([(x - 9, 0), (x + 9, 0), (x, h + 14)], fill=(72, 56, 112))
    for tx in (22, 194):
        l, ld = layer(); ld.rectangle([tx - 2, 146, tx + 1, 168], fill=(150, 96, 60))
        ld.polygon([(tx - 5, 146), (tx - 3, 136), (tx, 130), (tx + 4, 138), (tx + 4, 146)], fill=(255, 130, 50))
        ld.polygon([(tx - 2, 146), (tx, 137), (tx + 2, 146)], fill=YEL); stamp(im, l)
    ground(d, 214, top=(128, 108, 176), top_d=(98, 80, 144), dirt=(66, 48, 98), dirt_d=(48, 34, 76), dirt_l=(88, 66, 126), seed=9)
    # empty chest
    l, ld = layer()
    ld.polygon([(128, 178), (180, 178), (176, 162), (132, 162)], fill=(130, 78, 52))
    ld.rectangle([128, 190, 180, 213], fill=(168, 102, 60))
    ld.rectangle([131, 180, 177, 190], fill=(40, 22, 30))
    ld.rectangle([136, 164, 172, 176], fill=(92, 52, 42))
    for x in (134, 172):
        ld.rectangle([x, 190, x + 2, 213], fill=YEL)
    ld.rectangle([151, 193, 157, 200], fill=YEL); ld.rectangle([153, 195, 155, 198], fill=INK)
    stamp(im, l, shadow=True)
    d.line([(133, 180), (139, 186)], fill=(170, 170, 190)); d.line([(133, 186), (139, 180)], fill=(170, 170, 190))
    # moth
    l, ld = layer(); ld.polygon([(166, 150), (172, 146), (171, 153)], fill=(200, 196, 220)); ld.polygon([(178, 150), (173, 146), (173, 153)], fill=(200, 196, 220)); stamp(im, l)
    # signs
    tag(im, 20, 72, 104, 102, (255, 236, 190), (110, 70, 40))
    tag(im, 112, 100, 196, 130, (255, 236, 190), (110, 70, 40))
    hero(im, 66, 214, 'shock')
    buried(im, ['gem', 'key', 'bone'], 3)
    dialog(im)
    lv = level_tag(im, 'LEVEL 2')
    hud(im, ['full', 'break', 'empty'])
    return finish(im, [lv,
        T(312, 410, 'PRICES', 32, INK, shadow=None), T(312, 468, '???', 40, (190, 34, 58), shadow=None),
        T(772, 550, 'SERVICES', 32, INK, shadow=None), T(772, 608, '???', 40, (190, 34, 58), shadow=None),
        T(770, 700, '?', 80, YEL),
        caption(['Level two: find', 'your *prices* and', '*services*. Yikes.'])], 'f3')


def s4():
    im, d = new()
    bands(d, [(52, 10, 36), (82, 14, 44), (118, 22, 50), (160, 38, 50), (204, 66, 48)], 0, 214)
    cx, cy = 140, 160
    for i in range(0, 360, 20):
        a, b = math.radians(i), math.radians(i + 8)
        g, gd = layer(); gd.polygon([(cx, cy), (cx + 260 * math.cos(a), cy + 260 * math.sin(a)), (cx + 260 * math.cos(b), cy + 260 * math.sin(b))], fill=(255, 150, 70, 26)); im.alpha_composite(g)
    d = ImageDraw.Draw(im)
    ground(d, 214, top=(120, 60, 70), top_d=(90, 40, 54), dirt=(60, 28, 44), dirt_d=(42, 18, 32), dirt_l=(86, 40, 56), seed=11)
    for x in (12, 30, 96, 196):
        d.polygon([(x - 5, 214), (x, 200), (x + 2, 207), (x + 5, 196), (x + 8, 214)], fill=(255, 150, 54))
        d.polygon([(x - 1, 214), (x + 2, 206), (x + 4, 214)], fill=YEL)
    # boss: answering machine monster
    l, ld = layer()
    body = (120, 126, 160); body_d = (88, 92, 126)
    ld.rectangle([102, 132, 190, 202], fill=body); ld.rectangle([174, 132, 190, 202], fill=body_d)
    ld.rectangle([108, 202, 124, 213], fill=body_d); ld.rectangle([166, 202, 182, 213], fill=body_d)
    # handset
    ld.rectangle([100, 114, 192, 125], fill=(54, 56, 88))
    ld.rectangle([96, 114, 116, 134], fill=(54, 56, 88)); ld.rectangle([176, 114, 196, 134], fill=(54, 56, 88))
    # eyes
    ld.polygon([(112, 143), (134, 150), (134, 160), (112, 160)], fill=YEL)
    ld.polygon([(170, 143), (148, 150), (148, 160), (170, 160)], fill=YEL)
    ld.rectangle([125, 152, 130, 158], fill=INK); ld.rectangle([151, 152, 156, 158], fill=INK)
    # mouth
    ld.rectangle([112, 170, 170, 193], fill=(34, 10, 26))
    for x in range(112, 170, 10):
        ld.polygon([(x, 170), (x + 9, 170), (x + 4, 177)], fill=WHITE)
        ld.polygon([(x, 193), (x + 9, 193), (x + 4, 186)], fill=WHITE)
    ld.rectangle([180, 140, 185, 145], fill=RED)
    stamp(im, l, shadow=True)
    for rad in (9, 16, 23):
        d.arc([96 - rad, 140 - rad, 96 + rad, 140 + rad], 150, 230, fill=WHITE, width=2)
    hero(im, 42, 214, 'sad')
    # speech
    l, ld = layer(); ld.rectangle([22, 136, 68, 154], fill=WHITE); ld.polygon([(36, 154), (46, 154), (42, 160)], fill=WHITE); stamp(im, l, shadow=True)
    # boss bar
    tag(im, 22, 68, 194, 103, BOX)
    d.rectangle([30, 90, 186, 97], fill=(60, 30, 50)); d.rectangle([31, 91, 185, 96], fill=RED); d.rectangle([31, 91, 185, 92], fill=(255, 140, 150))
    buried(im, ['bone', 'phone', 'bone'], 4)
    dialog(im)
    lv = level_tag(im, 'LEVEL 3')
    hud(im, ['break', 'empty', 'empty'])
    return finish(im, [lv,
        T(540, 392, 'BOSS: VOICEMAIL', 40, WHITE, shadow=None),
        T(228, 727, 'UHH..', 32, INK, shadow=None),
        T(374, 570, 'BEEP!', 36, YEL),
        caption(['Level three: call', 'during work hours.', 'Hello, *voicemail*.'])], 'f4')


def s5():
    im, d = new()
    bands(d, [(16, 10, 40), (24, 14, 54), (34, 20, 68), (48, 28, 84)], 0, 214)
    r = random.Random(5)
    for _ in range(70):
        x, y = r.randint(0, W), r.randint(0, 200)
        d.point((x, y), fill=r.choice([(255, 255, 255), (150, 140, 210)]))
    hills(d, 196, 9, 18, 3, (58, 36, 96))
    ground(d, 214, top=(92, 74, 138), top_d=(70, 54, 112), dirt=(46, 30, 74), dirt_d=(32, 20, 56), dirt_l=(64, 44, 100), seed=13)
    shop(im, 160, 214, roof=(240, 140, 44))
    g, gd = layer(); gd.polygon([(166, 194), (177, 194), (150, 214), (126, 214)], fill=(255, 214, 120, 70)); im.alpha_composite(g)
    d = ImageDraw.Draw(im)
    hero(im, 98, 214, 'walk')
    for x, y in ((74, 211), (64, 213), (52, 211), (40, 213)):
        d.rectangle([x, y, x + 3, y + 1], fill=(180, 170, 220))
    tag(im, 140, 138, 204, 154, (255, 236, 190), (110, 70, 40))
    l, ld = layer(); ld.rectangle([170, 156, 173, 161], fill=(150, 96, 60)); stamp(im, l)
    for i in range(3):
        heart(im, 79 + i * 21, 134, 'empty')
    for y in range(0, 232, 3):
        s, sd = layer(); sd.line([0, y, W, y], fill=(0, 0, 0, 38)); im.alpha_composite(s)
    buried(im, ['bone', 'phone', 'key'], 5)
    dialog(im)
    return finish(im, [
        T(540, 392, 'GAME', 128, (255, 92, 116), shadow=(110, 20, 76), off=12),
        T(540, 548, 'OVER', 128, (255, 92, 116), shadow=(110, 20, 76), off=12),
        T(862, 733, 'RIVAL CO', 32, INK, shadow=None),
        T(270, 790, 'CONTINUE?', 40, YEL),
        caption(['*Game over.* They', 'may try *someone*', '*else.*'])], 'f5')


def s6():
    im, d = new()
    bands(d, [(10, 120, 140), (18, 148, 150), (40, 178, 156), (84, 204, 164), (140, 228, 176)], 0, 214)
    for i in range(0, 360, 24):
        a, b = math.radians(i), math.radians(i + 10)
        g, gd = layer(); gd.polygon([(136, 140), (136 + 300 * math.cos(a), 140 + 300 * math.sin(a)), (136 + 300 * math.cos(b), 140 + 300 * math.sin(b))], fill=(255, 255, 210, 30)); im.alpha_composite(g)
    d = ImageDraw.Draw(im)
    hills(d, 200, 6, 19, 0, (60, 170, 106))
    ground(d, 214, seed=17)
    # giant phone
    l, ld = layer()
    ld.rectangle([84, 68, 190, 224], fill=(38, 42, 70)); ld.rectangle([82, 70, 192, 222], fill=(38, 42, 70))
    stamp(im, l, shadow=True)
    d.rectangle([87, 74, 187, 218], fill=GREY)
    d.rectangle([87, 74, 187, 96], fill=BLUE)
    d.rectangle([124, 70, 150, 72], fill=(100, 106, 140))
    for y in (111, 126, 141):
        d.rectangle([94, y - 4, 102, y + 4], fill=GREEN)
        d.line([(96, y), (98, y + 2), (101, y - 2)], fill=WHITE)
    d.rectangle([93, 153, 181, 171], fill=WHITE, outline=(190, 196, 215))
    l, ld = layer(); ld.rectangle([94, 180, 180, 206], fill=GREEN); stamp(im, l, (12, 74, 52), shadow=True)
    hero(im, 40, 202, 'jump')
    for x, y, rr in ((20, 108, 4), (62, 126, 3), (200, 90, 3), (30, 80, 2), (204, 170, 4), (66, 90, 2)):
        spark(d, x, y, rr, YEL)
    r = random.Random(21)
    for _ in range(46):
        x, y = r.randint(2, 80), r.randint(66, 200)
        if not (22 < x < 58 and y > 145):
            d.rectangle([x, y, x + 1, y + 2], fill=r.choice([RED, YEL, WHITE, BLUE]))
    # cursor tap
    l, ld = layer(); ld.polygon([(166, 197), (166, 215), (171, 211), (175, 218), (179, 216), (175, 209), (181, 208)], fill=WHITE); stamp(im, l, shadow=True)
    buried(im, ['coin', 'gem', 'key'], 6)
    dialog(im)
    lv = level_tag(im, 'EASY MODE', GREEN)
    # keep tag text bright on green
    hud(im, ['full'] * 3)
    cx = 137 * S + 2
    return finish(im, [lv,
        T(cx, 425, 'EXAMPLE SITE', 30, WHITE, shadow=None),
        T(530, 555, 'FENCES', 36, INK, anchor='lm', shadow=None),
        T(530, 630, 'GATES', 36, INK, anchor='lm', shadow=None),
        T(530, 705, 'REPAIRS', 36, INK, anchor='lm', shadow=None),
        T(cx, 812, 'OPEN 8 TO 5', 28, INK, shadow=None),
        T(cx - 14, 966, 'CONTACT', 48, WHITE, shadow=(12, 74, 52)),
        caption(['*Easy mode:* put', '*services*, *hours*', 'and *contact* first.'])], 'f6')


def s7():
    big = Image.new('RGB', (W * S, H * S), GREY)

    def px(draw_fn):
        l, d = layer(); draw_fn(l, d)
        u = l.resize((W * S, H * S), Image.NEAREST)
        big.paste(u, (0, 0), u)

    def art(l, d):
        for x, y, r, c in ((24, 62, 4, BLUE), (190, 70, 3, GREEN), (174, 52, 2, YEL), (26, 144, 2, GREEN)):
            spark(d, x, y, r, c)
        # button
        b, bd = layer(); bd.rectangle([34, 218, 182, 244], fill=GREEN); stamp(l, b, (12, 74, 52), shadow=True)
        # icon row: browser, calendar, chat, phone

        def tile(x, col):
            t, td = layer(); td.rectangle([x, 268, x + 27, 295], fill=col); stamp(l, t, INK, shadow=True)
        for x, c in ((33, BLUE), (74, GREEN), (115, BLUE), (156, GREEN)):
            tile(x, c)
        d.rectangle([38, 274, 55, 290], fill=WHITE); d.rectangle([38, 274, 55, 277], fill=YEL); d.rectangle([41, 281, 52, 282], fill=BLUE); d.rectangle([41, 285, 48, 286], fill=BLUE)
        d.rectangle([79, 275, 96, 290], fill=WHITE); d.rectangle([79, 275, 96, 278], fill=RED)
        for xx in (82, 87, 92):
            for yy in (281, 286):
                d.rectangle([xx, yy, xx + 1, yy + 1], fill=GREEN)
        d.rectangle([120, 275, 137, 286], fill=WHITE); d.polygon([(123, 286), (128, 286), (123, 291)], fill=WHITE)
        for xx in (123, 128, 133):
            d.rectangle([xx, 280, xx + 1, 281], fill=BLUE)
        d.line([(163, 275), (163, 280), (167, 286), (173, 290), (177, 290)], fill=WHITE, width=3)
        d.rectangle([161, 273, 166, 277], fill=WHITE); d.rectangle([174, 287, 179, 292], fill=WHITE)
    px(art)
    hero_l = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    hero(hero_l, 108, 354, 'jump')
    u = hero_l.resize((W * S, H * S), Image.NEAREST)
    big.paste(u, (0, 0), u)
    gl, gd = layer(); ground(gd, 355, 0, W, seed=23); big.paste(gl.resize((W * S, H * S), Image.NEAREST), (0, 0), gl.resize((W * S, H * S), Image.NEAREST))
    big.paste(u, (0, 0), u)
    logo = Image.open(LOGO).convert('RGBA'); logo = logo.crop(logo.getbbox())
    lw = 860; logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
    big.paste(logo, ((1080 - lw) // 2, 390), logo)
    d = ImageDraw.Draw(big); d.fontmode = '1'
    for i, (t, c) in enumerate((('WANT EASY MODE', INK), ('FOR YOUR', INK), ('BUSINESS?', BLUE))):
        d.text((540, 780 + i * 96), t, font=font(56), fill=c, anchor='mm')
    d.text((545, 1162), 'SEND ME A DM', font=font(48), fill=(12, 74, 52), anchor='mm')
    d.text((540, 1157), 'SEND ME A DM', font=font(48), fill=WHITE, anchor='mm')
    big.save('/home/claude/pixel/out/f7.png')
    return big


if __name__ == '__main__':
    import os
    os.makedirs('/home/claude/pixel/out', exist_ok=True)
    fr = [s1(), s2(), s3(), s4(), s5(), s6(), s7()]
    tw, th, g = 360, 640, 16
    sheet = Image.new('RGB', (4 * tw + 5 * g, 2 * th + 3 * g), (200, 200, 205))
    for i, f in enumerate(fr):
        sheet.paste(f.resize((tw, th), Image.LANCZOS), (g + (i % 4) * (tw + g), g + (i // 4) * (th + g)))
    sheet.save('/home/claude/pixel/out/sheet.png')
    print('ok')
