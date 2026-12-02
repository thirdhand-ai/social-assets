// Reel 11: rainy slate-blue afternoon coffee shop. AI chat assistant.
const rain = T => { let s = ''; for (let i = 0; i < 110; i++) { const x = (i * 173 - T * 120 % 1080 + 2160) % 1100, y = (i * 311 + T * 900) % 1900; s += line(`M${x} ${y} l-9 34`, '#BFE3F5', 4, 'opacity=".5"'); } return s; };
const cup = (x, y, s = 1) => at(x, y, s, path('M-40 -50 H40 L30 40 H-30 Z', WHITE, O5) + path('M38 -34 C76 -34 70 14 32 12', 'none', O5) + line('M-12 -66 q-14 -18 0 -34 M16 -66 q-14 -18 0 -34', WHITE, 6, 'opacity=".8"'));
const world = (c, o = {}) => {
  const { line_ = 3, mood = 'flat', arm = 'hold' } = o;
  let s = sky([[0, '#263A4F'], [.6, '#57738A'], [.82, '#93ABB9']]) + cloud(200 + c.T * 8, 180, 1.4, '#7F95A8', .8) + cloud(860 + c.T * 5, 120, 1.6, '#6B8296', .85) + cloud(520 - c.T * 6, 900, 1, '#7F95A8', .5) + skyline(1480, '#33495E', 'rgba(255,220,150,.4)');
  s += shopfront(330, 1690, 700, 570, { sign: 'RAINY DAY COFFEE', accent: '#1F6F6B', wall: '#F0E3CF', doorSign: 'OPEN', inside: cup(110, 190, 1.3) + cup(250, 200, 1) + r(0, 235, 440, 90, '#9A6A44', 0, O5) });
  s += r(-10, 1690, 1100, 240, '#4A5A6B', 0, O) + ell(240, 1830, 170, 20, '#7F99AE', 'opacity=".7"') + ell(800, 1880, 200, 22, '#7F99AE', 'opacity=".7"');
  s += person(180, 1800, 1.15, { shirt: '#F5A400', style: 'long', hair: '#14100E', skin: '#8D5A3B', apron: '#1F6F6B', mood, arm, T: c.T });
  return s + rain(c.T) + example(905, 1860, 'EXAMPLE CAFE');
};
const qs = ['Do you have oat milk?', 'Is there parking?', 'Are you open Sunday?', 'Do you have oat milk??'];
const chat = (c, msgs) => { let g = '', y = 130; msgs.forEach(([who, lines, d]) => { const h = lines.length * 49 + 40, me = who === 'u'; g += rise(r(me ? 250 : 30, y, 538, h, me ? BLUE : '#ECEEF4', 36) + lines.map((l, i) => t(me ? 519 : 299, y + 59 + i * 49, l, 38, me ? WHITE : INK, { wt: 700, max: 500 })).join(''), ap(c.s, d), 40); y += h + 26; }); return pop(card(114, 190, 850, 750, { head: 'CHAT ASSISTANT', hc: '#1F6F6B', inner: `<g transform="translate(130 200)">${g}</g>` }), ap(c.s, 0), 540, 560); };
window.REEL = { n: 11, title: 'The oat milk question', service: 'AI chat assistant',
  caption: '"Do you have oat milk?" Again.\nA chat assistant on your website can answer the common stuff and pass the rest to you. Send me a DM.\n\n#coffeeshop #cafeowner #aiautomation #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'How many times today did someone ask the *same question?*', art: c => world(c) + qs.map((q, i) => slide(bubble(i % 2 ? 390 : 80, 200 + i * 185, 610, [q], { size: 50, side: i % 2 ? 'r' : 'l' }), ap(c.s, .15 + i * .55), i % 2 ? 800 : -800)).join('') },
    { say: 'You\'re making *drinks,* there\'s a *line,* and the messages keep *coming.*', art: c => world(c) + [470, 580, 690].map((x, i) => rise(person(x + 330 - 180, 1800, 1.0, { shirt: ['#7C66D9', '#C23B4B', '#2A73D9'][i], arm: 'phone', T: c.T + i * .7, nh: true, face: -1, style: ['bun', 'cap', 'short'][i], skin: ['#E9B994', '#C68C62', '#8D5A3B'][i] }), ap(c.s, .2 + i * .5), 60)).join('') + pop(card(190, 300, 700, 470, { head: 'UNREAD', hc: '#A62F3B', inner: t(540, 640, String(3 + Math.floor(ap(c.s, .4, c.dur - 1) * 11)), 210, INK) + t(540, 725, 'messages', 46, MUTE) }), ap(c.s, 0), 540, 535) },
    { say: 'A *chat assistant* on your website can *answer* the common ones.', art: c => world(c, { mood: 'smile' }) + chat(c, [['u', ['Do you have oat milk?'], .4], ['a', ['Yes! Oat and almond.'], 1.1], ['u', ['Parking?'], 1.9], ['a', ['Free lot behind', 'the shop.'], 2.6]]) },
    { say: 'It uses *your* hours, *your* menu, and *your* answers.', art: c => world(c, { mood: 'smile' }) + [['Your hours', BLUE], ['Your menu', GREEN], ['Your answers', '#A9501F']].map(([x, col], i) => pop(card(150, 260 + i * 225, 780, 180, { inner: r(185, 295 + i * 225, 110, 110, col, 28) + check(240, 350 + i * 225, 1.1, col) + t(620, 374 + i * 225, x, 66, INK) }), ap(c.s, .2 + i * .7), 540, 350 + i * 225)).join('') },
    { say: 'And when it *shouldn\'t guess,* it passes the question *to you.*', art: c => world(c, { mood: 'smile', arm: 'phone' }) + chat(c, [['u', ['Can you cater a party', 'of 40 on Friday?'], .3], ['a', ['Good one! I\'ll send', 'this to the owner.'], 1.2]]) + pop(pill(540, 800, 'Sent to you', { f: GOLD, size: 54, w: 560, h: 120 }), ap(c.s, 2.3), 540, 800) },
    { say: 'Want one on *your site?* Send me a *DM.*', art: c => endCard(c, { bg: '#1F6F6B', dark: true, head: 'Fewer repeat questions', accent: '#B5651D' }) },
  ] };
