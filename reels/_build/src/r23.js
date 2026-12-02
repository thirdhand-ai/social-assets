// Reel 23: orange midday bike shop. Lead scoring.
const wheel_ = (x, y, rad, T) => circ(x, y, rad, 'none', `stroke="${INK}" stroke-width="18"`) + `<g transform="rotate(${T * 40} ${x} ${y})">` + [0, 45, 90, 135].map(a => line(`M${x - Math.cos(a * Math.PI / 180) * rad} ${y - Math.sin(a * Math.PI / 180) * rad} L${x + Math.cos(a * Math.PI / 180) * rad} ${y + Math.sin(a * Math.PI / 180) * rad}`, '#9AA4B8', 4)).join('') + `</g>` + circ(x, y, 11, INK);
const bike = (x, y, col, T) => { const d = `M${x - 110} ${y} L${x - 40} ${y - 105} H${x + 75} L${x} ${y} Z M${x - 40} ${y - 105} L${x} ${y} M${x + 75} ${y - 105} L${x + 110} ${y} M${x + 75} ${y - 105} L${x + 62} ${y - 150} H${x + 105} M${x - 40} ${y - 105} L${x - 50} ${y - 135}`; return wheel_(x - 110, y, 82, T) + wheel_(x + 110, y, 82, T) + line(d, INK, 22) + line(d, col, 12) + r(x - 85, y - 150, 66, 20, INK, 10); };
const world = (c, o = {}) => {
  const { mood = 'flat', arm = 'phone' } = o;
  let s = sky([[0, '#F2792E'], [.65, '#FBB867'], [1, '#FFEBCB']]) + sun(900, 180, 60, '#FFF0B3') + cloud(200 + c.T * 6, 190, .9, '#FFF0DC');
  s += r(40, 1170, 1000, 520, '#2F6F8F', 14, O) + r(190, 1200, 700, 100, NAVY, 24, O) + t(540, 1267, 'SPOKE & GEAR', 52, WHITE, { max: 640 });
  s += r(90, 1330, 900, 360, '#CDEBF5', 14, O);
  s += r(-10, 1690, 1100, 240, '#A89B91', 0, O) + bike(760, 1750, '#D93A4A', c.T);
  s += person(250, 1830, 1.25, { shirt: '#26304F', style: 'bun', hair: '#7A3E1D', skin: '#E9B994', apron: '#F2B441', mood, arm, T: c.T });
  return s + example(880, 1885, 'EXAMPLE SHOP');
};
const leads = [['Ari', 'Wants a bike fitted this week', 'Hot', '#D93A4A', 0], ['Dev', 'Asking about tune-up prices', 'Warm', '#F28C38', 1], ['Mo', 'Browsing, maybe next spring', 'Later', BLUE, 2]];
const row = (c, [who, txt, tag, col], i, d) => rise(r(150, 390 + i * 165, 780, 138, GREY, 30) + r(150, 390 + i * 165, 20, 138, col, 10) + t(205, 448 + i * 165, who, 44, INK, { a: 'start' }) + t(205, 500 + i * 165, txt, 30, MUTE, { a: 'start', wt: 700, max: 480 }) + (tag ? pop(pill(815, 459 + i * 165, tag, { f: col, ink: WHITE, size: 34, w: 190, h: 74 }), ap(c.s, d + .7 + i * .25), 815, 459 + i * 165) : ''), ap(c.s, d + i * .2), 40);
const list = (c, head, hc, rows) => pop(card(110, 230, 860, 690, { head, hc, inner: rows }), ap(c.s, 0), 540, 575);
window.REEL = { n: 23, title: 'Who do you call first?', service: 'AI automation: lead scoring',
  caption: 'Three new messages, one free minute. Who gets it?\nLead scoring can flag who looks ready to buy so you start there. You still make the call. Send me a DM.\n\n#bikeshop #leadgeneration #aiautomation #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'Three new *messages.* You have time for *one.*', art: c => world(c) + list(c, 'NEW TODAY', NAVY, leads.map(([a, b], i) => row({ s: c.s }, [a, b, '', '#9AA4B8'], i, .3)).join('')) },
    { say: 'Answer them in order, and the *ready buyer* might *wait.*', art: c => world(c, { mood: 'sad' }) + list(c, 'OLDEST FIRST', '#A62F3B', [leads[2], leads[1], leads[0]].map(([a, b], i) => row({ s: c.s }, [a, b, '', i === 2 ? '#D93A4A' : '#9AA4B8'], i, .2)).join('')) },
    { say: '*Lead scoring* can flag who sounds *ready to buy.*', art: c => world(c, { mood: 'smile' }) + list(c, 'SCORED', GREEN, leads.map((l, i) => row(c, l, i, .1)).join('')) },
    { say: 'You pick the *signals,* like timing and what they *asked for.*', art: c => world(c, { mood: 'smile' }) + list(c, 'YOUR SIGNALS', BLUE, ['Wants it this week', 'Asked to book', 'Named a service'].map((x, i) => tick(230, 460 + i * 160, x, ap(c.s, .4 + i * .6), { size: 56, max: 640, f: BLUE })).join('')) },
    { say: 'It sorts. *You* still decide who to *call.*', art: c => world(c, { mood: 'smile', arm: 'wave' }) + pop(card(150, 280, 780, 580, { head: 'START HERE', hc: '#D93A4A', inner: t(540, 530, 'Ari', 130, INK) + t(540, 610, 'This week', 52, MUTE) + pop(pill(540, 750, 'Call Ari', { f: GREEN, ink: WHITE, size: 56, w: 480, h: 120 }), ap(c.s, .8), 540, 750) }), ap(c.s, 0), 540, 570) },
    { say: 'Want help knowing where to *start?* Send me a *DM.*', art: c => endCard(c, { bg: '#FFEBCB', head: 'Start with the ready ones', accent: '#2F6F8F' }) },
  ] };
