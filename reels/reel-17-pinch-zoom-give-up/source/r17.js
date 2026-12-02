// Reel 17: mint-and-cherry retro diner, midday. Mobile-friendly redesign.
const world = (c, o = {}) => {
  const { mood = 'flat', arm = 'phone' } = o;
  let s = sky([[0, '#7FD6C2'], [.6, '#C9F0E4'], [.8, '#FFF6E0']]) + sun(180, 170, 58, '#FFD45C') + cloud(760 + c.T * 6, 170, .9) + cloud(300 - c.T * 5, 930, .7);
  s += line('M935 1690 V1280', INK, 22) + r(825, 1180, 225, 124, '#D93A4A', 60, O) + t(937, 1266, 'EAT', 70, WHITE) + [...Array(9)].map((_, i) => circ(845 + i * 23, 1180, 8, (Math.floor(c.T * 4) + i) % 2 ? GOLD : WHITE)).join('');
  s += r(60, 1290, 780, 400, '#E9EEF2', 70, O) + r(60, 1350, 780, 46, '#D93A4A', 0, O5) + r(130, 1210, 640, 100, NAVY, 30, O) + t(450, 1278, 'SUNNY SIDE DINER', 50, WHITE, { max: 580 });
  for (let i = 0; i < 4; i++) s += r(110 + i * 150, 1430, 120, 150, '#FFE9B0', 20, O5);
  s += r(710, 1430, 100, 260, '#D93A4A', 20, O5);
  s += r(-10, 1690, 1100, 240, '#8C93A6', 0, O) + line('M40 1860 H1040', WHITE, 12, 'stroke-dasharray="70 50"');
  s += person(210, 1820, 1.2, { shirt: '#7C4DCC', style: 'short', hair: '#7A3E1D', skin: '#E9B994', mood, arm, T: c.T });
  return s + example(870, 1780, 'EXAMPLE DINER');
};
// desktop page squeezed onto a phone
const oldSite = (zoom, dx) => `<g transform="translate(${254 + dx} 380) scale(${zoom}) translate(-254 -380)">` + r(34, 250, 440, 270, '#EDEBE4', 0) + r(34, 250, 440, 36, '#6B7280') + t(254, 276, 'WELCOME TO OUR HOMEPAGE', 18, WHITE, { max: 420 }) + [...Array(12)].map((_, i) => r(48 + (i % 2) * 215, 302 + Math.floor(i / 2) * 22, 196 - (i % 3) * 20, 9, '#A7ABB8', 3)).join('') + t(120, 462, 'call: 555-0142', 11, BLUE) + t(300, 495, 'view menu.pdf', 11, BLUE) + `</g>`;
const goodSite = (c, d = 0) => r(0, 0, 508, 190, '#D93A4A') + t(254, 90, 'Sunny Side', 56, WHITE) + t(254, 148, 'DINER', 40, '#FFE9B0') + [['Call us', GREEN], ['See the menu', BLUE], ['Get directions', '#7C4DCC']].map(([x, col], i) => rise(r(40, 225 + i * 128, 428, 104, col, 52) + t(254, 292 + i * 128, x, 46, WHITE), ap(c.s, d + i * .4), 40)).join('') + t(254, 655, 'Hours: 7 AM to 3 PM', 36, INK);
window.REEL = { n: 17, title: 'Pinch, zoom, give up', service: 'Website redesign (mobile friendly)',
  caption: 'Pull up your own website on your phone. Be honest, would you stay?\nI rebuild outdated sites so people can find what they need fast. Send me a DM.\n\n#websiteredesign #dinerlife #smallbusinesswebsite #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'Open your website on your *phone.* Can you actually *read* it?', art: c => world(c) + pop(phone(270, 190, 540, 750, oldSite(1, 0)), ap(c.s, .1), 540, 565) },
    { say: '*Pinch. Zoom. Scroll* sideways. Hunt for the *number.*', art: c => { const z = 1 + ap(c.s, .1, .6) * 1.5 - ap(c.s, 2.3, .5) * .5, dx = Math.sin(c.s * 2.6) * 190; return world(c, { mood: 'sad' }) + phone(270, 190, 540, 750, oldSite(z, dx)) + finger(690, 640 + Math.sin(c.s * 5) * 40, 1.1, (c.s % 1) < .4); } },
    { say: 'A hungry customer *won\'t* work that hard.', art: c => world(c, { mood: 'sad', arm: 'down' }) + pop(card(190, 300, 700, 480, { head: 'PAGE CLOSED', hc: '#A62F3B', inner: cross(540, 560, 3) + t(540, 725, 'On to the next place', 46, MUTE, { max: 620 }) }), ap(c.s, .2), 540, 540) },
    { say: 'A *rebuilt* site puts *call, menu,* and *directions* right up front.', art: c => world(c, { mood: 'smile' }) + pop(phone(270, 190, 540, 750, goodSite(c, .5)), ap(c.s, 0), 540, 565) },
    { say: '*Big* text. *Big* buttons. *No* zooming.', art: c => world(c, { mood: 'smile' }) + slide(card(110, 330, 400, 480, { head: 'OLD', hc: '#6B7280', hs: 50, inner: [...Array(11)].map((_, i) => r(140, 470 + i * 28, 340 - (i % 3) * 40, 9, '#A7ABB8', 3)).join('') + cross(440, 770, 1.3) }), ap(c.s, 0), -600) + slide(card(570, 330, 400, 480, { head: 'NEW', hc: GREEN, hs: 50, inner: ['Call', 'Menu', 'Map'].map((x, i) => r(605, 460 + i * 100, 330, 80, [GREEN, BLUE, '#7C4DCC'][i], 40) + t(770, 514 + i * 100, x, 42, WHITE)).join('') + check(900, 770, 1.3) }), ap(c.s, .6), 600) },
    { say: 'Ready for a *refresh?* Send me a *DM.*', art: c => endCard(c, { bg: '#E2F7F0', head: 'Made for phones', accent: '#D93A4A' }) },
  ] };
