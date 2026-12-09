// 本番（tabidokoiko.com）が main の先頭から作られているかの検査（2026-11-17・2026-12-09 改）。読み取りのみ（git の参照を読むだけ・fetch しない）。
//   本番の /build-info.json の sha と、ローカルの main の先頭を比べる。
//   終了コード 0 = 一致（または、ビルドに関わるファイルの差分が無い／公開直後で main の ff 待ち）／ 1 = 食い違い・main 以外のブランチ・読めない
// usage: node scripts/checkProdSha.mjs [--grace-hours 24] [--main-ref main]   （--main-ref は試験用: main の代わりに比べる参照）
//
// 2026-12-09 の改め:
//   - 公開（scripts/publish_dokoiko.py）はクリーンな worktree を --detach で作ってビルドするので、build-info.json の branch は必ず "HEAD" になる。
//     12/8 の週次点検は、SHA が main の先頭と一致していたのに「main 以外のブランチ（HEAD）」で失敗した（誤警報）。
//     → ブランチ名は "main" か "HEAD"（detached）なら SHA の系統だけで判定する。それ以外の名前付きブランチは今までどおり失敗。
//   - 公開の手順は「--ref <枝> で公開 → 確認 → main を ff して push」。公開から ff までの間は、本番の SHA が main より新しい（main の子孫）。
//     → 本番の SHA が main の子孫（ff で入る）で、公開（build-info.json の Last-Modified）から --grace-hours（既定 24 時間）以内なら合格扱いにして、注意を1行出す。
//       24 時間を過ぎても main に入っていなければ失敗（ff の忘れ）。main から分かれた系統（ff で入らない）は今までどおり失敗。
// 変更前の版: logs/weekly/checkProdSha.mjs.before_20261209
import path from 'path'; import { fileURLToPath } from 'url'; import { execFileSync } from 'child_process';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const git = (...a) => execFileSync('git', a, { cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
const args = process.argv.slice(2);
const GRACE_H = Number(args.includes('--grace-hours') ? args[args.indexOf('--grace-hours') + 1] : 24);
let prod, lastMod = null;
try {
  const r = await fetch('https://tabidokoiko.com/build-info.json', { headers: { 'user-agent': 'dokoiko-weekly-check' }, signal: AbortSignal.timeout(30000) });
  if (!r.ok) { console.log(`❌ 本番の build-info.json が読めない（HTTP ${r.status}）。本番がこの仕組みの入ったビルドか確かめる`); process.exit(1); }
  const lm = Date.parse(r.headers.get('last-modified') || '');
  lastMod = Number.isFinite(lm) ? lm : null;
  prod = await r.json();
} catch (e) { console.log(`❌ 本番の build-info.json が読めない（${String(e.message).slice(0, 80)}）`); process.exit(1); }
const MAIN = args.includes('--main-ref') ? args[args.indexOf('--main-ref') + 1] : 'main';
const mainSha = git('rev-parse', MAIN);
const jst = (ms) => new Date(ms).toLocaleString('sv-SE', { timeZone: 'Asia/Tokyo' }).slice(0, 16);
console.log(`本番: ${prod.branch} ${String(prod.sha).slice(0, 8)}（公開 ${lastMod ? jst(lastMod) : '時刻不明'}）/ main の先頭: ${mainSha.slice(0, 8)}`);
if (prod.branch !== 'main' && prod.branch !== 'HEAD') { console.log(`❌ 本番が main 以外のブランチ（${prod.branch}）から作られている`); process.exit(1); }
if (prod.branch === 'HEAD') console.log('（branch が HEAD なのは、公開の仕組みが worktree を --detach で作ってビルドするため。SHA の系統で判定する）');
if (prod.sha === mainSha) { console.log('✅ 本番は main の先頭と一致'); process.exit(0); }
let known = true; try { git('cat-file', '-e', `${prod.sha}^{commit}`); } catch { known = false; }
if (!known) { console.log('❌ 本番の SHA がこのリポジトリに無い'); process.exit(1); }
const isAnc = (a, b) => { try { git('merge-base', '--is-ancestor', a, b); return true; } catch { return false; } };
if (!isAnc(prod.sha, mainSha)) {
  if (isAnc(mainSha, prod.sha)) {
    // 本番が main より新しい（公開したが、まだ main を ff していない）
    const ageH = lastMod ? (Date.now() - lastMod) / 3600000 : null;
    if (ageH != null && ageH <= GRACE_H) { console.log(`✅ 本番は main より新しい（公開から ${ageH.toFixed(1)} 時間・main の ff 待ち。${GRACE_H} 時間を過ぎても入らなければ失敗にする）`); process.exit(0); }
    console.log(`❌ 本番は main より新しいが、公開から ${ageH == null ? '時刻不明' : ageH.toFixed(1) + ' 時間'} たっても main に入っていない（ff して push を忘れている）`); process.exit(1);
  }
  console.log('❌ 本番の SHA が main の履歴に含まれていない（別の系統から作られている）'); process.exit(1);
}
// src/data/jalanWatch.json は見張りが書き換えるデータ（2026-11-17 に対象から外した。ページ側が取得時刻で古さを判定し、24時間を超えると「確認できません」と出す）。
// 変更前の版: logs/quiz_20261117/checkProdSha.mjs.before
const diff = git('diff', '--name-only', prod.sha, mainSha, '--', 'src', 'public', 'package.json', 'package-lock.json', 'astro.config.mjs', 'scripts/copyData.js', ':(exclude)src/data/jalanWatch.json').split('\n').filter(Boolean);
if (diff.length) { console.log(`❌ 本番は main より古い（ビルドに関わるファイルの差分 ${diff.length}件。例: ${diff.slice(0, 3).join(', ')}）`); process.exit(1); }
console.log('✅ 本番の SHA は main の先頭と違うが、ビルドに関わるファイルの差分は無い');
process.exit(0);
