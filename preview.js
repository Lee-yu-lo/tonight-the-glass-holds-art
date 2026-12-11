/* 预览：按房间 / 色温档截图，供目检。用法：node preview.js <index.html> <outdir> */
const fs = require('fs'), path = require('path');
const { chromium } = require('/Users/jiangzhuang/.workbuddy/binaries/node/workspace/node_modules/playwright-core');
const file = 'file://' + path.resolve(process.argv[2] || 'index.html'), outDir = process.argv[3] || '/tmp/art-preview';

(async () => {
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true,
    args: ['--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows',
      '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
  const errs = [];
  page.on('pageerror', (e) => errs.push(String(e.message)));
  page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await page.goto(file, { waitUntil: 'load' });
  await page.evaluate(() => { try { localStorage.clear(); } catch (e) {} });
  await page.reload({ waitUntil: 'load' });
  await page.click('#b-enter');
  await page.waitForFunction(() => window.R3 && window.R3.on() && window.R3.ready(), null, { timeout: 60000 });
  await page.waitForTimeout(2000);

  const stepsFor = { K0: 0, K1: 9, K2: 17, K3: 24 };
  const views = [['hall', 'K0'], ['cctv', 'K1'], ['restore', 'K2'], ['office', 'K2'], ['corridor', 'K2'], ['center', 'K3'], ['exit', 'K4'], ['hall', 'OFF']];
  for (const [room, temp] of views) {
    await page.evaluate(([room, temp, steps]) => {
      window.R3.setRoom(room);
      window.S.steps = steps; window.S.cur = '01'; window.S.room = room;
      document.getElementById('stage').classList.remove('blackout');
      document.getElementById('s-end').classList.toggle('on', temp === 'K4');
      document.getElementById('stage').classList.toggle('dark', temp === 'OFF');
      window.pushStage(true);
    }, [room, temp, stepsFor[temp] == null ? 24 : stepsFor[temp]]);
    await page.waitForTimeout(1800);
    await page.screenshot({ path: path.join(outDir, room + '-' + temp + '.png') });
  }
  const state = await page.evaluate(() => ({ tier: window.__FX.tier(), temp: window.__FX.temp(), lights: window.R3.lights(), art: window.R3.art() }));
  console.log(JSON.stringify({ errs: errs.slice(0, 5), state }));
  await browser.close();
})().catch((e) => { console.error('FAIL', String(e).slice(0, 300)); process.exit(1); });
