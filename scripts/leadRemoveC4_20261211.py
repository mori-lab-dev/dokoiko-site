#!/usr/bin/env python3
"""リード外し④（2026-12-11・本人の判断。案C の書き直しを公開したあと、別に公開する）。
対象: 案C で説明文の1文目を書き直した旅先（logs/lead_c_20261211/rewrite_table.json の 139）から、HOLD を除いたもの。
HOLD（リードを残す）: 書き直した1文目の数字が、別のページか同じページの別の箇所と食い違っているもの（12/11 の機械の拾い出し・直すかは本人が一覧を見て決める）。
やること: src/data/articles/<id>.json の lead を空文字にするだけ（本文・見出し・title・画像・リンクは触らない）。②・③と同じ。
検査: ②と同じ checks（leadRemoveC2_20261211.checks。②の EXCLUDE の理由は書き直す前の1文目のものなので使わない）。
      meta はページと同じ関数（scripts/metaOfDescriptions.mjs → src/lib/metaDescription.mjs）で作る。meta に所要時間の文が残るページも NG（③と同じ関数）。
      冒頭（説明文の1文目）が、rewrite_table の書き直しと一字も違わないことも確かめる（案C の公開の前に流すと NG になる）。

  python3 scripts/leadRemoveC4_20261211.py --dry   表と検査だけ（書かない）
  python3 scripts/leadRemoveC4_20261211.py         書く
出力: logs/lead_c4_20261211/table.json・table.tsv
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_argv = sys.argv
sys.argv = [sys.argv[0], "--dry"]
spec = importlib.util.spec_from_file_location("c3", ROOT / "scripts" / "leadRemoveC3_20261211.py")
C3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C3)   # ③の meta の作り方・所要時間の判定・②の検査をそのまま使う（書き写さない）
sys.argv = _argv
C2, C1 = C3.C2, C3.C1
DRY = "--dry" in sys.argv
OUT = ROOT / "logs" / "lead_c4_20261211"
HOLD = {
    "miyajima": "1文目の『標高433mの弥山』が、同じページの記事の見出し『535m』と食い違う",
    "rausu": "1文目の『標高1661mの羅臼岳』が、gen_北海_岩尾別温泉 の『1660m』と食い違う",
    "gen_北海_岩尾別温泉": "1文目の『標高1660mの羅臼岳』が、rausu の『1661m』と食い違う",
}
REWRITE = {r["id"]: r for r in json.load(open(ROOT / "logs" / "lead_c_20261211" / "rewrite_table.json", encoding="utf-8"))}


def main():
    D = {d["id"]: d for d in json.load(open(ROOT / "src/data/destinations.json", encoding="utf-8"))}
    rows, held = [], []
    for pid in sorted(REWRITE):
        if pid in HOLD:
            held.append({"id": pid, "why": HOLD[pid]}); continue
        f = ROOT / "src/data/articles" / f"{pid}.json"
        if pid not in D or not f.exists():
            held.append({"id": pid, "why": "旅先か記事が無い"}); continue
        a = json.load(open(f, encoding="utf-8"))
        if not a.get("lead"):
            held.append({"id": pid, "why": "リードがもう無い"}); continue
        rows.append((pid, f, a, D[pid], C1.first_sentence(D[pid].get("description") or "")))
    M0 = C3.metas([{"id": pid, "description": d["description"], "lead": a["lead"]} for pid, f, a, d, first in rows])
    M1 = C3.metas([{"id": pid, "description": d["description"], "lead": ""} for pid, f, a, d, first in rows])
    tt = C3.travel_time_left([M1[pid]["text"] for pid, *_ in rows])
    table = []
    for (pid, f, a, d, first), left in zip(rows, tt):
        m0, m1 = M0[pid]["text"], M1[pid]["text"]
        prob = [x for x in C2.checks(d, first, m0, m1, "__none__")]
        if left:
            prob.append("meta に所要時間の文が残る")
        if first != REWRITE[pid]["proposal"]:
            prob.append("冒頭が案C の書き直しと違う（案C が入っていない）")
        # meta の出どころが seo 欄のページは、リードを外しても meta は変わらない（seo 欄が先・②と同じ扱いで NG にはしない。数は下に出す）
        table.append({"id": pid, "name": d["name"], "pref": d["prefecture"], "lead_now": a["lead"], "opening_after": first,
                      "meta_now": m0, "meta_after": m1, "meta_src_after": M1[pid]["src"], "problems": prob})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "table.json").write_text(json.dumps({"rows": table, "held": held}, ensure_ascii=False, indent=1))
    with open(OUT / "table.tsv", "w", encoding="utf-8") as w:
        w.write("id\t旅先\t今の冒頭（リード）\t外したあとの冒頭\t今の meta\t外したあとの meta\t検査\n")
        for t in table:
            w.write("\t".join([t["id"], t["name"], t["lead_now"], t["opening_after"], t["meta_now"], t["meta_after"], "・".join(t["problems"]) or "OK"]) + "\n")
    bad = [t for t in table if t["problems"]]
    print(f"案C の書き直し {len(REWRITE)}・残す {len(held)}・外す対象 {len(table)}・検査で引っかかる {len(bad)}・"
          f"meta が変わる {sum(t['meta_now'] != t['meta_after'] for t in table)}・meta が seo 欄から（変わらない） {sum(t['meta_src_after'] == 'seo' for t in table)}")
    for h in held:
        print("   残す:", h["id"], h["why"])
    for t in bad[:40]:
        print("  ", t["id"], t["problems"], "|", t["opening_after"][:40])
    if DRY:
        return
    if bad:
        raise SystemExit("✗ 検査で引っかかるページがある。書かない")
    n = 0
    for pid, f, a, d, first in rows:
        raw = f.read_text(encoding="utf-8")
        old = json.dumps(a["lead"], ensure_ascii=False)
        if raw.count(f'"lead": {old}') != 1:
            raise SystemExit(f"✗ {pid}: lead の行が1つに定まらない。書かない")
        f.write_text(raw.replace(f'"lead": {old}', '"lead": ""', 1), encoding="utf-8")
        n += 1
    print(f"書いた: {n} ファイル（lead を空文字に）")


if __name__ == "__main__":
    main()
