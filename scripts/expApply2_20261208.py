#!/usr/bin/env python3
"""expApply2_20261208.py — 案2の判断（2026-12-08）への対応。作業コピーのみ。優先20ページに対して:
  (a) リードから meta description が作られる5ページに seo（title は今の値のまま・description は書き直し）を入れる
  (b) その5ページのリードから体験の報告を外す
  (c) 20ページの見出し（sections[].title）の言い回しだけを事実だけの形に直す（｜の前の場所名・順・数は変えない）
  python3 scripts/expApply2_20261208.py [--dry]
 機械検査: 数字・固有名詞が減らない（accepted_loss2 に理由つきで載せたものだけ許す）／増えない／元に無い語を足さない／
          seo.description は「そのページの元のリード・info・見出し」にある事実だけ／見出しの数・順・場所名の接頭辞が同じ／
          見出し以外・リード以外・seo 以外が変わっていない。dry-run は何も書かない。"""
import json, os, re, sys, copy
sys.path.insert(0, os.path.dirname(__file__))
import expLib20261208 as L
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
A = os.path.join(R, "src/data/articles"); OUT = os.path.join(R, "logs/exp_remove_20261208")
DRY = "--dry" in sys.argv
DPATH = os.path.join(R, "src/data/destinations.json")
dests = json.load(open(DPATH, encoding="utf-8")); DEST = {d["id"]: d for d in dests}
sel = [r["id"] for r in json.load(open(os.path.join(OUT, "selection.json"), encoding="utf-8"))["選んだ20"]]
WORDS = re.compile(r"[一-龥々ヶ]{2,}|[ァ-ヴー]{2,}|[0-9０-９][0-9０-９,，.．]*")

# ---- (a) seo.description（事実はそのページの元のリード・info・見出しにあるものだけ。新しい数字・事実・感想は足さない） ----
SEO = {
 "hachimantai": ("【八幡平】おすすめ観光スポット3選｜岩手県の旅",
   "八幡平は、岩手と秋田の県境にある高原地帯。標高1,613メートル。八幡平頂上、藤七温泉、松川温泉を紹介します。八幡平アスピーテラインの開通は例年4月下旬〜11月中旬。"),
 "shingu-wakayama": ("【新宮】おすすめ観光スポット3選｜和歌山県の旅",
   "和歌山県新宮市は、紀伊半島の先端にある街。熊野速玉大社（JR新宮駅から徒歩約15分）、神倉神社（徒歩約20分）、徐福公園（徒歩約10分）を紹介します。"),
 "utsukushigahara": ("【美ヶ原】おすすめ観光スポット3選｜長野県の旅",
   "美ヶ原は、長野県の中部に広がる日本最大級の溶岩台地。標高2000m。美しの塔、王ヶ頭（標高2034m）、美ヶ原牧場を紹介します。"),
 "ginzan-onsen": ("【銀山温泉】おすすめ観光スポット3選｜山形県の旅",
   "山形県尾花沢市の銀山温泉は、大正ロマンの木造旅館が川沿いに並ぶ温泉地。能登屋旅館、白銀の滝（温泉街から徒歩約15分）、銀山川沿い散策（片道約300m）を紹介します。"),
 "takachihogo-shishiku": ("【椎葉村】おすすめ観光スポット3選｜宮崎県の旅",
   "宮崎県東臼杵郡の椎葉村は、山深くにある村。鶴富屋敷（営業時間9:00〜17:00）、椎葉民俗芸能博物館、向坂山（標高1684m）を紹介します。"),
}

