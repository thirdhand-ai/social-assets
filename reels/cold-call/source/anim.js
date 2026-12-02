// animation layer on top of scene.js. window.TM = {cuts, words}; frame(n, t) draws scene n at t seconds.
const cl = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const pr = (t, t0, d) => cl((t - t0) / d);
const eo = p => 1 - Math.pow(1 - p, 3);
const back = p => { const c = 2.2; return 1 + (c + 1) * Math.pow(p - 1, 3) + c * Math.pow(p - 1, 2); };

/* cache the heavy layers */
const CACHE = {};
function layer(key, paint) {
  if (!CACHE[key]) { const c = document.createElement('canvas'); c.width = W; c.height = H; const keep = g; g = c.getContext('2d'); paint(); g = keep; CACHE[key] = c; }
  return CACHE[key];
}
const _wood = wood, _cork = cork, _blinds = blinds, _lamp = lampCone, _stamp = stamp;
wood = (a = '#2a241e', b = '#100d0a', s = 3) => g.drawImage(layer('w' + a + b + s, () => _wood(a, b, s)), 0, 0);
cork = (s = 9) => g.drawImage(layer('c' + s, () => _cork(s)), 0, 0);
let DRIFT = 0;
blinds = (...a) => { const l = layer('b' + a.join(), () => { g.fillStyle = '#000'; g.fillRect(0, 0, W, H); _blinds(...a); }); g.save(); g.globalCompositeOperation = 'screen'; g.drawImage(l, -14, -14 + DRIFT, W + 28, H + 28); g.restore(); };
lampCone = (...a) => { const l = layer('l' + a.join(), () => { g.fillStyle = '#000'; g.fillRect(0, 0, W, H); _lamp(...a); }); g.save(); g.globalCompositeOperation = 'screen'; g.drawImage(l, 0, 0); g.restore(); };

/* things that move */
function drop(t, land, cx, cy, fn) {
  const p = pr(t, land - 0.26, 0.26); if (p <= 0) return; const q = p * p;
  g.save(); g.globalAlpha = cl(p * 2.5); g.translate(cx, cy - 130 * (1 - q)); const s = 1 + 0.22 * (1 - q); g.scale(s, s); g.rotate(-0.07 * (1 - q)); g.translate(-cx, -cy); fn(); g.restore();
}
function slam(t, at, cx, cy, fn, from = 1.9) {
  const p = pr(t, at - 0.03, 0.2); if (p <= 0) return; const s = from + (1 - from) * eo(p);
  g.save(); g.globalAlpha = cl(p * 3); g.translate(cx, cy); g.scale(s, s); g.translate(-cx, -cy); fn(); g.restore();
}
function strDraw(pts, p) {
  if (p <= 0) return; let L = 0; for (let i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]) * 1.03;
  g.save(); if (p < 1) g.setLineDash([L * p, 99999]); string(pts); g.restore();
}
function pinPop(t, at, x, y) { slam(t, at, x, y, () => pin(x, y), 2.4); }
function camera(t, dur, z0, z1, cx, cy, hits, fn) {
  const z = z0 + (z1 - z0) * (t / dur); let dx = 0, dy = 0;
  hits.forEach(([h, a]) => { const d = t - h; if (d >= 0 && d < 0.3) { const k = a * Math.pow(1 - d / 0.3, 2); dx += Math.sin(d * 95) * k * 0.6; dy += Math.cos(d * 80) * k; } });
  g.save(); g.translate(cx + dx, cy + dy); g.scale(z, z); g.translate(-cx, -cy); DRIFT = Math.sin(t * 0.9) * 9; fn(); g.restore();
}
/* typewriter caption synced to the voice */
function typed(lines, y, t, w) {
  const p = pr(t, w[0] - 0.14, 0.16); if (p <= 0) return;
  const size = 55; g.save(); g.font = `${size}px Special Elite`; g.letterSpacing = '0px';
  const parsed = lines.map(l => { let red = false; const ch = []; for (const c of l) { if (c === '*') red = !red; else ch.push([c, red]); } return ch; });
  const wmax = Math.max(...parsed.map(l => g.measureText(l.map(c => c[0]).join('')).width));
  const bw = wmax + 90, bh = lines.length * 78 + 52, x0 = 540 - bw / 2, y0 = y - bh / 2, s = 0.9 + 0.1 * back(p);
  g.globalAlpha = cl(p * 2); g.translate(540, y); g.scale(s, s); g.rotate(-0.008); g.translate(-540, -y);
  shadow(34, 20, 0.75); g.fillStyle = CREAM; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x0 + bw, y0 + 3);
  const r = rnd(lines.join('').length + 5);
  for (let yy = y0 + 3; yy < y0 + bh; yy += 14) g.lineTo(x0 + bw + r() * 9 - 3, yy);
  g.lineTo(x0 + bw, y0 + bh); g.lineTo(x0, y0 + bh - 2); for (let yy = y0 + bh; yy > y0; yy -= 14) g.lineTo(x0 + r() * 9 - 5, yy);
  g.closePath(); g.fill(); noShadow(); g.textAlign = 'left';
  let wi = 0;
  parsed.forEach((l, i) => {
    const full = l.map(c => c[0]).join(''), x = 540 - g.measureText(full).width / 2, by = y0 + 80 + i * 78; let j = 0;
    l.forEach(([c, red], k) => {
      if (c === ' ') { wi++; j = 0; return; }
      if (t >= w[wi] - 0.04 + j * 0.026) { const px = x + g.measureText(full.slice(0, k)).width; g.fillStyle = red ? RED : INK; g.fillText(c, px, by); if (red) g.fillText(c, px + 1.2, by); }
      j++;
    });
    wi++;
  });
  if (wi !== w.length) throw new Error('caption words ' + wi + ' vs ' + w.length + ' ' + lines[0]);
  g.restore();
}
const stampCache = {};
const ringing = (t, bursts) => bursts.find(b => t >= b[0] && t < b[1]);

