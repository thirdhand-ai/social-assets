// "Field Notes: The Local Customer" - cut paper nature documentary, 1080x1920
const W = 1080, H = 1920;
const cv = document.getElementById('c');
let g = cv.getContext('2d');
const C = { sky: '#f3e5c3', sun: '#eeb02f', sage: '#a9bd86', moss: '#6f9457', leaf: '#3f7048', deep: '#22492f', night: '#16331f',
  cream: '#fbf3df', kraft: '#c9a574', ink: '#2a2118', coral: '#e2644a', mustard: '#f2b937', skin: '#d39a6e', skinD: '#b87f55', hair: '#3d2417', blue: '#3f7f92', white: '#fffdf6' };

function rnd(seed) { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
let NOISE;
function noisePat() {
  if (!NOISE) {
    const c = document.createElement('canvas'); c.width = c.height = 400; const x = c.getContext('2d'), im = x.createImageData(400, 400), r = rnd(4);
    for (let i = 0; i < im.data.length; i += 4) { const v = r() < 0.5 ? 0 : 255; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = r() * 22; }
    x.putImageData(im, 0, 0);
    for (let i = 0; i < 420; i++) { x.strokeStyle = r() < 0.5 ? 'rgba(255,255,255,0.14)' : 'rgba(60,35,10,0.10)'; x.lineWidth = 1; const px = r() * 400, py = r() * 400, a = r() * 6.3, l = 4 + r() * 12; x.beginPath(); x.moveTo(px, py); x.quadraticCurveTo(px + Math.cos(a) * l / 2 + 3, py + Math.sin(a) * l / 2, px + Math.cos(a) * l, py + Math.sin(a) * l); x.stroke(); }
    NOISE = c;
  }
  return g.createPattern(NOISE, 'repeat');
}
/* every shape is a piece of paper: soft shadow, flat color, grain */
function paper(path, color, o = {}) {
  const { d = 10, a = 0.32, tex = true, edge = false } = o;
  g.save();
  if (d) { g.shadowColor = `rgba(30,18,6,${a})`; g.shadowBlur = d * 1.6; g.shadowOffsetX = d * 0.35; g.shadowOffsetY = d * 0.8; }
  g.beginPath(); path(); g.fillStyle = color; g.fill();
  g.shadowColor = 'transparent';
  if (edge) { g.strokeStyle = 'rgba(255,255,255,0.35)'; g.lineWidth = 2.5; g.stroke(); }
  if (tex) { g.clip(); g.fillStyle = noisePat(); g.fillRect(-1500, -1500, 4200, 4900); }
  g.restore();
}
const P = {
  rect: (x, y, w, h, r = 0) => () => { g.roundRect(x, y, w, h, r); },
  circ: (x, y, r) => () => { g.arc(x, y, r, 0, 7); },
  oval: (x, y, rx, ry, rot = 0) => () => { g.ellipse(x, y, rx, ry, rot, 0, 7); },
  poly: (pts) => () => { g.moveTo(pts[0][0], pts[0][1]); pts.slice(1).forEach(p => g.lineTo(p[0], p[1])); g.closePath(); },
  torn: (x, y, w, h, seed, j = 7) => () => {
    const r = rnd(seed), pts = []; const step = 22;
    for (let i = 0; i <= w; i += step) pts.push([x + i, y + (r() - 0.5) * j]);
    for (let i = step; i <= h; i += step) pts.push([x + w + (r() - 0.5) * j, y + i]);
    for (let i = w - step; i >= 0; i -= step) pts.push([x + i, y + h + (r() - 0.5) * j]);
    for (let i = h - step; i > 0; i -= step) pts.push([x + (r() - 0.5) * j, y + i]);
    P.poly(pts)();
  },
};
function text(str, x, y, size, o = {}) {
  const { font = 'Fraunces', w = 900, color = C.ink, align = 'center', sp = 0 } = o;
  g.save(); g.font = `${w} ${size}px "${font}"`; g.textAlign = align; g.letterSpacing = sp + 'px'; g.fillStyle = color; g.fillText(str, x, y); g.restore();
}
const hand = (s, x, y, size, color = C.ink, align = 'center') => text(s, x, y, size, { font: 'Caveat', w: 700, color, align });

/* ---------- plants ---------- */
function leaf(x, y, len, wid, ang, color, o = {}) {
  g.save(); g.translate(x, y); g.rotate(ang);
  paper(() => { g.moveTo(0, 0); g.bezierCurveTo(len * 0.18, -wid, len * 0.68, -wid * 0.82, len, 0); g.bezierCurveTo(len * 0.68, wid * 0.82, len * 0.18, wid, 0, 0); }, color, { d: o.d ?? 12 });
  g.strokeStyle = 'rgba(255,248,220,0.34)'; g.lineWidth = Math.max(3, wid * 0.045); g.lineCap = 'round';
  g.beginPath(); g.moveTo(len * 0.05, 0); g.quadraticCurveTo(len * 0.5, wid * 0.08, len * 0.9, 0); g.stroke();
  for (let i = 1; i <= 3; i++) { const px = len * (0.18 + i * 0.17); [-1, 1].forEach(s => { g.beginPath(); g.moveTo(px, 2 * s); g.quadraticCurveTo(px + len * 0.07, s * wid * 0.2, px + len * 0.13, s * wid * (0.42 - i * 0.05)); g.stroke(); }); }
  g.restore();
}
function monstera(x, y, s, ang, color) {
  g.save(); g.translate(x, y); g.rotate(ang); g.scale(s, s);
  paper(() => {
    g.moveTo(0, 0);
    const side = (m) => [[60, -150], [150, -120], [110, -95], [200, -175], [270, -140], [215, -105], [320, -160], [380, -105], [320, -80], [420, -90], [470, 0]].map(p => [p[0], p[1] * m]);
    side(1).forEach(p => g.lineTo(p[0], p[1])); side(-1).reverse().slice(1).forEach(p => g.lineTo(p[0], p[1])); g.closePath();
  }, color, { d: 14 });
  g.strokeStyle = 'rgba(255,248,220,0.3)'; g.lineWidth = 9; g.lineCap = 'round'; g.beginPath(); g.moveTo(20, 0); g.lineTo(430, 0); g.stroke();
  g.restore();
}
function bushes(seed, y, color, hBase = 120) {
  const r = rnd(seed);
  paper(() => { g.moveTo(-40, H + 40); g.lineTo(-40, y); let x = -40; while (x < W + 40) { const w = 110 + r() * 130; g.quadraticCurveTo(x + w / 2, y - hBase * (0.45 + r() * 0.7), x + w, y + (r() - 0.5) * 50); x += w; } g.lineTo(x, H + 40); g.closePath(); }, color, { d: 14 });
}
function background(mode = 'day', sun = [880, 520, 130]) {
  const day = mode === 'day';
  g.fillStyle = day ? C.sky : C.sage; g.fillRect(0, 0, W, H); g.fillStyle = noisePat(); g.fillRect(0, 0, W, H);
  if (day && sun) paper(P.circ(...sun), C.sun, { d: 8, a: 0.2 });
  bushes(3, 880, day ? C.sage : '#8aa86d', 190);
  bushes(8, 1120, C.moss, 170);
  bushes(15, 1420, C.leaf, 150);
}
function jungleFrame(k = 1) {
  // corners and foreground
  monstera(-60, 130, 0.95 * k, 0.55, C.deep); leaf(-40, 330, 420 * k, 120 * k, 1.12, C.leaf); leaf(-30, 40, 380 * k, 105 * k, 0.12, C.moss);
  monstera(1150, 100, 0.85 * k, 2.55, C.leaf); leaf(1120, 20, 400 * k, 110 * k, 2.98, C.deep);
}
function foreground(seed = 1, lift = 0) {
  leaf(-60, 1800 - lift, 520, 150, -0.75, C.deep); leaf(-40, 1930 - lift, 600, 160, -0.28, C.leaf);
  monstera(1150, 1840 - lift, 1.05, -2.55, C.deep); leaf(1130, 1960 - lift, 520, 150, -2.95, C.moss);
  bushes(21 + seed, 1830 - lift * 0.5, C.night, 120);
  [[250, 1880, -1.75], [380, 1915, -1.2], [760, 1900, -1.95], [880, 1930, -1.35]].forEach((q, i) => leaf(q[0], q[1] - lift * 0.4, 230, 62, q[2], i % 2 ? C.leaf : C.deep));
}

/* ---------- the customer (no ears) ---------- */
function limb(pts, wdt, color) {
  g.save(); g.shadowColor = 'rgba(30,18,6,0.28)'; g.shadowBlur = 14; g.shadowOffsetY = 7; g.strokeStyle = color; g.lineWidth = wdt; g.lineCap = 'round'; g.lineJoin = 'round';
  g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); g.quadraticCurveTo(pts[1][0], pts[1][1], pts[2][0], pts[2][1]); g.stroke(); g.restore();
}
// origin = center of head. head is 200 x 232; shoulders 360 wide
function customer(x, y, s, mood = 'curious', o = {}) {
  g.save(); g.translate(x, y); g.scale(s, s); if (o.flip) g.scale(-1, 1);
  // hair behind
  paper(() => { g.moveTo(-132, -10); g.bezierCurveTo(-142, -178, 142, -178, 132, -10); g.bezierCurveTo(140, 70, 150, 124, 118, 164); g.quadraticCurveTo(80, 186, 36, 156); g.lineTo(-36, 156); g.quadraticCurveTo(-80, 186, -118, 164); g.bezierCurveTo(-150, 120, -140, 70, -132, -10); }, C.hair, { d: 12 });
  // neck
  paper(P.rect(-36, 70, 72, o.headOnly ? 85 : 120, 24), C.skinD, { d: 0 });
  // torso
  if (!o.headOnly) paper(() => { g.moveTo(-40, 148); g.bezierCurveTo(-124, 156, -176, 188, -186, 260); g.lineTo(-218, 790); g.lineTo(218, 790); g.lineTo(186, 260); g.bezierCurveTo(176, 188, 124, 156, 40, 148); g.quadraticCurveTo(0, 212, -40, 148); }, o.shirt || C.coral, { d: 12 });
  // head
  paper(() => { g.moveTo(0, -116); g.bezierCurveTo(70, -116, 100, -62, 100, 0); g.bezierCurveTo(100, 70, 54, 116, 0, 116); g.bezierCurveTo(-54, 116, -100, 70, -100, 0); g.bezierCurveTo(-100, -62, -70, -116, 0, -116); }, C.skin, { d: 8 });
  // fringe
  paper(() => { g.moveTo(-106, 6); g.bezierCurveTo(-124, -168, 124, -168, 106, 6); g.bezierCurveTo(96, -34, 74, -56, 54, -62); g.bezierCurveTo(14, -30, -48, -30, -76, -50); g.bezierCurveTo(-92, -36, -102, -18, -106, 6); }, '#4d2f1f', { d: 6 });
  // eyes
  const look = o.look ?? 0;
  if (mood === 'happy') {
    g.strokeStyle = C.ink; g.lineWidth = 8; g.lineCap = 'round'; [-40, 40].forEach(ex => { g.beginPath(); g.arc(ex, 8, 17, Math.PI * 1.12, Math.PI * 1.88); g.stroke(); });
  } else {
    [-40, 40].forEach(ex => { paper(P.oval(ex, 0, 21, mood === 'confused' ? 15 : 23), C.white, { d: 3, tex: false }); g.fillStyle = C.ink; g.beginPath(); g.arc(ex + look, 2, 10.5, 0, 7); g.fill(); g.fillStyle = '#fff'; g.beginPath(); g.arc(ex + look + 4, -2, 3.4, 0, 7); g.fill(); });
  }
  g.strokeStyle = C.hair; g.lineWidth = 8; g.lineCap = 'round';
  const brow = (x1, y1, cx, cy, x2, y2) => { g.beginPath(); g.moveTo(x1, y1); g.quadraticCurveTo(cx, cy, x2, y2); g.stroke(); };
  if (mood === 'confused') { brow(-62, -22, -40, -28, -20, -20); brow(20, -36, 42, -50, 64, -36); }
  else { brow(-60, -34, -40, -44, -20, -35); brow(20, -35, 40, -44, 60, -34); }
  // nose, cheeks, mouth
  g.strokeStyle = C.skinD; g.lineWidth = 7; g.beginPath(); g.moveTo(2, 16); g.quadraticCurveTo(14, 38, -4, 40); g.stroke();
  g.fillStyle = 'rgba(226,100,74,0.35)'; [-62, 62].forEach(cx => { g.beginPath(); g.ellipse(cx, 42, 19, 13, 0, 0, 7); g.fill(); });
  g.strokeStyle = '#7a2f24'; g.fillStyle = '#7a2f24'; g.lineWidth = 7;
  if (mood === 'happy') { g.beginPath(); g.moveTo(-36, 60); g.quadraticCurveTo(0, 108, 36, 60); g.closePath(); g.fill(); }
  else if (mood === 'confused') { g.beginPath(); g.moveTo(-24, 76); g.quadraticCurveTo(-8, 64, 4, 74); g.quadraticCurveTo(16, 84, 28, 68); g.stroke(); }
  else if (mood === 'hungry') { g.beginPath(); g.ellipse(0, 70, 20, 17, 0, 0, 7); g.fill(); }
  else { g.beginPath(); g.moveTo(-24, 66); g.quadraticCurveTo(0, 84, 24, 66); g.stroke(); }
  // arms and prop
  const sh = o.shirtD || '#c9503a';
  if (o.hold === 'phone') {
    limb([[-160, 262], [-232, 440], [-70, 400]], 74, sh); limb([[160, 262], [232, 440], [70, 400]], 74, sh);
    g.save(); g.rotate(-0.04); paper(P.rect(-68, 262, 136, 196, 24), C.ink, { d: 12 }); paper(P.circ(0, 290, 9), '#6a5d4c', { d: 0 }); g.restore();
    [[-66, 400, 1], [66, 400, -1]].forEach(h => { paper(P.circ(h[0], h[1], 35), C.skin, { d: 7 }); paper(P.oval(h[0] + h[2] * 22, h[1] - 18, 27, 14, h[2] * 0.35), C.skin, { d: 4 }); });
  } else if (o.hold === 'croissant') {
    limb([[-160, 262], [-224, 430], [-92, 372]], 74, sh); limb([[160, 262], [224, 430], [92, 372]], 74, sh);
    croissant(0, 356, 1.05);
    [[-100, 378], [100, 378]].forEach(h => paper(P.circ(h[0], h[1], 35), C.skin, { d: 7 }));
  } else if (!o.noArms && !o.headOnly) {
    limb([[-160, 262], [-215, 380], [-196, 520]], 72, sh); limb([[160, 262], [215, 380], [196, 520]], 72, sh);
  }
  g.restore();
}