# ---- (b) リードの文ごとの判断（パターンに一致＝HIT／パターンが拾えなかった体験の報告＝手動） ----
LEAD = {  # (id, 文) -> (action, 新, 理由)
 ("hachimantai", "その静けさの中に、地面から熱が湧き出ている。"): ("外す", None, "パターン（見え方）・事実語なし"),
 ("hachimantai", "ここに来るたびに思う。"): ("外す", None, "手動: 一人称の感想（パターンが拾えなかった）"),
 ("hachimantai", "地球って、まだ生きているんだな、と。"): ("外す", None, "手動: 感想（パターンが拾えなかった）"),
 ("shingu-wakayama", "でも、歩くたびに何かが迫ってくる。"): ("外す", None, "手動: 体験の感想（パターンが拾えなかった）"),
 ("shingu-wakayama", "神話の時代から続く空気が、冬の冷たさの中に漂っている。"): ("外す", None, "パターン・事実語なし"),
 ("shingu-wakayama", "観光地らしくない静けさが、むしろ心に刺さった。"): ("外す", None, "パターン・事実語なし"),
 ("utsukushigahara", "標高2000mの世界は、別の星みたいだ。"): ("直す", "標高2000mの世界。", "比喩を外し、数字だけ残す"),
 ("utsukushigahara", "雲が足元に広がって、風が耳を切る。"): ("外す", None, "パターン（見え方）・事実語なし"),
 ("utsukushigahara", "それでも、たどり着いた瞬間に全部帳消しになる景色がある。"): ("外す", None, "パターン・事実語なし"),
 ("utsukushigahara", "特に冬。"): ("外す", None, "手動: 次の文を外すと宙に浮く"),
 ("utsukushigahara", "雪と氷と静寂だけが残るあの高原は、一生忘れられない。"): ("外す", None, "パターン・事実語なし"),
 ("ginzan-onsen", "銀山温泉に着いたのは夕方5時過ぎ。"): ("外す", None, "パターン（行った・訪れた報告）。時刻は着いた時刻で、その場所の事実ではない"),
 ("ginzan-onsen", "駐車場から歩き始めた瞬間、時代が変わった感覚がした。"): ("外す", None, "手動: 体験の感想（パターンが拾えなかった）"),
 ("takachihogo-shishiku", "そのたびに、現代が少しずつ遠くなる。"): ("外す", None, "手動: 体験の感想（パターンが拾えなかった）"),
 ("takachihogo-shishiku", "椎葉に着くころには、時間の流れまで変わっている気がした。"): ("外す", None, "パターン（行った・訪れた報告）"),
}
# 減ってよい数字・固有名詞（理由つき）
ACC = {("ginzan-onsen", "5時"): "着いた時刻（その場所の事実ではない）",
       ("ginzan-onsen", "5時過ぎ"): "着いた時刻（その場所の事実ではない）",
       ("isawa-onsen", "8時"): "見出しの中の、見た時刻（体験の報告）",
       ("isawa-onsen", "夜8時"): "見出しの中の、見た時刻（体験の報告）",
       ("usuki", "1000年前"): "見出しの比喩の中の数字（臼杵石仏の記述は本文・見出しの他の語に残る）",
       ("hachimantai", "雪原"): "見出しの景色の描写の中の地形語（藤七温泉の見出し）",
       ("usuki", "1000年"): "見出しの比喩の中の数字",
       ("hijori-onsen", "渓谷"): "見出しの形容つきの地形語（銅山川の見出し）",
       ("mikurajima", "30cm"): "見出しの中の、見かけた水深（体験の報告）",
       ("mikurajima", "30c"): "見出しの中の、見かけた水深（体験の報告）"}

