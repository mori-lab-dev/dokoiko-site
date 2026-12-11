#!/usr/bin/env python3
"""6) の2つ目の拾い方（固有名で拾う・読むだけ）。
固有名 = 「◯◯山・岳・峰・滝・大橋・橋・湖・島・灯台・城・塔・杉・桜・池・沼・峠・渓谷・鍾乳洞」で終わる語（旅先名と spots の名前も足す）。
その直後（8字以内）か「（」の中に「標高・落差・全長・高さ・周囲・樹齢・面積・水深・延長」と数字がある箇所を拾い、
同じ固有名・同じ種類で数字が2通り以上あるものを出す。種類の語が無く数字と単位だけのときは、単位で種類を決める（m は種類なし）。
使い方: python3 scan6b.py <作業コピー> <出力フォルダ>
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

W, OUT = Path(sys.argv[1]), Path(sys.argv[2])


def walk(o, path):
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            if k in ("images", "hotelLinks", "staySearchUrl", "jalanPath", "url", "author", "credit", "source"):
                continue
            yield from walk(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, f"{path}[{i}]")


D = json.load(open(W / "src/data/destinations.json", encoding="utf-8"))
texts = []
names = set()
for d in D:
    names.add(d["name"])
    for s in d.get("spots") or []:
        if isinstance(s, dict) and s.get("name"):
            names.add(s["name"])
    for p, s in walk(d, "dest"):
        texts.append((d["id"], p, s))
for f in sorted((W / "src/data/articles").glob("*.json")):
    for p, s in walk(json.load(open(f, encoding="utf-8")), "article"):
        texts.append((f.stem, p, s))

SUF = r"(?:山|岳|峰|滝|大橋|橋|湖|島|灯台|城|塔|大杉|杉|桜|池|沼|峠|渓谷|鍾乳洞|洞窟|大仏|観音|五重塔|天守)"
PROPER = r"([ァ-ヶ一-龥ー々ヶ]{1,10}" + SUF + r")"
named = "|".join(sorted((re.escape(n) for n in names if 2 <= len(n) <= 14), key=len, reverse=True))
ENT = re.compile(r"(" + named + r")|" + PROPER)
KIND = r"(標高|落差|全長|高さ|周囲|樹齢|面積|水深|延長|直径|幹回り|周長)"
NUM = r"約?([0-9０-９][0-9０-９,，.．]*)\s*(m|メートル|km|キロ|年|km²|ha|ヘクタール)"
AFTER = re.compile(r"^[^。！？\n]{0,8}?" + KIND + r"(?:は|が|約|：|:)?\s*" + NUM)
PAREN = re.compile(r"^（" + KIND + r"?(?:約)?" + NUM.replace("約?", ""))
STOP = re.compile(r"^(この|その|あの|どの|同じ|ここ|日本|県内|国内|周辺|付近|一帯|全体|最も|もっとも)")
seen = defaultdict(lambda: defaultdict(set))
for pid, p, s in texts:
    for m in ENT.finditer(s):
        name = m.group(1) or m.group(2)
        if not name or STOP.match(name):
            continue
        rest = s[m.end():m.end() + 30]
        a = AFTER.match(rest) or PAREN.match(rest)
        if not a:
            continue
        kind, num, unit = a.group(1) or "", a.group(2), a.group(3)
        if not kind:
            kind = {"年": "樹齢・年", "km²": "面積", "ha": "面積", "ヘクタール": "面積"}.get(unit, "")
        if not kind:
            continue
        num = num.translate(str.maketrans("０１２３４５６７８９，．", "0123456789,.")).replace(",", "").rstrip(".")
        unit = {"メートル": "m", "キロ": "km", "ヘクタール": "ha"}.get(unit, unit)
        seen[(name, kind)][f"{num}{unit}"].add(f"{pid}:{p}")
diff = [{"place": n, "kind": k, "values": {v: sorted(w) for v, w in vals.items()}} for (n, k), vals in seen.items() if len(vals) >= 2]
diff.sort(key=lambda x: (x["kind"], x["place"]))
json.dump(diff, open(OUT / "number_mismatch_b.json", "w"), ensure_ascii=False, indent=1)
print(f"固有名で拾えた 固有名×種類 {len(seen)}・数字が2通り以上 {len(diff)}")
for x in diff:
    print("  ", x["kind"], x["place"], "|", " ／ ".join(f"{v}: {len(w)}か所（{w[0]}）" for v, w in x["values"].items()))
