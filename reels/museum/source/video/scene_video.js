// "The Museum of Old Websites" - gallery walls, gold frames, brass placards. 1080x1920
const W = 1080, H = 1920, FLOOR = 1285;
const cv = document.getElementById('c');
const g = cv.getContext('2d');
const C = { wall: '#6d1f2c', wallD: '#4a121d', cream: '#f6edd9', ink: '#241512', wine: '#8a2033', gold: '#d6ab4f', goldL: '#f7dd92', goldD: '#8c641f', brass: '#caa456', white: '#ffffff' };

function rnd(seed) { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
function box(x, y, w, h, fill, r = 0) { g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = fill; g.fill(); }
function circ(x, y, r, fill) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = fill; g.fill(); }
function poly(pts, fill) { g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); pts.slice(1).forEach(p => g.lineTo(p[0], p[1])); g.closePath(); g.fillStyle = fill; g.fill(); }
function shadow(blur, dy, a = 0.5) { g.shadowColor = `rgba(10,2,4,${a})`; g.shadowBlur = blur; g.shadowOffsetY = dy; }
function noShadow() { g.shadowColor = 'transparent'; g.shadowBlur = 0; g.shadowOffsetY = 0; }
function grad(x0, y0, x1, y1, stops) { const gr = g.createLinearGradient(x0, y0, x1, y1); stops.forEach((s, i) => gr.addColorStop(i / (stops.length - 1), s)); return gr; }
function text(str, x, y, size, o = {}) {
  const { font = 'Playfair Display', w = 800, color = C.ink, align = 'center', sp = 0, it = false } = o;
  g.save(); g.font = `${it ? 'italic ' : ''}${w} ${size}px "${font}"`; g.textAlign = align; g.letterSpacing = sp + 'px'; g.fillStyle = color; g.fillText(str, x + (align === 'center' ? sp / 2 : 0), y); g.restore();
}
const web = (s, x, y, size, color = '#000', align = 'center') => text(s, x, y, size, { font: 'Comic Neue', w: 700, color, align });

