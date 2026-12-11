// 出発地ごとの「経路の出発点」の表（2026-12-11）。旅先ページの「電車・バスの経路（Googleマップ）」の origin に使う。
// 元: src/scripts/dokoikoConstants.js の DEPARTURE_CITY_INFO[都市].rail（代表駅。沖縄の3都市は空港・空港駅）＋旅先ページだけにある北九州（小倉駅）。
// 同じ名前の駅（福島駅・大宮駅・高松駅など）に飛ばないよう、Google には「駅名 都道府県名」で渡す。
// 使い方: node scripts/buildDepartureStations.mjs → src/data/departureStations.json（手で直さない。直すときは元の表か EXTRA を直して作り直す）
import fs from 'fs'; import path from 'path'; import { fileURLToPath } from 'url';
import { DEPARTURES, DEPARTURE_CITY_INFO } from '../src/scripts/dokoikoConstants.js';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const EXTRA = { '北九州': { rail: '小倉駅' } };   // 旅先ページの出発地だけにある都市
const page = fs.readFileSync(path.join(root, 'src/pages/destinations/[id].astro'), 'utf8');
const prefBlock = page.match(/const CITY_TO_PREF: Record<string, string> = \{([\s\S]*?)\};/)[1];
const PREF = Object.fromEntries([...prefBlock.matchAll(/'([^']+)':\s*'([^']+)'/g)].map((m) => [m[1], m[2]]));
const cities = [...DEPARTURES, ...Object.keys(EXTRA)];
const out = {};
for (const c of cities) {
  const rail = (DEPARTURE_CITY_INFO[c] || EXTRA[c] || {}).rail;
  const pref = PREF[c];
  if (!rail || !pref) throw new Error(`駅か都道府県が無い: ${c} rail=${rail} pref=${pref}`);
  out[c] = { station: rail, pref, origin: `${rail} ${pref}` };
}
fs.writeFileSync(path.join(root, 'src/data/departureStations.json'), JSON.stringify(out, null, 1) + '\n');
console.log(`departureStations.json: ${Object.keys(out).length} 都市`);
