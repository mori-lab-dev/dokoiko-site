// ガチャの行き先を「地域」だけにする（日帰りも・2026-12-15 本人の判断）の件数表・例外の組・日帰り5都市の例（読むだけ）
// 前＝今の公開の選び方（作業コピーの元の版を取り出した物）、後＝この作業コピーの選び方。どちらも本物の関数（themedCandidates・buildShuffledPool・unitFilter）を呼ぶ
// 使い方: node count2.mjs <前の src が入った場所> <後の作業コピー> <出力フォルダ>
import fs from 'fs';
const [WA, WB, OUT] = process.argv.slice(2);
const A = await import(`${WA}/src/scripts/selectionEngine.js`);
const B = await import(`${WB}/src/scripts/selectionEngine.js`);
const G = await import(`${WB}/src/scripts/gachaCore.js`);
const { DEPARTURES, DEPARTURE_CITY_INFO } = await import(`${WB}/src/scripts/dokoikoConstants.js`);
const U = await import(`${WB}/src/lib/destUnit.mjs`);
const D = JSON.parse(fs.readFileSync(`${WB}/src/data/destinations.json`, 'utf8'));
const byId = Object.fromEntries(D.map((d) => [d.id, d]));
const nm = (id) => byId[id].displayName || byId[id].name;
const TH = ['', '温泉', '絶景', '海', '街歩き', 'グルメ', '車なしで行ける', '歴史'];
const ST = ['daytrip', '1night', '2night'];
const STL = { daytrip: '日帰り', '1night': '1泊', '2night': '2泊以上' };
fs.mkdirSync(OUT, { recursive: true });

const rows = [], tiers = { strict: 0, unsure: 0, asis: 0 }, excBy = [], excLow = [], unsureCombos = [];
const newGrey = [];   // 画面で灰色（3件未満）になるテーマ
const seenEver = new Set(), seenEverBefore = new Set();
for (const dep of DEPARTURES) for (const st of ST) {
  const hub = DEPARTURE_CITY_INFO[dep]?.nearestHub ?? null;
  const r = [dep, st];
  for (const th of TH) {
    const a = A.themedCandidates(D, st, th || null, dep, hub, false, null);
    const b = B.themedCandidates(D, st, th || null, dep, hub, false, null);
    const na = a.fellBack ? 0 : a.themed.length, nb = b.fellBack ? 0 : b.themed.length;
    r.push(`${na}→${nb}`);
    if (th && na >= 3 && nb < 3) newGrey.push(`${dep}|${STL[st]}|${th}（${na}→${nb}）`);
    if (!th) {
      b.base.forEach((x) => seenEver.add(x.id)); a.base.forEach((x) => seenEverBefore.add(x.id));
    }
  }
  const probe = B.themedCandidates(D, st, null, dep, hub, false, null).unit || { tier: 'asis', n: 0, strict: 0, noSpot: 0 };
  tiers[probe.tier]++;
  r.push(probe.tier);
  if (probe.tier === 'asis') (probe.n >= 10 ? excBy : excLow).push(`${dep}|${STL[st]}（候補 ${probe.n}・地域だけ ${probe.strict}・迷うも入れて ${probe.noSpot ?? probe.strict}）`);
  if (probe.tier === 'unsure') unsureCombos.push(`${dep}|${STL[st]}（地域だけ ${probe.strict}・迷うも入れて ${probe.noSpot}）`);
  rows.push(r);
}
fs.writeFileSync(`${OUT}/件数表.tsv`, ['出発地\t泊数\t' + TH.map((t) => `${t || 'こだわらない'}(前→後)`).join('\t') + '\t段', ...rows.map((r) => r.join('\t'))].join('\n') + '\n');
fs.writeFileSync(`${OUT}/例外の組.txt`, [`地域だけ（段 strict）${tiers.strict} 組・迷うも入れた（段 unsure）${tiers.unsure} 組・今のまま（段 asis＝例外）${tiers.asis} 組（出発地 ${DEPARTURES.length} × 泊数 3 = ${DEPARTURES.length * 3}）`, '', `■ 今のまま（例外）の組 その1: 絞ると 10 件未満になる組（もともとは 10 件以上）${excBy.length} 組`, ...excBy, '', `■ 今のまま（例外）の組 その2: もともと候補が 10 件未満の組（絞る前から足りない）${excLow.length} 組`, ...excLow, '', '■ 迷うも入れた組', ...unsureCombos, '', '■ 新しく3件未満（画面で灰色）になるテーマ', ...newGrey].join('\n') + '\n');
console.log(`組 ${DEPARTURES.length * 3}・地域だけ ${tiers.strict}・迷うも入れた ${tiers.unsure}・今のまま（例外）${tiers.asis}・新しく灰色 ${newGrey.length}`);
console.log(`どこかの組の「こだわらない」に入る旅先: 前 ${seenEverBefore.size} → 後 ${seenEver.size}`);

// ── 日帰りの5都市で出る旅先の例 10 件ずつ（種を変えて10回引いた1枚目。重複は飛ばして10件になるまで） ──
const out5 = [];
for (const dep of ['東京', '大阪', '高松', '札幌', '那覇']) {
  const pool = (cs, seed) => G.buildPool(D, { departure: dep, stayType: 'daytrip', rng: (() => { let a = seed; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; })() });
  const ex = []; const seen = new Set();
  for (let s = 1; s < 400 && ex.length < 10; s++) { const c = pool(null, s * 104729)[0]; if (c && !seen.has(c.id)) { seen.add(c.id); ex.push(`${c.displayName || c.name}（${c.prefecture}・${c.travelTimeMinutes}分）`); } }
  const n = G.buildPool(D, { departure: dep, stayType: 'daytrip', rng: () => 0.5 }).length;
  out5.push(`${dep}（日帰りの候補 ${n}）: ${ex.join('／')}`);
}
fs.writeFileSync(`${OUT}/日帰り5都市の例.txt`, out5.join('\n') + '\n');
console.log(out5.join('\n'));
