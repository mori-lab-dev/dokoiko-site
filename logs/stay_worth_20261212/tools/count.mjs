// 泊まりのガチャ（案5＋重み2倍・2026-12-12 本人の決定）の件数表と、外れる旅先の一覧（読むだけ）
// 前＝今の main の選び方、後＝この作業コピーの選び方。どちらも本物の関数（themedCandidates・buildShuffledPool）を呼ぶ
// 使い方: node count.mjs <前の作業コピー> <後の作業コピー> <出力フォルダ> <宿のカードを数える dist のある作業コピー> <28日の検索の表 csv>
import fs from 'fs';
const [WA, WB, OUT, WD, GSC] = process.argv.slice(2);
const A = await import(`${WA}/src/scripts/selectionEngine.js`);
const B = await import(`${WB}/src/scripts/selectionEngine.js`);
const { DEPARTURES, DEPARTURE_CITY_INFO } = await import(`${WB}/src/scripts/dokoikoConstants.js`);
const D = JSON.parse(fs.readFileSync(`${WB}/src/data/destinations.json`, 'utf8'));
const byId = Object.fromEntries(D.map((d) => [d.id, d]));
const TH = ['', '温泉', '絶景', '海', '街歩き', 'グルメ', '車なしで行ける', '歴史'];
const ST = ['daytrip', '1night', '2night'];
fs.mkdirSync(OUT, { recursive: true });

