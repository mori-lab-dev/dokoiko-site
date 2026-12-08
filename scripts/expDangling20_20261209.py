#!/usr/bin/env python3
"""expDangling20_20261209.py — 公開済み20ページの「外した文の直後で指示語で始まる文」を、第1段と同じ規則で外す（2026-12-09・案2の判断 1）。作業コピーのみ。
 元の記事（6ffcd6fd = 案2の前）と、いまの記事を文の並びで突き合わせ、外した文の直後にあたる文が指示語で始まり、事実語・助言語を含まなければ外す（安定するまで）。
  python3 scripts/expDangling20_20261209.py [--dry]"""
import json, os, re, sys, subprocess, copy
sys.path.insert(0, os.path.dirname(__file__))
import expLib20261208 as L
import importlib.util
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DRY = "--dry" in sys.argv
ADVICE = re.compile(r"(?:といい|ほうがいい|方がいい|のがいい|がおすすめ|おすすめ|オススメ|べき|ください|ておこう|おこう|ましょう|狙い目|狙う|狙って|気をつけ|気を付け|注意|避け|必要|持って行|持っていく|持参|予約|事前|混む|混雑|混み|すること|しておく|ておく|ておきたい|おきたい|したい|た方が|たほうが|ほうが|余裕|備え|早め|早めに|無理|控え|禁止)")
DEMO = re.compile(r"^(?!それでも|それから|それに|それで|そのため|その上|そのうえ)(?:これ|それ|ここ|そこ|この|その|あの|あれ|そんな|こんな|あんな|こうした|そうした|こういう|そういう|ああいう)")
DEST = {d["id"]: d for d in json.load(open(os.path.join(R, "src/data/destinations.json"), encoding="utf-8"))}
sel = [r["id"] for r in json.load(open(os.path.join(R, "logs/exp_remove_20261208/selection.json"), encoding="utf-8"))["選んだ20"]]
def frozen_lead(pid):
    d = DEST[pid]; return not (((d.get("seo") or {}).get("description")))
def rebuild(text, res):
    lines = {}; order = []
    for li, s in res:
        if li not in lines: lines[li] = []; order.append(li)
        if s is not None: lines[li].append(s)
    orig = text.split("\n"); out = []
    for li in order:
        j = "".join(lines[li])
        if j == "" and orig[li].strip() != "": continue
        out.append(j)
    while out and out[0] == "": out.pop(0)
    while out and out[-1] == "": out.pop()
    cl = []
    for x in out:
        if x == "" and cl and cl[-1] == "": continue
        cl.append(x)
    return "\n".join(cl)
out_rep = []; problems_all = []
for pid in sel:
    path = os.path.join(R, "src/data/articles", pid + ".json")
    cur = json.load(open(path, encoding="utf-8")); new = copy.deepcopy(cur)
    orig = json.loads(subprocess.check_output(["git", "-C", R, "show", f"6ffcd6fd:src/data/articles/{pid}.json"]))
    r1 = json.load(open(os.path.join(R, "logs/exp_remove_20261208/report", pid + ".json"), encoding="utf-8"))
    removed_texts = {(x["場所"], x["文"]) for x in r1["外した文"]}
    try:
        r2 = [x for x in json.load(open(os.path.join(R, "logs/exp_remove_20261208/apply2_report.json"), encoding="utf-8")) if x["id"] == pid][0]
        removed_texts |= {("lead", x["文"]) for x in r2["リードの外した文"]}
    except Exception: pass
    removed_texts -= {("sections[1].body", "冬は足元が凍っているので、滑り止めのアタッチメントを持っていくべきだ。"), ("sections[1].body", "入ってすぐ、紫陽花のシーズンは整理券が必要だと知った。")}   # 2回目の公開で戻した文
    vocab = L.page_vocab(cur, DEST.get(pid)); rm = []; kept = []; fz = []; probs = []
    ocur = dict(L.article_units(cur))
    for loc, otext in L.article_units(orig):
        if loc not in ocur: continue
        o_sents = [(li, s) for li, s in L.split_sentences(otext) if s]
        c_pairs = L.split_sentences(ocur[loc]); c_sents = [s for li, s in c_pairs if s]
        n_keep = sum(1 for li, s in o_sents if (loc, s) not in removed_texts)
        if n_keep != len(c_sents): probs.append(f"{loc}: 突き合わせが合わない（元で残る文 {n_keep}・いま {len(c_sents)}）"); continue
        flags = []                                                  # 元の文ごと: 外した=None / 残った=いまの文
        ptr = 0
        for li, s in o_sents:
            if (loc, s) in removed_texts: flags.append(None)
            else: flags.append(c_sents[ptr]); ptr += 1
        changed = True; dropped = set()
        while changed:
            changed = False; prev = False
            for i, f in enumerate(flags):
                if f is None: prev = True; continue
                if prev and DEMO.match(f):
                    fact = bool(L.tokens(f, vocab)) or bool(L.FACTUAL.search(f))
                    if fact or ADVICE.search(f): kept.append({"場所": loc, "文": f, "理由": "事実語を含む" if fact else "助言語を含む"})
                    elif loc == "lead" and frozen_lead(pid): fz.append({"場所": loc, "文": f})
                    else: flags[i] = None; rm.append({"場所": loc, "文": f}); dropped.add(f); changed = True; prev = True; continue
                prev = False
        if dropped:
            res = [(li, None if s in dropped else s) for li, s in c_pairs]
            nt = rebuild(ocur[loc], res)
            if not nt.strip(): probs.append(f"{loc}: 全部外れる"); continue
            L.set_field(new, loc, nt)
    # 検査
    vb = L.page_vocab(cur, DEST.get(pid))
    tb, ta = L.tokens(L.all_text(cur), vb), L.tokens(L.all_text(new), vb)
    lost = sorted(t for t in tb - ta if t not in L.GENERIC_TOKENS)
    if lost: probs.append(f"数字・固有名詞が減った: {lost}")
    if ta - tb: probs.append(f"数字・固有名詞が増えた: {sorted(ta - tb)}")
    a2, n2 = copy.deepcopy(cur), copy.deepcopy(new)
    for loc, _ in L.article_units(cur): L.set_field(a2, loc, ""); L.set_field(n2, loc, "")
    if a2 != n2: probs.append("本文以外が変わっている")
    ratio = len(L.all_text(new)) / max(len(L.all_text(orig)), 1)
    if ratio < 0.30: probs.append("元の30%未満")
    out_rep.append({"id": pid, "指示語で追加して外した文": rm, "残した（事実語・助言語）": kept, "lead凍結": fz, "問題": probs, "元に対する割合": round(ratio, 3)})
    problems_all += probs
    if rm and not probs and not DRY:
        open(path, "w", encoding="utf-8").write(json.dumps(new, ensure_ascii=False, indent=2) + "\n")
if not DRY:
    json.dump(out_rep, open(os.path.join(R, "logs/exp_all_20261208/dangling20_report.json"), "w"), ensure_ascii=False, indent=1)
for r in out_rep: print(r["id"].ljust(22), "追加で外す", len(r["指示語で追加して外した文"]), "残す", len(r["残した（事実語・助言語）"]), "凍結", len(r["lead凍結"]), r["問題"])
print("問題あり" if problems_all else "問題なし")
