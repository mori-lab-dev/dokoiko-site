#!/usr/bin/env python3
"""12/11 の調べの 5（英単語が混ざって崩れた文）の直し（2026-12-14・本人の判断。案C と一緒に公開する）。
データを直すのは2か所だけ:
  - gen_北海_イワケシ山 の記事のリード: 崩れた文（「北海道の道東、標高1,pancake——じゃなくて、1,leware——」と、それを受ける「いや、正直に言う。」）を消す。標高の数字は書き足さない
  - naoshima の説明文: 「ANDO MUSEAM」→「ANDO MUSEUM」
住所（伊勢崎・御代田・龍野）と電話番号（倉吉の xxxx）は、データを残したまま、旅先ページの表示だけを止める（src/lib/infoHide.mjs の表）。
雲仙「Mt.Resort 雲仙九州ホテル」はそのまま。

  python3 scripts/fixBroken5_20261214.py --dry   どこを直すかだけ
  python3 scripts/fixBroken5_20261214.py         書く
"""
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DRY = "--dry" in sys.argv


def article(pid):
    for f in (ROOT / "src/data/articles").glob("*.json"):
        if unicodedata.normalize("NFC", f.name) == f"{pid}.json":
            return f
    raise SystemExit(f"✗ {pid} の記事が無い")


EDITS = [
    (article("gen_北海_イワケシ山"), '"lead": "北海道の道東、標高1,pancake——じゃなくて、1,leware——\\nいや、正直に言う。\\nイワケシ山は、', '"lead": "イワケシ山は、'),
    (ROOT / "src/data/destinations.json", "ANDO MUSEAM", "ANDO MUSEUM"),
]

for f, old, new in EDITS:
    raw = f.read_text(encoding="utf-8")
    n = raw.count(old)
    print(f"{f.relative_to(ROOT)}: {n} か所  {old[:40]} → {new[:40]}")
    if n != 1:
        raise SystemExit("✗ 1か所に定まらない。書かない")
    if not DRY:
        f.write_text(raw.replace(old, new, 1), encoding="utf-8")
print("下見（書いていない）" if DRY else "書いた")
