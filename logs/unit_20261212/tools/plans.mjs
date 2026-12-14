// 旅先の単位の案の件数（読むだけ・2026-12-12）。候補は本物の themedCandidates（今の main と、案5 の作業コピーの両方）
// 使い方: node plans.mjs <main> <案5 の作業コピー> <cls.json> <出力フォルダ> <28日の検索 csv>
import fs from 'fs';
const [WA, WB, CLS, OUT, GSC] = process.argv.slice(2);
const A = await import(`${WA}/src/scripts/selectionEngine.js`);
const B = await import(`${WB}/src/scripts/selectionEngine.js`);
const { DEPARTURES, DEPARTURE_CITY_INFO } = await import(`${WB}/src/scripts/dokoikoConstants.js`);
const D = JSON.parse(fs.readFileSync(`${WB}/src/data/destinations.json`, 'utf8'));
const cls = Object.fromEntries(JSON.parse(fs.readFileSync(CLS, 'utf8')).map((r) => [r.id, r]));
const TH = ['', '温泉', '絶景', '海', '街歩き', 'グルメ', '車なしで行ける', '歴史'];
const ST = ['daytrip', '1night', '2night'];
const isRegion = (id, keepUnsure) => cls[id].cls === '地域' || (keepUnsure && cls[id].cls === '迷う');
// 案: 名前 → (泊数, id) => 残すか
const PLANS = {
  '今': () => true,
  '案1（迷うは残す）': (st, id) => isRegion(id, true),
  '案1（迷うも外す）': (st, id) => isRegion(id, false),
  '案2（迷うは残す）': (st, id) => st === 'daytrip' || isRegion(id, true),
  '案2（迷うも外す）': (st, id) => st === 'daytrip' || isRegion(id, false),
};
const res = {};
for (const [eng, E] of [['今の選び方', A], ['案5 のあと', B]]) {
  res[eng] = {};
  for (const [pn, f] of Object.entries(PLANS)) {
    const agg = { sum: {}, low10: [], low3: 0, low3new: 0, low3ex: [] };
    for (const st of ST) agg.sum[st] = 0;
    for (const dep of DEPARTURES) for (const st of ST) {
      const hub = DEPARTURE_CITY_INFO[dep]?.nearestHub ?? null;
      for (const th of TH) {
        const c = E.themedCandidates(D, st, th || null, dep, hub, false, null);
        const pool = c.fellBack ? [] : c.themed;
        const n0 = pool.length, n = pool.filter((d) => f(st, d.id)).length;
        if (!th) { agg.sum[st] += n; if (n < 10 && n0 >= 10) agg.low10.push(`${dep}|${st}=${n0}→${n}`); }
        else if (n < 3) { agg.low3++; if (n0 >= 3) { agg.low3new++; if (agg.low3ex.length < 8) agg.low3ex.push(`${dep}|${st}|${th}=${n0}→${n}`); } }
      }
    }
    agg.low10n = agg.low10.length; agg.low10 = agg.low10.slice(0, 12);
    res[eng][pn] = agg;
  }
}
// スポット（と迷う）の近くの地域（15km 以内・座標）。prefecture 欄が1県でも重なるものを先に
const hav = (a, b) => { const R = 6371, r = Math.PI / 180; const x = Math.sin((b.lat - a.lat) * r / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin((b.lng - a.lng) * r / 2) ** 2; return 2 * R * Math.asin(Math.sqrt(x)); };
const pp = (p) => String(p || '').split(/[・、,\/／]/).map((x) => x.trim()).filter(Boolean);
const regions = D.filter((d) => cls[d.id].cls === '地域' && typeof d.lat === 'number');
const gsc = {};
for (const line of fs.readFileSync(GSC, 'utf8').split('\n').slice(1)) { const c = line.split(','); const m = (c[0] || '').match(/\/destinations\/([^/]+)\//); if (m) gsc[decodeURIComponent(m[1])] = +c[2] || 0; }
const near = D.filter((d) => cls[d.id].cls !== '地域').map((d) => {
  const cand = typeof d.lat === 'number' ? regions.map((r) => ({ r, km: hav(d, r), same: pp(r.prefecture).some((x) => pp(d.prefecture).includes(x)) })).filter((x) => x.km <= 15).sort((a, b) => (b.same - a.same) || a.km - b.km) : [];
  return { id: d.id, name: d.name, pref: d.prefecture, cls: cls[d.id].cls, why: cls[d.id].why.join('・'), gsc28: gsc[d.id] ?? 0,
    near: cand.slice(0, 3).map((x) => `${x.r.name}（${x.km.toFixed(1)}km${x.same ? '' : '・別の県'}）`), nearSamePref: cand.filter((x) => x.same).length };
});
// 案5 との重なり: 案5 で外れる旅先（泊まり）のうち、スポット・迷う
const removed5 = new Set(JSON.parse(fs.readFileSync(`${WB}/logs/stay_worth_20261212/外れる旅先.json`, 'utf8')).map((x) => x.id));
const overlap = { スポット: 0, 迷う: 0, 地域: 0 };
for (const id of removed5) overlap[cls[id].cls]++;
const spotInPool = { daytrip: new Set(), '1night': new Set(), '2night': new Set() };
for (const dep of DEPARTURES) for (const st of ST) {
  const hub = DEPARTURE_CITY_INFO[dep]?.nearestHub ?? null;
  B.themedCandidates(D, st, null, dep, hub, false, null).base.forEach((d) => { if (cls[d.id].cls === 'スポット') spotInPool[st].add(d.id); });
}
fs.mkdirSync(OUT, { recursive: true });
fs.writeFileSync(`${OUT}/plans.json`, JSON.stringify({ res, overlap, spotInPool: Object.fromEntries(Object.entries(spotInPool).map(([k, v]) => [k, v.size])) }, null, 1));
fs.writeFileSync(`${OUT}/スポットと近くの地域.tsv`, ['id\t旅先\t県\t分け方\t理由\t検索の表示(28日)\t15km以内の同じ県の地域の数\t近くの地域（近い順・3つまで）', ...near.sort((a, b) => b.gsc28 - a.gsc28 || (a.cls > b.cls ? 1 : -1)).map((x) => [x.id, x.name, x.pref, x.cls, x.why, x.gsc28, x.nearSamePref, x.near.join('・')].join('\t'))].join('\n') + '\n');
const sp = near.filter((x) => x.cls === 'スポット');
console.log('スポット', sp.length, '・15km 以内に同じ県の地域あり', sp.filter((x) => x.nearSamePref).length, '・迷う', near.length - sp.length, '・迷うで近くに地域あり', near.filter((x) => x.cls === '迷う' && x.nearSamePref).length);
console.log('検索の表示 28日10回以上のスポット・迷う:', near.filter((x) => x.gsc28 >= 10).map((x) => `${x.name}(${x.cls})${x.gsc28}`).join('・'));
console.log('検索の表示があるスポット・迷う（1回以上）:', near.filter((x) => x.gsc28 >= 1).length, '・合計', near.reduce((s, x) => s + x.gsc28, 0));
console.log('剣山:', JSON.stringify(near.find((x) => x.id === 'tsurugi-san')));
console.log('案5 で外れる231 の分け方', overlap, '・案5 のあとの候補に入るスポット', JSON.stringify(Object.fromEntries(Object.entries(spotInPool).map(([k, v]) => [k, v.size]))));
for (const [eng, r] of Object.entries(res)) for (const [pn, a] of Object.entries(r)) console.log(`${eng} ${pn}: 合計 日帰り ${a.sum.daytrip}・1泊 ${a.sum['1night']}・2泊 ${a.sum['2night']}｜10件未満の組 ${a.low10n} ${a.low10.slice(0, 8).join(' ')}｜3件未満のテーマ ${a.low3}（新たに ${a.low3new}）${a.low3ex.slice(0, 5).join(' ')}`);
