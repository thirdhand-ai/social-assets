// Reel 8: orange sunset driveway being pressure washed. Review requests.
const drive = 'M290 1560 H800 L1010 1920 H70 Z';
const world = (c, clean, o = {}) => {
  const { vanX = 880, wash = false, wx = 420, owner = true, cust = true, arm = 'hold', carm = 'down' } = o;
  let s = sky([[0, '#5B3FA0'], [.4, '#C45C8E'], [.68, '#FF9B6A'], [.8, '#FFD58A']]) + sun(180, 1230, 90, '#FFE08A') + cloud(700 + c.T * 6, 200, .8, '#FFD9E2', .6) + cloud(150 + c.T * 4, 760, .6, '#FFD9E2', .5);
  s += hills(1400, '#7A4B83', 90) + house(430, 1560, 1.05, '#FFF0D6', '#7B3F5C', '#2F8F83') + tree(80, 1590, 1.05, '#5E8F5A', c.T);
  s += r(-10, 1558, 1100, 370, '#6FA35E', 0, O) + path(drive, '#8C8478', O);
  const edge = lerp(40, 1040, clean);
  s += `<clipPath id="cl"><rect x="0" y="1500" width="${edge}" height="420"/></clipPath><g clip-path="url(#cl)">` + path(drive, '#E4E1D9', O) + line('M545 1565 V1915 M215 1720 H880', '#C7C3B8', 6) + `</g>`;
  s += van(vanX, 1700, .72, '#F2F4F8', BLUE, 'SUDS CO.', 0);
  if (cust) s += person(150, 1790, 1.1, { shirt: '#7C66D9', style: 'bun', skin: '#E9B994', arm: carm, T: c.T });
  if (owner) { s += person(wx, 1830, 1.12, { shirt: '#2A73D9', style: 'cap', cap: '#26304F', skin: '#8D5A3B', arm, T: c.T });
    if (wash) { s += line(`M${wx + 70} 1650 L${wx + 150} 1760`, INK, 14); for (let i = 0; i < 16; i++) { const k = (c.T * 2.4 + i / 16) % 1; s += circ(wx + 150 + k * 150 + Math.sin(i) * 20, 1760 + k * 80 + (i % 5 - 2) * 18 * k, 5 + k * 8, '#CDEFFF', `opacity="${1 - k * .7}"`); } } }
  return s + example(900, 1870);
};
const stars5 = (cx, y, c, d, rad = 52) => [0, 1, 2, 3, 4].map(i => pop(star(cx + (i - 2) * (rad * 2.4), y, rad), ap(c.s, d + i * .14), cx + (i - 2) * (rad * 2.4), y)).join('');
window.REEL = { n: 8, title: 'The review that never happened', service: 'AI automation: review requests',
  caption: 'Great job, happy customer, zero review.\nAn automatic request after the job gives them an easy link while it\'s still fresh. Send me a DM.\n\n#pressurewashing #googlereviews #smallbusinessowner #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'You just made this driveway look *brand new.*', art: c => world(c, ease(ap(c.s, .2, c.dur - 1)), { wash: true, wx: lerp(300, 560, c.p), cust: false }) + pop(card(190, 300, 700, 380, { head: 'JOB STATUS', hc: GREEN, inner: check(540, 500, 2) + t(540, 630, 'Done', 70, INK) }), ap(c.s, c.dur - 1.2), 540, 490) },
    { say: 'Your customer *loves* it. Then you both *get on with your day.*', art: c => world(c, 1, { vanX: 860 + ease(ap(c.s, 1.7, 1.6)) * 500, owner: c.s < 1.7, carm: 'wave', arm: 'wave' }) + pop(bubble(120, 360, 640, ['Wow, it looks', 'amazing!'], { size: 66 }), ap(c.s, .25), 440, 480) + rise(t(820, 760, '♥', 150, '#E8486F', { extra: `stroke="${INK}" stroke-width="8" paint-order="stroke"` }), ap(c.s, .8)) },
    { say: 'A week later, that *review* still isn\'t *written.*', art: c => world(c, 1, { owner: false }) + pop(card(130, 280, 820, 600, { head: 'YOUR REVIEWS', inner: [-2, -1, 0, 1, 2].map(i => star(540 + i * 130, 520, 52, '#E3E6EF')).join('') + t(540, 690, 'No new reviews', 56, INK) + t(540, 770, 'since the job', 40, MUTE, { wt: 700 }) }), ap(c.s, 0), 540, 580) },
    { say: 'So set up an *automatic request* that goes out *after the job.*', art: c => world(c, 1, { owner: false, carm: 'phone' }) + [['Job marked done', GREEN], ['Text goes out', BLUE], ['Customer gets your link', '#A9501F']].map(([x, col], i) => rise(card(140, 260 + i * 230, 800, 150, { body: col, inner: circ(235, 335 + i * 230, 44, WHITE) + t(235, 353 + i * 230, String(i + 1), 50, INK) + t(590, 352 + i * 230, x, 48, WHITE, { max: 560 }) }), ap(c.s, .2 + i * .8)) + (i < 2 ? rise(line(`M540 ${420 + i * 230} v60 m-24 -24 l24 24 l24 -24`, WHITE, 14), ap(c.s, .7 + i * .8), 10) : '')).join('') },
    { say: 'One *simple link.* They tap, leave a *review,* and that\'s it.', art: c => world(c, 1, { owner: false, carm: 'phone' }) + pop(phone(240, 200, 600, 740, t(284, 150, 'How did we do?', 52, INK) + rise(r(60, 520, 448, 120, c.s > 2.2 ? GREEN : BLUE, 60) + t(284, 596, c.s > 2.2 ? 'Posted!' : 'Post review', 46, WHITE), ap(c.s, .3))), ap(c.s, 0), 540, 570) + stars5(540, 520, c, .9, 40) + (c.s > 1.5 ? finger(690, lerp(900, 800, ease(ap(c.s, 1.5, .6))), 1, ap(c.s, 2.0, .2) * (1 - ap(c.s, 2.3, .3))) : '') },
    { say: 'Want that running for *your business?* Send me a *DM.*', art: c => endCard(c, { bg: '#FFE9C7', head: 'Ask while it\'s fresh', accent: '#B8456B' }) + stars5(540, 1650, c, .8, 44) },
  ] };
