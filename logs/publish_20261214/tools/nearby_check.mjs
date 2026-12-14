// 本番の「近くの見どころ」「この辺りの旅先」を、表（src/lib/destNearby.mjs）と全ページで比べる（読むだけ・2026-12-14）
// 使い方: node nearby_check.mjs <dokoiko-site> <控え.json（meta_snap.mjs）>
import fs from 'fs';
const [W, SNAP] = process.argv.slice(2);
const { NEARBY, AREA_OF } = await import(`${W}/src/lib/destNearby.mjs`);
const D = Object.fromEntries(JSON.parse(fs.readFileSync(`${W}/src/data/destinations.json`, 'utf8')).map((d) => [d.id, d]));
const S = JSON.parse(fs.readFileSync(SNAP, 'utf8'));
const nm = (id) => D[id].displayName || D[id].name;
let ok = 0, ng = 0; const bad = [];
for (const id of Object.keys(S)) {
  const want = [];
  if (NEARBY[id]) want.push(...NEARBY[id].map(([s, km]) => `${nm(s)}（約${Math.max(1, Math.round(km))}km）`));
  if (AREA_OF[id]) want.push(nm(AREA_OF[id][0]));
  const got = S[id].unit || '';
  const good = want.length ? want.every((w) => got.includes(w)) : !got;
  if (good) ok++; else { ng++; if (bad.length < 8) bad.push(`${id}: 表 ${JSON.stringify(want)}・本番 ${got.slice(0, 80)}`); }
}
const pairs = Object.values(NEARBY).reduce((t, v) => t + v.length, 0);
console.log(`ページ ${Object.keys(S).length}・表どおり ${ok}・違う ${ng}・枠のあるページ ${Object.values(S).filter((v) => v.unit).length}（表: 地域 ${Object.keys(NEARBY).length}・スポット ${Object.keys(AREA_OF).length}・組 ${pairs}）`);
for (const b of bad) console.log('  ', b);
for (const [r, s] of [['okishima', 'biwako-valley'], ['ono-fukui', 'niche_福井_4']]) console.log(`確かめ ${nm(r)} → ${nm(s)}: 本番に ${(S[r]?.unit || '').includes(nm(s)) ? 'ある' : 'ない'}・${nm(s)} のページの枠「${S[s]?.unit || ''}」`);
process.exit(ng ? 1 : 0);
