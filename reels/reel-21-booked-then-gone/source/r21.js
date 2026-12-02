// Reel 21: charcoal photo studio with crimson backdrop. Booking deposits and intake questions.
const light = (x, flip, T) => at(x, 1830, 1, line('M0 0 V-440 M-70 0 L0 -90 L70 0', '#9AA4B8', 14) + `<g transform="translate(0 -460) scale(${flip} 1)">` + path('M-20 -60 L90 -90 V90 L-20 60 Z', '#E9EEF2', O) + ell(90, 0, 22, 90, '#FFF3C4', O5) + path('M90 -90 L330 -170 V190 L90 90 Z', '#FFF3C4', `opacity="${.14 + Math.sin(T * 2) * .03}"`) + `</g>`);
const camera = (x, y) => at(x, y, 1, line('M0 40 L-70 230 M0 40 L70 230 M0 40 V220', '#9AA4B8', 12) + r(-80, -50, 160, 100, '#26304F', 18, O) + r(-50, -76, 60, 30, '#26304F', 8, O5) + circ(14, 0, 40, '#8FC1FF', O) + circ(14, 0, 18, NAVY) + circ(-54, -26, 9, '#D9434F'));
const world = (c, o = {}) => {
  const { mood = 'smile', arm = 'hold' } = o;
  let s = sky([[0, '#1C1F2E'], [1, '#383D55']]);
  s += r(300, 1150, 720, 540, '#A62F4A', 0, O) + path('M300 1690 H1020 L1080 1860 H240 Z', '#B83A56', O) + r(280, 1125, 760, 40, '#9AA4B8', 16, O);
  s += r(-10, 1860, 1100, 80, '#262A3C', 0, O) + light(110, 1, c.T) + camera(520, 1600);
  s += person(810, 1820, 1.2, { shirt: '#F2B441', style: 'beard', hair: '#14100E', skin: '#8D5A3B', face: -1, mood, arm, T: c.T });
  return s + example(180, 1885, 'EXAMPLE STUDIO');
};
const form = (c, head, hc, inner) => pop(card(110, 230, 860, 690, { head, hc, inner }), ap(c.s, 0), 540, 575);
window.REEL = { n: 21, title: 'Booked, then gone', service: 'Booking page: deposits and intake questions',
  caption: 'You blocked off the whole afternoon and they never showed.\nA booking page can collect a deposit and your questions before the date is held. Send me a DM.\n\n#photographer #photographybusiness #onlinebooking #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'You held *Saturday* for them. They *never* showed.', art: c => world(c, { mood: 'sad' }) + form(c, 'SATURDAY', '#A62F4A', t(540, 530, '2:00 PM', 150, INK) + t(540, 620, 'Photo session', 54, MUTE) + pop(`<g transform="rotate(-10 540 760)">` + r(290, 700, 500, 120, 'none', 24, 'stroke="#A62F3B" stroke-width="12"') + t(540, 782, 'NO SHOW', 70, '#A62F3B') + `</g>`, ap(c.s, 1.5), 540, 760)) },
    { say: 'A *booking page* can ask for a *deposit* when they book.', art: c => world(c) + form(c, 'BOOK A SESSION', BLUE, t(540, 450, 'Saturday, 2:00 PM', 58, INK) + r(170, 505, 740, 130, GREY, 30) + t(210, 585, 'Deposit', 48, MUTE, { a: 'start' }) + t(870, 588, 'You set it', 50, INK, { a: 'end' }) + pop(pill(540, 760, ap(c.s, 2) > .6 ? 'Deposit paid' : 'Pay deposit', { f: ap(c.s, 2) > .6 ? GREEN : BLUE, ink: WHITE, size: 50, w: 600, h: 120 }), ap(c.s, .8), 540, 760) + finger(740, 785, 1.1, c.s > 1.9 && c.s < 2.4)) },
    { say: 'It can ask your *questions* before you ever *meet.*', art: c => world(c) + form(c, 'BEFORE WE SHOOT', '#7C4DCC', [['What\'s it for?', 'Family photos'], ['How many people?', 'Five'], ['Indoors or out?', 'Outside']].map(([q, a], i) => rise(t(170, 405 + i * 165, q, 40, MUTE, { a: 'start' }) + r(170, 425 + i * 165, 740, 92, GREY, 24) + t(205, 487 + i * 165, a, 46, INK, { a: 'start' }), ap(c.s, .3 + i * .55), 40)).join('')) },
    { say: 'And it can *sync* with your *calendar,* so times don\'t *collide.*', art: c => world(c) + form(c, 'YOUR CALENDAR', GREEN, [['10:00', 'Booked', '#ECEEF4', MUTE], ['12:00', 'Open', '#E3F6EC', GREEN], ['2:00', 'Family session', GOLD, INK]].map(([time, x, f, ink], i) => rise(r(170, 390 + i * 160, 740, 130, f, 30) + t(210, 475 + i * 160, time, 54, INK, { a: 'start' }) + t(870, 473 + i * 160, x, 46, ink, { a: 'end', max: 440 }), ap(c.s, .3 + i * .6), 40)).join('')) },
    { say: 'You show up knowing *who,* *what,* and *when.*', art: c => world(c, { arm: 'wave' }) + form(c, 'READY', GREEN, ['Deposit in', 'Questions answered', 'Time on the calendar'].map((x, i) => tick(220, 460 + i * 160, x, ap(c.s, .25 + i * .5), { size: 56, max: 640 })).join('')) },
    { say: 'Want a booking page like *this?* Send me a *DM.*', art: c => endCard(c, { bg: '#7E2238', dark: true, head: 'Hold dates with confidence', accent: '#B5651D' }) },
  ] };
