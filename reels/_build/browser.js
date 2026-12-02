// Finds Playwright and a Chromium for shot.js / motion.js on any machine.
// Overrides: PLAYWRIGHT_MODULE (path to the playwright package), CHROME_PATH (path to a chrome/chromium/chrome-headless-shell binary).
const fs = require('fs'), path = require('path'), cp = require('child_process');
function loadPlaywright() {
  const tries = [process.env.PLAYWRIGHT_MODULE, 'playwright', 'playwright-core', '/opt/npm-tools/node_modules/playwright'].filter(Boolean);
  try { const g = cp.execSync('npm root -g', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(); tries.push(path.join(g, 'playwright'), path.join(g, 'playwright-core')); } catch (e) {}
  for (const t of tries) { try { return require(t); } catch (e) {} }
  throw new Error('Playwright not found. Run `npm install playwright` in reels/_build, or set PLAYWRIGHT_MODULE to its folder.');
}
function findChrome(pw) {
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH;
  try { const p = pw.chromium.executablePath(); if (p && fs.existsSync(p)) return p; } catch (e) {}
  const roots = [process.env.PLAYWRIGHT_BROWSERS_PATH, '/opt/pw-browsers', path.join(process.env.HOME || '', '.cache/ms-playwright'), path.join(process.env.HOME || '', 'Library/Caches/ms-playwright'), path.join(process.env.LOCALAPPDATA || '', 'ms-playwright')].filter(Boolean);
  const names = ['chrome-headless-shell', 'chrome', 'chromium', 'headless_shell', 'chrome.exe'];
  for (const root of roots) { if (!fs.existsSync(root)) continue; const stack = [[root, 0]]; while (stack.length) { const [d, depth] = stack.pop(); let ents = []; try { ents = fs.readdirSync(d, { withFileTypes: true }); } catch (e) { continue; } for (const e of ents) { const f = path.join(d, e.name); if (e.isFile() && names.includes(e.name)) return f; if (e.isDirectory() && depth < 4) stack.push([f, depth + 1]); } } }
  for (const f of ['/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/google-chrome', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']) if (fs.existsSync(f)) return f;
  return undefined; // let Playwright use its own default browser
}
async function launch(args = ['--allow-file-access-from-files']) {
  const pw = loadPlaywright(), exe = findChrome(pw);
  return pw.chromium.launch({ ...(exe ? { executablePath: exe } : {}), args });
}
module.exports = { launch };
