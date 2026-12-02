// node shot.js <slug>            -> key frames + out/<slug>/lines.json
// node shot.js <slug> --video    -> silent mp4 (uses src/<slug>.timing.json if present)
const { chromium } = require('/opt/npm-tools/node_modules/playwright');
const fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const root = __dirname, slug = process.argv[2], video = process.argv.includes('--video');
(async () => {
  const font = [600, 700, 800].map(w => `@font-face{font-family:Montserrat;font-weight:${w};src:url(../node_modules/@fontsource/montserrat/files/montserrat-latin-${w}-normal.woff2)}`).join('');
  const tf = `${root}/src/${slug}.timing.json`;
  const timing = fs.existsSync(tf) ? `<script>window.TIMING=${fs.readFileSync(tf)}</script>` : '';
  fs.writeFileSync(`${root}/lib/_${slug}.html`, `<!doctype html><meta charset="utf-8"><style>${font}body{margin:0}</style><body><svg id="stage" width="1080" height="1920" viewBox="0 0 1080 1920" xmlns="http://www.w3.org/2000/svg"></svg>${timing}<script src="engine.js"></script><script src="life.js"></script><script src="../src/${slug}.js"></script>`);
  const b = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell', args: ['--allow-file-access-from-files'] });
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.goto(`file://${root}/lib/_${slug}.html`);
  await p.evaluate(async () => { await Promise.all([600, 700, 800].map(w => document.fonts.load(`${w} 40px Montserrat`))); });
  const dir = `${root}/out/${slug}`; fs.mkdirSync(dir, { recursive: true });
  if (errs.length) throw new Error(errs.join('\n'));
  const tl = await p.evaluate(() => timeline().map(o => ({ start: o.start, dur: o.dur, say: o.sc.say, note: o.sc.note || '' })));
  const meta = await p.evaluate(() => ({ n: REEL.n, title: REEL.title, service: REEL.service, caption: REEL.caption }));
  fs.writeFileSync(`${dir}/lines.json`, JSON.stringify({ ...meta, scenes: tl }, null, 1));
  const frame = async (T) => { await p.evaluate(async T => { seek(T); await Promise.all([...document.querySelectorAll('image')].map(i => i.decode ? i.decode().catch(() => {}) : 0)); await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))); }, T); return p.screenshot(process.env.PNG ? { type: 'png' } : { type: 'jpeg', quality: 92 }); };
  if (!video) {
    await p.evaluate(() => { window.SHOWALL = true; });
    for (let i = 0; i < tl.length; i++) fs.writeFileSync(`${dir}/${process.env.PNG ? 'frame-' : 'f'}${i + 1}.${process.env.PNG ? 'png' : 'jpg'}`, await frame(tl[i].start + Math.max(tl[i].dur * .72, Math.min(tl[i].dur - .05, 2.5))));
    // mid-motion smoke test so animation code is exercised across every scene
    for (const s of tl) for (const k of [0, .25, .6]) await p.evaluate(T => seek(T), s.start + s.dur * k);
  } else {
    const total = tl.reduce((a, s) => a + s.dur, 0), N = Math.round(total * 30);
    const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', '30', '-i', '-', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', `${dir}/silent.part.mp4`], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let f = 0; f < N; f++) { const j = await frame(f / 30); if (!ff.stdin.write(j)) await new Promise(r => ff.stdin.once('drain', r)); }
    ff.stdin.end(); await new Promise((res, rej) => ff.on('close', c => c ? rej(c) : res()));
    fs.renameSync(`${dir}/silent.part.mp4`, `${dir}/silent.mp4`);
  }
  if (errs.length) throw new Error(errs.join('\n'));
  await b.close(); console.log('ok', slug, tl.length, 'scenes', tl.reduce((a, s) => a + s.dur, 0).toFixed(1) + 's');
})().catch(e => { console.error(e.message || e); process.exit(1); });
