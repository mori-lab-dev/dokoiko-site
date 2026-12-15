// 月曜のカードの一覧（読むだけ・2026-12-15）
import fs from 'fs';
import { chromium } from '/Users/moririn/MORI-LAB/projects/dokoiko-site/node_modules/playwright/index.mjs';
const [DIR] = process.argv.slice(2);
const L = JSON.parse(fs.readFileSync(`${DIR}/img/list.json`, 'utf8')).filter((x) => x.file);
const b = await chromium.launch({ channel: 'chrome', headless: true });
const pg = await b.newPage({ viewport: { width: 1800, height: 1000 } });
const half = Math.ceil(L.length / 2);
for (const [k, part] of [[1, L.slice(0, half)], [2, L.slice(half)]]) {
  const html = `<body style="margin:0;display:grid;grid-template-columns:repeat(5,360px);gap:4px;background:#fff;font:11px sans-serif">${part.map((s) => `<div><img src="data:image/png;base64,${fs.readFileSync(s.file).toString('base64')}" style="width:360px;display:block"><div>${s.lab} ／ ${s.from}発・${s.stay}</div></div>`).join('')}</body>`;
  await pg.setContent(html);
  await pg.screenshot({ path: `${DIR}/sheet${k}.png`, fullPage: true });
}
await b.close();
console.log('一覧', L.length);
