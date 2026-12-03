// "Booked, Then Gone!" - comic book panels, 1080x1920
const W = 1080, H = 1920, FLOOR = 1235;
const g = document.getElementById('c').getContext('2d');
const K = { ink: '#14110f', yel: '#ffd23f', yelD: '#f5a300', red: '#e8262c', cyan: '#5ad1e6', cyanD: '#2fb4cc', pink: '#ff7aa8', pinkD: '#e0457c', green: '#7be0a1', greenD: '#3fbf79', org: '#ff9f43', orgD: '#ef7d1a', navy: '#1b2a5c', navyD: '#12204a', white: '#fff', paper: '#fff9e8', skin: '#e0a272', hair: '#3a2214' };
function rnd(s) { let a = s >>> 0 || 1; return () => { a ^= a << 13; a >>>= 0; a ^= a >> 17; a ^= a << 5; a >>>= 0; return a / 4294967296; }; }
function path(fn) { g.beginPath(); fn(); }
function ink(fill, lw = 8) { if (fill) { g.fillStyle = fill; g.fill(); } g.strokeStyle = K.ink; g.lineWidth = lw; g.lineJoin = 'round'; g.lineCap = 'round'; g.stroke(); }
function rbox(x, y, w, h, r, fill, lw = 8) { path(() => g.roundRect(x, y, w, h, r)); ink(fill, lw); }
function circ(x, y, r, fill, lw = 8) { path(() => g.arc(x, y, r, 0, 7)); ink(fill, lw); }
function hardShadow(draw, dx = 12, dy = 12) { g.save(); g.translate(dx, dy); g.globalAlpha = 0.9; draw('#14110f'); g.restore(); }
function text(s, x, y, size, o = {}) { const { font = 'Comic Neue', color = K.ink, align = 'center', sp = 0, stroke = 0 } = o; g.save(); g.font = `${font === 'Bangers' ? 400 : 700} ${size}px "${font}"`; g.textAlign = align; g.letterSpacing = sp + 'px'; if (stroke) { g.lineJoin = 'round'; g.strokeStyle = K.ink; g.lineWidth = stroke; g.strokeText(s, x, y); } g.fillStyle = color; g.fillText(s, x, y); g.restore(); }
/* halftone background with a lighter zone at the middle */
function bg(base, dot, cx = 540, cy = 700) {
  g.fillStyle = base; g.fillRect(0, 0, W, H);
  g.fillStyle = dot; const step = 34;
  for (let y = 0; y < H + step; y += step) for (let x = 0; x < W + step; x += step) {
    const px = x + ((y / step) % 2) * step / 2, d = Math.hypot(px - cx, y - cy), r = Math.min(13, 2 + d / 100);
    if (r > 2.5) { g.beginPath(); g.arc(px, y, r, 0, 7); g.fill(); }
  }
  g.strokeStyle = K.ink; g.lineWidth = 22; g.strokeRect(11, 11, W - 22, H - 22);
}
function burst(x, y, r, fill, spikes = 14, rot = 0, seed = 3) {
  const R = rnd(seed); const pts = []; for (let i = 0; i < spikes * 2; i++) { const a = rot + i * Math.PI / spikes, rr = i % 2 ? r * (0.62 + R() * 0.08) : r * (0.96 + R() * 0.1); pts.push([x + Math.cos(a) * rr, y + Math.sin(a) * rr]); }
  const draw = (c) => { path(() => { pts.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.closePath(); }); ink(c, 9); };
  hardShadow((c) => { path(() => { pts.forEach((p, i) => i ? g.lineTo(...p) : g.moveTo(...p)); g.closePath(); }); g.fillStyle = c; g.fill(); }, 10, 10); draw(fill);
}
function sfx(s, x, y, r, size, fill = K.yel, tcolor = K.red, rot = -0.1, spikes = 14) {
  burst(x, y, r, fill, spikes, rot * 2, s.length + 5);
  g.save(); g.translate(x, y + size * 0.3); g.rotate(rot); text(s, 0, 0, size, { font: 'Bangers', color: tcolor, stroke: 14, sp: 2 }); g.restore();
}
function label(s, y = 110) { g.save(); g.font = '400 50px "Bangers"'; g.letterSpacing = '2px'; const w = g.measureText(s).width + 80; g.restore(); g.save(); g.translate(540, y); g.rotate(-0.012); hardShadow((c) => { path(() => g.rect(-w / 2, -50, w, 100)); g.fillStyle = c; g.fill(); }, 9, 9); path(() => g.rect(-w / 2, -50, w, 100)); ink(K.yel, 8); text(s, 0, 17, 50, { font: 'Bangers', sp: 2 }); g.restore(); }
function caption(lines, top = 1350) {
  const size = 58, lh = 78; g.save(); g.font = `400 ${size}px "Bangers"`; g.letterSpacing = '1.5px';
  const ws = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.max(...ws) + 100, bh = lines.length * lh + 56;
  g.translate(540, top + bh / 2); g.rotate(-0.01); const x0 = -bw / 2, y0 = -bh / 2;
  hardShadow((c) => { path(() => g.rect(x0, y0, bw, bh)); g.fillStyle = c; g.fill(); }, 12, 12); path(() => g.rect(x0, y0, bw, bh)); ink(K.paper, 9);
  g.textAlign = 'left'; let on = false;
  lines.forEach((l, i) => { let x = -ws[i] / 2; const by = y0 + 80 + i * lh; l.split('*').forEach((p, k) => { if (k > 0) on = !on; g.fillStyle = on ? K.red : K.ink; g.fillText(p, x, by); x += g.measureText(p).width; }); });
  g.restore();
}
function bubble(x, y, w, h, tail, fill = '#fff', cloud = false) {
  const draw = () => { path(() => { g.roundRect(x - w / 2, y - h / 2, w, h, h / 2.4); }); };
  hardShadow((c) => { draw(); g.fillStyle = c; g.fill(); }, 8, 8);
  if (cloud) { circ(tail[0], tail[1], 14, fill, 6); circ((tail[0] + x) / 2 - 10, (tail[1] + y) / 2 + h / 4, 22, fill, 6); }
  else { path(() => { g.moveTo(x - 30, y + h / 2 - 6); g.lineTo(tail[0], tail[1]); g.lineTo(x + 30, y + h / 2 - 6); }); ink(fill, 7); }
  draw(); ink(fill, 8);
  if (!cloud) { g.fillStyle = fill; g.fillRect(x - 27, y + h / 2 - 14, 54, 14); }
}
/* photographer, front view; (x, y) = floor point between feet */
function pro(x, y, s = 1, mood = 'worried', cam = false) {
  g.save(); g.translate(x, y); g.scale(s, s);
  g.fillStyle = 'rgba(20,17,15,0.25)'; g.beginPath(); g.ellipse(0, 4, 100, 18, 0, 0, 7); g.fill();
  [-1, 1].forEach(m => { rbox(m * 26 - 21, -170, 42, 160, 16, '#2c3e6b', 7); path(() => g.roundRect(m * 28 - 30, -30, 60, 32, 14)); ink('#14110f', 6); });
  rbox(-24, -400, 48, 70, 14, '#c88555', 7);
  if (!cam) [-1, 1].forEach(m => { path(() => { g.moveTo(m * 72, -300); g.quadraticCurveTo(m * 106, -240, m * 94, -188); }); g.lineWidth = 46; g.lineCap = 'round'; g.strokeStyle = K.ink; g.stroke(); g.lineWidth = 32; g.strokeStyle = '#e8262c'; g.stroke(); circ(m * 94, -170, 20, K.skin, 6); });
  path(() => { g.moveTo(-36, -352); g.bezierCurveTo(-70, -346, -84, -322, -86, -284); g.lineTo(-92, -150); g.quadraticCurveTo(0, -128, 92, -150); g.lineTo(86, -284); g.bezierCurveTo(84, -322, 70, -346, 36, -352); g.quadraticCurveTo(0, -322, -36, -352); }); ink('#e8262c', 8);
  if (cam) {
    // strap around the neck, camera held at the chest with both hands
    g.lineCap = 'round'; [-1, 1].forEach(m => { path(() => { g.moveTo(m * 22, -346); g.lineTo(m * 44, -232); }); g.lineWidth = 17; g.strokeStyle = K.ink; g.stroke(); g.lineWidth = 8; g.strokeStyle = '#2a2a2e'; g.stroke(); });
    [-1, 1].forEach(m => { path(() => { g.moveTo(m * 68, -306); g.quadraticCurveTo(m * 104, -262, m * 84, -196); }); g.lineWidth = 46; g.strokeStyle = K.ink; g.stroke(); g.lineWidth = 32; g.strokeStyle = '#e8262c'; g.stroke(); });
    camera(0, -214, 1);
    [-1, 1].forEach(m => circ(m * 70, -200, 21, K.skin, 6));
  }
  // head: hair behind, face, fringe, no ears
  path(() => { g.moveTo(-64, -430); g.bezierCurveTo(-74, -540, 74, -540, 64, -430); g.bezierCurveTo(70, -392, 66, -372, 56, -356); g.lineTo(-56, -356); g.bezierCurveTo(-66, -372, -70, -392, -64, -430); }); ink(K.hair, 7);
  path(() => g.ellipse(0, -428, 58, 66, 0, 0, 7)); ink(K.skin, 7);
  path(() => { g.moveTo(-60, -430); g.bezierCurveTo(-72, -530, 72, -530, 60, -430); g.bezierCurveTo(52, -456, 36, -470, 20, -474); g.bezierCurveTo(-4, -456, -34, -454, -48, -466); g.bezierCurveTo(-56, -456, -60, -444, -60, -430); }); ink(K.hair, 7);
  if (mood === 'happy') { g.strokeStyle = K.ink; g.lineWidth = 7; g.lineCap = 'round'; [-24, 24].forEach(ex => { g.beginPath(); g.arc(ex, -420, 11, Math.PI * 1.1, Math.PI * 1.9); g.stroke(); }); path(() => { g.moveTo(-24, -392); g.quadraticCurveTo(0, -352, 24, -392); g.closePath(); }); ink('#7a2020', 6); }
  else { [-24, 24].forEach(ex => { g.beginPath(); g.ellipse(ex, -424, 11, 14, 0, 0, 7); g.fillStyle = K.ink; g.fill(); circ(ex + 2, -428, 3, '#fff', 0.1); }); g.strokeStyle = K.ink; g.lineWidth = 7; g.lineCap = 'round'; g.beginPath(); g.moveTo(-40, -452); g.lineTo(-12, -442); g.moveTo(12, -442); g.lineTo(40, -452); g.stroke(); g.beginPath(); g.moveTo(-16, -384); g.quadraticCurveTo(0, -396, 16, -384); g.stroke(); }
  g.restore();
}
function camera(x, y, s = 1) { g.save(); g.translate(x, y); g.scale(s, s); rbox(-62, -38, 124, 80, 14, '#2a2a2e', 7); rbox(-30, -56, 40, 22, 6, '#2a2a2e', 6); circ(0, 4, 30, '#9fd8ff', 7); circ(0, 4, 14, '#2b5d8a', 5); circ(-8, -4, 5, '#fff', 0.1); circ(46, -22, 6, K.red, 4); g.restore(); }
function floor(c1 = '#fff3c4') { g.fillStyle = c1; g.fillRect(11, FLOOR, W - 22, 140); g.fillStyle = 'rgba(20,17,15,0.14)'; g.fillRect(11, FLOOR, W - 22, 12); g.strokeStyle = K.ink; g.lineWidth = 8; g.beginPath(); g.moveTo(11, FLOOR); g.lineTo(W - 11, FLOOR); g.stroke(); }
function phone(x, y, w, h, body) { hardShadow((c) => { path(() => g.roundRect(x - w / 2, y - h / 2, w, h, 56)); g.fillStyle = c; g.fill(); }, 14, 14); rbox(x - w / 2, y - h / 2, w, h, 56, '#2a2a2e', 9); g.save(); path(() => g.roundRect(x - w / 2 + 18, y - h / 2 + 18, w - 36, h - 36, 40)); g.clip(); g.fillStyle = '#fff'; g.fillRect(x - w / 2, y - h / 2, w, h); body(x - w / 2 + 18, y - h / 2 + 18, w - 36, h - 36); g.restore(); path(() => g.roundRect(x - w / 2 + 18, y - h / 2 + 18, w - 36, h - 36, 40)); ink(null, 5); rbox(x - 50, y - h / 2 + 30, 100, 26, 13, '#2a2a2e', 4); }

