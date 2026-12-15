import { calculateTravelTimeDetail, calculateDistanceStars, haversineKm } from './distanceCalculator.js';
import { SPOT_IDS, UNSURE_IDS, LEGACY_SPOT_IDS } from '../lib/destUnit.mjs';   // 2026-12-12: スポット（1か所）の旅先の表（scripts/buildDestUnit.py で作る・データは変えない）

function isValidOnsen(dest) {
  return (dest.onsenLevel ?? 0) >= 2;
}

function matchTheme(dest, theme) {
  if (!theme) return true;
  if (theme === '温泉') return isValidOnsen(dest);
  if (theme === '海' && (dest.isIsland || dest.destType === 'island')) return true;
  // 2026-12-11: 「車なしで行ける」は requiresCar（車が要る）でない旅先（buildShuffledPool の excludeCar と同じ根拠）
  if (theme === '車なしで行ける') return !dest.requiresCar;

  const aliases = THEME_TAG_ALIASES[theme] ?? [theme];
  const primaryTags   = dest.primary   ?? [];
  const secondaryTags = dest.secondary ?? [];
  const legacyTags    = (primaryTags.length === 0 && secondaryTags.length === 0)
    ? (dest.tags ?? [])
    : [];

  return [...primaryTags, ...secondaryTags, ...legacyTags].some(t => aliases.includes(t));
}

const THEME_TAG_ALIASES = {
  '絶景':   ['絶景', '自然', '山', '渓谷', '富士山', '高原', '湖', '火山', 'アルプス', '秘境', '滝', '高山'],
  '海':     ['海', '海の幸', '離島', 'ダイビング', '港町', 'リゾート'],
  '街歩き': ['街歩き', '歴史', '城下町', '宿場町', '古都', '寺社', '城', '文化', '武家屋敷', '世界遺産'],
  'グルメ': ['グルメ', '海の幸', '食文化', '食'],
  '歴史':   ['歴史', '城', '城下町', '古い町並み', '宿場町', '武家屋敷'],   // 2026-12-11 追加（止まる⑮の調べの別名表）
  '春':     ['春', '桜', '花見', '梅'],
  '夏':     ['夏', '海水浴', 'サーフィン', '海開き', 'ひまわり'],
  '秋':     ['秋', '紅葉', 'もみじ', 'コスモス'],
  '冬':     ['冬', '雪', 'スキー', 'スノー', 'イルミネーション'],
};

const PREF_CAPITALS = new Set([
  '札幌', '青森', '盛岡', '仙台', '秋田', '山形', '福島',
  '水戸', '宇都宮', '前橋', '東京', '横浜', '新潟',
  '富山', '金沢', '福井', '甲府', '長野', '岐阜', '静岡',
  '名古屋', '津', '大津', '京都', '大阪', '神戸', '奈良',
  '和歌山', '鳥取', '松江', '岡山', '広島', '山口',
  '徳島', '高松', '松山', '高知',
  '福岡', '佐賀', '長崎', '熊本', '大分', '宮崎', '鹿児島', '那覇',
]);

const DEPARTURE_ALIASES = {
  '福岡': ['博多'],
};

const DEPARTURE_PREFECTURE = {
  '札幌': '北海道', '函館': '北海道', '旭川': '北海道',
  '青森': '青森県', '仙台': '宮城',   '盛岡': '岩手',
  '東京': '東京',   '横浜': '神奈川', '千葉': '千葉', '大宮': '埼玉', '宇都宮': '栃木',
  '新潟': '新潟県',
  '長野': '長野',   '静岡': '静岡',   '名古屋': '愛知', '金沢': '石川', '富山': '富山',
  '大阪': '大阪',   '京都': '京都',   '神戸': '兵庫', '奈良': '奈良',
  '広島': '広島',   '岡山': '岡山',   '松江': '島根',
  '高松': '香川',   '松山': '愛媛',   '高知': '高知', '徳島': '徳島',
  '福岡': '福岡',   '熊本': '熊本',   '鹿児島': '鹿児島', '長崎': '長崎', '宮崎': '宮崎',
  '那覇': '沖縄県',
};

const DESTINATION_PREFECTURE_MAP = {
  'matsushima': '宮城',
  'onomichi':   '広島',
  'otaru':      '北海道',
};

function isSameCity(destination, departure) {
  if (destination.name === departure) return true;
  const departureAliases = DEPARTURE_ALIASES[departure] ?? [];
  if (departureAliases.includes(destination.name)) return true;
  const destAliases = destination.aliases ?? [];
  if (destAliases.includes(departure)) return true;
  return false;
}

