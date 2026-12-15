#!/usr/bin/env python3
"""月曜のカード（旅先ガチャの回）を、作業コピーの道具で作って見本の置き場に書く（読むだけ・2026-12-15）。
使い方: DOKOIKO_SITE_DIR=<サイトの作業コピー> python3 -I? （-I は使わず）mon_driver.py <MORI-LAB の作業コピー> <出力の根> <日付...>
本番と同じ道: marketing_gacha.pick（gachaPick.mjs）→ meta_of → make_mon_gacha → emit（安全検索・メタデータ確認つき）。
"""
import sys
from datetime import date
from pathlib import Path

ML, OUT, *days = sys.argv[1:]
sys.path.insert(0, str(Path(ML) / "scripts"))
import marketing_common as mc  # noqa: E402
import marketing_gacha as gacha  # noqa: E402
import marketing_images as mi  # noqa: E402

mc.set_allow_no_denylist(True)
for ds in days:
    day = date.fromisoformat(ds)
    g = gacha.pick(day)
    if not g or not g.get("ok"):
        print(ds, "引けない", g)
        continue
    meta = gacha.meta_of(g)
    cards, why = mi.make_mon_gacha(meta)
    print(ds, meta["from"], meta["name"], meta["pref"], meta["label"], "→", cards[0]["name"], why or "")
    c = cards[0]
    print("  claims", c["claims"], "texts", c["texts"])
    print("  hits", mi.check(c))
    mi.emit(cards, day, Path(OUT), False)
