// Reel 31: red-brick construction site. What Third Hand Care does not cover (from /services).
const world = (c, o = {}) => {
  const { mood = 'smile', arm = 'hold' } = o;
  let s = sky([[0, '#8EC9F0'], [.65, '#D8EEFA'], [1, '#FFF3E0']]) + cloud(200 + c.T * 6, 180, .9) + cloud(820 - c.T * 5, 930, .7) + skyline(1520, '#B9CCE0', 'rgba(255,255,255,.6)');
  for (let row = 0; row < 5; row++) for (let i = 0; i < 5 - (row > 2 ? row - 2 : 0); i++) s += r(520 + i * 108 + (row % 2) * 40, 1630 - row * 62, 100, 56, '#C25545', 6, O5);
  s += line('M120 1690 V1190 H700', '#F6B93B', 22) + line('M120 1300 L230 1190', '#F6B93B', 14) + `<g transform="rotate(${Math.sin(c.T * 1.4) * 4} 640 1190)">` + line('M640 1190 V1300', INK, 6) + r(590, 1300, 100, 56, '#C25545', 6, O5) + `</g>`;
  s += r(-10, 1690, 1100, 240, '#B08F6E', 0, O) + [820, 920].map(x => path(`M${x} 1860 L${x + 30} 1770 L${x + 60} 1860 Z`, '#F28C38', O5)).join('');
  s += person(260, 1840, 1.25, { shirt: '#F6B93B', style: 'cap', cap: '#F28C38', skin: '#8D5A3B', mood, arm, T: c.T });
  return s + example(560, 1885);
};
const yes = ['Hosting and SSL', 'Minor text updates', 'Image replacements', 'Form monitoring'];
const nope = (c, items) => pop(card(110, 230, 860, 690, { head: 'NOT INCLUDED', hc: '#A62F3B', inner: items.map((x, i) => rise(cross(215, 455 + i * 150, 1.1) + t(285, 473 + i * 150, x, 52, INK, { a: 'start', max: 640 }), ap(c.s, .3 + i * .6), 40)).join('') }), ap(c.s, 0), 540, 575);
window.REEL = { n: 31, title: 'What Care doesn\'t cover', service: 'Third Hand Care: what\'s in and out',
  caption: 'Better to know this before you sign up, not after.\nCare covers upkeep and small changes. Bigger work is separate. Questions? Send me a DM.\n\n#websitecare #websitemaintenance #smallbusinessowner #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'Here\'s what my website care plan *doesn\'t* cover.', art: c => world(c) + pop(card(190, 300, 700, 500, { head: 'THIRD HAND CARE', hc: NAVY, inner: t(540, 620, 'The fine print', 82, INK, { max: 620 }) + t(540, 720, 'in plain English', 50, MUTE) }), ap(c.s, .1), 540, 550) },
    { say: 'It *does* cover hosting, small updates, and watching your *forms.*', art: c => world(c) + pop(card(110, 230, 860, 690, { head: 'INCLUDED', hc: GREEN, inner: yes.map((x, i) => tick(220, 430 + i * 130, x, ap(c.s, .3 + i * .5), { size: 52, max: 650 })).join('') }), ap(c.s, 0), 540, 575) },
    { say: 'It *doesn\'t* cover new pages or major *redesigns.*', art: c => world(c, { mood: 'flat' }) + nope(c, ['New pages', 'Major redesigns', 'Added functionality']) },
    { say: 'Or logos, *photography,* or writing lots of new *copy.*', art: c => world(c, { mood: 'flat' }) + nope(c, ['Logos and branding', 'Photography', 'Large copywriting']) },
    { say: 'Need a new page? That\'s an *add-on* at *seventy-five* dollars.', art: c => world(c, { arm: 'wave' }) + pop(card(150, 300, 780, 520, { head: 'ADDITIONAL PAGE', hc: BLUE, inner: t(540, 610, '$75', 220, INK) + t(540, 720, 'per page', 58, MUTE) }), ap(c.s, .2), 540, 560) },
    { say: 'Want to know what *fits* you? Send me a *DM.*', art: c => endCard(c, { bg: '#FFF0DC', head: 'No surprises', accent: '#A9501F' }) },
  ] };
