// Reel 12: plum-and-lamp night desk. Inbox sorting automation.
const mail = (x, y, s = 1, f = WHITE, rot = 0) => at(x, y, s, r(-70, -46, 140, 92, f, 10, O5) + line('M-66 -40 L0 8 L66 -40', INK, 5), rot);
const world = (c, o = {}) => {
  const { pile = 14, mood = 'flat', arm = 'hold' } = o;
  let s = sky([[0, '#1B1233'], [.7, '#4A2C63'], [1, '#6B3F73']]);
  s += r(700, 1120, 320, 300, '#0E1B3D', 18, O) + moon(935, 1190, 34) + line('M860 1120 V1420 M700 1270 H1020', INK, 7) + [[740, 1160], [800, 1230], [900, 1330], [760, 1370]].map(([x, y]) => circ(x, y, 4, WHITE)).join('');
  s += r(-10, 1830, 1100, 100, '#2A1B3D', 0, O);
  s += r(630, 1530, 90, 220, '#3B2F55', 30, O) + person(770, 1770, 1.35, { shirt: '#2F8F83', style: 'beard', hair: '#3A2418', skin: '#E9B994', face: -1, arm, mood, T: c.T });
  // desk, lamp, laptop, pile
  s += path('M150 1300 L260 1210', 'none', O) + line('M110 1600 L150 1300', INK, 18) + path('M210 1180 L330 1190 L330 1290 Z', '#F2B441', O) + path('M320 1230 L560 1590 H200 Z', '#FFE3A0', 'opacity=".18"');
  s += r(40, 1595, 1000, 48, '#B97F4E', 12, O) + r(90, 1643, 40, 200, '#8A5A36', 4, O) + r(930, 1643, 40, 200, '#8A5A36', 4, O);
  s += path('M430 1595 L400 1440 H590 L610 1595 Z', '#C9D2E6', O) + circ(502, 1515, 16, NAVY);
  for (let i = 0; i < pile; i++) s += mail(220 + (i % 2) * 26 - 13, 1570 - i * 22, .9, i % 3 ? WHITE : '#FFE6A8', (i * 37 % 17) - 8);
  return s + example(180, 1730);
};
const rows = (c, items, d0 = .4) => items.map(([who, txt, tag, col], i) => rise(r(150, 380 + i * 132, 780, 114, GREY, 26) + r(150, 380 + i * 132, 18, 114, col, 9) + t(200, 428 + i * 132, who, 34, INK, { a: 'start' }) + t(200, 470 + i * 132, txt, 28, MUTE, { a: 'start', wt: 700, max: 450 }) + pill(805, 437 + i * 132, tag, { f: col, ink: col === GOLD ? INK : WHITE, size: 28, w: 220, h: 62 }), ap(c.s, d0 + i * .35), 40)).join('');
const inbox = [['Dana', 'Can I get a quote?', 'New lead', GREEN], ['Supplier', 'Invoice attached', 'Billing', BLUE], ['Marcus', 'Need to move Friday', 'Schedule', '#7C4DCC'], ['Promo Blast', 'You won a cruise!!!', 'Junk', '#6B7280']];
window.REEL = { n: 12, title: 'The 10 PM inbox', service: 'AI automation: inbox sorting',
  caption: 'The workday ended. The inbox didn\'t get the memo.\nAutomation can sort what comes in and flag what needs a real person. Send me a DM.\n\n#smallbusinessowner #aiautomation #worklifebalance #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'It\'s *ten PM* and you\'re still digging through *email.*', art: c => world(c, { pile: Math.round(lerp(4, 16, ap(c.s, 0, 2.2))) }) + pop(card(190, 300, 700, 480, { head: 'INBOX', inner: t(540, 640, String(Math.round(lerp(12, 87, ap(c.s, .3, 2)))), 210, INK) + t(540, 725, 'unread', 46, MUTE) }), ap(c.s, .1), 540, 540) },
    { say: 'Somewhere in there is a *new customer* asking for a *quote.*', art: c => world(c, { pile: 16 }) + [...Array(12)].map((_, i) => mail(180 + (i % 4) * 240 + Math.sin(c.T * 2 + i) * 10, 280 + Math.floor(i / 4) * 230 + Math.cos(c.T * 1.7 + i) * 12, 1.25, '#D8D2E8', (i * 31 % 24) - 12)).join('') + pop(circ(660, 510, 150, GOLD, 'opacity=".35"') + mail(660, 510, 1.9, GOLD) + pill(660, 640, 'Quote request', { f: WHITE, size: 38 }), ap(c.s, 1.5), 660, 540) },
    { say: 'Automation can *sort* it as it *arrives.*', art: c => world(c, { pile: 8, mood: 'smile' }) + pop(card(110, 230, 860, 690, { head: 'SORTED', hc: GREEN, inner: rows(c, inbox) }), ap(c.s, 0), 540, 575) },
    { say: 'New leads go *up top.* Junk gets *out of the way.*', art: c => world(c, { pile: 5, mood: 'smile' }) + pop(card(110, 280, 860, 300, { head: 'FIRST UP', hc: GREEN, inner: `<g transform="translate(0 50)">${rows(c, [inbox[0]], .3)}</g>` }), ap(c.s, 0), 540, 430) + slide(card(260, 650, 560, 230, { head: 'JUNK', hc: '#6B7280', hs: 38, hh: 90, inner: t(540, 830, 'Tucked away', 48, MUTE) }), ap(c.s, 1.6), 800) },
    { say: 'And anything that needs a *real person* gets *flagged* for you.', art: c => world(c, { pile: 2, mood: 'smile', arm: 'wave' }) + pop(card(110, 260, 860, 640, { head: 'NEEDS YOU', hc: '#A62F3B', inner: `<g transform="translate(0 40)">${rows(c, [['Priya', 'Unhappy about yesterday', 'You', '#A62F3B'], ['Owen', 'Can you match a price?', 'You', '#A62F3B']], .4)}</g>` + pop(pill(540, 800, 'You make the call', { f: GOLD, size: 46, w: 600 }), ap(c.s, 1.7), 540, 800) }), ap(c.s, 0), 540, 580) },
    { say: 'Want your evenings *back?* Send me a *DM.*', art: c => endCard(c, { bg: '#EDE5F7', head: 'Close the laptop sooner', accent: '#5E3A8C' }) },
  ] };
