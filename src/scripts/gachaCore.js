// 旅先ガチャの共通処理（ブラウザのトップページと、月曜の X 投稿用の node スクリプト scripts/gachaPick.mjs が同じ物を使う）。
// 2026-12-08。選び方そのものは selectionEngine.js の buildShuffledPool（今までと同じ）。ここは「1件引く」「所要時間の表示」「共有 URL」だけ。
import { buildShuffledPool } from './selectionEngine.js';
import { DEPARTURE_CITY_INFO } from './dokoikoConstants.js';

export const SITE = 'https://tabidokoiko.com';
export const STAY_LABEL = { daytrip: '日帰り', '1night': '1泊', '2night': '2泊以上' };

/** 種から 0 以上 1 未満の乱数を返す関数を作る（mulberry32）。同じ種なら同じ並びになる。 */
export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** 文字列（日付など）から 32 ビットの種を作る（FNV-1a）。 */
export function seedFromString(s) {
  let h = 0x811C9DC5;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h >>> 0;
}

/** 「約1時間55分」「約3時間」。700 分以上・0 は null（今までと同じ）。 */
export function formatTime(minutes) {
  if (!minutes || minutes >= 700) return null;
  if (minutes < 60) return `約${minutes}分`;
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return m > 0 ? `約${h}時間${m}分` : `約${h}時間`;
}

/** 結果に出す所要時間。保存された値は「約1時間55分」、丸めた既定値（60/180/360 分など）は「目安 約3時間」。 */
export function travelLabel(minutes, rounded) {
  const t = formatTime(minutes);
  if (!t) return null;
  return rounded ? `目安 ${t}` : t;
}

/** 所要時間を、大きく見せる本体（「2時間10分」）と、丸め値かどうかに分ける。表示できない値は null。 */
export function travelParts(minutes, rounded) {
  const t = formatTime(minutes);
  if (!t) return null;
  return { main: t.replace(/^約/, ''), approx: !!rounded };
}

/** 県名の透かし用の短い形（山梨県 → 山梨・東京都 → 東京・京都府 → 京都。北海道はそのまま）。 */
export function prefShort(pref) {
  return String(pref || '').replace(/[都府県]$/, '');
}

/** 出発地に対応するハブのページ ID。出発地そのものがハブならその ID、違えば最寄りハブの ID。無ければ null。 */
export function hubIdFor(departure, hubCities) {
  const byName = new Map(hubCities.map(h => [h.name, h.id]));
  if (byName.has(departure)) return byName.get(departure);
  const near = DEPARTURE_CITY_INFO[departure]?.nearestHub;
  return near && byName.has(near) ? byName.get(near) : null;
}

/** 旅先の並び（引く順）。条件は今のトップと同じ。rng を渡すと再現できる。 */
export function buildPool(destinations, { departure, stayType = '1night', theme = null, rng = Math.random }) {
  const hub = DEPARTURE_CITY_INFO[departure]?.nearestHub ?? null;
  return buildShuffledPool(destinations, stayType, theme, departure, hub, false, null, rng);
}

/** 共有 URL。旅先ページの既存 OGP（その旅先の写真・題名）をそのまま使う。canonical は旅先ページのまま変わらない。
 *  2026-12-14: 泊数（stayType）を渡したときだけ末尾に &nights= を足す（受け取った人の「自分も引いてみる」で同じ泊数を入れるため）。
 *  今までの形 ?from=…&via=gacha は先頭にそのまま残る。月曜の X 投稿（scripts/gachaPick.mjs）は泊数を渡さないので今までと同じ。 */
export function shareUrl(destId, departure, stayType) {
  const base = `${SITE}/destinations/${destId}/?from=${encodeURIComponent(departure)}&via=gacha`;
  return stayType && STAY_LABEL[stayType] ? `${base}&nights=${stayType}` : base;
}

/** 1件引く。pool の先頭から poolIndex 番目（今まで通り「引き直し」は次の候補へ進む）。 */
export function pick(pool, poolIndex = 0) {
  const d = pool[poolIndex] ?? null;
  if (!d) return null;
  return {
    id: d.id,
    name: d.displayName || d.name,
    prefecture: d.prefecture || '',
    travelTimeMinutes: d.travelTimeMinutes,
    travelTimeRounded: !!d.travelTimeRounded,
    dest: d,
  };
}
