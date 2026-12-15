#!/usr/bin/env node
// 月曜の X 自動投稿のカード画像（旅先ガチャの回）を、サイトのシェア画像と同じ部品で描く（2026-12-15・本人の依頼 B）。
// 描く部品は src/scripts/shareCanvas.js（トップの「この旅先をシェア」「画像を保存」と同じ関数）。ブラウザ（Playwright の Chrome）の中で動かす。
// 旅先・所要時間は、サイトのガチャと同じ処理（buildPool）の候補から取る。地図の点は公開用データと同じ投影（scripts/lib/quizFrames.mjs）。
//
//   usage: node scripts/renderShareCard.mjs --id <旅先ID> --from <出発地> [--stay 1night] --out <PNG> [--width 1600] [--height 900]
//   出力: JSON 1行 {ok, id, name, prefecture, minutes, rounded, label, main, stay, stayLabel, from, fontOk, texts, size:[w,h], out}
//   出力の大きさが 1200×630 の比と違うときは、同じ地の色で上下（左右）に余白を足して中央に置く（引き伸ばさない）。
//   外に出る通信は Google Fonts（Noto Sans JP）だけ。太字が読めなければ本文の書体の候補で描き、fontOk=false を返す。
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { chromium } from 'playwright';
import { buildPool, mulberry32, travelParts, travelLabel, STAY_LABEL } from '../src/scripts/gachaCore.js';
import { DEPARTURES } from '../src/scripts/dokoikoConstants.js';
import { project } from './lib/quizFrames.mjs';
import { spotNamesFor } from '../src/lib/cardSpots.mjs';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const argv = process.argv.slice(2);
const arg = (k, d = null) => { const i = argv.indexOf('--' + k); return i >= 0 && i + 1 < argv.length ? argv[i + 1] : d; };
const fail = (reason, code = 1) => { console.log(JSON.stringify({ ok: false, reason })); process.exit(code); };

const id = arg('id'), from = arg('from'), stay = arg('stay', '1night'), out = arg('out');
const OW = Number(arg('width', '1600')), OH = Number(arg('height', '900'));
if (!id || !from || !out) fail('--id --from --out が要る', 2);
if (!DEPARTURES.includes(from)) fail(`出発地が不正: ${from}`, 2);
if (!STAY_LABEL[stay]) fail(`泊数が不正: ${stay}`, 2);

const dests = JSON.parse(fs.readFileSync(path.join(root, 'src/data/destinations.json'), 'utf8'));
const quizMap = JSON.parse(fs.readFileSync(path.join(root, 'src/data/quizMap.json'), 'utf8'));
const pool = buildPool(dests, { departure: from, stayType: stay, rng: mulberry32(1) });
const c = pool.find((d) => d.id === id);
if (!c) fail(`${from}・${STAY_LABEL[stay]}の候補に ${id} が無い`);
const name = c.displayName || c.name;
const parts = travelParts(c.travelTimeMinutes, !!c.travelTimeRounded);
const label = travelLabel(c.travelTimeMinutes, !!c.travelTimeRounded);
const pin = (typeof c.lat === 'number' && typeof c.lng === 'number') ? project(c.lat, c.lng) : null;
const map = pin ? { x: pin.x, y: pin.y } : null;
// 見どころ（旅先ページのスポット名・規則は src/lib/cardSpots.mjs。トップの結果カードと同じ）
const adir = path.join(root, 'src/data/articles'); let art = null;
if (fs.existsSync(adir)) { const f = fs.readdirSync(adir).find((x) => x.normalize('NFC') === `${id}.json`); if (f) art = JSON.parse(fs.readFileSync(path.join(adir, f), 'utf8')); }
const spots = spotNamesFor(c, art, 6).names;

const HTML = `<!doctype html><html lang="ja"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@300;400;500;700&display=swap">
</head><body></body></html>`;
const TYPES = { '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json' };

let browser;
try { browser = await chromium.launch({ channel: 'chrome', headless: true }); }
catch (_) { try { browser = await chromium.launch({ headless: true }); } catch (e) { fail(`ブラウザを起動できない（${String(e).slice(0, 120)}）`); } }
try {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await ctx.newPage();
  // サイトの src/ だけを、仮の入口（http://card.local/）から配る（ES モジュールをそのまま読ませるため）。ほかのパスは 404
  await page.route('http://card.local/**', async (route) => {
    const u = new URL(route.request().url());
    if (u.pathname === '/') return route.fulfill({ status: 200, contentType: 'text/html; charset=utf-8', body: HTML });
    const rel = decodeURIComponent(u.pathname).replace(/^\//, '');
    const f = path.resolve(root, rel);
    if (!rel.startsWith('src/') || !f.startsWith(path.join(root, 'src') + path.sep) || !fs.existsSync(f)) return route.fulfill({ status: 404, body: 'not found' });
    return route.fulfill({ status: 200, contentType: TYPES[path.extname(f)] || 'application/octet-stream', body: fs.readFileSync(f) });
  });
  const errs = [];
  page.on('pageerror', (e) => errs.push(String(e)));
  await page.goto('http://card.local/', { waitUntil: 'load' });
  const res = await page.evaluate(async ({ OW, OH, opts }) => {
    const m = await import('/src/scripts/shareCanvas.js');
    const { fontOk } = await m.prepareShareFonts(`${opts.name}NEXT DESTINATION${opts.parts?.main ?? ''}${opts.prefecture}${opts.departure}${opts.stayLabel}`);
    const cv = document.createElement('canvas');
    cv.width = OW; cv.height = OH;
    const g = cv.getContext('2d');
    g.fillStyle = m.SHARE_BG; g.fillRect(0, 0, OW, OH);
    const k = Math.min(OW / m.SHARE_W, OH / m.SHARE_H);
    g.translate((OW - m.SHARE_W * k) / 2, (OH - m.SHARE_H * k) / 2); g.scale(k, k);
    const texts = m.drawShareImage(g, opts);
    return { dataUrl: cv.toDataURL('image/png'), texts, fontOk };
  }, { OW, OH, opts: { quizMap, name, prefecture: c.prefecture || '', map, departure: from, stayLabel: STAY_LABEL[stay], parts, spots } });
  if (errs.length) fail(`ページの中でエラー: ${errs[0].slice(0, 160)}`);
  fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  fs.writeFileSync(out, Buffer.from(res.dataUrl.split(',')[1], 'base64'));
  console.log(JSON.stringify({ ok: true, id, name, prefecture: c.prefecture || '', minutes: c.travelTimeMinutes, rounded: !!c.travelTimeRounded,
    label, main: parts?.main ?? null, stay, stayLabel: STAY_LABEL[stay], from, fontOk: res.fontOk, texts: res.texts, size: [OW, OH], out }));
} finally {
  await browser.close();
}
