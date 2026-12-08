#!/usr/bin/env node
/**
 * auditImageCredits.mjs — 画像の決まり（2026-12-08）の検査: 撮影者・ライセンス（imageCredit）が無い旅先の画像を、どこにも表示していないか。
 *   データ: 旅先の写真（public/images/<id>/main.jpg・<id>.jpg）が置いてあるのに imageCredit が無い／見どころ・記事の画像に imageCredit が無い
 *   出力: dist/ の HTML と dist/data/destinations.json が、クレジットの無い旅先の画像（/images/<id>/…・/images/spots/…）を参照していないか
 * 表示側の判定は src/lib/imagePolicy.mjs。ここでは判定を書き写さず、同じ関数を使う。
 * usage: node scripts/auditImageCredits.mjs [--dist]
 */
import fs from 'fs';
import path from 'path';
import { hasCredit, creditedHero, creditedSpotImage } from '../src/lib/imagePolicy.mjs';
const dests = JSON.parse(fs.readFileSync('src/data/destinations.json', 'utf8'));
const allowed = new Set(); const bad = [];
for (const d of dests) {
  const h = creditedHero(d); if (h) allowed.add(h);
  for (const p of [`images/${d.id}/main.jpg`, `images/${d.id}.jpg`]) if (fs.existsSync(path.join('public', p)) && !hasCredit(d.imageCredit)) bad.push(`データ: ${d.id} の写真 /${p} に imageCredit が無い`);
  for (const s of d.spots || []) {
    if (s && typeof s === 'object' && s.imageUrl) { if (creditedSpotImage(s)) allowed.add(s.imageUrl); else bad.push(`データ: ${d.id} の見どころ「${s.name}」の画像に imageCredit が無い`); }
  }
}
for (const f of fs.readdirSync('src/data/articles')) {
  const a = JSON.parse(fs.readFileSync(path.join('src/data/articles', f), 'utf8'));
  for (const g of a.groups || []) for (const s of g.sections || []) {
    if (s.imageUrl) { if (hasCredit(s.imageCredit)) allowed.add(s.imageUrl); else bad.push(`データ: 記事 ${f} の「${s.title}」の画像に imageCredit が無い`); }
  }
}
let distChecked = 0;
if (process.argv.includes('--dist') && fs.existsSync('dist/destinations')) {
  const ids = new Set(dests.map((d) => d.id));
  const isDestImg = (u) => /^\/images\/spots\//.test(u) || (/^\/images\/([^/]+)(\/|\.jpg$)/.test(u) && ids.has(decodeURIComponent(u.match(/^\/images\/([^/.]+)/)[1])));
  const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => e.isDirectory() ? walk(path.join(dir, e.name)) : (e.name.endsWith('.html') ? [path.join(dir, e.name)] : []));
  for (const f of walk('dist')) {
    const html = fs.readFileSync(f, 'utf8'); distChecked++;
    for (const m of html.matchAll(/<img[^>]*\ssrc="([^"]+)"/g)) {
      const u = m[1].replace(/^https:\/\/tabidokoiko\.com/, '');
      if (isDestImg(u) && !allowed.has(u)) bad.push(`出力: ${f.replace('dist/', '')} が ${u} を表示（クレジットなし）`);
    }
  }
  if (fs.existsSync('dist/data/destinations.json')) {
    for (const d of JSON.parse(fs.readFileSync('dist/data/destinations.json', 'utf8'))) {
      for (const u of [d.photo, ...(d.images || [])].filter(Boolean)) if (!allowed.has(u)) bad.push(`出力: data/destinations.json の ${d.id} が ${u} を持つ（クレジットなし）`);
      for (const s of d.spots || []) if (s && s.imageUrl && !allowed.has(s.imageUrl)) bad.push(`出力: data/destinations.json の ${d.id} の見どころ画像 ${s.imageUrl}（クレジットなし）`);
    }
  }
}
for (const b of bad.slice(0, 30)) console.log('  ' + b);
console.log(`クレジットの無い画像の表示: ${bad.length}（表示してよい画像 ${allowed.size}・出力の HTML ${distChecked}）`);
process.exit(0);
