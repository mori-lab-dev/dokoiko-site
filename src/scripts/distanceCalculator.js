// Haversine 公式（インライン実装）
function calcDistance(lat1, lng1, lat2, lng2) {
  const R = 6371;
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLng = (lng2 - lng1) * Math.PI / 180;
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
    Math.sin(dLng / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

const DEPARTURE_REGION = {
  '東京':   '関東', '横浜':   '関東', '千葉':   '関東',
  '大宮':   '関東', '宇都宮': '関東',
  '仙台':   '東北', '盛岡':   '東北',
  '札幌':   '北海道', '旭川':   '北海道', '函館':   '北海道',
  '名古屋': '中部', '静岡':   '中部', '長野':   '中部',
  '富山':   '中部', '金沢':   '中部',
  '大阪':   '近畿', '京都':   '近畿', '神戸':   '近畿', '奈良':   '近畿', '和歌山': '近畿',
  '新宮':   '近畿', '田辺':   '近畿', '白浜':   '近畿', '串本':   '近畿',
  '広島':   '中国', '岡山':   '中国', '松江':   '中国',
  '倉敷':   '中国', '福山':   '中国', '米子':   '中国', '姫路':   '近畿',
  '鳥取':   '中国', '山口':   '中国', '下関':   '中国',
  '高松':   '四国', '松山':   '四国', '高知':   '四国', '徳島':   '四国',
  '福岡':   '九州', '熊本':   '九州', '鹿児島': '九州',
  '長崎':   '九州', '宮崎':   '九州', '佐賀':   '九州', '大分':   '九州', '別府':   '九州',
  '釧路':   '北海道', '帯広':   '北海道', '北見':   '北海道',
  '秋田':   '東北', '山形':   '東北', '福島':   '東北', '八戸':   '東北',
  '水戸':   '関東', '前橋':   '関東', '高崎':   '関東',
  '浜松':   '中部', '岐阜':   '中部', '福井':   '中部', '甲府':   '中部',
  '石垣':   '沖縄', '宮古':   '沖縄',
};

const HOTEL_HUB_REGION = {
  '旭川': '北海道', '小樽': '北海道', '釧路': '北海道', '函館': '北海道',
  '知床': '北海道', '定山渓': '北海道', '富良野': '北海道', '美瑛': '北海道',
  '洞爺湖': '北海道', '登別': '北海道', '積丹': '北海道',
  '仙台': '東北', '盛岡': '東北', '山形': '東北', '秋田': '東北',
  '平泉': '東北', '宮古': '東北', '酒田': '東北', '会津若松': '東北',
  '銀山温泉': '東北', '奥入瀬': '東北', '乳頭温泉': '東北',
  '角館': '東北', '弘前': '東北', '蔵王': '東北', '松島': '東北',
  '鳴子温泉': '東北', '大内宿': '東北', '三陸': '東北',
  '東京': '関東', '横浜': '関東', '千葉': '関東', '大宮': '関東',
  '鎌倉': '関東', '高尾山': '関東', '日光': '関東', '箱根': '関東',
  '草津温泉': '関東', '四万温泉': '関東', '水上温泉': '関東',
  '水戸': '関東', '甲府': '関東', '益子': '関東', '館山': '関東',
  '熱海': '関東', '修善寺': '関東', '下田': '関東', '伊豆高原': '関東',
  '名古屋': '中部', '静岡': '中部', '長野': '中部', '富山': '中部',
  '金沢': '中部', '新潟': '中部', '松本': '中部', '軽井沢': '中部',
  '高山': '中部', '白川郷': '中部', '五箇山': '中部', '岐阜': '中部',
  '富士河口湖': '中部', '上高地': '中部', '白馬': '中部', '野沢温泉': '中部',
  '別所温泉': '中部', '小布施': '中部', '立山黒部': '中部', '輪島': '中部',
  '加賀温泉郷': '中部', '和倉温泉': '中部', '氷見': '中部', '下呂温泉': '中部',
  '伊勢': '中部', '鳥羽': '中部', '木曽': '中部', '妻籠': '中部',
  '馬籠': '中部', '飯田': '中部', '飛騨古川': '中部', '能登': '中部',
  '大阪': '近畿', '京都': '近畿', '神戸': '近畿', '奈良': '近畿',
  '有馬温泉': '近畿', '姫路': '近畿', '城崎温泉': '近畿',
  '天橋立': '近畿', '伊根': '近畿', '白浜': '近畿', '和歌山': '近畿',
  '高野山': '近畿', '龍神温泉': '近畿', '美山': '近畿',
  '彦根': '近畿', '長浜': '近畿', '出石': '近畿', '淡路島': '近畿',
  '田辺': '近畿', '熊野': '近畿', '吉野': '近畿',
  '広島': '中国', '岡山': '中国', '松江': '中国', '鳥取': '中国',
  '倉敷': '中国', '米子': '中国', '萩': '中国', '下関': '中国',
  '尾道': '中国', '竹原': '中国', '三朝温泉': '中国', '奥出雲': '中国',
  '津和野': '中国', '湯田温泉': '中国', '宮島': '中国', '高梁': '中国',
  '高松': '四国', '松山': '四国', '高知': '四国', '徳島': '四国',
  '大歩危': '四国', '琴平': '四国', '宇和島': '四国', '内子': '四国',
  '足摺岬': '四国', '室戸': '四国', '祖谷': '四国', '土佐清水': '四国',
  '福岡': '九州', '熊本': '九州', '鹿児島': '九州', '長崎': '九州',
  '宮崎': '九州', '佐賀': '九州', '博多': '九州',
  '湯布院': '九州', '別府': '九州', '黒川温泉': '九州', '阿蘇': '九州',
  '南阿蘇': '九州', '高千穂': '九州', '雲仙': '九州', '天草': '九州',
  '指宿': '九州', '嬉野温泉': '九州', '佐世保': '九州', '平戸': '九州',
  '人吉': '九州', '飫肥': '九州', '奄美大島': '九州', '糸島': '九州',
  '島原': '九州',
  '那覇': '沖縄', '石垣島': '沖縄', '宮古島': '沖縄', '久米島': '沖縄',
  '渡嘉敷島': '沖縄',
};

const REGION_ADJ = {
  '北海道':   ['東北'],
  '東北':     ['北海道', '関東', '中部'],
  '関東':     ['東北', '中部'],
  '中部':     ['関東', '東北', '近畿'],
  '近畿':     ['中部', '中国', '四国'],
  '中国':     ['近畿', '四国', '九州'],
  '四国':     ['近畿', '中国', '九州'],
  '九州':     ['中国', '四国', '沖縄'],
  '沖縄':     ['九州'],
};

function regionDist(from, to) {
  if (!from || !to) return 99;
  if (from === to) return 0;
  const visited = new Set([from]);
  const queue = [[from, 0]];
  while (queue.length > 0) {
    const [cur, d] = queue.shift();
    for (const next of (REGION_ADJ[cur] ?? [])) {
      if (next === to) return d + 1;
      if (!visited.has(next)) {
        visited.add(next);
        queue.push([next, d + 1]);
      }
    }
  }
  return 99;
}

const METRO1 = {
  '札幌':   new Set(['定山渓', '小樽']),
  '東京':   new Set(['横浜', '鎌倉', '高尾山']),
  '横浜':   new Set(['東京', '鎌倉']),
  '大阪':   new Set(['神戸', '有馬温泉']),
  '神戸':   new Set(['大阪', '有馬温泉']),
  '京都':   new Set(['有馬温泉']),
  '広島':   new Set(['宮島']),
  '高松':   new Set(['直島', '小豆島']),
  '岡山':   new Set(['直島', '小豆島', '倉敷']),
  '福岡':   new Set(['博多']),
};

const NEAR_CROSS_REGION = {
  '高松': new Set(['岡山', '倉敷']),
};

function isSameMetro(departure, hubCity) {
  return (METRO1[departure]?.has(hubCity)) ?? false;
}

function getHubRegion(hubCity, fallbackRegion) {
  return HOTEL_HUB_REGION[hubCity] ?? fallbackRegion ?? null;
}

const DEPARTURE_REF_KEY = {
  '東京':   'tokyo',   '横浜':  'tokyo',  '千葉':   'tokyo',
  '大宮':   'tokyo',   '宇都宮':'tokyo',  '仙台':   'tokyo',
  '盛岡':   'tokyo',
  '青森':   'aomori',
  '新潟':   'niigata',
  '名古屋': 'nagoya',  '静岡':  'nagoya', '長野':   'nagoya',
  '富山':   'nagoya',  '金沢':  'nagoya',
  '大阪':   'osaka',   '京都':  'osaka',  '神戸':   'osaka',  '奈良':  'osaka',  '和歌山': 'wakayama',
  '新宮':   'shingu',  '田辺':  'tanabe', '白浜':   'shirahama','串本': 'kushimoto',
  '広島':   'osaka',   '岡山':  'osaka',  '松江':   'osaka',
  '倉敷':   'osaka',   '姫路':  'osaka',  '米子':   'osaka',  '福山':  'osaka',
  '鳥取':   'tottori', '山口':  'yamaguchi','下関':  'shimonoseki',
  '函館':   'hakodate',
  '高松':   'takamatsu','松山': 'takamatsu','高知':  'takamatsu','徳島': 'takamatsu',
  '福岡':   'fukuoka', '熊本':  'fukuoka','鹿児島': 'fukuoka',
  '長崎':   'fukuoka', '宮崎':  'fukuoka', '佐賀':  'saga',    '大分': 'oita',    '別府':  'beppu',
  '那覇':   'naha',    '石垣':  'ishigaki','宮古':  'miyako',
  '釧路':   'kushiro', '帯広':  'obihiro', '北見':  'kitami',
  '秋田':   'akita',   '山形':  'yamagata','福島':  'fukushima','八戸': 'hachinohe',
  '水戸':   'mito',    '前橋':  'maebashi','高崎':  'takasaki', '甲府': 'kofu',
  '浜松':   'hamamatsu','岐阜': 'gifu',   '福井':  'fukui',
};

// 所要時間（分）と、その値が「保存された実測に近い値」か「丸めた既定値」かを返す（2026-12-08・旅先ガチャが「目安」と添えるため）。
// minutes は従来の calculateTravelTimeMinutes と同じ値。rounded = true は、保存値が無く、60/180/360 の既定値に落ちたとき。
export function calculateTravelTimeDetail(departure, destination) {
  if (destination.travelTime) {
    const refKey = DEPARTURE_REF_KEY[departure];
    if (refKey !== undefined) {
      const stored = destination.travelTime[refKey];
      if (stored !== null && stored !== undefined) return { minutes: stored, rounded: false };
    }
  }

  const hubCity = destination.hubCity ?? destination.name;
  const isIsland = destination.isIsland || destination.destType === 'island';

  if (hubCity === departure) return { minutes: 60, rounded: true };
  if (isSameMetro(departure, hubCity)) return { minutes: 60, rounded: true };
  if (NEAR_CROSS_REGION[departure]?.has(hubCity)) return { minutes: 180, rounded: true };
  if (isIsland) return { minutes: 360, rounded: true };

  const depReg = DEPARTURE_REGION[departure];
  if (!depReg) return { minutes: 180, rounded: true };

  const rawHubReg = getHubRegion(hubCity, destination.region);
  const hubReg = rawHubReg ?? depReg;
  const dist = regionDist(depReg, hubReg);
  return { minutes: dist === 0 ? 180 : 360, rounded: true };
}

export function calculateTravelTimeMinutes(departure, destination) {
  return calculateTravelTimeDetail(departure, destination).minutes;
}

export function calculateDistanceStars(departure, destination) {
  const minutes = calculateTravelTimeMinutes(departure, destination);
  if (minutes < 120) return 1;
  if (minutes < 300) return 2;
  return 3;
}

const DEP_COORDS = {
  '札幌':   [43.0642, 141.3469], '函館': [41.7688, 140.7291], '旭川': [43.7705, 142.3648],
  '仙台':   [38.2688, 140.8721], '盛岡': [39.7036, 141.1527],
  '東京':   [35.6812, 139.7671], '横浜': [35.4437, 139.6380], '千葉': [35.6074, 140.1065],
  '大宮':   [35.9062, 139.6236], '宇都宮': [36.5551, 139.8827],
  '長野':   [36.6485, 138.1948], '静岡': [34.9769, 138.3831], '名古屋': [35.1706, 136.8816],
  '金沢':   [36.5944, 136.6256], '富山': [36.6953, 137.2113],
  '大阪':   [34.6937, 135.5022], '京都': [35.0116, 135.7681], '神戸': [34.6901, 135.1956],
  '奈良':   [34.6851, 135.8049], '和歌山': [34.2261, 135.1675],
  '新宮':   [33.7208, 135.9850], '田辺': [33.7333, 135.3833], '白浜': [33.6833, 135.3500], '串本': [33.4736, 135.7753],
  '広島':   [34.3853, 132.4553], '岡山': [34.6551, 133.9195], '松江': [35.4723, 133.0505],
  '鳥取':   [35.5036, 134.2381], '山口': [34.1861, 131.4706], '下関': [33.9500, 130.9167],
  '高松':   [34.3401, 134.0434], '松山': [33.8416, 132.7657], '高知': [33.5597, 133.5311],
  '徳島':   [34.0658, 134.5593],
  '福岡':   [33.5904, 130.4017], '熊本': [32.7898, 130.7417], '鹿児島': [31.5602, 130.5581],
  '長崎':   [32.7448, 129.8738], '宮崎': [31.9077, 131.4202],
  '佐賀':   [33.2494, 130.2989], '大分': [33.2382, 131.6126], '別府': [33.2847, 131.4911],
  '釧路':   [42.9849, 144.3819], '帯広': [42.9241, 143.1966], '北見': [43.8031, 143.8939],
  '秋田':   [39.7186, 140.1023], '山形': [38.2404, 140.3633], '福島': [37.7608, 140.4748], '八戸': [40.5122, 141.4883],
  '水戸':   [36.3418, 140.4468], '前橋': [36.3894, 139.0634], '高崎': [36.3228, 139.0030],
  '浜松':   [34.7108, 137.7261], '岐阜': [35.4232, 136.7608], '福井': [36.0652, 136.2216], '甲府': [35.6635, 138.5686],
  '石垣':   [24.3408, 124.1556], '宮古': [24.8056, 125.2814],
};

export function haversineKm(lat1, lng1, lat2, lng2) {
  return calcDistance(lat1, lng1, lat2, lng2);
}

export function getDepartureDist(departure, destLat, destLng) {
  const c = DEP_COORDS[departure];
  if (!c || destLat == null || destLng == null) return null;
  return haversineKm(c[0], c[1], destLat, destLng);
}
