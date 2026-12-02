// Reel 15: community center, soft indigo/peach. Accessibility help.
const world = (c, o = {}) => {
  const { zoom = false } = o;
  let s = sky([[0, '#4B5BC4'], [.55, '#A9B4F0'], [.8, '#FFE1CC']]) + sun(910, 190, 62, '#FFE08A') + cloud(180 + c.T * 6, 180, .8) + cloud(780 - c.T * 4, 920, .6) + hills(1450, '#8E8FD0', 80, 40);
  s += tree(80, 1690, 1.1, '#3F8A62', c.T) + tree(1010, 1690, 1.0, '#4E9A6B', c.T);
  s += r(240, 1250, 600, 440, '#F6DCC2', 8, O) + path('M210 1260 L540 1110 L870 1260 Z', '#3F4A9A', O) + circ(540, 1198, 34, WHITE, O5) + r(300, 1285, 480, 84, NAVY, 14) + t(540, 1342, 'COMMUNITY CENTER', 38, WHITE, { max: 440 });
  s += r(470, 1480, 140, 210, '#2F8F83', 14, O) + [300, 660].map(x => r(x, 1430, 120, 130, '#BFE3F5', 12, O) + line(`M${x + 60} 1430 V1560`, INK, 5)).join('');
  s += r(-10, 1690, 1100, 240, '#C9B7D9', 0, O) + path('M470 1690 H610 L800 1850 H620 Z', '#E8DEF2', O5);
  // visitor using a wheelchair (side view: backrest, seated figure, then wheels in front)
  const roll = window.HERO ? window.HERO.dx : 0, spin = roll * .9 + c.s * 25;
  s += at(210 + roll, 1850, 1.15, line('M-62 -90 V-196 L-86 -204', INK, 12) + person(0, 0, 1, { shirt: '#E8486F', style: 'short', hair: '#14100E', skin: '#8D5A3B', arm: 'phone', seated: true, T: c.T, nh: true }) + line('M-30 -86 H62 L92 -14 H116', '#2C3552', 10) + circ(-22, -66, 66, 'none', `stroke="${INK}" stroke-width="16"`) + circ(-22, -66, 52, 'none', 'stroke="#C9D2E6" stroke-width="5"') + `<g transform="rotate(${spin} -22 -66)">` + line('M-22 -118 V-14 M-74 -66 H30 M-59 -103 L15 -29 M15 -103 L-59 -29', '#2C3552', 4) + `</g>` + circ(-22, -66, 10, INK) + circ(110, -14, 17, '#2C3552', O5));
  return s + example(890, 1860);
};
const menu = (x, y, w, small, c) => card(x, y, w, 520, { head: small ? 'MENU.PDF' : 'READABLE', hc: small ? '#A62F3B' : GREEN, hs: 40, inner: small ? [0, 1, 2, 3, 4, 5, 6, 7].map(i => t(x + w / 2, y + 180 + i * 38, 'Classic plate ........ 12', 18, '#C3C7D2', { wt: 600 })).join('') : [['Plate', '$12'], ['Soup', '$6'], ['Pie', '$5']].map(([a, b], i) => t(x + 55, y + 220 + i * 110, a, 66, INK, { a: 'start' }) + t(x + w - 55, y + 220 + i * 110, b, 66, GREEN, { a: 'end' })).join('') });
window.REEL = { n: 15, title: 'Can everyone read it?', service: 'Accessibility help',
  caption: 'If someone can\'t read your menu or flyer, they can\'t say yes to it.\nI check websites, PDFs and Office files, explain what to change in plain English, and help fix it. Send me a DM.\n\n#accessibility #a11y #smallbusinesstips #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'Can *everyone* actually *read* your website and your *flyers?*', art: c => world(c) + pop(menu(240, 260, 600, true, c), ap(c.s, .1), 540, 520) },
    { say: 'Tiny *gray text* is hard on a lot of *eyes.*', art: c => { const k = ap(c.s, 1.2, .5); return world(c) + pop(menu(240, 260, 600, true, c), ap(c.s, 0), 540, 520) + pop(circ(540, 560, 190, WHITE, `stroke="${INK}" stroke-width="22"`) + line('M675 700 L800 840', INK, 48) + t(540, 545, 'plate ... 12', 44, '#C3C7D2', { wt: 600 }) + t(540, 625, 'soup .... 6', 44, '#C3C7D2', { wt: 600 }), k, 540, 560); } },
    { say: 'And a *photo* of a menu can be *silent* to a *screen reader.*', art: c => world(c) + pop(phone(270, 190, 540, 740, r(40, 90, 428, 380, '#FBE6B4', 24) + path('M70 430 L190 270 L280 360 L340 300 L440 430 Z', GREEN) + circ(380, 170, 40, GOLD) + rise(r(60, 510, 388, 140, NAVY, 30) + t(254, 570, 'Screen reader:', 34, GOLD) + t(254, 622, '"Image."', 46, WHITE), ap(c.s, 1.2))), ap(c.s, 0), 540, 560) },
    { say: 'I check *websites,* *PDFs,* and *Office files,* and explain it in *plain English.*', art: c => world(c) + pop(card(110, 230, 860, 680, { head: 'WHAT I CHECK', hc: BLUE, inner: ['Websites', 'PDFs', 'Word', 'PowerPoint', 'Excel'].map((x, i) => tick(300, 410 + i * 108, x, ap(c.s, .3 + i * .45), { size: 56, f: BLUE })).join('') }), ap(c.s, 0), 540, 570) },
    { say: 'You get a *report,* and *hands-on help* with the harder *fixes.*', art: c => world(c) + slide(menu(60, 330, 450, true, c), ap(c.s, 0), -500) + slide(menu(570, 330, 450, false, c), ap(c.s, 1.1), 500) + pop(check(990, 340, 1.5), ap(c.s, 1.9), 990, 340) },
    { say: 'Want yours *checked?* Send me a *DM.*', art: c => endCard(c, { bg: '#E7E9FB', head: 'Open to everyone', accent: '#3F4A9A', btn: 'Quoted per project' }) },
  ] };
