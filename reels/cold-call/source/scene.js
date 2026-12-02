// "The Case of the Cold Call" - film noir frames, all drawn in code.
// draw(scene, t) renders one 1080x1920 frame. t is seconds inside the scene (for animation later).
const W = 1080, H = 1920;
const cv = document.getElementById('c');
let g = cv.getContext('2d');
const RED = '#d62436', CREAM = '#efe6d2', INK = '#16130f', AMBER = '#ffd489';

function rnd(seed) { let s = seed % 2147483647; if (s <= 0) s += 2147483646; return () => (s = s * 16807 % 2147483647) / 2147483647; }
function rr(x, y, w, h, r) { g.beginPath(); g.roundRect(x, y, w, h, r); }
function lin(x0, y0, x1, y1, stops) { const l = g.createLinearGradient(x0, y0, x1, y1); stops.forEach(s => l.addColorStop(s[0], s[1])); return l; }
function rad(x, y, r0, r1, stops) { const l = g.createRadialGradient(x, y, r0, x, y, r1); stops.forEach(s => l.addColorStop(s[0], s[1])); return l; }
function text(str, x, y, size, font, color, align = 'center', spacing = 0) {
  g.font = `${size}px ${font}`; g.fillStyle = color; g.textAlign = align; g.textBaseline = 'alphabetic';
  g.letterSpacing = spacing + 'px'; g.fillText(str, x, y); g.letterSpacing = '0px';
}
function shadow(blur, dy, a = 0.65, dx = 0) { g.shadowColor = `rgba(0,0,0,${a})`; g.shadowBlur = blur; g.shadowOffsetY = dy; g.shadowOffsetX = dx; }
function noShadow() { g.shadowColor = 'transparent'; g.shadowBlur = 0; g.shadowOffsetX = g.shadowOffsetY = 0; }

/* ---------- atmosphere ---------- */
function blinds(alpha, angle = -0.32, y0 = 0, y1 = H, cx = 540) {
  g.save(); g.globalCompositeOperation = 'screen'; g.filter = 'blur(9px)';
  g.beginPath(); g.rect(0, y0, W, y1 - y0); g.clip();
  g.translate(cx, (y0 + y1) / 2); g.rotate(angle);
  for (let y = -1300; y < 1300; y += 122) {
    g.fillStyle = lin(-760, 0, 760, 0, [[0, `rgba(255,236,200,0)`], [0.35, `rgba(255,236,200,${alpha})`], [0.7, `rgba(255,236,200,${alpha * 0.7})`], [1, 'rgba(255,236,200,0)']]);
    g.fillRect(-760, y, 1520, 52);
  }
  g.restore();
}
function lampCone(x, y, spread, len, a) {
  g.save(); g.globalCompositeOperation = 'screen'; g.filter = 'blur(26px)';
  g.beginPath(); g.moveTo(x - 60, y); g.lineTo(x + 60, y); g.lineTo(x + spread, y + len); g.lineTo(x - spread, y + len); g.closePath();
  g.fillStyle = lin(0, y, 0, y + len, [[0, `rgba(255,214,140,${a})`], [1, 'rgba(255,214,140,0.02)']]); g.fill(); g.restore();
}
function vignette(a = 0.82) { g.fillStyle = rad(540, 880, 420, 1300, [[0, 'rgba(0,0,0,0)'], [1, `rgba(0,0,0,${a})`]]); g.fillRect(0, 0, W, H); }
function grain(seed, a = 16) {
  const n = document.createElement('canvas'); n.width = 540; n.height = 960; const c = n.getContext('2d');
  const d = c.createImageData(540, 960), r = rnd(seed + 7);
  for (let i = 0; i < d.data.length; i += 4) { const v = r() * 255 | 0; d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = a + (r() < 0.0006 ? 120 : 0); }
  c.putImageData(d, 0, 0); g.save(); g.globalCompositeOperation = 'overlay'; g.drawImage(n, 0, 0, W, H); g.restore();
}