function mulberry(a) { return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

const rows = [];
const before = { '1night': new Set(), '2night': new Set() }, after = { '1night': new Set(), '2night': new Set() };
const removedIn = {};   // id -> [出発地|泊数]
const kept = [];        // 外さなかった組（10件未満になるため）
let daytripSame = true;
const share = {};
for (const dep of DEPARTURES) for (const st of ST) {
  const hub = DEPARTURE_CITY_INFO[dep]?.nearestHub ?? null;
  const r = [dep, st, A.minTravelMinutes(st, dep)];
  for (const th of TH) {
    const a = A.themedCandidates(D, st, th || null, dep, hub, false, null);
    const b = B.themedCandidates(D, st, th || null, dep, hub, false, null);
    const na = a.fellBack ? 0 : a.themed.length, nb = b.fellBack ? 0 : b.themed.length;
    r.push(`${na}→${nb}`);
    if (!th) {
      if (st === 'daytrip') { if (a.base.map((x) => x.id).join() !== b.base.map((x) => x.id).join()) daytripSame = false; continue; }
      a.base.forEach((x) => before[st].add(x.id)); b.base.forEach((x) => after[st].add(x.id));
      const bs = new Set(b.base.map((x) => x.id));
      const gone = a.base.filter((x) => !bs.has(x.id));
      gone.forEach((x) => (removedIn[x.id] ||= []).push(`${dep}|${st}`));
      if (!gone.length && a.base.some((x) => B.isWeakForStay(x))) kept.push(`${dep}|${st}（${a.base.length}件・外すと ${a.base.filter((x) => !B.isWeakForStay(x)).length}）`);
    }
  }
  rows.push(r);
  if (st !== 'daytrip') {   // 1枚目に泊まる手がかりのある旅先が出る割合（400回）
    let ha = 0, hb = 0; const N = 400;
    for (let s = 1; s <= N; s++) {
      const pa = A.buildShuffledPool(D, st, null, dep, hub, false, null, mulberry(s * 7919));
      const pb = B.buildShuffledPool(D, st, null, dep, hub, false, null, mulberry(s * 7919));
      if (pa[0] && B.stayReason(pa[0])) ha++;
      if (pb[0] && B.stayReason(pb[0])) hb++;
    }
    share[`${dep}|${st}`] = [ha / N, hb / N];
  }
}
fs.writeFileSync(`${OUT}/件数表.tsv`, ['出発地\t泊数\t下限(分)\t' + TH.map((t) => `${t || 'こだわらない'}(前→後)`).join('\t'), ...rows.map((r) => r.join('\t'))].join('\n') + '\n');

// ── 外れる旅先（前は1泊か2泊の候補に入っていて、後はどの出発地の候補にも入らない／一部の出発地で外れる） ──
const gsc = {};
if (GSC && fs.existsSync(GSC)) for (const line of fs.readFileSync(GSC, 'utf8').split('\n').slice(1)) {
  const c = line.split(','); const m = (c[0] || '').match(/\/destinations\/([^/]+)\//);
  if (m) gsc[decodeURIComponent(m[1])] = +c[2] || 0;
}
const cardsOf = (id) => {
  const f = `${WD}/dist/destinations/${id}/index.html`;
  if (!fs.existsSync(f)) return null;
  const h = fs.readFileSync(f, 'utf8'); const b = h.slice(h.indexOf('<body'));
  return (b.match(/class="hotel-card[ "]/g) || []).length;
};
const ids = Object.keys(removedIn);
const cardCounts = ids.map(cardsOf).filter((x) => x != null).sort((a, b) => a - b);
const allCards = D.map((d) => cardsOf(d.id)).filter((x) => x != null).sort((a, b) => a - b);
const q = (arr, p) => arr[Math.min(arr.length - 1, Math.floor(p * arr.length))];
const CARD_MANY = q(allCards, 0.9);   // 全旅先の上位1割の枚数以上を「多い」
const list = ids.map((id) => {
  const d = byId[id]; const chips = d.reasonChips || []; const cards = cardsOf(id);
  const marks = [];
  // 宿のカードの枚数は 7（現地と拠点の両方）が 1091 旅先・5 が 196・0 が 23 で、宿の枠の数を表すだけ。外れる旅先はほぼ全部 7 なので、印にしない（列には残す）
  const other = [];
  if (chips.includes('ゆっくり滞在')) other.push('タグ「ゆっくり滞在」');
  // タグ「1泊がおすすめ」は stayAllowed から機械で付いたもの（1泊の候補の9割）なので印にしない
  if (d.stayBias === 'destination' || d.stayBias === 'hub') other.push(`stayBias=${d.stayBias}`);
  if ((d.stayAllowed || []).includes('2night')) other.push('stayAllowed に2泊');
  if (other.length) marks.push('泊まりの手がかり: ' + other.join('・'));
  if ((gsc[id] ?? 0) >= 10) marks.push(`検索の表示 ${gsc[id]}回（28日）`);
  const nm = (d.name || '').match(/温泉|島|高原/g);
  if (nm) marks.push(`名前に「${[...new Set(nm)].join('・')}」`);
  const fullyGone = !after['1night'].has(id) && !after['2night'].has(id);
  return { id, name: d.name, pref: d.prefecture, destType: d.destType, stayAllowed: d.stayAllowed, stayRecommendation: d.stayRecommendation, cards, gsc28: gsc[id] ?? 0, removedIn: removedIn[id], fullyGone, marks };
}).sort((a, b) => b.marks.length - a.marks.length || b.gsc28 - a.gsc28 || a.id.localeCompare(b.id));
fs.writeFileSync(`${OUT}/外れる旅先.json`, JSON.stringify(list, null, 1));
fs.writeFileSync(`${OUT}/外れる旅先.tsv`, ['id\t旅先\t県\tdestType\tstayAllowed\tstayRecommendation\t宿のカード\t検索の表示(28日)\t外れる組の数\tどこにも出なくなる\t印', ...list.map((x) => [x.id, x.name, x.pref, x.destType, (x.stayAllowed || []).join(','), x.stayRecommendation, x.cards, x.gsc28, x.removedIn.length, x.fullyGone ? 'はい' : 'いいえ', x.marks.join('／')].join('\t'))].join('\n') + '\n');

// ── まとめ ──
const sum = (st, i) => rows.filter((r) => r[1] === st).reduce((s, r) => [s[0] + +r[3 + i].split('→')[0], s[1] + +r[3 + i].split('→')[1]], [0, 0]);
const low10 = rows.filter((r) => r[1] !== 'daytrip' && +r[3].split('→')[1] < 10).map((r) => `${r[0]}|${r[1]}=${r[3]}`);
const newGray = rows.filter((r) => r[1] !== 'daytrip').flatMap((r) => TH.slice(1).map((t, i) => [r, t, r[4 + i]]).filter(([, , v]) => +v.split('→')[0] >= 3 && +v.split('→')[1] < 3).map(([r, t, v]) => `${r[0]}|${r[1]}|${t}=${v}`));
const med = (a) => a.sort((x, y) => x - y)[Math.floor(a.length / 2)];
const sh = (st) => { const v = Object.entries(share).filter(([k]) => k.endsWith(st)).map(([, x]) => x); return [med(v.map((x) => x[0])), med(v.map((x) => x[1]))]; };
const out = {
  daytripSame, sum1: sum('1night', 0), sum2: sum('2night', 0), low10, newGray, kept,
  pool1: [before['1night'].size, after['1night'].size], pool2: [before['2night'].size, after['2night'].size],
  removed: list.length, fullyGone: list.filter((x) => x.fullyGone).length, marked: list.filter((x) => x.marks.length).length, CARD_MANY,
  share1: sh('1night'), share2: sh('2night'),
  share5: Object.fromEntries(['東京', '大阪', '高松', '札幌', '那覇'].map((d) => [d, share[`${d}|1night`]])),
  five: Object.fromEntries(['東京', '大阪', '高松', '札幌', '那覇'].flatMap((d) => ['1night', '2night'].map((st) => [`${d}|${st}`, rows.find((r) => r[0] === d && r[1] === st)[3]]))),
};
fs.writeFileSync(`${OUT}/まとめ.json`, JSON.stringify(out, null, 1));
console.log(JSON.stringify(out, null, 1));
