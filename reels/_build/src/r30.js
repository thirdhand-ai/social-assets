// Reel 30: deep space, planet horizon. AI-built, human-checked websites.
const world = (c, o = {}) => {
  const { mood = 'smile', arm = 'wave' } = o;
  let s = sky([[0, '#05071C'], [.7, '#111A4A'], [1, '#27357A']]) + stars(70, c.T, 1500, 12);
  s += circ(900, 220, 90, '#F28C38', O) + ell(900, 220, 160, 30, 'none', 'stroke="#FFD9A0" stroke-width="14" transform="rotate(-18 900 220)"') + circ(130, 900, 38, '#6FE3C0', O5);
  s += ell(540, 2230, 960, 620, '#8C86B8', O) + ell(300, 1750, 110, 26, '#726B9E') + ell(900, 1830, 80, 20, '#726B9E') + ell(560, 1880, 60, 16, '#726B9E');
  s += at(800, 1440 + Math.sin(c.T * 2) * 18, 1, path('M-60 100 L-110 190 L-45 160 Z M60 100 L110 190 L45 160 Z', '#D93A4A', O) + path('M0 -200 C80 -120 80 40 60 150 H-60 C-80 40 -80 -120 0 -200 Z', '#E9EEF2', O) + circ(0, -55, 38, '#8FC1FF', O) + path(`M-34 158 Q0 ${250 + Math.sin(c.T * 20) * 30} 34 158 Z`, GOLD, O5));
  s += person(260, 1790, 1.25, { shirt: '#F4F3F1', pants: '#C9D2E6', style: 'cap', cap: '#2A73D9', skin: '#C68C62', mood, arm, T: c.T });
  return s + example(890, 1890);
};
const who = (c, head, hc, items) => pop(card(110, 230, 860, 690, { head, hc, hs: 50, hh: 120, inner: items.map((x, i) => tick(210, 465 + i * 150, x, ap(c.s, .4 + i * .55), { size: 52, max: 660, f: hc })).join('') }), ap(c.s, 0), 540, 575);
window.REEL = { n: 30, title: 'AI built it? Then what?', service: 'AI-built websites: how it works',
  caption: 'AI helps me build faster. It doesn\'t get the final say.\nI shape the site around your business, check it, and you review it before launch. Send me a DM.\n\n#aiwebsite #webdesign #smallbusinessowner #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'An *AI-built* website? Does a *person* even look at it?', art: c => world(c, { mood: 'flat', arm: 'hold' }) + pop(card(150, 280, 780, 540, { head: 'FAIR QUESTION', hc: '#4B3F8F', inner: t(540, 610, 'AI + who?', 120, INK, { max: 700 }) + t(540, 735, 'Yes, a person.', 56, GREEN) }), ap(c.s, .2), 540, 550) },
    { say: '*AI* helps me build the pages *faster.*', art: c => world(c) + pop(browser(110, 260, 860, 640, 'yourbusiness.com', [0, 1, 2, 3].map(i => rise(r(40, 40 + i * 125, i ? 780 : 780, 100, ['#2A73D9', '#E9EDF7', '#E9EDF7', '#1A845C'][i], 24), ap(c.s, .3 + i * .45), 60)).join('')), ap(c.s, 0), 540, 580) },
    { say: '*I* shape it around your *business* and check the *details.*', art: c => world(c) + who(c, 'MY JOB', BLUE, ['Fit it to your business', 'Check hours and links', 'Check it on a phone']) },
    { say: '*You* review it and tell me what to *change.*', art: c => world(c) + who(c, 'YOUR JOB', GREEN, ['Look it over', 'Point out changes', 'Say when it\'s ready']) },
    { say: 'Then we *launch,* and the finished site is yours after *final payment.*', art: c => world(c, { arm: 'up' }) + pop(card(150, 300, 780, 520, { head: 'LAUNCH', hc: '#D93A4A', inner: t(540, 590, 'You\'re live', 110, INK, { max: 700 }) + t(540, 720, 'Yours after final payment', 48, MUTE, { max: 700 }) }), ap(c.s, .2), 540, 560) },
    { say: 'Have *questions* about it? Send me a *DM.*', art: c => endCard(c, { bg: '#111A4A', dark: true, head: 'AI speed, human check', accent: '#B5651D' }) },
  ] };
