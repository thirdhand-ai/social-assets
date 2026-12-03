// "Forecast: Radio Silence" - TV weather broadcast, 1080x1920
const W = 1080, H = 1920;
const g = document.getElementById('c').getContext('2d');
const K = { sky: '#1b57b8', skyD: '#0a2a67', navy: '#0b1f4d', navyL: '#17316f', red: '#e5322d', yel: '#ffd23f', white: '#fff', ice: '#cfe3ff', grey: '#8ea4c9', green: '#31c26b', cloud: '#e8eef8', cloudD: '#a9b8d4' };
function rnd(s) { let a = s >>> 0 || 1; return () => { a ^= a << 13; a >>>= 0; a ^= a >> 17; a ^= a << 5; a >>>= 0; return a / 4294967296; }; }
function rr(x, y, w, h, r, fill, stroke, lw = 0) { g.beginPath(); g.roundRect(x, y, w, h, r); if (fill) { g.fillStyle = fill; g.fill(); } if (stroke) { g.strokeStyle = stroke; g.lineWidth = lw; g.stroke(); } }
function circ(x, y, r, fill) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = fill; g.fill(); }
function sh(b, dy, a = 0.35) { g.shadowColor = `rgba(0,10,40,${a})`; g.shadowBlur = b; g.shadowOffsetY = dy; }
function nsh() { g.shadowColor = 'transparent'; g.shadowBlur = 0; g.shadowOffsetY = 0; }
function text(s, x, y, size, o = {}) { const { font = 'Barlow Condensed', w = 800, color = K.white, align = 'center', sp = 0 } = o; g.save(); g.font = `${w} ${size}px "${font}"`; g.textAlign = align; g.letterSpacing = sp + 'px'; g.fillStyle = color; g.fillText(s, x, y); g.restore(); }
function bg() {
  const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, '#2a6fd6'); gr.addColorStop(0.55, K.sky); gr.addColorStop(1, K.skyD); g.fillStyle = gr; g.fillRect(0, 0, W, H);
  const R = rnd(11); g.fillStyle = 'rgba(255,255,255,0.05)'; for (let i = 0; i < 9; i++) { g.beginPath(); const cx = R() * W, cy = 200 + R() * 1500, rx = 120 + R() * 260, ry = 80 + R() * 160; g.ellipse(cx, cy, rx, ry, R() * 3, 0, 7); g.fill(); }
  g.strokeStyle = 'rgba(255,255,255,0.09)'; g.lineWidth = 2; for (let x = -100; x < W + 200; x += 120) { g.beginPath(); g.moveTo(x, 0); g.bezierCurveTo(x + 40, 600, x - 40, 1300, x + 20, H); g.stroke(); } for (let y = 100; y < H; y += 150) { g.beginPath(); g.moveTo(0, y); g.bezierCurveTo(360, y + 36, 720, y - 36, W, y + 10); g.stroke(); }
}
function topBar(sub) {
  sh(20, 8); rr(40, 50, 1000, 120, 26, K.navy); nsh(); rr(40, 50, 260, 120, 26, K.red); rr(250, 50, 50, 120, 0, K.red);
  circ(90, 110, 14, '#fff'); text('LIVE', 125, 128, 52, { align: 'left', sp: 3 });
  text('THIRD HAND WEATHER', 328, 126, 54, { align: 'left', sp: 2 }); 
}
function lower(lines, top = 1350) {
  const size = 80, lh = 92; g.save(); g.font = `800 ${size}px "Barlow Condensed"`; g.letterSpacing = '1px';
  const ws = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.min(1000, Math.max(...ws) + 150), bh = lines.length * lh + 60, x0 = 540 - bw / 2;
  sh(26, 12, 0.45); rr(x0, top, bw, bh, 22, K.navy); nsh(); rr(x0, top, 34, bh, 0, K.red); g.beginPath(); g.roundRect(x0, top, 34, bh, [22, 0, 0, 22]); g.fillStyle = K.red; g.fill();
  g.strokeStyle = 'rgba(255,255,255,0.16)'; g.lineWidth = 3; g.beginPath(); g.roundRect(x0 + 34, top + 10, bw - 44, bh - 20, 14); g.stroke();
  g.textAlign = 'left'; let on = false; const cx = x0 + 34 + (bw - 34) / 2;
  lines.forEach((l, i) => { let x = cx - ws[i] / 2; const by = top + 82 + i * lh; l.split('*').forEach((p, k) => { if (k > 0) on = !on; g.fillStyle = on ? K.yel : '#fff'; g.fillText(p, x, by); x += g.measureText(p).width; }); });
  g.restore();
}
function panel(x, y, w, h, title) { sh(30, 14, 0.4); rr(x, y, w, h, 34, 'rgba(8,28,76,0.88)'); nsh(); g.strokeStyle = 'rgba(255,255,255,0.2)'; g.lineWidth = 3; g.beginPath(); g.roundRect(x, y, w, h, 34); g.stroke(); if (title) { rr(x, y, w, 104, 0, null); g.beginPath(); g.roundRect(x, y, w, 104, [34, 34, 0, 0]); g.fillStyle = K.navyL; g.fill(); text(title, x + w / 2, y + 74, 60, { sp: 3 }); } }
/* icons centred at x,y */
function sun(x, y, r = 40) { g.save(); g.translate(x, y); g.strokeStyle = K.yel; g.lineWidth = r * 0.16; g.lineCap = 'round'; for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; g.beginPath(); g.moveTo(Math.cos(a) * r * 1.35, Math.sin(a) * r * 1.35); g.lineTo(Math.cos(a) * r * 1.8, Math.sin(a) * r * 1.8); g.stroke(); } circ(0, 0, r, '#ffc41a'); circ(-r * 0.2, -r * 0.2, r * 0.7, K.yel); g.restore(); }
function cloudPath(s) { g.beginPath(); g.moveTo(-60 * s, 22 * s); g.arc(-38 * s, 4 * s, 26 * s, Math.PI * 0.55, Math.PI * 1.35); g.arc(-4 * s, -18 * s, 34 * s, Math.PI * 1.05, Math.PI * 1.95); g.arc(34 * s, -2 * s, 28 * s, Math.PI * 1.5, Math.PI * 0.45); g.lineTo(-38 * s, 30 * s); g.closePath(); }
function cloud(x, y, s = 1, c = K.cloud, d = K.cloudD) { g.save(); g.translate(x, y); cloudPath(s); g.fillStyle = d; g.fill(); g.translate(0, -3 * s); cloudPath(s); g.fillStyle = c; g.fill(); g.restore(); }
function fog(x, y, s = 1) { cloud(x, y - 10 * s, s, '#c4cfe4', '#8fa0c0'); g.strokeStyle = '#d8e2f5'; g.lineWidth = 7 * s; g.lineCap = 'round'; [30, 48].forEach((dy, i) => { g.beginPath(); g.moveTo(x - 52 * s + i * 14 * s, y + dy * s); g.lineTo(x + 52 * s - i * 8 * s, y + dy * s); g.stroke(); }); }
function bolt(x, y, s) { g.save(); g.translate(x, y); g.scale(s, s); g.beginPath(); g.moveTo(8, -24); g.lineTo(-20, 12); g.lineTo(-2, 12); g.lineTo(-10, 40); g.lineTo(22, -8); g.lineTo(2, -8); g.closePath(); g.fillStyle = K.yel; g.fill(); g.restore(); }
function msgIcon(x, y, s = 1, fill = K.yel) { g.save(); g.translate(x, y); g.scale(s, s); rr(-34, -26, 68, 48, 14, fill); g.beginPath(); g.moveTo(-14, 20); g.lineTo(-22, 38); g.lineTo(4, 20); g.closePath(); g.fillStyle = fill; g.fill(); g.fillStyle = K.navy; [-16, 0, 16].forEach(dx => { g.beginPath(); g.arc(dx, -2, 4.5, 0, 7); g.fill(); }); g.restore(); }
function phone(x, y, w, h, body) { sh(34, 16, 0.5); rr(x - w / 2, y - h / 2, w, h, 60, '#10131c'); nsh(); g.save(); g.beginPath(); g.roundRect(x - w / 2 + 16, y - h / 2 + 16, w - 32, h - 32, 46); g.clip(); g.fillStyle = '#eef2f8'; g.fillRect(x - w / 2, y - h / 2, w, h); body(x - w / 2 + 16, y - h / 2 + 16, w - 32, h - 32); g.restore(); rr(x - 52, y - h / 2 + 28, 104, 28, 14, '#10131c'); }
function chat(x, y, w, h) {
  g.fillStyle = K.navyL; g.fillRect(x, y, w, 110); text('Quote follow-up', x + w / 2, y + 74, 50, { w: 700 });
  rr(x + 24, y + 150, w - 60, 238, 34, '#d9e0ec'); ['Hi! Just checking in on the', 'quote I sent. Any questions?'].forEach((l, i) => text(l, x + 56, y + 224 + i * 54, 38, { font: 'Barlow', w: 600, color: '#1c2540', align: 'left' }));
  text('sent automatically', x + 60, y + 356, 30, { font: 'Barlow', w: 600, color: '#6b7794', align: 'left' });
}

