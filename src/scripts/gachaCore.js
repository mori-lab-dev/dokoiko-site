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

/** 結果に出す所要時間。保存された値は「約1時間55分」。丸めた既定値（保存値が無く 60/180/360 分などに落ちた値・札幌の直線距離の推定値）は出さない（null）。
 *  2026-12-15 本人の判断: 決め打ちの値は出さない（700分以上・0分と同じ扱い）。 */
export function travelLabel(minutes, rounded) {
  if (rounded) return null;
  return formatTime(minutes);
}

/** 所要時間を、大きく見せる本体（「2時間10分」）に。表示できない値（700分以上・0分）と、丸めた既定値は null（2026-12-15）。表示は必ず「の目安」を付ける。 */
export function travelParts(minutes, rounded) {
  if (rounded) return null;
  const t = formatTime(minutes);
  if (!t) return null;
  return { main: t.replace(/^約/, ''), approx: false };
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

// ───────── 駅の行先表示（デザイン案B・2026-12-15 本人の決定）の旅先名の大きさ ─────────
// トップの板・シェア画像の両方がここを使う（確かめの道具もここを呼ぶ）。

/** 名前の幅を全角1文字＝1で数える（半角の英数字・記号・半角カナは 0.55）。 */
export function nameUnits(s) {
  let u = 0;
  for (const ch of String(s || '')) u += /[\x20-\x7E｡-ﾟ]/.test(ch) ? 0.55 : 1;
  return u;
}

/** トップの板: 1行に並べる字数（この字数で板の幅いっぱい）。7字分までは1行、それより長ければ2行に分ける。短い名前は4字分を下限にして大きくなりすぎないようにする。 */
export const BOARD_ONE_LINE_MAX = 7;
export function boardPerLine(name) {
  const u = nameUnits(name);
  if (u <= BOARD_ONE_LINE_MAX) return Math.max(u, 4);
  // 2行のとき、行頭に置けない字（・」）や行末に置けない字（「（）を含む名前は、折り返しの位置がずれて3行になることがあるので1字分ゆとりを持たせる
  return Math.ceil(u / 2) + (/[・「」『』（）、。ー]/.test(String(name)) ? 1 : 0);
}

/**
 * シェア画像: 旅先名を枠（幅 maxW・高さ maxH）に収める大きさと行（1行か2行）を決める。
 * measure(text, size) は、その大きさで描いたときの幅を返す関数（canvas の measureText を渡す）。
 * 1行で maxSize〜minOne の大きさに収まればそれ。収まらなければ2行（区切りは真ん中に近い「・」・空白の後、無ければ真ん中）で、2行が収まる大きさ。
 */
export function fitShareName(name, measure, { maxW, maxH, maxSize = 190, minOne = 96, lineHeight = 1.05, step = 4, minSize = 40 } = {}) {
  const s = String(name || '');
  for (let size = maxSize; size >= minOne; size -= step) {
    if (measure(s, size) <= maxW && size * lineHeight <= maxH) return { size, lines: [s] };
  }
  const chars = [...s];
  const mid = Math.ceil(chars.length / 2);
  let cut = mid;
  for (let d = 0; d <= 3; d++) {
    for (const k of [mid + d, mid - d]) {
      if (k > 0 && k < chars.length && /[・\s　]/.test(chars[k - 1])) { cut = k; d = 99; break; }
    }
  }
  // 行末に開き括弧、行頭に閉じ括弧・中黒・長音・小さい字が来ないようにずらす
  if (/[「『（]/.test(chars[cut - 1] || '') && cut > 1) cut -= 1;
  while (cut < chars.length - 1 && /[」』）・、。ーァィゥェォッャュョヮぁぃぅぇぉっゃゅょ]/.test(chars[cut])) cut += 1;
  const lines = [chars.slice(0, cut).join('').trim(), chars.slice(cut).join('').trim()].filter(Boolean);
  let size = Math.min(maxSize, Math.floor(maxH / (lineHeight * lines.length)));
  while (size > minSize && lines.some((l) => measure(l, size) > maxW)) size -= step;
  return { size, lines };
}
