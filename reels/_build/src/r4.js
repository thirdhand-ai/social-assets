// Reel 4: sunny park + taco truck. Facebook page only vs website.
const world = (c, queue = true) => {
  let s = sky([[0, '#4FA8E0'], [.5, '#A9DDF2'], [.75, '#FDF0C8']]) + sun(900, 250, 70);
  s += cloud(160 + c.T * 9, 330, 1) + cloud(820 + c.T * 6, 640, .7) + cloud(-60 + c.T * 12, 820, .55);
  s += hills(1420, '#8CCB7A', 110) + hills(1520, '#6BB566', 80, 140) + tree(80, 1580, 1.25, '#4E9A6B', c.T) + tree(1010, 1560, 1.05, '#3F8A62', c.T);
  // truck
  s += at(640, 1690, 1, r(-330, -400, 560, 330, '#F28C38', 30, O) + path('M230 -300 H300 Q330 -300 345 -270 L385 -190 Q392 -178 392 -160 V-70 H230 Z', '#F28C38', O) + path('M262 -272 H305 L348 -186 H262 Z', '#BFE3F5', O5)
    + r(-290, -300, 330, 150, '#FBE6B4', 14, O) + awning(-300, -318, 350, '#2F8F83', 7, 62) + '<svg x="-290" y="-300" width="330" height="146" viewBox="-290 -300 330 146">' + person(-190, -50, .62, { T: c.T, nh: true, arm: 'wave', style: 'cap', cap: '#2F8F83', shirt: '#2F8F83', skin: '#9C6644' }) + '</svg>'
    + r(-292, -158, 334, 22, '#9A5B2E', 8, O5) + r(-320, -392, 540, 62, NAVY, 16) + t(-50, -350, 'MAPLE STREET TACOS', 36, WHITE, { max: 500 })
    + t(130, -230, 'TACOS', 42, WHITE) + path('M82 -170 Q130 -240 178 -170 Z', '#FFD66B', O5) + wheel(-200, -64, 56) + wheel(280, -64, 56));
  s += ground(1690, '#C9B79A', '#5B5468', '#C9C1CF') + example(930, 1250);
  return s;
};
const feed = (off) => { let s = r(0, 0, 528, 1000, '#E9EBF2'); const posts = [['Closed Friday!', '#F7C6C7', '3 weeks ago'], ['Who remembers this?', '#C7E3F7', '2 months ago'], ['Throwback photo', '#D9D2F5', '4 months ago'], ['SPRING FLYER', '#CDEBC5', 'Last April'], ['New napkins!', '#FBE3B0', 'Last March']];
  posts.forEach(([a, col, d], i) => { const y = 90 + i * 300 - off; s += r(18, y, 492, 276, WHITE, 26) + circ(66, y + 46, 26, '#F28C38') + r(106, y + 28, 190, 16, '#C5CBDB', 8) + t(106, y + 74, d, 25, MUTE, { a: 'start', wt: 600 }) + r(38, y + 98, 452, 160, col, 18) + t(264, y + 192, a, 38, INK, { max: 420 }); }); return s; };
window.REEL = { n: 4, title: 'Just a Facebook page?', service: 'Custom websites',
  caption: '"What time do you close?" shouldn\'t take a five-minute scroll.\nKeep your page for updates and let a website handle the answers. Send me a DM and let\'s build yours.\n\n#smallbusinesswebsite #foodtruck #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'Is your *whole business* living on a *Facebook page?*', art: c => world(c) + pop(card(190, 250, 700, 620, { head: 'MAPLE STREET TACOS', hc: '#3B5998', inner: circ(540, 500, 96, '#F28C38', O) + path('M478 530 Q540 428 602 530 Z', '#FFD66B', O5) + t(540, 670, 'Social page', 56) + pill(405, 768, 'Posts', { f: '#E9EBF2', w: 220 }) + pill(675, 768, 'Photos', { f: '#E9EBF2', w: 220 }) }), ap(c.s, .1, .45), 540, 560) },
    { say: 'A new customer wants your *menu* and your *hours.*', art: c => world(c) + person(lerp(-90, 190, ease(ap(c.s, 0, 1.6))), 1772, 1.15, { T: c.T, walk: c.s < 1.6 ? c.T : null, arm: 'phone', shirt: '#7C66D9' })
      + slide(bubble(90, 280, 600, ['What time do', 'you close?'], { size: 56 }), ap(c.s, .5), -300) + slide(bubble(390, 580, 600, ['Do you have', 'veggie tacos?'], { size: 56, side: 'r', f: '#FFE6A8' }), ap(c.s, 1.3), 300) },
    { say: 'So they *scroll.* Past old posts, old photos, and a *flyer from spring.*', art: c => world(c) + pop(phone(260, 200, 560, 740, feed(ease(ap(c.s, .5, c.dur - 1.4)) * 620)), ap(c.s, 0), 540, 570)
      + (c.s > .5 ? finger(790, 760 - ((c.s * 380) % 260), .9) : '') },
    { say: 'A *website* puts the answers *right up front.*', art: c => world(c) + pop(browser(90, 230, 900, 690, 'maplestreettacos (example)', r(0, 0, 900, 190, '#F28C38') + t(450, 122, 'Maple Street Tacos', 62, WHITE)
      + [['MENU', 'Tacos, bowls, veggie options', GREEN], ['HOURS', 'Tue to Sun, 11 to 8', BLUE], ['FIND US', 'Where the truck is today', '#A9501F']].map(([h, d, col], i) => slide(r(36, 218 + i * 124, 828, 108, GREY, 24) + r(36, 218 + i * 124, 230, 108, col, 24) + t(151, 286 + i * 124, h, 38, WHITE) + t(565, 284 + i * 124, d, 34, INK, { max: 560, wt: 700 }), ap(c.s, .4 + i * .45), 900)).join('')), ap(c.s, 0), 540, 570) },
    { say: 'Keep the page for *updates.* Let your site do the *explaining.*', art: c => world(c)
      + slide(card(70, 300, 450, 540, { head: 'PAGE', hc: '#3B5998', hs: 52, inner: ['Daily specials', 'New photos', 'Quick news'].map((x, i) => tick(130, 500 + i * 120, x, ap(c.s, .4 + i * .25), { size: 36, max: 330, f: '#3B5998' })).join('') }), ap(c.s, 0), -500)
      + slide(card(560, 300, 450, 540, { head: 'WEBSITE', hc: GREEN, hs: 52, inner: ['Menu', 'Hours', 'Location'].map((x, i) => tick(620, 500 + i * 120, x, ap(c.s, 1.5 + i * .25), { size: 40, max: 330 })).join('') }), ap(c.s, 1.2), 500) },
    { say: 'Want one for *your business?* Send me a *DM.*', capY: 1060, art: c => endCard(c, { bg: '#FDF0C8', head: 'Websites, built for you', accent: GREEN }) },
  ] };
