#!/usr/bin/env node
/** applyOuenCarfreeRecheck20261208.mjs — 応援割・車なし旅の出典の取り直し（2026-12-08）の結果を適用する。
 *  変更なし → 確認日を 2026年12月8日 に。変更あり → 公式の記載に合わせて本文を直し、確認日を更新（制度の状態の変更は自動では直さず「手で直す」一覧へ）。
 *  確認できず → 日付も本文も変えない（一覧に残す）。使い方: node scripts/applyOuenCarfreeRecheck20261208.mjs [--dry] */
import fs from 'fs';
const DRY = process.argv.includes('--dry');
const NEW = '2026年12月8日';
const dir = 'logs/ouen_carfree_20261208';
const items = JSON.parse(fs.readFileSync(`${dir}/items.json`, 'utf8'));
const res = new Map();
for (let g = 1; g <= 6; g++) { const f = `${dir}/results/g${g}.json`; if (fs.existsSync(f)) for (const r of JSON.parse(fs.readFileSync(f, 'utf8'))) res.set(r.id, r); }
const log = [], manual = [], unconfirmed = [], missing = [];
let ts = fs.readFileSync('src/data/ouenWari.ts', 'utf8');
const lit = (s, dq) => dq ? JSON.stringify(s) : "'" + s.replace(/\\/g, '\\\\').replace(/'/g, "\\'") + "'";
const used = new Set();
function blockOf(slug) { const s0 = ts.indexOf(`slug: '${slug}'`); if (s0 < 0) throw new Error('slug が無い ' + slug); const n = ts.indexOf("slug: '", s0 + 10); return [s0, n < 0 ? ts.length : n]; }
function setChecked(from, to) { // from 以降の最初の checked: "…" の日付を NEW にする。to を超えたらエラー
  const m = /checked:\s*(['"])([^'"]*)\1/g; m.lastIndex = from; const r = m.exec(ts); if (!r || r.index > to) throw new Error('checked が見つからない');
  const start = r.index + r[0].indexOf(r[1]) + 1; ts = ts.slice(0, start) + NEW + ts.slice(start + r[2].length); }
for (const it of items) {
  if (it.種類 === '車なし旅' || it.種類 === '車なし旅（ページ）') continue;
  const r = res.get(it.id);
  if (!r) { missing.push(it.id); continue; }
  if (r.判定 === '確認できず') { unconfirmed.push({ id: it.id, 制度: it.制度, 項目: it.項目, 理由: r.理由 }); continue; }
  const [b0, b1] = blockOf(it.slug);
  if (it.種類 === '応援割（制度）') {
    if (r.判定 === '変更あり') { manual.push({ id: it.id, 制度: it.制度, 理由: r.理由, 公式の値: r.公式の値 }); continue; }
    setChecked(b0, b1); log.push({ id: it.id, 判定: r.判定 }); continue;
  }
  const body = it.raw.body ?? it.raw.text; let pos = -1, dq = false;
  for (const useDq of [false, true]) { const L = lit(body, useDq); let from = b0; for (;;) { const i = ts.indexOf(L, from); if (i < 0 || i >= b1) break; if (!used.has(i)) { pos = i; dq = useDq; break; } from = i + 1; } if (pos >= 0) break; }
  if (pos < 0) throw new Error('body の位置が見つからない ' + it.id);
  used.add(pos);
  let end = pos + lit(body, dq).length;
  if (r.判定 === '変更あり') { const nl = lit(r.新しい記載, dq); ts = ts.slice(0, pos) + nl + ts.slice(end); end = pos + nl.length; used.add(pos); }
  setChecked(end, b1);
  log.push({ id: it.id, 判定: r.判定, 前: r.判定 === '変更あり' ? body : undefined, 後: r.判定 === '変更あり' ? r.新しい記載 : undefined, 理由: r.理由 });
}
// 車なし旅（destinations.json の carFree）
const dests = JSON.parse(fs.readFileSync('src/data/destinations.json', 'utf8'));
for (const it of items.filter((i) => i.種類 === '車なし旅')) {
  const r = res.get(it.id); if (!r) { missing.push(it.id); continue; }
  if (r.判定 === '確認できず') { unconfirmed.push({ id: it.id, 制度: it.制度, 項目: it.項目, 理由: r.理由 }); continue; }
  const d = dests.find((x) => x.id === it.slug); const item = d.carFree.items.find((x) => x.label === it.項目 && x.body === it.値);
  if (!item) throw new Error('項目が見つからない ' + it.id);
  if (r.判定 === '変更あり') { item.body = r.新しい記載; }
  item.checked = NEW;
  log.push({ id: it.id, 判定: r.判定, 前: r.判定 === '変更あり' ? it.値 : undefined, 後: r.判定 === '変更あり' ? r.新しい記載 : undefined, 理由: r.理由 });
}
for (const d of dests) { const c = d.carFree; if (c && c.items?.length && c.items.every((x) => x.checked === NEW) && c.checked !== NEW) c.checked = NEW; }
if (!DRY) { fs.writeFileSync('src/data/ouenWari.ts', ts); fs.writeFileSync('src/data/destinations.json', JSON.stringify(dests, null, 2) + '\n'); }
fs.writeFileSync(`${dir}/changes.json`, JSON.stringify({ 適用: log, 手で直す: manual, 確認できず: unconfirmed, 結果なし: missing }, null, 1));
console.log(`適用 ${log.length}（変更あり ${log.filter((l) => l.前).length}）／手で直す ${manual.length}／確認できず ${unconfirmed.length}／結果なし ${missing.length}${DRY ? '（dry-run）' : ''}`);
