// Reel 9: road-trip map. The process after you say yes.
const steps = [['Discovery', BLUE, '#E3EEFC'], ['Content', GREEN, '#CFF0DD'], ['Design', '#7C4DCC', '#E9DEFA'], ['Review', '#A9501F', '#FBE3D0'], ['Launch', '#B03A5B', '#F9DCE4'], ['Care', '#1F7F83', '#D3F0F0']];
const road = 'M250 1920 C250 1760 820 1790 820 1640 C820 1500 240 1540 240 1400 C240 1290 640 1300 650 1210';
const pts = [[330, 1815], [770, 1690], [560, 1555], [260, 1430], [420, 1320], [650, 1225]];
const world = (c, from, to) => {
  const k = lerp(from, to, ease(ap(c.s, .1, 1.6))), i = Math.min(4, Math.floor(k)), f = k - i;
  let s = sky([[0, '#BDE8D8'], [.5, '#E8F7EC'], [.62, '#FFF3D6']]) + sun(150, 200, 66) + cloud(820 + c.T * 6, 210, .7) + cloud(180 + c.T * 8, 880, .5);
  s += hills(1230, '#9AD3A6', 110, 100) + hills(1330, '#7CC48C', 70, -80) + tree(110, 1700, .8, '#3F8A62', c.T) + tree(960, 1520, .75, '#4E9A6B', c.T) + pine(930, 1880, .8) + tree(990, 1300, .45, '#3F8A62', c.T) + pine(100, 1290, .42);
  s += line(road, INK, 112) + line(road, '#5B5468', 98) + line(road, '#FFE9A8', 7, 'stroke-dasharray="26 30"');
  const cx = lerp(pts[i][0], pts[i + 1][0], f), cy = lerp(pts[i][1], pts[i + 1][1], f);
  pts.forEach(([x, y], j) => { const on = j <= k + .05; s += line(`M${x + 70} ${y - 10} v-96`, INK, 9) + path(`M${x + 74} ${y - 106} h84 l-22 26 22 26 h-84 Z`, on ? steps[j][1] : '#C5CBDB', O5) + t(x + 108, y - 68, String(j + 1), 32, on ? WHITE : INK); });
  s += van(cx + Math.sin(c.T * 2.2) * 14, cy + 22 - Math.abs(Math.sin(c.T * 7)) * 9, .5, WHITE, BLUE, 'YOUR SITE', c.T);
  return s;
};
const stepCard = (c, n, title, body, inner) => { const [, col, soft] = steps[n]; return pop(card(110, 230, 860, 660, { head: `STEP ${n + 1}: ${title}`, hc: col, inner: r(150, 370, 780, 340, soft, 30) + inner + t(540, 800, body[0], 44, INK, { max: 780 }) + t(540, 852, body[1] || '', 36, MUTE, { max: 780, wt: 700 }) }), ap(c.s, .1, .4), 540, 560); };
window.REEL = { n: 9, title: 'You said yes. Now what?', service: 'The Third Hand website process',
  caption: 'Getting a website built shouldn\'t feel like a mystery.\nDiscovery, content, design, your review, launch, then Care. Send me a DM to start at step one.\n\n#webdesignprocess #smallbusinesswebsite #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'You want a *new website.* Here\'s what *happens next.*', art: c => world(c, 0, 0) + pop(card(150, 300, 780, 480, { head: 'YOUR NEW SITE', inner: t(540, 560, '6 stops', 130, INK) + t(540, 660, 'Start to finish, and after', 42, MUTE, { wt: 700 }) }), ap(c.s, .2), 540, 540) },
    { say: 'First, *discovery.* I learn your business and what you *actually need.*', art: c => world(c, 0, .35) + stepCard(c, 0, 'DISCOVERY', ['We talk it through', 'Your goals, your customers'], rise(bubble(190, 400, 480, ['What do you do?'], { size: 40 }), ap(c.s, .5)) + rise(bubble(420, 540, 470, ['Who calls you?'], { size: 40, side: 'r', f: '#17243F', ink: WHITE }), ap(c.s, 1.4))) },
    { say: 'Then we gather your *photos,* *services,* and *details.*', art: c => world(c, .35, 1) + stepCard(c, 1, 'CONTENT', ['You send the good stuff', 'Photos, services, hours'], [['#7FB2FF', -8], ['#FFD66B', 4], ['#F7A8A8', -3]].map(([f, a], i) => pop(at(320 + i * 220, 540, 1, r(-100, -120, 200, 240, WHITE, 12, O5) + r(-80, -100, 160, 150, f, 8) + path('M-80 50 L-20 -20 L20 20 L45 -5 L80 50 Z', GREEN) + circ(40, -62, 18, WHITE), a), ap(c.s, .4 + i * .45), 320 + i * 220, 540)).join('')) },
    { say: 'I *design* and *build* it, and you tell me what to *change.*', art: c => world(c, 1, 3) + stepCard(c, c.s < c.dur * .5 ? 2 : 3, c.s < c.dur * .5 ? 'DESIGN' : 'REVIEW', c.s < c.dur * .5 ? ['I design and build', 'Made around your business'] : ['You review it', 'Included revisions'], r(250, 400, 580, 280, WHITE, 18, O5) + r(250, 400, 580, 50, NAVY, 18) + rise(r(275, 470, 530, 90, BLUE, 12), ap(c.s, .4)) + [0, 1, 2].map(i => rise(r(275 + i * 182, 580, 166, 76, ['#CFF0DD', '#FFE6A8', '#F9DCE4'][i], 12), ap(c.s, .8 + i * .25))).join('') + (c.s > c.dur * .5 ? pop(pill(720, 470, 'Bigger photo?', { size: 34, h: 70 }), ap(c.s, c.dur * .5 + .3), 720, 470) : '')) },
    { say: 'We *launch.* Then *Third Hand Care* keeps it *looked after.*', art: c => { const care = c.s > c.dur * .45; return world(c, 3, 5) + (care ? stepCard({ s: c.s - c.dur * .45 }, 5, 'CARE', ['Not one and done', 'Hosting, security, updates'], check(540, 540, 3.2, '#1F7F83')) : stepCard(c, 4, 'LAUNCH', ['Your site goes live', 'On your own domain'], pop(pill(540, 540, 'LIVE', { f: '#B03A5B', ink: WHITE, size: 90, w: 420, h: 170 }), ap(c.s, .5), 540, 540) + [[240, 430], [850, 450], [270, 650], [820, 650], [540, 400]].map(([x, y], i) => pop(star(x, y, 28), ap(c.s, .7 + i * .1), x, y)).join(''))); } },
    { say: 'Ready for *step one?* Send me a *DM.*', art: c => endCard(c, { bg: '#CFF0DD', head: 'Start at step one', accent: BLUE }) },
  ] };
