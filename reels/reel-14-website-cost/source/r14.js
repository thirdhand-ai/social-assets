// Reel 14: bright market stalls. What a website costs (starting prices from /services).
const stall = (x, base, col, label, items) => { let s = r(x, base - 330, 20, 330, '#8A5A36', 6, O5) + r(x + 290, base - 330, 20, 330, '#8A5A36', 6, O5) + path(`M${x - 24} ${base - 330} L${x + 20} ${base - 420} H${x + 290} L${x + 334} ${base - 330} Z`, col, O) + awning(x - 24, base - 330, 358, col, 7, 74) + r(x - 6, base - 130, 322, 130, '#C98E66', 12, O) + r(x + 30, base - 104, 250, 76, NAVY, 14) + t(x + 155, base - 52, label, 38, WHITE, { max: 230 }); for (let i = 0; i < items; i++) s += r(x + 52 + (i % 3) * 78, base - 190 - Math.floor(i / 3) * 70, 60, 58, ['#F28C38', '#2F8F83', '#7C66D9'][i % 3], 12, O5); return s; };
const world = (c) => { let s = sky([[0, '#6BB8F0'], [.6, '#CFEBFA'], [.8, '#FFF3D6']]) + cloud(150 + c.T * 8, 170, .9) + cloud(900 - c.T * 6, 900, .7) + skyline(1440, '#A9CBE3', 'rgba(255,255,255,.55)');
  for (let i = 0; i < 12; i++) s += path(`M${i * 96} ${1180 + Math.sin(i * .6) * 16} h80 l-40 66 Z`, ['#E8486F', GOLD, GREEN, BLUE][i % 4], O5);
  s += stall(40, 1700, BLUE, 'STARTER', 1) + stall(385, 1700, GREEN, 'GROWTH', 3) + stall(730, 1700, '#7C4DCC', 'PREMIUM', 6) + r(-10, 1700, 1100, 230, '#D9C3A0', 0, O);
  s += person(lerp(120, 880, (Math.sin(c.T * .35 - 1) + 1) / 2), 1840, 1.0, { shirt: '#E8486F', style: 'long', hair: '#7A3E1D', skin: '#E9B994', walk: c.T, face: Math.cos(c.T * .35 - 1) > 0 ? 1 : -1 });
  return s; };
const pkg = (c, name, price, col, list, foot) => pop(card(110, 220, 860, 700, { head: name, hc: col, hs: 56, hh: 124, inner: t(540, 395, 'starting at', 40, MUTE) + t(540, 550, price, 170, INK) + list.map((x, i) => tick(270, 645 + i * 90, x, ap(c.s, .6 + i * .4), { size: 46, max: 560, f: col })).join('') + (foot || '') }), ap(c.s, .05), 540, 570);
window.REEL = { n: 14, title: 'What does a website cost?', service: 'Website packages (starting prices)',
  caption: 'Nobody should have to book a sales call just to hear a price.\nPackages start at $500, $900 and $1,500. Send me a DM and I\'ll help you pick.\n\n#websitecost #smallbusinesswebsite #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'What does a *website* actually *cost?* Here are my *starting prices.*', art: c => world(c) + pop(card(150, 300, 780, 500, { head: 'PRICE CHECK', inner: t(540, 640, '$ ?', 200, INK) + t(540, 740, 'Three packages', 46, MUTE) }), ap(c.s, .1), 540, 550) },
    { say: '*Starter* begins at *five hundred* for up to *three pages.*', art: c => world(c) + pkg(c, 'STARTER', '$500', BLUE, ['Up to 3 pages', '1 revision round']) },
    { say: '*Growth* begins at *nine hundred* for up to *six pages.*', art: c => world(c) + pkg(c, 'GROWTH', '$900', GREEN, ['Up to 6 pages', '2 revision rounds']) },
    { say: '*Premium* begins at *fifteen hundred* for up to *ten pages.*', art: c => world(c) + pkg(c, 'PREMIUM', '$1,500', '#7C4DCC', ['Up to 10 pages', '3 revision rounds']) },
    { say: 'Every package includes some *Third Hand Care* to *start.*', art: c => world(c) + [['Starter', '1 month', BLUE], ['Growth', '3 months', GREEN], ['Premium', '6 months', '#7C4DCC']].map(([a, b, col], i) => slide(card(130, 240 + i * 230, 820, 190, { body: col, inner: t(200, 358 + i * 230, a, 62, WHITE, { a: 'start' }) + pill(750, 335 + i * 230, b, { f: WHITE, size: 50, w: 340, h: 110 }) }), ap(c.s, .25 + i * .55), 900)).join('') },
    { say: 'Not sure which *fits?* Send me a *DM.*', art: c => endCard(c, { bg: '#E3F3FD', head: 'Pick what you need', accent: BLUE }) },
  ] };