/* ---------- room ---------- */
function room(lights = [[540, 300]]) {
  g.fillStyle = grad(0, 0, 0, FLOOR, [C.wallD, C.wall, C.wall]); g.fillRect(0, 0, W, H);
  // damask
  g.save(); g.globalAlpha = 0.075; g.fillStyle = '#ffd9a0';
  for (let row = 0; row < 12; row++) for (let col = -1; col < 8; col++) {
    const x = col * 170 + (row % 2) * 85 + 20, y = row * 118 + 20;
    [0, 1, 2, 3].forEach(k => { g.save(); g.translate(x, y); g.rotate(k * Math.PI / 2); g.beginPath(); g.moveTo(0, -6); g.bezierCurveTo(20, -20, 16, -40, 0, -50); g.bezierCurveTo(-16, -40, -20, -20, 0, -6); g.fill(); g.restore(); });
    circ(x, y, 5, '#ffd9a0');
  }
  g.restore();
  // light cones
  lights.forEach(([x, y]) => {
    const gr = g.createRadialGradient(x, y + 220, 30, x, y + 340, 720); gr.addColorStop(0, 'rgba(255,226,165,0.36)'); gr.addColorStop(0.55, 'rgba(255,215,150,0.10)'); gr.addColorStop(1, 'rgba(255,215,150,0)');
    g.fillStyle = gr; g.fillRect(0, 0, W, FLOOR);
  });
  // skirting
  box(0, FLOOR - 62, W, 62, grad(0, FLOOR - 62, 0, FLOOR, ['#3b1c14', '#27110c'])); box(0, FLOOR - 62, W, 7, C.goldD); box(0, FLOOR - 50, W, 2, 'rgba(247,221,146,0.35)');
  // floor planks in perspective
  g.save(); g.beginPath(); g.rect(0, FLOOR, W, H - FLOOR); g.clip();
  g.fillStyle = grad(0, FLOOR, 0, H, ['#6b3f1f', '#8f5a2c', '#5d3519']); g.fillRect(0, FLOOR, W, H - FLOOR);
  const r = rnd(9), vy = FLOOR - 520;
  for (let i = -14; i <= 14; i++) {
    const x0 = 540 + i * 70, k = (H - vy) / (FLOOR - vy), xa = x0, xb = 540 + (x0 - 540) * k, xb2 = 540 + (x0 + 70 - 540) * k;
    poly([[xa, FLOOR], [x0 + 70, FLOOR], [xb2, H], [xb, H]], `rgba(${r() < 0.5 ? '255,220,170' : '30,12,0'},${0.03 + r() * 0.09})`);
    g.strokeStyle = 'rgba(35,15,4,0.55)'; g.lineWidth = 3; g.beginPath(); g.moveTo(xa, FLOOR); g.lineTo(xb, H); g.stroke();
    for (let j = 0; j < 2; j++) { const t = FLOOR + 40 + r() * 560, s = (t - vy) / (FLOOR - vy); g.beginPath(); g.moveTo(540 + (x0 - 540) * s, t); g.lineTo(540 + (x0 + 70 - 540) * s, t); g.stroke(); }
  }
  g.fillStyle = grad(0, FLOOR, 0, FLOOR + 90, ['rgba(20,5,0,0.5)', 'rgba(20,5,0,0)']); g.fillRect(0, FLOOR, W, 90);
  g.restore();
  // vignette
  const v = g.createRadialGradient(540, 860, 420, 540, 960, 1260); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(12,0,4,0.55)'); g.fillStyle = v; g.fillRect(0, 0, W, H);
}
function lamp(x, y) {
  g.save(); shadow(14, 8);
  box(x - 8, y - 38, 16, 30, C.goldD);
  box(x - 110, y - 14, 220, 30, grad(0, y - 14, 0, y + 16, [C.goldL, C.gold, C.goldD]), 15); g.restore();
  box(x - 92, y + 13, 184, 6, '#fff3c9', 3);
}
/* ornate gold frame; returns inner rect */
function frame(x, y, w, h, t = 56) {
  g.save(); shadow(46, 26, 0.65); box(x, y, w, h, C.goldD, 6); g.restore();
  const band = (ix, c) => {
    const ox = x + ix, oy = y + ix, ow = w - 2 * ix, oh = h - 2 * ix, s = c.s;
    poly([[ox, oy], [ox + ow, oy], [ox + ow - s, oy + s], [ox + s, oy + s]], c.t);
    poly([[ox + ow, oy], [ox + ow, oy + oh], [ox + ow - s, oy + oh - s], [ox + ow - s, oy + s]], c.r);
    poly([[ox + ow, oy + oh], [ox, oy + oh], [ox + s, oy + oh - s], [ox + ow - s, oy + oh - s]], c.b);
    poly([[ox, oy + oh], [ox, oy], [ox + s, oy + s], [ox + s, oy + oh - s]], c.l);
  };
  band(0, { s: t * 0.28, t: '#f9e29c', r: '#a87a2a', b: '#8c641f', l: '#e4bd62' });
  band(t * 0.28, { s: t * 0.46, t: '#b98a33', r: '#d9ad52', b: '#f0d07c', l: '#a17426' });
  band(t * 0.74, { s: t * 0.26, t: '#ffe9ac', r: '#9a6f24', b: '#7d581a', l: '#e8c46c' });
  // beads
  const m = t * 0.51, n = Math.round((w - 2 * m) / 30), nv = Math.round((h - 2 * m) / 30);
  const bead = (bx, by) => { circ(bx, by + 1.5, t * 0.1, '#7d581a'); circ(bx - 1, by - 1, t * 0.085, '#f4d886'); };
  for (let i = 0; i <= n; i++) { const bx = x + m + i * (w - 2 * m) / n; bead(bx, y + m); bead(bx, y + h - m); }
  for (let i = 1; i < nv; i++) { const by = y + m + i * (h - 2 * m) / nv; bead(x + m, by); bead(x + w - m, by); }
  [[x + m, y + m], [x + w - m, y + m], [x + m, y + h - m], [x + w - m, y + h - m]].forEach(([cx, cy]) => { for (let k = 0; k < 8; k++) circ(cx + Math.cos(k * 0.785) * t * 0.27, cy + Math.sin(k * 0.785) * t * 0.27, t * 0.14, k % 2 ? '#e9c66e' : '#c99c43'); circ(cx, cy, t * 0.18, '#ffeab0'); });
  box(x + t, y + t, w - 2 * t, h - 2 * t, '#1c0e0a');
  return [x + t + 6, y + t + 6, w - 2 * t - 12, h - 2 * t - 12];
}
/* brass engraved sign */
function plate(label, y = 232, size = 46) {
  g.save(); g.font = `600 ${size}px "Playfair Display"`; g.letterSpacing = '5px'; const w = g.measureText(label.toUpperCase()).width + 100; g.restore();
  g.save(); shadow(20, 10); box(540 - w / 2, y - 48, w, 96, grad(540 - w / 2, y - 48, 540 + w / 2, y + 48, ['#a97f31', '#f3d78a', '#c79c46', '#f0d284', '#9d742b']), 10); g.restore();
  g.strokeStyle = 'rgba(60,35,5,0.6)'; g.lineWidth = 2.5; g.beginPath(); g.roundRect(540 - w / 2 + 12, y - 36, w - 24, 72, 5); g.stroke();
  [-1, 1].forEach(s => circ(540 + s * (w / 2 - 28), y, 6, '#6e4c14'));
  text(label.toUpperCase(), 540, y + size * 0.34, size, { w: 600, color: '#2e1c06', sp: 5 });
}
function placard(title, sub, y = 1090) {
  g.save(); shadow(22, 12); box(200, y, 680, 138, C.cream, 6); g.restore();
  g.strokeStyle = C.brass; g.lineWidth = 3; g.strokeRect(212, y + 12, 656, 114);
  text(title, 540, y + 66, 44);
  text(sub, 540, y + 108, 29, { w: 600, it: true, color: '#7a5a4a' });
}
// words between *stars* are highlighted
function caption(lines, top = 1350) {
  const size = 54, lh = 76; g.save(); g.font = `600 ${size}px "Playfair Display"`;
  const widths = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.max(...widths) + 110, bh = lines.length * lh + 60, x0 = 540 - bw / 2;
  shadow(34, 18, 0.6); box(x0, top, bw, bh, C.cream, 10); noShadow();
  g.strokeStyle = C.brass; g.lineWidth = 4; g.strokeRect(x0 + 13, top + 13, bw - 26, bh - 26); g.lineWidth = 1.5; g.strokeRect(x0 + 22, top + 22, bw - 44, bh - 44);
  g.textAlign = 'left'; let on = false;
  lines.forEach((l, i) => {
    let x = 540 - widths[i] / 2; const by = top + 83 + i * lh;
    l.split('*').forEach((part, k) => { if (k > 0) on = !on; g.font = `${on ? 800 : 600} ${size}px "Playfair Display"`; g.fillStyle = on ? C.wine : C.ink; g.fillText(part, x, by); g.font = `600 ${size}px "Playfair Display"`; x += g.measureText(part).width; });
  });
  g.restore();
}
function rope(y = 1700, s = 1) {
  g.save(); g.translate(540, y); g.scale(s, s); g.translate(-540, -y);
  const posts = [90, 540, 990];
  for (let i = 0; i < 2; i++) { const a = posts[i], b = posts[i + 1]; g.save(); shadow(14, 22, 0.45); g.lineCap = 'round'; g.strokeStyle = '#7e0f1f'; g.lineWidth = 30; g.beginPath(); g.moveTo(a, y - 78); g.quadraticCurveTo((a + b) / 2, y + 40, b, y - 78); g.stroke(); noShadow(); g.strokeStyle = '#b3243a'; g.lineWidth = 12; g.beginPath(); g.moveTo(a, y - 84); g.quadraticCurveTo((a + b) / 2, y + 34, b, y - 84); g.stroke(); g.restore(); }
  posts.forEach(x => {
    g.save(); g.fillStyle = 'rgba(20,5,0,0.4)'; g.beginPath(); g.ellipse(x, y + 128, 80, 20, 0, 0, 7); g.fill();
    const m = grad(x - 50, 0, x + 50, 0, [C.goldD, C.goldL, C.gold, C.goldD]);
    g.beginPath(); g.ellipse(x, y + 118, 66, 20, 0, 0, 7); g.fillStyle = m; g.fill();
    box(x - 30, y + 96, 60, 22, m, 8); box(x - 13, y - 100, 26, 202, m, 8); box(x - 22, y - 92, 44, 26, m, 8); circ(x, y - 116, 25, m); g.restore();
  });
  g.restore();
}
/* visitor seen from behind; (x, y) = floor point between the feet; about 470 tall at s=1 */
function visitor(x, y, s = 1, coat = '#1f4e5f', hair = '#2b1a12') {
  g.save(); g.translate(x, y); g.scale(s, s);
  g.fillStyle = 'rgba(15,4,0,0.4)'; g.beginPath(); g.ellipse(0, 2, 105, 20, 0, 0, 7); g.fill();
  shadow(16, 8, 0.35);
  [-1, 1].forEach(m => { box(m * 36 - 26, -158, 52, 148, '#2a2430', 18); box(m * 38 - 33, -26, 66, 30, '#140d0c', 14); });
  // neck sits under both the head and the collar so there is never a gap
  box(-25, -392, 50, 70, '#b87f55', 14);
  g.beginPath(); g.moveTo(-38, -352); g.bezierCurveTo(-92, -346, -108, -320, -112, -280); g.lineTo(-126, -128); g.quadraticCurveTo(0, -102, 126, -128); g.lineTo(112, -280); g.bezierCurveTo(108, -320, 92, -346, 38, -352); g.quadraticCurveTo(0, -338, -38, -352); g.fillStyle = coat; g.fill();
  noShadow();
  g.strokeStyle = 'rgba(0,0,0,0.25)'; g.lineWidth = 5; g.lineCap = 'round'; [-1, 1].forEach(m => { g.beginPath(); g.moveTo(m * 72, -272); g.quadraticCurveTo(m * 80, -200, m * 84, -132); g.stroke(); }); g.beginPath(); g.moveTo(0, -300); g.lineTo(0, -122); g.stroke();
  shadow(10, 6, 0.3); g.beginPath(); g.ellipse(0, -410, 62, 68, 0, 0, 7); g.fillStyle = hair; g.fill(); noShadow();
  circ(0, -478, 27, hair);
  g.strokeStyle = 'rgba(255,225,190,0.2)'; g.lineWidth = 5; g.beginPath(); g.arc(0, -410, 46, Math.PI * 1.15, Math.PI * 1.45); g.stroke();
  g.restore();
}