const S = {
  1() {
    bg(K.yel, K.yelD, 540, 760); label('Saturday, 2:00 PM');
    sfx('NO SHOW!', 540, 345, 175, 118, K.red, K.yel, -0.06, 16);
    // clock
    circ(790, 700, 100, '#fff', 9); g.strokeStyle = K.ink; g.lineWidth = 9; g.lineCap = 'round'; g.beginPath(); g.moveTo(790, 700); g.lineTo(790, 632); g.moveTo(790, 700); g.lineTo(840, 722); g.stroke(); circ(790, 700, 9, K.ink, 2);
    for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; g.beginPath(); g.moveTo(790 + Math.cos(a) * 80, 700 + Math.sin(a) * 80); g.lineTo(790 + Math.cos(a) * 90, 700 + Math.sin(a) * 90); g.stroke(); }
    floor();
    // empty stool
    g.save(); g.translate(760, FLOOR); [-1, 1].forEach(m => { path(() => { g.moveTo(m * 30, -150); g.lineTo(m * 66, -4); }); g.lineWidth = 22; g.strokeStyle = K.ink; g.stroke(); g.lineWidth = 10; g.strokeStyle = '#d9a35a'; g.stroke(); }); path(() => g.ellipse(0, -176, 96, 30, 0, 0, 7)); ink('#d9a35a', 8); g.restore();
    pro(330, FLOOR, 0.7, 'worried', true);
    bubble(300, 610, 300, 110, [325, 742], '#fff', true); text('Hello...?', 300, 622, 50);
    caption(['You held *Saturday* for them.', 'They *never showed*.']);
  },
  2() {
    bg(K.cyan, K.cyanD, 540, 800); label('Step 1: the deposit');
    phone(540, 830, 540, 940, (x, y, w, h) => {
      g.fillStyle = '#fff4d6'; g.fillRect(x, y, w, 250); text('Book a session', x + w / 2, y + 140, 54, { font: 'Bangers', sp: 2 }); text('example site', x + w / 2, y + 200, 27, { color: '#8a7d68' });
      rbox(x + 30, y + 290, w - 60, 120, 22, '#e8f6ff', 6); text('Sat  ·  2:00 PM', x + w / 2, y + 366, 46);
      rbox(x + 30, y + 440, w - 60, 120, 22, '#fff0f0', 6); text('Deposit', x + 70, y + 515, 46, { align: 'left' }); text('Paid', x + w - 70, y + 515, 46, { align: 'right', color: K.red });
      rbox(x + 30, y + 620, w - 60, 130, 65, K.red, 8); text('Pay deposit', x + w / 2, y + 703, 54, { color: '#fff' });
    });
    sfx('CHA-CHING!', 810, 290, 140, 70, K.yel, K.red, 0.1, 14);
    caption(['A booking page can ask for', 'a *deposit* when they book.']);
  },
  3() {
    bg(K.pink, K.pinkD, 540, 800); label('Step 2: the questions');
    hardShadow((c) => { path(() => g.roundRect(150, 290, 780, 920, 40)); g.fillStyle = c; g.fill(); }, 14, 14); rbox(150, 290, 780, 920, 40, '#fff', 9);
    text('A few quick questions', 540, 388, 56, { font: 'Bangers', sp: 2 });
    text("What are we shooting?", 200, 480, 44, { align: 'left' });
    [['Portrait', 200, true], ['Family', 400, false], ['Event', 590, false]].forEach(([t, x, on]) => { rbox(x, 510, t === 'Portrait' ? 180 : 170, 84, 42, on ? K.yel : '#f4f0e6', 7); text(t, x + (t === 'Portrait' ? 90 : 85), 567, 38); });
    text('How many people?', 200, 690, 44, { align: 'left' });
    circ(250, 770, 42, '#f4f0e6', 7); g.save(); g.strokeStyle = K.ink; g.lineWidth = 8; g.lineCap = 'round'; g.beginPath(); g.moveTo(236, 770); g.lineTo(264, 770); g.stroke(); g.restore(); text('3', 360, 790, 66); circ(470, 770, 42, K.yel, 7); g.save(); g.strokeStyle = K.ink; g.lineWidth = 8; g.lineCap = 'round'; g.beginPath(); g.moveTo(456, 770); g.lineTo(484, 770); g.moveTo(470, 756); g.lineTo(470, 784); g.stroke(); g.restore();
    text('Anything special?', 200, 900, 44, { align: 'left' });
    rbox(200, 930, 680, 190, 22, '#f4f0e6', 7); g.strokeStyle = '#bdb6a2'; g.lineWidth = 7; g.lineCap = 'round'; [980, 1030, 1080].forEach((yy, i) => { g.beginPath(); g.moveTo(236, yy); g.lineTo(i === 2 ? 520 : 840, yy); g.stroke(); });
    sfx('TAP!', 880, 262, 92, 70, K.yel, K.red, 0.12, 12);
    caption(['It can ask your *questions*', 'before you ever meet.']);
  },
  4() {
    bg(K.green, K.greenD, 540, 780); label('Step 3: the calendar');
    hardShadow((c) => { path(() => g.roundRect(150, 290, 780, 920, 40)); g.fillStyle = c; g.fill(); }, 14, 14); rbox(150, 290, 780, 920, 40, '#fff', 9);
    path(() => g.roundRect(150, 290, 780, 120, [40, 40, 0, 0])); ink(K.red, 9); text('SATURDAY', 540, 372, 62, { font: 'Bangers', color: '#fff', sp: 4 });
    const rows = [['10 AM', 'Family shoot', '#d8ecff', false], ['12 PM', 'Open', null, false], ['2 PM', 'Dana: portraits', K.yel, true], ['4 PM', 'Open', null, false]];
    rows.forEach(([t, l, c, on], i) => { const y = 450 + i * 180; text(t, 200, y + 78, 38, { align: 'left', color: '#6a6254' });
      if (c) { rbox(340, y + 6, 540, 132, 20, c, 7); text(l, 380, y + 86, 46, { align: 'left' }); if (on) { circ(836, y + 72, 30, K.green, 6); g.strokeStyle = '#fff'; g.lineWidth = 9; g.beginPath(); g.moveTo(822, y + 72); g.lineTo(832, y + 83); g.lineTo(851, y + 60); g.stroke(); } }
      else { g.save(); g.setLineDash([16, 14]); g.strokeStyle = '#b8b09b'; g.lineWidth = 6; g.beginPath(); g.roundRect(340, y + 6, 540, 132, 20); g.stroke(); g.restore(); text(l, 380, y + 86, 42, { align: 'left', color: '#a39b86' }); } });
    sfx('SYNC!', 880, 275, 98, 66, K.yel, K.red, 0.1, 12);
    caption(['And it can *sync* with your', 'calendar, so times', "don't *collide*."]);
  },
  5() {
    bg(K.org, K.orgD, 540, 800); label('Saturday, 2:00 PM');
    g.save(); g.translate(540, 560); g.rotate(-0.02); hardShadow((c) => { path(() => g.roundRect(-380, -200, 760, 420, 24)); g.fillStyle = c; g.fill(); }, 14, 14); rbox(-380, -200, 760, 420, 24, K.paper, 9);
    [['WHO', 'Dana'], ['WHAT', 'Portraits'], ['WHEN', 'Sat, 2 PM']].forEach(([k, v], i) => { const y = -100 + i * 120; text(k, -320, y + 14, 50, { font: 'Bangers', align: 'left', color: K.red, sp: 3 }); text(v, -110, y + 14, 58, { align: 'left' }); g.strokeStyle = '#d9cfae'; g.lineWidth = 5; g.beginPath(); g.moveTo(-320, y + 44); g.lineTo(320, y + 44); g.stroke(); });
    g.restore();
    floor('#ffe7b0'); pro(540, FLOOR, 0.68, 'happy', true);
    sfx('READY!', 890, 275, 108, 72, K.yel, K.red, 0.1, 13);
    caption(['You show up knowing', '*who*, *what*, and *when*.']);
  },
  6() {
    bg(K.navy, K.navyD, 540, 900); label('Next issue: yours');
    hardShadow((c) => { path(() => g.roundRect(110, 330, 860, 860, 40)); g.fillStyle = c; g.fill(); }, 14, 14); rbox(110, 330, 860, 860, 40, '#fff', 9);
    g.drawImage(window.LOGO, 230, 410, 620, 620 * window.LOGO.height / window.LOGO.width);
    text('WANT A BOOKING PAGE', 540, 765, 70, { font: 'Bangers', sp: 3 }); text('LIKE THIS?', 540, 850, 82, { font: 'Bangers', sp: 3, color: K.red });
    hardShadow((c) => { path(() => g.roundRect(230, 925, 620, 140, 70)); g.fillStyle = c; g.fill(); }, 10, 10); rbox(230, 925, 620, 140, 70, K.yel, 9); text('Send me a DM', 540, 1015, 66, { font: 'Bangers', sp: 2 });
    sfx('POW!', 860, 1360, 130, 90, K.yel, K.red, -0.12, 14);
    pro(250, 1650, 0.66, 'happy');
  },
};
window.draw = (n) => { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); S[n](); };