const A = {
  1(t, w, d) {
    const R = [[0.02, 0.42], [w[4], w[4] + 0.5], [w[6] + 0.1, w[7] + 0.45]], on = ringing(t, R);
    camera(t, d, 1.0, 1.075, 540, 760, [[w[11], 8]], () => {
      g.drawImage(layer('sky', () => rainWindow(0)), 0, 0);
      g.strokeStyle = 'rgba(235,235,235,0.28)'; g.lineWidth = 2.5; const r = rnd(99);
      for (let i = 0; i < 200; i++) { const x = r() * 1300 - 100, sp = 1100 + r() * 700, yy = (r() * 1500 + t * sp) % 1500, l = 30 + r() * 80; g.beginPath(); g.moveTo(x, yy); g.lineTo(x - l * 0.22, yy + l); g.stroke(); }
      for (let y = 180; y < 1180; y += 92) { g.fillStyle = lin(0, y, 0, y + 30, [[0, '#0a0807'], [0.75, '#171310'], [1, '#6b5f4c']]); g.fillRect(0, y, W, 28); }
      g.fillStyle = '#0a0807'; g.fillRect(0, 0, W, 190); g.fillRect(0, 0, 54, 1220); g.fillRect(1026, 0, 54, 1220); g.fillRect(250, 0, 10, 1220);
      detective(285, 1115, 0.96);
      g.fillStyle = lin(0, 1185, 0, 1920, [[0, '#4a3d2e'], [0.04, '#241d16'], [1, '#070504']]); g.fillRect(0, 1185, W, 735);
      lampCone(850, 760, 330, 520, 0.42);
      g.fillStyle = '#16120e'; g.fillRect(862, 780, 14, 390); g.beginPath(); g.ellipse(869, 1190, 92, 22, 0, 0, 7); g.fill();
      g.fillStyle = lin(0, 700, 0, 780, [[0, '#2f2a23'], [1, '#0c0a08']]); g.beginPath(); g.moveTo(760, 778); g.bezierCurveTo(770, 690, 960, 690, 976, 778); g.closePath(); g.fill();
      g.fillStyle = AMBER; g.shadowColor = AMBER; g.shadowBlur = 44; g.fillRect(772, 776, 192, 8); noShadow();
      const jx = on ? Math.sin(t * 105) * 5 : 0, jy = on ? -Math.abs(Math.sin(t * 52)) * 5 : 0;
      rotaryPhone(760 + jx, 1070 + jy, 0.7, false);
      if (on) { g.strokeStyle = RED; g.lineWidth = 9; g.lineCap = 'round'; const k = Math.floor(t * 9) % 2;
        [[560, 960, 2.7, 3.7], [535, 960, 2.75, 3.65], [962, 960, -0.55, 0.45], [987, 960, -0.5, 0.4]].forEach((a, i) => { if (k === 0 && i % 2) return; g.beginPath(); g.arc(a[0] + (i < 2 ? 40 : -40), a[1], 52 + (i % 2) * 22, a[2], a[3]); g.stroke(); }); }
      blinds(0.10, -0.28, 160, 1900, 420); vignette(0.75);
      const f = t - w[11]; if (f >= 0 && f < 0.5) { g.fillStyle = `rgba(205,222,255,${0.2 * Math.exp(-f * 9)})`; g.fillRect(0, 0, W, H); }
    });
    g.save(); shadow(26, 12, 0.9); text('THE CASE OF THE', 540, 400, 84, 'Oswald', CREAM, 'center', 12);
    const p = pr(t, 0, 0.3), s = 1 + 0.12 * (1 - eo(p)); g.translate(540, 540); g.scale(s, s); text('COLD CALL', 0, 82, 250, 'Bebas Neue', CREAM, 'center', 6); g.restore();
    g.fillStyle = RED; const lw = 580 * eo(pr(t, 0.1, 0.45)); g.fillRect(540 - lw / 2, 656, lw, 12);
    header('CASE FILE No. 1');
    typed(['Case file: a *customer*', 'tried to call you.', 'The trail went *cold*.'], 1420, t, w);
  },
  2(t, w, d) {
    camera(t, d, 1.015, 1.085, 540, 800, [[w[2] - 0.12, 12], [w[1] + 0.05, 7]], () => {
      wood(); lampCone(540, -100, 640, 1500, 0.36);
      const f = eo(pr(t, 0.02, 0.4));
      g.save(); g.translate(540, 810 + 700 * (1 - f)); g.rotate(-0.04 - 0.1 * (1 - f)); shadow(40, 30);
      g.fillStyle = '#b89c6b'; rr(-470, -420, 330, 90, 18); g.fill(); rr(-470, -370, 940, 780, 18); g.fill(); noShadow();
      g.fillStyle = lin(-470, -370, 470, 410, [[0, 'rgba(255,240,205,0.18)'], [1, 'rgba(0,0,0,0.28)']]); rr(-470, -370, 940, 780, 18); g.fill();
      text('CASE: COLD CALL', -440, -382, 32, 'Special Elite', INK, 'left'); g.restore();
      drop(t, w[2] - 0.12, 540, 820, () => { card('web', '(352) 555-0142', 540, 820, 1.04, 0.025, { circle: pr(t, w[4], 0.55) || false }); tape(540, 492, 220, -0.03); });
      slam(t, w[1], 900, 470, () => tag('A', 900, 470, 0.15));
      blinds(0.075); vignette(0.72);
    });
    header('EXAMPLE BUSINESS'); typed(['Exhibit A: your *website*.', 'One phone number.'], 1384, t, w);
  },
  3(t, w, d) {
    camera(t, d, 1.01, 1.045, 540, 430, [[w[3], 12], [w[1] + 0.05, 7]], () => {
      cork();
      card('web', '(352) 555-0142', 260, 470, 0.48, -0.1);
      drop(t, w[3], 555, 930, () => card('social', '(352) 555-0178', 555, 930, 0.99, 0.03, { circle: pr(t, w[6], 0.5) || false }));
      pin(260, 336); strDraw([[260, 336], [560, 636]], pr(t, w[3] + 0.18, 0.35)); if (t > w[3] + 0.18) pin(260, 336); pinPop(t, w[3] + 0.18 + 0.35, 560, 636);
      slam(t, w[1], 860, 520, () => tag('B', 860, 520, 0.13));
      lampCone(600, -100, 620, 1500, 0.28); blinds(0.07, 0.3); vignette(0.76);
    });
    header('EXAMPLE BUSINESS'); typed(['Exhibit B: your', '*Facebook page*.', 'A *different* one.'], 1400, t, w);
  },
  4(t, w, d) {
    camera(t, d, 1.01, 1.045, 540, 430, [[w[3], 12], [w[1] + 0.05, 7], [w[8] + 0.1, 20]], () => {
      cork(23);
      card('web', '(352) 555-0142', 240, 455, 0.43, -0.11); card('social', '(352) 555-0178', 845, 470, 0.43, 0.1);
      drop(t, w[3], 540, 925, () => card('map', '(352) 555-0119', 540, 925, 0.99, -0.025, { circle: pr(t, w[6], 0.5) || false, pinX: -255 }));
      strDraw([[240, 336], [845, 350]], 1); strDraw([[845, 350], [540, 628]], pr(t, w[4], 0.35)); pin(240, 336); pin(845, 350); pinPop(t, w[4] + 0.35, 540, 628);
      slam(t, w[1], 130, 722, () => tag('C', 130, 722, -0.18));
      slam(t, w[8], 672, 800, () => stamp('DROPPED LAST YEAR', 672, 800, 70, -0.11, true), 2.4);
      lampCone(540, -100, 620, 1500, 0.26); blinds(0.065); vignette(0.76);
    });
    header('EXAMPLE BUSINESS'); typed(['Exhibit C: your *map listing*.', 'A number you *dropped*', 'last year.'], 1400, t, w);
  },
  5(t, w, d) {
    camera(t, d, 1.015, 1.06, 540, 480, [[0.45, 6]], () => {
      g.fillStyle = '#0b0908'; g.fillRect(0, 0, W, H);
      const sw = Math.sin(t * 3.4) * 0.055;
      g.save(); g.translate(540, 0); g.rotate(sw); g.translate(-540, 0);
      g.strokeStyle = '#2b251f'; g.lineWidth = 8; g.beginPath(); g.moveTo(540, -40); g.lineTo(540, 330); g.stroke();
      lampCone(540, 408, 500, 980, 0.62);
      g.fillStyle = lin(380, 0, 700, 0, [[0, '#0d0b09'], [0.5, '#4a4238'], [1, '#15110e']]); g.beginPath(); g.moveTo(405, 410); g.bezierCurveTo(420, 300, 660, 300, 675, 410); g.closePath(); g.fill();
      g.fillStyle = '#fff1cf'; g.shadowColor = AMBER; g.shadowBlur = 60; g.beginPath(); g.ellipse(540, 412, 92, 16, 0, 0, 7); g.fill(); noShadow(); g.restore();
      g.fillStyle = rad(540 - sw * 1100, 1150, 20, 560, [[0, 'rgba(255,214,140,0.32)'], [1, 'rgba(255,214,140,0)']]); g.fillRect(-60, 550, W + 120, H - 450);
      drop(t, 0.24, 230, 660, () => card('web', '(352) 555-0142', 230, 660, 0.45, -0.16)); drop(t, 0.34, 850, 660, () => card('social', '(352) 555-0178', 850, 660, 0.45, 0.15)); drop(t, 0.44, 540, 700, () => card('map', '(352) 555-0119', 540, 700, 0.5, -0.01));
      const k = pr(t, 0.15, 0.4); rotaryPhone(580, 1025, 0.76, k > 0 ? eo(k) : false);
      g.save(); shadow(20, 10, 0.9);
      [[165, 1040, 170, -0.25, w[1]], [925, 1010, 200, 0.2, w[2]], [950, 490, 100, 0.3, w[3]], [125, 470, 110, -0.2, w[5]]].forEach(q => slam(t, q[4], q[0], q[1] - q[2] * 0.35, () => { g.save(); g.translate(q[0], q[1]); g.rotate(q[3] + Math.sin(t * 4 + q[0]) * 0.07); text('?', 0, 0, q[2], 'Bebas Neue', RED); g.restore(); }, 2.2));
      g.restore(); vignette(0.7);
    });
    header('EXAMPLE BUSINESS'); typed(['So which one', 'did they *dial*?'], 1390, t, w);
  },
  6(t, w, d) {
    const digits = (old, at) => { if (t < at) return old; if (t > at + 0.22) return '(352) 555-0142'; const k = Math.floor(t * 30); return '(352) 555-0' + (111 + (k * 37) % 880); };
    camera(t, d, 1.01, 1.04, 540, 430, [[w[1] + 0.12, 24], [w[3], 5], [w[6] + 0.25, 6], [w[8] + 0.25, 6]], () => {
      cork(31);
      strDraw([[290, 328], [790, 343], [540, 838], [290, 328]], pr(t, 0.15, 0.8));
      const ck = (at) => { const p = pr(t, at, 0.18); return p > 0 ? p : false; };
      card('web', '(352) 555-0142', 290, 490, 0.58, -0.06, { check: ck(w[3]) });
      card('social', digits('(352) 555-0178', w[6]), 790, 505, 0.58, 0.06, { check: ck(w[6] + 0.25) });
      card('map', digits('(352) 555-0119', w[8]), 540, 1010, 0.6, -0.02, { check: ck(w[8] + 0.25) });
      pin(290, 328); pin(790, 343); pin(540, 838);
      lampCone(540, -100, 700, 1600, 0.40); blinds(0.075); vignette(0.64);
      slam(t, w[1], 540, 778, () => stamp('CASE CLOSED', 540, 778, 138, -0.1), 2.6);
    });
    header('EXAMPLE BUSINESS'); typed(['Case closed: pick *one*', 'number and update it', '*everywhere*.'], 1384, t, w);
  },
  7(t, w, d) {
    camera(t, d, 1.0, 1.05, 540, 960, [[w[5] + 0.08, 10]], () => {
      g.fillStyle = lin(0, 0, 0, H, [[0, '#191512'], [1, '#050403']]); g.fillRect(0, 0, W, H);
      lampCone(540, -200, 620, 1700, 0.34); blinds(0.11, -0.3);
      detective(540, 1500 + 70 * (1 - eo(pr(t, 0, 0.8))), 1.02);
      g.fillStyle = lin(0, 1440, 0, 1920, [[0, 'rgba(5,4,3,0)'], [0.5, 'rgba(5,4,3,0.95)'], [1, '#050403']]); g.fillRect(0, 1440, W, 480);
      vignette(0.7);
    });
    g.save(); g.globalAlpha = pr(t, 0.05, 0.4); g.drawImage(window.LOGO, 190, 262, 700, 700 * window.LOGO.height / window.LOGO.width); g.restore();
    g.save(); shadow(24, 12, 0.9);
    slam(t, w[0], 540, 610, () => text('GOT A CASE', 540, 660, 150, 'Bebas Neue', CREAM, 'center', 8), 1.5);
    slam(t, w[3], 540, 750, () => text('LIKE THIS?', 540, 800, 150, 'Bebas Neue', CREAM, 'center', 8), 1.5);
    g.restore();
    const beat = t > w[8] + 0.5 ? 1 + 0.025 * Math.max(0, Math.sin((t - w[8] - 0.5) * 6.5)) : 1;
    slam(t, w[5], 540, 955, () => { g.save(); g.translate(540, 955); g.scale(beat, beat); g.translate(-540, -955);
      shadow(30, 16, 0.8); g.fillStyle = RED; rr(240, 880, 600, 150, 12); g.fill(); noShadow();
      g.strokeStyle = CREAM; g.lineWidth = 4; rr(256, 896, 568, 118, 6); g.stroke(); text('SEND ME A DM', 540, 986, 86, 'Bebas Neue', CREAM, 'center', 8); g.restore(); }, 1.6);
  },
};
window.frame = (n, t) => {
  const w = window.TM.words[n - 1].map(x => x[1]), d = window.TM.cuts[n] - window.TM.cuts[n - 1];
  g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); g.filter = 'none'; g.globalAlpha = 1; noShadow();
  A[n](t, w, d);
  // venetian blind wipe between scenes
  const cover = Math.max(n > 1 ? 1 - t / 0.2 : 0, n < 7 ? (t - (d - 0.17)) / 0.15 : 0);
  if (cover > 0) { g.fillStyle = '#060504'; for (let y = 0; y < H; y += 160) g.fillRect(0, y, W, 161 * cl(cover)); }
  g.save(); g.globalCompositeOperation = 'overlay'; g.globalAlpha = 1;
  if (!CACHE.noise) { const c = document.createElement('canvas'); c.width = 540; c.height = 960; const x = c.getContext('2d'), im = x.createImageData(540, 960), r = rnd(11); for (let i = 0; i < im.data.length; i += 4) { im.data[i] = im.data[i + 1] = im.data[i + 2] = r() * 255 | 0; im.data[i + 3] = 11; } x.putImageData(im, 0, 0); CACHE.noise = c; }
  g.drawImage(CACHE.noise, 0, 0, W, H); g.restore();
};
