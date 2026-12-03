// "The Price Receipt" - thermal receipt on a dark counter, 1080x1920
const W = 1080, H = 1920;
const g = document.getElementById('c').getContext('2d');
const K = { bg: '#1d2730', paper: '#fbfbf7', ink: '#22262b', grey: '#6d747c', acc: '#ffcf3f', green: '#1f9d55', red: '#d8402f' };
function rr(x, y, w, h, r, fill, stroke, lw = 0) { g.beginPath(); g.roundRect(x, y, w, h, r); if (fill) { g.fillStyle = fill; g.fill(); } if (stroke) { g.strokeStyle = stroke; g.lineWidth = lw; g.stroke(); } }
function sh(b, dy, a = 0.45) { g.shadowColor = `rgba(0,0,0,${a})`; g.shadowBlur = b; g.shadowOffsetY = dy; }
function nsh() { g.shadowColor = 'transparent'; g.shadowBlur = 0; g.shadowOffsetY = 0; }
function text(s, x, y, size, o = {}) { const { w = 700, color = K.ink, align = 'center', sp = 0 } = o; g.save(); g.font = `${w} ${size}px "Courier Prime"`; g.textAlign = align; g.letterSpacing = sp + 'px'; g.fillStyle = color; g.fillText(s, x, y); g.restore(); }
function bg() {
  g.fillStyle = K.bg; g.fillRect(0, 0, W, H);
  g.fillStyle = 'rgba(255,255,255,0.045)'; for (let y = 30; y < H; y += 60) for (let x = (y / 60 % 2) * 30 + 30; x < W; x += 60) { g.beginPath(); g.arc(x, y, 3, 0, 7); g.fill(); }
  const gr = g.createRadialGradient(540, 760, 200, 540, 900, 1300); gr.addColorStop(0, 'rgba(255,255,255,0.05)'); gr.addColorStop(1, 'rgba(0,0,0,0.35)'); g.fillStyle = gr; g.fillRect(0, 0, W, H);
}
const RX = 140, RW = 800, RT = 150, RB = 1300;
function receiptShape() {
  g.beginPath(); g.moveTo(RX, RT); for (let x = RX; x < RX + RW; x += 20) { g.lineTo(x + 10, RT - 16); g.lineTo(x + 20, RT); }
  g.lineTo(RX + RW, RB); for (let x = RX + RW; x > RX; x -= 20) { g.lineTo(x - 10, RB + 16); g.lineTo(x - 20, RB); } g.closePath();
}
function receipt() {
  g.save(); g.translate(540, 725); g.rotate(-0.008); g.translate(-540, -725);
  sh(40, 20, 0.5); receiptShape(); g.fillStyle = K.paper; g.fill(); nsh();
  g.restore();
}
function dashed(y) { g.save(); g.strokeStyle = K.grey; g.lineWidth = 4; g.setLineDash([14, 12]); g.beginPath(); g.moveTo(RX + 50, y); g.lineTo(RX + RW - 50, y); g.stroke(); g.restore(); }
function header(sub) {
  text('THIRD HAND AI', 540, 250, 66, { w: 700, sp: 3 }); text('WEBSITE PRICE LIST', 540, 310, 40, { w: 400, color: K.grey, sp: 3 });
  dashed(350); text('ITEM', RX + 50, 412, 38, { align: 'left', w: 700, sp: 2, color: K.grey }); text('PRICE', RX + RW - 50, 412, 38, { align: 'right', w: 700, sp: 2, color: K.grey });
}
function barcode(y) { g.fillStyle = K.ink; let x = 540 - 252; const seq = [6, 3, 9, 4, 3, 7, 3, 5, 9, 3, 6, 4, 8, 3, 5, 3, 9, 4, 3, 6, 7, 3, 5, 4, 9, 3, 6, 3, 4, 8]; seq.forEach((w, i) => { if (i % 2 === 0) g.fillRect(x, y, w * 3, 90); x += w * 3; }); }
function item(i, name, pages, price, o = {}) {
  const y = 450 + i * 215;
  text(name, RX + 50, y + 56, 56, { align: 'left', w: 700, sp: 2 }); text(price, RX + RW - 50, y + 56, 56, { align: 'right', w: 700, color: o.q ? K.grey : K.ink });
  text(pages, RX + 50, y + 108, 38, { align: 'left', w: 400, color: K.grey });
  if (o.care) { rr(RX + 50, y + 124, 500, 52, 10, '#e3f5ea'); text(o.care, RX + 70, y + 166, 34, { align: 'left', w: 700, color: K.green }); }
  if (i < 2) { g.save(); g.strokeStyle = 'rgba(34,38,43,0.25)'; g.lineWidth = 3; g.setLineDash([3, 9]); g.lineCap = 'round'; g.beginPath(); g.moveTo(RX + 50, y + 198); g.lineTo(RX + RW - 50, y + 198); g.stroke(); g.restore(); }
}
function note(lines, top = 1390) {
  let size = 70; g.save(); g.font = `700 ${size}px "Courier Prime"`;
  while (size > 46 && Math.max(...lines.map(l => g.measureText(l.replace(/\*/g, '')).width)) > 860) { size -= 2; g.font = `700 ${size}px "Courier Prime"`; }
  const lh = size * 1.25, ws = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.min(1000, Math.max(...ws) + 110), bh = lines.length * lh + 56, x0 = 540 - bw / 2;
  sh(24, 12, 0.5); rr(x0, top, bw, bh, 14, '#0e1318'); nsh(); rr(x0 + 10, top + 10, bw - 20, bh - 20, 8, null, 'rgba(255,255,255,0.2)', 3);
  g.textAlign = 'left'; let on = false;
  lines.forEach((l, i) => { let x = 540 - ws[i] / 2; const by = top + 28 + size * 0.88 + i * lh; l.split('*').forEach((p, k) => { if (k > 0) on = !on; g.fillStyle = on ? K.acc : '#fff'; g.fillText(p, x, by); x += g.measureText(p).width; }); });
  g.restore();
}
const P = [['STARTER', 'up to 3 pages', '$500', 'Care: 1 month included'], ['GROWTH', 'up to 6 pages', '$900', 'Care: 3 months included'], ['PREMIUM', 'up to 10 pages', '$1,500', 'Care: 6 months included']];
function items(n, o = {}) { P.forEach(([a, b, c, d], i) => { if (i < n) item(i, a, b, c, { care: o.care ? d : null }); else item(i, '???', 'up to ? pages', '$???', { q: true }); }); }
function footer(l1, l2) { dashed(1118); if (l1) text(l1, 540, 1176, 40, { w: 700, sp: 1 }); if (l2) text(l2, 540, 1226, 34, { w: 400, color: K.grey }); }
const S = {
  1() { bg(); receipt(); header('ITEM                 PRICE'); items(0); footer('STARTING PRICES', 'prices shown are starting prices'); note(['What does a website', '*actually* cost?']); },
  2() { bg(); receipt(); header('ITEM                 PRICE'); items(1); footer('STARTING PRICES', 'prices shown are starting prices'); note(['*Starter* begins at $500', 'for up to three pages.']); },
  3() { bg(); receipt(); header('ITEM                 PRICE'); items(2); footer('STARTING PRICES', 'prices shown are starting prices'); note(['*Growth* begins at $900', 'for up to six pages.']); },
  4() { bg(); receipt(); header('ITEM                 PRICE'); items(3); footer('STARTING PRICES', 'prices shown are starting prices'); note(['*Premium* begins at $1,500', 'for up to ten pages.']); },
  5() { bg(); receipt(); header('ITEM                 PRICE'); items(3, { care: true }); footer('THEN CARE IS $75/MONTH', 'hosting + small updates'); note(['Every package includes', 'some *Third Hand Care*.']); },
  6() {
    bg(); receipt();
    text('THANK YOU!', 540, 290, 84, { w: 700, sp: 4 }); dashed(345);
    g.drawImage(window.LOGO, 220, 420, 640, 640 * window.LOGO.height / window.LOGO.width);
    text('NOT SURE WHICH FITS?', 540, 760, 54, { w: 700, sp: 1 });
    rr(250, 830, 580, 130, 14, K.ink); text('SEND ME A DM', 540, 915, 58, { color: '#fff', w: 700, sp: 2 });
    text('starting prices shown', 540, 1040, 34, { w: 400, color: K.grey });
    dashed(1090); barcode(1140);
    note(['Not sure which fits?', '*Send me a DM.*']);
  },
};
window.draw = (n) => { g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, W, H); nsh(); S[n](); };

