#!/usr/bin/env python3
"""C① リードを外す（2026-12-09・作業コピー・公開しない）。

対象: 12/1 の Search Console の URL 検査で登録済み（PASS）の旅先ページのうち、記事にリードがあり、
     説明文（dest.description）の1文目が「事実の導入文」と判定された 39 ページ（12/8 の調べと同じ規則）。
やること: src/data/articles/<id>.json の lead を空文字にするだけ（本文・見出し・title・画像・リンクは触らない）。
         ページは lead が空なら説明文が冒頭になり、meta description は seo → lead → 説明文（130字で区切り）の順なので、
         seo の無いページは自動で説明文に替わる（[id].astro の toMetaDescription と同じ計算をここでも出す）。

  python3 scripts/leadRemoveC1_20261209.py --dry   表と検査だけ（書かない）
  python3 scripts/leadRemoveC1_20261209.py         書く（同じ表も出す）
出力: logs/lead_c1_20261209/table.json・table.tsv・checks.json
"""
import csv
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import expLib20261208 as L  # noqa: E402

GSC = Path("/Users/moririn/MORI-LAB/projects/dokoiko-site/logs/gsc/")
OUT = ROOT / "logs" / "lead_c1_20261209"
DRY = "--dry" in sys.argv
# audit:all で外すと決めたページ（理由）。外したページはリードを残す（書かない）
EXCLUDE = {
    **{k: "外すと meta description が説明文に替わり、所要時間の文が入る（audit travel-time: メタ description に所要時間の文を残さない決まり）"
       for k in ["atami", "tsuwano", "fujinomiya", "ebino", "hamada-shimane", "ikuchijima", "chokai-san"]},
    "isawa-onsen": "seo.description の「90（分）」の出どころがリードだけ。外すと本文にない数字になる（audit seo-copy）",
}

DEM = re.compile(r"^(?:そこ|ここ|あそこ|それ|その|この|あの|そんな|こんな|でも|だから|そして|しかし|ただ)")
INTRO = re.compile(r"(?:位置する|にある|に浮かぶ|に広がる|に面した|の町|の村|の島|の温泉|温泉地|都市|港町|城下町|集落|半島|高原|の山|山岳|湖|海岸|渓谷|県|市|町|村)")
KANSO_END = re.compile(r"(?:ね|よ|なあ|だろう|でしょう|かもしれない)[。！!]?$")          # 語りかけ・推量で終わる
DA_END = re.compile(r"だ[。！!]?$")                                                     # 「〜だ。」で終わる
EVAL = re.compile(r"美し|絶景|格別|素晴らし|最高|魅力|心地|癒|圧巻|贅沢|至福|特別な|唯一無二|息をのむ|感動|楽しい|おすすめ|見事|贅|幻想|穏やか|のどか|風情")


def to_meta(text):  # [id].astro の toMetaDescription と同じ
    if not text:
        return ""
    if len(text) <= 130:
        return text
    head = text[:130]
    cut = head.rfind("。")
    return head[:cut + 1] if cut >= 60 else head[:118] + "…"


def meta(d, lead):
    seo = (d.get("seo") or {}).get("description") or ((d.get("carFree") or {}).get("seo") or {}).get("description")
    return seo or (lead[:120] if lead else "") or to_meta(d.get("description") or "") or f"{d['name']}（{d['prefecture']}）への行き方・宿・観光スポット情報。"


def first_sentence(text):
    ss = [s for _, s in (L.split_sentences(text) or []) if s]
    return ss[0] if ss else ""