/* ---------- props ---------- */
function croissant(x, y, s) {
  g.save(); g.translate(x, y); g.scale(s, s);
  const piece = (pts, col) => paper(() => { g.moveTo(pts[0], pts[1]); for (let i = 2; i < pts.length; i += 4) g.quadraticCurveTo(pts[i], pts[i + 1], pts[i + 2], pts[i + 3]); g.closePath(); }, col, { d: 7 });
  [-1, 1].forEach(m => {
    piece([m * 78, -8, m * 122, 6, m * 128, 62, m * 100, 42, m * 82, 34, m * 62, 30, m * 78, -8], '#c97b25');
    piece([m * 34, -42, m * 94, -34, m * 98, 28, m * 68, 36, m * 46, 40, m * 28, 32, m * 34, -42], '#df9530');
  });
  piece([-46, -46, 0, -76, 46, -46, 38, 10, 30, 42, 0, 38, -30, 42, -38, 10, -46, -46], '#efb04a');
  g.restore();
}
function bread(x, y, s) {
  g.save(); g.translate(x, y); g.scale(s, s);
  paper(() => { g.moveTo(-80, 50); g.lineTo(-80, -5); g.bezierCurveTo(-110, -20, -90, -75, -45, -66); g.bezierCurveTo(-20, -90, 30, -90, 48, -66); g.bezierCurveTo(95, -75, 112, -18, 80, -4); g.lineTo(80, 50); g.closePath(); }, '#d98c2e', { d: 6 });
  paper(P.rect(-60, -38, 120, 74, 26), '#f6d79a', { d: 0 });
  g.restore();
}
function pinIcon(x, y, s, color = C.coral) { g.save(); g.translate(x, y); g.scale(s, s); paper(() => { g.moveTo(0, 60); g.bezierCurveTo(-14, 30, -46, 6, -46, -22); g.arc(0, -22, 46, Math.PI, 0); g.bezierCurveTo(46, 6, 14, 30, 0, 60); }, color, { d: 5 }); paper(P.circ(0, -22, 17), C.cream, { d: 0 }); g.restore(); }
function phoneIcon(x, y, s, color) { g.save(); g.translate(x, y); g.scale(s, s); g.fillStyle = color; g.fill(new Path2D('M-36,-46 C-30,-52 -20,-54 -16,-48 L-4,-28 C-1,-22 -4,-17 -10,-12 L-15,-8 C-6,10 8,24 26,32 L31,25 C35,19 41,18 47,22 L64,36 C69,41 66,49 60,55 C52,63 42,66 30,63 C-12,52 -48,12 -52,-18 C-54,-30 -46,-38 -36,-46 Z')); g.restore(); }
function tape(x, y, w, rot) { g.save(); g.translate(x, y); g.rotate(rot); paper(P.torn(-w / 2, -24, w, 48, w | 0, 8), 'rgba(238,222,176,0.82)', { d: 2, a: 0.15 }); g.restore(); }
function check(x, y, s) { g.save(); g.translate(x, y); g.scale(s, s); paper(P.circ(0, 0, 44), '#4f9a52', { d: 8 }); g.strokeStyle = C.white; g.lineWidth = 12; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(-20, 2); g.lineTo(-5, 18); g.lineTo(22, -14); g.stroke(); g.restore(); }
function arrow(x1, y1, cx, cy, x2, y2, color = C.ink) {
  g.save(); g.strokeStyle = color; g.lineWidth = 7; g.lineCap = 'round'; g.beginPath(); g.moveTo(x1, y1); g.quadraticCurveTo(cx, cy, x2, y2); g.stroke();
  const a = Math.atan2(y2 - cy, x2 - cx); g.beginPath(); g.moveTo(x2 - 28 * Math.cos(a - 0.5), y2 - 28 * Math.sin(a - 0.5)); g.lineTo(x2, y2); g.lineTo(x2 - 28 * Math.cos(a + 0.5), y2 - 28 * Math.sin(a + 0.5)); g.stroke(); g.restore();
}
function note(str, x, y, rot, size = 60) {
  g.save(); g.translate(x, y); g.rotate(rot); g.font = `700 ${size}px Caveat`; const w = g.measureText(str).width + 60;
  paper(P.torn(-w / 2, -size * 0.78, w, size * 1.3, str.length * 7, 8), C.cream, { d: 9 }); hand(str, 0, size * 0.2, size); g.restore();
}
function header(label, y = 232) {
  g.save(); g.translate(540, y); g.rotate(-0.018); g.font = '700 54px Caveat'; const w = g.measureText(label).width + 90;
  paper(P.torn(-w / 2, -44, w, 88, 31, 9), C.kraft, { d: 10 }); hand(label, 0, 18, 54); g.restore(); tape(540 - 0.5 * 0 , y - 46, 120, 0.04);
}
// words between *stars* are highlighted
function caption(lines, top = 1350) {
  const size = 56; g.save(); g.font = `600 ${size}px Fraunces`;
  const widths = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.max(...widths) + 100, bh = lines.length * 76 + 56, y = top + bh / 2;
  paper(P.torn(540 - bw / 2, y - bh / 2, bw, bh, lines[0].length * 13, 10), C.night, { d: 16, a: 0.42, edge: true });
  g.textAlign = 'left'; let on = false;
  lines.forEach((l, i) => {
    let x = 540 - widths[i] / 2; const by = y - bh / 2 + 82 + i * 76;
    l.split('*').forEach((part, k) => { if (k > 0) on = !on; g.fillStyle = on ? C.mustard : C.cream; g.fillText(part, x, by); x += g.measureText(part).width; });
  });
  g.restore();
}
function tuft(x, y, s = 1, seed = 0) {
  const a = seed % 2 ? C.deep : C.leaf, b = seed % 2 ? C.leaf : C.moss;
  [[-110, 10, 330, 88, -2.55, a], [110, 10, 330, 88, -0.6, a], [-40, 40, 300, 80, -2.0, b], [50, 40, 310, 82, -1.1, b], [-190, 60, 300, 76, -0.12, C.deep], [190, 60, 300, 76, -3.02, C.deep]].forEach(q => leaf(x + q[0] * s, y + q[1] * s, q[2] * s, q[3] * s, q[4], q[5]));
}
function bigPhone(x, y, w, h, screen) {
  paper(P.rect(x - w / 2, y - h / 2, w, h, 70), C.ink, { d: 26, a: 0.45 });
  const sx = x - w / 2 + 22, sy = y - h / 2 + 22, sw = w - 44, sh = h - 44;
  g.save(); g.beginPath(); g.roundRect(sx, sy, sw, sh, 52); g.clip(); screen(sx, sy, sw, sh); g.restore();
  paper(P.rect(x - 70, sy + 14, 140, 34, 17), C.ink, { d: 0 });
}

