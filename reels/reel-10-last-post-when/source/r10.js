// Reel 10: early-morning bakery interior. Social media management.
const bread = (x, y, s = 1) => at(x, y, s, path('M-60 20 C-70 -44 70 -44 60 20 Z', '#D99A4E', O5) + line('M-24 -14 l14 20 M6 -18 l14 20', '#9C6228', 5));
const cupcake = (x, y, f) => at(x, y, 1, path('M-30 0 H30 L22 46 H-22 Z', '#C98E66', O5) + path('M-36 2 C-36 -34 -10 -26 0 -46 C10 -26 36 -34 36 2 Z', f, O5) + circ(0, -48, 8, '#C23B4B'));
const world = (c, o = {}) => {
  const { arm = 'hold', mood = 'smile' } = o;
  let s = gr(0, 0, W, H, [[0, '#3A2238'], [.55, '#8A4B4F'], [.8, '#D98B5F']]);
  // window with sunrise + pendant lamps
  [210, 870].forEach(x => { s += line(`M${x} 0 V110`, INK, 8) + path(`M${x - 74} 168 C${x - 70} 90 ${x + 70} 90 ${x + 74} 168 Z`, '#F2B441', O) + ell(x, 220, 130, 66, '#FFE3A0', 'opacity=".16"'); });
  s += r(-10, 1130, 1100, 800, '#F6E3C8', 0, O) + r(40, 1170, 320, 250, '#FFC98A', 20, O) + sun(200, 1400, 60) + line('M200 1170 V1420 M40 1290 H360', INK, 7);
  s += r(700, 1200, 340, 20, '#9A5B2E', 6, O5) + r(700, 1330, 340, 20, '#9A5B2E', 6, O5) + [770, 880, 990].map(x => bread(x, 1185, .75)).join('') + [760, 850, 940].map((x, i) => cupcake(x, 1282, ['#F7A8C0', '#FFF3D9', '#C9A7F0'][i])).join('');
  s += person(540, 1700, 1.35, { shirt: '#A9501F', hair: '#14100E', style: 'bun', skin: '#C68C62', apron: WHITE, arm, mood, T: c.T });
  s += r(-10, 1590, 1100, 340, '#7A432B', 0, O) + r(-10, 1590, 1100, 46, '#C98E66', 0, O) + [160, 320, 880].map(x => bread(x, 1568, 1.1)).join('') + cupcake(760, 1540, '#F7A8C0');
  for (let i = 0; i < 3; i++) s += line(`M${140 + i * 90} 1500 q-26 -34 0 -66 t0 -66`, WHITE, 7, `opacity="${.25 + .3 * Math.abs(Math.sin(c.T * 1.6 + i))}"`);
  return s + example(540, 1775, 'EXAMPLE BAKERY');
};
const cal = (c, filled, title, hc) => { let g = ''; const marks = [1, 3, 8, 10, 15, 17, 22, 24]; ['M', 'T', 'W', 'T', 'F', 'S', 'S'].forEach((d, i) => g += t(205 + i * 112, 400, d, 32, MUTE)); for (let n = 0; n < 28; n++) { const x = 156 + (n % 7) * 112, y = 425 + Math.floor(n / 7) * 112; g += r(x, y, 98, 98, GREY, 18); const j = marks.indexOf(n); if (filled && j > -1) g += pop(r(x + 5, y + 5, 88, 88, [BLUE, GREEN, '#A9501F', '#7C4DCC'][j % 4], 14) + path(`M${x + 22} ${y + 70} l22 -28 18 18 10 -12 16 22 Z`, WHITE) + circ(x + 68, y + 30, 9, WHITE), ap(c.s, .4 + j * .22), x + 49, y + 49); } return pop(card(110, 220, 860, 680, { head: title, hc, inner: g }), ap(c.s, 0), 540, 560); };
window.REEL = { n: 10, title: 'Your last post was when?', service: 'Social media management',
  caption: 'You\'ve got great stuff to show. Posting it is the part that slips.\nI design the posts, write the captions and schedule them, and you approve first. Plans start at $249 a month. Send me a DM.\n\n#bakery #socialmediamanagement #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'When was your *last post?* Be *honest.*', art: c => world(c, { mood: 'flat' }) + pop(card(190, 300, 700, 500, { head: 'LAST POSTED', hc: '#A62F3B', inner: t(540, 620, '11 weeks', 130, INK) + t(540, 710, 'ago', 60, '#A9501F') }), ap(c.s, .1), 540, 550) },
    { say: 'You\'re up early *baking.* Nobody has time to *plan content.*', art: c => world(c, { mood: 'flat' }) + cal(c, false, 'THIS MONTH', NAVY) },
    { say: 'I *design* the posts, *write* the captions, and *schedule* them.', art: c => world(c) + [['Design', BLUE], ['Captions', GREEN], ['Schedule', '#A9501F']].map(([x, col], i) => slide(card(150, 250 + i * 225, 780, 180, { body: col, inner: check(260, 340 + i * 225, 1.3, WHITE).replace('stroke="#FDFEFC"', `stroke="${col}"`) + t(600, 364 + i * 225, x, 70, WHITE) }), ap(c.s, .25 + i * .8), i % 2 ? 900 : -900)).join('') },
    { say: 'Nothing goes live until *you approve* it.', art: c => world(c, { arm: 'phone' }) + pop(card(190, 220, 700, 700, { head: 'READY FOR YOU', inner: r(260, 370, 560, 320, '#FBE6B4', 24) + bread(440, 560, 2) + cupcake(660, 520, '#F7A8C0') + r(290, 730, 500, 120, c.s > 1.5 ? GREEN : BLUE, 60) + t(540, 806, c.s > 1.5 ? 'Approved' : 'Approve', 52, WHITE) }), ap(c.s, 0), 540, 570) + (c.s > .7 ? finger(lerp(900, 700, ease(ap(c.s, .7, .6))), lerp(960, 800, ease(ap(c.s, .7, .6))), 1, ap(c.s, 1.3, .2) * (1 - ap(c.s, 1.6, .3))) : '') },
    { say: 'Plans start at *two forty-nine* a month. You keep *baking.*', art: c => world(c, { arm: 'up' }) + cal(c, true, 'SCHEDULED', GREEN) + pop(pill(540, 935, 'Plans start at $249/mo', { size: 46, h: 96 }), ap(c.s, 1.2), 540, 935), capY: 1075 },
    { say: 'Want your page *handled?* Send me a *DM.*', art: c => endCard(c, { bg: '#FBE9D3', head: 'Show up, stress less', accent: '#8A4B2F' }) },
  ] };
