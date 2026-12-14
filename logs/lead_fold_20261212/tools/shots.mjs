// リードと説明文をまとめた折りたたみの画面の確かめ（2026-12-12）
// 使い方: node shots.mjs <URL の頭> <置き場> <id,...>
import fs from 'fs';
import { chromium } from '/Users/moririn/MORI-LAB/projects/dokoiko-site/node_modules/playwright/index.mjs';
const [L, OUT, IDS] = process.argv.slice(2);
fs.mkdirSync(OUT, { recursive: true });
const UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--host-resolver-rules=MAP *.google-analytics.com 127.0.0.1, MAP analytics.google.com 127.0.0.1, MAP *.googletagmanager.com 127.0.0.1, MAP *.doubleclick.net 127.0.0.1'] });
const VIEWS = [
  ['sp390', { viewport: { width: 390, height: 844 }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }],
  ['sp320', { viewport: { width: 320, height: 640 }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }],
  ['pc', { viewport: { width: 1280, height: 900 } }],
];
let ng = 0;
for (const [v, o] of VIEWS) {
  const ctx = await b.newContext(o);
  for (const id of IDS.split(',')) {
    const pg = await ctx.newPage(); const errs = []; pg.on('pageerror', (e) => errs.push(String(e)));
    await pg.goto(`${L}/destinations/${encodeURIComponent(id)}/`, { waitUntil: 'networkidle' });
    const r0 = await pg.evaluate(() => ({ btns: [...document.querySelectorAll('[data-fold-btn]')].filter((e) => e.offsetParent).length, merged: !!document.querySelector('.fold-body.folded'), h: document.querySelector('.fold-body')?.getBoundingClientRect().height || 0, over: document.documentElement.scrollWidth }));
    const box = pg.locator('.fold-wrap').first();
    if (await box.count()) { await box.scrollIntoViewIfNeeded(); await pg.screenshot({ path: `${OUT}/${v}_${id}_closed.png` }); }
    let r1 = { h: 0, btns: 0 };
    if (r0.merged) {
      await pg.locator('.fold-body + [data-fold-btn]').click();
      await pg.waitForTimeout(200);
      r1 = await pg.evaluate(() => ({ h: document.querySelector('.fold-body').getBoundingClientRect().height, btns: [...document.querySelectorAll('.fold-body + [data-fold-btn]')].filter((e) => e.offsetParent).length, open: !document.querySelector('.fold-body').classList.contains('folded') }));
      await box.scrollIntoViewIfNeeded(); await pg.screenshot({ path: `${OUT}/${v}_${id}_open.png` });
    }
    const good = r0.btns === 1 && r0.merged && r1.open && r1.h > r0.h && r1.btns === 0 && r0.over <= o.viewport.width && !errs.length;
    if (!good) ng++;
    console.log(`${good ? 'OK' : 'NG'}  ${v} ${id}: 続きを読む ${r0.btns}個・まとめ ${r0.merged}・閉じた高さ ${Math.round(r0.h)} → 開いた高さ ${Math.round(r1.h)}・横幅 ${r0.over}・JS エラー ${errs.length}`);
    await pg.close();
  }
  await ctx.close();
}
await b.close();
console.log('NG', ng);
process.exit(ng ? 1 : 0);
