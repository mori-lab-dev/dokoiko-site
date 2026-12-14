// 2つの控え（meta_snap.mjs）を比べる（読むだけ・2026-12-14）
// 使い方: node meta_diff.mjs <前.json> <後.json>
import fs from 'fs';
const [A, B] = process.argv.slice(2).map((p) => JSON.parse(fs.readFileSync(p, 'utf8')));
const ids = Object.keys(B);
const metaCh = ids.filter((k) => A[k] && A[k].meta !== B[k].meta);
const leadGone = ids.filter((k) => A[k]?.lead && !B[k].lead);
const leadNew = ids.filter((k) => !A[k]?.lead && B[k].lead);
const foldN = ids.filter((k) => B[k].fold).length;
const unitN = ids.filter((k) => B[k].unit).length;
const not200 = ids.filter((k) => B[k].status !== 200);
console.log(`ページ ${ids.length}・200 以外 ${not200.length}・meta が変わった ${metaCh.length}・リードが消えた ${leadGone.length}・リードが増えた ${leadNew.length}・リードが残る ${ids.filter((k) => B[k].lead).length}・折りたたみ ${foldN}・近くの見どころの枠 ${unitN}`);
for (const k of metaCh.slice(0, 10)) console.log(`  meta ${k}\n    前 ${A[k].meta}\n    後 ${B[k].meta}`);
fs.writeFileSync(process.argv[3].replace(/\.json$/, '_diff.json'), JSON.stringify({ metaCh, leadGone, leadNew, not200 }, null, 1));
