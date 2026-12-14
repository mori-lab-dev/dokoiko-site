// 案C と崩れた文の直しが本番に出たかの確かめ（読むだけ・2026-12-14）
// 使い方: node c_check.mjs <dokoiko-site>
import fs from 'fs';
const W = process.argv[2];
const D = Object.fromEntries(JSON.parse(fs.readFileSync(`${W}/src/data/destinations.json`, 'utf8')).map((d) => [d.id, d]));
const R = JSON.parse(fs.readFileSync(`${W}/logs/lead_c_20261211/rewrite_table.json`, 'utf8'));
const get = async (id) => (await fetch(`https://tabidokoiko.com/destinations/${encodeURIComponent(id)}/?nc=${Date.now()}`)).text();
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
let ok = 0; const bad = [];
for (let i = 0; i < R.length; i += 6) {
  await Promise.all(R.slice(i, i + 6).map(async (r) => {
    const h = await get(r.id);
    const first = D[r.id].description.split('。')[0] + '。';
    if (h.includes(esc(first)) || h.includes(first)) ok++; else bad.push(r.id);
  }));
}
console.log(`案C の1文目がページに出ている ${ok}/${R.length}`, bad.slice(0, 5).join(' '));
const checks = [
  ['naoshima', 'ANDO MUSEUM', true], ['naoshima', 'ANDO MUSEAM', false],
  ['wajima-asaichi', '輪Island', false],
  ['gen_北海_イワケシ山', 'pancake', false],
  ['isesaki', 'connects', false], ['miyota', 'combination', false], ['tatsuno', '1-area', false], ['kurayoshi', 'xxxx', false],
  ['isesaki', '伊勢崎銘仙の里', true], ['kurayoshi', '倉吉市魚町2574', true],
];
let ng = bad.length;
for (const [id, s, want] of checks) {
  const h = await get(id);
  const has = h.includes(s);
  if (has !== want) ng++;
  console.log(`${has === want ? 'OK' : 'NG'}  ${id}: 「${s}」${has ? 'ある' : 'ない'}`);
}
console.log('NG', ng);
