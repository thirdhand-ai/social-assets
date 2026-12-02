// Reel 29: spring-green lawn with laundry line. Quote calculator ballpark (cleaning business).
const bub = (x, y, rad) => circ(x, y, rad, 'rgba(255,255,255,.55)', 'stroke="#FFFFFF" stroke-width="5"');
const world = (c, o = {}) => {
  const { mood = 'smile', arm = 'hold' } = o;
  let s = sky([[0, '#9B8CF0'], [.55, '#C9C2FF'], [.78, '#FFE9F1']]) + cloud(170 + c.T * 6, 180, .95) + cloud(850 - c.T * 5, 150, .75) + cloud(640 + c.T * 4, 940, .6) + hills(1480, '#8FCB8A', 90, -40) + house(790, 1700, 1.15, '#FFF6E4', '#6C5BC4', '#2F8F83');
  s += r(-10, 1690, 1100, 240, '#6FB56A', 0, O);
  s += r(430, 1740, 150, 120, '#F6B93B', 20, O) + line('M450 1740 Q505 1660 560 1740', INK, 9) + line('M640 1860 L700 1600', '#8A5A36', 16) + path('M608 1838 H692 L704 1884 H590 Z', '#E8486F', O5);
  for (let i = 0; i < 6; i++) s += bub(440 + i * 31 + Math.sin(c.T * 2 + i) * 14, 1720 - ((c.T * 50 + i * 55) % 260), 12 + (i % 3) * 8);
  s += person(220, 1840, 1.25, { shirt: '#2F8F83', style: 'bun', hair: '#7A3E1D', skin: '#E9B994', apron: '#F28CB0', mood, arm, T: c.T });
  return s + example(900, 1890, 'EXAMPLE CLEANER');
};
const calc = (c, d, extra) => pop(card(110, 220, 860, 700, { head: 'EXAMPLE ESTIMATE', hc: '#6C5BC4', inner: [['Bedrooms', '3'], ['Bathrooms', '2'], ['Deep clean', extra ? 'Yes' : 'No']].map(([a, b], i) => rise(r(150, 345 + i * 125, 780, 105, GREY, 28) + t(190, 413 + i * 125, a, 46, INK, { a: 'start' }) + pill(830, 397 + i * 125, b, { f: i === 2 && extra ? GREEN : '#6C5BC4', ink: WHITE, size: 40, w: 160, h: 76 }), ap(c.s, d + i * .4), 40)).join('') + rise(t(540, 780, 'Estimate', 42, MUTE) + t(540, 875, extra ? '$220' : '$160', 70, INK, { max: 740 }), ap(c.s, d + 1.3), 40) }), ap(c.s, 0), 540, 570);
window.REEL = { n: 29, title: 'Ballpark, please', service: 'Quote Calculator: instant estimate',
  caption: '"Can you just give me a rough price?"\nA quote calculator can show an estimate based on your rates, so people know before they message. Send me a DM.\n\n#cleaningbusiness #housecleaning #quotecalculator #gainesvillefl #thirdhandai',
  scenes: [
    { say: '"Can you just give me a *ballpark?*"', art: c => world(c, { mood: 'flat', arm: 'phone' }) + slide(bubble(130, 330, 820, ['Roughly how', 'much is a clean?'], { size: 70 }), ap(c.s, .1), -900) },
    { say: 'You get asked all week, and you *type it out* every time.', art: c => world(c, { mood: 'sad', arm: 'phone' }) + ['How much for 2 beds?', 'Price for a deep clean?', 'What about 3 baths?', 'Just a rough number?'].map((x, i) => slide(bubble(i % 2 ? 330 : 90, 220 + i * 180, 660, [x], { size: 46, side: i % 2 ? 'r' : 'l' }), ap(c.s, .15 + i * .55), i % 2 ? 800 : -800)).join('') },
    { say: 'A *quote calculator* can show an estimate from *your rates.*', art: c => world(c) + calc(c, .3, false) },
    { say: 'They add *extras,* and the estimate *updates.*', art: c => world(c, { arm: 'wave' }) + calc(c, -1, c.s > 1.2) + finger(860, 650, 1, c.s > 1 && c.s < 1.5) },
    { say: 'By the time they *message* you, they have an *idea* of the price.', art: c => world(c, { arm: 'phone' }) + slide(bubble(110, 300, 840, ['I saw the estimate.', 'Can I book Tuesday?'], { size: 62 }), ap(c.s, .2), -900) + pop(check(540, 720, 2.6), ap(c.s, 1.4), 540, 720) },
    { say: 'Want a calculator on *your site?* Send me a *DM.*', art: c => endCard(c, { bg: '#EFEAFF', head: 'Answer the price question', accent: '#6C5BC4' }) },
  ] };
