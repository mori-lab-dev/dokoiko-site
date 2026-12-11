#!/usr/bin/env python3
"""案C（2026-12-11・本人の判断）: 説明文（dest.description）の1文目を、事実だけの紹介の1文に書き直す。
対象: 案C の 54 ＋ 案B から回した 104（比べる19は元から除く）から、sakunami-onsen・宿毛・しまなみ海道を外した 155。
作り方: 書く担当が案を作り、照合する担当が別に（書いた担当のメモなしで）本文と照らす。照合で「一致」のものだけ入れる。
機械の照合（このスクリプト・全件。NG が1つでもあれば書かない）:
  - 出どころの文が今の説明文にある（番号の文がそのまま）
  - 案の事実（語句・数字）が、出どころの文か prefecture・name に一字も変えずにある。案の中の数字は全部、出どころにある
  - 1文（「。」は文末だけ）・30〜70字・旅先名か県名を含む
  - 評価・語りかけの語なし・アクセスの語なし・指示語で始まらない
  - 書き直したあとの説明文が、説明文の監査（scripts/descStyleCheck.mjs の checkDesc・audit:all の desc）を通る
  - ②と同じ導入文の判定（体験風でない・場所の語がある）と、②と同じ検査（leadRemoveC2_20261211.checks。meta は書き直したあとの説明文から、
    ページと同じ関数 src/lib/metaDescription.mjs で作る＝リードを外したときの meta）
書き方: 1文目（今の文）を案に置き換える。2文目から後ろは変えない。city 欄は使わない

  python3 scripts/leadRewriteC_20261211.py <案.json> <照合.json> --dry   照らすだけ（書かない）
  python3 scripts/leadRewriteC_20261211.py <案.json> <照合.json>         destinations.json の description を書き換える
案.json: [{id, proposal, source_sentences, facts}]／照合.json: [{id, verdict: "一致"|"食い違い"|"確認できない", why}]
出力: logs/lead_c_20261211/rewrite_table.json・rewrite_table.tsv・excluded.json
"""
import importlib.util
import json
import re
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
C1, L = C2.C1, C2.L
args = [a for a in sys.argv[1:] if not a.startswith("--")]
DRY = "--dry" in sys.argv
OUT = ROOT / "logs" / "lead_c_20261211"
SKIP = {"sakunami-onsen", "sukumo", "shimanami-kaido"}

EVAL_WORDS = ["美し", "絶景", "魅力", "心地", "癒", "おすすめ", "ぜひ", "したい", "ならでは", "だろう", "正解", "楽しめ", "格別", "迫力",
              "ことができ", "できる", "見事", "風情", "のどか", "穏やか", "幻想", "贅沢", "最高", "素晴らし", "感動", "圧巻", "特別な", "息をのむ", "至福"]
ACCESS = re.compile(r"[0-9０-９一二三四五六七八九十]+\s*(?:分|時間)|時間半|車で|車窓|バス|電車|列車|徒歩|歩いて|駅から|拠点|最寄り|アクセス|乗り換え|乗換|フェリーで|船で|飛行機|新幹線|特急|ドライブ")
NUM = re.compile(r"[0-9０-９][0-9０-９,，.．]*")


def sentences(desc):
    return [s for s in desc.split("。") if s.strip()]


def metas(items):
    r = subprocess.run(["node", str(ROOT / "scripts" / "metaOfDescriptions.mjs")], input=json.dumps(items, ensure_ascii=False),
                       capture_output=True, text=True, check=True, cwd=ROOT)
    return {x["id"]: x for x in json.loads(r.stdout)}


