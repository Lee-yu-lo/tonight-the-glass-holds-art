/* ART-PASS 验收：四项必过 + 色温阶梯 + 禁改项。
 * 用法：node verify.js <index.html 路径> <截图输出目录>
 * 必过四项：① 1280 / 390 两端无横向溢出 ② 控制台 0 报错 ③ 0 外部请求 ④ 六级降级与「减弱动效」仍工作 */
const fs = require('fs');
const path = require('path');
const { chromium } = require('/Users/jiangzhuang/.workbuddy/binaries/node/workspace/node_modules/playwright-core');

const file = 'file://' + path.resolve(process.argv[2] || 'index.html');
const outDir = process.argv[3] || '/tmp/art-verify';
const FLAGS = ['--disable-background-timer-throttling', '--disable-backgrounding-occluded-windows', '--disable-renderer-backgrounding',
  '--disable-features=CalculateNativeWinOcclusion', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

function watch(page, bag) {
  page.on('console', (m) => { if (m.type() === 'error') bag.errors.push(m.text().slice(0, 200)); });
  page.on('pageerror', (e) => bag.errors.push('PAGEERROR ' + String(e.message).slice(0, 200)));
  page.on('requestfailed', (r) => bag.failed.push(r.url().slice(0, 120)));
  page.on('request', (r) => { const u = r.url(); if (!/^(file|data|blob|about):/.test(u)) bag.external.push(u.slice(0, 120)); });
}

(async () => {
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true, args: FLAGS });
  const report = {};

  for (const [name, vp] of [['desktop_1280', { width: 1280, height: 900 }], ['mobile_390', { width: 390, height: 844 }]]) {
    const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1, reducedMotion: 'no-preference' });
    const page = await ctx.newPage();
    const bag = { errors: [], failed: [], external: [] }; watch(page, bag);
    await page.goto(file, { waitUntil: 'load' });
    await page.evaluate(() => { try { localStorage.clear(); } catch (e) {} });
    await page.reload({ waitUntil: 'load' });
    await wait(600);
    const r = {};
    r.ver = await page.evaluate(() => document.querySelector('.ver').textContent + ' / ' + document.querySelector('.tt-ver').textContent);
    r.overflow_title = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    r.layers = await page.evaluate(() => ['#st-lift', '#st-key', '#st-rim'].map((s) => { const e = document.querySelector(s); if (!e) return s + ':missing'; const c = getComputedStyle(e); return s + ':' + c.opacity + '/' + c.mixBlendMode; }));
    r.tokens = await page.evaluate(() => { const c = getComputedStyle(document.documentElement); return ['--c-night', '--c-gold', '--c-gold-d', '--c-warm', '--c-cold', '--c-glass', '--c-silent', '--c-crack', '--c-uv', '--c-wall'].map((k) => k + '=' + c.getPropertyValue(k).trim()).join(' '); });
    r.title_font = await page.evaluate(() => getComputedStyle(document.querySelector('.tt-main')).fontFamily.split(',')[0] + ' ' + getComputedStyle(document.querySelector('.tt-main')).backgroundImage.slice(0, 120));
    await page.screenshot({ path: path.join(outDir, name + '-1-title.png') });

    /* 推门 → 三维展厅 */
    await page.click('#b-enter');
    await page.waitForFunction(() => window.R3 && window.R3.on() && window.R3.ready(), null, { timeout: 60000 }).catch(() => {});
    await wait(2500);
    r.mode3d = await page.evaluate(() => ({ on: !!(window.R3 && window.R3.on()), dbg: window.R3 ? window.R3.debugInfo() : null, art: window.R3 ? window.R3.art() : null,
      stats: window.R3 ? window.R3.stats() : null, fx: window.__FX.tier() + ' ' + window.__FX.label(), temp: window.__FX.temp(), kelvin: window.__FX.kelvin().name,
      lights: window.R3 ? window.R3.lights() : null }));
    r.vars0 = await page.evaluate(() => { const c = getComputedStyle(document.documentElement); return ['--st-warm', '--st-cold', '--st-lift', '--st-grain-px', '--stage-dust', '--stage-grain'].map((k) => k + '=' + c.getPropertyValue(k).trim()).join(' '); });
    await page.screenshot({ path: path.join(outDir, name + '-2-hall-3d.png') });
    r.overflow_play = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);

    /* 色温阶梯：驱动阶段状态机走完六档，核对五项同时变化 */
    r.ladder = await page.evaluate(async () => {
      const out = [], read = () => { const c = getComputedStyle(document.documentElement); return { temp: window.__FX.temp(), name: window.__FX.kelvin().name,
        warm: c.getPropertyValue('--st-warm').trim(), cold: c.getPropertyValue('--st-cold').trim(), lift: c.getPropertyValue('--st-lift').trim(), grain: c.getPropertyValue('--stage-grain').trim(),
        gpx: c.getPropertyValue('--st-grain-px').trim(), dust: c.getPropertyValue('--stage-dust').trim(), attr: document.documentElement.getAttribute('data-temp') }; };
      const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
      try {
        out.push(read());
        window.S.steps = 9; window.pushStage(true); await sleep(120); out.push(read());                 /* → 3400K */
        window.S.steps = 17; window.pushStage(true); await sleep(120); out.push(read());                /* → 4300K */
        window.S.cur = '26'; window.S.room = 'center'; window.pushStage(true); await sleep(120); out.push(read());   /* 对质 → 5000K */
        window.S.cur = '01'; window.S.room = 'hall';
        document.getElementById('stage').classList.add('blackout'); window.pushStage(true); await sleep(120); out.push(read());   /* 熄灯 */
        document.getElementById('stage').classList.remove('blackout');
        const se = document.getElementById('s-end'); se.classList.add('on'); window.pushStage(true); await sleep(120); out.push(read());  /* 落笔 → 5600K */
        se.classList.remove('on'); window.S.steps = 0; window.pushStage(true); await sleep(120); out.push(read());
      } catch (e) { out.push({ err: String(e) }); }
      return out;
    });
    /* 熄灯档不残留暖光：三维主光归零 */
    r.blackout_lights = await page.evaluate(async () => {
      document.getElementById('stage').classList.add('blackout'); window.pushStage(true);
      await new Promise((r) => setTimeout(r, 900));
      const L = window.R3.lights(), o = { temp: window.__FX.temp(), hall: L.hall, cctv: L.cctv, rim: L.rim, amb: L.amb, warmVar: getComputedStyle(document.documentElement).getPropertyValue('--st-warm').trim(), keyOpacity: getComputedStyle(document.getElementById('st-key')).opacity };
      document.getElementById('stage').classList.remove('blackout'); window.pushStage(true); return o;
    });

    /* 六级降级：逐档核对 DOM 类名与实际生效的样式 */
    r.tiers = await page.evaluate(async () => {
      const out = [], sleep = (ms) => new Promise((r) => setTimeout(r, ms));
      for (let n = 0; n <= 5; n++) {
        window.__FX.set(n); await sleep(260);
        const h = document.documentElement.classList, cs = (s, p) => { const e = document.querySelector(s); return e ? getComputedStyle(e)[p] : 'missing'; };
        const after = getComputedStyle(document.querySelector('#st-fx'), '::after');
        out.push({ n, label: window.__FX.label(), dust: cs('#st-dust', 'display'), grain: after.display, lowfx: h.contains('lowfx'), lowfx2: h.contains('lowfx2'), fx_l5: h.contains('fx-l5'),
          depthTransform: cs('#depth', 'transform'), depthTransition: cs('#depth', 'transitionDuration'), keyBlend: cs('#st-key', 'mixBlendMode'),
          paneOpacity: cs('#pane', 'opacity'), tier3d: window.R3.allowed() });
      }
      window.__FX.set(0); await sleep(200);
      return out;
    });

    /* 玻璃母题：站到画前，调查者的影子应落在玻璃上 */
    r.glass = await page.evaluate(async () => {
      const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
      window.R3.setRoom('hall'); await sleep(300);
      const a = window.R3.art();
      return Object.assign({}, a, { pos: window.R3.pos(), room: window.R3.room() });
    });
    await page.screenshot({ path: path.join(outDir, name + '-3-hall-front.png') });
    r.overflow_end = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    r.errors = bag.errors; r.failed = bag.failed; r.external = bag.external;
    report[name] = r;
    await ctx.close();
  }

  /* 减弱动效：系统开 → L5 锁定、三维入口禁用、推门走原平面叙事、点选项剧情照常推进 */
  {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, reducedMotion: 'reduce' });
    const page = await ctx.newPage();
    const bag = { errors: [], failed: [], external: [] }; watch(page, bag);
    await page.goto(file, { waitUntil: 'load' });
    await page.evaluate(() => { try { localStorage.clear(); } catch (e) {} });
    await page.reload({ waitUntil: 'load' }); await wait(600);
    const r = {};
    r.reduced = await page.evaluate(() => ({ reduced: window.__FX.reduced(), tier: window.__FX.tier(), label: window.__FX.label(), allowed3d: window.R3.allowed() }));
    await page.click('#b-enter'); await wait(1500);
    r.flat = await page.evaluate(() => ({ on3d: window.R3.on(), playOn: document.getElementById('s-play').classList.contains('on'), temp: window.__FX.temp(),
      btn: document.getElementById('b-r3').textContent, depthTransform: getComputedStyle(document.getElementById('depth')).transform,
      firstLine: (document.querySelector('#scene .blk') || {}).textContent || '' }));
    await page.screenshot({ path: path.join(outDir, 'reduced-1-flat.png') });
    const before = await page.evaluate(() => document.querySelector('#scene').textContent.length);
    await page.evaluate(() => { const b = document.querySelector('#scene button, #choices button, .choice'); if (b) b.click(); });
    await wait(1800);
    r.step = await page.evaluate((b) => ({ changed: document.querySelector('#scene').textContent.length !== b, cur: window.S ? window.S.cur : null, steps: window.S ? window.S.steps : null,
      temp: window.__FX.temp(), stillL5: window.__FX.tier() === 5 }), before);
    /* 视差不复活：注入输入后画面变量必须保持 0 */
    r.parallaxLocked = await page.evaluate(async () => { window.parallaxSet(10, 10); await new Promise((r) => setTimeout(r, 400)); const c = getComputedStyle(document.documentElement); return { px: c.getPropertyValue('--px').trim(), ry: c.getPropertyValue('--ry').trim() }; });
    r.overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    r.errors = bag.errors; r.failed = bag.failed; r.external = bag.external;
    report['reduced_motion_390'] = r;
    await ctx.close();
  }
  await browser.close();
  console.log(JSON.stringify(report, null, 1));
})().catch((e) => { console.error('FAIL', e); process.exit(1); });