# ---- (c) 見出し（｜の後ろの言い回しだけ直す。前の場所名は変えない） ----
TITLES = {
 "suo-oshima": ["片添ヶ浜", "大島大橋", "みかん狩り｜木から取って、その場で食べる"],
 "isawa-onsen": ["石和温泉街", "笛吹川河川敷", "ぶどう畑とワイナリー｜1500円のグラス"],
 "yobetsu": ["積丹岬", "神威岬｜20分歩く", "島武意海岸"],
 "ikoma-kogen": ["コスモス畑｜100万本の花", "ひまわり畑｜夏の終わり", "霧島連山の眺望"],
 "awashima-island": ["粟島浦港", "内浦海水浴場", "釜谷集落"],
 "kamakura": ["鎌倉大仏", "長谷寺", "鶴岡八幡宮"],
 "himeshima": ["姫島七不思議", "姫島港", "阿弥陀瀬温泉｜潮が引いたときだけ現れる"],
 "muroto-cape": ["室戸岬", "御厨人窟｜空海", "最御崎寺（24番）｜四国霊場"],
 "honjima": ["笠島集落", "塩飽勤番所｜幕府公認の自治", "本島泊海水浴場"],
 "notsuke-hanto": ["トドワラ", "ナラワラ", "野付湾"],
 "gen_北海_黒松内温泉": ["黒松内温泉ぶなの森", "黒松内の街歩き", "冬の黒松内の夜"],
 "hachimantai": ["八幡平頂上", "藤七温泉", "松川温泉"],
 "shingu-wakayama": ["熊野速玉大社", "神倉神社｜538段", "徐福公園｜2200年前の伝説"],
 "takehara": ["町並み保存地区", "普明閣", "竹鶴酒造｜ニッカの原点"],
 "utsukushigahara": ["美しの塔", "王ヶ頭", "美ヶ原牧場"],
 "ginzan-onsen": ["能登屋旅館｜100年前の木造建築", "白銀の滝", "銀山川沿い散策｜夜7時"],
 "takachihogo-shishiku": ["鶴富屋敷｜800年前の恋", "椎葉民俗芸能博物館", "向坂山"],
 "mikurajima": ["御蔵島港", "イルカウォッチング", "ハイキングコース"],
 "usuki": ["臼杵石仏｜1000年前", "二王座歴史の道", "サーラ・デ・うすき"],
 "hijori-onsen": ["肘折温泉街｜湯治の文化", "肘折の朝市｜朝6時に始まる市", "銅山川"],
}

def tok(text, vocab): return {t for t in L.tokens(text, vocab) if t not in L.GENERIC_TOKENS}

