// Reel 28: bright map from above. Booking link on Google Business Profile.
const pin = (x, y, s, col) => at(x, y, s, ell(0, 4, 36, 10, '#000', 'opacity=".2"') + path('M0 0 C-20 -50 -70 -80 -70 -135 C-70 -180 -38 -205 0 -205 C38 -205 70 -180 70 -135 C70 -80 20 -50 0 0 Z', col, O) + circ(0, -135, 26, WHITE, O5));
const world = (c) => {
  let s = r(0, 0, 1080, 1920, '#CFE8C3') + path('M-20 240 Q400 420 300 820 T520 1400 T380 1940', 'none', 'stroke="#8FD0F0" stroke-width="130"');
  [[1180, 0], [1500, 1], [820, 0], [300, 1]].forEach(([y, i]) => { s += line(`M-20 ${y} L1100 ${y + (i ? -90 : 70)}`, '#FFFFFF', 54); });
  [160, 660, 920].forEach(x => s += line(`M${x} -20 L${x + 60} 1940`, '#FFFFFF', 46));
  [[60, 1240], [420, 1260], [780, 1250], [60, 1580], [770, 1600], [420, 90], [760, 100]].forEach(([x, y], i) => s += r(x, y, 170, 120, ['#F2C9A0', '#C9D2E6', '#F2B8C6'][i % 3], 18, O5));
  s += pin(250, 1470, .75, '#9AA4B8') + pin(880, 1500, .75, '#9AA4B8') + pin(540, 1740 - Math.abs(Math.sin(c.T * 3)) * 40, 1.7, '#D93A4A') + pill(540, 1810, 'Your business', { f: WHITE, size: 46, w: 480 });
  return s + example(900, 1885);
};
const profile = (c, btn, d) => pop(card(110, 220, 860, 700, { head: 'BUSINESS PROFILE', hc: NAVY, inner: t(540, 420, 'Maple Barber Co.', 66, INK, { max: 760 }) + t(540, 490, 'Open until 6 PM', 44, GREEN) + [['Call', 170], ['Directions', 425], ['Website', 680]].map(([x, px]) => r(px, 540, 230, 110, '#E3F2FD', 55, O5) + t(px + 115, 608, x, 36, INK, { max: 200 })).join('') + (btn ? pop(r(170, 700, 740, 140, BLUE, 70, O5) + t(540, 788, 'Book online', 62, WHITE), ap(c.s, d), 540, 770) : r(170, 700, 740, 140, GREY, 70) + t(540, 788, 'No booking link', 52, '#9AA4B8')) }), ap(c.s, 0), 540, 570);
window.REEL = { n: 28, title: 'Book me from the map', service: 'Booking page: Google Business Profile link',
  caption: 'Someone finds you on the map. Make the next step easy.\nI can set up a booking page and link it from your Google Business Profile. Send me a DM.\n\n#barbershop #googlebusinessprofile #onlinebooking #gainesvillefl #thirdhandai',
  scenes: [
    { say: 'Someone just *found you* on the *map.* Nice.', art: c => world(c) + pop(card(150, 260, 780, 520, { head: 'SEARCH', hc: BLUE, inner: r(200, 420, 680, 110, GREY, 55) + t(540, 490, 'barber near me', 52, INK) + t(540, 660, 'There you are.', 62, GREEN) }), ap(c.s, .1), 540, 520) },
    { say: 'But to *book,* they have to *call* during your hours.', art: c => world(c) + profile(c, false) },
    { say: 'A *booking link* on your profile lets them *pick a time.*', art: c => world(c) + profile(c, true, .8) + finger(760, 810, 1.1, c.s > 1.8 && c.s < 2.3) },
    { say: 'They see your *open slots* and choose *one.*', art: c => world(c) + pop(card(110, 220, 860, 700, { head: 'PICK A TIME', hc: GREEN, inner: ['9:00', '10:30', '12:00', '1:30', '3:00', '4:30'].map((x, i) => { const sel = i === 4 && ap(c.s, 1.6, .2) > .5; return pop(r(170 + (i % 2) * 390, 390 + Math.floor(i / 2) * 165, 350, 130, sel ? GOLD : '#E3F6EC', 30, O5) + t(345 + (i % 2) * 390, 475 + Math.floor(i / 2) * 165, x, 58, INK), ap(c.s, .2 + i * .15), 345 + (i % 2) * 390, 455 + Math.floor(i / 2) * 165); }).join('') }), ap(c.s, 0), 540, 570) },
    { say: 'Even when you\'re *closed,* the request can come *in.*', art: c => r(0, 0, 0, 0, 'none') + world(c) + r(0, 0, 1080, 1920, '#101B45', 0, 'opacity=".55"') + moon(920, 140, 56) + pop(card(150, 300, 780, 520, { head: '9:40 PM', hc: '#4B3F8F', inner: t(540, 550, 'New booking', 80, INK, { max: 700 }) + t(540, 660, 'Friday, 3:00', 58, MUTE) + pop(check(540, 740, 1.5), ap(c.s, 1.2), 540, 740) }), ap(c.s, .2), 540, 560) },
    { say: 'Want that *link* set up? Send me a *DM.*', art: c => endCard(c, { bg: '#E4F4DC', head: 'Found, then booked', accent: BLUE }) },
  ] };
