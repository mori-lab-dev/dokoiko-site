#!/usr/bin/env python3
"""全ページの文を機械で数える（読むだけ・2026-12-11）。
5) 英単語が混ざって崩れた文: 日本語の文の中にあるローマ字の語（2文字以上）を数え、よく使う略語・固有名を除いて一覧にする
6) 同じ場所で数字が違う箇所: 「X（標高1661m）」「標高1661mのX」「Xは標高1661m」「落差NmのX」「Xの落差はNm」「全長」「周囲」などを拾い、
   同じ X・同じ種類で数字が2通り以上あるものを一覧にする
対象: src/data/destinations.json の文字列の欄（入れ子も）と src/data/articles/*.json の文字列（入れ子も）
使い方: python3 scan.py <作業コピー> <出力フォルダ>
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

W, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)


def walk(o, path):
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            if k in ("images", "hotelLinks", "staySearchUrl", "jalanPath", "url", "href", "src", "credit", "license", "source", "hotelSearch"):
                continue
            yield from walk(v, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, f"{path}[{i}]")


texts = []   # (ページ id, 欄, 文)
for d in json.load(open(W / "src/data/destinations.json", encoding="utf-8")):
    for p, s in walk(d, "dest"):
        texts.append((d["id"], p, s))
for f in sorted((W / "src/data/articles").glob("*.json")):
    a = json.load(open(f, encoding="utf-8"))
    for p, s in walk(a, "article"):
        texts.append((f.stem, p, s))

JA = re.compile(r"[ぁ-んァ-ヶ一-龥]")
ALLOW = {"JR", "SL", "km", "m", "cm", "mm", "kg", "IC", "ETC", "SNS", "Wi", "Fi", "NHK", "OK", "BBQ", "SUP", "LCC", "ANA", "JAL", "PR",
         "ha", "Peach", "SPRING", "JAPAN", "UNESCO", "DMV", "CM", "TV", "BS", "BGM", "LED", "ATM", "PCR", "GW", "Uターン", "SA", "PA", "MAX",
         "Ⅱ", "II", "III", "NEX", "EX", "LRT", "BRT", "JTB", "ZIP", "GoTo", "YAMAP", "km²", "kW", "MW", "mL", "ml", "℃", "No", "vs", "Café", "cafe", "CAFE"}
SKIP_FIELD = re.compile(r"\.(id|hotelKeyword|hotelArea|stayArea|jalanArea|tags|type|subType|destType|tier|region|icCard|railProvider|situations|reasonChips|bestSeason|departures|gateways?|mapPoint|primary|secondary|slug|key|code|kind|mode)\b")
eng = defaultdict(list)
for pid, p, s in texts:
    if not JA.search(s) or SKIP_FIELD.search(p) or s.startswith("http"):
        continue
    for m in re.finditer(r"[A-Za-z][A-Za-z'’\-]+", s):
        w = m.group()
        if w in ALLOW or w.upper() in ALLOW:
            continue
        a, b = max(0, m.start() - 12), min(len(s), m.end() + 12)
        eng[w].append({"id": pid, "field": p, "around": s[a:b]})
rows = sorted(eng.items(), key=lambda kv: -len(kv[1]))
# 「崩れ」の疑いが強いもの: ローマ字の語の直前か直後が漢字・かなで、空白も括弧もない（例: 輪Island朝市）
sus = []
for w, hs in rows:
    for h in hs:
        t = h["around"]
        i = t.find(w)
        pre = t[i - 1] if i > 0 else ""
        post = t[i + len(w)] if i + len(w) < len(t) else ""
        if (pre and JA.match(pre)) and (post and JA.match(post)):
            sus.append({"word": w, **h})
json.dump({"words": [{"word": w, "n": len(h), "hits": h[:20]} for w, h in rows], "suspect_sandwiched": sus},
          open(OUT / "english_words.json", "w"), ensure_ascii=False, indent=1)
print(f"5) 日本語の文の中のローマ字の語（よく使う略語を除く）: {len(rows)} 種・{sum(len(h) for _, h in rows)} か所")
print(f"   前後が両方とも漢字・かな（崩れの疑いが強い）: {len(sus)} か所")
for x in sus[:60]:
    print("    ", x["word"], "|", x["id"], x["field"], "|", x["around"])
print("   語の多い順（上位40）:", "・".join(f"{w}({len(h)})" for w, h in rows[:40]))

# 6) 同じ場所で数字が違う
N = r"([0-9０-９][0-9０-９,，.．]*)"
NAME = r"([ぁ-んァ-ヶ一-龥ー・]{2,14}?)"
KINDS = {"標高": "m", "落差": "m", "全長": "(?:m|km|メートル|キロ)", "周囲": "(?:m|km|メートル|キロ)", "樹齢": "年", "高さ": "m"}
pats = []
for k, u in KINDS.items():
    pats.append((k, re.compile(NAME + r"（" + k + r"(?:約)?" + N + u)))               # 羅臼岳（標高1661m）
    pats.append((k, re.compile(k + r"(?:約)?" + N + u + r"の" + NAME + r"(?=[はがをにで、。（・]|$)")))   # 標高1661mの羅臼岳
    pats.append((k, re.compile(NAME + r"(?:の|は)" + k + r"(?:は|が)?(?:約)?" + N + u)))  # 羅臼岳の標高は1661m・羅臼岳は標高1661m
STOP = re.compile(r"^(この|その|あの|山頂|最高峰|主峰|日本|県内|国内|周辺|付近|一帯|全体|もっとも|最も|ここ|島|山|滝|湖|木|樹)$")
seen = defaultdict(lambda: defaultdict(set))
for pid, p, s in texts:
    for k, rx in pats:
        for m in rx.finditer(s):
            g = m.groups()
            name, num = (g[0], g[1]) if not g[0][0].isdigit() and not g[0][0] in "０１２３４５６７８９" else (g[1], g[0])
            name = re.sub(r"^(の|は|が|と|や|に|で|を|、)+", "", name)
            name = re.sub(r"^.*[はがをにでと、]", "", name) or name
            if len(name) < 2 or STOP.match(name):
                continue
            num = num.translate(str.maketrans("０１２３４５６７８９，．", "0123456789,.")).replace(",", "")
            seen[(name, k)][num].add((pid, p))
diff = []
for (name, k), nums in seen.items():
    if len(nums) >= 2:
        diff.append({"place": name, "kind": k, "values": {n: sorted(f"{a}:{b}" for a, b in v)[:8] for n, v in nums.items()}})
diff.sort(key=lambda x: (x["kind"], x["place"]))
json.dump(diff, open(OUT / "number_mismatch.json", "w"), ensure_ascii=False, indent=1)
print(f"6) 同じ場所・同じ種類で数字が2通り以上: {len(diff)} 件（拾えた場所 {len(seen)}）")
for x in diff:
    print("    ", x["kind"], x["place"], "|", " ／ ".join(f"{n}: {len(v)}か所（{v[0]}）" for n, v in x["values"].items()))
