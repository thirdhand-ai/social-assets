// Reel 13: teal evening, one house with the lights on, giant keys. Website ownership.
const key = (x, y, s = 1, f = '#FFC93C', rot = 0) => at(x, y, s, `<g>${circ(0, 0, 80, f, O)}${circ(0, 0, 32, '#12565C', O)}${path('M76 -22 H300 V22 H276 V66 H236 V22 H204 V52 H166 V22 H76 Z', f, O)}</g>`, rot);
const world = (c, o = {}) => {
  const { mood = 'smile', arm = 'down' } = o;
  let s = sky([[0, '#08343C'], [.55, '#12767A'], [.78, '#F2A968']]) + stars(24, c.T, 520, 5) + moon(150, 170, 50) + hills(1380, '#0F5A60', 120, -60) + hills(1480, '#0C474D', 70, 120);
  s += house(650, 1690, 1.15, '#FFE9C2', '#C25545', '#26304F') + tree(120, 1700, 1.2, '#2E8266', c.T) + tree(1030, 1700, .8, '#2E8266', c.T);
  s += r(-10, 1690, 1100, 240, '#1C6B4F', 0, O) + path('M600 1690 H700 L820 1920 H480 Z', '#D9C9A8', O5);
  s += person(290, 1810, 1.18, { shirt: '#B03A5B', style: 'bun', skin: '#C68C62', mood, arm, T: c.T });
  return s + example(890, 1860);
};
const owns = (c, rowsx, title, hc) => pop(card(110, 240, 860, 660, { head: title, hc, inner: rowsx.map(([x, d], i) => tick(220, 430 + i * 130, x, ap(c.s, d), { size: 52, max: 640 })).join('') }), ap(c.s, 0), 540, 570);
window.REEL = { n: 13, title: 'Whose website is it?', service: 'Ownership and Third Hand Care',
  caption: 'Before anyone builds your website, ask who owns it.\nWith Third Hand AI, the finished site is yours after final payment. Send me a DM.\n\n#websitetips #smallbusinessowner #floridabusiness #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'Before you pay for a *website,* ask one thing. Who *owns* it?', art: c => world(c, { mood: 'flat' }) + pop(card(150, 250, 780, 620, { head: 'ASK THIS', inner: key(450, 520, 1, '#FFC93C', -18 + Math.sin(c.T * 2) * 4) + t(540, 790, 'Who owns it?', 74, INK) }), ap(c.s, .1), 540, 560) },
    { say: 'With me, the *finished website* is *yours* after *final payment.*', art: c => world(c, { arm: 'up' }) + pop(pill(540, 330, 'After final payment', { f: WHITE, size: 52, w: 720, h: 120 }), ap(c.s, 1.6), 540, 330) + pop(key(430, 620, 1.35, '#FFC93C', -14), ap(c.s, .3), 560, 620) + pop(pill(540, 850, 'It\'s yours', { f: GOLD, size: 62, w: 520, h: 130 }), ap(c.s, .9), 540, 850) },
    { say: 'Payment is simple. *Half* up front, *half* on *delivery.*', art: c => world(c) + [['50%', 'Deposit', BLUE, 90], ['50%', 'On delivery', GREEN, 555]].map(([a, b, col, x], i) => slide(card(x, 340, 435, 470, { head: i ? 'LATER' : 'FIRST', hc: col, hs: 50, inner: t(x + 217, 640, a, 140, INK) + t(x + 217, 730, b, 46, MUTE, { max: 390 }) }), ap(c.s, .6 + i * 1.0), i ? 700 : -700)).join('') },
    { say: 'After your included months, *Care* is *seventy-five* a month.', art: c => world(c) + pop(card(150, 260, 780, 640, { head: 'THIRD HAND CARE', hc: GREEN, inner: t(540, 600, '$75', 220, INK) + t(540, 690, 'per month', 56, MUTE) + t(540, 780, 'after the included months', 42, '#A9501F', { max: 700 }) }), ap(c.s, 0), 540, 580) },
    { say: 'It covers *hosting* and *small updates,* and you can *cancel* it.', art: c => world(c, { arm: 'wave' }) + owns(c, [['Hosting and SSL', .3], ['Minor text updates', .8], ['Image replacements', 1.3], ['Cancel anytime, no fee', 2.1]], 'GOOD TO KNOW', GREEN) },
    { say: 'Got *questions* before you start? Send me a *DM.*', art: c => endCard(c, { bg: '#12565C', dark: true, head: 'Clear from day one', accent: '#B5651D' }) + pop(key(450, 1660, .8, '#FFC93C', -10), ap(c.s, 1), 560, 1660) },
  ] };