function isSamePrefectureOvernight(destination, departure, stayType) {
  if (stayType === 'daytrip') return false;
  if (destination.isIsland || destination.destType === 'island') return false;
  const destPref = DESTINATION_PREFECTURE_MAP[destination.id];
  if (!destPref) return false;
  return destPref === DEPARTURE_PREFECTURE[departure];
}

const DEST_TYPE_BOOST = {
  onsen:     1.5,
  island:    1.3,
  mountain:  1.2,
  remote:    1.2,
  city:      1.0,
  sight:     0.9,
  peninsula: 1.0,
  hidden:    1.1,
  view:      1.0,
  weird:     0.9,
  ruins:     0.9,
  portTown:  1.1,
  railway:   0.9,
};

const THEME_DECAY = {
  '温泉':   220,
  '絶景':   250,
  '海':     200,
  '街歩き': 130,
  'グルメ': 150,
};

function travelTimeScore(minutes, theme = null) {
  if (minutes == null) return 1;
  const decay = THEME_DECAY[theme] ?? 180;
  return Math.exp(-minutes / decay);
}

// 2026-12-12（本人の決定）: 泊まり（1泊・2泊）のガチャで「泊まる理由」のある旅先を優先する。日帰りは変えない。データは変えず、規則はこの関数の中で持つ。
// 泊まる手がかり = 宿の例（featured_stay の宿の名前）・温泉地（onsenLevel 2 以上＝テーマ「温泉」と同じ）・離島
export function stayReason(dest) {
  const fs = dest && dest.featured_stay;
  if (fs && typeof fs.name === 'string' && fs.name.trim()) return { kind: 'stay', text: `宿の例：${fs.name.trim()}` };
  if (isValidOnsen(dest)) return { kind: 'onsen', text: '温泉地' };
  if (dest && (dest.isIsland || dest.destType === 'island')) return { kind: 'island', text: '島に泊まる' };
  return null;
}
// 泊まりで出さない旅先: 日帰り向き（stayRecommendation が daytrip）で、泊まる手がかりが1つも無い
export function isWeakForStay(dest) {
  return dest.stayRecommendation === 'daytrip' && !stayReason(dest);
}
export const STAY_REASON_WEIGHT = 2;     // 泊まる手がかりのある旅先の重み（泊まりのときだけ）
export const STAY_FILTER_MIN = 10;       // 外したあと「こだわらない」がこの数より少なくなる組は外さない（重みだけ。今は札幌の1泊）

function getWeight(city, theme, stayType = null) {
  const base = city.weight ?? 1;
  const capW = PREF_CAPITALS.has(city.name) ? 0.6 : 1;
  const dtW  = DEST_TYPE_BOOST[city.destType] ?? 1;
  const ttW  = travelTimeScore(city.travelTimeMinutes, theme);
  const nearCityW = (city.destType === 'city' && (city.travelTimeMinutes ?? 999) < 45 && base < 1.1)
    ? 0.5 : 1;
  let themeW = 1;
  if (theme) {
    themeW = matchTheme(city, theme) ? 3.0 : 0.3;
  }
  const stayW = (stayType && stayType !== 'daytrip' && stayReason(city)) ? STAY_REASON_WEIGHT : 1;
  return base * capW * dtW * ttW * nearCityW * themeW * stayW;
}

function weightedShuffle(arr, theme, departure = '', rng = Math.random, stayType = null) {
  const result = [];
  const pool = arr.map(item => ({ item, w: getWeight(item, theme, stayType) }));
  let lastType = null;
  const typeCounts = {};

  function adjustedW(e) {
    const type = e.item.destType;
    let w = e.w;
    if (lastType != null && type === lastType)   w *= 0.75;
    if ((typeCounts[type] ?? 0) >= 3)            w *= 0.70;
    if (type === 'onsen') {
      if ((typeCounts['onsen'] ?? 0) >= 2)  w *= 0.60;
      if ((typeCounts['onsen'] ?? 0) >= 4)  w *= 0.40;
      if (departure === '札幌' && e.item.region === '北海道') {
        if ((typeCounts['onsen_hokkaido'] ?? 0) >= 2) w *= 0.10;
      }
    }
    return w;
  }

  while (pool.length > 0) {
    const total = pool.reduce((s, e) => s + adjustedW(e), 0);
    let r = rng() * total;
    let idx = pool.length - 1;
    let cumW = 0;
    for (let i = 0; i < pool.length; i++) {
      cumW += adjustedW(pool[i]);
      if (r <= cumW) { idx = i; break; }
    }
    const selected = pool[idx].item;
    lastType = selected.destType;
    typeCounts[lastType] = (typeCounts[lastType] ?? 0) + 1;
    if (departure === '札幌' && selected.destType === 'onsen' && selected.region === '北海道') {
      typeCounts['onsen_hokkaido'] = (typeCounts['onsen_hokkaido'] ?? 0) + 1;
    }
    result.push(selected);
    pool.splice(idx, 1);
  }
  return result;
}