/* ---------- backgrounds ---------- */
function wood(top = '#2a241e', bot = '#100d0a', seed = 3) {
  g.fillStyle = lin(0, 0, 0, H, [[0, top], [1, bot]]); g.fillRect(0, 0, W, H);
  const r = rnd(seed);
  for (let i = 0; i < 6; i++) { const x = i * 190 - 20; g.fillStyle = 'rgba(0,0,0,0.45)'; g.fillRect(x, 0, 4, H); g.fillStyle = 'rgba(255,230,200,0.05)'; g.fillRect(x + 5, 0, 2, H); }
  g.lineWidth = 2;
  for (let i = 0; i < 260; i++) { const x = r() * W, y = r() * H, l = 80 + r() * 380; g.strokeStyle = r() < 0.5 ? 'rgba(0,0,0,0.28)' : 'rgba(255,225,190,0.05)'; g.beginPath(); g.moveTo(x, y); g.bezierCurveTo(x + 8 * r(), y + l * 0.3, x - 8 * r(), y + l * 0.7, x + 4, y + l); g.stroke(); }
}
function cork(seed = 9) {
  g.fillStyle = '#4a4136'; g.fillRect(0, 0, W, H); const r = rnd(seed);
  for (let i = 0; i < 16000; i++) { const x = r() * W, y = r() * H, s = 1 + r() * 4; g.fillStyle = r() < 0.55 ? `rgba(20,16,12,${0.2 + r() * 0.3})` : `rgba(215,195,165,${0.05 + r() * 0.16})`; g.beginPath(); g.ellipse(x, y, s, s * 0.7, r() * 3, 0, 7); g.fill(); }
  g.fillStyle = lin(0, 0, 0, H, [[0, 'rgba(0,0,0,0.35)'], [0.35, 'rgba(0,0,0,0)'], [1, 'rgba(0,0,0,0.6)']]); g.fillRect(0, 0, W, H);
}

