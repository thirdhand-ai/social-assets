"""python3 sheet.py <slug> : one phone-readable frames sheet (frame + line to say) and a script .md"""
import json, sys, textwrap
from PIL import Image, ImageDraw, ImageFont
slug = sys.argv[1]; d = f'out/{slug}'; m = json.load(open(f'{d}/lines.json'))
def font(s, b=True):
    return ImageFont.truetype('/home/claude/reels/lib/m800.ttf' if b else '/home/claude/reels/lib/m600.ttf', s)
n = len(m['scenes']); cols = 3; rows = (n + cols - 1) // cols
fw, fh, th, g = 432, 768, 200, 28
W = cols * fw + (cols + 1) * g; H = 150 + rows * (fh + th) + g
im = Image.new('RGB', (W, H), '#F4F3F1'); dr = ImageDraw.Draw(im)
total = sum(s['dur'] for s in m['scenes'])
dr.text((g, 28), f"Reel {m['n']}: {m['title']}", font=font(44), fill='#17243F')
dr.text((g, 92), f"{m['service']}  |  about {total:.0f} sec  |  {n} scenes", font=font(28, False), fill='#4A5470')
for i, s in enumerate(m['scenes']):
    x = g + (i % cols) * (fw + g); y = 150 + (i // cols) * (fh + th)
    im.paste(Image.open(f'{d}/f{i+1}.jpg').resize((fw, fh), Image.LANCZOS), (x, y))
    text = f"{i+1}. " + s['say'].replace('*', '')
    words, lines, cur = text.split(), [], ''
    f = font(25, False)
    for w in words:
        if dr.textlength((cur + ' ' + w).strip(), font=f) > fw: lines.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    lines.append(cur)
    for j, l in enumerate(lines[:6]): dr.text((x, y + fh + 10 + j * 31), l, font=f, fill='#17243F')
im.save(f"out/reel{m['n']}-frames.jpg", quality=88)
md = [f"# Reel {m['n']}: {m['title']}", f"{m['service']} | about {total:.0f} sec", '', '## Voiceover (pause briefly between lines)']
md += [f"{i+1}. {s['say'].replace('*','')}" for i, s in enumerate(m['scenes'])]
md += ['', '## Draft caption', m['caption'], '']
open(f"out/reel{m['n']}-script.md", 'w').write('\n'.join(md))
print(f"out/reel{m['n']}-frames.jpg", im.size)
