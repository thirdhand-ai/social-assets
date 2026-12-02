// Reel 25: breezy morning house-painting job. Quote follow-up automation.
const world = (c, o = {}) => {
  const { mood = 'flat', arm = 'phone', painted = 0 } = o;
  let s = sky([[0, '#5FA8E8'], [.65, '#BFE0F8'], [1, '#FFF6DA']]) + sun(150, 180, 62, '#FFE27A') + cloud(760 + c.T * 7, 180, 1) + cloud(240 - c.T * 5, 930, .75) + hills(1500, '#7DBE72', 90, 60);
  s += house(720, 1700, 1.5, '#E4E0D4', '#4C5A7D', '#8A5A36');
  if (painted > 0) s += r(426, 1331, 588 * painted, 40, '#F6B93B', 4);
  s += line('M930 1710 L1000 1280 M1020 1710 L1070 1280', '#C98E4B', 16) + [0, 1, 2, 3, 4].map(i => line(`M${940 + i * 12} ${1650 - i * 80} H${1028 + i * 9}`, '#C98E4B', 12)).join('');
  s += r(-10, 1700, 1100, 240, '#69A862', 0, O) + at(430, 1810, 1, r(-45, -80, 90, 80, '#9AA4B8', 12, O5) + ell(0, -80, 45, 14, '#F6B93B', O5) + line('M-45 -66 Q0 -150 45 -66', INK, 6));
  s += person(220, 1830, 1.25, { shirt: '#F4F3F1', pants: '#4C5A7D', style: 'cap', cap: '#F6B93B', skin: '#C68C62', mood, arm, T: c.T });
  return s + example(870, 1860, 'EXAMPLE PAINTER');
};
const days = c => [['Mon', 'Quote sent', GREEN], ['Wed', 'Nothing', '#9AA4B8'], ['Fri', 'Still nothing', '#9AA4B8']].map(([d, x, col], i) => rise(r(170, 390 + i * 165, 740, 138, GREY, 30) + circ(250, 459 + i * 165, 52, col, O5) + t(250, 473 + i * 165, d, 36, WHITE) + t(345, 478 + i * 165, x, 52, INK, { a: 'start' }), ap(c.s, .2 + i * .6), 40)).join('');
window.REEL = { n: 25, title: 'Quote sent. Then silence.', service: 'AI automation: quote follow-up',
  caption: 'You did the site visit, sent the quote, and heard nothing back.\nAn automatic follow-up can check in for you, and stop when they answer. Send me a DM.\n\n#housepainter #contractorlife #followup #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'You sent the quote. Then... *silence.*', art: c => world(c) + pop(card(110, 230, 860, 690, { head: 'THIS WEEK', hc: NAVY, inner: days(c) }), ap(c.s, 0), 540, 575) },
    { say: 'You meant to *follow up.* Then you had *walls* to paint.', art: c => world(c, { arm: 'hold', painted: ap(c.s, .3, c.dur - .6) }) + pop(card(190, 300, 700, 480, { head: 'TO DO', hc: '#A62F3B', inner: t(540, 560, 'Follow up', 100, INK, { max: 620 }) + t(540, 660, 'with Casey', 62, MUTE) + t(540, 735, '(someday)', 46, '#A9501F') }), ap(c.s, .2), 540, 540) },
    { say: 'An *automatic follow-up* can check in *for you.*', art: c => world(c, { mood: 'smile' }) + pop(phone(270, 190, 540, 750, t(254, 120, 'Messages', 46, INK) + rise(r(30, 180, 448, 350, '#E3F2FD', 38) + ['Hi Casey, just', 'checking in on', 'your paint quote.', 'Any questions?'].map((l, i) => t(254, 260 + i * 70, l, 42, INK, { wt: 700, max: 410 })).join(''), ap(c.s, .6), 50) + pop(pill(254, 610, 'Sent for you', { f: GOLD, size: 36, w: 380, h: 92 }), ap(c.s, 1.5), 254, 610)), ap(c.s, 0), 540, 565) },
    { say: 'When they *reply,* it stops, and *you* take over.', art: c => world(c, { mood: 'smile', arm: 'wave' }) + slide(bubble(100, 270, 720, ['Yes! Can you start', 'next week?'], { size: 58 }), ap(c.s, .2), -900) + pop(pill(540, 660, 'Follow-ups paused', { f: WHITE, size: 50, w: 640, h: 120 }), ap(c.s, 1.2), 540, 660) + pop(pill(540, 820, 'Your turn', { f: GOLD, size: 56, w: 460, h: 120 }), ap(c.s, 1.8), 540, 820) },
    { say: 'Same friendly *words,* on the *schedule* you choose.', art: c => world(c, { mood: 'smile', painted: 1 }) + pop(card(110, 280, 860, 580, { head: 'YOUR SCHEDULE', hc: BLUE, inner: [['Check-in 1', 'You pick the day'], ['Check-in 2', 'You pick the day'], ['Then', 'It stops']].map(([a, b], i) => rise(r(150, 430 + i * 135, 780, 112, GREY, 28) + t(190, 501 + i * 135, a, 46, INK, { a: 'start' }) + t(890, 501 + i * 135, b, 40, MUTE, { a: 'end', max: 420 }), ap(c.s, .3 + i * .45), 40)).join('') }), ap(c.s, 0), 540, 570) },
    { say: 'Want your quotes *followed up?* Send me a *DM.*', art: c => endCard(c, { bg: '#FFF1CC', head: 'Don\'t let quotes go cold', accent: '#2F6FB0' }) },
  ] };