/* ---------- props ---------- */
function pin(x, y, c = RED) {
  g.save(); shadow(10, 8, 0.6, 8); g.fillStyle = rad(x - 6, y - 7, 2, 24, [[0, '#ff8a8a'], [0.35, c], [1, '#4d060d']]); g.beginPath(); g.arc(x, y, 20, 0, 7); g.fill(); noShadow(); g.restore();
}
function string(pts) {
  g.save(); shadow(6, 12, 0.55, 6); g.strokeStyle = RED; g.lineWidth = 5; g.lineCap = 'round'; g.beginPath(); g.moveTo(...pts[0]);
  for (let i = 1; i < pts.length; i++) { const [a, b] = pts[i - 1], [c, d] = pts[i]; g.quadraticCurveTo((a + c) / 2, (b + d) / 2 + 34, c, d); }
  g.stroke(); g.restore();
}
function tape(x, y, w, rot) { g.save(); g.translate(x, y); g.rotate(rot); g.fillStyle = 'rgba(226,214,180,0.55)'; g.fillRect(-w / 2, -24, w, 48); g.restore(); }
function tag(letter, x, y, rot = -0.1) {
  g.save(); g.translate(x, y); g.rotate(rot); shadow(22, 14);
  g.fillStyle = '#e9b949'; g.beginPath(); g.moveTo(-96, -76); g.lineTo(96, -76); g.lineTo(96, 76); g.lineTo(-96, 76); g.closePath(); g.fill(); noShadow();
  g.strokeStyle = INK; g.lineWidth = 4; g.strokeRect(-82, -62, 164, 124);
  text('EXHIBIT', 0, -26, 34, 'Oswald', INK, 'center', 6); text(letter, 0, 52, 88, 'Oswald', INK);
  g.restore();
}
function phoneIcon(x, y, s, color) {
  g.save(); g.translate(x, y); g.scale(s, s); g.fillStyle = color;
  g.fill(new Path2D('M6.6 10.8c1.4 2.8 3.8 5.1 6.6 6.6l2.2-2.2c.3-.3.7-.4 1-.2 1.1.4 2.3.6 3.6.6.6 0 1 .4 1 1V20c0 .6-.4 1-1 1C10.6 21 3 13.4 3 4c0-.6.4-1 1-1h3.5c.6 0 1 .4 1 1 0 1.2.2 2.4.6 3.6.1.3 0 .7-.2 1z'));
  g.restore();
}
/* evidence card, 760x620, centred at x,y */
function card(kind, number, x, y, scale, rot, opt = {}) {
  g.save(); g.translate(x, y); g.rotate(rot); g.scale(scale, scale);
  shadow(44, 30, 0.7, 10); g.fillStyle = '#f2ead8'; rr(-380, -310, 760, 620, 8); g.fill(); noShadow();
  const title = { web: 'YOUR WEBSITE', social: 'FACEBOOK PAGE', map: 'MAP LISTING' }[kind];
  // photo area
  g.save(); g.beginPath(); g.rect(-350, -280, 700, 430); g.clip();
  g.fillStyle = '#d8d0bf'; g.fillRect(-350, -280, 700, 430);
  if (kind === 'web') {
    g.fillStyle = '#3b3631'; g.fillRect(-350, -280, 700, 64);
    [-318, -286, -254].forEach((cx, i) => { g.fillStyle = i === 0 ? RED : '#8e867a'; g.beginPath(); g.arc(cx, -248, 9, 0, 7); g.fill(); });
    g.fillStyle = '#bdb4a2'; rr(-220, -266, 540, 36, 18); g.fill(); text('maplestreetalterations.example', 50, -240, 24, 'Special Elite', INK);
    g.fillStyle = '#2b2723'; g.fillRect(-350, -216, 700, 176);
    text('MAPLE STREET', 0, -138, 62, 'Bebas Neue', CREAM, 'center', 6); text('A L T E R A T I O N S', 0, -86, 30, 'Oswald', '#c9bfa9');
    g.fillStyle = '#a49b89'; for (let i = 0; i < 3; i++) { rr(-310 + i * 215, -20, 190, 22, 6); g.fill(); rr(-310 + i * 215, 14, 150, 16, 6); g.fill(); }
  } else if (kind === 'social') {
    g.fillStyle = lin(0, -280, 0, -120, [[0, '#6b6358'], [1, '#2f2a25']]); g.fillRect(-350, -280, 700, 170);
    g.strokeStyle = 'rgba(240,230,210,0.35)'; g.lineWidth = 3; for (let i = -340; i < 350; i += 46) { g.beginPath(); g.moveTo(i, -280); g.lineTo(i + 60, -110); g.stroke(); }
    g.fillStyle = '#f2ead8'; g.beginPath(); g.arc(-240, -110, 74, 0, 7); g.fill(); g.fillStyle = '#34302b'; g.beginPath(); g.arc(-240, -110, 64, 0, 7); g.fill(); text('MS', -240, -86, 66, 'Bebas Neue', CREAM);
    text('Maple Street Alterations', -140, -56, 44, 'Oswald', INK, 'left');
    g.fillStyle = '#a49b89'; rr(-140, -34, 300, 18, 6); g.fill(); rr(-310, 8, 620, 18, 6); g.fill();
  } else {
    const r = rnd(41);
    g.fillStyle = '#c9c0ac'; g.fillRect(-350, -280, 700, 430);
    for (let i = 0; i < 7; i++) for (let j = 0; j < 5; j++) { g.fillStyle = r() < 0.5 ? '#bcb29d' : '#d3cab6'; g.fillRect(-360 + i * 108, -290 + j * 96, 92, 80); }
    g.strokeStyle = '#f7f1e2'; g.lineWidth = 26; [[-360, -120, 360, -170], [-360, 60, 360, 20], [-120, -290, -60, 160], [180, -290, 230, 160]].forEach(l => { g.beginPath(); g.moveTo(l[0], l[1]); g.lineTo(l[2], l[3]); g.stroke(); });
    g.save(); g.translate((opt.pinX || 40) - 40, 0); shadow(14, 10, 0.5, 6); g.fillStyle = RED; g.beginPath(); g.moveTo(40, -40); g.bezierCurveTo(-30, -120, -34, -196, 40, -198); g.bezierCurveTo(114, -196, 110, -120, 40, -40); g.fill(); noShadow(); g.fillStyle = CREAM; g.beginPath(); g.arc(40, -136, 22, 0, 7); g.fill(); g.restore();
  }
  // number strip
  g.fillStyle = INK; g.fillRect(-350, 42, 700, 108);
  phoneIcon(-300, 66, 2.6, CREAM); text(number, 34, 118, 62, 'Special Elite', CREAM);
  g.restore();
  // handwritten label
  text(title, 0, 232, 58, 'Special Elite', INK);
  text('example business', 0, 282, 30, 'Special Elite', '#6d6353');
  if (opt.circle) {
    g.strokeStyle = RED; g.lineWidth = 11; g.lineCap = 'round'; g.beginPath();
    g.ellipse(10, 96, 378, 84, -0.03, 0.25, 0.25 + 6.3 * Math.min(1, +opt.circle)); g.stroke();
  }
  if (opt.check) {
    g.save(); g.translate(292, -222); g.rotate(-0.12); const k = Math.min(1, +opt.check), pop = 1 + 0.7 * (1 - k) * (1 - k); g.scale(pop, pop); shadow(12, 8, 0.4); g.fillStyle = RED; g.beginPath(); g.arc(0, 0, 64, 0, 7); g.fill(); noShadow(); g.strokeStyle = CREAM; g.lineWidth = 18; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(-30, 2); g.lineTo(-8, 26); g.lineTo(32, -22); g.stroke(); g.restore();
  }
  g.restore();
}
function rotaryPhone(x, y, s, offHook) {
  g.save(); g.translate(x, y); g.scale(s, s);
  const body = lin(0, -140, 0, 160, [[0, '#4a443d'], [0.35, '#1b1815'], [1, '#050403']]);
  g.fillStyle = 'rgba(0,0,0,0.55)'; g.filter = 'blur(18px)'; g.beginPath(); g.ellipse(10, 160, 290, 38, 0, 0, 7); g.fill(); g.filter = 'none';
  g.fillStyle = body; g.beginPath(); g.moveTo(-260, 156); g.bezierCurveTo(-250, 30, -170, -60, -120, -84); g.lineTo(120, -84); g.bezierCurveTo(170, -60, 250, 30, 260, 156); g.quadraticCurveTo(0, 184, -260, 156); g.fill();
  g.strokeStyle = 'rgba(255,224,170,0.55)'; g.lineWidth = 5; g.beginPath(); g.moveTo(-250, 100); g.bezierCurveTo(-225, 10, -165, -55, -120, -80); g.lineTo(60, -80); g.stroke();
  // cradle
  g.fillStyle = '#14110f'; [-150, 150].forEach(cx => { rr(cx - 26, -150, 52, 80, 12); g.fill(); });
  // dial
  g.fillStyle = '#cfc6b2'; g.beginPath(); g.arc(0, 40, 96, 0, 7); g.fill(); g.fillStyle = '#24201c'; g.beginPath(); g.arc(0, 40, 88, 0, 7); g.fill();
  for (let i = 0; i < 10; i++) { const a = -0.25 + i * 0.56, px = Math.cos(a) * 62, py = 40 + Math.sin(a) * 62; g.fillStyle = '#d9d0bc'; g.beginPath(); g.arc(px, py, 15, 0, 7); g.fill(); g.fillStyle = '#4a443d'; g.beginPath(); g.arc(px, py, 8, 0, 7); g.fill(); }
  g.fillStyle = '#cfc6b2'; g.beginPath(); g.arc(0, 40, 30, 0, 7); g.fill();
  // handset
  const hand = () => {
    g.fillStyle = lin(0, -60, 0, 60, [[0, '#575048'], [0.45, '#1d1a17'], [1, '#080706']]);
    g.beginPath(); g.moveTo(-250, 20); g.bezierCurveTo(-260, -80, -150, -52, -110, -40); g.quadraticCurveTo(0, -74, 110, -40); g.bezierCurveTo(150, -52, 260, -80, 250, 20); g.quadraticCurveTo(190, 52, 135, 20); g.quadraticCurveTo(120, -2, 96, -6); g.quadraticCurveTo(0, -26, -96, -6); g.quadraticCurveTo(-120, -2, -135, 20); g.quadraticCurveTo(-190, 52, -250, 20); g.fill();
    g.strokeStyle = 'rgba(255,224,170,0.6)'; g.lineWidth = 5; g.beginPath(); g.moveTo(-243, -22); g.bezierCurveTo(-225, -62, -160, -50, -110, -38); g.quadraticCurveTo(0, -70, 100, -40); g.stroke();
  };
  const coil = (x0, y0, x1, y1, sag) => {
    g.strokeStyle = '#0b0908'; g.lineWidth = 8; g.beginPath(); const n = 260;
    for (let i = 0; i <= n; i++) { const u = i / n, px = x0 + (x1 - x0) * u + Math.cos(u * 150) * 15, py = y0 + (y1 - y0) * u + Math.sin(Math.PI * u) * sag + Math.sin(u * 150) * 15; i ? g.lineTo(px, py) : g.moveTo(px, py); }
    g.stroke(); g.strokeStyle = 'rgba(255,224,170,0.25)'; g.lineWidth = 2; g.stroke();
  };
  if (offHook) { const k = +offHook, m = (a, b) => a + (b - a) * k; coil(m(-238, -230), m(0, 120), m(-230, -330), m(130, 205), 60 * k); g.save(); g.translate(m(0, -150), m(-138, 232) - Math.sin(Math.PI * Math.min(1, k)) * 90); g.rotate(0.16 * k + Math.sin(Math.PI * k) * -0.5); g.scale(1 - 0.1 * k, 1 - 0.1 * k); shadow(24, 18); hand(); g.restore(); }
  else { coil(-238, 0, -230, 130, 0); g.save(); g.translate(0, -138); hand(); g.restore(); }
  g.restore();
}
/* original trench-coat detective silhouette, facing right */
function detective(x, y, s, flip = 1) {
  g.save(); g.translate(x, y); g.scale(s * flip, s);
  const light = (a = 0.75, w = 5) => { g.strokeStyle = `rgba(255,220,160,${a})`; g.lineWidth = w; g.lineCap = 'round'; g.lineJoin = 'round'; };
  // coat: closed across the top so nothing shows through under the chin
  const coat = new Path2D('M-52 -124 C-110 -100 -205 -86 -236 -4 C-266 120 -282 360 -294 620 L302 620 C290 380 272 130 242 -2 C214 -82 128 -98 62 -122 C30 -108 -18 -108 -52 -124 Z');
  g.fillStyle = lin(-280, 0, 300, 0, [[0, '#060504'], [0.65, '#120f0c'], [1, '#2c251e']]); g.fill(coat);
  // neck and head as one shape
  const head = new Path2D('M-58 -96 C-52 -128 -50 -150 -62 -176 C-86 -206 -94 -250 -82 -286 C-66 -332 30 -344 66 -300 C76 -286 78 -272 76 -258 C75 -250 84 -238 100 -218 C103 -212 97 -208 82 -207 C80 -200 80 -196 84 -190 C82 -186 76 -184 74 -182 C78 -176 78 -172 73 -168 C76 -156 72 -144 56 -141 C42 -139 36 -138 34 -132 C32 -122 36 -108 46 -92 Z');
  g.fillStyle = '#100c0a'; g.fill(head);
  light(0.75, 4.5); g.beginPath(); g.moveTo(76, -262); g.bezierCurveTo(75, -250, 84, -238, 100, -218); g.bezierCurveTo(103, -212, 97, -208, 82, -207); g.bezierCurveTo(80, -200, 80, -196, 84, -190); g.bezierCurveTo(82, -186, 76, -184, 74, -182); g.bezierCurveTo(78, -176, 78, -172, 73, -168); g.bezierCurveTo(76, -156, 72, -144, 56, -141); g.bezierCurveTo(42, -139, 36, -138, 34, -132); g.stroke();
  // fedora, sized to the head
  g.fillStyle = '#080605'; g.beginPath(); g.moveTo(-88, -282); g.bezierCurveTo(-90, -330, -76, -376, -44, -382); g.quadraticCurveTo(-4, -356, 32, -380); g.bezierCurveTo(70, -372, 82, -330, 84, -286); g.closePath(); g.fill();
  g.beginPath(); g.moveTo(-142, -266); g.bezierCurveTo(-104, -292, -40, -300, 10, -298); g.bezierCurveTo(70, -298, 120, -288, 146, -270); g.bezierCurveTo(110, -262, 60, -270, 0, -270); g.bezierCurveTo(-60, -268, -100, -250, -142, -266); g.fill();
  g.fillStyle = '#4c1118'; g.beginPath(); g.moveTo(-88, -308); g.quadraticCurveTo(-2, -322, 83, -310); g.lineTo(84, -290); g.quadraticCurveTo(-2, -302, -89, -288); g.closePath(); g.fill();
  light(0.75, 4.5); g.beginPath(); g.moveTo(32, -380); g.bezierCurveTo(70, -372, 82, -330, 84, -292); g.stroke();
  g.beginPath(); g.moveTo(86, -290); g.quadraticCurveTo(124, -284, 146, -270); g.stroke();
  // raised collar, overlapping the neck
  const flap = (pts, c) => { g.fillStyle = c; g.beginPath(); g.moveTo(...pts[0]); pts.slice(1).forEach(q => g.lineTo(...q)); g.closePath(); g.fill(); };
  flap([[-62, -158], [-134, -88], [-92, -74], [-112, -44], [2, 40], [-6, -80]], '#1b1612');
  flap([[22, -122], [38, -138], [128, -82], [90, -66], [112, -40], [2, 40], [14, -82]], '#241e18');
  flap([[-6, -84], [14, -84], [2, 40]], '#080605');
  light(0.4, 4); g.beginPath(); g.moveTo(-62, -158); g.lineTo(-134, -88); g.lineTo(-92, -74); g.lineTo(-112, -44); g.lineTo(2, 40); g.stroke();
  light(0.75, 4.5); g.beginPath(); g.moveTo(38, -138); g.lineTo(128, -82); g.lineTo(90, -66); g.lineTo(112, -40); g.lineTo(2, 40); g.stroke();
  // shoulder rim light and buttons
  light(0.75, 5); g.beginPath(); g.moveTo(122, -90); g.bezierCurveTo(190, -72, 226, -48, 242, -2); g.bezierCurveTo(270, 110, 284, 280, 294, 460); g.stroke();
  light(0.18, 4); g.beginPath(); g.moveTo(4, 44); g.lineTo(14, 620); g.stroke();
  [110, 220, 340].forEach(by => { g.fillStyle = '#2c251d'; g.beginPath(); g.arc(-40, by, 12, 0, 7); g.arc(62, by, 12, 0, 7); g.fill(); });
  g.restore();
}
function stamp(str, x, y, size, rot, solid) {
  const s = document.createElement('canvas'); s.width = 1000; s.height = 340; const c = s.getContext('2d');
  c.translate(500, 170); c.strokeStyle = RED; c.fillStyle = RED; c.font = `${size}px Bebas Neue`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.letterSpacing = '8px';
  const w = c.measureText(str).width + 80; if (solid) { c.fillStyle = CREAM; c.fillRect(-w / 2, -size * 0.62, w, size * 1.2); c.fillStyle = RED; } c.lineWidth = solid ? 9 : 14; c.strokeRect(-w / 2, -size * 0.62, w, size * 1.2); c.lineWidth = 5; c.strokeRect(-w / 2 + 20, -size * 0.62 + 20, w - 40, size * 1.2 - 40); c.fillText(str, 4, 6);
  c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'destination-out'; const r = rnd(77);
  for (let i = 0; i < (solid ? 500 : 2600); i++) { c.globalAlpha = r() * (solid ? 0.5 : 0.8); c.beginPath(); c.arc(r() * 1000, r() * 340, r() * 3.2, 0, 7); c.fill(); }
  g.save(); g.translate(x, y); g.rotate(rot); shadow(18, 10, 0.5); g.drawImage(s, -500, -170); g.restore();
}
/* typewriter caption strip; words wrapped in *stars* are red */
function caption(lines, y = 1384) {
  const size = 55; g.font = `${size}px Special Elite`;
  const plain = l => l.replace(/\*/g, ''); const wmax = Math.max(...lines.map(l => g.measureText(plain(l)).width));
  const bw = wmax + 90, bh = lines.length * 78 + 52, x0 = 540 - bw / 2, y0 = y - bh / 2;
  g.save(); g.translate(540, y); g.rotate(-0.008); g.translate(-540, -y); shadow(34, 20, 0.75);
  g.fillStyle = CREAM; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x0 + bw, y0 + 3);
  const r = rnd(lines.join('').length + 5);
  for (let yy = y0 + 3; yy < y0 + bh; yy += 14) g.lineTo(x0 + bw + r() * 9 - 3, yy);
  g.lineTo(x0 + bw, y0 + bh); g.lineTo(x0, y0 + bh - 2); for (let yy = y0 + bh; yy > y0; yy -= 14) g.lineTo(x0 + r() * 9 - 5, yy);
  g.closePath(); g.fill(); noShadow(); g.restore();
  lines.forEach((l, i) => {
    g.font = `${size}px Special Elite`; g.textAlign = 'left'; let x = 540 - g.measureText(plain(l)).width / 2, red = false;
    const by = y0 + 80 + i * 78;
    l.split('*').forEach(part => { g.fillStyle = red ? RED : INK; g.fillText(part, x, by); if (red) g.fillText(part, x + 1.2, by); x += g.measureText(part).width; red = !red; });
  });
}
function header(label) {
  g.save(); g.fillStyle = 'rgba(8,6,5,0.82)'; rr(300, 232, 480, 72, 6); g.fill(); g.strokeStyle = 'rgba(239,230,210,0.7)'; g.lineWidth = 3; rr(308, 240, 464, 56, 3); g.stroke();
  text(label, 540, 280, 34, 'Oswald', CREAM, 'center', 8); g.restore();
}

