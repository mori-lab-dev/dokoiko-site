// 駅の行先表示（デザイン案B・12/15 にネオン感をやめて色と書体を直した版）の確かめ（読むだけ・2026-12-15）。本物の GA には送らない
// 使い方: node dot_check.mjs <URL の頭> <置き場> <作業コピー>
// 1) トップ 390・320・PC: 押す前の「？？？？」の板（地図は点なし）→ 押したあとの旅先名の板・地図の点の位置（公開用データの map と同じ）・ボタンの並び・はみ出し・JS エラー・Noto Sans JP の太字
// 2) 全旅先の名前を 390・320 の板に入れて、2行まで・はみ出しなし（大きさは本番の boardPerLine）
// 3) 全旅先の名前をシェア画像の枠に入れて、2行まで・幅に収まる（大きさと行は本番の fitShareName をそのまま使う）
import fs from 'fs';
import { chromium } from '/Users/moririn/MORI-LAB/projects/dokoiko-site/node_modules/playwright/index.mjs';
const [L, OUT, W] = process.argv.slice(2);
fs.mkdirSync(OUT, { recursive: true });
const { boardPerLine, fitShareName } = await import(`${W}/src/scripts/gachaCore.js`);
const D = JSON.parse(fs.readFileSync(`${W}/src/data/destinations.json`, 'utf8'));
const names = D.map((d) => ({ id: d.id, name: d.displayName || d.name }));
const UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1';
const b = await chromium.launch({ channel: 'chrome', headless: true, args: ['--host-resolver-rules=MAP *.google-analytics.com 127.0.0.1, MAP analytics.google.com 127.0.0.1, MAP *.googletagmanager.com 127.0.0.1, MAP *.doubleclick.net 127.0.0.1'] });
const VIEWS = [['sp390', { viewport: { width: 390, height: 844 }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }], ['sp320', { viewport: { width: 320, height: 640 }, userAgent: UA, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }], ['pc', { viewport: { width: 1280, height: 900 } }]];
let ng = 0;
const log = (ok, s) => { if (!ok) ng++; console.log(`${ok ? 'OK' : 'NG'}  ${s}`); };

