// "Next Stop: Your New Website" - transit map, 1080x1920
const W = 1080, H = 1920;
const g = document.getElementById('c').getContext('2d');
const K = { bg: '#f5f0e4', ink: '#17202b', line: '#1f6fd1', lineD: '#154d99', sun: '#f4b21b', grey: '#b9b3a4', greyT: '#8a8576', white: '#fff', green: '#2f9e5b', red: '#e0523a' };
function box(x, y, w, h, fill, r = 0) { g.beginPath(); g.roundRect(x, y, w, h, r); g.fillStyle = fill; g.fill(); }
function circ(x, y, r, fill) { g.beginPath(); g.arc(x, y, r, 0, 7); g.fillStyle = fill; g.fill(); }
function sh(b, dy, a = 0.22) { g.shadowColor = `rgba(20,30,50,${a})`; g.shadowBlur = b; g.shadowOffsetY = dy; }
function nsh() { g.shadowColor = 'transparent'; g.shadowBlur = 0; g.shadowOffsetY = 0; }
function text(s, x, y, size, o = {}) { const { w = 800, color = K.ink, align = 'center', sp = 0 } = o; g.save(); g.font = `${w} ${size}px Inter`; g.textAlign = align; g.letterSpacing = sp + 'px'; g.fillStyle = color; g.fillText(s, x, y); g.restore(); }
function bg() {
  g.fillStyle = K.bg; g.fillRect(0, 0, W, H);
  g.strokeStyle = 'rgba(23,32,43,0.05)'; g.lineWidth = 2; for (let x = 0; x <= W; x += 60) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, H); g.stroke(); } for (let y = 0; y <= H; y += 60) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
}
function badge(label, y = 170) {
  g.save(); g.font = '800 44px Inter'; g.letterSpacing = '4px'; const w = g.measureText(label.toUpperCase()).width + 110; g.restore();
  sh(18, 8); box(540 - w / 2, y - 52, w, 104, K.ink, 52); nsh();
  text(label.toUpperCase(), 540, y + 15, 44, { color: '#fff', sp: 4 });
}
function caption(lines, top = 1350) {
  const size = 56, lh = 80; g.save(); g.font = `800 ${size}px Inter`;
  const ws = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.max(...ws) + 110, bh = lines.length * lh + 64; sh(30, 14, 0.3); box(540 - bw / 2, top, bw, bh, K.ink, 30); nsh();
  g.textAlign = 'left'; let on = false;
  lines.forEach((l, i) => { let x = 540 - ws[i] / 2; const by = top + 90 + i * lh; l.split('*').forEach((p, k) => { if (k > 0) on = !on; g.fillStyle = on ? K.sun : '#fff'; g.fillText(p, x, by); x += g.measureText(p).width; }); });
  g.restore();
}
/* icons, drawn in a 160x160 box centred at 0,0 */
const ICON = {
  discovery() { sh(8, 4, 0.2); box(-62, -56, 100, 76, K.sun, 22); g.beginPath(); g.moveTo(-34, 18); g.lineTo(-40, 48); g.lineTo(-6, 20); g.fillStyle = K.sun; g.fill(); nsh(); [-30, -8, 14].forEach(x => circ(x - 12, -18, 7, K.ink));
    g.strokeStyle = K.ink; g.lineWidth = 12; g.lineCap = 'round'; circ(26, 20, 34, 'rgba(255,255,255,0.85)'); g.beginPath(); g.arc(26, 20, 34, 0, 7); g.stroke(); g.beginPath(); g.moveTo(51, 45); g.lineTo(72, 68); g.stroke(); },
  content() { sh(8, 4, 0.2); box(-66, -58, 96, 76, '#fff', 8); box(-30, -30, 96, 76, '#fff', 8); nsh(); box(-58, -50, 80, 60, '#bfe3f5', 4); circ(-38, -32, 9, K.sun); g.beginPath(); g.moveTo(-58, 10); g.lineTo(-38, -14); g.lineTo(-22, 2); g.lineTo(-6, -22); g.lineTo(22, 10); g.closePath(); g.fillStyle = K.green; g.fill();
    box(-22, -22, 80, 60, '#fff', 4); g.strokeStyle = K.greyT; g.lineWidth = 7; g.lineCap = 'round'; [-8, 8, 24].forEach((y, i) => { g.beginPath(); g.moveTo(-10, y); g.lineTo(i === 2 ? 20 : 46, y); g.stroke(); }); },
  design() { sh(8, 4, 0.2); box(-70, -56, 140, 112, '#fff', 14); nsh(); box(-70, -56, 140, 28, K.line, 14); box(-70, -42, 140, 14, K.line); [-54, -40, -26].forEach(x => circ(x, -42, 5, '#fff')); box(-56, -16, 112, 30, K.sun, 6); box(-56, 24, 50, 22, '#dcd6c6', 5); box(0, 24, 56, 22, '#dcd6c6', 5);
    g.save(); g.translate(46, 28); g.rotate(0.7); box(-9, -62, 18, 92, K.red, 4); g.beginPath(); g.moveTo(-9, 30); g.lineTo(0, 54); g.lineTo(9, 30); g.fillStyle = '#f1d3a0'; g.fill(); g.restore(); },
  launch() { sh(8, 4, 0.2); box(-70, -54, 140, 108, '#fff', 14); nsh(); box(-70, -54, 140, 26, K.line, 14); box(-70, -40, 140, 12, K.line); box(-54, -16, 108, 24, '#dcd6c6', 5); box(-54, 20, 60, 20, '#dcd6c6', 5);
    circ(50, 44, 34, K.green); g.strokeStyle = '#fff'; g.lineWidth = 11; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(34, 44); g.lineTo(46, 57); g.lineTo(68, 30); g.stroke(); },
  care() { sh(8, 4, 0.2); g.beginPath(); g.moveTo(0, -66); g.bezierCurveTo(30, -50, 52, -48, 62, -46); g.bezierCurveTo(62, 14, 40, 48, 0, 68); g.bezierCurveTo(-40, 48, -62, 14, -62, -46); g.bezierCurveTo(-52, -48, -30, -50, 0, -66); g.fillStyle = K.line; g.fill(); nsh();
    g.strokeStyle = '#fff'; g.lineWidth = 13; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(-24, 0); g.lineTo(-6, 20); g.lineTo(28, -22); g.stroke(); },
};
const STOPS = [['Discovery', 'I learn what you need', 'discovery'], ['Content', 'Your photos and details', 'content'], ['Design', 'You tell me what to change', 'design'], ['Launch', 'Your site goes live', 'launch'], ['Care', 'Hosting and small updates', 'care']];
/* vertical route. cur = index of current stop (-1 overview) */
function route(cur) {
  const X = 170; const big = cur >= 0; const ys = []; let y = big ? 450 : 540;
  STOPS.forEach((_, i) => { ys.push(y); const gap = big ? 130 : 160; const ex = big ? ((i === cur || i + 1 === cur) ? 100 : 0) : 0; y += gap + ex; });
  const last = ys[4];
  // line: done part solid blue, rest dashed grey
  const upto = cur < 0 ? 0 : ys[cur];
  g.lineCap = 'round'; g.strokeStyle = K.grey; g.lineWidth = 18; g.setLineDash([2, 34]); g.beginPath(); g.moveTo(X, ys[0]); g.lineTo(X, last); g.stroke(); g.setLineDash([]);
  g.strokeStyle = K.line; g.lineWidth = 24; g.beginPath(); g.moveTo(X, ys[0]); g.lineTo(X, Math.max(upto, ys[0] + 0.01)); g.stroke();
  STOPS.forEach((s, i) => {
    const sy = ys[i], done = cur >= 0 && i < cur, now = i === cur;
    if (now) { circ(X, sy, 54, K.sun); circ(X, sy, 40, '#fff'); text(String(i + 1), X, sy + 15, 42, { color: K.ink }); }
    else if (done) { circ(X, sy, 36, K.line); g.strokeStyle = '#fff'; g.lineWidth = 9; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(X - 14, sy + 1); g.lineTo(X - 3, sy + 13); g.lineTo(X + 16, sy - 12); g.stroke(); }
    else { circ(X, sy, 36, '#fff'); g.strokeStyle = cur < 0 ? K.line : K.grey; g.lineWidth = 10; g.beginPath(); g.arc(X, sy, 31, 0, 7); g.stroke(); }
    if (now) {
      sh(30, 14, 0.25); box(260, sy - 130, 760, 260, '#fff', 34); nsh(); g.strokeStyle = K.line; g.lineWidth = 6; g.beginPath(); g.roundRect(260, sy - 130, 760, 260, 34); g.stroke();
      g.save(); g.translate(380, sy); ICON[s[2]](); g.restore();
      text(s[0], 500, sy - 8, 62, { align: 'left' }); text(s[1], 500, sy + 60, 33, { w: 600, align: 'left', color: K.greyT });
    } else if (cur < 0) { circ(X, sy, 0, '#fff'); g.save(); g.translate(310, sy); g.scale(0.62, 0.62); ICON[s[2]](); g.restore(); text(s[0], 390, sy + 20, 58, { align: 'left' }); }
    else text(s[0], 260, sy + 16, 46, { align: 'left', w: 700, color: done ? K.ink : K.greyT });
  });
}
const S = {
  1() { bg(); badge('Next stop'); text('YOUR NEW', 540, 335, 96, { sp: 2 }); text('WEBSITE', 540, 435, 96, { color: K.line, sp: 2 }); route(-1); caption(['So you want a new website?', "Here's *what happens next*."]); },
  2() { bg(); badge('Stop 1 of 5'); route(0); caption(['First, *discovery*. I learn', 'your business and what', 'you actually *need*.']); },
  3() { bg(); badge('Stop 2 of 5'); route(1); caption(['Then we gather your', '*photos*, *services*, and *details*.']); },
  4() { bg(); badge('Stop 3 of 5'); route(2); caption(['I *design* and build it,', 'and you tell me', 'what to *change*.']); },
  5() { bg(); badge('Stop 4 of 5'); route(3); caption(['We *launch*.']); },
  6() { bg(); badge('Stop 5 of 5'); route(4); caption(['Then Third Hand *Care*', 'keeps it looked after.']); },
  7() {
    bg(); badge('All aboard');
    sh(34, 16, 0.25); box(110, 330, 860, 760, '#fff', 40); nsh();
    g.drawImage(window.LOGO, 230, 400, 620, 620 * window.LOGO.height / window.LOGO.width);
    text('READY FOR STOP ONE?', 540, 790, 62);
    sh(18, 10, 0.3); box(240, 870, 600, 130, K.line, 65); nsh(); text('Send me a DM', 540, 953, 58, { color: '#fff' });
    // mini route
    const xs = [200, 365, 530, 695, 860], y = 1330;
    g.lineCap = 'round'; g.strokeStyle = K.grey; g.lineWidth = 18; g.setLineDash([2, 34]); g.beginPath(); g.moveTo(xs[0], y); g.lineTo(xs[4], y); g.stroke(); g.setLineDash([]);
    xs.forEach((x, i) => { if (i === 0) { circ(x, y, 54, K.sun); circ(x, y, 40, '#fff'); text('1', x, y + 15, 42); } else { circ(x, y, 34, '#fff'); g.strokeStyle = K.grey; g.lineWidth = 10; g.beginPath(); g.arc(x, y, 29, 0, 7); g.stroke(); } });
    sh(14, 6, 0.25); box(200 - 130, y + 90, 260, 64, K.ink, 32); nsh(); text('YOU ARE HERE', 200, y + 133, 28, { color: '#fff', sp: 2 });
  },
};
window.draw = (n) => { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); nsh(); S[n](); };

window.CAPN = 999; window.CAPCOUNT = 0;
caption = function (lines, top = 1350) {
  if (window.HIDE0 && window.CAPN === 0) { window.CAPCOUNT = lines.reduce((a, l) => a + l.split('*').reduce((b, p) => b + p.split(/( )/).filter(t => t !== '' && t !== ' ').length, 0), 0); return; }
  const size = 56, lh = 80; g.save(); g.font = `800 ${size}px Inter`;
  const ws = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.max(...ws) + 110, bh = lines.length * lh + 64; sh(30, 14, 0.3); box(540 - bw / 2, top, bw, bh, K.ink, 30); nsh();
  g.textAlign = 'left'; let on = false, k = 0;
  lines.forEach((l, i) => { let x = 540 - ws[i] / 2; const by = top + 90 + i * lh;
    l.split('*').forEach((p, pi) => { if (pi > 0) on = !on;
      p.split(/( )/).forEach(tok => { if (tok !== '' && tok !== ' ') { k++; if (k <= window.CAPN) { g.fillStyle = on ? K.sun : '#fff'; g.fillText(tok, x, by); } } x += g.measureText(tok).width; }); }); });
  window.CAPCOUNT = k; g.restore();
};
