// Reel 16: golden-hour workshop. Quote calculator with photo upload.
const tool = (x, y, kind) => kind === 0 ? line(`M${x} ${y} V${y + 130}`, '#8A5A36', 22) + r(x - 50, y - 26, 100, 44, '#9AA4B8', 8, O5) : kind === 1 ? path(`M${x - 90} ${y} H${x + 60} L${x + 90} ${y + 60} H${x - 90} Z`, '#C9D2E6', O5) + r(x - 130, y - 6, 56, 76, '#D9542E', 16, O5) : line(`M${x} ${y} V${y + 130}`, '#9AA4B8', 24) + circ(x, y - 6, 34, 'none', `stroke="#9AA4B8" stroke-width="22"`);
const world = (c, o = {}) => {
  const { mood = 'smile', arm = 'down' } = o;
  let s = sky([[0, '#F29E4C'], [.5, '#F7C873'], [.8, '#FBE8C0']]);
  s += r(60, 1160, 960, 530, '#B98455', 16, O); for (let i = 1; i < 8; i++) s += line(`M${60 + i * 120} 1166 V1684`, '#9C6B42', 5);
  s += tool(180, 1220, 0) + tool(480, 1240, 1) + tool(690, 1235, 2) + tool(900, 1220, 0);
  s += r(-10, 1690, 1100, 240, '#7C5B45', 0, O);
  s += r(430, 1540, 560, 46, '#E0B27C', 10, O) + r(480, 1586, 36, 200, '#8A5A36', 4, O) + r(900, 1586, 36, 200, '#8A5A36', 4, O);
  s += r(560, 1420, 70, 120, '#7C66D9', 10, O5) + r(660, 1470, 130, 70, '#2F8F83', 10, O5) + path('M820 1540 V1380 H960 V1540', 'none', O);
  s += person(220, 1830, 1.25, { shirt: '#2F5E8C', style: 'cap', cap: '#D9542E', skin: '#C68C62', mood, arm, apron: '#6B4A33', T: c.T });
  return s + example(870, 1840, 'EXAMPLE SHOP');
};
const photo = (x, y, w, h) => r(x, y, w, h, '#BFE3F5', 22, O5) + path(`M${x + 30} ${y + h - 20} L${x + w * .28} ${y + h * .45} H${x + w * .72} L${x + w - 30} ${y + h - 20} Z`, '#9AA4B8', O5) + r(x + w * .36, y + h * .2, w * .28, h * .25, '#C25545', 8, O5) + line(`M${x + w * .45} ${y + h * .5} L${x + w * .52} ${y + h * .68} L${x + w * .47} ${y + h * .82}`, INK, 6);
window.REEL = { n: 16, title: 'Can you send a photo?', service: 'Quote Calculator with photo upload',
  caption: 'Half of quoting is just trying to picture the job.\nA quote tool can collect photos and details with the request. Send me a DM.\n\n#handyman #contractorlife #quotes #gainesvillefl #thirdhandai',
  scenes: [
    { say: '"How much to *fix* this?" Fix *what,* exactly?', art: c => world(c, { mood: 'flat', arm: 'phone' }) + slide(bubble(120, 300, 840, ['How much to', 'fix my thing?'], { size: 72 }), ap(c.s, .1), -900) + pop(t(540, 810, '?', 270, WHITE, { extra: `stroke="${INK}" stroke-width="16" paint-order="stroke"` }), ap(c.s, 1.3), 540, 720) },
    { say: 'Then comes the *back and forth* for *photos* and *details.*', art: c => world(c, { mood: 'sad', arm: 'phone' }) + [['Got a photo?', 'l'], ['Which side?', 'r'], ['Sorry, just saw this', 'l'], ['How big is it?', 'r']].map(([x, side], i) => slide(bubble(side === 'l' ? 90 : 390, 220 + i * 180, 600, [x], { size: 50, side }), ap(c.s, .15 + i * .55), side === 'l' ? -800 : 800)).join('') },
    { say: 'A *quote form* can ask for a *photo* right *up front.*', art: c => world(c) + pop(phone(270, 190, 540, 750, t(254, 110, 'Get a quote', 52, INK) + rise(photo(44, 150, 420, 280), ap(c.s, 1.1)) + tick(80, 495, 'Photo added', ap(c.s, 1.8), { size: 42, max: 330 }) + r(44, 550, 420, 100, BLUE, 50) + t(254, 614, 'Send request', 42, WHITE)), ap(c.s, 0), 540, 565) },
    { say: 'It asks your *questions,* and can offer *add-ons* too.', art: c => world(c) + pop(card(110, 230, 860, 690, { head: 'QUOTE FORM', hc: BLUE, inner: [['What needs fixing?', 'Porch step'], ['Inside or outside?', 'Outside']].map(([q, a], i) => rise(t(170, 410 + i * 150, q, 40, MUTE, { a: 'start' }) + r(170, 430 + i * 150, 740, 82, GREY, 22) + t(200, 485 + i * 150, a, 42, INK, { a: 'start' }), ap(c.s, .4 + i * .6), 40)).join('') + rise(t(170, 720, 'Add-on', 40, MUTE, { a: 'start' }), ap(c.s, 1.8), 40) + pop(r(170, 745, 740, 100, '#E3F6EC', 24, O5) + check(230, 795, .9, GREEN) + t(580, 810, 'Repaint after repair', 42, INK, { max: 560 }), ap(c.s, 2.1), 540, 795) }), ap(c.s, 0), 540, 575) },
    { say: 'The request lands *with you,* and they get an *auto reply.*', art: c => world(c, { arm: 'phone' }) + slide(card(110, 220, 860, 400, { head: 'NEW REQUEST', hc: GREEN, inner: photo(150, 355, 300, 220) + t(490, 430, 'Porch step', 54, INK, { a: 'start' }) + t(490, 500, 'Outside', 42, MUTE, { a: 'start' }) + t(490, 560, '+ repaint', 42, GREEN, { a: 'start' }) }), ap(c.s, .1), -900) + slide(bubble(250, 680, 720, ['Got your request!', 'I\'ll be in touch.'], { size: 52, side: 'r', f: BLUE, ink: WHITE }), ap(c.s, 1.7), 900) },
    { say: 'Want quote requests that come *complete?* Send me a *DM.*', art: c => endCard(c, { bg: '#FBE8C0', head: 'See the job first', accent: '#B5651D' }) },
  ] };
