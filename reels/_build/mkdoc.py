import re, os
settings = {4:('Custom websites','sunny park, taco truck'),5:('Text reminders','pink salon'),6:('Booking page','suburban lawn'),7:('Third Hand Care','snowy gift shop at night'),8:('Review requests','sunset driveway wash'),9:('Website process','road-trip map'),10:('Social media management','dawn bakery'),11:('AI chat assistant','rainy coffee shop'),12:('Inbox sorting automation','purple night desk'),13:('Ownership + Care','teal evening, house and key'),14:('Website packages','daytime market stalls'),15:('Accessibility help','community center'),16:('Quote tool with photo upload','golden workshop'),17:('Website redesign','retro diner'),18:('AI voice receptionist','yellow tiled kitchen'),19:('Contact form auto-reply','glasshouse florist'),20:('Rebooking texts (opt-in)','dog grooming salon'),21:('Booking deposits','photo studio'),22:('Brand intro','circus tent'),23:('Lead scoring','orange bike shop'),24:('New Year checkup','fireworks rooftop'),25:('Quote follow-up','house painting job'),26:('Delivery times','beach day'),27:('What to send','garage with boxes'),28:('Google profile booking link','street map'),29:('Instant estimate','cleaning job, lavender sky'),30:('AI-built websites','moon and rocket'),31:('What Care does not cover','construction site')}
rows, scripts = [], []
for n,(svc,st) in settings.items():
    s = open(f'out/reel{n}-script.md').read()
    title = s.split('\n')[0].split(': ',1)[1]
    body = s.split('## Voiceover (pause briefly between lines)\n')[1].split('\n\n## Draft')[0].strip()
    cap = s.split('## Draft caption\n')[1].strip()
    assert '—' not in s, n
    assert '#gainesvillefl' in cap and '#thirdhandai' in cap, n
    rows.append(f'| {n} | {title} | {svc} | {st} |')
    scripts.append(f'### Reel {n}: {title}\n{body}\n\nDraft caption:\n> ' + cap.replace('\n\n','\n>\n> ').replace('\n#','\n> #') .replace('\n','\n').strip())
def quote(c): return '\n'.join('> '+l if l else '>' for l in c.split('\n'))
scripts = []
for n in settings:
    s = open(f'out/reel{n}-script.md').read()
    title = s.split('\n')[0].split(': ',1)[1]
    body = s.split('## Voiceover (pause briefly between lines)\n')[1].split('\n\n## Draft')[0].strip()
    cap = s.split('## Draft caption\n')[1].strip()
    scripts.append(f'### Reel {n}: {title}\n{body}\n\nDraft caption:\n{quote(cap)}')
head = '''# Animated Reel batch (started Dec 1, 2026)

Reels 4 to 31, made overnight. Status: frames + voiceover scripts only. Waiting on Tyler's voiceovers. Nothing approved or scheduled. No paid credits used.

## Check before scheduling
- Prices and delivery times in Reels 10, 13, 14, 26 and 31 come from thirdhandai.com. Re-check before posting.
- Reel 18: make sure the Claire voice demo works.
- Reel 30: make sure it matches how you actually work.
- Reel 29: the $ amounts are made-up example numbers, labeled EXAMPLE ESTIMATE.
- Timing: Reel 7 before Christmas; Reel 24 early January.

## Morning steps (same chat if possible; it holds the source in /home/claude/reels)
1. Tyler sends one voiceover per Reel (script lines in order, short pause between lines).
2. Transcribe (faster-whisper) and write src/rN.timing.json: [{"dur": sec, "words": [startSec per word, relative to scene]}]
3. `node shot.js rN --video` (silent mp4), mux voice + quiet code-made music, check, send for approval.
4. Schedule only after approval (Meta Business Suite, auto captions off). Log in social-assets/content-log.md.

Source: lib/engine.js (art, captions, end card), src/rN.js (one file per Reel), shot.js, sheet.py. Style matches Reel 3, except characters have no ears (Tyler's request, Dec 1). Motion rule (Dec 1): the bottom half always moves (characters shift, blink and gesture; each pane has its own passerby, vehicle or floating icons), checked with motion.js. Fictional businesses are labeled EXAMPLE on screen.

## Reels
| # | Title | Service | Setting |
|---|---|---|---|
'''
open('reel-batch-dec.md','w').write(head+'\n'.join(rows)+'\n\n## Scripts\n'+'\n\n'.join(scripts)+'\n')
print(len(rows))