function visitor(x, y, s = 1, mood = 'curious', look = 0) {
  const skin = '#d39a6e', skinD = '#b87f55', hair = '#3d2417', coat = '#1f4e5f';
  g.save(); g.translate(x, y); g.scale(s, s);
  g.fillStyle = 'rgba(15,4,0,0.4)'; g.beginPath(); g.ellipse(0, 2, 105, 20, 0, 0, 7); g.fill();
  shadow(16, 8, 0.35);
  // hair behind head and shoulders
  g.beginPath(); g.moveTo(-70, -420); g.bezierCurveTo(-78, -520, 78, -520, 70, -420); g.bezierCurveTo(76, -370, 82, -320, 66, -300); g.lineTo(-66, -300); g.bezierCurveTo(-82, -320, -76, -370, -70, -420); g.fillStyle = hair; g.fill();
  [-1, 1].forEach(m => { box(m * 26 - 21, -158, 42, 148, '#2a2430', 16); box(m * 28 - 28, -26, 56, 30, '#140d0c', 14); });
  box(-25, -352, 50, 70, skinD, 14);
  g.beginPath(); g.moveTo(-34, -332); g.bezierCurveTo(-64, -326, -76, -300, -80, -260); g.lineTo(-86, -128); g.quadraticCurveTo(0, -110, 86, -128); g.lineTo(80, -260); g.bezierCurveTo(76, -300, 64, -326, 34, -332); g.quadraticCurveTo(0, -300, -34, -332); g.fillStyle = coat; g.fill();
  [-1, 1].forEach(m => { g.beginPath(); g.moveTo(m * 76, -282); g.quadraticCurveTo(m * 106, -196, m * 96, -112); g.lineWidth = 34; g.lineCap = 'round'; g.strokeStyle = coat; g.stroke(); circ(m * 96, -94, 20, skin); });
  noShadow();
  // head, fringe
  g.beginPath(); g.ellipse(0, -410, 60, 68, 0, 0, 7); g.fillStyle = skin; g.fill();
  g.beginPath(); g.moveTo(-64, -400); g.bezierCurveTo(-76, -520, 76, -520, 64, -400); g.bezierCurveTo(56, -428, 42, -446, 28, -450); g.bezierCurveTo(4, -432, -30, -430, -46, -442); g.bezierCurveTo(-56, -432, -62, -416, -64, -400); g.fillStyle = '#4d2f1f'; g.fill();
  // face
  if (mood === 'happy') { g.strokeStyle = '#241512'; g.lineWidth = 5; g.lineCap = 'round'; [-24, 24].forEach(ex => { g.beginPath(); g.arc(ex, -404, 10, Math.PI * 1.12, Math.PI * 1.88); g.stroke(); }); }
  else [-24, 24].forEach(ex => { g.beginPath(); g.ellipse(ex, -408, 13, 15, 0, 0, 7); g.fillStyle = '#fff'; g.fill(); circ(ex + look, -405, 6.5, '#241512'); circ(ex + look + 2, -408, 2, '#fff'); });
  g.strokeStyle = hair; g.lineWidth = 5; g.lineCap = 'round'; [[-38, -432, -24, -440, -10, -434], [10, -434, 24, -440, 38, -432]].forEach(b => { g.beginPath(); g.moveTo(b[0], b[1]); g.quadraticCurveTo(b[2], b[3], b[4], b[5]); g.stroke(); });
  g.fillStyle = 'rgba(226,100,74,0.35)'; [-38, 38].forEach(cx => { g.beginPath(); g.ellipse(cx, -382, 11, 8, 0, 0, 7); g.fill(); });
  g.strokeStyle = '#7a2f24'; g.fillStyle = '#7a2f24'; g.lineWidth = 5;
  if (mood === 'happy') { g.beginPath(); g.moveTo(-20, -372); g.quadraticCurveTo(0, -340, 20, -372); g.closePath(); g.fill(); } else { g.beginPath(); g.moveTo(-14, -368); g.quadraticCurveTo(0, -358, 14, -368); g.stroke(); }
  g.restore();
}

