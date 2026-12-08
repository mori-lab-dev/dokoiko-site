import { readFileSync, writeFileSync, mkdirSync } from 'fs';
import { creditedHero, creditedSpotImage } from '../src/lib/imagePolicy.mjs';
import { project } from './lib/quizFrames.mjs';
// 公開用の destinations.json（ガチャ・一覧のカードが読む）。2026-12-08:
// ・photo = 表示してよい旅先の写真（撮影者・ライセンスがあるものだけ。src/lib/imagePolicy.mjs）。無ければ null
// ・images[] は、表示してよいものだけ残す（クレジットの無いローカル画像は入れない）
// ・map = 診断の日本地図（quizMap.json）の座標 {x,y}（写真なしの結果カードの小さい地図のピン。scripts/lib/quizFrames.mjs の投影）
mkdirSync('./public/data', { recursive: true });
const dests = JSON.parse(readFileSync('./src/data/destinations.json', 'utf-8'));
const out = dests.map((d) => {
  const photo = creditedHero(d);
  const x = { ...d, photo };
  x.images = photo ? [photo] : [];
  if (x.spots) x.spots = x.spots.map((s) => (s && typeof s === 'object' && s.imageUrl && !creditedSpotImage(s)) ? (({ imageUrl, ...r }) => r)(s) : s);
  if (typeof d.lat === 'number' && typeof d.lng === 'number') { const p = project(d.lat, d.lng); if (p) x.map = { x: p.x, y: p.y }; }
  return x;
});
writeFileSync('./public/data/destinations.json', JSON.stringify(out));
console.log(`✅ destinations.json → public/data/destinations.json（写真あり ${out.filter((x) => x.photo).length} / ${out.length}・地図の座標 ${out.filter((x) => x.map).length}）`);
