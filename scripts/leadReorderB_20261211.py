#!/usr/bin/env python3
"""案B（2026-12-11・本人の判断）: 説明文（dest.description）の中で、リード外し②と同じ検査を通る導入文を先頭に並べ替える。
文を足さない・言い換えない・消さない（文の並びだけを変える）。リードはこのスクリプトでは触らない（外すのは別の回）。

対象: 記事にリードが残るページのうち、比べる相手の19（12/31 まで触らない）と、案A の203（1文目は導入文・meta の所要時間で外したもの）を除く、
      1文目が「導入文と言えない」「体験風」「②の検査で外れた」ページ。
選び方: 2文目から順に見て、最初に次の全部を通る文を先頭に移す。残りの文は元の順のまま。
  - ②と同じ導入文の判定（指示語で始まらない・体験風でない・場所の語がある）
  - ②と同じ検査（leadRemoveC2_20261211.checks。EXCLUDE の理由は除く）。meta は並べ替えたあとの説明文から、ページと同じ関数
    （src/lib/metaDescription.mjs。案A の「所要時間の文を飛ばす」を含む）で作る（scripts/metaOfDescriptions.mjs を呼ぶ）
  通る文が無いページは案C（書き直し案の表）に回す。
確かめ（書く前に全件）: 並べ替えの前後で、文の集まりが同じ（足した・消した・変えた文が無い）・文字数が同じ。

  python3 scripts/leadReorderB_20261211.py --dry   表と検査だけ（書かない）
  python3 scripts/leadReorderB_20261211.py         destinations.json の description を書き換える
出力: logs/lead_b_20261211/table.json・table.tsv（案B）、logs/lead_b_20261211/to_c.json（案C に回すページ）
"""
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_argv = sys.argv
sys.argv = [sys.argv[0], "--dry"]
spec = importlib.util.spec_from_file_location("c2", ROOT / "scripts" / "leadRemoveC2_20261211.py")
C2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C2)   # ②の規則・検査をそのまま使う（書き写さない）
sys.argv = _argv
C1, L = C2.C1, C2.L
DRY = "--dry" in sys.argv
OUT = ROOT / "logs" / "lead_b_20261211"
PLAN_A = {k for k, v in C2.EXCLUDE.items() if "所要時間" in v}
CHECKFAIL = {k for k, v in C2.EXCLUDE.items() if "所要時間" not in v}


def sentences(desc):
    return [s for _, s in (L.split_sentences(desc) or []) if s]


def is_intro(s):
    return bool(s) and not C1.DEM.match(s) and not L.classify(s) and bool(C1.INTRO.search(s))


def metas(items):
    r = subprocess.run(["node", str(ROOT / "scripts" / "metaOfDescriptions.mjs")], input=json.dumps(items, ensure_ascii=False),
                       capture_output=True, text=True, check=True, cwd=ROOT)
    return {(x["id"], i["description"]): x for x, i in zip(json.loads(r.stdout), items)}


def main():
    D = {d["id"]: d for d in json.load(open(ROOT / "src/data/destinations.json", encoding="utf-8"))}
    pages = []
    for f in sorted((ROOT / "src/data/articles").glob("*.json")):
        pid = f.stem
        if pid not in D or pid in C2.CONTROL or pid in PLAN_A:
            continue
        if not json.load(open(f, encoding="utf-8")).get("lead"):
            continue
        d = D[pid]
        desc = d.get("description") or ""
        ss = sentences(desc)
        first = ss[0] if ss else ""
        if pid in CHECKFAIL:
            why = "②の検査で外れた（" + C2.EXCLUDE[pid].replace("検査: ", "") + "）"
        elif not desc:
            why = "説明文が無い"
        elif L.classify(first):
            why = "体験風"
        elif C1.DEM.match(first) or not C1.INTRO.search(first):
            why = "導入文と言えない"
        else:
            continue   # 1文目が導入文（②で外し済み）
        pages.append((pid, d, desc, ss, first, why))
    # 並べ替えの案（2文目以降の導入文ごと）と、その meta をまとめて出す
    items = []
    for pid, d, desc, ss, first, why in pages:
        if "\n" in desc or "".join(ss) != desc:
            continue
        for i, s in enumerate(ss[1:], 1):
            if is_intro(s):
                items.append({"id": pid, "description": s + "".join(x for j, x in enumerate(ss) if j != i), "lead": ""})
    M = metas(items) if items else {}
    table, to_c = [], []
    for pid, d, desc, ss, first, why in pages:
        pick = None
        if "\n" not in desc and "".join(ss) == desc:
            for i, s in enumerate(ss[1:], 1):
                if not is_intro(s):
                    continue
                nd = s + "".join(x for j, x in enumerate(ss) if j != i)
                m = M[(pid, nd)]
                prob = [p for p in C2.checks(d, s, "", m["text"], "__none__") if not p.startswith("外す")]
                if not prob:
                    pick = {"moved_from": i + 1, "opening_after": s, "desc_after": nd, "meta_after": m["text"]}
                    break
        row = {"id": pid, "name": d["name"], "pref": d.get("prefecture", ""), "why": why, "opening_now": first, "desc_now": desc}
        if pick:
            # 確かめ: 文の集まりが同じ・文字数が同じ
            assert Counter(sentences(pick["desc_after"])) == Counter(ss), pid
            assert len(pick["desc_after"]) == len(desc), pid
            table.append({**row, **pick})
        else:
            to_c.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "table.json").write_text(json.dumps(table, ensure_ascii=False, indent=1))
    (OUT / "to_c.json").write_text(json.dumps(to_c, ensure_ascii=False, indent=1))
    with open(OUT / "table.tsv", "w", encoding="utf-8") as w:
        w.write("id\t旅先\t県\t今の1文目の理由\t今の1文目\t先頭に移す文（元の何文目）\t並べ替えたあとの meta\n")
        for t in table:
            w.write("\t".join([t["id"], t["name"], t["pref"], t["why"], t["opening_now"], f'{t["opening_after"]}（{t["moved_from"]}文目）', t["meta_after"]]) + "\n")
    by = lambda rows: dict(Counter(r["why"].split("（")[0] for r in rows))
    print(f"対象 {len(pages)}・並べ替える（案B） {len(table)} {by(table)}・案C に回す {len(to_c)} {by(to_c)}")
    print(f"確かめ: 全 {len(table)} 件で、文の集まりと文字数が並べ替えの前後で同じ")
    if DRY:
        return
    raw = (ROOT / "src/data/destinations.json").read_text(encoding="utf-8")
    n = 0
    for t in table:
        old = json.dumps(t["desc_now"], ensure_ascii=False)
        new = json.dumps(t["desc_after"], ensure_ascii=False)
        key = f'"description": {old}'
        if raw.count(key) != 1:
            raise SystemExit(f"✗ {t['id']}: description の行が1つに定まらない。書かない")
        raw = raw.replace(key, f'"description": {new}', 1)
        n += 1
    (ROOT / "src/data/destinations.json").write_text(raw, encoding="utf-8")
    print(f"書いた: {n} 旅先の description（並べ替え）")


if __name__ == "__main__":
    main()
