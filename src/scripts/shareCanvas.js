// シェア画像（駅の行先表示・デザイン案B）を canvas に描く部品（2026-12-15）。
// トップページの「この旅先をシェア」「画像を保存」と、月曜の X 自動投稿のカード画像（scripts/renderShareCard.mjs）が、同じこの関数で描く。
// 描く大きさは 1200×630 の座標。別の大きさの canvas に描くときは、呼ぶ側で g.scale / g.translate をかける（作り直さない）。
import { fitShareName } from './gachaCore.js';
import { DOT_FALLBACK_IDS } from '../lib/dotFallback.mjs';

export const SHARE_W = 1200;
export const SHARE_H = 630;
const SANS = "'Noto Sans JP','Hiragino Sans','Yu Gothic',sans-serif";
const ORANGE = '#FFB21A', GREEN = '#3FB27F', INK = '#F2F2EE', SUB = '#C9C9C2', DIM = '#9A9A92', BG = '#0E0F10';
export const SHARE_BG = BG;

/**
 * 描く前に書体の読み込みを待つ（DotGothic16・Noto Sans JP）。3秒で読めなければ、読めた分だけで進む。
 * 戻り値 { dotOk }: DotGothic16 で旅先名を描けるか（描けないときは本文の書体で描く）。
 */
export async function prepareShareFonts(text) {
  const t = String(text || '');
  const wait = (p) => Promise.race([p, new Promise((r) => setTimeout(r, 3000))]).catch(() => null);
  await wait(Promise.all([
    document.fonts.load("190px 'DotGothic16'", t),
    document.fonts.load("700 24px 'Noto Sans JP'", t),
    document.fonts.load("500 24px 'Noto Sans JP'", t),
  ]));
  try { await document.fonts.ready; } catch (_) { /* 無くても描ける */ }
  let dotOk = false;
  try { dotOk = document.fonts.check("190px 'DotGothic16'", t); } catch (_) { dotOk = false; }
  return { dotOk };
}

/**
 * g: canvas の 2D コンテキスト。
 * opts: { quizMap, id, name, prefecture, map: {x,y}|null, departure, stayLabel, parts: {main}|null, dotOk }
 *   parts は travelParts(minutes, rounded) の戻り値（所要時間の本体「2時間10分」）。表示は「<本体>」＋「の目安」で、目安は必ず付く。
 * 戻り値: 描いた文字列の一覧（安全検索・内容の確かめに使う）。
 */
