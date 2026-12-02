// Reel 20: aqua dog grooming salon with bubbles. Rebooking nudge texts (opt-in).
const dog = (x, y, s, shaggy, T) => at(x, y, s, `<g transform="rotate(${Math.sin(T * 7) * 18} -95 -90)">` + line('M-95 -90 Q-150 -110 -140 -165', INK, 34) + line('M-95 -90 Q-150 -110 -140 -165', '#D99A5B', 22) + `</g>`
  + [-70, -35, 40, 75].map(lx => r(lx, -60, 28, 62, '#D99A5B', 12, O5)).join('') + ell(0, -88, 112, 62, '#D99A5B', O)
  + circ(100, -165, 66, '#D99A5B', O) + ell(150, -142, 42, 30, '#F3D2A8', O5) + circ(182, -150, 13, INK) + circ(116, -182, 8, INK) + ell(55, -165, 24, 50, '#9C6232', O5 + ' transform="rotate(14 55 -165)"')
  + (shaggy ? [[-90,-110],[-55,-140],[-10,-152],[35,-140],[75,-225],[115,-232],[148,-205],[-80,-55],[0,-35],[60,-45],[30,-95],[-40,-90]].map(([a, b]) => circ(a, b, 30, '#B97F4E', O5)).join('') + path('M96 -200 q24 -14 46 4', 'none', `stroke="${'#B97F4E'}" stroke-width="22" stroke-linecap="round"`) : path('M-18 -128 L8 -104 L34 -128 L22 -92 L-6 -92 Z', '#E8486F', O5)));
const bubbles = T => { let s = ''; for (let i = 0; i < 16; i++) { const y = 1900 - ((T * 70 + i * 137) % 1900), x = (i * 263) % 1060 + Math.sin(T * 2 + i) * 18; s += circ(x, y, 14 + (i % 4) * 8, 'rgba(255,255,255,.28)', 'stroke="#FFFFFF" stroke-width="3"'); } return s; };
const world = (c, o = {}) => {
  const { shaggy = false, mood = 'smile', arm = 'hold' } = o;
  let s = sky([[0, '#35B6C4'], [.65, '#A8E4E6'], [1, '#E9FBF8']]) + bubbles(c.T);
  s += r(560, 1170, 420, 90, NAVY, 24, O) + t(770, 1230, 'SUDS & PAWS', 44, WHITE, { max: 380 });
  s += r(-10, 1690, 1100, 240, '#F2B8C6', 0, O) + line('M180 1696 L90 1920 M420 1696 L390 1920 M660 1696 L690 1920 M900 1696 L990 1920', '#E597AC', 6);
  s += r(520, 1600, 480, 52, '#7C66D9', 20, O) + r(580, 1652, 34, 150, '#5B49A8', 6, O) + r(900, 1652, 34, 150, '#5B49A8', 6, O);
  s += dog(730, 1600, 1.15, shaggy, c.T) + person(240, 1830, 1.25, { shirt: '#FF8A5B', style: 'long', hair: '#7A3E1D', skin: '#E9B994', mood, arm, apron: '#1F6F6B', T: c.T });
  return s + example(880, 1860, 'EXAMPLE GROOMER');
};
const weeks = c => { let g = ''; for (let i = 0; i < 12; i++) { const x = 175 + (i % 4) * 190, y = 395 + Math.floor(i / 4) * 150, on = ap(c.s, .3 + i * .17, .15) > .5; g += r(x, y, 160, 120, on ? '#FDE3E7' : GREY, 24, O5) + t(x + 80, y + 76, 'Wk ' + (i + 1), 36, INK) + (on ? cross(x + 138, y + 20, .6) : ''); } return g; };
window.REEL = { n: 20, title: 'Weren\'t we due?', service: 'Text reminders: rebooking nudge (opt-in)',
  caption: 'Happy client, great haircut, then twelve weeks of nothing.\nFor customers who opted in, an automatic text can nudge them to book the next visit. Send me a DM.\n\n#doggroomer #petgrooming #rebooking #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'Great visit. Happy customer. *"We\'ll be back!"*', art: c => world(c) + slide(bubble(250, 400, 620, ['We\'ll be back!'], { size: 68, side: 'r' }), ap(c.s, .7), 900) + pop(check(540, 720, 2.6), ap(c.s, 1.5), 540, 720) },
    { say: 'Then *weeks* go by, and nobody *books.*', art: c => world(c, { shaggy: ap(c.s, 1.2) > .5, mood: 'flat' }) + pop(card(130, 260, 820, 640, { head: 'NEXT VISIT?', hc: '#A62F3B', inner: weeks(c) }), ap(c.s, 0), 540, 580) },
    { say: 'A *rebooking text* can nudge them when it\'s *time.*', art: c => world(c, { shaggy: true }) + pop(phone(270, 190, 540, 750, t(254, 120, 'Messages', 46, INK) + rise(r(30, 180, 448, 300, '#E3F2FD', 38) + ['Hi Sam! Biscuit', 'may be due for a', 'groom. Want to', 'pick a time?'].map((l, i) => t(254, 250 + i * 62, l, 40, INK, { wt: 700, max: 410 })).join(''), ap(c.s, .6), 50) + pop(pill(254, 560, 'Pick a time', { f: BLUE, ink: WHITE, size: 38, w: 400, h: 96 }), ap(c.s, 1.5), 254, 560)), ap(c.s, 0), 540, 565) },
    { say: 'It only goes to people who *said yes* to those *texts.*', art: c => world(c, { shaggy: true }) + pop(card(110, 280, 860, 580, { head: 'OPT-IN FIRST', hc: GREEN, inner: rise(r(170, 450, 740, 150, GREY, 32) + check(255, 525, 1.4) + t(590, 542, 'Yes, text me offers', 48, INK, { max: 530 }), ap(c.s, .4), 40) + rise(t(540, 700, 'They can reply STOP', 50, INK) + t(540, 770, 'any time', 50, MUTE), ap(c.s, 1.4), 40) }), ap(c.s, 0), 540, 570) },
    { say: 'They tap, pick a time, and your *calendar* fills back in.', art: c => world(c, { arm: 'up' }) + pop(card(110, 280, 860, 580, { head: 'BOOKED', hc: GREEN, inner: t(540, 530, 'Biscuit', 96, INK) + t(540, 630, 'Saturday, 10:00 AM', 58, MUTE) + pop(pill(540, 750, 'On your calendar', { f: GOLD, size: 48, w: 560 }), ap(c.s, 1.2), 540, 750) }), ap(c.s, 0), 540, 570) },
    { say: 'Want customers nudged *back?* Send me a *DM.*', art: c => endCard(c, { bg: '#DDF5F3', head: 'Bring them back', accent: '#1F6F6B' }) },
  ] };
