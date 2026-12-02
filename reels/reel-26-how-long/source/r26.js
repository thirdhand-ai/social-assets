// Reel 26: beach day. Website timelines per package (from /services).
const world = (c, o = {}) => {
  const { mood = 'smile', arm = 'down' } = o;
  let s = sky([[0, '#2FB4D8'], [.55, '#A6E3EE'], [.72, '#FFE9C7']]) + sun(890, 190, 74, '#FFD34D') + cloud(220 + c.T * 6, 190, .95) + cloud(700 - c.T * 5, 930, .7);
  s += r(-10, 1360, 1100, 340, '#1F8FB5', 0, O);
  for (let j = 0; j < 4; j++) { let d = `M-80 ${1420 + j * 68}`; for (let i = 0; i < 9; i++) d += ' q35 -24 70 0 t70 0'; s += `<g transform="translate(${Math.sin(c.T * 1.5 + j) * 30} 0)">` + line(d, '#8FD6E8', 8) + `</g>`; }
  s += path('M-10 1650 Q540 1590 1090 1670 V1930 H-10 Z', '#F5D79B', O);
  s += line('M860 1840 L790 1380', '#8A5A36', 16) + path('M590 1450 Q760 1220 990 1390 Q920 1370 870 1410 Q800 1370 740 1425 Q670 1390 590 1450 Z', '#E8486F', O);
  s += path('M430 1850 H560 L535 1770 H455 Z', '#E0B060', O5) + r(468, 1725, 54, 48, '#E0B060', 4, O5) + line('M495 1725 V1680', INK, 5) + path('M495 1680 L545 1695 L495 1710 Z', BLUE, O5);
  s += person(230, 1840, 1.25, { shirt: '#F28C38', pants: '#2F6FB0', style: 'long', hair: '#3A2418', skin: '#C68C62', mood, arm, T: c.T });
  return s + example(900, 1890);
};
const plan = (c, name, time, pages, col, n) => pop(card(110, 230, 860, 690, { head: name, hc: col, hs: 56, hh: 124, inner: t(540, 440, 'about', 44, MUTE) + t(540, 570, time, 150, INK, { max: 760 }) + t(540, 650, 'delivery', 48, MUTE) + [0, 1, 2, 3].map(i => { const on = i < n && ap(c.s, .5 + i * .3, .2) > .5; return r(180 + i * 190, 700, 160, 80, on ? col : GREY, 20, O5) + t(260 + i * 190, 754, 'Wk ' + (i + 1), 34, on ? WHITE : MUTE); }).join('') + t(540, 865, pages, 46, INK) }), ap(c.s, .05), 540, 575);
window.REEL = { n: 26, title: 'How long does a website take?', service: 'Website packages: delivery times',
  caption: 'Starter is about 2 weeks, Growth about 2 to 3, Premium about 3 to 4.\nHave a date in mind? Send me a DM.\n\n#websitedesign #smallbusinesswebsite #smallbusinesstips #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'How *long* does a new *website* take?', art: c => world(c) + pop(card(190, 300, 700, 500, { head: 'TIMELINE', hc: '#1F8FB5', inner: t(540, 620, '? weeks', 140, INK, { max: 620 }) + t(540, 735, 'Depends on the package', 46, MUTE, { max: 620 }) }), ap(c.s, .1), 540, 550) },
    { say: '*Starter,* up to three pages, is about *two weeks.*', art: c => world(c) + plan(c, 'STARTER', '2 weeks', 'Up to 3 pages', BLUE, 2) },
    { say: '*Growth,* up to six pages, is about *two to three weeks.*', art: c => world(c) + plan(c, 'GROWTH', '2–3 weeks', 'Up to 6 pages', GREEN, 3) },
    { say: '*Premium,* up to ten pages, is about *three to four.*', art: c => world(c) + plan(c, 'PREMIUM', '3–4 weeks', 'Up to 10 pages', '#7C4DCC', 4) },
    { say: 'In a *hurry?* There\'s a *rush* option too.', art: c => world(c, { arm: 'wave' }) + pop(card(150, 300, 780, 520, { head: 'RUSH DELIVERY', hc: '#D9542E', inner: t(540, 540, 'from', 50, MUTE) + t(540, 690, '$200', 170, INK) + t(540, 765, 'add-on', 48, MUTE) }), ap(c.s, .1), 540, 560) },
    { say: 'Have a *date* in mind? Send me a *DM.*', art: c => endCard(c, { bg: '#FFF0CF', head: 'Plan your launch', accent: '#1F7FA5' }) },
  ] };
