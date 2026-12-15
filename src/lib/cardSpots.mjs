// 結果カード・シェア画像・月曜のカードの「見どころ：A・B・C」に出す名前を選ぶ（2026-12-16・本人の依頼 A）。データは変えない。
// 出すのは、その旅先ページに載っているスポット（見どころ）の名前だけ。「近くの見どころ」（別の旅先）は使わない。
// 名前の出どころ（旅先ページと同じ順・同じ名前）: 記事の節（article.sections の title。「名前｜小見出し」の形は「｜」の前）。記事が無いページは dest.spots の name。
//   記事が groups（統合したページ）のページは、出さない（見どころの単位が別の旅先ページなので）。
// 外す名前（名前の語で判定。スポットの種類の欄はデータに無い）: 道の駅・観光案内所・ビジターセンター・駐車場・駅・バスターミナル・港の乗り場・売店・食堂や店・宿の名前・食べ物や買い物・散策や景色の言葉だけの名前
// 残す名前: 寺社・城・町並み・温泉街・滝・湖・展望地・海岸・庭園・美術館・博物館など、着いて見て回る所（上の外す語に当たらないもの）

const NOT_VIEWING = [
  ['道の駅', /道の駅/],
  ['観光案内所・ビジターセンター', /(案内所|ビジターセンター|インフォメーション|観光センター)/],
  ['駐車場', /(駐車場|パーキング)/],
  ['駅・バスターミナル・空港', /(駅$|駅前|ターミナル|バス停|空港|バスセンター)/],
  ['港の乗り場・フェリー', /(乗り場|乗場|フェリー|桟橋|渡船|船着)/],
  ['売店・店・食堂・カフェ', /(売店|店$|ショップ|ストア|食堂|レストラン|カフェ|喫茶|キッチン|ベーカリー|パン屋|屋$|ランチ|直売所|物産|土産|マルシェ)/],
  ['宿', /(旅館|ホテル|ロッジ|民宿|の宿|宿泊|ゲストハウス|ペンション|コテージ|キャンプ場|オーベルジュ)/],
  ['食べ物・買い物', /(料理|グルメ|焼きそば|そば$|蕎麦|うどん|ラーメン|餃子|寿司|丼|カレー|活造り|試飲|ワインショップ|うなぎ|ソース|名物|スイーツ|ジェラート|ケーキ|食べ歩き|グルメ|牛$|地酒|酒造めぐり|味噌$)/],
  ['散策・景色・体験の言葉だけ', /(散策|散歩|景色|ドライブ|体験|ツアー$|めぐり$|巡り$|ハイキングコース|絶景$)/],
];

/** 見どころに出さない理由（出してよければ null）。 */
export function notViewingReason(name) {
  const n = String(name || '').trim();
  if (!n) return '空';
  for (const [label, re] of NOT_VIEWING) if (re.test(n)) return label;
  return null;
}

/** そのページに載っている見どころの名前（旅先ページと同じ順・同じ字）。記事の節 → dest.spots。groups の記事は null。 */
export function pageSpotNames(dest, article) {
  if (article && Array.isArray(article.groups) && article.groups.length) return null;
  if (article && Array.isArray(article.sections) && article.sections.length) {
    return article.sections.map((s) => String(s.title || s.heading || '').split('｜')[0].trim()).filter(Boolean);
  }
  return (dest.spots || []).map((s) => (typeof s === 'string' ? s : s?.name)).filter(Boolean);
}

/** 出す名前（上から。最大 max）と、外した名前（理由つき）。 */
export function spotNamesFor(dest, article, max = 6) {
  const all = pageSpotNames(dest, article);
  if (all === null) return { names: [], dropped: [], note: '統合したページ（groups）' };
  const names = [], dropped = [], seen = new Set();
  for (const n of all) {
    const why = notViewingReason(n);
    if (why) { dropped.push({ name: n, why }); continue; }
    if (seen.has(n)) continue;
    seen.add(n); if (names.length < max) names.push(n);
  }
  return { names, dropped, note: '' };
}

/** 結果カードの1行に入る名前。文字数の予算（「見どころ：」を除く）に入る範囲で、上から最大3つ。入らない名前は飛ばす。 */
export const CARD_BUDGET = 28;
export function cardLine(names, budget = CARD_BUDGET) {
  const out = []; let len = 0;
  for (const n of names) {
    const add = n.length + (out.length ? 1 : 0);
    if (len + add > budget) continue;
    out.push(n); len += add;
    if (out.length === 3) break;
  }
  return out;
}
