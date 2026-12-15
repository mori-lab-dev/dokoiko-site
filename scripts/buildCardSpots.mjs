// 結果カードの「見どころ」の名前の表を作る（public/data/cardSpots.json・2026-12-16）。規則は src/lib/cardSpots.mjs。データ（src/data）は変えない。
// あわせて、logs/spots_20261216/ に件数と例を書く（--report）。
import fs from 'fs';
import path from 'path';
import { spotNamesFor } from '../src/lib/cardSpots.mjs';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const D = JSON.parse(fs.readFileSync(path.join(root, 'src/data/destinations.json'), 'utf8'));
const dir = path.join(root, 'src/data/articles');
const A = {};
if (fs.existsSync(dir)) for (const f of fs.readdirSync(dir)) if (f.endsWith('.json')) A[f.normalize('NFC').slice(0, -5)] = path.join(dir, f);
const out = {}, zero = [], dropped = [], noteGroups = [];
for (const d of D) {
  const art = A[d.id] ? JSON.parse(fs.readFileSync(A[d.id], 'utf8')) : null;
  const r = spotNamesFor(d, art, 6);
  if (r.names.length) out[d.id] = r.names; else zero.push({ id: d.id, name: d.displayName || d.name, note: r.note || (r.dropped.length ? `全部外れた（${r.dropped.map((x) => x.name).join('・')}）` : '見どころの名前が無い') });
  for (const x of r.dropped) dropped.push({ id: d.id, ...x });
  if (r.note) noteGroups.push(d.id);
}
fs.mkdirSync(path.join(root, 'public/data'), { recursive: true });
fs.writeFileSync(path.join(root, 'public/data/cardSpots.json'), JSON.stringify(out));
console.log(`✅ cardSpots.json（見どころを出せる旅先 ${Object.keys(out).length}／${D.length}・出せない ${zero.length}・外した名前 ${dropped.length}）`);
if (process.argv.includes('--report')) {
  const o = path.join(root, 'logs/spots_20261216'); fs.mkdirSync(o, { recursive: true });
  fs.writeFileSync(path.join(o, '0件の旅先.tsv'), ['id\t旅先\t理由', ...zero.map((z) => `${z.id}\t${z.name}\t${z.note}`)].join('\n') + '\n');
  fs.writeFileSync(path.join(o, '外した名前.tsv'), ['id\t名前\t理由', ...dropped.map((x) => `${x.id}\t${x.name}\t${x.why}`)].join('\n') + '\n');
  const by = {}; for (const x of dropped) by[x.why] = (by[x.why] || 0) + 1;
  console.log('外した理由:', JSON.stringify(by));
  console.log('0件の例:', zero.slice(0, 12).map((z) => `${z.name}（${z.note.slice(0, 20)}）`).join('／'));
  const sample = [...dropped].sort(() => 0).filter((_, i) => i % Math.ceil(dropped.length / 30) === 0).slice(0, 30);
  console.log('外した名前の例30:', sample.map((x) => `${x.name}〔${x.why}〕`).join('・'));
  const cnt = {}; for (const v of Object.values(out)) cnt[v.length] = (cnt[v.length] || 0) + 1;
  console.log('出せる名前の数の分布', JSON.stringify(cnt));
}
