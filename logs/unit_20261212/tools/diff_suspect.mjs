// 座標の疑いのある旅先を外す前後で、「近くの見どころ」「この辺りの旅先」の組がどう変わったか（読むだけ・2026-12-12）
// 使い方: node diff_suspect.mjs <前の destNearby.mjs> <後の destNearby.mjs> <destinations.json>
import fs from 'fs';
const [P0, P1, DJ] = process.argv.slice(2);
const A = await import(P0), B = await import(P1);
const D = Object.fromEntries(JSON.parse(fs.readFileSync(DJ, 'utf8')).map((d) => [d.id, d]));
const pairs = (m) => new Set(Object.entries(m.NEARBY).flatMap(([r, v]) => v.map(([s]) => `${r}>${s}`)));
const a = pairs(A), b = pairs(B);
const gone = [...a].filter((x) => !b.has(x)), added = [...b].filter((x) => !a.has(x));
const name = (x) => x.split('>').map((i) => D[i].name).join(' → ');
const areaGone = Object.keys(A.AREA_OF).filter((s) => !B.AREA_OF[s] || B.AREA_OF[s][0] !== A.AREA_OF[s][0]);
console.log(`近くの見どころの組: 前 ${a.size} → 後 ${b.size}（外れた ${gone.length}・新しく出た ${added.length}＝5件の枠が空いて繰り上がった分）`);
console.log('外れた組:', gone.map(name).join('／'));
console.log('繰り上がった組:', added.map(name).join('／'));
console.log(`この辺りの旅先: 前 ${Object.keys(A.AREA_OF).length} → 後 ${Object.keys(B.AREA_OF).length}（無くなったか変わった ${areaGone.length}）`, areaGone.map((s) => `${D[s].name}（前 ${D[A.AREA_OF[s][0]].name}${B.AREA_OF[s] ? '・後 ' + D[B.AREA_OF[s][0]].name : '・後 なし'}）`).join('／'));
for (const t of ['okishima>biwako-valley', 'ono-fukui>niche_福井_4']) console.log(`確かめ ${name(t)}: 前 ${a.has(t) ? 'あり' : 'なし'} → 後 ${b.has(t) ? 'あり' : 'なし'}`);
