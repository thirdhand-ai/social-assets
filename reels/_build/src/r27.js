// Reel 27: cozy teal-walled garage full of boxes. Content collection: what to send.
const box = (x, y, w, h, label) => r(x, y, w, h, '#D9A25F', 10, O) + r(x + w / 2 - 22, y, 44, h * .3, '#F2D6A0', 3, O5) + (label ? r(x + 24, y + h * .48, w - 48, 58, WHITE, 8, O5) + t(x + w / 2, y + h * .48 + 42, label, 34, INK, { max: w - 70 }) : '');
const world = (c, o = {}) => {
  const { mood = 'smile', arm = 'hold' } = o;
  let s = sky([[0, '#1D5C63'], [1, '#3E8F8A']]);
  s += `<g transform="translate(0 165)">` + r(40, 1150, 1000, 24, '#C98E4B', 10, O) + [90, 250, 840].map((x, i) => box(x, 1060 - (i % 2) * 20, 130, 90 + (i % 2) * 20)).join('') + circ(560, 1090, 55, '#E9EEF2', O) + line(`M560 1090 V1055 M560 1090 L585 1105`, INK, 7) + `</g>`;
  s += r(-10, 1690, 1100, 240, '#9C7A5B', 0, O) + box(520, 1520, 240, 190, 'Photos') + box(780, 1560, 250, 150, 'Prices') + box(660, 1370, 220, 150, 'Hours');
  s += person(260, 1840, 1.25, { shirt: '#F2B441', style: 'bun', hair: '#14100E', skin: '#8D5A3B', mood, arm, T: c.T });
  return s + example(900, 1855);
};
const need = (c, n, head, items, col) => pop(card(110, 230, 860, 690, { head: `${n}. ${head}`, hc: col, hs: 50, hh: 120, inner: items.map((x, i) => tick(220, 460 + i * 150, x, ap(c.s, .35 + i * .5), { size: 54, max: 650, f: col })).join('') }), ap(c.s, 0), 540, 575);
window.REEL = { n: 27, title: 'What do I need to send?', service: 'Website process: content collection',
  caption: 'You don\'t need everything perfect to get started.\nPhotos, services and prices, hours and contact info are a great start. Send me a DM.\n\n#websitedesign #smallbusinesswebsite #smallbusinesstips #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'Want a new website but not sure what to *send?*', art: c => world(c, { mood: 'flat' }) + pop(card(190, 300, 700, 500, { head: 'PACKING LIST', hc: '#A9501F', inner: t(540, 640, '4', 240, INK) + t(540, 740, 'things to gather', 52, MUTE) }), ap(c.s, .1), 540, 550) },
    { say: 'One. *Photos* of your work, your space, or your *team.*', art: c => world(c) + need(c, 1, 'PHOTOS', ['Your work', 'Your space', 'You or your team'], BLUE) },
    { say: 'Two. Your *services,* and *prices* if you share them.', art: c => world(c) + need(c, 2, 'SERVICES', ['What you offer', 'Prices, if you share them', 'What to ask about'], GREEN) },
    { say: 'Three. *Hours,* phone, email, and the *area* you cover.', art: c => world(c) + need(c, 3, 'THE BASICS', ['Hours', 'Phone and email', 'Area you cover'], '#7C4DCC') },
    { say: 'Four. Your *logo* and *colors,* if you have them.', art: c => world(c, { arm: 'wave' }) + need(c, 4, 'BRAND', ['Logo file', 'Colors you use', 'Sites you like'], '#B03A5B') },
    { say: 'Ready to start *packing?* Send me a *DM.*', art: c => endCard(c, { bg: '#1D5C63', dark: true, head: 'Bring what you have', accent: '#B5651D' }) },
  ] };