/* ---------- old web ---------- */
function bevel(x, y, w, h, fill = '#c3c3c3', inset = false) { box(x, y, w, h, inset ? '#fff' : '#555'); box(x, y, w - 4, h - 4, inset ? '#555' : '#fff'); box(x + 4, y + 4, w - 8, h - 8, fill); }
function oldBrowser([x, y, w, h], title, body) {
  box(x, y, w, h, '#c3c3c3');
  box(x + 8, y + 8, w - 16, 52, grad(x, 0, x + w, 0, ['#000a80', '#1485d4']));
  text(title, x + 26, y + 45, 29, { font: 'Comic Neue', w: 700, color: '#fff', align: 'left' });
  ['_', '□', '×'].forEach((s, i) => { const bx = x + w - 148 + i * 46; bevel(bx, y + 15, 40, 38); text(s, bx + 20, y + 43, 30, { font: 'Comic Neue', w: 700 }); });
  bevel(x + 8, y + 70, w - 16, 46, '#fff', true); web('http://www.mybusiness.example', x + 28, y + 102, 25, '#222', 'left');
  const bx = x + 8, by = y + 126, bw = w - 16, bh = h - 134;
  g.save(); g.beginPath(); g.rect(bx, by, bw, bh); g.clip(); body(bx, by, bw, bh); g.restore();
}
function stripes(x, y, w, h) { g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); box(x, y, w, h, '#ffd400'); for (let i = -h; i < w + h; i += 76) poly([[x + i, y + h], [x + i + h, y], [x + i + h + 38, y], [x + i + 38, y + h]], '#161616'); g.restore(); }
function cobweb(x, y, sx, sy, R = 170) {
  g.save(); g.translate(x, y); g.scale(sx, sy); g.strokeStyle = 'rgba(90,90,90,0.55)'; g.lineWidth = 2.5;
  const angs = [0, 0.3, 0.62, 0.95, 1.27, 1.57];
  angs.forEach(a => { g.beginPath(); g.moveTo(0, 0); g.lineTo(Math.cos(a) * R, Math.sin(a) * R); g.stroke(); });
  [0.3, 0.52, 0.74, 0.94].forEach(k => { g.beginPath(); angs.forEach((a, i) => { const px = Math.cos(a) * R * k, py = Math.sin(a) * R * k; if (!i) g.moveTo(px, py); else { const am = (a + angs[i - 1]) / 2; g.quadraticCurveTo(Math.cos(am) * R * k * 0.84, Math.sin(am) * R * k * 0.84, px, py); } }); g.stroke(); });
  g.restore();
}
function spider(x, y0, y) { g.strokeStyle = 'rgba(80,80,80,0.8)'; g.lineWidth = 2.5; g.beginPath(); g.moveTo(x, y0); g.lineTo(x, y); g.stroke(); g.strokeStyle = '#111'; g.lineWidth = 4; for (let m of [-1, 1]) for (let i = 0; i < 4; i++) { g.beginPath(); g.moveTo(x, y + 14); g.quadraticCurveTo(x + m * 26, y - 6 + i * 11, x + m * 32, y + 6 + i * 13); g.stroke(); } circ(x, y + 16, 15, '#111'); }
function cone(x, y, s) { g.save(); g.translate(x, y); g.scale(s, s); box(-92, 92, 184, 28, '#d9530f', 6); poly([[-22, -100], [22, -100], [66, 92], [-66, 92]], '#f26a1b'); poly([[-35, -42], [35, -42], [45, 2], [-45, 2]], '#fff'); poly([[-52, 32], [52, 32], [59, 62], [-59, 62]], '#fff'); g.restore(); }

