// 旅先ページの meta description を作る関数（ページ src/pages/destinations/[id].astro と、監査 scripts/auditTravelTime.mjs・
// scripts/buildMetaDescriptions.mjs が同じ物を呼ぶ。書き写さない）。
// 2026-12-11（案A・本人の判断）: 説明文（dest.description）から作るときに、所要時間の文を飛ばす。データは変えない。
//   所要時間の文 = 時間の数字（分・時間・時間半）と、移動の語を同じ文に含む（11/6 の buildMetaDescriptions.mjs の決まりと同じ）

const DURATION = /[0-9０-９]+\s*(?:分|時間)|[一二三四五六七八九十]+時間|時間半/;
const MOVE = /から|より|発|着く|着け|行ける|行け|アクセス|車|電車|特急|新幹線|急行|快速|バス|船|フェリー|飛行機|フライト|徒歩|歩いて|乗り換え|乗換|ドライブ|運転/;
export const isTravelTimeSentence = (s) => DURATION.test(s) && MOVE.test(s);

/** 文の切れ目（。）で分ける。「。」は前の文に付けたまま */
export const splitSentences = (t) => String(t || '').split(/(?<=。)/);

/** 説明文から、所要時間の文を飛ばした本文 */
export function withoutTravelTime(text) {
  return splitSentences(text).filter((s) => !isTravelTimeSentence(s)).join('');
}

/** 120字前後に整える（文の切れ目で130字以内。切れ目が60字より前なら118字＋…）。12/11 より前と同じ */
function fit(t) {
  if (!t) return '';
  if (t.length <= 130) return t;
  const head = t.slice(0, 130);
  const cut = head.lastIndexOf('。');
  return cut >= 60 ? head.slice(0, cut + 1) : head.slice(0, 118) + '…';
}

/** 説明文からの meta。今までの作り方で所要時間の文が入るときだけ、その文を飛ばして作り直す（入らないページは今までと同じ文字） */
export function toMetaDescription(text) {
  const m = fit(text || '');
  if (!splitSentences(m).some(isTravelTimeSentence)) return m;
  return fit(withoutTravelTime(text || ''));
}

/** ページの meta description（seo / carFree.seo → 記事のリードの先頭120字 → 説明文 → 決まった文）。src は出どころ */
export function metaDescriptionOf(dest, lead) {
  const sc = dest.seo ?? dest.carFree?.seo;
  if (sc?.description) return { text: sc.description, src: 'seo' };
  if (lead) return { text: lead.slice(0, 120), src: 'lead' };
  const m = toMetaDescription(dest.description);
  if (m) return { text: m, src: 'description' };
  return { text: `${dest.name}（${dest.prefecture}）への行き方・宿・観光スポット情報。`, src: 'fallback' };
}