/* ---------- scenes ---------- */
const S = {
  1() {
    background('day', [905, 830, 105]); jungleFrame(0.75);
    customer(540, 872, 0.97, 'curious', { hold: 'phone', look: 6 });
    bushes(41, 1590, C.leaf, 90); foreground(1, 280);
    header('Field Notes  ·  No. 1');
    g.save(); g.translate(540, 495); g.rotate(-0.012); paper(P.torn(-420, -150, 840, 300, 19, 12), C.cream, { d: 22, a: 0.42 }); tape(-395, -140, 140, -0.7); tape(395, -140, 140, 0.7);
    text('THE LOCAL', 0, -22, 104, { color: C.deep, sp: 3 }); text('CUSTOMER', 0, 100, 118, { color: C.coral, sp: 2 }); g.restore();
    caption(['Here we observe the', '*local customer* in her', 'natural habitat.']);
  },
  2() {
    background('day', [250, 500, 88]); jungleFrame(0.72);
    customer(315, 905, 0.94, 'hungry', { hold: 'phone', look: 8 });
    paper(P.circ(515, 790, 18), C.white, { d: 8 }); paper(P.circ(566, 736, 29), C.white, { d: 8 });
    paper(() => { [[775, 545, 178], [890, 590, 112], [660, 595, 112], [785, 650, 108], [690, 480, 100], [880, 485, 100]].forEach(c => { g.moveTo(c[0] + c[2], c[1]); g.arc(c[0], c[1], c[2], 0, 7); }); }, C.white, { d: 14, tex: false });
    bread(778, 524, 1.1); hand('so hungry', 778, 674, 66, C.coral);
    bushes(40, 1525, C.leaf, 90); foreground(2, 100); tuft(315, 1585, 1.15, 1);
    g.save(); g.translate(768, 940); g.rotate(0.035); paper(P.rect(-250, -52, 500, 104, 52), C.white, { d: 12 }); g.strokeStyle = C.ink; g.lineWidth = 8; g.beginPath(); g.arc(-192, -4, 20, 0, 7); g.moveTo(-178, 12); g.lineTo(-160, 30); g.stroke(); text('bakery near me', -128, 16, 46, { w: 600, align: 'left' }); g.restore();
    header('Observation: hunger');
    caption(["She's *hungry*. She's", 'found *your website*.']);
  },
  3() {
    background('flat'); jungleFrame(0.65);
    foreground(3, 110);
    header('Field study');
    const card = (n, y, rot, title, sub, icon) => {
      g.save(); g.translate(540, y); g.rotate(rot); paper(P.torn(-400, -112, 800, 224, n * 41, 8), C.cream, { d: 18 }); tape(0, -112, 160, -0.04 * n + 0.07);
      g.strokeStyle = 'rgba(63,127,146,0.22)'; g.lineWidth = 3; [20, 88].forEach(ly => { g.beginPath(); g.moveTo(-150, ly); g.lineTo(370, ly); g.stroke(); });
      paper(P.circ(-278, 0, 80), '#e8dcb8', { d: 6 }); icon(-278, 0);
      text(title, -158, 0, 52, { align: 'left' }); hand(sub, -156, 68, 52, C.blue, 'left'); hand(n + '.', 346, -42, 58, C.coral); g.restore();
    };
    card(1, 500, -0.022, 'What you sell', 'bread? cakes?', (x, y) => croissant(x, y - 2, 0.56));
    card(2, 825, 0.02, 'Where you are', 'is it close?', (x, y) => pinIcon(x, y - 2, 1.02));
    card(3, 1150, -0.016, 'How to reach you', 'can I call?', (x, y) => phoneIcon(x - 4, y - 4, 0.86, C.deep));
    caption(['She looks for three things:', '*what* you sell, *where* you', 'are, and *how* to reach you.']);
  },
  4() {
    background('flat'); jungleFrame(0.6);
    bigPhone(540, 792, 500, 890, (x, y, w, h) => {
      g.fillStyle = '#e9e6e0'; g.fillRect(x, y, w, h);
      g.fillStyle = '#8c5a74'; g.fillRect(x, y, w, 280); text('WELCOME!!!', x + w / 2, y + 180, 66, { color: '#ffe66d' });
      g.fillStyle = '#b9b4aa'; const r = rnd(77); for (let i = 0; i < 25; i++) { let px = x + 30; const py = y + 325 + i * 20; while (px < x + w - 60) { const lw = 20 + r() * 70; g.fillRect(px, py, Math.min(lw, x + w - 34 - px), 7); px += lw + 9; } }
      g.save(); g.translate(x + w / 2, y + 565); g.rotate(0.03); paper(P.rect(-180, -112, 360, 224, 16), C.white, { d: 18 }); text('JOIN OUR', 0, -30, 40); text('NEWSLETTER!', 0, 20, 40); paper(P.rect(-100, 44, 200, 46, 23), '#8c5a74', { d: 0 }); text('SIGN UP', 0, 77, 28, { color: C.white }); text('×', 152, -70, 44, { color: '#8a857c' }); g.restore();
    });
    customer(160, 1175, 0.64, 'confused', { look: 9, noArms: true });
    bushes(44, 1545, C.leaf, 90); foreground(4, 60); tuft(140, 1580, 0.85, 0);
    note('hours??', 152, 620, -0.12, 62); arrow(150, 680, 180, 800, 322, 828, C.night);
    note('address??', 922, 620, 0.1, 62); arrow(930, 680, 900, 800, 760, 828, C.night);
    note('phone??', 925, 1105, -0.08, 62); arrow(925, 1045, 890, 960, 766, 950, C.night);
    header('Warning: confusion');
    caption(["She can't *find* them.", 'Watch closely.']);
  },
  5() {
    background('day', [905, 640, 92]); jungleFrame(0.72);
    // signpost
    paper(P.rect(836, 860, 36, 440, 10), '#7a5230', { d: 10 });
    g.save(); g.translate(842, 868); g.rotate(-0.05); g.scale(0.8, 0.8); paper(P.poly([[-230, -90], [180, -90], [260, 0], [180, 90], [-230, 90]]), C.kraft, { d: 16 }); text('NEXT', -20, -12, 60); text('WEBSITE', -20, 56, 60); g.restore();
    // running away
    g.save(); g.translate(372, 810); g.rotate(0.17); g.scale(0.9, 0.9);
    limb([[-40, 330], [-150, 430], [-250, 400]], 66, '#2f5d6c'); limb([[30, 330], [150, 400], [110, 520]], 66, C.blue);
    paper(P.oval(-268, 392, 52, 30, -0.5), C.ink, { d: 6 }); paper(P.oval(128, 540, 54, 30, 0.1), C.ink, { d: 6 });
    limb([[-70, 90], [-210, 110], [-232, 10]], 52, '#b8452f');
    paper(P.poly([[-80, 40], [80, 40], [66, 345], [-76, 345]]), C.coral, { d: 10 });
    paper(P.rect(-86, 312, 160, 66, 30), C.blue, { d: 6 });
    limb([[70, 90], [180, 180], [245, 105]], 52, '#c9503a'); paper(P.circ(250, 98, 27), C.skin, { d: 5 }); paper(P.circ(-232, 4, 27), C.skinD, { d: 5 });
    customer(8, -48, 0.7, 'confused', { look: 12, noArms: true, headOnly: true });
    g.restore();
    g.strokeStyle = C.night; g.lineWidth = 9; g.lineCap = 'round'; [[62, 872, 105], [40, 938, 140], [66, 1004, 95]].forEach(q => { g.beginPath(); g.moveTo(q[0], q[1]); g.lineTo(q[0] + q[2], q[1] + 12); g.stroke(); });
    foreground(5, 100);
    header('Last seen: just now');
    text('GONE.', 540, 495, 180, { color: C.coral, sp: 4 });
    caption(["She's *gone*. Straight to", 'the *next* website.']);
  },
  6() {
    background('day', [915, 570, 105]); jungleFrame(0.65);
    bigPhone(462, 804, 536, 900, (x, y, w, h) => {
      g.fillStyle = C.white; g.fillRect(x, y, w, h);
      g.fillStyle = '#f6d79a'; g.fillRect(x, y, w, 300); croissant(x + w / 2, y + 140, 1.02); text('Honey Oat Bakery', x + w / 2, y + 256, 46);
      text('Fresh bread + pastries', x + w / 2, y + 376, 38, { w: 600 });
      const row = (yy, icon, a, b) => { paper(P.rect(x + 26, yy, w - 52, 118, 24), '#f1ead8', { d: 4, a: 0.18 }); icon(x + 90, yy + 59); text(a, x + 152, yy + 54, 36, { align: 'left' }); text(b, x + 152, yy + 96, 31, { w: 600, align: 'left', color: '#6a5d4c' }); };
      row(y + 420, (a, b) => pinIcon(a, b, 0.68), '12 Maple Street', 'Get directions');
      row(y + 558, (a, b) => { g.strokeStyle = C.deep; g.lineWidth = 7; g.beginPath(); g.arc(a, b, 29, 0, 7); g.moveTo(a, b - 17); g.lineTo(a, b); g.lineTo(a + 14, b + 8); g.stroke(); }, 'Open today', '7 AM to 3 PM');
      paper(P.rect(x + 26, y + 700, w - 52, 104, 52), C.coral, { d: 6 }); phoneIcon(x + w / 2 - 104, y + 750, 0.55, C.white); text('Call us', x + w / 2 + 34, y + 768, 48, { color: C.white });
      text('example site', x + w / 2, y + 842, 26, { w: 600, color: '#8a7d68' });
    });
    customer(902, 1078, 0.62, 'happy', { hold: 'croissant' });
    foreground(6, 60); tuft(935, 1540, 0.82, 1);
    // one check per answer: what, where, how to reach
    [740, 855, 1128].forEach(cy => check(124, cy, 0.88));
    note('she stays!', 905, 880, 0.09, 60);
    header('Success');
    caption(['But put the answers *up*', '*front*, and she *stays*.']);
  },
  7() {
    g.fillStyle = C.night; g.fillRect(0, 0, W, H); g.fillStyle = noisePat(); g.fillRect(0, 0, W, H);
    jungleFrame(0.85);
    paper(P.torn(110, 340, 860, 790, 5, 12), C.cream, { d: 28, a: 0.5 }); tape(150, 355, 170, -0.7); tape(930, 355, 170, 0.7);
    g.drawImage(window.LOGO, 230, 425, 620, 620 * window.LOGO.height / window.LOGO.width);
    text('WANT YOUR SITE', 540, 765, 76, { color: C.deep }); text('TO KEEP THEM?', 540, 862, 76, { color: C.deep });
    paper(P.rect(230, 945, 620, 128, 64), C.coral, { d: 16 }); text('Send me a DM', 540, 1031, 66, { color: C.white });
    customer(540, 1370, 0.9, 'happy', { hold: 'croissant' });
    foreground(7, 60); tuft(540, 1860, 1.2, 0);
  },
};
window.draw = (n) => { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); g.shadowColor = 'transparent'; S[n](); };

