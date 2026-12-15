// 小さな日本地図（旅先のピン付き）の SVG（2026-12-08・見本）。写真なしの結果カードと、旅先ページの写真なしの表示で使う。
// 輪郭は診断の地図と同じ src/data/quizMap.json（Natural Earth・パブリックドメイン）。座標は scripts/lib/quizFrames.mjs の投影（copyData.js が map:{x,y} を入れる）。
// 文字は入れない（地図は飾り。所要時間と旅先名は本文に出す）。aria-hidden で読み上げない。
export function miniMapSvg(map, pin, opts = {}) {
  if (!map || (!pin && !opts.noPin)) return '';   // opts.noPin: 点なしの地図（押す前の板）
  const land = opts.land || 'rgba(255,255,255,0.16)', pref = opts.pref || 'rgba(255,255,255,0.10)', coast = opts.coast || 'rgba(255,255,255,0.38)';
  const frame = opts.frame || 'rgba(255,255,255,0.28)', pinColor = opts.pin || '#C9A84C', ring = opts.ring || 'rgba(201,168,76,0.55)';
  const parts = map.frames.map((f) => {
    const box = f.key === 'main' ? '' : `<rect x="${f.box[0]}" y="${f.box[1]}" width="${f.box[2] - f.box[0]}" height="${f.box[3] - f.box[1]}" fill="none" stroke="${frame}" stroke-width="3" stroke-dasharray="12 10"/>`;
    return `${box}<path d="${f.path}" fill="${land}" stroke="${coast}" stroke-width="2.2" stroke-linejoin="round"/>${f.pref ? `<path d="${f.pref}" fill="none" stroke="${pref}" stroke-width="1.6"/>` : ''}`;
  }).join('');
  const p = !pin ? '' : `<circle cx="${pin.x}" cy="${pin.y}" r="46" fill="none" stroke="${ring}" stroke-width="6"/><circle cx="${pin.x}" cy="${pin.y}" r="22" fill="${pinColor}" stroke="#fff" stroke-width="7"/>`;
  return `<svg class="${opts.cls || 'mini-map'}" viewBox="0 0 ${map.width} ${map.height}" aria-hidden="true" focusable="false" xmlns="http://www.w3.org/2000/svg">${parts}${p}</svg>`;
}
