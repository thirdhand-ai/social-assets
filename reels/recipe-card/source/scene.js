// "Recipe for a Website" - recipe card / gingham tablecloth, 1080x1920
const W = 1080, H = 1920;
const g = document.getElementById('c').getContext('2d');
const K = { red: '#c8372d', redD: '#9c2820', cream: '#fff8e8', paper: '#fffdf6', ink: '#3a2a22', blue: '#8fb4de', yel: '#f2b632', green: '#4f9a5b', brown: '#8a5a3a', tape: 'rgba(240,214,140,0.9)' };
function rr(x, y, w, h, r, fill, stroke, lw = 0) { g.beginPath(); g.roundRect(x, y, w, h, r); if (fill) { g.fillStyle = fill; g.fill(); } if (stroke) { g.strokeStyle = stroke; g.lineWidth = lw; g.stroke(); } }
function circ(x, y, r, fill, stroke, lw = 0) { g.beginPath(); g.arc(x, y, r, 0, 7); if (fill) { g.fillStyle = fill; g.fill(); } if (stroke) { g.strokeStyle = stroke; g.lineWidth = lw; g.stroke(); } }
function sh(b, dy, a = 0.28) { g.shadowColor = `rgba(60,30,10,${a})`; g.shadowBlur = b; g.shadowOffsetY = dy; }
function nsh() { g.shadowColor = 'transparent'; g.shadowBlur = 0; g.shadowOffsetY = 0; }
function text(s, x, y, size, o = {}) { const { font = 'Playfair Display', w = 700, color = K.ink, align = 'center', sp = 0 } = o; g.save(); g.font = `${w} ${size}px "${font}"`; g.textAlign = align; g.letterSpacing = sp + 'px'; g.fillStyle = color; g.fillText(s, x, y); g.restore(); }
function hand(s, x, y, size, o = {}) { text(s, x, y, size, Object.assign({ font: 'Caveat', w: 700 }, o)); }
function bg() {
  g.fillStyle = '#fbf1dc'; g.fillRect(0, 0, W, H);
  const s = 90; g.fillStyle = 'rgba(200,55,45,0.30)';
  for (let y = 0; y < H; y += s * 2) g.fillRect(0, y, W, s);
  for (let x = 0; x < W; x += s * 2) g.fillRect(x, 0, s, H);
  g.fillStyle = 'rgba(200,55,45,0.30)';
  // vignette
  const gr = g.createRadialGradient(540, 900, 300, 540, 960, 1300); gr.addColorStop(0, 'rgba(255,248,232,0)'); gr.addColorStop(1, 'rgba(120,60,30,0.22)'); g.fillStyle = gr; g.fillRect(0, 0, W, H);
}
function card(x, y, w, h, rot = 0) {
  g.save(); g.translate(x + w / 2, y + h / 2); g.rotate(rot); g.translate(-w / 2, -h / 2);
  sh(40, 18, 0.35); rr(0, 0, w, h, 26, K.paper); nsh();
  g.save(); g.beginPath(); g.roundRect(0, 0, w, h, 26); g.clip();
  rr(0, 0, w, 130, 0, K.red);
  g.strokeStyle = 'rgba(120,160,210,0.45)'; g.lineWidth = 3; for (let ly = 200; ly < h - 20; ly += 64) { g.beginPath(); g.moveTo(0, ly); g.lineTo(w, ly); g.stroke(); }
  g.strokeStyle = 'rgba(210,80,70,0.5)'; g.lineWidth = 3; g.beginPath(); g.moveTo(96, 130); g.lineTo(96, h); g.stroke();
  g.restore();
  g.restore();
}
function cardHeader(x, y, w, label) { text(label, x + w / 2, y + 84, 54, { color: '#fff', w: 900, sp: 5 }); }
function note(lines, top = 1370) {
  let size = 76; g.save(); g.font = `800 ${size}px "Playfair Display"`; while (size > 50 && Math.max(...lines.map(l => g.measureText(l.replace(/\*/g, '')).width)) > 840) { size -= 2; g.font = `800 ${size}px "Playfair Display"`; } const lh = size * 1.21;
  const ws = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.min(1000, Math.max(...ws) + 120), bh = lines.length * lh + 70, x0 = 540 - bw / 2;
  sh(30, 14, 0.38); g.translate(540, top + bh / 2); g.rotate(-0.012); g.translate(-540, -(top + bh / 2));
  rr(x0, top, bw, bh, 12, '#fffdf3'); nsh();
  g.fillStyle = K.tape; [[x0 + 30, top - 18, -0.35], [x0 + bw - 30, top - 18, 0.35]].forEach(([tx, ty, r]) => { g.save(); g.translate(tx, ty); g.rotate(r); g.fillRect(-60, -20, 120, 40); g.restore(); });
  g.textAlign = 'left'; g.font = `800 ${size}px "Playfair Display"`; let on = false;
  lines.forEach((l, i) => { let x = 540 - ws[i] / 2; const by = top + 90 + i * lh; l.split('*').forEach((p, k) => { if (k > 0) on = !on; g.fillStyle = on ? K.red : K.ink; g.fillText(p, x, by); const pw = g.measureText(p).width; if (on) { g.strokeStyle = K.red; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); g.moveTo(x, by + 14); g.quadraticCurveTo(x + pw / 2, by + 22, x + pw, by + 12); g.stroke(); } x += pw; }); });
  g.restore();
}
function tracker(cx, y, done) {
  for (let i = 0; i < 4; i++) { const x = cx - 3 * 54 + i * 108; rr(x - 32, y - 32, 64, 64, 10, '#fff', K.ink, 5); if (i < done) { g.strokeStyle = K.green; g.lineWidth = 11; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(x - 17, y + 2); g.lineTo(x - 4, y + 17); g.lineTo(x + 22, y - 18); g.stroke(); } }
}
/* illustrations */
function polaroid(x, y, rot, kind) {
  g.save(); g.translate(x, y); g.rotate(rot); sh(22, 10, 0.3); rr(-130, -150, 260, 300, 8, '#fff'); nsh();
  g.save(); g.beginPath(); g.rect(-110, -130, 220, 220); g.clip();
  const colors = { a: ['#9fd3f0', '#6bb36d'], b: ['#f6c98a', '#c97b5a'], c: ['#b9d9a8', '#5e9b83'] }[kind];
  g.fillStyle = colors[0]; g.fillRect(-110, -130, 220, 220); g.fillStyle = colors[1]; g.beginPath(); g.moveTo(-110, 90); g.lineTo(-40, -10); g.lineTo(20, 60); g.lineTo(70, -20); g.lineTo(110, 50); g.lineTo(110, 90); g.closePath(); g.fill();
  circ(60, -70, 26, '#ffd95a'); g.restore(); g.restore();
}
function hammerIcon() { }
function menuCard(x, y) {
  g.save(); g.translate(x, y); g.scale(0.88, 0.88); g.rotate(-0.04); sh(24, 12, 0.3); rr(-200, -250, 400, 500, 18, '#fff'); nsh(); rr(-200, -250, 400, 90, 18, K.red); g.fillStyle = K.red; g.fillRect(-200, -220, 400, 60);
  text('SERVICES', 0, -188, 52, { color: '#fff', w: 900, sp: 4 });
  [['Service 1', '$$'], ['Service 2', '$$'], ['Service 3', '$$'], ['Service 4', '$$']].forEach(([a, b], i) => { const yy = -100 + i * 88; text(a, -160, yy + 14, 44, { align: 'left', w: 700 }); text(b, 160, yy + 14, 44, { align: 'right', w: 700, color: K.red }); g.strokeStyle = 'rgba(58,42,34,0.35)'; g.lineWidth = 3; g.setLineDash([2, 10]); g.lineCap = 'round'; g.beginPath(); g.moveTo(-160, yy + 40); g.lineTo(160, yy + 40); g.stroke(); g.setLineDash([]); });
  g.restore();
}
function infoTile(x, y, kind, label) {
  sh(18, 8, 0.25); rr(x - 150, y - 140, 300, 280, 28, '#fff'); nsh(); g.strokeStyle = K.ink; g.lineWidth = 8; g.lineCap = 'round'; g.lineJoin = 'round';
  g.save(); g.translate(x, y - 30);
  if (kind === 'clock') { circ(0, 0, 62, '#fff', K.ink, 8); g.beginPath(); g.moveTo(0, -36); g.lineTo(0, 0); g.lineTo(28, 16); g.stroke(); }
  if (kind === 'phone') { rr(-34, -68, 68, 136, 16, '#fff', K.ink, 8); g.beginPath(); g.moveTo(-12, 48); g.lineTo(12, 48); g.stroke(); rr(-22, -48, 44, 78, 4, '#cfe5f6'); }
  if (kind === 'mail') { rr(-70, -48, 140, 96, 10, '#fff', K.ink, 8); g.beginPath(); g.moveTo(-68, -44); g.lineTo(0, 12); g.lineTo(68, -44); g.stroke(); }
  if (kind === 'pin') { g.beginPath(); g.moveTo(0, 62); g.bezierCurveTo(-70, -6, -62, -66, 0, -66); g.bezierCurveTo(62, -66, 70, -6, 0, 62); g.fillStyle = K.red; g.fill(); g.stroke(); circ(0, -18, 16, '#fff', K.ink, 6); }
  g.restore(); text(label, x, y + 104, 46, { w: 800 });
}
function palette(x, y) {
  g.save(); g.translate(x, y); g.rotate(-0.15); sh(24, 12, 0.3);
  g.beginPath(); g.moveTo(-190, -20); g.bezierCurveTo(-190, -170, 60, -190, 180, -90); g.bezierCurveTo(260, -20, 190, 80, 110, 80); g.bezierCurveTo(60, 80, 90, 150, 20, 160); g.bezierCurveTo(-120, 190, -190, 80, -190, -20); g.closePath(); g.fillStyle = '#e8c58f'; g.fill(); nsh(); g.strokeStyle = K.brown; g.lineWidth = 8; g.stroke();
  circ(-30, 90, 30, K.paper, K.brown, 6);
  [['#d8382f', -120, -60], ['#f2b632', -50, -110], ['#4f9a5b', 30, -110], ['#2f6fb5', 100, -60], ['#8a4fb0', 120, 10]].forEach(([c, dx, dy]) => circ(dx, dy, 34, c, 'rgba(0,0,0,0.25)', 3));
  g.restore();
}
function logoBox(x, y) {
  g.save(); g.translate(x, y); g.rotate(0.05); rr(-120, -120, 240, 240, 22, '#fff'); g.strokeStyle = K.ink; g.lineWidth = 6; g.setLineDash([18, 14]); g.beginPath(); g.roundRect(-120, -120, 240, 240, 22); g.stroke(); g.setLineDash([]);
  g.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, r = i % 2 ? 36 : 82; g.lineTo(Math.cos(a) * r, Math.sin(a) * r); } g.closePath(); g.fillStyle = K.yel; g.fill(); g.strokeStyle = K.ink; g.lineWidth = 6; g.setLineDash([]); g.stroke(); g.restore();
}
function ingredientCard(num, title, sub, hint) {
  bg(); card(70, 190, 940, 1090, 0); cardHeader(70, 190, 940, `INGREDIENT ${num} OF 4`);
  hand(hint, 540, 1235, 56, { color: K.red });
}
const S = {
  1() {
    bg(); card(70, 190, 940, 1090); text('RECIPE CARD', 540, 274, 56, { color: '#fff', w: 900, sp: 7 });
    text('A Brand New', 540, 470, 100, { w: 900 }); text('Website', 540, 590, 130, { w: 900, color: K.red });
    g.strokeStyle = K.ink; g.lineWidth = 5; g.beginPath(); g.moveTo(240, 650); g.lineTo(840, 650); g.stroke();
    hand('Serves: one small business', 540, 760, 74, { color: K.ink });
    hand('Ingredients: 4', 540, 850, 74, { color: K.ink });
    // bowl
    g.save(); g.translate(540, 1090); const bowl = () => { g.beginPath(); g.moveTo(-220, -30); g.lineTo(220, -30); g.bezierCurveTo(210, 110, 120, 170, 0, 170); g.bezierCurveTo(-120, 170, -210, 110, -220, -30); g.closePath(); };
    sh(20, 10, 0.25); bowl(); g.fillStyle = '#e9d3b2'; g.fill(); nsh();
    g.save(); bowl(); g.clip(); g.fillStyle = K.red; g.fillRect(-240, 30, 480, 34); g.restore();
    bowl(); g.strokeStyle = K.brown; g.lineWidth = 8; g.stroke(); rr(-230, -50, 460, 36, 18, '#f5e6c8', K.brown, 8); g.restore();
    note(['Want a new website but', 'not sure *what to send*?']);
  },
  2() {
    ingredientCard(1, '', '', 'a big handful');
    polaroid(400, 610, -0.14, 'a'); polaroid(690, 640, 0.12, 'b'); polaroid(545, 560, 0.0, 'c');
    text('Photos', 540, 900, 100, { w: 900 });
    hand('your work, your space, your team', 540, 1010, 66, { color: K.ink });
    tracker(540, 1130, 1);
    note(['*Ingredient one.* Photos of', 'your work, space, or team.']);
  },
  3() {
    ingredientCard(2, '', '', 'to taste');
    menuCard(540, 590);
    text('Services', 540, 950, 96, { w: 900 });
    hand('and prices, if you share them', 540, 1050, 66, { color: K.ink });
    tracker(540, 1138, 2);
    note(['*Ingredient two.* Your services,', 'and prices if you share them.']);
  },
  4() {
    ingredientCard(3, '', '', 'a pinch of each');
    infoTile(325, 510, 'clock', 'Hours'); infoTile(755, 510, 'phone', 'Phone'); infoTile(325, 810, 'mail', 'Email'); infoTile(755, 810, 'pin', 'Area');
    text('Contact info', 540, 1055, 84, { w: 900 });
    tracker(540, 1145, 3);
    note(['*Ingredient three.* Hours, phone,', 'email, and the area you cover.']);
  },
  5() {
    ingredientCard(4, '', '', 'optional');
    palette(340, 560); logoBox(760, 560);
    text('Logo & colors', 540, 900, 96, { w: 900 });
    hand('if you have them', 540, 1010, 66, { color: K.ink });
    tracker(540, 1130, 4);
    note(['*Ingredient four.* Your logo', 'and colors, if you have them.']);
  },
  6() {
    bg(); card(70, 190, 940, 1090); text('CHEF\'S NOTE', 540, 274, 56, { color: '#fff', w: 900, sp: 7 });
    hand('No need for it to be perfect.', 540, 470, 88, { color: K.red });
    const lw = 720, lhh = lw * window.LOGO.height / window.LOGO.width; g.drawImage(window.LOGO, 540 - lw / 2, 600, lw, lhh);
    text('READY TO START?', 540, 600 + lhh + 130, 80, { w: 900 });
    sh(14, 8, 0.3); rr(250, 600 + lhh + 190, 580, 130, 65, K.red); nsh(); text('Send me a DM', 540, 600 + lhh + 278, 64, { color: '#fff', w: 800 });
    note(['No need for perfect.', '*Send me a DM.*']);
  },
};
window.draw = (n) => { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); nsh(); S[n](); };

