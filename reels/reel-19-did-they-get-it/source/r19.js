// Reel 19: bright green glasshouse flower studio. Contact form instant auto-reply.
const flower = (x, y, col, s = 1, T = 0) => at(x, y, s, line('M0 0 V-90', '#2E7D4F', 9) + ell(-22, -34, 24, 11, '#4E9A6B', O5) + `<g transform="translate(0 -100) rotate(${Math.sin(T * 2 + x) * 8})">` + [0, 72, 144, 216, 288].map(a => circ(Math.cos(a * Math.PI / 180) * 26, Math.sin(a * Math.PI / 180) * 26, 22, col, O5)).join('') + circ(0, 0, 17, GOLD, O5) + `</g>`);
const world = (c, o = {}) => {
  const { mood = 'smile', arm = 'hold' } = o;
  let s = sky([[0, '#2F8F68'], [.6, '#9FDCB4'], [1, '#EAF8E4']]);
  s += path('M60 1690 V1290 L540 1130 L1020 1290 V1690 Z', '#DDF3F0', O);
  s += line('M60 1290 H1020 M300 1210 V1690 M540 1130 V1690 M780 1210 V1690 M60 1490 H1020', '#FFFFFF', 9);
  s += r(-10, 1690, 1100, 240, '#B88A63', 0, O);
  s += r(450, 1600, 580, 44, '#E0B27C', 10, O) + r(490, 1644, 34, 170, '#8A5A36', 4, O) + r(950, 1644, 34, 170, '#8A5A36', 4, O);
  [['#E8486F', 540], ['#7C66D9', 660], ['#F28C38', 780], ['#FF8FB1', 900]].forEach(([col, x]) => { s += flower(x - 22, 1545, col, .85, c.T) + flower(x + 24, 1560, col, 1, c.T + 1) + path(`M${x - 50} 1530 H${x + 50} L${x + 36} 1600 H${x - 36} Z`, '#C25545', O5); });
  s += person(230, 1830, 1.25, { shirt: '#E8486F', style: 'bun', hair: '#14100E', skin: '#C68C62', mood, arm, apron: '#2E6B4A', T: c.T });
  return s + example(870, 1855, 'EXAMPLE FLORIST');
};
const card_ = (c, head, hc, inner) => pop(card(110, 230, 860, 690, { head, hc, inner }), ap(c.s, 0), 540, 575);
window.REEL = { n: 19, title: 'Did they get my message?', service: 'Automation: contact form auto-reply',
  caption: 'Someone fills out your form and hears nothing. Now they\'re wondering if it even sent.\nAn automatic reply confirms it right away and pings you with the details. Send me a DM.\n\n#florist #weddingvendor #smallbusinessautomation #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'Someone just filled out your *contact form.* Now *what?*', art: c => world(c) + card_(c, 'CONTACT US', BLUE, [['Name', 'Taylor'], ['Event', 'Wedding flowers'], ['Date', 'In June']].map(([a, b], i) => rise(t(170, 405 + i * 140, a, 38, MUTE, { a: 'start' }) + r(170, 422 + i * 140, 740, 80, GREY, 22) + t(200, 476 + i * 140, b, 42, INK, { a: 'start' }), ap(c.s, .2 + i * .35), 40)).join('') + pop(pill(540, 840, ap(c.s, 1.8) > .6 ? 'Sent!' : 'Send', { f: ap(c.s, 1.8) > .6 ? GREEN : BLUE, ink: WHITE, size: 46, w: 440 }), ap(c.s, 1.3), 540, 840) + finger(690, 860, 1, c.s > 1.7 && c.s < 2.1)) },
    { say: 'You\'re *elbow deep* in flowers. They\'re left *wondering.*', art: c => world(c, { mood: 'flat' }) + slide(bubble(90, 270, 760, ['Did that even', 'go through?'], { size: 66 }), ap(c.s, .2), -900) + slide(bubble(330, 620, 660, ['Maybe I\'ll ask', 'someone else...'], { size: 54, side: 'r' }), ap(c.s, 1.5), 900) },
    { say: 'An *automatic reply* can answer them *right away.*', art: c => world(c) + pop(phone(270, 190, 540, 750, t(254, 120, 'Messages', 46, INK) + rise(r(30, 170, 448, 330, '#E3F6EC', 38) + ['Hi Taylor! Got your', 'note about wedding', 'flowers. I\'ll follow', 'up with you soon.'].map((l, i) => t(254, 245 + i * 66, l, 38, INK, { wt: 700, max: 410 })).join(''), ap(c.s, .6), 50) + pop(pill(254, 575, 'Sent automatically', { f: GOLD, size: 34, w: 420 }), ap(c.s, 1.5), 254, 575)), ap(c.s, 0), 540, 565) },
    { say: 'And *you* get the *details* sent straight to you.', art: c => world(c, { arm: 'phone' }) + slide(card(110, 270, 860, 590, { head: 'NEW INQUIRY', hc: GREEN, inner: [['Name', 'Taylor'], ['Event', 'Wedding flowers'], ['Date', 'In June']].map(([a, b], i) => rise(r(150, 420 + i * 135, 780, 112, GREY, 28) + t(190, 491 + i * 135, a, 40, MUTE, { a: 'start' }) + t(890, 491 + i * 135, b, 44, INK, { a: 'end', max: 520 }), ap(c.s, .4 + i * .35), 40)).join('') }), ap(c.s, 0), 900) },
    { say: 'You reply *properly* when your hands are *free.*', art: c => world(c, { arm: 'wave' }) + card_(c, 'TODAY', GREEN, ['They got a quick reply', 'You got the details', 'Follow up when ready'].map((x, i) => tick(210, 460 + i * 160, x, ap(c.s, .3 + i * .6), { size: 54, max: 660 })).join('')) },
    { say: 'Want your form to *answer back?* Send me a *DM.*', art: c => endCard(c, { bg: '#E6F6EA', head: 'No more silent forms', accent: '#2E7D4F' }) },
  ] };