def main():
    D = {d["id"]: d for d in json.load(open(ROOT / "src/data/destinations.json", encoding="utf-8"))}
    reg = set()
    for line in open(GSC / "inspect_2026-12-01.jsonl", encoding="utf-8"):
        j = json.loads(line)
        if "/destinations/" in j["url"] and j["verdict"] == "PASS":
            reg.add(unquote(j["url"].rstrip("/").split("/")[-1]))
    imp = {}
    for r in csv.DictReader(open(GSC / "perf_pages_2026-12-01.csv", encoding="utf-8")):
        if "/destinations/" in r["page"]:
            imp[unquote(r["page"].rstrip("/").split("/")[-1])] = int(r.get("impressions") or 0)
    rows, n_reg_lead = [], 0
    for f in sorted((ROOT / "src/data/articles").glob("*.json")):
        pid = f.stem
        if pid not in D or pid not in reg:
            continue
        a = json.load(open(f, encoding="utf-8"))
        if not a.get("lead"):
            continue
        n_reg_lead += 1
        d = D[pid]
        desc = d.get("description") or ""
        first = first_sentence(desc)
        if not desc:
            continue
        if DEM.match(first) or L.classify(first):
            continue
        if not INTRO.search(first):
            continue
        rows.append((pid, f, a, d, first))
    table, checks = [], []
    for pid, f, a, d, first in rows:
        lead = a["lead"]
        m0, m1 = meta(d, lead), meta(d, "")
        seo_kept = m0 == m1
        prob = []
        if not m1:
            prob.append("description が空")
        elif len(m1) < 40:
            prob.append(f"description が短い（{len(m1)}字）")
        if m1.endswith("…"):
            prob.append("description が途中で切れる（…）")
        elif not re.search(r"[。！？!?」）)]$", m1):
            prob.append("description の終わりが文の終わりでない")
        if KANSO_END.search(first):
            prob.append("冒頭の1文が語りかけ・推量で終わる")
        if DA_END.search(first) and EVAL.search(first):
            prob.append("冒頭の1文が「〜だ。」の感想調（評価の語＋だ）")
        da_def = bool(DA_END.search(first)) and not EVAL.search(first)
        if L.classify(first):
            prob.append("冒頭の1文が体験風")
        has_place = bool(re.search(re.escape(d["name"][:2]), first)) or (d.get("prefecture", "")[:2] in first) or bool(INTRO.search(first))
        has_fact = (bool(re.search(r"[0-9０-９一二三四五六七八九十百千万]", first))
                    or bool(re.search(r"[ァ-ヶー]{2,}|[一-龥]{1,}(?:山|川|湖|島|寺|神社|大社|城|駅|港|温泉|岬|峡|滝|浜|湾|線|道|県|府|市|町|村)", first))
                    or d["name"] in first or d.get("prefecture", "")[:2] in first
                    or bool(re.search(r"江戸|明治|大正|昭和|平安|鎌倉|室町|奈良時代", first)))
        if not has_place:
            prob.append("冒頭の1文に場所が無い")
        if not has_fact:
            prob.append("冒頭の1文に数・固有名詞が見当たらない")
        if pid in EXCLUDE:
            prob.append("外す: " + EXCLUDE[pid])
        table.append({"id": pid, "excluded": pid in EXCLUDE, "name": d["name"], "pref": d["prefecture"], "impressions": imp.get(pid, 0),
                      "lead_now": lead, "opening_after": first, "desc_now": m0, "desc_after": m1,
                      "desc_changes": not seo_kept, "da_definition": da_def, "problems": prob})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "table.json").write_text(json.dumps(table, ensure_ascii=False, indent=1))
    with open(OUT / "table.tsv", "w", encoding="utf-8") as w:
        w.write("id\t旅先\t今の冒頭（リード）\t外したあとの冒頭\t今の description\t外したあとの description\t検査\n")
        for t in table:
            w.write("\t".join([t["id"], t["name"], t["lead_now"], t["opening_after"], t["desc_now"], t["desc_after"], "・".join(t["problems"]) or "OK"]) + "\n")
    print(f"登録済みでリードのあるページ {n_reg_lead}・対象 {len(table)}・description が替わる {sum(t['desc_changes'] for t in table)}・検査で引っかかる {sum(1 for t in table if t['problems'])}")
    for t in table:
        if t["problems"]:
            print("  ", t["id"], t["problems"], "|", t["opening_after"][:50], "|", t["desc_after"][-30:])
    print("「〜だ。」で終わる定義の文（評価の語なし・事実の導入として通す）:", sum(t["da_definition"] for t in table))
    if not DRY:
        n = 0
        for pid, f, a, d, first in rows:
            if pid in EXCLUDE:
                continue
            raw = f.read_text(encoding="utf-8")
            old = json.dumps(a["lead"], ensure_ascii=False)
            if old == '""':
                continue
            if raw.count(f'"lead": {old}') != 1:
                raise SystemExit(f"✗ {pid}: lead の行が1つに定まらない。書かない")
            f.write_text(raw.replace(f'"lead": {old}', '"lead": ""', 1), encoding="utf-8")
            n += 1
        print(f"書いた: {n} ファイル（lead を空文字に）")


if __name__ == "__main__":
    main()
