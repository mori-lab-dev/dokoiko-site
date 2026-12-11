#!/usr/bin/env python3
"""リード外し②（2026-12-11・本人の決定）。①（scripts/leadRemoveC1_20261209.py）と同じ規則・同じ検査で、対象を広げる。

対象: 記事にリードがあり、説明文（dest.description）の1文目が「事実の導入文」と判定される旅先ページ（12/8 の調べの 579 と同じ規則）のうち、
      ①で公開済みの31（もうリードが無い）と、比べる相手の19（logs/lead_c1_20261209/groups.json の B 8・C 11。12/31 の比較が終わるまで触らない）を除く全部。
      Search Console の登録済みかどうかでは絞らない（①との違いはここだけ）。
やること: src/data/articles/<id>.json の lead を空文字にするだけ（本文・見出し・title・画像・リンクは触らない）。
検査（①と同じ）: description が空・40字未満・途中で切れる／冒頭が体験風・語りかけ・感想調／場所・事実が無い。audit で落ちるページは EXCLUDE に理由つきで入れて外す（無理に通さない）

  python3 scripts/leadRemoveC2_20261211.py --dry   表と検査だけ（書かない）
  python3 scripts/leadRemoveC2_20261211.py         書く
出力: logs/lead_c2_20261211/table.json・table.tsv
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("c1", ROOT / "scripts" / "leadRemoveC1_20261209.py")
C1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C1)   # ①の規則・検査の関数をそのまま使う（書き写さない）
L = C1.L
OUT = ROOT / "logs" / "lead_c2_20261211"
DRY = "--dry" in sys.argv
G = json.load(open(ROOT / "logs" / "lead_c1_20261209" / "groups.json", encoding="utf-8"))
CONTROL = set(G["B"]) | set(G["C"])
# audit:all で落ちたページ（理由）。外したページはリードを残す（書かない）。下見のあとに埋める
EXCLUDE = {
    **{k: "外すと meta description が説明文に替わり、所要時間の文が入る（audit travel-time: メタ description に所要時間の文を残さない決まり）"
       for k in ["fujikawaguchiko", "ise", "beppu", "otaru", "furano", "onomichi", "ryujin-onsen", "shuzenji", "kinosaki-onsen", "kurashiki-o", "shirahama-o", "toba", "yufuin", "aso", "kakunodate", "zaosan", "naoshima", "kotohira", "uwajima", "toyako", "noboribetsu", "kaga-onsen", "sasebo", "tottori", "awaji", "oboke", "kiso", "tateyama-kurobe", "himi", "nyuto-onsen", "ureshino-onsen", "iya", "tsumago", "koyasan", "gero-onsen", "izushi", "wakura-onsen", "kamikochi", "shakotan", "yoshino", "nichinan", "shimabara", "tsuruga", "tono", "oga", "yonezawa", "dewa-sanzan", "suwa", "minami-izu", "echizen", "iga", "maizuru", "yunotsu-onsen", "iwami-ginzan", "iwakuni", "hita", "iiyama", "yakake", "nobeoka", "kamaishi", "ofunato", "kuji", "tazawako", "yamadera", "kesennuma", "ikaho", "enoshima", "gujo-hachiman", "itoigawa", "murakami", "ogaki", "echizen-kaigan", "nagaoka", "tanba-sasayama", "kumano-hongu", "ushimado", "kasaoka", "marugame", "yanagawa", "kitakami", "jigokudani", "tateshina", "korankei", "dorogawa-onsen", "yanai", "anan", "yoshinogari", "kunisaki", "kakegawa", "toyohashi", "omihachiman", "akashi", "naruto", "innoshima", "mihara", "dazaifu", "nakatsu", "tomakomai", "hitachi", "tendou", "ichinoseki-geibikei", "otoyo", "miyoshi-tokushima", "nanto", "hakusan", "hokkaido-asahikawa", "hokkaido-kushiro", "akkeshi", "omagari", "takasaki", "nakatsugawa", "toyota-city", "takashima-shiga", "tango-kyoto", "kushimoto", "mine-yamaguchi", "kagawa-takamatsu", "kanonji", "izumi-kagoshima", "miyakonojo", "aogashima", "kugashima", "nakatosa", "niimi", "mimasaka", "kochi-shimanto", "yonago", "kaga-onsen2", "miyanoshita", "shibu-onsen", "togatta-onsen", "hachimantai-onsen", "ono-fukui", "katsuyama", "shimokitazawa-nyuto", "shimokita", "towada-lake", "rikuchu-coast", "ichinoseki-hiraizumi2", "fukaura", "isesaki", "susaki", "ube", "agematsu", "kurobe", "tsuruoka-kinzan", "gen_北海_濁川温泉", "gen_北海_羅臼温泉", "gen_北海_襟裳岬", "gen_北海_知床国立公園", "gen_北海_枝幸温泉", "gen_北海_大雪高原温泉", "gen_北海_滝の湯温泉", "gen_北海_天塩温泉", "gen_北海_稚内温泉", "gen_北海_さるふつ温泉", "gen_北海_フレペの滝", "gen_北海_上の湯温泉", "gen_茨城_国営ひたち海浜公園", "gen_茨城_大杉神社", "gen_茨城_酒列磯前神社", "gen_栃木_中禅寺温泉", "gen_栃木_日光湯元温泉", "gen_栃木_殺生石", "gen_栃木_那須高原", "gen_栃木_日光杉並木", "gen_栃木_太平山神社", "gen_群馬_老神温泉", "gen_群馬_片品温泉", "gen_群馬_上牧温泉", "gen_群馬_川原湯温泉", "gen_群馬_敷島温泉", "gen_群馬_尻焼温泉", "gen_群馬_花敷温泉", "gen_群馬_万座温泉", "gen_北海_臼別温泉", "gen_北海_オーロラ温泉", "gen_北海_塩別温泉", "gen_北海_山彦の滝", "gen_青森_相乗温泉", "gen_青森_奥入瀬渓流温泉", "gen_青森_落合温泉", "gen_青森_下風呂温泉", "gen_青森_城ヶ倉温泉", "gen_青森_馬門温泉", "matsunoyama-onsen", "uradome", "chizu", "minami-tokushima", "okunoshima", "tsubamesanjo", "taro", "ikuno", "tatsuno", "mitoyo", "shishikui", "misaki-kochi", "gonosen", "yogo", "kirigamine", "nyukasa", "rokkozaki", "tango-matsushima"]},
    "azumino": "検査: description が短い（31字）",
    "gen_北海_びふか温泉": "検査: 冒頭の1文が「〜だ。」の感想調（評価の語＋だ）",
    "gen_北海_十勝ヒルズ": "検査: 冒頭の1文に数・固有名詞が見当たらない",
    "gen_北海_旭岳温泉": "検査: 冒頭の1文に数・固有名詞が見当たらない",
    "gen_北海_雌阿寒温泉": "検査: 冒頭の1文に数・固有名詞が見当たらない",
    "gen_北海_雷電温泉": "検査: 冒頭の1文に数・固有名詞が見当たらない",
    "karatsu": "検査: 冒頭の1文に数・固有名詞が見当たらない",
    "minami-aizu": "検査: 冒頭の1文に数・固有名詞が見当たらない",
    "teuri-island": "検査: 冒頭の1文に数・固有名詞が見当たらない",
    "tsuchiura": "検査: 冒頭の1文に数・固有名詞が見当たらない",
    "yakushima": "検査: description が途中で切れる（…）",
}


def checks(d, first, m0, m1, pid):
    prob = []
    if not m1:
        prob.append("description が空")
    elif len(m1) < 40:
        prob.append(f"description が短い（{len(m1)}字）")
    if m1.endswith("…"):
        prob.append("description が途中で切れる（…）")
    elif m1 and not re.search(r"[。！？!?」）)]$", m1):
        prob.append("description の終わりが文の終わりでない")
    if C1.KANSO_END.search(first):
        prob.append("冒頭の1文が語りかけ・推量で終わる")
    if C1.DA_END.search(first) and C1.EVAL.search(first):
        prob.append("冒頭の1文が「〜だ。」の感想調（評価の語＋だ）")
    if L.classify(first):
        prob.append("冒頭の1文が体験風")
    has_place = bool(re.search(re.escape(d["name"][:2]), first)) or (d.get("prefecture", "")[:2] in first) or bool(C1.INTRO.search(first))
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
    return prob


def main():
    D = {d["id"]: d for d in json.load(open(ROOT / "src/data/destinations.json", encoding="utf-8"))}
    rows, n_lead, n_ctrl = [], 0, 0
    for f in sorted((ROOT / "src/data/articles").glob("*.json")):
        pid = f.stem
        if pid not in D:
            continue
        a = json.load(open(f, encoding="utf-8"))
        if not a.get("lead"):
            continue
        n_lead += 1
        d = D[pid]
        desc = d.get("description") or ""
        first = C1.first_sentence(desc)
        if not desc or C1.DEM.match(first) or L.classify(first) or not C1.INTRO.search(first):
            continue
        if pid in CONTROL:
            n_ctrl += 1
            continue
        rows.append((pid, f, a, d, first))
    table = []
    for pid, f, a, d, first in rows:
        m0, m1 = C1.meta(d, a["lead"]), C1.meta(d, "")
        prob = checks(d, first, m0, m1, pid)
        table.append({"id": pid, "excluded": pid in EXCLUDE, "name": d["name"], "pref": d["prefecture"], "lead_now": a["lead"], "opening_after": first,
                      "desc_now": m0, "desc_after": m1, "desc_changes": m0 != m1, "problems": prob})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "table.json").write_text(json.dumps(table, ensure_ascii=False, indent=1))
    with open(OUT / "table.tsv", "w", encoding="utf-8") as w:
        w.write("id\t旅先\t今の冒頭（リード）\t外したあとの冒頭\t今の description\t外したあとの description\t検査\n")
        for t in table:
            w.write("\t".join([t["id"], t["name"], t["lead_now"], t["opening_after"], t["desc_now"], t["desc_after"], "・".join(t["problems"]) or "OK"]) + "\n")
    bad = [t for t in table if t["problems"] and not t["excluded"]]
    print(f"リードのあるページ {n_lead}・事実の導入文で比べる相手の {n_ctrl} を除いた対象 {len(table)}・外す（EXCLUDE） {sum(t['excluded'] for t in table)}・"
          f"description が替わる {sum(t['desc_changes'] for t in table if not t['excluded'])}・検査で引っかかる {len(bad)}")
    for t in bad[:40]:
        print("  ", t["id"], t["problems"], "|", t["opening_after"][:40], "|", t["desc_after"][-24:])
    if DRY:
        return
    if bad:
        raise SystemExit("✗ 検査で引っかかるページがある。書かない（EXCLUDE に理由を入れるか、直してから）")
    n = 0
    for pid, f, a, d, first in rows:
        if pid in EXCLUDE:
            continue
        raw = f.read_text(encoding="utf-8")
        old = json.dumps(a["lead"], ensure_ascii=False)
        if raw.count(f'"lead": {old}') != 1:
            raise SystemExit(f"✗ {pid}: lead の行が1つに定まらない。書かない")
        f.write_text(raw.replace(f'"lead": {old}', '"lead": ""', 1), encoding="utf-8")
        n += 1
    print(f"書いた: {n} ファイル（lead を空文字に）")


if __name__ == "__main__":
    main()