const S = {
  1() {
    bg(); topBar('Mon · 2:00 PM'); panel(70, 230, 940, 1030, '7-DAY FORECAST');
    const days = [['MON', 'sun', 'Quote sent', ''], ['TUE', 'cloud', 'Silence', '0 replies'], ['WED', 'fog', 'Silence', '0 replies'], ['THU', 'cloud', 'Still quiet', '0 replies'], ['FRI', 'fog', 'Silence', '0 replies'], ['SAT', 'cloud', 'Silence', '0 replies'], ['SUN', 'fog', 'Still quiet', '0 replies']];
    days.forEach(([d, ic, c, v], i) => { const y = 366 + i * 124; if (i) { g.strokeStyle = 'rgba(255,255,255,0.14)'; g.lineWidth = 2; g.beginPath(); g.moveTo(110, y - 12); g.lineTo(970, y - 12); g.stroke(); }
      text(d, 120, y + 66, 56, { align: 'left', sp: 2 }); const ix = 330, iy = y + 46; if (ic === 'sun') sun(ix, iy, 30); else if (ic === 'cloud') cloud(ix, iy + 6, 0.95); else fog(ix, iy, 0.9);
      text(c, 440, y + 66, 54, { align: 'left', w: 700, color: i ? K.ice : K.yel }); if (v) text(v, 960, y + 66, 54, { align: 'right', color: i ? K.white : K.yel }); else { circ(930, y + 46, 30, K.green); g.strokeStyle = '#fff'; g.lineWidth = 8; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(916, y + 46); g.lineTo(926, y + 57); g.lineTo(946, y + 34); g.stroke(); } });
    lower(['You sent the quote.', 'Then... *silence*.']);
  },
  2() {
    bg(); topBar('Local radar'); panel(70, 230, 940, 1030, '');
    g.save(); g.beginPath(); g.roundRect(70, 230, 940, 1030, 34); g.clip(); g.fillStyle = '#0d3b4a'; g.fillRect(70, 230, 940, 1030);
    g.strokeStyle = 'rgba(180,240,255,0.16)'; g.lineWidth = 2; for (let x = 70; x < 1010; x += 94) { g.beginPath(); g.moveTo(x, 230); g.lineTo(x, 1260); g.stroke(); } for (let y = 230; y < 1260; y += 94) { g.beginPath(); g.moveTo(70, y); g.lineTo(1010, y); g.stroke(); }
    [[430, 740, 330], [430, 740, 230], [430, 740, 130]].forEach(([cx, cy, r]) => { g.strokeStyle = 'rgba(180,240,255,0.2)'; g.lineWidth = 3; g.beginPath(); g.arc(cx, cy, r, 0, 7); g.stroke(); });
    // storm blob
    const blob = (rx, ry, c, rot = 0.3) => { g.beginPath(); g.ellipse(440, 760, rx, ry, rot, 0, 7); g.fillStyle = c; g.fill(); };
    blob(290, 220, 'rgba(60,200,90,0.8)'); blob(220, 160, 'rgba(255,214,60,0.9)', 0.1); blob(130, 100, 'rgba(240,60,50,0.95)', 0.4);
    g.restore();
    rr(70, 230, 940, 96, 0, K.red); g.beginPath(); g.roundRect(70, 230, 940, 96, [34, 34, 0, 0]); g.fillStyle = K.red; g.fill(); text('ALERT: WALLS TO PAINT', 540, 298, 62, { sp: 3 });
    rr(300, 725, 280, 80, 40, K.white); text('Paint job', 440, 785, 58, { color: K.navy });
    // faraway little cloud
    g.save(); g.globalAlpha = 0.9; cloud(800, 500, 1.2, '#cfe3ff', '#7e93b8'); g.restore(); g.strokeStyle = K.yel; g.lineWidth = 5; g.setLineDash([14, 12]); g.beginPath(); g.arc(800, 494, 86, 0, 7); g.stroke(); g.setLineDash([]);
    rr(690, 590, 220, 70, 35, K.yel); text('Follow-up?', 800, 641, 46, { color: K.navy });
    lower(['You meant to follow up.', 'Then you had *walls to paint*.']);
  },
  3() {
    bg(); topBar('Forecast');
    sh(18, 8); rr(70, 235, 940, 120, 30, K.navyL); nsh(); sun(150, 295, 32); text('CLEARING UP', 580, 318, 68, { sp: 3 });
    phone(540, 795, 600, 800, (x, y, w, h) => { chat(x, y, w, h); });
    lower(['An *automatic follow-up*', 'can check in for you.']);
  },
  4() {
    bg(); topBar('Forecast');
    sh(18, 8); rr(70, 235, 940, 120, 30, K.green); nsh(); text('YOU TAKE OVER', 540, 318, 68, { sp: 3, color: K.navy });
    phone(540, 795, 600, 800, (x, y, w, h) => {
      chat(x, y, w, h);
      rr(x + w - 24 - 330, y + 420, 330, 100, 34, '#2f7bf0'); text('Sounds good!', x + w - 24 - 165, y + 487, 46, { font: 'Barlow', w: 700 });
      rr(x + 40, y + 580, w - 80, 120, 28, '#fff'); g.strokeStyle = '#cbd3e3'; g.lineWidth = 3; g.beginPath(); g.roundRect(x + 40, y + 580, w - 80, 120, 28); g.stroke();
      rr(x + 66, y + 614, 18, 52, 5, K.red); rr(x + 98, y + 614, 18, 52, 5, K.red); text('Auto follow-ups', x + 140, y + 650, 40, { font: 'Barlow', w: 700, color: '#1c2540', align: 'left' }); text('stopped', x + 140, y + 686, 34, { font: 'Barlow', w: 600, color: '#6b7794', align: 'left' });
    });
    lower(['When they reply, it *stops*,', 'and *you* take over.']);
  },
  5() {
    bg(); topBar('Your schedule'); panel(70, 230, 940, 930, 'FOLLOW-UP SCHEDULE');
    const on = { 2: 'Day 2', 5: 'Day 5' };
    for (let i = 1; i <= 7; i++) { const x = 118 + (i - 1) * 124, y = 400, hot = on[i]; rr(x, y, 110, 150, 22, hot ? K.yel : 'rgba(255,255,255,0.1)'); text(String(i), x + 55, y + 62, 60, { color: hot ? K.navy : K.grey }); if (hot) msgIcon(x + 55, y + 108, 0.62, K.navy); else { g.fillStyle = 'rgba(255,255,255,0.2)'; g.beginPath(); g.arc(x + 55, y + 108, 7, 0, 7); g.fill(); } }
    text('DAY', 118, 380, 36, { align: 'left', color: K.ice, sp: 4 });
    [[2, 600], [5, 880]].forEach(([d, y]) => { rr(110, y, 860, 220, 30, '#eef2f8'); rr(110, y, 18, 220, 0, K.yel); g.beginPath(); g.roundRect(110, y, 18, 220, [30, 0, 0, 30]); g.fillStyle = K.yel; g.fill();
      text('DAY ' + d, 170, y + 62, 46, { align: 'left', color: '#c27a00', sp: 3 }); text('Hi! Just checking in on the quote.', 170, y + 128, 48, { align: 'left', font: 'Barlow', w: 700, color: '#1c2540' }); text('Happy to answer any questions.', 170, y + 184, 44, { align: 'left', font: 'Barlow', w: 600, color: '#46526f' }); });
    lower(['Same friendly words, on', 'the *schedule* you choose.']);
  },
  6() {
    bg(); topBar('Tonight');
    sh(34, 16, 0.4); rr(110, 300, 860, 800, 40, '#fff'); nsh();
    g.drawImage(window.LOGO, 230, 380, 620, 620 * window.LOGO.height / window.LOGO.width);
    text('WANT YOUR QUOTES', 540, 740, 84, { color: K.navy, sp: 1 }); text('FOLLOWED UP?', 540, 826, 84, { color: K.red, sp: 1 });
    sh(18, 10, 0.35); rr(230, 905, 620, 130, 65, K.sky); nsh(); text('Send me a DM', 540, 990, 72, { color: '#fff' });
    sun(300, 1330, 50); cloud(540, 1330, 1.6); sun(780, 1330, 50);
  },
};
window.draw = (n) => { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); nsh(); S[n](); };

