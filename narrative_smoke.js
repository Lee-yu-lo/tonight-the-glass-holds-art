/* 平面叙事冒烟：减弱动效下走原叙事，点第一个选项，核对节点推进与文本。
 * 用法：node narrative_smoke.js <index.html>   —— 对改写前、改写后各跑一次，结果应一致。 */
const path = require('path');
const { chromium } = require('/Users/jiangzhuang/.workbuddy/binaries/node/workspace/node_modules/playwright-core');
const file = 'file://' + path.resolve(process.argv[2]);
(async () => {
  const browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true,
    args: ['--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-features=CalculateNativeWinOcclusion'] });
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: 'reduce' });
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text().slice(0, 160)); });
  page.on('pageerror', (e) => errors.push('PAGEERROR ' + String(e.message).slice(0, 160)));
  await page.goto(file, { waitUntil: 'load' });
  await page.evaluate(() => { try { localStorage.clear(); } catch (e) {} });
  await page.reload({ waitUntil: 'load' });
  await page.click('#b-enter');
  const clickChoice = async (text) => {
    const btn = page.locator('#acts button', { hasText: text }).first();
    await btn.waitFor({ state: 'visible', timeout: 40000 });
    await btn.click();
    await page.waitForTimeout(2500);
  };
  const out = { errors };
  out.start = await page.evaluate(() => ({ cur: window.S.cur, steps: window.S.steps, txt: document.querySelector('#scene').textContent.slice(0, 40) }));
  await clickChoice('先绕着玻璃走一圈');
  out.after_02 = await page.evaluate(() => ({ cur: window.S.cur, steps: window.S.steps, has: document.querySelector('#scene').textContent.indexOf('内侧指纹') >= 0, temp: (window.__FX && window.__FX.temp) ? window.__FX.temp() : null }));
  await clickChoice('去找伊利亚');
  out.after_03 = await page.evaluate(() => ({ cur: window.S.cur, txt: document.querySelector('#scene').textContent.slice(0, 30) }));
  await clickChoice('熄灯');
  out.after_06 = await page.evaluate(() => ({ cur: window.S.cur, dark: document.getElementById('stage').classList.contains('dark'), temp: (window.__FX && window.__FX.temp) ? window.__FX.temp() : null }));
  /* 玻璃厚度计与 5.4cm 标注仍在 */
  out.gauge = await page.evaluate(() => ({ num: document.getElementById('g-num').textContent, panes: document.getElementById('g-panes').children.length }));
  out.errors = errors;
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error('FAIL', String(e).slice(0, 300)); process.exit(1); });
