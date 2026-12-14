// シェア導線の確かめ（2026-12-14・読むだけ）。本物の GA には送らない（GA のホストを 127.0.0.1 に向ける）
// 使い方: node share_check.mjs <URL の頭> <置き場> <destinations.json>
// 1) 共有文: iPhone の UA（390・320）は navigator.share の引数、PC は X の投稿画面の URL を取る
// 2) 旅先ページ: 共有URLで開く→ボタンが出る・押すとトップ（出発地と泊数が入る・引かない）・gacha_cta_click が dataLayer に積まれる／via なしは出ない
// 3) 共有画像: PC の「画像を保存」で落とす（短い名前・長い名前・長い所要時間・47都道府県）
import fs from 'fs';
import { chromium } from '/Users/moririn/MORI-LAB/projects/dokoiko-site/node_modules/playwright/index.mjs';
const [L, OUT, DJ] = process.argv.slice(2);
fs.mkdirSync(`${OUT}/img`, { recursive: true });
const D = JSON.parse(fs.readFileSync(DJ, 'utf8'));
const UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--host-resolver-rules=MAP *.google-analytics.com 127.0.0.1, MAP analytics.google.com 127.0.0.1, MAP *.googletagmanager.com 127.0.0.1, MAP *.doubleclick.net 127.0.0.1'] });
const SP = (w, h) => ({ viewport: { width: w, height: h }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
let ng = 0;
const log = (ok, s) => { if (!ok) ng++; console.log(`${ok ? 'OK' : 'NG'}  ${s}`); };

// ---- 1) 共有文 ----
const SHARE_CASE = { from: '東京', nights: '1night', dest: 'kamakura' };
for (const [v, o, mode] of [['sp390', SP(390, 844), 'sheet'], ['sp320', SP(320, 640), 'sheet'], ['pc', { viewport: { width: 1280, height: 900 } }, 'x']]) {
  const ctx = await b.newContext(o);
  await ctx.addInitScript(() => {
    window.__shared = null; window.__opened = null;
    if (navigator.userAgent.includes('iPhone')) {
      Object.defineProperty(navigator, 'canShare', { value: () => true, configurable: true });
      Object.defineProperty(navigator, 'share', { value: (a) => { window.__shared = { text: a.text, url: a.url, files: (a.files || []).length }; return Promise.resolve(); }, configurable: true });
    }
    else { Object.defineProperty(navigator, 'canShare', { value: undefined, configurable: true }); }   // PC（画像を共有できない端末）の形にする
    window.open = (u) => { window.__opened = u; return {}; };
  });
  const pg = await ctx.newPage(); const errs = []; pg.on('pageerror', (e) => errs.push(String(e)));
  await pg.goto(`${L}/?from=${encodeURIComponent(SHARE_CASE.from)}&nights=${SHARE_CASE.nights}&dest=${SHARE_CASE.dest}`, { waitUntil: 'networkidle' });
  await pg.waitForSelector('#result-inner .db-board');
  await pg.waitForTimeout(900);
  let text = '', url = '';
  if (mode === 'sheet') {
    await pg.click('#g-send'); await pg.waitForTimeout(1200);
    const s = await pg.evaluate(() => window.__shared);
    text = s?.text || ''; url = s?.url || '';
  } else {
    await pg.evaluate(() => { location.assign = () => {}; });
    await pg.click('#g-tox'); await pg.waitForTimeout(500);
    const u = await pg.evaluate(() => window.__opened);
    const t = decodeURIComponent(new URL(u).searchParams.get('text') || '');
    const lines = t.split('\n'); url = lines.pop(); text = lines.join('\n');
  }
  const line2 = text.split('\n')[1] || '';
  const over = await pg.evaluate(() => document.documentElement.scrollWidth);
  log(/^.+（.+）／東京から.+の目安$/.test(line2) && !line2.includes('約') && !/日帰り|1泊|2泊|こだわらない/.test(text) && url.endsWith('&via=gacha&nights=1night') && !errs.length && over <= o.viewport.width,
    `${v} 共有文: ${JSON.stringify(text)}・URL ${url}・JS エラー ${errs.length}`);
  fs.writeFileSync(`${OUT}/share_text_${v}.txt`, `${text}\n${url}\n`);
  await pg.locator('.g-actions').scrollIntoViewIfNeeded();
  await pg.screenshot({ path: `${OUT}/share_buttons_${v}.png` });
  await ctx.close();
}

// ---- 2) 旅先ページのボタン ----
for (const [v, o] of [['sp390', SP(390, 844)], ['sp320', SP(320, 640)], ['pc', { viewport: { width: 1280, height: 900 } }]]) {
  const ctx = await b.newContext(o);
  for (const [q, want, nightsWant] of [['?from=%E5%A4%A7%E9%98%AA&via=gacha', true, '1night'], ['?from=%E5%A4%A7%E9%98%AA&via=gacha&nights=2night', true, '2night'], ['?from=%E5%A4%A7%E9%98%AA', false], ['', false]]) {
    const pg = await ctx.newPage(); const errs = []; pg.on('pageerror', (e) => errs.push(String(e)));
    await pg.goto(`${L}/destinations/kinosaki-onsen/${q}`, { waitUntil: 'networkidle' });
    const vis = await pg.locator('#gacha-banner').isVisible();
    const over = await pg.evaluate(() => document.documentElement.scrollWidth);
    if (!want) { log(!vis && !errs.length, `${v} 旅先ページ ${q || '（条件なし＝検索など）'}: ボタン ${vis ? '出た' : '出ない'}・JS エラー ${errs.length}`); await pg.close(); continue; }
    if (nightsWant === '1night') await pg.screenshot({ path: `${OUT}/dest_button_${v}.png` });
    await pg.evaluate(() => { document.getElementById('gacha-banner-link').addEventListener('click', (e) => { window.__dl = JSON.stringify(window.dataLayer.filter((x) => x && x[0] === 'event' && x[1] === 'gacha_cta_click').map((x) => x[2])); try { sessionStorage.setItem('__dl', window.__dl); } catch (_) {} }); });
    await Promise.all([pg.waitForURL((u) => u.pathname === '/'), pg.click('#gacha-banner-link')]);
    await pg.waitForLoadState('networkidle'); await pg.waitForTimeout(600);
    const top = await pg.evaluate(() => ({ dep: document.getElementById('departure-select')?.value ?? document.querySelector('select')?.value, stay: document.getElementById('stay-select')?.value, shown: !document.getElementById('result')?.hidden, url: location.href, dl: sessionStorage.getItem('__dl') }));
    const ev = JSON.parse(top.dl || '[]')[0] || {};
    const good = vis && top.dep === '大阪' && top.stay === nightsWant && !top.shown && ev.cta === 'retry_from_share' && ev.destination_id === 'kinosaki-onsen' && ev.departure === '大阪' && !errs.length && over <= o.viewport.width;
    log(good, `${v} 旅先ページ ${q}: ボタン ${vis ? '出た' : '出ない'}・押すと ${top.url}・出発地 ${top.dep}・泊数 ${top.stay}・引いた ${top.shown}・送るイベント ${JSON.stringify(ev)}・横幅 ${over}`);
    if (nightsWant === '2night' && v === 'sp390') await pg.screenshot({ path: `${OUT}/top_after_button_${v}.png` });
    await pg.close();
  }
  await ctx.close();
}

// ---- 3) 共有画像 ----
const ctx = await b.newContext({ viewport: { width: 1280, height: 900 }, acceptDownloads: true });
await ctx.addInitScript(() => { Object.defineProperty(navigator, 'canShare', { value: undefined, configurable: true }); });
const withMap = D.filter((d) => d.map);
const nm = (d) => d.displayName || d.name;
const pick = [];
const shortest = [...withMap].sort((a, b) => nm(a).length - nm(b).length)[0];
const longest = [...withMap].sort((a, b) => nm(b).length - nm(a).length).slice(0, 2);
pick.push(['短い名前', shortest, '東京'], ['長い名前', longest[0], '東京'], ['長い名前2', longest[1], '大阪']);
pick.push(['長い所要時間', withMap.find((d) => d.prefecture === '沖縄県' && !d.isIsland) || withMap.find((d) => d.prefecture === '沖縄県'), '札幌']);
const prefs = [...new Set(withMap.map((d) => d.prefecture))];
for (const p of prefs) { const c = withMap.filter((d) => d.prefecture === p).sort((a, b) => nm(b).length - nm(a).length)[0]; pick.push([`県 ${p}`, c, p === '北海道' ? '福岡' : '札幌']); }
const shots = [];
for (const [lab, d, from] of pick) {
  const pg = await ctx.newPage(); const errs = []; pg.on('pageerror', (e) => errs.push(String(e)));
  await pg.goto(`${L}/?from=${encodeURIComponent(from)}&nights=2night&dest=${encodeURIComponent(d.id)}`, { waitUntil: 'networkidle' });
  await pg.waitForSelector('#g-save');
  const [dl] = await Promise.all([pg.waitForEvent('download'), pg.click('#g-save')]);
  const f = `${OUT}/img/${String(shots.length).padStart(2, '0')}_${d.id}.png`;
  await dl.saveAs(f);
  const time = await pg.locator('.db-time').textContent().catch(() => '');
  shots.push({ lab, id: d.id, name: nm(d), pref: d.prefecture, from, time, file: f, errs: errs.length });
  if (errs.length) ng++;
  await pg.close();
}
fs.writeFileSync(`${OUT}/img/list.json`, JSON.stringify(shots, null, 1));
console.log(`共有画像 ${shots.length} 枚（県 ${prefs.length}）・JS エラーのあった枚 ${shots.filter((s) => s.errs).length}`);
for (const s of shots.slice(0, 4)) console.log(`  ${s.lab}: ${s.name}（${s.pref}）${s.from}から ${s.time}`);
await b.close();
console.log('NG', ng);
process.exit(ng ? 1 : 0);