// progressive caption: window.CAPN = number of words shown
window.CAPN = 999; window.CAPCOUNT = 0;
caption = function (lines, top = 1350) {
  if (window.HIDE0 && window.CAPN === 0) { window.CAPCOUNT = lines.join(' ').split('*').join('').split(' ').filter(t => t !== '').length; return; }
  const size = 56; g.save(); g.font = `600 ${size}px Fraunces`;
  const widths = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.max(...widths) + 100, bh = lines.length * 76 + 56, y = top + bh / 2;
  paper(P.torn(540 - bw / 2, y - bh / 2, bw, bh, lines[0].length * 13, 10), C.night, { d: 16, a: 0.42, edge: true });
  g.textAlign = 'left'; let on = false, k = 0;
  lines.forEach((l, i) => {
    let x = 540 - widths[i] / 2; const by = y - bh / 2 + 82 + i * 76;
    l.split('*').forEach((part, pi) => {
      if (pi > 0) on = !on;
      part.split(/( )/).forEach(tok => {
        if (tok !== '' && tok !== ' ') { k++; if (k <= window.CAPN) { g.fillStyle = on ? C.mustard : C.cream; g.fillText(tok, x, by); } }
        x += g.measureText(tok).width;
      });
    });
  });
  window.CAPCOUNT = k; g.restore();
};