const SAPPORO = [43.0642, 141.3469];

// rng: 0 以上 1 未満の乱数を返す関数。渡さなければ今まで通り Math.random（ブラウザの動きは変わらない）。
// 月曜の X 投稿が日付の種で同じ旅先を再現できるように、外から渡せるようにした（2026-12-08）。
// 2026-12-11: 候補を出す部分（themedCandidates）と並べる部分を分けた。トップのテーマの件数表示も、この同じ関数を呼ぶ（選び方を書き写さない）。
// 戻り値: base＝テーマで絞る前の候補・themed＝テーマに合う候補・fellBack＝テーマが0件で、テーマなしの候補から引く（今までと同じ動き）
// 2026-12-11: 泊数ごとの最低の所要時間（片道・分）。1泊で25分の旅先が出ないように（本人の判断: 全組で「こだわらない」が10件以上残る値）。
// 日帰りは下限なし。1泊＝90分・2泊以上＝180分。足りない組だけ下げる（札幌1泊 75分＝10件・倉敷2泊 160分＝13件・米子2泊 170分＝10件）。
export const MIN_TRAVEL_BY_STAY = { daytrip: 0, '1night': 90, '2night': 180 };
export const MIN_TRAVEL_OVERRIDE = {
  '札幌|1night': 75,
  '倉敷|2night': 160,
  '米子|2night': 170,
};
export function minTravelMinutes(stayType, departure = '') {
  return MIN_TRAVEL_OVERRIDE[`${departure}|${stayType}`] ?? MIN_TRAVEL_BY_STAY[stayType] ?? 0;
}

// minMinutes: 片道の所要時間の下限（分）。渡さなければ minTravelMinutes（泊数と出発地から決まる）。0 で下限なし（12/11 より前と同じ）。
/**
 * 地域だけに絞る（2026-12-15・本人の判断）。pool: 絞る前の候補。
 * tier: 'strict' = 地域だけ（スポットも迷うも外した）／'unsure' = 件数が足りないので、迷うも入れた（スポットは外した）／'asis' = それでも足りないので今のまま（12/12 の規則: 日帰りは絞らない・泊まりは旧スポットを外す）。
 * 件数の数え方は、テーマで絞る前の候補（「こだわらない」）。
 */
export function unitFilter(pool, stayType = '1night') {
  const strict = pool.filter(d => !SPOT_IDS.has(d.id) && !UNSURE_IDS.has(d.id));
  const info = { n: pool.length, strict: strict.length };
  if (strict.length >= STAY_FILTER_MIN) return { pool: strict, tier: 'strict', ...info };
  const noSpot = pool.filter(d => !SPOT_IDS.has(d.id));
  info.noSpot = noSpot.length;
  if (noSpot.length >= STAY_FILTER_MIN) return { pool: noSpot, tier: 'unsure', ...info };
  // 今のまま（12/12 の規則）: 日帰りは絞らない。泊まりは旧スポットを外す（外して足りなければ外さない）
  if (stayType !== 'daytrip') {
    const k = pool.filter(d => !LEGACY_SPOT_IDS.has(d.id));
    if (k.length >= STAY_FILTER_MIN) return { pool: k, tier: 'asis', ...info };
  }
  return { pool, tier: 'asis', ...info };
}

export function buildShuffledPool(destinations, stayType, theme, departure = '', nearestHub = null, excludeCar = false, situation = null, rng = Math.random, minMinutes = minTravelMinutes(stayType, departure)) {
  const c = themedCandidates(destinations, stayType, theme, departure, nearestHub, excludeCar, situation, minMinutes);
  return weightedShuffle(c.fellBack ? c.base : c.themed, theme, departure, rng, stayType);
}

