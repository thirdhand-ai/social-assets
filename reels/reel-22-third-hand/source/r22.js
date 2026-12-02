// Reel 22: circus tent. Brand intro: a third hand for the juggling.
const items = [['Calls', '#E8486F'], ['Texts', BLUE], ['Email', '#7C4DCC'], ['Posts', '#F28C38'], ['Quotes', GREEN], ['Bookings', '#1F6F6B']];
const juggle = (c, n, grabbed = 0) => items.slice(0, n).map(([x, col], i) => { const a = c.T * 2.2 + i * Math.PI * 2 / n, px = 540 + Math.cos(a) * 340, py = 560 + Math.sin(a) * 270; return i < grabbed ? '' : at(px, py, 1, circ(0, 0, 92, col, O) + t(0, 15, x, 42, WHITE, { max: 158 })); }).join('');
const world = (c, o = {}) => {
  const { mood = 'flat', arm = 'up' } = o;
  let s = sky([[0, '#7E1F33'], [1, '#B8324A']]);
  for (let i = -1; i < 8; i++) s += path(`M540 -80 L${i * 190 - 60} 1690 H${i * 190 + 35} Z`, '#F4E2C4', 'opacity=".16"');
  s += path('M0 0 H1080 V70 ' + [...Array(9)].map((_, i) => `Q${1080 - i * 120 - 60} 150 ${1080 - (i + 1) * 120} 70`).join(' ') + ' Z', '#F4E2C4', O);
  s += r(-10, 1690, 1100, 240, '#D9A25F', 0, O) + ell(540, 1830, 430, 70, '#C98E4B', O5);
  s += path('M420 1830 L450 1730 H630 L660 1830 Z', BLUE, O) + line('M452 1765 H628', GOLD, 12);
  s += person(530, 1730, 1.25, { shirt: '#F2B441', style: 'short', hair: '#3A2418', skin: '#C68C62', mood, arm, T: c.T });
  return s + example(900, 1880);
};
// mechanical helper hand reaching in from the right
const robot = (x, y, s = 1) => at(x, y, s, r(150, -40, 500, 80, '#C9D2E6', 30, O) + circ(150, 0, 52, '#9AA4B8', O) + r(-10, -70, 160, 140, '#E9EEF2', 44, O) + [-62, -16, 30].map(dy => r(-120, dy, 140, 36, '#E9EEF2', 18, O5) + circ(-55, dy + 18, 7, BLUE)).join('') + r(30, 52, 40, 90, '#E9EEF2', 20, O5) + circ(70, 0, 22, GREEN, O5));
window.REEL = { n: 22, title: 'You need a third hand', service: 'Brand intro: AI automation for small businesses',
  caption: 'Calls, texts, posts, quotes. You only have two hands.\nI build websites and automations that take some of it off your plate. Send me a DM.\n\n#smallbusinessowner #aiautomation #solopreneur #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'Running a small business can feel like *juggling.*', art: c => world(c, { mood: 'smile' }) + juggle(c, 3) },
    { say: 'Calls, texts, email, posts, quotes, *bookings.* All at *once.*', art: c => world(c) + juggle(c, Math.min(6, 3 + Math.floor(ap(c.s, 0, 2.2) * 3.99))) },
    { say: 'You only have *two hands.*', art: c => world(c, { mood: 'sad' }) + juggle(c, 6) + pop(pill(540, 560, '2 hands, 6 jobs', { f: WHITE, size: 52, w: 520, h: 130 }), ap(c.s, .7), 540, 560) },
    { say: 'That\'s where a *third hand* comes in.', art: c => world(c, { mood: 'smile' }) + juggle(c, 6) + slide(robot(640, 590, 1.35), ap(c.s, .2, .7), 900) },
    { say: 'I build *websites* and *automations* that take some of it *off your plate.*', art: c => world(c, { mood: 'smile', arm: 'wave' }) + pop(card(110, 220, 860, 700, { head: 'PICK ONE TO START', hc: BLUE, inner: ['Website', 'Booking page', 'Text reminders', 'Chat assistant'].map((x, i) => tick(270, 420 + i * 135, x, ap(c.s, .3 + i * .6), { size: 56, max: 600, f: BLUE })).join('') }), ap(c.s, 0), 540, 570) },
    { say: 'What would you hand off *first?* Send me a *DM.*', art: c => endCard(c, { bg: '#FBEBD2', head: 'Lend yourself a hand', accent: '#A62F4A' }) },
  ] };