window.CAPN = 999; window.CAPCOUNT = 0;
lower = function (lines, top = 1350) {
  const cnt = lines.reduce((a, l) => a + l.split('*').reduce((b, p) => b + p.split(/( )/).filter(t => t !== '' && t !== ' ').length, 0), 0);
  window.CAPCOUNT = cnt;
  if (window.HIDE0 && window.CAPN === 0) return;
  const size = 80, lh = 92; g.save(); g.font = `800 ${size}px "Barlow Condensed"`; g.letterSpacing = '1px';
  const ws = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.min(1000, Math.max(...ws) + 150), bh = lines.length * lh + 60, x0 = 540 - bw / 2;
  sh(26, 12, 0.45); rr(x0, top, bw, bh, 22, K.navy); nsh(); rr(x0, top, 34, bh, 0, K.red); g.beginPath(); g.roundRect(x0, top, 34, bh, [22, 0, 0, 22]); g.fillStyle = K.red; g.fill();
  g.strokeStyle = 'rgba(255,255,255,0.16)'; g.lineWidth = 3; g.beginPath(); g.roundRect(x0 + 34, top + 10, bw - 44, bh - 20, 14); g.stroke();
  g.textAlign = 'left'; let on = false, k = 0; const cx = x0 + 34 + (bw - 34) / 2;
  lines.forEach((l, i) => { let x = cx - ws[i] / 2; const by = top + 82 + i * lh;
    l.split('*').forEach((p, pi) => { if (pi > 0) on = !on;
      p.split(/( )/).forEach(tok => { if (tok !== '' && tok !== ' ') { k++; if (k <= window.CAPN) { g.fillStyle = on ? K.yel : '#fff'; g.fillText(tok, x, by); } } x += g.measureText(tok).width; }); }); });
  g.restore();
};
