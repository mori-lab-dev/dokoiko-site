// 「近くの見どころ」でつないだ組の数と、無作為20組の見本（読むだけ・2026-12-12）
// 使い方: node sample_pairs.mjs <作業コピー>
import fs from 'fs';
const W = process.argv[2];
const { NEARBY, AREA_OF } = await import(`${W}/src/lib/destNearby.mjs`);
const D = Object.fromEntries(JSON.parse(fs.readFileSync(`${W}/src/data/destinations.json`, 'utf8')).map((d) => [d.id, d]));
const pairs = Object.entries(NEARBY).flatMap(([r, v]) => v.map(([s, km]) => [r, s, km]));
let a = 20261212; const rnd = () => { a = (a * 1103515245 + 12345) % 2147483648; return a / 2147483648; };
const pick = [...pairs].sort(() => rnd() - 0.5).slice(0, 20);
console.log(`地域のページに出す組 ${pairs.length}（地域 ${Object.keys(NEARBY).length}）・この辺りの旅先が出るスポット ${Object.keys(AREA_OF).length}`);
for (const [r, s, km] of pick) console.log(`  ${D[r].name}（${D[r].prefecture}）→ 近くの見どころ：${D[s].name}（約${Math.max(1, Math.round(km))}km）`);
console.log('剣山:', JSON.stringify(AREA_OF['tsurugi-san']), D[AREA_OF['tsurugi-san']?.[0]]?.name);
