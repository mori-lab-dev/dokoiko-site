// 旅先ガチャが「目安」と添える組（所要時間が保存値でなく、60/180/360 分などの既定値に丸められる 出発地×旅先）の一覧（2026-12-08）。
// 読み取りだけ。精度の直しはこの一覧を材料に別の依頼で行う。
//   usage: node scripts/listRoundedTravelTime.mjs [出力フォルダ（既定 logs/gacha_20261208）]
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { buildPool } from '../src/scripts/gachaCore.js';
import { DEPARTURES } from '../src/scripts/dokoikoConstants.js';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(here, '..');
const out = process.argv[2] || path.join(root, 'logs', 'gacha_20261208');
fs.mkdirSync(out, { recursive: true });
const dests = JSON.parse(fs.readFileSync(path.join(root, 'src/data/destinations.json'), 'utf8'));

const STAYS = ['daytrip', '1night', '2night'];
const rows = [];
const summary = [];
for (const dep of DEPARTURES) {
  const per = { dep, pool: {}, rounded: {} };
  const seen = new Map();   // 旅先 ID → 最初に見つけた行（全泊数のどれかで引かれうる組を1行にする）
  for (const stay of STAYS) {
    const pool = buildPool(dests, { departure: dep, stayType: stay, rng: () => 0.5 });
    per.pool[stay] = pool.length;
    per.rounded[stay] = pool.filter(d => d.travelTimeRounded).length;
    for (const d of pool) {
      const key = d.id;
      if (!seen.has(key)) seen.set(key, { dep, id: d.id, name: d.displayName || d.name, pref: d.prefecture || '', minutes: d.travelTimeMinutes, rounded: !!d.travelTimeRounded, stays: new Set() });
      seen.get(key).stays.add(stay);
    }
  }
  for (const r of seen.values()) rows.push({ ...r, stays: [...r.stays].join('/') });
  summary.push(per);
}
const rounded = rows.filter(r => r.rounded);
const csv = ['出発地,旅先ID,旅先名,県,所要時間(分),引かれる条件', ...rounded.map(r => [r.dep, r.id, r.name, r.pref, r.minutes, r.stays].join(','))].join('\n');
fs.writeFileSync(path.join(out, 'rounded_travel_time_pairs.csv'), '﻿' + csv + '\n');
const lines = [`# 旅先ガチャで「目安」になる 出発地×旅先（${new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10)}）`, '',
  `出発地 ${DEPARTURES.length} 都市 × 旅先（ガチャで引かれうるもの）。引かれうる組の合計 ${rows.length}、うち所要時間が丸め値 ${rounded.length}（${(100 * rounded.length / rows.length).toFixed(1)}%）。`, '',
  '出発地 ／ 引かれうる旅先数 ／ うち丸め値 ／ 丸め値の分布（分:件数）'];
for (const s of summary) {
  const mine = rounded.filter(r => r.dep === s.dep);
  const all = rows.filter(r => r.dep === s.dep);
  const dist = {};
  for (const r of mine) dist[r.minutes] = (dist[r.minutes] || 0) + 1;
  lines.push(`${s.dep} ／ ${all.length} ／ ${mine.length} ／ ${Object.entries(dist).sort((a, b) => b[1] - a[1]).map(([m, c]) => `${m}:${c}`).join(' ')}`);
}
fs.writeFileSync(path.join(out, 'rounded_travel_time_summary.md'), lines.join('\n') + '\n');
console.log(lines.slice(0, 4).join('\n'));
console.log('出力:', out);
