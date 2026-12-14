// 本番のページを iPhone の UA の 390・320 と PC で開き、JS エラーと横はみ出しを数える（読むだけ・2026-12-14）
// 本物の GA には送らない。使い方: node view_check.mjs <置き場> <パス1> <パス2> ...
import fs from 'fs';
import { chromium } from '/Users/moririn/MORI-LAB/projects/dokoiko-site/node_modules/playwright/index.mjs';
const [OUT, ...PATHS] = process.argv.slice(2);
fs.mkdirSync(OUT, { recursive: true });
const UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--host-resolver-rules=MAP *.google-analytics.com 127.0.0.1, MAP analytics.google.com 127.0.0.1, MAP *.googletagmanager.com 127.0.0.1, MAP *.doubleclick.net 127.0.0.1'] });
const VIEWS = [['sp390', { viewport: { width: 390, height: 844 }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }], ['sp320', { viewport: { width: 320, height: 640 }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }], ['pc', { viewport: { width: 1280, height: 900 } }]];
let ng = 0;
for (const [v, o] of VIEWS) {
  const ctx = await b.newContext(o);
  for (const p of PATHS) {
    const pg = await ctx.newPage(); const errs = []; pg.on('pageerror', (e) => errs.push(String(e)));
    const r = await pg.goto(`https://tabidokoiko.com${p}${p.includes('?') ? '&' : '?'}nc=${Date.now()}`, { waitUntil: 'networkidle' });
    const over = await pg.evaluate(() => document.documentElement.scrollWidth);
    const good = r.status() === 200 && !errs.length && over <= o.viewport.width;
    if (!good) ng++;
    console.log(`${good ? 'OK' : 'NG'}  ${v} ${p}: HTTP ${r.status()}・JS エラー ${errs.length}・横幅 ${over}${errs.length ? ' ' + errs[0].slice(0, 120) : ''}`);
    await pg.screenshot({ path: `${OUT}/${v}_${p.replace(/[^a-zA-Z0-9_-]+/g, '_').slice(0, 60)}.png` });
    await pg.close();
  }
  await ctx.close();
}
await b.close();
console.log('NG', ng);
process.exit(ng ? 1 : 0);