for (const [v, o] of VIEWS) {
  const ctx = await b.newContext(o);
  const pg = await ctx.newPage(); const errs = []; pg.on('pageerror', (e) => errs.push(String(e)));
  await pg.goto(`${L}/`, { waitUntil: 'networkidle' });
  await pg.evaluate(() => document.fonts.ready);
  const before = await pg.evaluate(() => ({
    idle: !document.getElementById('idle-board').hidden, result: !document.getElementById('result').hidden,
    name: document.querySelector('#idle-board .db-name').textContent.trim(),
    stay: document.getElementById('idle-stay').textContent, from: document.getElementById('idle-from').textContent,
    mapIdle: !!document.querySelector('#idle-board .db-map svg path'), pinIdle: document.querySelectorAll('#idle-board .db-map svg circle').length,
    bg: getComputedStyle(document.querySelector('#idle-board .db-board')).backgroundColor, nameBg: getComputedStyle(document.querySelector('#idle-board .db-name')).backgroundColor,
    nameFont: getComputedStyle(document.querySelector('#idle-board .db-name')).fontFamily + ' ' + getComputedStyle(document.querySelector('#idle-board .db-name')).fontWeight, over: document.documentElement.scrollWidth,
  }));
  await pg.locator('#idle-board').scrollIntoViewIfNeeded();
  await pg.screenshot({ path: `${OUT}/top_before_${v}.png` });
  // 条件を変えると札と「発」が変わる（引かない）
  await pg.selectOption('#departure-select', '大阪'); await pg.selectOption('#stay-select', '2night');
  const changed = await pg.evaluate(() => ({ stay: document.getElementById('idle-stay').textContent, from: document.getElementById('idle-from').textContent, result: !document.getElementById('result').hidden }));
  await pg.click('#go-btn');
  const DJ = await (await pg.request.get(`${L}/data/destinations.json`)).json();
  await pg.waitForSelector('#result:not([hidden]) #g-name');
  await pg.waitForTimeout(1200);   // 引く演出（約0.6秒）が終わるまで
  const after = await pg.evaluate(() => {
    const n = document.getElementById('g-name'); const cs = getComputedStyle(n);
    return {
      idle: !document.getElementById('idle-board').hidden, name: n.textContent.trim(), font: cs.fontFamily, weight: cs.fontWeight, color: cs.color, size: cs.fontSize,
      pin: (() => { const c = [...document.querySelectorAll('#result .db-map svg circle')].find((x) => x.getAttribute('r') === '22'); return c ? [Number(c.getAttribute('cx')), Number(c.getAttribute('cy'))] : null; })(), pinFill: document.querySelector('#result .db-map svg circle[r="22"]')?.getAttribute('fill'),
      timeColor: document.querySelector('#result .db-time') ? getComputedStyle(document.querySelector('#result .db-time')).color : '', mapW: document.querySelector('#result .db-map').getBoundingClientRect().width, boardBg: getComputedStyle(document.querySelector('#result .db-board')).backgroundColor,
      lines: Math.round((n.getBoundingClientRect().height - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom)) / parseFloat(cs.lineHeight)), fits: n.scrollWidth <= n.clientWidth + 1,
      foot: document.querySelector('#result .db-foot').textContent.replace(/\s+/g, ' ').trim(),
      buttons: [...document.querySelectorAll('#result .g-actions .g-btn')].map((x) => x.textContent.trim()),
      stayLine: document.querySelector('#result .g-stay')?.textContent || '', over: document.documentElement.scrollWidth,
    };
  });
  await pg.locator('#result').scrollIntoViewIfNeeded();
  await pg.screenshot({ path: `${OUT}/top_after_${v}.png` });
  await pg.screenshot({ path: `${OUT}/top_after_${v}_full.png`, fullPage: true });
  log(before.idle && !before.result && before.name === '？？？？' && before.stay === '1泊' && /発$/.test(before.from) && before.mapIdle && before.pinIdle === 0 && before.bg === 'rgb(30, 42, 36)' && before.nameBg === 'rgb(22, 32, 25)' && /Noto Sans JP/.test(before.nameFont) && before.over <= o.viewport.width,
    `${v} 押す前: 板 ${before.idle}・名前 ${before.name}・札 ${before.stay}・${before.from}・地図 ${before.mapIdle}（点 ${before.pinIdle}）・地 ${before.bg}・枠 ${before.nameBg}・${before.nameFont}・横幅 ${before.over}`);
  log(changed.stay === '2泊以上' && changed.from === '大阪 発' && !changed.result, `${v} 条件を変えた: 札 ${changed.stay}・${changed.from}・引いた ${changed.result}`);
  const want = DJ.find((d) => (d.displayName || d.name) === after.name)?.map;
  log(!after.idle && after.name && after.name !== '？？？？' && /Noto Sans JP/.test(after.font) && after.weight === '700' && after.color === 'rgb(244, 241, 232)' && (!after.foot.includes('の目安') || after.timeColor === 'rgb(201, 168, 76)')   /* 所要時間が出せない旅先（700分以上など）は数字も「目安」も出ない */ && after.boardBg === 'rgb(30, 42, 36)' && want && after.pin && after.pin[0] === want.x && after.pin[1] === want.y && after.pinFill === '#C9A84C' && after.mapW > 40 && after.lines <= 2 && after.fits && /の目安$|県$|府$|都$|道$/.test(after.foot) && after.buttons.length >= 4 && !errs.length && after.over <= o.viewport.width,
    `${v} 押した後: ${after.name}（${after.size}・${after.lines}行）・点 ${JSON.stringify(after.pin)}（データ ${JSON.stringify(want)}）・地図の幅 ${Math.round(after.mapW)}・下 ${after.foot}・1行 ${after.stayLine}・ボタン ${after.buttons.join('／')}・JS エラー ${errs.length}・横幅 ${after.over}`);
  // 2) 全旅先の名前を板に入れる（390・320 だけ）
  if (v !== 'pc') {
    const per = names.map((x) => [x.id, x.name, boardPerLine(x.name)]);
    const res = await pg.evaluate((per) => {
      const n = document.getElementById('g-name'); n.classList.remove('spin');
      const lh = () => parseFloat(getComputedStyle(n).lineHeight);
      const bad = []; let max2 = 0, minSize = 999;
      for (const [id, name, p] of per) {
        n.textContent = name; n.style.setProperty('--per', String(p));
        const cs2 = getComputedStyle(n); const lines = Math.round((n.getBoundingClientRect().height - parseFloat(cs2.paddingTop) - parseFloat(cs2.paddingBottom)) / lh());
        const size = parseFloat(getComputedStyle(n).fontSize); minSize = Math.min(minSize, size);
        if (lines === 2) max2++;
        if (lines > 2 || n.scrollWidth > n.clientWidth + 1) bad.push(`${id} ${name} ${lines}行 ${size}px`);
      }
      return { bad, max2, minSize, over: document.documentElement.scrollWidth };
    }, per);
    log(!res.bad.length && res.over <= o.viewport.width, `${v} 全${names.length}旅先の名前: 3行以上かはみ出し ${res.bad.length}・2行 ${res.max2}・いちばん小さい字 ${res.minSize}px ${res.bad.slice(0, 5).join(' ／ ')}`);
  }
  await ctx.close();
}