export function themedCandidates(destinations, stayType, theme, departure = '', nearestHub = null, excludeCar = false, situation = null, minMinutes = minTravelMinutes(stayType, departure)) {
  function matchesDeparture(d) {
    if (!d.departures || d.departures.length === 0) return true;
    if (d.departures.includes(departure)) return true;
    if (nearestHub && d.departures.includes(nearestHub)) return true;
    return false;
  }

  function matchesSituation(d) {
    if (!situation) return true;
    if (!d.situations?.length) return true;
    return d.situations.includes(situation);
  }

  const withStars = destinations
    .filter(d => d.type !== 'spot')
    // 出発地と同じ都市・同名destinationを除外
    .filter(d => d.name !== departure && d.hubCity !== departure && d.city !== departure)
    .map(d => {
      const detail = calculateTravelTimeDetail(departure, d);
      let travelTimeMinutes = detail.minutes;
      let travelTimeRounded = detail.rounded;
      if (departure === '札幌' && travelTimeMinutes <= 60 && d.lat && d.lng) {
        const distKm = haversineKm(SAPPORO[0], SAPPORO[1], d.lat, d.lng);
        travelTimeMinutes = Math.max(30, Math.min(Math.round(distKm), 360));
        travelTimeRounded = true;                       // 直線距離（km）を分とみなした推定値
      }
      return {
        ...d,
        travelTimeMinutes,
        travelTimeRounded,
        distanceStars: calculateDistanceStars(departure, d),
      };
    });

  // 泊まりのときだけ、順に絞る。どちらも、外すと STAY_FILTER_MIN より少なくなる組は外さない（テーマで絞る前の数で決める）
  //   案5: 日帰り向きで泊まる手がかりの無い旅先を外す
  //   案2（2026-12-12 本人の決定）→ 2026-12-15 に厳しくし直した（本人の判断）: スポット（施設・1か所）を、日帰りも含めて外す。地域だけを引く。
  //     「迷う」（地域かスポットか決めきれないもの）も外す。外すと STAY_FILTER_MIN 未満になる組は、その組だけ「迷う」を入れる（スポットは外す）。
  //     それでも足りない組だけ、今のまま（日帰りは絞らない・泊まりは案5 まで＝例外の組。unitFilter の tier が 'asis'）
  let unitInfo = null;                                              // 地域だけに絞ったときの段（件数表・例外の組の確かめ用）
  function stayFilter(pool) {
    let p = pool;
    if (stayType !== 'daytrip') {                                  // 案5（泊まりのときだけ）
      const k5 = pool.filter(d => !isWeakForStay(d));
      p = k5.length >= STAY_FILTER_MIN ? k5 : pool;
    }
    unitInfo = unitFilter(p, stayType);
    return unitInfo.pool;
  }

  function matchesStayType(d) {
    const oneWay = d.travelTimeMinutes;
    if (stayType === 'daytrip' && oneWay > 120) return false;
    if (stayType === '1night'  && oneWay > 240) return false;
    if (minMinutes > 0 && oneWay < minMinutes) return false;   // 泊まるには近すぎる
    return true;
  }

  const departurePool = withStars.filter(d => {
    if (stayType !== 'daytrip' && d.isStayable === false) return false;
    if (!matchesStayType(d)) return false;
    if (departure && isSameCity(d, departure)) return false;
    if (departure && isSamePrefectureOvernight(d, departure, stayType)) return false;
    if (!matchesDeparture(d)) return false;
    if (excludeCar && d.requiresCar) return false;
    if (!matchesSituation(d)) return false;
    const BAD_TYPES = new Set(['airport', 'station', 'terminal', 'transport_hub', 'access_point']);
    if (BAD_TYPES.has(d.destType)) return false;
    const dname = d.displayName || d.name || '';
    if (/空港|ターミナル/.test(dname)) return false;
    return true;
  });

  const withStayAllowed = departurePool.filter(d => {
    if (!d.stayAllowed || d.stayAllowed.length === 0) return true;
    return d.stayAllowed.includes(stayType);
  });

  const finalPool = stayFilter(withStayAllowed.length > 0 ? withStayAllowed : departurePool);

  if (finalPool.length > 0) {
    const themed = theme ? finalPool.filter(d => matchTheme(d, theme)) : finalPool;
    return { base: finalPool, themed, fellBack: !!theme && themed.length === 0, unit: unitInfo };
  }

  const BAD_TYPES_GLOBAL = new Set(['airport', 'station', 'terminal', 'transport_hub', 'access_point']);
  const globalPool = withStars.filter(d => {
    if (departure && isSameCity(d, departure)) return false;
    if (stayType !== 'daytrip' && d.isStayable === false) return false;
    if (!matchesStayType(d)) return false;
    if (excludeCar && d.requiresCar) return false;
    if (!matchesSituation(d)) return false;
    if (BAD_TYPES_GLOBAL.has(d.destType)) return false;
    const dname = d.displayName || d.name || '';
    if (/空港|ターミナル/.test(dname)) return false;
    return true;
  });

  const globalWithStayAllowed = globalPool.filter(d => {
    if (!d.stayAllowed || d.stayAllowed.length === 0) return true;
    return d.stayAllowed.includes(stayType);
  });
  const finalGlobalPool = stayFilter(globalWithStayAllowed.length > 0 ? globalWithStayAllowed : globalPool);

  const themedGlobal = theme ? finalGlobalPool.filter(d => matchTheme(d, theme)) : finalGlobalPool;
  return { base: finalGlobalPool, themed: themedGlobal, fellBack: !!theme && themedGlobal.length === 0 };
}
