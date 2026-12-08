#!/usr/bin/env python3
"""expGaps20261208.py — パターン一覧に漏れていそうな言い回しの候補を数える（読み取りのみ・2026-12-08）。
 緩い目安: 文末が過去形（〜た。）で、事実語（数字・料金・アクセス等）も歴史の言い回し（建てられ・造られ・なった等）も含まない文 = 体験の報告の可能性が高い。
 パターンに一致した文は除く。優先 20 ページの「直したあとの本文」と、全記事の「いまの本文」で数える。"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import expLib20261208 as L
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
A = os.path.join(R, "src/data/articles"); OUT = os.path.join(R, "logs/exp_remove_20261208")
HIST = re.compile(r"(?:建て|造ら|造った|築|創建|開業|開館|開設|設置|整備|指定|登録|発見|発展|栄え|廃止|残っ|なった|始まっ|生まれ|作られ|つくられ|命名|名付け|呼ばれ|言われ|伝わ|由来|焼失|再建|移築|廃れ|誕生|完成|開通|着工|合併|制定|認め|築か|置かれ|置いた|与え|訪れ.*人|時代|年に|年、)")
PAST = re.compile(r"(?:[^。]*(?:た|だった|でした|いた|あった|見えた|聞こえた|思えた|違った|なかった|くれた))。?$")
def cand(sent):
    s = sent.strip()
    if not PAST.search(s) or HIST.search(s) or L.FACTUAL.search(s) or L.classify(s):
        return False
    return len(s) >= 6
def scan(art):
    out = []
    for loc, t in L.article_units(art):
        for li, s in L.split_sentences(t):
            if s and cand(s):
                out.append((loc, s))
    return out
if __name__ == "__main__":
    sel = json.load(open(os.path.join(OUT, "selection.json"), encoding="utf-8"))["選んだ20"]
    ex = []; n20 = 0
    for r in sel:
        art = json.load(open(os.path.join(A, r["id"] + ".json"), encoding="utf-8"))   # 直したあとの本文
        c = scan(art); n20 += len(c); ex += [(r["id"], s) for _, s in c]
    tot = 0; pages = 0
    for f in sorted(os.listdir(A)):
        if not f.endswith(".json"): continue
        c = scan(json.load(open(os.path.join(A, f), encoding="utf-8")))
        tot += len(c); pages += bool(c)
    res = {"20ページ（直したあと）に残る候補の文": n20, "例（20ページ・先頭から）": ex[:40], "全記事（いまの本文）の候補の文": tot, "全記事の候補を含む記事": pages}
    json.dump(res, open(os.path.join(OUT, "gaps.json"), "w"), ensure_ascii=False, indent=1)
    print(n20, tot, pages)
    for i, s in ex[:30]: print(i, "|", s)
