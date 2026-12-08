#!/usr/bin/env python3
"""expDetect20261208.py — 体験風の語りの検出（読み取りのみ）。
  python3 scripts/expDetect20261208.py pages    優先 20 ページの文ごとの一覧 → logs/exp_remove_20261208/detect/<id>.json と detect_summary.json
  python3 scripts/expDetect20261208.py all      全記事の該当文の数・対象ページ数の概算（直さず数えるだけ）→ logs/exp_remove_20261208/all_estimate.json"""
import json, os, sys, re, collections
sys.path.insert(0, os.path.dirname(__file__))
import expLib20261208 as L
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
A = os.path.join(R, "src/data/articles")
DEST = {d["id"]: d for d in json.load(open(os.path.join(R, "src/data/destinations.json"), encoding="utf-8"))}
OUT = os.path.join(R, "logs/exp_remove_20261208")

def analyze(art, dest=None):
    vocab = L.page_vocab(art, dest)
    units = []
    for loc, text in L.article_units(art):
        sents = []
        for li, s in L.split_sentences(text):
            if not s:
                continue
            h = L.classify(s)
            sents.append({"行": li, "文": s, "該当": h, "トークン": sorted(L.tokens(s, vocab)), "事実語": bool(L.FACTUAL.search(s))})
        units.append({"場所": loc, "文字数": len(text), "文": sents})
    return units

def page_stats(units):
    n = sum(len(u["文"]) for u in units)
    fl = [s for u in units for s in u["文"] if s["該当"]]
    chars = sum(u["文字数"] for u in units)
    fl_tok = [s for s in fl if s["トークン"] or s["事実語"]]
    fl_notok = [s for s in fl if not s["トークン"] and not s["事実語"]]
    return {"文": n, "該当": len(fl), "該当でトークンあり": len(fl_tok), "該当でトークンなし": len(fl_notok), "文字数": chars,
            "該当の文字数": sum(len(s["文"]) for s in fl), "トークンなしの該当の文字数": sum(len(s["文"]) for s in fl_notok)}

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "pages"
    if mode == "pages":
        sel = json.load(open(os.path.join(OUT, "selection.json"), encoding="utf-8"))["選んだ20"]
        os.makedirs(os.path.join(OUT, "detect"), exist_ok=True)
        summ = {}
        for r in sel:
            art = json.load(open(os.path.join(A, r["id"] + ".json"), encoding="utf-8"))
            units = analyze(art, DEST.get(r["id"]))
            json.dump({"id": r["id"], "名前": r["名前"], "units": units}, open(os.path.join(OUT, "detect", r["id"] + ".json"), "w"), ensure_ascii=False, indent=1)
            summ[r["id"]] = page_stats(units)
        json.dump(summ, open(os.path.join(OUT, "detect_summary.json"), "w"), ensure_ascii=False, indent=1)
        for k, v in summ.items():
            print(k.ljust(22), v)
    else:
        files = sorted(f for f in os.listdir(A) if f.endswith(".json"))
        tot = collections.Counter(); pages_with = 0; thin = 0; kinds = collections.Counter(); nat = collections.Counter()
        per = []
        for f in files:
            art = json.load(open(os.path.join(A, f), encoding="utf-8"))
            units = analyze(art, DEST.get(f[:-5])); st = page_stats(units)
            for u in units:
                for s in u["文"]:
                    for h in s["該当"]:
                        kinds[h["種類"]] += 1
            tot.update({k: v for k, v in st.items()})
            if st["該当"]:
                pages_with += 1
            rem = st["文字数"] - st["トークンなしの該当の文字数"]
            if st["文字数"] and rem / st["文字数"] < 0.30:
                thin += 1
            per.append((f[:-5], st["該当"], st["該当でトークンなし"], st["文字数"], rem / max(st["文字数"], 1)))
        est = {"記事の数": len(files), "該当の文を含む記事": pages_with, "該当の文（合計）": tot["該当"], "うちトークンなし（外す見込み）": tot["該当でトークンなし"], "うちトークンあり（事実を残して直す見込み）": tot["該当でトークンあり"],
               "全文の数": tot["文"], "文字数（合計）": tot["文字数"], "外す見込みの文字数": tot["トークンなしの該当の文字数"], "30%未満になりそうな記事": thin, "種類の延べ数": dict(kinds)}
        json.dump({"概算": est, "記事別（上位の該当数）": sorted(per, key=lambda x: -x[1])[:15]}, open(os.path.join(OUT, "all_estimate.json"), "w"), ensure_ascii=False, indent=1)
        print(json.dumps(est, ensure_ascii=False, indent=1))
