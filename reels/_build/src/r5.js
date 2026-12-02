// Reel 5: warm salon interior, clock moving. No-shows -> text reminders.
const world = (c, hour, client = false) => {
  let s = gr(0, 0, W, H, [[0, '#F7C9C4'], [.7, '#FBE3D6']]);
  for (let x = 30; x < W; x += 120) s += r(x, 0, 44, 1500, '#FFFFFF', 0, 'opacity=".16"');
  // clock
  const m = hour * 360 - 90, h = hour * 30 - 90;
  s += at(930, 150, 1, circ(0, 0, 96, WHITE, O) + [0, 90, 180, 270].map(a => `<g transform="rotate(${a})">${line('M0 -76 V-62', INK, 7)}</g>`).join('') + `<g transform="rotate(${h})">${line('M0 0 H46', INK, 12)}</g><g transform="rotate(${m})">${line('M0 0 H70', '#B03A5B', 8)}</g>` + circ(0, 0, 10, INK));
  s += r(-10, 1650, 1100, 280, '#8E5A4C', 0, O); for (let x = 0; x < W; x += 180) s += line(`M${x} 1650 L${x - 70} 1920`, '#744639', 5);
  // mirror + shelf
  s += r(330, 1180, 330, 330, '#CDEBF2', 160, O) + line('M390 1290 L470 1220 M390 1350 L520 1235', WHITE, 12, 'opacity=".8"') + r(700, 1330, 320, 26, '#9A6A44', 8, O5) + [['#7C66D9', 730, 100], ['#2F8F83', 800, 76], ['#F28C38', 862, 116], ['#B03A5B', 940, 84]].map(([f, x, h]) => r(x, 1330 - h, 46, h, f, 14, O5) + r(x + 12, 1306 - h, 22, 26, INK, 4)).join('');
  // chair
  s += at(500, 1720, 1.15, r(-110, -330, 190, 220, '#B03A5B', 50, O) + r(-130, -150, 270, 66, '#C94A6C', 30, O) + r(-14, -86, 40, 76, '#B9C2D6', 8, O5) + r(-100, -18, 214, 28, '#8D97AE', 14, O5));
  if (client) s += person(520, 1625, 1.1, { shirt: '#2F8F83', style: 'bun', skin: '#8D5A3B', face: -1 }) + path('M440 1440 Q520 1405 600 1440 L650 1668 H390 Z', '#7C66D9', O);
  s += person(860, 1790, 1.25, { T: c.T, shirt: '#26304F', style: 'long', hair: '#7A3E1D', skin: '#E9B994', face: -1, apron: '#F28C38', mood: client ? 'smile' : 'flat', arm: 'hold' });
  return s + example(170, 1190, 'EXAMPLE SALON');
};
window.REEL = { n: 5, title: 'The empty chair', service: 'Book & Quote: text reminders',
  caption: 'An empty chair at 2:00 hurts.\nAutomatic texts confirm the appointment and remind your customer before it, so fewer slots go empty. Send me a DM.\n\n#salonowner #nailtech #appointmentreminders #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'It\'s *two o\'clock.* Your chair is ready. Where\'s your *client?*', art: c => world(c, 2) + pop(card(190, 330, 700, 420, { head: 'NEXT APPOINTMENT', inner: t(540, 620, '2:00', 170, INK) + t(540, 700, 'PM', 54, '#A9501F') }), ap(c.s, .1, .45), 540, 540) },
    { say: 'No call. No text. Just an *empty chair.*', art: c => world(c, 2 + ease(c.p) * .5) + [['No call', .15], ['No text', .9], ['Empty chair', 1.7]].map(([x, d], i) => slide(card(150, 280 + i * 200, 780, 160, { inner: cross(250, 360 + i * 200, 1.15) + t(600, 382 + i * 200, x, 60) }), ap(c.s, d), i % 2 ? 900 : -900)).join('') },
    { say: 'Lots of people don\'t mean to skip. They just *forget.*', art: c => world(c, 3) + pop(phone(260, 220, 560, 700, gr(0, 0, 528, 668, [[0, '#2B3A67'], [1, '#6A5A8C']]) + t(264, 170, '3:15', 110, WHITE) + rise(r(34, 280, 460, 220, WHITE, 34) + t(264, 358, 'Missed:', 38, MUTE) + t(264, 422, 'Hair appointment', 42, INK) + t(264, 470, 'today, 2:00 PM', 34, MUTE, { wt: 700 }), ap(c.s, .8))), ap(c.s, 0), 540, 570) },
    { say: 'Text reminders can *confirm* the booking, then *remind* them before it.', art: c => world(c, 10) + pop(card(90, 270, 900, 660, { head: 'AUTOMATIC TEXTS', hc: GREEN, inner:
        rise(bubble(150, 405, 660, ['You\'re booked for', 'Friday at 2:00.'], { f: '#E3EEFC' }), ap(c.s, .4)) + rise(bubble(150, 585, 660, ['Reminder: see you', 'tomorrow at 2:00!'], { f: '#E3EEFC' }), ap(c.s, 1.6)) + rise(bubble(520, 765, 400, ['See you then!'], { f: '#CFF0DD', side: 'r' }), ap(c.s, 2.7)) }), ap(c.s, 0), 540, 570) },
    { say: 'They can *reply* right back, and fewer slots go *empty.*', art: c => world(c, 2, true) + pop(card(190, 330, 700, 420, { head: 'FRIDAY', hc: GREEN, inner: t(540, 610, '2:00', 150, INK) + pop(pill(540, 690, 'CONFIRMED', { f: GREEN, ink: WHITE, size: 44 }), ap(c.s, 1.0), 540, 690) }), ap(c.s, 0), 540, 540) },
    { say: 'Want reminders for *your business?* Send me a *DM.*', art: c => endCard(c, { bg: '#FBE3D6', head: 'Fewer empty chairs', accent: '#A8345A' }) },
  ] };
