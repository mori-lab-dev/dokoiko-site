// 既定のシェア画像（og:image）の置き場所。画像の中の「全国 N か所」の N は、実際に開ける旅先ページの数（destinations.json の件数）。
// 数をファイル名に入れる（share_default_<N>.jpg）。数が変わると名前も変わり、X が覚えている古いカードも避けられる。
// 画像が無い（＝数が変わったのに作り直していない）ときは、ここで例外にして build を落とす。作り直しは: node scripts/buildShareImages.mjs default
import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
export const destCount = JSON.parse(fs.readFileSync(path.join(root, 'src/data/destinations.json'), 'utf8')).length;
export const BRAND_SHARE_PATH = `/images/share_default_${destCount}.jpg`;
export const BRAND_SHARE_URL = `https://tabidokoiko.com${BRAND_SHARE_PATH}`;
if (!fs.existsSync(path.join(root, 'public', BRAND_SHARE_PATH))) {
  throw new Error(`既定のシェア画像が無い: public${BRAND_SHARE_PATH}（旅先の数 ${destCount} に合わせて作り直す: node scripts/buildShareImages.mjs default）`);
}
