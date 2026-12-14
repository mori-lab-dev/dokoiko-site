// 説明文の案から、ページと同じ関数（src/lib/metaDescription.mjs）で meta description を出す（Python のスクリプトから呼ぶ口・2026-12-11）。
// 入力（標準入力の JSON）: [{ "id": "...", "description": "...", "lead": "" }]
// 出力（標準出力の JSON）: [{ "id": "...", "text": "...", "src": "description", "style": { ok, issues } }]
//   style は説明文の監査（scripts/descStyleCheck.mjs の checkDesc・audit:all の desc と同じ関数）を、その説明文の案にかけた結果（2026-12-11 追加）
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { metaDescriptionOf } from '../src/lib/metaDescription.mjs';
import { checkDesc } from './descStyleCheck.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const byId = Object.fromEntries(JSON.parse(fs.readFileSync(path.join(root, 'src/data/destinations.json'), 'utf8')).map((d) => [d.id, d]));
const items = JSON.parse(fs.readFileSync(0, 'utf8'));
const out = items.map((x) => {
  const d = byId[x.id];
  if (!d) throw new Error(`旅先が無い: ${x.id}`);
  const m = metaDescriptionOf({ ...d, description: x.description }, x.lead || '');
  const c = checkDesc(x.description, x.id);
  return { id: x.id, ...m, style: { ok: c.ok, issues: c.issues } };
});
process.stdout.write(JSON.stringify(out));
