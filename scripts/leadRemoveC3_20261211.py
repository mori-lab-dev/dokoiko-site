#!/usr/bin/env python3
"""リード外し③（2026-12-11・本人の判断。案A の公開のあと、別に公開する）。
対象: ②（leadRemoveC2_20261211.py）で「外すと meta に所要時間の文が入る」として外したページ（EXCLUDE の所要時間の理由）。
      案A（src/lib/metaDescription.mjs: 説明文から meta を作るとき、所要時間の文が入る場合は飛ばす）が入ると、この理由が消える。
やること: src/data/articles/<id>.json の lead を空文字にするだけ（本文・見出し・title・画像・リンクは触らない）。②と同じ。
検査: ②と同じ checks（leadRemoveC2_20261211.checks）。meta はページと同じ関数（scripts/metaOfDescriptions.mjs → src/lib/metaDescription.mjs）で作る。
      ②の C1.meta は案A の前の作り方の写しなので、ここでは使わない。meta に所要時間の文が残るページも NG にする。

  python3 scripts/leadRemoveC3_20261211.py --dry   表と検査だけ（書かない）
  python3 scripts/leadRemoveC3_20261211.py         書く
出力: logs/lead_c3_20261211/table.json・table.tsv
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_argv = sys.argv
sys.argv = [sys.argv[0], "--dry"]
spec = importlib.util.spec_from_file_location("c2", ROOT / "scripts" / "leadRemoveC2_20261211.py")
C2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C2)   # ②の規則・検査をそのまま使う（書き写さない）
sys.argv = _argv
C1 = C2.C1
DRY = "--dry" in sys.argv
OUT = ROOT / "logs" / "lead_c3_20261211"
TARGET = sorted(k for k, v in C2.EXCLUDE.items() if "所要時間" in v)


def metas(items):
    r = subprocess.run(["node", str(ROOT / "scripts" / "metaOfDescriptions.mjs")], input=json.dumps(items, ensure_ascii=False),
                       capture_output=True, text=True, check=True, cwd=ROOT)
    return {x["id"]: x for x in json.loads(r.stdout)}


def travel_time_left(texts):
    # 判定もページと同じ関数（書き写さない）。node のモジュールを一時の .mjs で呼ぶ
    tmp = ROOT / "logs" / "lead_c3_20261211" / "_tt.mjs"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text("import fs from 'fs';\nimport { splitSentences, isTravelTimeSentence } from '../../src/lib/metaDescription.mjs';\n"
                   "const a = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
                   "process.stdout.write(JSON.stringify(a.map((t) => splitSentences(t).some(isTravelTimeSentence))));\n")
    r = subprocess.run(["node", str(tmp)], input=json.dumps(texts, ensure_ascii=False), capture_output=True, text=True, check=True, cwd=ROOT)
    tmp.unlink()
    return json.loads(r.stdout)


def main():
    D = {d["id"]: d for d in json.load(open(ROOT / "src/data/destinations.json", encoding="utf-8"))}
    rows = []
    for pid in TARGET:
        f = ROOT / "src/data/articles" / f"{pid}.json"
        if pid not in D or not f.exists():
            continue
        a = json.load(open(f, encoding="utf-8"))
        if not a.get("lead"):
            continue
        rows.append((pid, f, a, D[pid], C1.first_sentence(D[pid].get("description") or "")))
    M0 = metas([{"id": pid, "description": d["description"], "lead": a["lead"]} for pid, f, a, d, first in rows])
    M1 = metas([{"id": pid, "description": d["description"], "lead": ""} for pid, f, a, d, first in rows])
    tt = travel_time_left([M1[pid]["text"] for pid, *_ in rows])
    table = []
    for (pid, f, a, d, first), left in zip(rows, tt):
        m0, m1 = M0[pid]["text"], M1[pid]["text"]
        prob = [x for x in C2.checks(d, first, m0, m1, "__none__")]
        if left:
            prob.append("meta に所要時間の文が残る")
        table.append({"id": pid, "name": d["name"], "pref": d["prefecture"], "lead_now": a["lead"], "opening_after": first,
                      "meta_now": m0, "meta_after": m1, "meta_src_after": M1[pid]["src"], "problems": prob})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "table.json").write_text(json.dumps(table, ensure_ascii=False, indent=1))
    with open(OUT / "table.tsv", "w", encoding="utf-8") as w:
        w.write("id\t旅先\t今の冒頭（リード）\t外したあとの冒頭\t今の meta\t外したあとの meta\t検査\n")
        for t in table:
            w.write("\t".join([t["id"], t["name"], t["lead_now"], t["opening_after"], t["meta_now"], t["meta_after"], "・".join(t["problems"]) or "OK"]) + "\n")
    bad = [t for t in table if t["problems"]]
    print(f"対象（②で所要時間の理由で外した） {len(TARGET)}・リードが残る {len(table)}・meta が説明文から {sum(t['meta_src_after'] == 'description' for t in table)}・検査で引っかかる {len(bad)}")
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
