// 月曜の X 投稿用: サイトの旅先ガチャと同じ処理（src/scripts/gachaCore.js → selectionEngine.js）を node から呼んで、1件引く。
// 乱数の種は「日付|出発地|泊数|試行番号」から作るので、同じ入力なら同じ旅先になる（再現できる）。2026-12-08。
//   usage: node scripts/gachaPick.mjs --date 2026-12-14 [--from 東京|auto] [--stay 1night] [--exclude id1,id2] [--attempts 5]
//   出力: JSON 1行。{ok, date, from, stay, seed, attempt, tried:[…], dest:{id,name,prefecture,minutes,rounded,label}, url}
//   --from auto: 出発地×ハブのページがある出発地を、週替わりに順番で回す（2026-12-07 の週が先頭）
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { buildPool, mulberry32, seedFromString, travelLabel, shareUrl, STAY_LABEL } from '../src/scripts/gachaCore.js';
import { DEPARTURES } from '../src/scripts/dokoikoConstants.js';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(here, '..');
const argv = process.argv.slice(2);
const arg = (k, d = null) => { const i = argv.indexOf('--' + k); return i >= 0 && i + 1 < argv.length ? argv[i + 1] : d; };

const date = arg('date');
if (!/^\d{4}-\d{2}-\d{2}$/.test(date || '')) { console.log(JSON.stringify({ ok: false, reason: '--date YYYY-MM-DD が要る' })); process.exit(2); }
const stay = arg('stay', '1night');
const exclude = new Set((arg('exclude', '') || '').split(',').filter(Boolean));
const attempts = Number(arg('attempts', '5'));

const dests = JSON.parse(fs.readFileSync(path.join(root, 'src/data/destinations.json'), 'utf8'));
const hubCities = JSON.parse(fs.readFileSync(path.join(root, 'src/data/hubCities.json'), 'utf8'));

// 週替わりの出発地: 出発地のうち、同じ名前のハブのページがあるもの（DEPARTURES の並び順）
const hubNames = new Set(hubCities.map(h => h.name));
const ROTATION = DEPARTURES.filter(d => hubNames.has(d));
const EPOCH = Date.UTC(2026, 11, 7);                                   // 2026-12-07（月）= 0 週目
const [y, m, d] = date.split('-').map(Number);
const weekIndex = Math.floor((Date.UTC(y, m - 1, d) - EPOCH) / (7 * 86400e3));
let from = arg('from', 'auto');
if (from === 'auto') from = ROTATION[((weekIndex % ROTATION.length) + ROTATION.length) % ROTATION.length];
if (!DEPARTURES.includes(from)) { console.log(JSON.stringify({ ok: false, reason: `出発地が不正: ${from}` })); process.exit(2); }

const tried = [];
for (let attempt = 0; attempt < attempts; attempt++) {
  const seed = seedFromString(`${date}|${from}|${stay}|${attempt}`);
  const pool = buildPool(dests, { departure: from, stayType: stay, rng: mulberry32(seed) });
  const c = pool[0];
  if (!c) { console.log(JSON.stringify({ ok: false, date, from, stay, reason: '条件に合う旅先が無い' })); process.exit(1); }
  tried.push(c.id);
  if (exclude.has(c.id)) continue;                                      // 直近 8 週に出した旅先は引き直す（最大 attempts 回）
  console.log(JSON.stringify({
    ok: true, date, from, stay, stayLabel: STAY_LABEL[stay], weekIndex, rotation: ROTATION, seed, attempt, tried,
    dest: { id: c.id, name: c.displayName || c.name, prefecture: c.prefecture || '', minutes: c.travelTimeMinutes, rounded: !!c.travelTimeRounded,
            label: travelLabel(c.travelTimeMinutes, !!c.travelTimeRounded) },
    url: shareUrl(c.id, from),
  }));
  process.exit(0);
}
console.log(JSON.stringify({ ok: false, date, from, stay, tried, reason: `直近に出した旅先ばかりで、${attempts} 回引き直しても決まらない` }));
process.exit(1);
