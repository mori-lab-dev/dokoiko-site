// シェア画像で2行になりうる名前の区切りを一覧にする（本番の fitShareName を、幅は全角1字＝1em として呼ぶ・読むだけ）
import fs from 'fs';
const W = process.argv[2];
const { fitShareName, nameUnits } = await import(`${W}/src/scripts/gachaCore.js`);
const D = JSON.parse(fs.readFileSync(`${W}/src/data/destinations.json`, 'utf8'));
const m = (t, px) => nameUnits(t) * px;
const out = [];
for (const d of D) {
  const n = d.displayName || d.name;
  const f = fitShareName(n, m, { maxW: 748, maxH: 294 });
  if (f.lines.length === 2) out.push(`${f.lines.join(' ／ ')}`);
}
console.log(out.length);
console.log(out.join('\n'));