// 3) シェア画像の名前（本番の fitShareName を、Noto Sans JP の太字の canvas の幅で）
{
  const pg = await b.newPage();
  await pg.goto(`${L}/`, { waitUntil: 'networkidle' });
  const res = await pg.evaluate(async ({ src, names }) => {
    const fitShareName = new Function(`return (${src.replace(/^export\s+/, '')})`)();
    await document.fonts.load("700 190px 'Noto Sans JP'", names.map((x) => x.name).join(''));
    const sans = "'Noto Sans JP','Hiragino Sans','Yu Gothic',sans-serif";
    const g = document.createElement('canvas').getContext('2d');
    const maxW = (1200 - 48 - 260 - 40 - 48) - 56, maxH = 330 - 36;
    const bad = []; let two = 0, minSize = 999; const big = [];
    for (const { id, name } of names) {
      const m = (t, px) => { g.font = `700 ${px}px ${sans}`; return g.measureText(t).width; };
      const f = fitShareName(name, m, { maxW, maxH });
      if (f.lines.length === 2) two++;
      minSize = Math.min(minSize, f.size);
      const wmax = Math.max(...f.lines.map((l) => m(l, f.size)));
      if (f.lines.length > 2 || wmax > maxW || f.size * 1.05 * f.lines.length > maxH) bad.push(`${id} ${name} ${f.size}px ${f.lines.length}行`);
      if (big.length < 3 && f.lines.length === 2) big.push(`${name}→${f.lines.join('／')} ${f.size}px`);
    }
    return { bad, two, minSize, big, dot: document.fonts.check("700 190px 'Noto Sans JP'", '鎌倉') };
  }, { src: fitShareName.toString(), names });
  log(!res.bad.length && res.dot, `シェア画像 全${names.length}旅先の名前: 収まらない ${res.bad.length}・2行 ${res.two}・いちばん小さい字 ${res.minSize}px・Noto Sans JP 太字 ${res.dot}・例 ${res.big.join(' ／ ')} ${res.bad.slice(0, 5).join(' ／ ')}`);
}
await b.close();
console.log('NG', ng);
process.exit(ng ? 1 : 0);
