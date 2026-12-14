// 「近くの見どころ」「この辺りの旅先」の画面の確かめ（2026-12-12）
// 使い方: node shots_nearby.mjs <URL の頭> <置き場>
import fs from 'fs';
import { chromium } from '/Users/moririn/MORI-LAB/projects/dokoiko-site/node_modules/playwright/index.mjs';
const [L, OUT] = process.argv.slice(2);
fs.mkdirSync(OUT, { recursive: true });
const UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--host-resolver-rules=MAP *.google-analytics.com 127.0.0.1, MAP analytics.google.com 127.0.0.1, MAP *.googletagmanager.com 127.0.0.1, MAP *.doubleclick.net 127.0.0.1'] });
const CASES = [['iya', '祖谷（地域・近くの見どころ）'], ['tsurugi-san', '剣山（スポット・この辺りの旅先）'], ['ibaraki-mito', '水戸（地域・5件）'], ['gyoda', '行田（どちらも無い）']];
const VIEWS = [['sp390', { viewport: { width: 390, height: 844 }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }], ['sp320', { viewport: { width: 320, height: 640 }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }], ['pc', { viewport: { width: 1280, height: 900 } }]];
let ng = 0;
for (const [v, o] of VIEWS) {
  const ctx = await b.newContext(o);
  for (const [id, lab] of CASES) {
    const pg = await ctx.newPage(); const errs = []; pg.on('pageerror', (e) => errs.push(String(e)));
    await pg.goto(`${L}/destinations/${id}/`, { waitUntil: 'networkidle' });
    const r = await pg.evaluate(() => ({ lines: [...document.querySelectorAll('.unit-links p')].map((p) => p.textContent), hrefs: [...document.querySelectorAll('.unit-links a')].map((a) => a.getAttribute('href')), over: document.documentElement.scrollWidth }));
    let linkOk = true;
    for (const h of r.hrefs) { const res = await pg.request.get(L + h); if (res.status() !== 200) linkOk = false; }
    const good = r.over <= o.viewport.width && !errs.length && linkOk && (id === 'gyoda' ? r.lines.length === 0 : r.lines.length > 0);
    if (!good) ng++;
    console.log(`${good ? 'OK' : 'NG'}  ${v} ${lab}: ${JSON.stringify(r.lines)}・リンク先 200 ${linkOk}・横幅 ${r.over}・JS エラー ${errs.length}`);
    const box = pg.locator('.unit-links');
    if (await box.count()) { await box.scrollIntoViewIfNeeded(); await pg.screenshot({ path: `${OUT}/${v}_${id}.png` }); }
    await pg.close();
  }
  await ctx.close();
}
await b.close();
console.log('NG', ng);
process.exit(ng ? 1 : 0);