export function drawShareImage(g, opts) {
  const { quizMap, id, name, prefecture, map, departure, stayLabel, parts, dotOk } = opts;
  const W = SHARE_W, H = SHARE_H;
  const texts = [];
  const rawFill = CanvasRenderingContext2D.prototype.fillText;
  g.fillText = function (t, ...a) { texts.push(String(t)); return rawFill.call(this, t, ...a); };
  try {
    const dotName = !!dotOk && !DOT_FALLBACK_IDS.has(id);
    const dotFont = (px) => dotOk ? `400 ${px}px 'DotGothic16', ${SANS}` : `500 ${px}px ${SANS}`;
    const nameFont = (px) => dotName ? `400 ${px}px 'DotGothic16', ${SANS}` : `500 ${px}px ${SANS}`;
    const rr = (x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };

    g.fillStyle = BG;
    g.fillRect(0, 0, W, H);

    // 上の帯: 「旅先ガチャ」の札・「次の行き先」・NEXT DESTINATION・下に線
    const PX = 48, TOP = 40;
    g.textBaseline = 'middle';
    g.font = `700 22px ${SANS}`;
    const tagW = g.measureText('旅先ガチャ').width + 28;
    g.fillStyle = ORANGE; rr(PX, TOP, tagW, 40, 6); g.fill();
    g.fillStyle = BG; g.textAlign = 'left'; g.fillText('旅先ガチャ', PX + 14, TOP + 21);
    g.font = `500 24px ${SANS}`; g.fillStyle = SUB; g.fillText('次の行き先', PX + tagW + 14, TOP + 21);
    g.font = dotFont(24); g.fillStyle = DIM; g.textAlign = 'right'; g.fillText('NEXT DESTINATION', W - PX, TOP + 21);
    g.fillStyle = '#2A2C2E'; g.fillRect(PX, TOP + 56, W - PX * 2, 2);

    // 右の列（幅 260）: 日本地図の枠と、右下のサイト名
    const RW = 260, RX = W - PX - RW, RY = TOP + 80;
    const BOX = 260;
    g.fillStyle = '#15171A'; rr(RX, RY, RW, BOX, 12); g.fill();
    g.strokeStyle = '#2A2C2E'; g.lineWidth = 2; rr(RX, RY, RW, BOX, 12); g.stroke();
    if (map) {
      const pad = 18, k = Math.min((RW - pad * 2) / quizMap.width, (BOX - pad * 2) / quizMap.height);
      const ox = RX + (RW - quizMap.width * k) / 2, oy = RY + (BOX - quizMap.height * k) / 2;
      g.save(); g.translate(ox, oy); g.scale(k, k);
      for (const f of quizMap.frames) {
        if (f.key !== 'main') { g.setLineDash([12, 10]); g.strokeStyle = 'rgba(255,255,255,0.28)'; g.lineWidth = 3; g.strokeRect(f.box[0], f.box[1], f.box[2] - f.box[0], f.box[3] - f.box[1]); g.setLineDash([]); }
        const pth = new Path2D(f.path); g.fillStyle = 'rgba(255,255,255,0.16)'; g.fill(pth); g.strokeStyle = 'rgba(255,255,255,0.38)'; g.lineWidth = 2.2; g.lineJoin = 'round'; g.stroke(pth);
        if (f.pref) { g.strokeStyle = 'rgba(255,255,255,0.10)'; g.lineWidth = 1.6; g.stroke(new Path2D(f.pref)); }
      }
      g.beginPath(); g.arc(map.x, map.y, 46, 0, Math.PI * 2); g.strokeStyle = 'rgba(63,178,127,0.6)'; g.lineWidth = 7; g.stroke();
      g.beginPath(); g.arc(map.x, map.y, 24, 0, Math.PI * 2); g.fillStyle = GREEN; g.fill(); g.strokeStyle = BG; g.lineWidth = 8; g.stroke();
      g.restore();
    }
    g.textAlign = 'right'; g.textBaseline = 'alphabetic'; g.font = `500 20px ${SANS}`; g.fillStyle = DIM;
    ['#旅先ガチャ', 'どこ行こ？', 'tabidokoiko.com'].forEach((t, i) => g.fillText(t, W - PX, H - 40 - (2 - i) * 32));

    // 左の列: 泊数の札・「<出発地> 発」→ 黒い板に旅先名 → 都道府県・所要時間「の目安」
    const LX = PX, LW = RX - 40 - PX;
    let y = RY;
    g.textAlign = 'left'; g.textBaseline = 'middle';
    g.font = `700 24px ${SANS}`;
    const stW = g.measureText(stayLabel).width + 32;
    g.strokeStyle = GREEN; g.lineWidth = 2; rr(LX + 1, y + 1, stW, 40, 6); g.stroke();
    g.fillStyle = GREEN; g.fillText(stayLabel, LX + 17, y + 22);
    g.font = `500 30px ${SANS}`; g.fillStyle = SUB; g.fillText(`${departure} 発`, LX + stW + 16, y + 22);
    y += 40 + 18;

    const FOOT = 64, boardY = y, boardH = (H - 40) - FOOT - 18 - boardY;
    g.fillStyle = '#000'; rr(LX, boardY, LW, boardH, 12); g.fill();
    g.strokeStyle = '#232527'; g.lineWidth = 2; rr(LX, boardY, LW, boardH, 12); g.stroke();
    const NPX = 28, NPY = 18;
    const fit = fitShareName(name, (t, px) => { g.font = nameFont(px); return g.measureText(t).width; },
      { maxW: LW - NPX * 2, maxH: boardH - NPY * 2 });
    g.font = nameFont(fit.size); g.fillStyle = ORANGE; g.textBaseline = 'middle';
    const lh = fit.size * 1.05, top0 = boardY + boardH / 2 - (lh * fit.lines.length) / 2 + lh / 2;
    fit.lines.forEach((l, i) => g.fillText(l, LX + NPX, top0 + i * lh));

    const fy = boardY + boardH + 18 + FOOT / 2 + 6;
    g.textBaseline = 'alphabetic';
    g.font = `700 32px ${SANS}`; g.fillStyle = INK; g.fillText(prefecture || '', LX, fy + 12);
    let fx = LX + g.measureText(prefecture || '').width + 24;
    if (parts) {
      g.font = dotFont(52); g.fillStyle = ORANGE; g.fillText(parts.main, fx, fy + 12);
      fx += g.measureText(parts.main).width + 12;
      g.font = `500 24px ${SANS}`; g.fillStyle = SUB; g.fillText('の目安', fx, fy + 12);
    }
  } finally {
    delete g.fillText;   // 自分で付けた記録用の fillText を外して、元に戻す
  }
  return texts;
}
