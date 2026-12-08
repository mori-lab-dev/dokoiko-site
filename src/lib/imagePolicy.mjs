// 画像の決まり（2026-12-08）: 撮影者・ライセンス（imageCredit）が無い画像は、表示しない。
// ・旅先の写真（public/images/<id>/main.jpg・<id>.jpg・images[] の外部URL）は、旅先の imageCredit（author か license）があるときだけ使う
// ・Unsplash の写真（unsplashUrl）は unsplashCredit があるときだけ使う
// ・見どころの写真（spots[].imageUrl・記事の sections/groups の imageUrl）は、その見どころの imageCredit があるときだけ使う
// 検査: scripts/auditImageCredits.mjs（npm run audit:all の image-credits）
import fs from 'fs';
import path from 'path';

export const hasCredit = (c) => !!(c && (c.author || c.license));

/** 旅先の写真のうち表示してよいもの（無ければ null）。順: ローカルの main.jpg → <id>.jpg → images[0] の外部URL → Unsplash */
export function creditedHero(d, opts = {}) {
  const pub = opts.publicDir || path.join(process.cwd(), 'public');
  const allowUnsplash = opts.unsplash !== false;
  if (hasCredit(d.imageCredit)) {
    if (fs.existsSync(path.join(pub, 'images', d.id, 'main.jpg'))) return `/images/${d.id}/main.jpg`;
    if (fs.existsSync(path.join(pub, 'images', `${d.id}.jpg`))) return `/images/${d.id}.jpg`;
    const f = (d.images || [])[0];
    if (f && !String(f).startsWith('/')) return f;
  }
  if (allowUnsplash && d.unsplashUrl && d.unsplashCredit) return d.unsplashUrl;
  return null;
}

/** 見どころの写真（クレジットがあるときだけ） */
export const creditedSpotImage = (s) => (s && typeof s === 'object' && s.imageUrl && hasCredit(s.imageCredit)) ? s.imageUrl : null;
