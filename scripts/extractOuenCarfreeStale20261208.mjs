// 確認日が古い（既定 14 日より前）の応援割・車なし旅の項目の一覧を作る（読むだけ）。出力: logs/ouen_carfree_20261208/items.json（2026-12-08）
import fs from 'fs'; import { SCHEMES } from '../src/data/ouenWari.ts';
const TODAY = '2026-12-08', MAX = 14;
const toIso = (j) => { const m = String(j ?? '').match(/(\d{4})年(\d{1,2})月(\d{1,2})日/); return m ? `${m[1]}-${m[2].padStart(2, '0')}-${m[3].padStart(2, '0')}` : (/^\d{4}-\d{2}-\d{2}$/.test(j ?? '') ? j : ''); };
const days = (a, b) => Math.round((Date.parse(b) - Date.parse(a)) / 86400000);
const stale = (c) => { const i = toIso(c); return !i || days(i, TODAY) > MAX; };
const items = [];
for (const s of SCHEMES) {
  if (stale(s.checked)) items.push({ 種類: '応援割（制度）', slug: s.slug, 制度: s.title ?? s.name ?? s.slug, 項目: '制度の状態・公式リンク', 値: JSON.stringify({ status: s.status, startsOn: s.startsOn, endsOn: s.endsOn, official: s.official }), 出典URL: (s.official ?? []).map((o) => o.url).join(' '), 確認日: s.checked, id: `${s.slug}#scheme` });
  let n = 0;
  for (const f of [...(s.channels ?? []), ...(s.facts ?? [])]) { n++; if (stale(f.checked)) items.push({ 種類: '応援割', slug: s.slug, 制度: s.title ?? s.name ?? s.slug, 項目: f.label ?? f.name, 値: f.body ?? f.text ?? JSON.stringify(f), 出典URL: f.source?.url, 確認日: f.checked, raw: f, id: `${s.slug}#${n}` }); }
}
const dests = JSON.parse(fs.readFileSync('src/data/destinations.json', 'utf8'));
for (const d of dests) { let n = 0; for (const it of d.carFree?.items ?? []) { n++; if (stale(it.checked)) items.push({ 種類: '車なし旅', slug: d.id, 制度: d.name, 項目: it.label, 値: it.body, 出典URL: it.source?.url, 確認日: it.checked, raw: it, id: `${d.id}#${n}` }); }
  if (d.carFree && stale(d.carFree.checked)) items.push({ 種類: '車なし旅（ページ）', slug: d.id, 制度: d.name, 項目: 'ページの確認日', 値: '', 出典URL: '', 確認日: d.carFree.checked, id: `${d.id}#page` }); }
fs.writeFileSync('logs/ouen_carfree_20261208/items.json', JSON.stringify(items, null, 1));
const by = {}; for (const i of items) by[i.種類] = (by[i.種類] || 0) + 1;
console.log(items.length, JSON.stringify(by), '出典URLの種類', new Set(items.map((i) => i.出典URL)).size);
