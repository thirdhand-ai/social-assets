// node motion.js : checks the area below the captions keeps changing, inside scenes and between neighbouring scenes
const { chromium } = require('/opt/npm-tools/node_modules/playwright');
(async () => {
  const b = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell', args: ['--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  const rows = [];
  for (let n = 4; n <= 31; n++) {
    await p.goto(`file://${__dirname}/lib/_r${n}.html`);
    await p.evaluate(async () => { await Promise.all([600, 700, 800].map(w => document.fonts.load(`${w} 40px Montserrat`))); });
    const tl = await p.evaluate(() => timeline().map(o => ({ start: o.start, dur: o.dur })));
    const shot = async T => { await p.evaluate(async T => { seek(T); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }, T); return (await p.screenshot({ type: 'png', clip: { x: 0, y: 1180, width: 1080, height: 740 } })).toString('base64'); };
    const diff = (a, c) => p.evaluate(async ([a, c]) => { const load = async s => { const im = new Image(); im.src = 'data:image/png;base64,' + s; await im.decode(); const cv = new OffscreenCanvas(270, 185), g = cv.getContext('2d'); g.drawImage(im, 0, 0, 270, 185); return g.getImageData(0, 0, 270, 185).data; }; const x = await load(a), y = await load(c); let k = 0; for (let i = 0; i < x.length; i += 4) if (Math.abs(x[i] - y[i]) + Math.abs(x[i + 1] - y[i + 1]) + Math.abs(x[i + 2] - y[i + 2]) > 45) k++; return 100 * k / (270 * 185); }, [a, c]);
    let worst = 99, worstAt = '', ends = [], between = 99;
    for (let i = 0; i < tl.length; i++) {
      const s = tl[i];
      // every half second window inside the scene
      for (let t = .1; t + .5 < s.dur; t += .5) { const d = await diff(await shot(s.start + t), await shot(s.start + t + .5)); if (d < worst) { worst = d; worstAt = `scene ${i + 1} @${t.toFixed(1)}s`; } }
      ends.push(await shot(s.start + s.dur * .75));
      if (i) between = Math.min(between, await diff(ends[i - 1], ends[i]));
    }
    rows.push(`r${n}\tslowest 0.5s change ${worst.toFixed(2)}% (${worstAt})\tleast scene-to-scene change ${between.toFixed(2)}%`);
    console.log(rows[rows.length - 1]);
  }
  if (errs.length) console.log(errs.slice(0, 5).join('\n'));
  await b.close();
})();
