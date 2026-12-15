// 旅先ページに「宿のセクション」（<hr id="hotel"> と宿のカード）があるかを、ビルド済みの dist から調べて dist/data/hotelSections.json に出す（2026-12-08）。
// トップの旅先ガチャの結果カードが「この旅先の宿を探す」を出すかどうかの判定に使う（セクションが無い旅先ではボタンを出さない）。
// postbuild で動く。読み取りは dist/destinations/*/index.html だけ。
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const dir = path.join(root, 'dist', 'destinations');
if (!fs.existsSync(dir)) { console.error('dist/destinations が無い。先に astro build'); process.exit(1); }
const ids = [];
const actIds = [];   // 2026-12-16: 体験の枠（id="activity"）がある旅先
let total = 0;
for (const name of fs.readdirSync(dir)) {
  const f = path.join(dir, name, 'index.html');
  if (!fs.existsSync(f)) continue;
  total++;
  const html = fs.readFileSync(f, 'utf8');
  const body = html.slice(html.indexOf('<body'));
  if (body.includes('id="hotel"') && /class="hotel-card/.test(body)) ids.push(name);
  if (body.includes('id="activity"') && body.includes('activity-card')) actIds.push(name);
}
ids.sort();
fs.mkdirSync(path.join(root, 'dist', 'data'), { recursive: true });
fs.writeFileSync(path.join(root, 'dist', 'data', 'hotelSections.json'), JSON.stringify({ withHotelSection: ids, withActivitySection: actIds.sort() }) + '\n');
console.log(`宿のセクションがある旅先: ${ids.length} / ${total}`);
