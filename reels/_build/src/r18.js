// Reel 18: sunny yellow tiled kitchen, plumber with hands full. AI voice receptionist.
const ring = (x, y, k, T) => [0, 1, 2].map(i => { const p = (T * 1.4 + i / 3) % 1; return circ(x, y, 60 + p * 150, 'none', `stroke="${WHITE}" stroke-width="12" opacity="${(1 - p) * k}"`); }).join('');
const world = (c, o = {}) => {
  const { mood = 'flat', ringing = false, puddle = 1 } = o;
  let s = sky([[0, '#F7C948'], [.7, '#FBE08A'], [1, '#FFF0BC']]);
  for (let x = 0; x <= 1080; x += 135) s += line(`M${x} 1130 V1690`, '#E9B93A', 5);
  for (let y = 1130; y <= 1690; y += 112) s += line(`M0 ${y} H1080`, '#E9B93A', 5);
  s += r(440, 1330, 620, 60, '#E9EEF2', 12, O) + r(470, 1390, 560, 300, '#2F8F83', 6, O) + r(500, 1420, 250, 250, '#0F3B3A', 8, O) + r(780, 1420, 220, 250, '#38A596', 8, O) + circ(810, 1545, 11, GOLD, O5);
  s += path('M690 1330 V1230 Q690 1190 740 1190 H780 V1230', 'none', `stroke="${INK}" stroke-width="34" stroke-linejoin="round"`) + path('M690 1330 V1230 Q690 1190 740 1190 H780 V1230', 'none', 'stroke="#C9D2E6" stroke-width="20" stroke-linejoin="round"');
  s += line('M625 1420 V1530 Q625 1590 685 1590 H750', INK, 42) + line('M625 1420 V1530 Q625 1590 685 1590 H750', '#C9D2E6', 28);
  s += r(-10, 1690, 1100, 240, '#B97F4E', 0, O) + line('M0 1780 H1080 M0 1860 H1080', '#9C6B42', 5);
  s += ell(620, 1780, 190 * puddle, 28 * puddle, '#8FD0F5', 'opacity=".9"') + [0, 1].map(i => { const p = (c.T * 1.6 + i / 2) % 1; return ell(625, 1600 + p * 160, 9, 16, '#6BB8F0', `opacity="${puddle}"`); }).join('');
  s += person(260, 1820, 1.25, { shirt: '#2F5E8C', style: 'cap', cap: '#26304F', skin: '#8D5A3B', mood, arm: 'hold', T: c.T }) + line('M345 1600 L470 1545', INK, 30) + line('M345 1600 L470 1545', '#9AA4B8', 18) + circ(480, 1540, 30, 'none', `stroke="#9AA4B8" stroke-width="20"`);
  if (ringing) s += at(130, 1230, 1, ring(0, 0, 1, c.T) + `<g transform="rotate(${Math.sin(c.T * 30) * 9})">` + r(-44, -72, 88, 144, '#10192E', 18, O5) + r(-32, -58, 64, 110, '#8FC1FF', 8) + `</g>`);
  return s + example(900, 1850);
};
const call = (c, head, hc, inner) => pop(card(110, 230, 860, 690, { head, hc, inner }), ap(c.s, 0), 540, 575);
const bars = (c, y) => [...Array(15)].map((_, i) => { const h = 26 + Math.abs(Math.sin(c.T * 8 + i * 1.3)) * (i % 3 ? 90 : 55); return r(250 + i * 40, y - h / 2, 24, h, i % 2 ? BLUE : GREEN, 12); }).join('');
window.REEL = { n: 18, title: 'Hands full, phone ringing', service: 'AI voice receptionist',
  caption: 'Both hands under a sink and the phone starts ringing.\nAn AI voice receptionist can pick up, answer common questions and take a message. Try the Claire voice demo on my site, or send me a DM.\n\n#plumberlife #aivoice #smallbusinessowner #gainesvillefl #thirdhandai',
  scenes: [
    { say: '*Both hands* are busy, and your phone *won\'t stop ringing.*', art: c => world(c, { ringing: true }) + pop(card(190, 300, 700, 470, { head: 'INCOMING CALL', hc: BLUE, inner: t(540, 580, 'New number', 84, INK, { max: 640 }) + circ(420, 680, 55, '#A62F3B') + cross(420, 680, 1.1) + circ(660, 680, 55, GREEN) + check(660, 680, 1.1) }), ap(c.s, .2), 540, 535) },
    { say: 'Let it ring, and that caller may *try someone else.*', art: c => world(c, { mood: 'sad' }) + pop(card(190, 300, 700, 470, { head: 'MISSED CALL', hc: '#A62F3B', inner: cross(540, 555, 3) + t(540, 715, 'No message left', 56, MUTE, { max: 620 }) }), ap(c.s, .2), 540, 535) },
    { say: 'An *AI voice receptionist* can *pick up* for you.', art: c => world(c, { mood: 'smile' }) + call(c, 'AI RECEPTIONIST', GREEN, circ(540, 520, 120, '#E3F6EC', O5) + r(505, 440, 70, 110, NAVY, 35) + line('M470 515 Q470 590 540 590 Q610 590 610 515 M540 590 V625', INK, 12) + bars(c, 740) + t(540, 870, 'On the call', 54, MUTE)) },
    { say: 'It can *answer* common questions and *take a message.*', art: c => world(c, { mood: 'smile' }) + call(c, 'LIVE CALL', BLUE, [['Do you fix water heaters?', 'r', ['#ECEEF4', INK], .3], ['Yes, we do. Want to leave your details?', 'l', [GREEN, WHITE], 1.2]].map(([x, side, [f, ink], d], i) => rise(r(i ? 140 : 250, 390 + i * 230, 690, 180, f, 40) + (i ? ['Yes, we do. Want to', 'leave your details?'] : ['Do you fix', 'water heaters?']).map((l, j) => t(i ? 485 : 595, 462 + i * 230 + j * 62, l, 50, ink, { wt: 700, max: 620 })).join(''), ap(c.s, d), 40)).join('') + pop(pill(540, 840, 'Message taken', { f: GOLD, size: 46, w: 520 }), ap(c.s, 2.4), 540, 840)) },
    { say: 'You finish the job, then *call back* with the *details.*', art: c => world(c, { mood: 'smile', puddle: 1 - ap(c.s, 0, 1.6) }) + call(c, 'MESSAGE', GREEN, [['Name', 'Jordan'], ['Needs', 'Water heater'], ['Best time', 'After 4 PM']].map(([a, b], i) => rise(r(150, 380 + i * 140, 780, 114, GREY, 28) + t(190, 453 + i * 140, a, 40, MUTE, { a: 'start' }) + t(890, 453 + i * 140, b, 48, INK, { a: 'end' }), ap(c.s, .3 + i * .4), 40)).join('') + pop(pill(540, 850, 'Call back', { f: GREEN, ink: WHITE, size: 48, w: 440 }), ap(c.s, 1.8), 540, 850)) },
    { say: 'Want to *hear it?* Try the demo. Send me a *DM.*', art: c => endCard(c, { bg: '#FFF0BC', head: 'Meet your AI receptionist', accent: '#1F6F6B', btn: 'Try the voice demo' }) },
  ] };