/* ---------- scenes ---------- */
function rainWindow(t) {
  g.fillStyle = lin(0, 0, 0, 1300, [[0, '#2c2a2a'], [0.6, '#6e6a62'], [1, '#3a352e']]); g.fillRect(0, 0, W, H);
  const r = rnd(12);
  // skyline
  for (let i = 0; i < 13; i++) { const w = 70 + r() * 110, x = i * 92 - 40, h = 220 + r() * 420; g.fillStyle = i % 2 ? '#1b1917' : '#25221f'; g.fillRect(x, 1190 - h, w, h + 200); for (let k = 0; k < 14; k++) if (r() < 0.45) { g.fillStyle = `rgba(255,214,140,${0.25 + r() * 0.5})`; g.fillRect(x + 12 + (k % 3) * 28, 1190 - h + 24 + Math.floor(k / 3) * 46, 13, 20); } }
  g.strokeStyle = 'rgba(235,235,235,0.30)'; g.lineWidth = 2.5;
  for (let i = 0; i < 340; i++) { const x = r() * 1300 - 100, y = (r() * 1500 + t * 1400) % 1500, l = 30 + r() * 80; g.beginPath(); g.moveTo(x, y); g.lineTo(x - l * 0.22, y + l); g.stroke(); }
}
const S = {
  1(t) {
    rainWindow(t);
    // blinds slats
    for (let y = 180; y < 1180; y += 92) { g.fillStyle = lin(0, y, 0, y + 30, [[0, '#0a0807'], [0.75, '#171310'], [1, '#6b5f4c']]); g.fillRect(0, y, W, 28); }
    g.fillStyle = '#0a0807'; g.fillRect(0, 0, W, 190); g.fillRect(0, 0, 54, 1220); g.fillRect(1026, 0, 54, 1220); g.fillRect(250, 0, 10, 1220);
    detective(285, 1115, 0.96);
    // desk
    g.fillStyle = lin(0, 1185, 0, 1920, [[0, '#4a3d2e'], [0.04, '#241d16'], [1, '#070504']]); g.fillRect(0, 1185, W, 735);
    lampCone(850, 760, 330, 520, 0.42);
    // banker lamp
    g.fillStyle = '#16120e'; g.fillRect(862, 780, 14, 390); g.beginPath(); g.ellipse(869, 1190, 92, 22, 0, 0, 7); g.fill();
    g.fillStyle = lin(0, 700, 0, 780, [[0, '#2f2a23'], [1, '#0c0a08']]); g.beginPath(); g.moveTo(760, 778); g.bezierCurveTo(770, 690, 960, 690, 976, 778); g.closePath(); g.fill();
    g.fillStyle = AMBER; g.shadowColor = AMBER; g.shadowBlur = 44; g.fillRect(772, 776, 192, 8); noShadow();
    rotaryPhone(760, 1070, 0.7, false);
    // ring marks
    g.strokeStyle = RED; g.lineWidth = 9; g.lineCap = 'round';
    [[560, 960, 2.7, 3.7], [535, 960, 2.75, 3.65], [962, 960, -0.55, 0.45], [987, 960, -0.5, 0.4]].forEach((a, i) => { g.beginPath(); g.arc(a[0] + (i < 2 ? 40 : -40), a[1], 52 + (i % 2) * 22, a[2], a[3]); g.stroke(); });
    blinds(0.10, -0.28, 160, 1900, 420); vignette(0.75);
    // title
    g.save(); shadow(26, 12, 0.9);
    text('THE CASE OF THE', 540, 400, 84, 'Oswald', CREAM, 'center', 12);
    text('COLD CALL', 540, 622, 250, 'Bebas Neue', CREAM, 'center', 6);
    g.restore();
    g.fillStyle = RED; g.fillRect(250, 656, 580, 12);
    header('CASE FILE No. 1');
    caption(['Case file: a *customer*', 'tried to call you.', 'The trail went *cold*.'], 1420);
  },
  2(t) {
    wood(); lampCone(540, -100, 640, 1500, 0.36);
    // manila folder
    g.save(); g.translate(540, 810); g.rotate(-0.04); shadow(40, 30);
    g.fillStyle = '#b89c6b'; rr(-470, -420, 330, 90, 18); g.fill(); rr(-470, -370, 940, 780, 18); g.fill(); noShadow();
    g.fillStyle = lin(-470, -370, 470, 410, [[0, 'rgba(255,240,205,0.18)'], [1, 'rgba(0,0,0,0.28)']]); rr(-470, -370, 940, 780, 18); g.fill();
    text('CASE: COLD CALL', -440, -382, 32, 'Special Elite', INK, 'left'); g.restore();
    card('web', '(352) 555-0142', 540, 820, 1.04, 0.025, { circle: true });
    tape(540, 492, 220, -0.03);
    tag('A', 900, 470, 0.15);
    blinds(0.075); vignette(0.72);
    header('EXAMPLE BUSINESS');
    caption(['Exhibit A: your *website*.', 'One phone number.']);
  },
  3(t) {
    cork();
    card('web', '(352) 555-0142', 260, 470, 0.48, -0.1);
    card('social', '(352) 555-0178', 555, 930, 0.99, 0.03, { circle: true });
    string([[260, 336], [560, 636]]); pin(260, 336); pin(560, 636);
    tag('B', 860, 520, 0.13);
    lampCone(600, -100, 620, 1500, 0.28); blinds(0.07, 0.3); vignette(0.76);
    header('EXAMPLE BUSINESS');
    caption(['Exhibit B: your', '*Facebook page*.', 'A *different* one.'], 1400);
  },
  4(t) {
    cork(23);
    card('web', '(352) 555-0142', 240, 455, 0.43, -0.11); card('social', '(352) 555-0178', 845, 470, 0.43, 0.1);
    card('map', '(352) 555-0119', 540, 925, 0.99, -0.025, { circle: true, pinX: -255 });
    string([[240, 336], [845, 350], [540, 628]]); pin(240, 336); pin(845, 350); pin(540, 628);
    tag('C', 130, 722, -0.18);
    stamp('DROPPED LAST YEAR', 672, 800, 70, -0.11, true);
    lampCone(540, -100, 620, 1500, 0.26); blinds(0.065); vignette(0.76);
    header('EXAMPLE BUSINESS');
    caption(['Exhibit C: your *map listing*.', 'A number you *dropped*', 'last year.'], 1400);
  },
  5(t) {
    g.fillStyle = '#0b0908'; g.fillRect(0, 0, W, H);
    // hanging interrogation lamp
    g.strokeStyle = '#2b251f'; g.lineWidth = 8; g.beginPath(); g.moveTo(540, 0); g.lineTo(540, 330); g.stroke();
    lampCone(540, 408, 600, 980, 0.62);
    g.fillStyle = rad(540, 1150, 20, 560, [[0, 'rgba(255,214,140,0.32)'], [1, 'rgba(255,214,140,0)']]); g.fillRect(0, 700, W, 900);
    g.fillStyle = lin(380, 0, 700, 0, [[0, '#0d0b09'], [0.5, '#4a4238'], [1, '#15110e']]); g.beginPath(); g.moveTo(405, 410); g.bezierCurveTo(420, 300, 660, 300, 675, 410); g.closePath(); g.fill();
    g.fillStyle = '#fff1cf'; g.shadowColor = AMBER; g.shadowBlur = 60; g.beginPath(); g.ellipse(540, 412, 92, 16, 0, 0, 7); g.fill(); noShadow();
    card('web', '(352) 555-0142', 230, 660, 0.45, -0.16); card('social', '(352) 555-0178', 850, 660, 0.45, 0.15); card('map', '(352) 555-0119', 540, 700, 0.5, -0.01);
    rotaryPhone(580, 1060, 0.78, true);
    g.save(); shadow(20, 10, 0.9); [[165, 1040, 170, -0.25], [925, 1010, 200, 0.2], [950, 490, 100, 0.3], [125, 470, 110, -0.2]].forEach(q => { g.save(); g.translate(q[0], q[1]); g.rotate(q[3]); text('?', 0, 0, q[2], 'Bebas Neue', RED); g.restore(); }); g.restore();
    vignette(0.7);
    header('EXAMPLE BUSINESS');
    caption(['So which one', 'did they *dial*?'], 1390);
  },
  6(t) {
    cork(31);
    string([[290, 328], [790, 343], [540, 838], [290, 328]]);
    card('web', '(352) 555-0142', 290, 490, 0.58, -0.06, { check: true });
    card('social', '(352) 555-0142', 790, 505, 0.58, 0.06, { check: true });
    card('map', '(352) 555-0142', 540, 1010, 0.6, -0.02, { check: true });
    pin(290, 328); pin(790, 343); pin(540, 838);
    lampCone(540, -100, 700, 1600, 0.40); blinds(0.075); vignette(0.64);
    stamp('CASE CLOSED', 540, 778, 138, -0.1);
    header('EXAMPLE BUSINESS');
    caption(['Case closed: pick *one*', 'number and update it', '*everywhere*.']);
  },
  7(t) {
    g.fillStyle = lin(0, 0, 0, H, [[0, '#191512'], [1, '#050403']]); g.fillRect(0, 0, W, H);
    lampCone(540, -200, 620, 1700, 0.34); blinds(0.11, -0.3);
    detective(540, 1500, 1.02);
    g.fillStyle = lin(0, 1440, 0, 1920, [[0, 'rgba(5,4,3,0)'], [0.5, 'rgba(5,4,3,0.95)'], [1, '#050403']]); g.fillRect(0, 1440, W, 480);
    vignette(0.7);
    g.drawImage(window.LOGO, 190, 262, 700, 700 * window.LOGO.height / window.LOGO.width);
    g.save(); shadow(24, 12, 0.9);
    text('GOT A CASE', 540, 660, 150, 'Bebas Neue', CREAM, 'center', 8);
    text('LIKE THIS?', 540, 800, 150, 'Bebas Neue', CREAM, 'center', 8);
    g.restore();
    g.save(); shadow(30, 16, 0.8); g.fillStyle = RED; rr(240, 880, 600, 150, 12); g.fill(); g.restore();
    g.strokeStyle = CREAM; g.lineWidth = 4; rr(256, 896, 568, 118, 6); g.stroke();
    text('SEND ME A DM', 540, 986, 86, 'Bebas Neue', CREAM, 'center', 8);
  },
};
window.draw = (n, t = 0) => { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); g.filter = 'none'; noShadow(); S[n](t); grain(n * 100 + Math.floor(t * 30)); };