window.CAPN = 999; window.CAPCOUNT = 0;
caption = function (lines, top = 1350) {
  const cnt = lines.reduce((a, l) => a + l.split('*').reduce((b, p) => b + p.split(/( )/).filter(t => t !== '' && t !== ' ').length, 0), 0);
  window.CAPCOUNT = cnt;
  if (window.HIDE0 && window.CAPN === 0) return;
  const size = 58, lh = 78; g.save(); g.font = `400 ${size}px "Bangers"`; g.letterSpacing = '1.5px';
  const ws = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.max(...ws) + 100, bh = lines.length * lh + 56;
  g.translate(540, top + bh / 2); g.rotate(-0.01); const x0 = -bw / 2, y0 = -bh / 2;
  hardShadow((c) => { path(() => g.rect(x0, y0, bw, bh)); g.fillStyle = c; g.fill(); }, 12, 12); path(() => g.rect(x0, y0, bw, bh)); ink(K.paper, 9);
  g.textAlign = 'left'; let on = false, k = 0;
  lines.forEach((l, i) => { let x = -ws[i] / 2; const by = y0 + 80 + i * lh;
    l.split('*').forEach((p, pi) => { if (pi > 0) on = !on;
      p.split(/( )/).forEach(tok => { if (tok !== '' && tok !== ' ') { k++; if (k <= window.CAPN) { g.fillStyle = on ? K.red : K.ink; g.fillText(tok, x, by); } } x += g.measureText(tok).width; }); }); });
  g.restore();
};
