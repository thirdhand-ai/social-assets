// Reel 24: midnight fireworks over the rooftops. New Year website checkup.
const burst = (x, y, col, T, off) => { const p = ((T * .55 + off) % 1), R = 30 + p * 190; return [...Array(14)].map((_, i) => { const a = i * Math.PI * 2 / 14; return line(`M${x + Math.cos(a) * R * .6} ${y + Math.sin(a) * R * .6 + p * p * 50} L${x + Math.cos(a) * R} ${y + Math.sin(a) * R + p * p * 60}`, col, 9, `opacity="${1 - p}"`); }).join(''); };
const world = (c, o = {}) => {
  const { mood = 'smile', arm = 'phone' } = o;
  let s = sky([[0, '#070B2A'], [.7, '#231A55'], [1, '#4A2C73']]) + stars(40, c.T, 900, 9);
  s += burst(170, 220, GOLD, c.T, .1) + burst(920, 330, '#FF6FA5', c.T, .45) + burst(560, 130, '#6FE3FF', c.T, .75) + burst(130, 900, '#7CF0A8', c.T, .6) + burst(950, 960, GOLD, c.T, .25);
  s += skyline(1530, '#141A44', '#FFD980');
  s += r(-10, 1690, 1100, 240, '#3A2E5C', 0, O) + r(-10, 1665, 1100, 34, '#6B5A99', 6, O);
  for (let i = 0; i < 10; i++) s += circ(60 + i * 108, 1530 + Math.sin(i * 1.3) * 14, 13, (Math.floor(c.T * 3) + i) % 2 ? GOLD : '#FF6FA5', O5);
  s += person(220, 1850, 1.25, { shirt: '#2F8F83', style: 'short', hair: '#14100E', skin: '#8D5A3B', mood, arm, T: c.T });
  return s + example(890, 1860);
};
const check_ = (c, n, head, big, note, col) => pop(card(130, 270, 820, 630, { head: `CHECK ${n} OF 4`, hc: col, inner: t(540, 520, head, 96, INK, { max: 740 }) + big + t(540, 840, note, 44, MUTE, { max: 740 }) }), ap(c.s, 0), 540, 585);
window.REEL = { n: 24, title: 'New year website check', service: 'Third Hand Care: yearly checkup',
  caption: 'Save this for January. Four quick checks: hours, prices, contact form, phone view.\nWould rather not do it yourself? Send me a DM.\n\n#newyear #websitetips #smallbusinesstips #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'New year. When did you last *check* your *website?*', art: c => world(c) + pop(card(190, 300, 700, 500, { head: 'JANUARY', hc: '#7C4DCC', inner: t(540, 630, '4', 240, INK) + t(540, 735, 'quick checks', 52, MUTE) }), ap(c.s, .1), 540, 550) },
    { say: 'One. Are your *hours* and *holidays* right?', art: c => world(c) + check_(c, 1, 'Hours', pop(circ(540, 665, 90, '#E3F6EC', O5) + line('M540 665 V610 M540 665 L585 690', INK, 13), ap(c.s, .5), 540, 665), 'Holiday closures too', BLUE) },
    { say: 'Two. Do your *prices* and *services* still match?', art: c => world(c) + check_(c, 2, 'Prices', pop(circ(540, 665, 90, '#FFF3CF', O5) + t(540, 705, '$', 120, INK), ap(c.s, .5), 540, 665), 'Remove what you stopped offering', GREEN) },
    { say: 'Three. Send a test through your *contact form.*', art: c => world(c) + check_(c, 3, 'Contact form', pop(r(430, 600, 220, 140, '#E3F2FD', 16, O5) + line('M436 608 L540 685 L644 608', INK, 7), ap(c.s, .5), 540, 665), 'Did it actually arrive?', '#A9501F') },
    { say: 'Four. Open it on your *phone* and tap *every button.*', art: c => world(c) + check_(c, 4, 'Phone view', pop(r(480, 580, 120, 190, '#8FC1FF', 22, O) + circ(540, 745, 10, INK), ap(c.s, .4), 540, 665) + finger(600, 680, .8, (c.s % .8) < .3), 'Links, menu, call button', '#B03A5B') },
    { say: 'Rather hand that off? Send me a *DM.*', art: c => endCard(c, { bg: '#231A55', dark: true, head: 'Start the year updated', accent: '#B5651D' }) },
  ] };