window.CAPN = 999; window.CAPCOUNT = 0; window.HIDE0 = false;
note = function (lines, top = 1370) {
  const cnt = lines.reduce((a, l) => a + l.split('*').reduce((b, p) => b + p.split(' ').filter(t => t !== '').length, 0), 0); window.CAPCOUNT = cnt; window.CAPLINES = lines;
  if (window.HIDE0 && window.CAPN === 0) return;
  let size = 76; g.save(); g.font = `800 ${size}px "Playfair Display"`; while (size > 50 && Math.max(...lines.map(l => g.measureText(l.replace(/\*/g, '')).width)) > 840) { size -= 2; g.font = `800 ${size}px "Playfair Display"`; } const lh = size * 1.21;
  const ws = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.min(1000, Math.max(...ws) + 120), bh = lines.length * lh + 70, x0 = 540 - bw / 2;
  sh(30, 14, 0.38); g.translate(540, top + bh / 2); g.rotate(-0.012); g.translate(-540, -(top + bh / 2));
  rr(x0, top, bw, bh, 12, '#fffdf3'); nsh();
  g.fillStyle = K.tape; [[x0 + 30, top - 18, -0.35], [x0 + bw - 30, top - 18, 0.35]].forEach(([tx, ty, r]) => { g.save(); g.translate(tx, ty); g.rotate(r); g.fillRect(-60, -20, 120, 40); g.restore(); });
  g.textAlign = 'left'; g.font = `800 ${size}px "Playfair Display"`; let on = false, kk = 0;
  lines.forEach((l, i) => { let x = 540 - ws[i] / 2; const by = top + 90 + i * lh;
    l.split('*').forEach((p, k) => { if (k > 0) on = !on; const sx = x; let vis = 0;
      p.split(/( )/).forEach(tok => { if (tok !== '' && tok !== ' ') { kk++; if (kk <= window.CAPN) { g.fillStyle = on ? K.red : K.ink; g.fillText(tok, x, by); vis = x + g.measureText(tok).width - sx; } } x += g.measureText(tok).width; });
      if (on && vis > 0) { g.strokeStyle = K.red; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); g.moveTo(sx, by + 14); g.quadraticCurveTo(sx + vis / 2, by + 22, sx + vis, by + 12); g.stroke(); } }); });
  g.restore();
};