const FR = [130, 370, 820, 660];   // exhibit frame
function exhibit(n, draw, title, sub) {
  room([[540, 320]]); plate('Exhibit ' + n); lamp(540, 328);
  draw(frame(...FR)); placard(title, sub);
}

/* ---------- scenes ---------- */
const S = {
  1() {
    room([[540, 300]]);
    plate('Now showing');
    // title board
    const [x, y, w, h] = frame(110, 340, 860, 420, 48);
    box(x, y, w, h, C.cream);
    text('THE MUSEUM OF', 540, y + 100, 66, { sp: 4 });
    text('Old', 540, y + 194, 92, { it: true, color: C.wine });
    text('WEBSITES', 540, y + 292, 100, { color: C.wine, sp: 5 });
    // two small pieces either side of the visitor
    const a = frame(100, 860, 250, 270, 32); box(...a, '#c3c3c3');
    web('visitor no.', 225, 950, 33); box(150, 975, 150, 66, '#111'); text('000042', 225, 1022, 38, { font: 'Comic Neue', w: 700, color: '#42ff6b', sp: 3 });
    const b = frame(730, 860, 250, 270, 32); box(...b, '#008080');
    g.save(); g.translate(855, 995); poly([[-44, -66], [44, -66], [8, -4], [8, 4], [44, 66], [-44, 66], [-8, 4], [-8, -4]], '#fff'); poly([[-26, 50], [26, 50], [0, 18]], '#f2c14e'); poly([[-20, -40], [20, -40], [0, -14]], '#f2c14e'); box(-56, -80, 112, 16, '#222', 4); box(-56, 66, 112, 16, '#222', 4); g.restore();
    visitor(540, 1308, 0.98, 'curious', 6);
    caption(['Welcome to the *Museum*', '*of Old Websites*. Please', "don't touch the *pop-ups*."]);
    rope(1782, 0.84);
  },
  2() {
    exhibit('No. 1', (r) => oldBrowser(r, 'My Business - Home', (x, y, w, h) => {
      box(x, y, w, h, '#fff'); stripes(x, y, w, 52); stripes(x, y + h - 52, w, 52);
      cone(x + 140, y + 220, 0.82);
      web('UNDER', x + 430, y + 150, 66, '#d40000'); web('CONSTRUCTION!', x + 430, y + 218, 58, '#d40000');
      web('Check back soon :)', x + 430, y + 284, 36, '#0000cc');
      box(x + 345, y + 296, 172, 3, '#0000cc');
    }), 'Under Construction', 'It was going to be great.');
    caption(['Exhibit one: *under*', '*construction*. Still waiting.']);
    rope(1750);
  },
  3() {
    exhibit('No. 2', (r) => oldBrowser(r, 'Welcome!!!', (x, y, w, h) => {
      box(x, y, w, h, '#000080');
      web('~ Watch our INTRO ~', x + w / 2, y + 62, 42, '#ffff33');
      bevel(x + 90, y + 84, w - 180, 222, '#d8d8d8', true);
      const px = x + w / 2, py = y + 150; g.save(); g.translate(px, py); g.scale(0.85, 0.85); box(-44, -34, 88, 78, '#8d8d8d', 8); circ(0, -34, 18, '#8d8d8d'); circ(44, 6, 18, '#8d8d8d'); circ(-44, 6, 18, '#d8d8d8'); g.restore();
      web('This content requires', px, y + 232, 34, '#333'); web('Flash Player', px, y + 274, 38, '#333');
      bevel(x + w / 2 - 130, y + 326, 260, 56); web('SKIP INTRO >>', x + w / 2, y + 364, 30);
    }), 'The Flash Intro', "Hasn't played in years.");
    caption(['Exhibit two: the *Flash* intro.', "It hasn't played in *years*."]);
    rope(1750);
  },
  4() {
    room([[540, 320]]); plate('Exhibit No. 3'); lamp(540, 328);
    // display case on a plinth
    g.save(); shadow(40, 22, 0.6); box(180, 950, 720, 90, grad(0, 950, 0, 1040, ['#4b261a', '#2b130d']), 8); g.restore(); box(168, 936, 744, 26, grad(168, 0, 912, 0, [C.goldD, C.goldL, C.gold, C.goldD]), 5);
    box(215, 385, 650, 551, 'rgba(205,232,240,0.14)', 8);
    // phone with a shrunken desktop menu
    g.save(); g.translate(470, 666); g.rotate(-0.045); shadow(30, 16); box(-148, -255, 296, 505, '#171313', 46); noShadow(); box(-132, -239, 264, 473, '#fdfaf0', 32); box(-48, -227, 96, 24, '#171313', 12);
    box(-132, -160, 264, 96, '#fff'); web('OUR MENU', 0, -146, 17, '#333');
    const r = rnd(31); for (let c = 0; c < 3; c++) for (let i = 0; i < 12; i++) { const yy = -132 + i * 6; box(-120 + c * 84, yy, 30 + r() * 34, 2.5, '#555'); box(-52 + c * 84, yy, 7, 2.5, '#555'); }
    g.restore();
    // magnifier
    g.save(); shadow(24, 16, 0.5); g.strokeStyle = '#3a2416'; g.lineWidth = 36; g.lineCap = 'round'; g.beginPath(); g.moveTo(748, 790); g.lineTo(810, 870); g.stroke(); circ(680, 700, 112, '#fdfaf0'); noShadow();
    g.save(); g.beginPath(); g.arc(680, 700, 108, 0, 7); g.clip(); web('Soup  $6', 680, 676, 44, '#333'); web('Salad  $9', 680, 730, 44, '#333'); g.restore();
    g.strokeStyle = C.gold; g.lineWidth = 18; g.beginPath(); g.arc(680, 700, 112, 0, 7); g.stroke(); g.strokeStyle = 'rgba(255,255,255,0.7)'; g.lineWidth = 8; g.beginPath(); g.arc(680, 700, 86, Math.PI * 1.08, Math.PI * 1.4); g.stroke(); g.restore();
    // glass edges
    g.strokeStyle = 'rgba(255,245,215,0.55)'; g.lineWidth = 4; g.strokeRect(215, 385, 650, 551);
    poly([[250, 385], [330, 385], [215, 560], [215, 440]], 'rgba(255,255,255,0.09)'); poly([[865, 640], [865, 720], [720, 936], [668, 936]], 'rgba(255,255,255,0.07)');
    placard('The Pinch-and-Zoom Menu', 'Bring your own magnifier.');
    caption(['Exhibit three: the menu', 'you *pinch and zoom*', 'just to read.']);
    rope(1782, 0.84);
  },
  5() {
    exhibit('No. 4', (r) => oldBrowser(r, 'News', (x, y, w, h) => {
      box(x, y, w, h, '#fdf6d8');
      web('*** LATEST NEWS ***', x + w / 2, y + 100, 52, '#990000');
      box(x + 90, y + 128, w - 180, 4, '#990000');
      web('Posted: March 3, 2014', x + w / 2, y + 196, 38, '#222');
      web('"Check out our new website!"', x + w / 2, y + 274, 40, '#0000cc');
      web('0 comments', x + w / 2, y + 352, 32, '#777');
      cobweb(x, y, 1, 1, 140); cobweb(x + w, y + h, -1, -1, 190); spider(x + w - 86, y, y + 92);
    }), 'The Latest News', 'Not the latest.');
    caption(['Exhibit four: the *latest*', '*news*, from *2014*.']);
    rope(1750);
  },
  6() {
    room([[540, 320]]); plate('The new wing'); lamp(540, 328);
    g.save(); shadow(46, 26, 0.6); box(150, 370, 780, 856, '#f3efe8', 10); g.restore();
    box(178, 398, 724, 800, '#fff', 4);
    box(178, 398, 724, 238, grad(178, 398, 902, 636, ['#12604f', '#1d8a6d']));
    text('Copper Comb Barbers', 540, 500, 56, { color: '#fff' }); text('Walk-ins welcome', 540, 566, 36, { w: 600, it: true, color: '#d9f3e8' });
    const row = (y, a, b, icon) => { box(214, y, 652, 122, '#eef4f1', 20); circ(284, y + 61, 38, '#1d8a6d'); icon(284, y + 61); text(a, 346, y + 55, 36, { align: 'left' }); text(b, 346, y + 97, 30, { w: 600, align: 'left', color: '#5d6d68' }); };
    row(668, 'Open today', '9 AM to 6 PM', (x, y) => { g.strokeStyle = '#fff'; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); g.arc(x, y, 20, 0, 7); g.moveTo(x, y - 11); g.lineTo(x, y); g.lineTo(x + 10, y + 6); g.stroke(); });
    row(810, '210 Alder Avenue', 'Get directions', (x, y) => { g.beginPath(); g.moveTo(x, y + 25); g.bezierCurveTo(x - 6, y + 12, x - 19, y + 2, x - 19, y - 8); g.arc(x, y - 8, 19, Math.PI, 0); g.bezierCurveTo(x + 19, y + 2, x + 6, y + 12, x, y + 25); g.fillStyle = '#fff'; g.fill(); circ(x, y - 8, 7, '#1d8a6d'); });
    box(214, 968, 652, 118, '#d9482f', 59); text('Book a cut', 540, 1043, 48, { color: '#fff' });
    text('example site', 540, 1160, 28, { w: 600, it: true, color: '#8a817a' });
    caption(['Does yours belong in here?', 'Time for a *new one*.']);
    rope(1750);
  },
  7() {
    room([[540, 300]]);
    plate('Exit this way  →');
    const [x, y, w, h] = frame(110, 340, 860, 790, 52);
    box(x, y, w, h, C.cream);
    g.drawImage(window.LOGO, 230, y + 56, 620, 620 * window.LOGO.height / window.LOGO.width);
    text('READY TO LEAVE', 540, y + 340, 70); text('THE MUSEUM?', 540, y + 428, 70, { color: C.wine });
    g.save(); shadow(18, 10, 0.35); box(240, y + 476, 600, 120, C.wine, 60); g.restore(); text('Send me a DM', 540, y + 555, 56, { color: C.white });
    visitor(540, 1590, 0.8, 'happy');
    rope(1790, 0.9);
  },
};
window.draw = (n) => { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); noShadow(); S[n](); };

