// 記事の情報欄（sections[].info）のうち、旅先ページに出さない行（2026-12-14・本人の判断）。
// 正しい値が分からない住所・伏せ字の電話番号。データ（src/data/articles）は残し、表示だけを止める。行は一字も違わない形で持つ。
export const INFO_HIDE = {
  isesaki: ['住所：群馬県伊勢崎市connects（要確認）'],
  miyota: ['住所：長野県北佐久郡御代田町大字馬瀬口1combination'],
  tatsuno: ['住所：兵庫県たつの市龍野町龍野1-areaインフォへ要確認'],
  kurayoshi: ['見学・購入：要事前確認（0858-22-xxxx）'],
};

/** 表示する情報欄の文字列。隠す行を除く。残りが空なら空文字。 */
export function shownInfo(destId, info) {
  const hide = INFO_HIDE[destId];
  if (!info || !hide) return info || '';
  return String(info).split('\n').filter((l) => !hide.includes(l)).join('\n').trim();
}
