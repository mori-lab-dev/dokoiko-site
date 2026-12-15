// 月曜のカード（renderShareCard.mjs）を、短い名前・長い名前・長い所要時間・53 の県の欄で描いて、内容を確かめる（読むだけ・2026-12-15）
// 使い方: node mon_batch.mjs <サイトの作業コピー> <置き場>
import fs from 'fs';
import path from 'path';
import { spawnSync } from 'child_process';
import { pathToFileURL } from 'url';
const [W, OUT] = process.argv.slice(2);
fs.mkdirSync(`${OUT}/img`, { recursive: true });
const { buildPool, mulberry32 } = await import(pathToFileURL(`${W}/src/scripts/gachaCore.js`).href);
const { DEPARTURES } = await import(pathToFileURL(`${W}/src/scripts/dokoikoConstants.js`).href);
const D = JSON.parse(fs.readFileSync(`${W}/src/data/destinations.json`, 'utf8'));
const nm = (d) => d.displayName || d.name;
// ガチャで実際に出る旅先（どこかの出発地・泊数の候補に入るもの）だけで確かめる
const ever = new Set();
for (const f of DEPARTURES) for (const st of ['daytrip', '1night', '2night']) for (const x of buildPool(D, { departure: f, stayType: st, rng: mulberry32(1) })) ever.add(x.id);
const withPos = D.filter((d) => typeof d.lat === 'number' && ever.has(d.id));
const pick = [];
const byLen = [...withPos].sort((a, b) => nm(a).length - nm(b).length);
pick.push(['短い名前', byLen[0], '東京']);
const longest = [...withPos].sort((a, b) => nm(b).length - nm(a).length);
pick.push(['長い名前', longest[0], '東京'], ['長い名前2', longest[1], '大阪']);
pick.push(['長い所要時間', withPos.find((d) => d.prefecture === '沖縄県' && !d.isIsland) || withPos.find((d) => d.prefecture === '沖縄県'), '札幌']);
const prefs = [...new Set(withPos.map((d) => d.prefecture))];
for (const p of prefs) pick.push([`県 ${p}`, withPos.filter((d) => d.prefecture === p).sort((a, b) => nm(b).length - nm(a).length)[0], p === '北海道' ? '福岡' : '札幌']);
const results = []; let ng = 0;
const FORBID = ['同じ処理', '日付を種', '引いた1件', '内部', 'サイトの旅先ガチャ', '出典', 'MORI', 'Google'];
for (const [lab, d, from0] of pick) {
  let r = null, used = null;
  // その旅先が候補に入る（出発地・泊数）を、描く前に本物の buildPool で探す（出発地の希望を先に）
  const combos = [];
  for (const from of [from0, ...DEPARTURES.filter((x) => x !== from0)]) for (const stay of ['2night', '1night', 'daytrip']) combos.push([from, stay]);
  const hit = combos.find(([from, stay]) => buildPool(D, { departure: from, stayType: stay, rng: mulberry32(1) }).some((x) => x.id === d.id));
  if (hit) {
    const [from, stay] = hit;
    const f = `${OUT}/img/${String(results.length).padStart(2, '0')}_${d.id}.png`;
    const p = spawnSync('node', [`${W}/scripts/renderShareCard.mjs`, '--id', d.id, '--from', from, '--stay', stay, '--out', f], { cwd: W, encoding: 'utf8', timeout: 90000 });
    try { r = JSON.parse(p.stdout.trim().split('\n').pop()); } catch (_) { r = { ok: false, reason: (p.stderr || '').slice(0, 100) }; }
    if (r.ok) used = { from, stay, f };
  } else r = { ok: false, reason: 'どの出発地・泊数でも候補に入らない（ガチャで出ない旅先）' };
  if (!r?.ok) { ng++; console.log(`NG  ${lab} ${nm(d)}: 描けない ${r?.reason}`); results.push({ lab, id: d.id, ng: true }); continue; }
  const t = r.texts.join('|');
  const bad = FORBID.filter((x) => t.includes(x));
  const must = [r.name, r.prefecture, r.from + ' 発', ...(r.main ? ['の目安'] : []), 'NEXT DESTINATION', '#旅先ガチャ', 'tabidokoiko.com'].filter((x) => !r.texts.join('').includes(x.replace(/ /g, '')) && !r.texts.some((y) => y.includes(x)));
  const strip = (x) => x.replace(/\s+/g, ''); const nameDrawn = strip(r.texts.join('')).includes(strip(nm(d)));
  const good = !bad.length && !must.length && r.size[0] === 1600 && r.size[1] === 900 && r.dotOk && nameDrawn;
  if (!good) ng++;
  results.push({ lab, id: d.id, name: nm(d), pref: d.prefecture, from: r.from, stay: r.stayLabel, label: r.label, main: r.main, file: used.f, good, bad, must, dotOk: r.dotOk });
}
fs.writeFileSync(`${OUT}/img/list.json`, JSON.stringify(results, null, 1));
console.log(`月曜のカード ${results.length} 枚（県 ${prefs.length}）・内部の説明文・足りない要素・名前の欠け・DotGothic16 未読込 のあったもの ${results.filter((x) => x.good === false).length}・描けなかった ${results.filter((x) => x.ng).length}`);
for (const r of results.slice(0, 4)) console.log(`  ${r.lab}: ${r.name}（${r.pref}）${r.from}発・${r.stay}・${r.label}`);
console.log('NG', ng);
process.exit(ng ? 1 : 0);