// progressive caption: window.CAPN = number of words shown
window.CAPN = 999; window.CAPCOUNT = 0;
caption = function (lines, top = 1350) {
  const size = 54, lh = 76; g.save(); g.font = `600 ${size}px "Playfair Display"`;
  const widths = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.max(...widths) + 110, bh = lines.length * lh + 60, x0 = 540 - bw / 2;
  shadow(34, 18, 0.6); box(x0, top, bw, bh, C.cream, 10); noShadow();
  g.strokeStyle = C.brass; g.lineWidth = 4; g.strokeRect(x0 + 13, top + 13, bw - 26, bh - 26); g.lineWidth = 1.5; g.strokeRect(x0 + 22, top + 22, bw - 44, bh - 44);
  g.textAlign = 'left'; let on = false, k = 0;
  lines.forEach((l, i) => {
    let x = 540 - widths[i] / 2; const by = top + 83 + i * lh;
    l.split('*').forEach((part, pi) => {
      if (pi > 0) on = !on;
      part.split(/( )/).forEach(tok => {
        g.font = `${on ? 800 : 600} ${size}px "Playfair Display"`;
        if (tok !== '' && tok !== ' ') { k++; if (k <= window.CAPN) { g.fillStyle = on ? C.wine : C.ink; g.fillText(tok, x, by); } }
        x += g.measureText(tok).width;
      });
    });
  });
  window.CAPCOUNT = k;
  g.restore();
};