report = []
new_dests = copy.deepcopy(dests); ND = {d["id"]: d for d in new_dests}
for pid in sel:
    path = os.path.join(A, pid + ".json")
    art = json.load(open(path, encoding="utf-8")); new = copy.deepcopy(art)
    vocab = L.page_vocab(art, DEST.get(pid)); problems = []; lead_rm = []; lead_rw = []; ttl = []
    # (b) lead
    if pid in SEO:
        out = []
        for li, s in L.split_sentences(art["lead"]):
            if not s: out.append((li, "")); continue
            dec = LEAD.get((pid, s))
            if not dec: out.append((li, s)); continue
            act, nw, why = dec
            if act == "外す": lead_rm.append({"文": s, "理由": why}); out.append((li, None))
            else:
                allowed = set(WORDS.findall(s)); extra = [w for w in WORDS.findall(nw) if w not in allowed and not any(w in a for a in allowed)]
                if extra: problems.append(f"リードの直しに元に無い語: {extra}")
                lead_rw.append({"文": s, "新": nw, "理由": why}); out.append((li, nw))
        lines = {}; order = []
        for li, s in out:
            lines.setdefault(li, []);
            if li not in order: order.append(li)
            if s is not None: lines[li].append(s)
        keep = [("".join(lines[li])) for li in order if not ("".join(lines[li]) == "" and art["lead"].split("\n")[li].strip() != "")]
        new["lead"] = "\n".join(keep).strip("\n")
        if not new["lead"].strip(): problems.append("リードが空になる")
    # (c) titles
    secs = art.get("sections") or []
    want = TITLES[pid]
    if len(want) != len(secs): problems.append("見出しの数が違う")
    for i, s in enumerate(secs):
        old = s.get("title", ""); nw = want[i]
        pre_old = old.split("｜")[0]; pre_new = nw.split("｜")[0]
        if pre_old != pre_new: problems.append(f"見出し{i}の場所名が変わる: {pre_old}→{pre_new}")
        tail_old = old.split("｜", 1)[1] if "｜" in old else ""
        tail_new = nw.split("｜", 1)[1] if "｜" in nw else ""
        allowed = set(WORDS.findall(tail_old))
        extra = [w for w in WORDS.findall(tail_new) if w not in allowed and not any(w in a for a in allowed)]
        if extra: problems.append(f"見出し{i}に元に無い語: {extra}")
        if nw != old: ttl.append({"番号": i + 1, "前": old, "後": nw})
        new["sections"][i]["title"] = nw
    # 検査: トークン（リード＋見出し。本文は今回触らない）
    def scope(a): return "\n".join([a.get("lead", "")] + [x.get("title", "") for x in a.get("sections") or []])
    tb, ta = tok(scope(art), vocab), tok(scope(new), vocab)
    other_text = "\n".join(x.get("body", "") + x.get("info", "") for x in art.get("sections") or [])
    lost = sorted(t for t in tb - ta if t not in other_text)
    lost_ng = [t for t in lost if (pid, t) not in ACC]; lost_ok = {t: ACC[(pid, t)] for t in lost if (pid, t) in ACC}
    if lost_ng: problems.append(f"数字・固有名詞が減った: {lost_ng}")
    if ta - tb: problems.append(f"数字・固有名詞が増えた: {sorted(ta - tb)}")
    # 触らない場所
    a2, n2 = copy.deepcopy(art), copy.deepcopy(new)
    for x in (a2, n2):
        x["lead"] = ""
        for s in x.get("sections") or []: s["title"] = ""
    if a2 != n2: problems.append("リード・見出し以外が変わっている")
    # (a) seo
    seo_rep = None
    if pid in SEO:
        t, dsc = SEO[pid]
        base = "\n".join([art["lead"]] + [x.get("info", "") for x in secs] + [x.get("title", "") for x in secs])
        vb = L.page_vocab(art, DEST.get(pid))
        extra = sorted(tok(dsc, vb) - tok(base + "\n" + DEST[pid].get("name", ""), vb))
        nums = sorted(set(re.findall(r"[0-9０-９][0-9０-９,，]*", dsc)) - set(re.findall(r"[0-9０-９][0-9０-９,，]*", base)))
        if extra or nums: problems.append(f"description に元のリード・info・見出しに無い語/数字: {extra}{nums}")
        if len(dsc) < 60: problems.append(f"description が短い（{len(dsc)}字）")
        ND[pid]["seo"] = {"title": t, "description": dsc}
        seo_rep = {"title": t, "新description": dsc, "字数": len(dsc)}
    rep = {"id": pid, "リードの外した文": lead_rm, "リードの直した文": lead_rw, "見出し": ttl, "seo": seo_rep, "減った数字・固有名詞": lost_ok, "問題": problems,
           "リード前": art["lead"], "リード後": new["lead"]}
    report.append(rep)
    if not problems and not DRY:
        open(path, "w", encoding="utf-8").write(json.dumps(new, ensure_ascii=False, indent=2) + "\n")
bad = [r for r in report if r["問題"]]
if not DRY and not bad:
    open(DPATH, "w", encoding="utf-8").write(json.dumps(new_dests, ensure_ascii=False, indent=2) + "\n")
    json.dump(report, open(os.path.join(OUT, "apply2_report.json"), "w"), ensure_ascii=False, indent=1)
    json.dump([{"id": p, "トークン": t, "理由": w} for p, t, w in [(k[0], k[1], v) for k, v in ACC.items()]], open(os.path.join(OUT, "accepted_loss2.json"), "w"), ensure_ascii=False, indent=1)
for r in report:
    print(r["id"].ljust(22), "見出し", len(r["見出し"]), "リード外す", len(r["リードの外した文"]), "直す", len(r["リードの直した文"]), "減:", list(r["減った数字・固有名詞"]), "問題:", r["問題"])
print("DRY" if DRY else ("止めた（問題あり・何も書いていない）" if bad else "書いた"))
