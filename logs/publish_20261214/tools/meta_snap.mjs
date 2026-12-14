// 本番の旅先ページ全部の meta description・lead の有無・折りたたみ・近くの見どころ を控える（読むだけ・2026-12-14）
// 使い方: node meta_snap.mjs <destinations.json> <出力.json>
import fs from 'fs';
const [DJ, OUT] = process.argv.slice(2);
const ids = JSON.parse(fs.readFileSync(DJ, 'utf8')).map((d) => d.id);
const res = {};
let i = 0;
const dec = (s) => s.replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
async function one(id) {
  const url = `https://tabidokoiko.com/destinations/${encodeURIComponent(id)}/`;
  for (let t = 0; t < 3; t++) {
    try {
      const r = await fetch(url, { headers: { 'user-agent': 'dokoiko-check/1.0' } });
      const h = await r.text();
      const m = h.match(/<meta name="description" content="([^"]*)"/);
      res[id] = {
        status: r.status,
        meta: m ? dec(m[1]) : null,
        lead: /<p class="lead[" ]/.test(h),
        fold: /class="fold-body/.test(h),
        unit: (h.match(/<div class="unit-links"[\s\S]*?<\/div>/) || [''])[0].replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim(),
      };
      return;
    } catch (e) { await new Promise((r) => setTimeout(r, 1000)); }
  }
  res[id] = { status: 0 };
}
async function worker() { while (i < ids.length) { const id = ids[i++]; await one(id); } }
await Promise.all(Array.from({ length: 6 }, worker));
fs.writeFileSync(OUT, JSON.stringify(res));
const bad = Object.entries(res).filter(([, v]) => v.status !== 200);
console.log(`控えた ${Object.keys(res).length}・200 以外 ${bad.length}`, bad.slice(0, 5).map(([k, v]) => `${k}:${v.status}`).join(' '));
