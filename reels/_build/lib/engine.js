// Shared art + timing engine for @thirdhandai animated Reels (1080x1920).
// A reel file sets window.REEL = {n, slug, title, service, caption, scenes:[{say, art(c), dur?}]}
// Captions: wrap key words in *asterisks* (shown gold). Morning timing: window.TIMING = [{dur, words:[startSec,...]}]
const W = 1080, H = 1920, INK = '#17243F', GOLD = '#FFC93C', WHITE = '#FDFEFC', NAVY = '#17243F';
const BLUE = '#2A73D9', GREEN = '#1A845C', GREY = '#F4F3F1', MUTE = '#4A5470';
const O = `stroke="${INK}" stroke-width="7" stroke-linejoin="round" stroke-linecap="round"`;
const O5 = `stroke="${INK}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"`;
const r = (x, y, w, h, f, rx = 0, a = '') => `<rect x="${x}" y="${y}" width="${Math.max(0, w)}" height="${Math.max(0, h)}" rx="${rx}" fill="${f}" ${a}/>`;
const circ = (x, y, rad, f, a = '') => `<circle cx="${x}" cy="${y}" r="${Math.max(0, rad)}" fill="${f}" ${a}/>`;
const ell = (x, y, rx, ry, f, a = '') => `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${f}" ${a}/>`;
const path = (d, f = 'none', a = '') => `<path d="${d}" fill="${f}" ${a}/>`;
const line = (d, col = INK, w = 7, a = '') => `<path d="${d}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${a}/>`;
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const _cv = document.createElement('canvas').getContext('2d');
const tw = (s, size, wt = 800) => { _cv.font = `${wt} ${size}px Montserrat`; return _cv.measureText(s).width; };
const fit = (s, size, max, wt = 800) => Math.min(size, size * max / Math.max(1, tw(s, size, wt)));
function t(x, y, s, size, fill = INK, o = {}) {
  const { wt = 800, a = 'middle', max = 0, extra = '' } = o;
  const sz = max ? fit(s, size, max, wt) : size;
  return `<text x="${x}" y="${y}" font-family="Montserrat" font-weight="${wt}" font-size="${sz}" fill="${fill}" text-anchor="${a}" ${extra}>${esc(s)}</text>`;
}
// ---- animation helpers
const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const ap = (s, start, dur = .35) => clamp((s - start) / dur);           // 0..1 appear
const ease = k => 1 - Math.pow(1 - k, 3);
const back = k => { const c = 1.7; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); };
const lerp = (a, b, k) => a + (b - a) * k;
const at = (x, y, s, inner, rot = 0) => `<g transform="translate(${x} ${y}) rotate(${rot}) scale(${s})">${inner}</g>`;
function pop(inner, k, cx, cy) { if (k <= 0) return ''; const s = .6 + .4 * back(k); return `<g opacity="${clamp(k * 2)}" transform="translate(${cx} ${cy}) scale(${s}) translate(${-cx} ${-cy})">${inner}</g>`; }
const rise = (inner, k, dist = 80) => k <= 0 ? '' : `<g opacity="${clamp(k * 1.6)}" transform="translate(0 ${(1 - ease(k)) * dist})">${inner}</g>`;
const slide = (inner, k, dx = 300) => k <= 0 ? '' : `<g opacity="${clamp(k * 1.6)}" transform="translate(${(1 - ease(k)) * dx} 0)">${inner}</g>`;
// ---- gradients / sky
let _gid = 0;
function grad(stops, x2 = 0, y2 = 1) { const id = 'g' + (_gid++); return { id, def: `<linearGradient id="${id}" x1="0" y1="0" x2="${x2}" y2="${y2}">${stops.map(([o, c]) => `<stop offset="${o}" stop-color="${c}"/>`).join('')}</linearGradient>`, url: `url(#${id})` }; }
function gr(x, y, w, h, stops, rx = 0, a = '') { const g = grad(stops); return g.def + r(x, y, w, h, g.url, rx, a); }
const mix = (c1, c2, k) => { const p = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)); const a = p(c1), b = p(c2); return '#' + a.map((v, i) => Math.round(lerp(v, b[i], clamp(k))).toString(16).padStart(2, '0')).join(''); };
const sky = stops => gr(0, 0, W, H, stops);
const shade = (y = 1700, op = .75) => gr(0, y, W, H - y, [[0, 'rgba(10,8,20,0)'], [1, `rgba(10,8,20,${op})`]]);
const cloud = (x, y, s = 1, f = WHITE, op = .9) => at(x, y, s, `<g opacity="${op}">${ell(0, 0, 110, 44, f)}${circ(-40, -26, 46, f)}${circ(34, -36, 56, f)}${circ(82, -8, 34, f)}</g>`);
const sun = (x, y, rad = 80, f = '#FFD66B') => circ(x, y, rad * 1.7, f, 'opacity=".22"') + circ(x, y, rad, f);
const moon = (x, y, rad = 60) => circ(x, y, rad * 1.8, '#FFF3C4', 'opacity=".12"') + circ(x, y, rad, '#FFF3C4') + circ(x - 18, y - 10, 10, '#EBDDA6') + circ(x + 20, y + 18, 14, '#EBDDA6');
const stars = (n, T, ymax = 900, seed = 3) => { let o = ''; for (let i = 0; i < n; i++) { const x = (i * 397 * seed) % 1060 + 10, y = (i * 211 + 57 * seed) % ymax; o += circ(x, y, 3 + i % 3, WHITE, `opacity="${.35 + .45 * Math.abs(Math.sin(T * 1.3 + i))}"`); } return o; };
function skyline(base, fill, win = 'rgba(255,220,150,.35)', shift = 0) {
  const b = [[-20, 150, 250], [150, 190, 330], [360, 130, 230], [505, 200, 310], [730, 150, 210], [860, 260, 290]];
  return b.map(([x, w, h], i) => { let s = r(x + shift, base - h, w, h + 40, fill, 10); for (let yy = base - h + 36; yy < base - 40; yy += 70) for (let xx = x + 26; xx < x + w - 44; xx += 62) if ((xx + yy + i) % 3) s += r(xx + shift, yy, 28, 36, win, 6); return s; }).join('');
}
const hills = (y, f, amp = 90, off = 0) => path(`M0 ${y} C${220 + off} ${y - amp} ${430 + off} ${y + amp * .4} ${620 + off} ${y - amp * .3} S${960} ${y - amp} 1080 ${y - amp * .2} V1920 H0 Z`, f);
const tree = (x, y, s = 1, leaf = '#4E9A6B', T = 0) => at(x, y, s, r(-16, -120, 32, 124, '#8A5A36', 8, O5) + `<g transform="rotate(${Math.sin(T * 1.4 + x) * 1.4} 0 -110)">` + path('M-95 -150 C-130 -220 -70 -270 -35 -250 C-30 -320 50 -320 55 -252 C110 -265 140 -190 92 -150 C120 -100 50 -70 15 -100 C-20 -62 -105 -85 -95 -150 Z', leaf, O5) + `</g>`);
const pine = (x, y, s = 1, f = '#2F6B54', snow = false) => at(x, y, s, r(-14, -50, 28, 54, '#6E4A32', 4, O5) + path('M0 -300 L70 -200 H34 L100 -120 H52 L120 -40 H-120 L-52 -120 H-100 L-34 -200 H-70 Z', f, O5) + (snow ? path('M0 -300 L48 -231 Q20 -215 0 -236 Q-22 -214 -48 -231 Z', WHITE) : ''));
function ground(y, walk = '#8D7384', road = '#3B2C45', dash = '#7A6A80') { let s = r(-10, y, 1100, 110, walk, 0, O) + r(-10, y + 110, 1100, H - y, road, 0, O); for (let x = 40; x < W; x += 200) s += r(x, y + 200, 96, 14, dash, 7); return s; }
// ---- people. (x,y)=feet. o: shirt, pants, skin, hair, style(short|long|bun|cap|beard), walk(phase), face(1|-1), arm(down|wave|phone|up|hold), mood(smile|sad|flat)
function person(x, y, s = 1, o = {}) {
  const live = o.T !== undefined, T = o.T || 0;
  if (live && !o.nh && window.HERO) { const h = window.HERO; x += h.dx; if (h.walking) o = { ...o, walk: T, face: h.dir ? h.dir : o.face }; }
  const m = (f, a, ph = 0) => live ? Math.sin(T * f + ph) * a : 0;
  const { shirt = '#7C66D9', pants = '#26304F', skin = '#C68C62', hair = '#2A1A12', style = 'short', walk = null, face = 1, arm = 'down', mood = 'smile', cap = '#C0392B', apron = null } = o;
  const sw = walk === null ? 0 : Math.sin(walk * 7) * 24, bob = walk === null ? 0 : -Math.abs(Math.cos(walk * 7)) * 7;
  const leg = (a, dx) => `<g transform="rotate(${a} ${dx} -112)">` + r(dx - 17, -116, 34, 108, pants, 14, O5) + path(`M${dx - 19} -16 H${dx + 16} Q${dx + 40} -14 ${dx + 38} 2 H${dx - 19} Z`, INK, O5) + `</g>`;
  const armP = (sx, d) => line(d, INK, 36) + line(d, sx, 24);
  let back_ = '', front = '';
  if (style === 'long') back_ = path('M-66 -318 C-92 -270 -80 -212 -62 -196 H46 C20 -240 40 -290 30 -330 Z', hair, O5);
  if (style === 'bun') back_ = circ(-52, -340, 28, hair, O5);
  const hand = (hx, hy) => circ(hx, hy, 17, skin, O5);
  if (arm === 'down') { const a = sw || m(2.6, 16); front = armP(shirt, `M-6 -205 Q${-14 - a * .6} -160 ${-6 - a * 1.1} -118`) + hand(-6 - a * 1.15, -112); }
  if (arm === 'wave') front = armP(shirt, `M10 -200 Q70 -200 82 -262`) + hand(85 + Math.sin((o.T || 0) * 9) * 8, -274);
  if (arm === 'phone') { const dy = m(3.2, 15), dx = m(1.9, 7); front = armP(shirt, `M-4 -196 Q20 ${-140 + dy * .4} ${66 + dx} ${-178 + dy}`) + `<g transform="translate(${dx} ${dy})">` + r(60, -232, 40, 68, '#10192E', 8, O5) + r(66, -224, 28, 46, '#8FC1FF', 3) + r(70, -216 + (live ? (T * 26) % 28 : 0), 20, 5, WHITE, 2) + hand(66 + m(9, 4), -176) + `</g>`; }
  if (arm === 'up') { const a = m(9, 22), b = m(9, 22, 1.6); front = armP(shirt, `M-30 -200 Q-88 -220 -92 ${-290 + a}`) + hand(-93, -298 + a) + armP(shirt, `M30 -200 Q88 -220 92 ${-290 + b}`) + hand(93, -298 + b); }
  if (arm === 'hold') { const dx = m(5, 16, 1.5), dy = m(5, 24); front = armP(shirt, `M-4 -196 Q16 -150 ${62 + dx} ${-160 + dy}`) + hand(68 + dx, -161 + dy); }
  const mouth = mood === 'smile' ? line('M14 -250 Q28 -238 42 -252', INK, 5) : mood === 'sad' ? line('M16 -240 Q30 -254 42 -242', INK, 5) : line('M18 -246 H40', INK, 5);
  let top = '';
  if (style === 'cap') top = path('M-54 -300 C-54 -368 50 -372 52 -312 L98 -306 Q102 -290 80 -292 L-54 -292 Z', cap, O5);
  else top = path('M-56 -268 C-82 -350 -20 -378 22 -362 C52 -356 64 -334 56 -308 C30 -312 8 -322 -4 -336 C-14 -312 -30 -300 -34 -276 Z', hair, O5);
  const blink = live && (T + 1.1) % 2.9 < .14;
  const head = circ(0, -286, 56, skin, O5) + (blink ? line('M19 -286 H34', INK, 5) : circ(26, -286, 6.5, INK)) + mouth + (style === 'beard' ? path('M-20 -262 Q20 -236 52 -268 Q54 -226 18 -224 Q-18 -226 -20 -262 Z', hair, O5) : '') + top;
  const nod = m(2.1, 4.5), breathe = m(3.4, 3.5);
  const body = r(-46, -232, 92, 134, shirt, 40, O5) + (apron ? path('M-26 -196 H30 L40 -102 H-36 Z', apron, O5) : '');
  return at(x, y + bob * s, s, `<g transform="scale(${face} 1)">` + ell(0, 2, 70, 12, '#000', 'opacity=".18"') + (o.seated ? back_ + r(52, -108, 34, 84, pants, 14, O5) + path('M52 -36 H88 Q112 -34 110 -18 H52 Z', INK, O5) + r(-34, -124, 120, 36, pants, 16, O5) : leg(sw, -16) + back_ + leg(-sw, 18)) + `<g transform="translate(0 ${breathe})">` + body + `<g transform="rotate(${nod} 0 -236)">` + head + `</g>` + front + `</g></g>`);
}
// ---- buildings and props
function awning(x, y, w, col, n = 8, h = 80) { let s = ''; const sw = w / n; for (let i = 0; i < n; i++) { const a = x + i * sw; s += path(`M${a} ${y} H${a + sw} V${y + h - 22} Q${a + sw / 2} ${y + h + 18} ${a} ${y + h - 22} Z`, i % 2 ? WHITE : col); } return s + line(`M${x - 4} ${y} H${x + w + 4}`, INK, 9); }
function shopfront(x, base, w, h, o = {}) {
  const { wall = '#F4E4CB', accent = '#A9501F', sign = 'YOUR SHOP', glass = '#FBE6B4', inside = '', door = true, doorSign = '' } = o;
  const top = base - h, dw = door ? w * .28 : 0, wx = x + 22, ww = w - 44 - (door ? dw + 18 : 0), wy = top + 215, wh = h - 260;
  let s = r(x, top, w, h, wall, 6, O) + r(x - 8, top - 30, w + 16, 34, accent, 10, O) + r(x + 30, top + 22, w - 60, 92, NAVY, 18) + t(x + w / 2, top + 84, sign, 50, WHITE, { max: w - 92 });
  s += r(wx, wy, ww, wh, glass, 14, O) + `<svg x="${wx}" y="${wy}" width="${ww}" height="${wh}" viewBox="0 0 ${ww} ${wh}">${inside}</svg>`;
  if (door) { const dx = x + w - dw - 20; s += r(dx, wy, dw, h - (wy - top), accent, 14, O) + r(dx + 18, wy + 22, dw - 36, wh * .55, glass, 10, O5) + circ(dx + 24, wy + wh * .8, 10, GOLD, O5); if (doorSign) s += line(`M${dx + dw / 2 - 40} ${wy + 76} L${dx + dw / 2} ${wy + 44} L${dx + dw / 2 + 40} ${wy + 76}`, INK, 5) + r(dx + 4, wy + 76, dw - 8, 70, doorSign === 'OPEN' ? '#3F8F68' : '#B03A3A', 12, O5) + t(dx + dw / 2, wy + 123, doorSign, 34, WHITE, { max: dw - 26 }); }
  return s + awning(x + 10, top + 135, w - 20, accent);
}
function house(x, base, s = 1, wall = '#FFF0D6', roof = '#C25545', door = '#2F5E8C') {
  return at(x, base, s, r(-200, -250, 400, 250, wall, 4, O) + r(90, -400, 50, 110, '#9A4A3E', 4, O) + path('M-240 -240 L0 -420 L240 -240 Z', roof, O) + r(-44, -150, 88, 150, door, 10, O) + circ(22, -72, 8, GOLD, O5) + [-160, 80].map(wx => r(wx, -180, 80, 80, '#BFE3F5', 8, O) + line(`M${wx + 40} -180 V-100 M${wx} -140 H${wx + 80}`, INK, 5)).join(''));
}
const wheel = (x, y, rad = 44, T = 0) => circ(x, y, rad, '#1C2438', O) + circ(x, y, rad * .45, '#B9C2D6', O5) + `<g transform="rotate(${T * 300} ${x} ${y})">${line(`M${x - rad * .4} ${y} H${x + rad * .4}`, INK, 5)}</g>`;
function van(x, base, s = 1, body = '#F2F4F8', stripe = BLUE, label = '', T = 0) {
  return at(x, base, s, path('M-250 -50 V-230 Q-250 -250 -228 -250 H90 Q110 -250 124 -232 L200 -140 L240 -126 Q256 -118 256 -100 V-50 Z', body, O) + path('M104 -224 L172 -138 H72 V-224 Z', '#BFE3F5', O5) + r(-250, -118, 506, 30, stripe) + (label ? t(-90, -160, label, 40, INK, { max: 280 }) : '') + wheel(-150, -46, 46, T) + wheel(150, -46, 46, T));
}
// ---- UI pieces
const shadow = (x, y, w, h, rx) => r(x + 4, y + 22, w - 8, h, '#0B1020', rx, 'opacity=".10"') + r(x + 10, y + 12, w - 20, h, '#0B1020', rx, 'opacity=".14"');
function card(x, y, w, h, o = {}) {
  const { head = '', hc = NAVY, body = WHITE, inner = '', hs = 44, hh = 108 } = o;
  let s = shadow(x, y, w, h, 44) + r(x, y, w, h, body, 44);
  if (head) s += path(`M${x} ${y + hh} V${y + 44} Q${x} ${y} ${x + 44} ${y} H${x + w - 44} Q${x + w} ${y} ${x + w} ${y + 44} V${y + hh} Z`, hc) + t(x + w / 2, y + hh / 2 + hs * .36, head, hs, WHITE, { max: w - 70 });
  return s + inner;
}
const pill = (cx, cy, label, o = {}) => { const { f = GOLD, ink = INK, size = 44, w = 0, h = 92 } = o; const ww = w || tw(label, size) + 80; return shadow(cx - ww / 2, cy - h / 2, ww, h, h / 2) + r(cx - ww / 2, cy - h / 2, ww, h, f, h / 2) + t(cx, cy + size * .36, label, size, ink, { max: ww - 40 }); };
const check = (x, y, s = 1, f = GREEN) => at(x, y, s, circ(0, 0, 36, f) + line('M-16 2 L-4 15 L18 -12', WHITE, 10));
const cross = (x, y, s = 1, f = '#B03A3A') => at(x, y, s, circ(0, 0, 36, f) + line('M-13 -13 L13 13 M13 -13 L-13 13', WHITE, 10));
const star = (x, y, rad = 40, f = GOLD, a = O5) => { let d = ''; for (let i = 0; i < 10; i++) { const rr = i % 2 ? rad * .45 : rad, an = -Math.PI / 2 + i * Math.PI / 5; d += (i ? 'L' : 'M') + (x + rr * Math.cos(an)).toFixed(1) + ' ' + (y + rr * Math.sin(an)).toFixed(1); } return path(d + 'Z', f, a); };
function bubble(x, y, w, lines, o = {}) { const { f = WHITE, ink = INK, size = 42, side = 'l' } = o; const lh = size * 1.3, h = lines.length * lh + 46; const tail = side === 'l' ? `M${x + 40} ${y + h - 4} L${x + 10} ${y + h + 34} L${x + 96} ${y + h - 4} Z` : `M${x + w - 40} ${y + h - 4} L${x + w - 10} ${y + h + 34} L${x + w - 96} ${y + h - 4} Z`; return shadow(x, y, w, h, 36) + r(x, y, w, h, f, 36) + path(tail, f) + lines.map((l, i) => t(x + w / 2, y + 23 + lh * i + size * .98, l, size, ink, { max: w - 44, wt: 700 })).join(''); }
function phone(x, y, w, h, inner = '', o = {}) { const { screen = WHITE } = o; return shadow(x, y, w, h, 64) + r(x, y, w, h, '#10192E', 64) + r(x + 16, y + 16, w - 32, h - 32, screen, 50) + `<svg x="${x + 16}" y="${y + 16}" width="${w - 32}" height="${h - 32}" viewBox="0 0 ${w - 32} ${h - 32}">${inner}</svg>` + r(x + w / 2 - 70, y + 28, 140, 30, '#10192E', 15); }
function browser(x, y, w, h, url, inner = '') { return shadow(x, y, w, h, 34) + r(x, y, w, h, WHITE, 34) + path(`M${x} ${y + 86} V${y + 34} Q${x} ${y} ${x + 34} ${y} H${x + w - 34} Q${x + w} ${y} ${x + w} ${y + 34} V${y + 86} Z`, NAVY) + ['#FF6B6B', GOLD, '#4CC38A'].map((c, i) => circ(x + 42 + i * 36, y + 43, 11, c)).join('') + r(x + 160, y + 20, w - 190, 46, '#2C3B5E', 23) + t(x + 160 + (w - 190) / 2, y + 53, url, 28, WHITE, { wt: 600, max: w - 220 }) + `<svg x="${x}" y="${y + 86}" width="${w}" height="${h - 86}" viewBox="0 0 ${w} ${h - 86}">${inner}</svg>`; }
const finger = (x, y, s = 1, press = 0) => at(x, y, s * (1 - press * .1), circ(0, 0, 30 + press * 34, GOLD, `opacity="${press * .55}"`) + path('M-14 0 Q-14 -18 0 -18 Q16 -18 16 0 V56 Q30 40 44 50 Q56 48 62 60 Q80 56 84 76 L78 130 Q70 168 30 168 Q0 168 -14 140 L-46 94 Q-52 72 -30 76 L-14 94 Z', '#F1C7A0', O5), -18);
const tick = (x, y, label, k, o = {}) => rise(check(x, y, .95, o.f || GREEN) + t(x + 62, y + 17, label, o.size || 46, o.ink || INK, { a: 'start', max: o.max || 520 }), k, 40);
// ---- end card (flat background, real logo)
function endCard(c, o = {}) {
  const { bg = GREY, head = 'Need a hand?', sub = 'Link in bio', btn = 'Get a free quote', dark = false, accent = BLUE } = o;
  const ink = dark ? WHITE : INK;
  let s = r(0, 0, W, H, bg);
  s += pop(`<image href="${dark ? 'logo-white.png' : 'logo-color.png'}" x="130" y="430" width="820" height="273"/>`, ap(c.s, .05, .5), 540, 566);
  s += rise(t(540, 830, head, 82, ink, { max: 940 }), ap(c.s, .35), 50);
  s += pop(pill(540, 1320, btn, { f: accent, ink: WHITE, size: 54, w: 660, h: 130 }), ap(c.s, .7), 540, 1320);
  s += rise(t(540, 1480, sub, 42, ink, { wt: 700, max: 900 }), ap(c.s, .95), 30);
  return s;
}
// ---- captions + timing
const words = say => say.split(/\s+/).map(w => ({ w: w.replace(/\*/g, ''), gold: w.includes('*') }));
function timeline() {
  let start = 0;
  return REEL.scenes.map((sc, i) => {
    const ws = words(sc.say), T_ = window.TIMING && window.TIMING[i];
    const dur = T_ ? T_.dur : sc.dur || Math.max(2.8, ws.length / 2.5 + .5);
    const tot = ws.reduce((a, w) => a + w.w.length + 2, 0); let acc = 0;
    ws.forEach((w, j) => { w.at = T_ ? T_.words[j] : .1 + (dur - .6) * acc / tot; acc += w.w.length + 2; });
    const o = { sc, ws, start, dur }; start += dur; return o;
  });
}
function chunks(ws) { const out = []; let cur = []; ws.forEach((w, i) => { cur.push(w); const len = cur.map(c => c.w).join(' ').length, end = /[.?!:;]$/.test(w.w), comma = /,$/.test(w.w), left = ws.length - i - 1; if (end || (comma && len > 14) || (len >= 24 && left > 1) || len >= 34) { out.push(cur); cur = []; } }); if (cur.length) out.push(cur); return out; }
function caption(ws, s, y = 1060) {
  const ch = chunks(ws); let cur = ch[0]; for (const c of ch) if (s >= c[0].at) cur = c;
  const size = 76, sp = tw(' ', size) + 6, lines = [[]]; let lw = 0;
  for (const w of cur) { const ww = tw(w.w, size); if (lw + ww > 880 && lines[lines.length - 1].length) { lines.push([]); lw = 0; } lines[lines.length - 1].push({ ...w, ww }); lw += ww + sp; }
  let out = ''; lines.forEach((ln, li) => { const total = ln.reduce((a, w) => a + w.ww, 0) + sp * (ln.length - 1); let x = 540 - total / 2; const yy = y + li * 98 - (lines.length - 1) * 49; for (const w of ln) { if (s >= w.at - .001 || window.SHOWALL) { const k = window.SHOWALL ? 1 : ap(s, w.at, .12); out += `<g transform="translate(0 ${(1 - k) * 14})">${t(x, yy, w.w, size, w.gold ? GOLD : WHITE, { a: 'start', extra: `stroke="#0B1228" stroke-width="17" stroke-linejoin="round" paint-order="stroke"` })}</g>`; } x += w.ww + sp; } });
  return out;
}
let TL = null;
function seek(T) {
  TL = TL || timeline(); _gid = 0;
  let i = TL.findIndex(o => T < o.start + o.dur); if (i < 0) i = TL.length - 1;
  const o = TL[i], s = T - o.start, c = { T, s, p: clamp(s / o.dur), i, dur: o.dur };
  window.TOP = []; window.HERO = window.heroState ? heroState(c) : null;
  const art = o.sc.art(c), cy = o.sc.capY || 1060; window.HERO = null;
  const life = window.lifeLayer ? lifeLayer(c) : '';
  document.getElementById('stage').innerHTML = art + life + window.TOP.join('') + caption(o.ws, s, cy);
}
const example = (x, y, label = 'EXAMPLE') => { const w = tw(label, 26) + 44; (window.TOP = window.TOP || []).push(r(x - w / 2, y - 24, w, 48, NAVY, 24, 'opacity=".88"') + t(x, y + 9, label, 26, WHITE)); return ''; };
