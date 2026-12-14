// 本番のトップで、出発地×泊数ごとのテーマの件数（選択欄の数）を、件数表（公開前に本物の関数で数えた「後」）と比べる（読むだけ・2026-12-14）
// あわせて、泊まりで結果カードに泊まる理由の1行が出るか・日帰りで出ないかを見る。本物の GA には送らない
// 使い方: node gacha_check.mjs <件数表.tsv> <置き場> [URL の頭]
import fs from 'fs';
import { chromium } from '/Users/moririn/MORI-LAB/projects/dokoiko-site/node_modules/playwright/index.mjs';
const [TSV, OUT, L = 'https://tabidokoiko.com'] = process.argv.slice(2);
fs.mkdirSync(OUT, { recursive: true });
const rows = fs.readFileSync(TSV, 'utf8').trim().split('\n');
const head = rows.shift().split('\t');
const themes = head.slice(3).map((h) => h.replace(/\(前→後\)$/, ''));
const want = rows.map((r) => { const c = r.split('\t'); return { dep: c[0], stay: c[1], n: Object.fromEntries(themes.map((t, i) => [t, Number(c[3 + i].split('→')[1])])) }; });
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--host-resolver-rules=MAP *.google-analytics.com 127.0.0.1, MAP analytics.google.com 127.0.0.1, MAP *.googletagmanager.com 127.0.0.1, MAP *.doubleclick.net 127.0.0.1'] });
const pg = await b.newPage({ viewport: { width: 1280, height: 900 } });
const errs = []; pg.on('pageerror', (e) => errs.push(String(e)));
await pg.goto(`${L}/?nc=${Date.now()}`, { waitUntil: 'networkidle' });
await pg.waitForFunction(() => document.querySelector('#theme-select option[data-count]'));
let diff = 0; const bad = [];
for (const w of want) {
  const got = await pg.evaluate(({ dep, stay }) => {
    const s = document.getElementById('departure-select'); s.value = dep; s.dispatchEvent(new Event('change', { bubbles: true }));
    const t = document.getElementById('stay-select'); t.value = stay; t.dispatchEvent(new Event('change', { bubbles: true }));
    return Object.fromEntries([...document.getElementById('theme-select').options].map((o) => [o.dataset.label || o.textContent, Number(o.dataset.count)]));
  }, w);
  for (const th of themes) {
    const key = th === 'こだわらない' ? Object.keys(got).find((k) => k.startsWith('こだわらない')) : Object.keys(got).find((k) => k.startsWith(th));
    if (got[key] !== w.n[th]) { diff++; if (bad.length < 10) bad.push(`${w.dep} ${w.stay} ${th}: 表 ${w.n[th]}・本番 ${got[key]}`); }
  }
}
console.log(`件数の組 ${want.length}×${themes.length}・表と違う ${diff}`, bad.join(' ／ '));
// 結果カードの1行
const UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';
let ng = diff + errs.length;
for (const [v, o] of [['sp390', { viewport: { width: 390, height: 844 }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }], ['sp320', { viewport: { width: 320, height: 640 }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }], ['pc', { viewport: { width: 1280, height: 900 } }]]) {
  const ctx = await b.newContext(o);
  for (const [dep, stay] of [['東京', '1night'], ['大阪', '2night'], ['東京', 'daytrip']]) {
    const p = await ctx.newPage(); const e2 = []; p.on('pageerror', (e) => e2.push(String(e)));
    let lines = [];
    for (let k = 0; k < 6; k++) {
      await p.goto(`${L}/?from=${encodeURIComponent(dep)}&nights=${stay}&nc=${Date.now()}${k}`, { waitUntil: 'networkidle' });
      await p.waitForSelector('#result-inner .g-card');
      lines.push(await p.evaluate(() => document.querySelector('.g-stay')?.textContent?.trim() || ''));
    }
    const over = await p.evaluate(() => document.documentElement.scrollWidth);
    const good = (stay === 'daytrip' ? lines.every((x) => !x) : lines.some((x) => x) && lines.every((x) => !x || /^(宿の例：.+|温泉地|島に泊まる)$/.test(x))) && !e2.length && over <= o.viewport.width;
    if (!good) ng++;
    console.log(`${good ? 'OK' : 'NG'}  ${v} ${dep} ${stay}: 1行 ${JSON.stringify(lines)}・JS エラー ${e2.length}・横幅 ${over}`);
    await p.screenshot({ path: `${OUT}/${v}_${dep}_${stay}.png` });
    await p.close();
  }
  await ctx.close();
}
await b.close();
console.log('NG', ng);
process.exit(ng ? 1 : 0);