def main():
    props = {p["id"]: p for p in json.load(open(args[0], encoding="utf-8"))}
    verd = {v["id"]: v for v in json.load(open(args[1], encoding="utf-8"))}
    D = {d["id"]: d for d in json.load(open(ROOT / "src/data/destinations.json", encoding="utf-8"))}
    ng, rows, excluded, items = [], [], [], []
    for pid, p in props.items():
        d = D[pid]
        if pid in SKIP or pid in C2.CONTROL:
            ng.append(f"{pid}: 外す旅先・比べる19に入っている"); continue
        prop = (p.get("proposal") or "").strip()
        v = verd.get(pid, {})
        if not prop:
            excluded.append({"id": pid, "name": d["name"], "why": "書く担当が案を作らなかった: " + (p.get("note") or "")}); continue
        if v.get("verdict") != "一致":
            excluded.append({"id": pid, "name": d["name"], "proposal": prop,
                             "why": f"照合: {v.get('verdict', '照合なし')}（{v.get('why', '')}）"}); continue
        desc = d["description"]
        ss = sentences(desc)
        e = []
        if "\n" in desc or "".join(s + "。" for s in ss) != desc:
            e.append("説明文の文の切れ目がそろわない（改行・文末）")
        src = []
        for k in p.get("source_sentences") or []:
            if not (isinstance(k, int) and 0 <= k < len(ss)):
                e.append(f"出どころの文の番号 {k} が無い")
            else:
                src.append(ss[k] + "。")
        if not src:
            e.append("出どころの文が無い")
        base = "".join(src) + d.get("prefecture", "") + d["name"]
        for f in p.get("facts") or []:
            if f not in prop:
                e.append(f"事実『{f}』が案に無い")
            if f not in base:
                e.append(f"事実『{f}』が出どころの文・県名・旅先名に無い")
        for n in NUM.findall(prop):
            if n not in base:
                e.append(f"数字『{n}』が出どころに無い")
        if not (30 <= len(prop) <= 70):
            e.append(f"長さ {len(prop)}")
        if not prop.endswith("。") or prop.count("。") != 1:
            e.append("1文でない")
        if d["name"] not in prop and not (d.get("prefecture") and d["prefecture"] in prop):
            e.append("旅先名も県名も無い")
        for w in EVAL_WORDS:
            if w in prop:
                e.append(f"評価・語りかけの語『{w}』")
        m = ACCESS.search(prop)
        if m:
            e.append(f"アクセスの語『{m.group()}』")
        if C1.DEM.match(prop):
            e.append("指示語で始まる")
        if L.classify(prop):
            e.append("体験風: " + ",".join(h["型"] for h in L.classify(prop)))
        if not C1.INTRO.search(prop):
            e.append("導入文の判定（場所の語）に当たらない")
        new_desc = prop + "".join(s + "。" for s in ss[1:])
        if e:
            ng += [f"{pid}: {x}" for x in e]
            continue
        items.append({"id": pid, "description": new_desc, "lead": ""})
        rows.append({"id": pid, "name": d["name"], "pref": d.get("prefecture", ""), "first_now": ss[0] + "。", "proposal": prop,
                     "sources": src, "facts": p.get("facts") or [], "desc_now": desc, "desc_after": new_desc, "verdict_why": v.get("why", "")})
    M = metas(items) if items else {}
    for r in rows:
        m = M[r["id"]]
        r["meta_after_lead_removed"] = m["text"]
        r["meta_src"] = m["src"]
        prob = [x for x in C2.checks(D[r["id"]], r["proposal"], "", m["text"], "__none__") if not x.startswith("外す")]
        if prob:
            ng += [f"{r['id']}: ②の検査: {x}" for x in prob]
        if not m["style"]["ok"]:   # 説明文の監査（audit:all の desc と同じ関数）。書き直したあとの説明文が通ること
            ng += [f"{r['id']}: 説明文の監査: {x}" for x in m["style"]["issues"]]
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"案 {len(props)}・照合を通って機械で照らした {len(rows)}・外した {len(excluded)}・NG {len(ng)}")
    if ng:
        print("\n".join(ng))
        sys.exit(1)
    (OUT / "rewrite_table.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    (OUT / "excluded.json").write_text(json.dumps(excluded, ensure_ascii=False, indent=1))
    with open(OUT / "rewrite_table.tsv", "w", encoding="utf-8") as w:
        w.write("id\t旅先\t県\t今の1文目\t書き直し\t使った事実の出どころ\tリードを外したあとの meta（出どころ）\n")
        for r in rows:
            w.write("\t".join([r["id"], r["name"], r["pref"], r["first_now"], r["proposal"], " ／ ".join(r["sources"]),
                               f'{r["meta_after_lead_removed"]}（{r["meta_src"]}）']) + "\n")
    if DRY:
        return
    raw = (ROOT / "src/data/destinations.json").read_text(encoding="utf-8")
    for r in rows:
        key = f'"description": {json.dumps(r["desc_now"], ensure_ascii=False)}'
        if raw.count(key) != 1:
            raise SystemExit(f"✗ {r['id']}: description の行が1つに定まらない。書かない")
        raw = raw.replace(key, f'"description": {json.dumps(r["desc_after"], ensure_ascii=False)}', 1)
    (ROOT / "src/data/destinations.json").write_text(raw, encoding="utf-8")
    print(f"書いた: {len(rows)} 旅先の description（1文目の書き直し）")


if __name__ == "__main__":
    main()
