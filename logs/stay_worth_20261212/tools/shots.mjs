// 泊まる理由の1行の画面の確かめ（2026-12-12）。本物の GA には送らない
// 使い方: node shots.mjs <URL の頭> <スクショの置き場>
import fs from 'fs';
import { chromium } from '/Users/moririn/MORI-LAB/projects/dokoiko-site/node_modules/playwright/index.mjs';
const [L, OUT] = process.argv.slice(2);
fs.mkdirSync(OUT, { recursive: true });
const UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--host-resolver-rules=MAP *.google-analytics.com 127.0.0.1, MAP analytics.google.com 127.0.0.1, MAP *.googletagmanager.com 127.0.0.1, MAP *.doubleclick.net 127.0.0.1'] });
const CASES = [
  { lab: 'stay', from: '大阪', nights: '1night', dest: 'shirahama-o', want: '宿の例：浜千鳥の湯 海舟' },
  { lab: 'onsen', from: '東京', nights: '1night', dest: 'minami-aizu', want: '温泉地' },
  { lab: 'island', from: '東京', nights: '1night', dest: 'awashima-island', want: '島に泊まる' },
  { lab: 'none', from: '東京', nights: '1night', dest: 'gyoda', want: null },
  { lab: 'daytrip', from: '大阪', nights: 'daytrip', dest: 'shirahama-o', want: null },   // 日帰りは出さない
  { lab: 'longname', from: '那覇', nights: '1night', dest: 'irabu-island', want: '宿の例：イラフ SUI ラグジュアリーコレクションホテル 沖縄宮古' },   // いちばん長い宿の名前（29字）
  { lab: '2night', from: '東京', nights: '2night', dest: 'shirahama-o', want: '宿の例：浜千鳥の湯 海舟' },
];
const VIEWS = [
  { v: 'sp390', o: { viewport: { width: 390, height: 844 }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 } },
  { v: 'sp320', o: { viewport: { width: 320, height: 640 }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 } },
  { v: 'pc', o: { viewport: { width: 1280, height: 900 } } },
];
let ng = 0;
for (const { v, o } of VIEWS) {
  const ctx = await b.newContext(o);
  for (const c of CASES) {
    if (v !== 'sp390' && (c.lab === 'daytrip' || c.lab === '2night')) continue;
    if (v === 'pc' && c.lab === 'longname') continue;
    const pg = await ctx.newPage();
    const errs = []; pg.on('pageerror', (e) => errs.push(String(e)));
    await pg.goto(`${L}/?from=${encodeURIComponent(c.from)}&nights=${c.nights}&dest=${c.dest}`, { waitUntil: 'networkidle' });
    await pg.waitForSelector('.g-card'); await pg.waitForTimeout(900);
    const got = await pg.evaluate(() => {
      const s = document.querySelector('.g-stay'); const n = document.querySelector('.g-name'); const t = document.querySelector('.g-big b');
      const fs = (e) => e ? parseFloat(getComputedStyle(e).fontSize) : null;
      const over = document.documentElement.scrollWidth;
      return { text: s ? s.textContent : null, fsStay: fs(s), fsName: fs(n), fsTime: fs(t), name: n?.textContent, over };
    });
    const okText = got.text === c.want;
    const okSize = !got.text || (got.fsStay < got.fsName && got.fsStay < (got.fsTime ?? 99));
    const okOver = got.over <= (o.viewport.width);
    const good = okText && okSize && okOver && !errs.length;
    if (!good) ng++;
    console.log(`${good ? 'OK' : 'NG'}  ${v} ${c.lab} ${c.from}/${c.nights}/${got.name}: 1行=${JSON.stringify(got.text)}（期待 ${JSON.stringify(c.want)}）・字の大きさ 1行 ${got.fsStay} / 旅先名 ${got.fsName} / 所要時間 ${got.fsTime}・横幅 ${got.over}・JS エラー ${errs.length}`);
    const card = pg.locator('#result-inner');
    await card.scrollIntoViewIfNeeded();
    await card.screenshot({ path: `${OUT}/${v}_${c.lab}.png` });
    await pg.close();
  }
  await ctx.close();
}
await b.close();
console.log('NG', ng);
process.exit(ng ? 1 : 0);
