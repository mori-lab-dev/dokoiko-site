import fs from 'fs';
const [WA, WB] = process.argv.slice(2);
const A = await import(`${WA}/src/scripts/gachaCore.js`), B = await import(`${WB}/src/scripts/gachaCore.js`);
const D = JSON.parse(fs.readFileSync(`${WB}/src/data/destinations.json`, 'utf8'));
for (const dep of ['東京', '大阪', '高松', '札幌', '那覇']) for (const st of ['daytrip', '1night', '2night']) {
  const a = A.buildPool(D, { departure: dep, stayType: st, rng: () => 0.5 }), b = B.buildPool(D, { departure: dep, stayType: st, rng: () => 0.5 });
  const lost = a.filter((x) => !b.some((y) => y.id === x.id)).map((x) => x.displayName || x.name);
  console.log(`${dep} ${st}: ${a.length}→${b.length}${st === 'daytrip' ? '  外れた: ' + lost.join('・') : ''}`);
}
