// Reel 7: snowy December night, locked shop. Old hours online -> Third Hand Care.
const snow = T => { let s = ''; for (let i = 0; i < 90; i++) { const x = (i * 263 + Math.sin(T + i) * 22) % 1080, y = (i * 149 + T * (50 + i % 4 * 22)) % 1900; s += circ(x, y, 3 + i % 4, WHITE, 'opacity=".75"'); } return s; };
const world = (c, o = {}) => {
  const { sign = 'CLOSED', px = 150, mood = 'sad', arm = 'phone', walk = null, face = 1 } = o;
  let s = sky([[0, '#0C1D3F'], [.6, '#24507A'], [.8, '#6E93B8']]) + stars(40, c.T, 800) + moon(930, 150, 58) + skyline(1560, '#1B3558', 'rgba(255,216,130,.45)');
  s += pine(90, 1650, 1.15, '#2F6B54', true) + pine(1010, 1650, .95, '#285E4B', true);
  s += shopfront(250, 1690, 590, 560, { sign: 'THE GIFT NOOK', accent: '#A62F3B', wall: '#EFE3D2', doorSign: sign, glass: sign === 'OPEN' ? '#FBE6B4' : '#4A5C7E', inside: r(40, 190, 90, 90, '#2F8F63', 8, O5) + r(75, 190, 20, 90, GOLD) + r(150, 150, 110, 130, '#C23B4B', 8, O5) + r(195, 150, 20, 130, WHITE) });
  for (let i = 0; i < 13; i++) s += line(`M${280 + i * 44} 1096 q22 26 44 0`, '#14223B', 4) + circ(302 + i * 44, 1115, 11, ['#FF6B6B', GOLD, '#4CC38A', '#7FB2FF'][i % 4], `opacity="${.6 + .4 * Math.abs(Math.sin(c.T * 3 + i))}"`);
  s += r(-10, 1690, 1100, 240, '#E9F1FA', 0, O) + ell(200, 1760, 160, 20, '#CBDDF0') + ell(820, 1820, 220, 24, '#CBDDF0');
  s += person(px, 1800, 1.12, { shirt: '#2F8F63', style: 'cap', cap: '#A62F3B', skin: '#8D5A3B', pants: '#3B2F4F', mood, arm, walk, face, T: c.T });
  return s + snow(c.T) + example(905, 1860, 'EXAMPLE SHOP');
};
const listing = (c, y, hrs, col, lab) => card(150, y, 780, 430, { head: 'YOUR WEBSITE', hc: col, inner: t(540, y + 200, lab, 44, MUTE) + t(540, y + 305, hrs, 92, INK) });
window.REEL = { n: 7, title: 'Wrong holiday hours', service: 'Third Hand Care (website updates)',
  caption: 'Your website said open. Your door said otherwise.\nWith Third Hand Care, text updates like holiday hours are covered. Send me a DM.\n\n#holidayhours #shoplocal #websitecare #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'Your website says you\'re open till *eight.*', art: c => world(c, { px: lerp(-80, 170, ease(ap(c.s, 0, 1.8))), walk: c.s < 1.8 ? c.T : null, mood: 'smile' }) + pop(listing(c, 300, 'Until 8 PM', NAVY, 'Open today'), ap(c.s, .2), 540, 515) },
    { say: 'Your customer drives over in the *cold* and finds a *locked door.*', art: c => world(c) + pop(card(190, 320, 700, 420, { head: 'TONIGHT', hc: '#A62F3B', inner: t(540, 610, '7:15', 170, INK) + t(540, 690, 'Closed at 5 for the holiday', 38, '#A62F3B', { max: 620 }) }), ap(c.s, .5), 540, 530) },
    { say: 'Nobody *updated* the *hours.*', art: c => world(c) + pop(listing(c, 300, 'Until 8 PM', '#A62F3B', 'Last updated in spring'), ap(c.s, 0), 540, 515) + pop(cross(900, 310, 1.9), ap(c.s, .7), 900, 310) },
    { say: 'With *Third Hand Care,* you send me the change and I *update it.*', art: c => world(c, { mood: 'smile' }) + slide(bubble(80, 260, 700, ['Closing at 5 on', 'Christmas Eve!'], { size: 54, f: '#E3EEFC' }), ap(c.s, .3), -700) + pop(listing(c, 530, 'Until 5 PM', GREEN, 'Christmas Eve'), ap(c.s, 1.8), 540, 745) + pop(check(900, 540, 1.8), ap(c.s, 2.5), 900, 540) },
    { say: 'It also covers *hosting,* *security,* and keeping an eye on your *forms.*', art: c => world(c, { sign: 'OPEN', mood: 'smile', arm: 'wave' }) + pop(card(130, 240, 820, 680, { head: 'THIRD HAND CARE', hc: GREEN, inner: ['Text updates', 'Image swaps', 'Hosting', 'Security and SSL', 'Form monitoring'].map((x, i) => tick(230, 420 + i * 108, x, ap(c.s, .3 + i * .35), { size: 50, max: 600 })).join('') }), ap(c.s, 0), 540, 580) },
    { say: 'Want someone looking after *your site?* Send me a *DM.*', art: c => endCard(c, { bg: '#E3EEFC', head: 'Your site, looked after', accent: GREEN }) + snow(c.T * .5) },
  ] };