window.CAPN = 999; window.CAPCOUNT = 0; window.HIDE0 = false;
note = function (lines, top = 1390) {
  const cnt = lines.reduce((a, l) => a + l.split('*').reduce((b, p) => b + p.split(' ').filter(t => t !== '').length, 0), 0); window.CAPCOUNT = cnt; window.CAPLINES = lines;
  if (window.HIDE0 && window.CAPN === 0) return;
  let size = 70; g.save(); g.font = `700 ${size}px "Courier Prime"`;
  while (size > 46 && Math.max(...lines.map(l => g.measureText(l.replace(/\*/g, '')).width)) > 860) { size -= 2; g.font = `700 ${size}px "Courier Prime"`; }
  const lh = size * 1.25, ws = lines.map(l => g.measureText(l.replace(/\*/g, '')).width), bw = Math.min(1000, Math.max(...ws) + 110), bh = lines.length * lh + 56, x0 = 540 - bw / 2;
  sh(24, 12, 0.5); rr(x0, top, bw, bh, 14, '#0e1318'); nsh(); rr(x0 + 10, top + 10, bw - 20, bh - 20, 8, null, 'rgba(255,255,255,0.2)', 3);
  g.textAlign = 'left'; let on = false, kk = 0;
  lines.forEach((l, i) => { let x = 540 - ws[i] / 2; const by = top + 28 + size * 0.88 + i * lh;
    l.split('*').forEach((p, k) => { if (k > 0) on = !on;
      p.split(/( )/).forEach(tok => { if (tok !== '' && tok !== ' ') { kk++; if (kk <= window.CAPN) { g.fillStyle = on ? K.acc : '#fff'; g.fillText(tok, x, by); } } x += g.measureText(tok).width; }); }); });
  g.restore();
};
