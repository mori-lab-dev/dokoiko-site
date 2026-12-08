#!/usr/bin/env node
/** applyOuenUnconfirmedFix20261208.mjs — 取り直しで公式に確認できなかった9項目を、本人の決定（A・2026-12-08）で直す。
 *  公式で確認できた部分だけを残し、確認できない文・数字を本文から外し、確認日を 2026年12月8日 にする。新しい事実は足さない。
 *  外した文は logs/ouen_carfree_20261208/removed_sentences.json に残す。日向又温泉 #3 は時刻表 PDF の表で確定できたので、本文は変えず確認日だけ更新。 */
import fs from 'fs';
const NEW = '2026年12月8日', dir = 'logs/ouen_carfree_20261208';
const items = new Map(JSON.parse(fs.readFileSync(`${dir}/items.json`, 'utf8')).map((i) => [i.id, i]));
let ts = fs.readFileSync('src/data/ouenWari.ts', 'utf8');
const dests = JSON.parse(fs.readFileSync('src/data/destinations.json', 'utf8'));
const removed = [];
const lit = (s, dq) => dq ? JSON.stringify(s) : "'" + s.replace(/\\/g, '\\\\').replace(/'/g, "\\'") + "'";
function blockOf(slug) { const s0 = ts.indexOf(`slug: '${slug}'`); const n = ts.indexOf("slug: '", s0 + 10); return [s0, n < 0 ? ts.length : n]; }
function setChecked(from, to) { const m = /checked:\s*(['"])([^'"]*)\1/g; m.lastIndex = from; const r = m.exec(ts); if (!r || r.index > to) throw new Error('checked が見つからない'); const st = r.index + r[0].indexOf(r[1]) + 1; ts = ts.slice(0, st) + NEW + ts.slice(st + r[2].length); }
// 応援割の項目: 古い本文 → 新しい本文（外すだけ）
const EDITS = {
  'kagoshima-fukko#5': { remove: ['鹿児島県の公式トップのOTA欄ではじゃらんnetが10月14日10時発売と表示されており、両者の関係は公式の記載では確認できません。'], replace: [['（11月10日に取得）', '（12月8日に取得）']] },
  'kagoshima-fukko#6': { remove: ['観光庁のページも「熊本県・鹿児島県は60％」としています。'] },
  'miyazaki-oen#15': { remove: ['自分で手配した旅行商品は割引の対象外で、'] },
  'kumamoto-oen#10': { remove: ['デイユース利用も割引の対象外です。'] },
  'kumamoto-oen#11': { remove: ['宿泊等の予約は受け付けていません。'] },
  'oita-oen#10': { remove: ['宿泊等の予約は受け付けていません。'] },
};
for (const [id, e] of Object.entries(EDITS)) {
  const it = items.get(id); const old = it.raw.body; let nb = old;
  for (const r of e.remove ?? []) { if (!nb.includes(r)) throw new Error(`外す文が本文に無い ${id}`); nb = nb.replace(r, ''); removed.push({ id, 外した文: r }); }
  for (const [a, b] of e.replace ?? []) { if (!nb.includes(a)) throw new Error(`置換が本文に無い ${id}`); nb = nb.replace(a, b); }
  const [b0, b1] = blockOf(it.slug); let pos = -1, dq = false;
  for (const d of [false, true]) { const i = ts.indexOf(lit(old, d), b0); if (i >= 0 && i < b1) { pos = i; dq = d; break; } }
  if (pos < 0) throw new Error('本文の位置が見つからない ' + id);
  const end = pos + lit(old, dq).length; const nl = lit(nb, dq);
  ts = ts.slice(0, pos) + nl + ts.slice(end); setChecked(pos + nl.length, b1);
}
// 鹿児島 かごしま観光応援割（終了した制度）: 公式サイトが取得できず、終了日の 10月13日 は今日は公式で確認できない → endsOn を外し、確認日を更新
{ const [b0, b1] = blockOf('kagoshima-oen'); const m = /\n\s*endsOn: '2026-10-13',/.exec(ts.slice(b0, b1)); if (!m) throw new Error('endsOn が無い'); const i = b0 + m.index; ts = ts.slice(0, i) + ts.slice(i + m[0].length); const [c0, c1] = blockOf('kagoshima-oen'); setChecked(c0, c1);
  removed.push({ id: 'kagoshima-oen#scheme', 外した文: "endsOn: '2026-10-13'（終了日のデータ項目）" }); }
// 車なし旅
function carfree(slug, label, fn) { const d = dests.find((x) => x.id === slug); const it = d.carFree.items.find((x) => x.label === label); if (!it) throw new Error('項目が無い ' + slug + label); fn(it); it.checked = NEW; if (d.carFree.items.every((x) => x.checked === NEW)) d.carFree.checked = NEW; }
carfree('niche_大分_3', '最寄りのIC', (it) => { const r = '竹田市観光ツーリズム協会の案内では、湯布院ICから長湯温泉まで車で約40分、長湯温泉から大分ICまで車で約25分で、出典によって数字が異なります。'; if (!it.body.includes(r)) throw new Error('外す文が無い'); it.body = it.body.replace(r, '').trim(); removed.push({ id: 'niche_大分_3#4', 外した文: r }); });
carfree('hinoemata-onsen', '特急リバティ会津の所要時間', () => { /* 本文は変えない（時刻表 PDF の表で確定: 浅草発→会津田島着 101号 6:30→9:42・113号 9:30→12:38・119号 11:00→14:09・131号 14:30→17:42 = 3時間12分・8分・9分・12分） */ });
fs.writeFileSync('src/data/ouenWari.ts', ts);
fs.writeFileSync('src/data/destinations.json', JSON.stringify(dests, null, 2) + '\n');
fs.writeFileSync(`${dir}/removed_sentences.json`, JSON.stringify(removed, null, 1) + '\n');
console.log('外した', removed.length, '件');
