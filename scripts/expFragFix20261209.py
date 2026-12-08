#!/usr/bin/env python3
"""expFragFix20261209.py — 第1段で外した「読点で終わる断片」の後始末（2026-12-09・案2 止まる⑥への返事 A-2）。作業コピー。
 旅先ページがある記事だけ。元（6ffcd6fd）といま（第1段公開後）を文の並びで突き合わせ、外した断片を含む「1つの文（句点まで）」ごとに判定する:
  ・続きの文が事実語か助言語を含む → 外した断片を元に戻す
  ・続きの文が事実語も助言語も含まず、体験の語り（第1段か第2段のパターンに当たる）→ 続きも外す
  ・続きも全部外れている → そのまま（問題なし）
  ・どちらとも言えない／突き合わせできない／lead 凍結 → 触らず一覧
  python3 scripts/expFragFix20261209.py [--dry]"""
import json, os, re, sys, subprocess, copy
sys.path.insert(0, os.path.dirname(__file__))
import expLib20261208 as L
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DRY = "--dry" in sys.argv
OUT = os.path.join(R, "logs/exp_frag_20261209"); os.makedirs(OUT, exist_ok=True)
DEST = {d["id"]: d for d in json.load(open(os.path.join(R, "src/data/destinations.json"), encoding="utf-8"))}
ADVICE = re.compile(r"(?:といい|ほうがいい|方がいい|のがいい|がおすすめ|おすすめ|オススメ|べき|ください|ておこう|おこう|ましょう|狙い目|狙う|狙って|気をつけ|気を付け|注意|避け|必要|持って行|持っていく|持参|予約|事前|混む|混雑|混み|すること|しておく|ておく|ておきたい|おきたい|したい|た方が|たほうが|ほうが|余裕|備え|早め|早めに|無理|控え|禁止|必須|あると安心|あると便利)")
P2 = re.compile(r"(?:てくれた|てもらった|後悔した|感動した|驚いた|びっくり|ほっとした|笑った|疲れた|迷った|嬉しかった|うれしかった|寂しかった|したくなった|見入った|見とれた|立ち尽くし|立ち止まった|うまかった|おいしかった|美味しかった|よかった|良かった|楽しかった|やけに|すごかった|固かった|冷たかった|見えた|聞こえた|漂っていた|広がっていた|浮かんでいた|包まれた|てみた|ていた。$|ただ立っている|思い直|思え|思った|思いながら|気持ち|背筋|感覚|気がし|悪くない|甲斐|笑われ|答えが返|すごくない|美しかった|雰囲気だ|せいだ|現実感|動きたくない)")
FRAG = ("、", "，", ",")
def frozen(pid):
    d = DEST[pid]; return not ((d.get("seo") or {}).get("description") or ((d.get("carFree") or {}).get("seo") or {}).get("description"))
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
rows = []; summary = {"続きも外す": 0, "断片を戻す": 0, "触らない": 0, "もともと続きも外れていた": 0}
for f in sorted(os.listdir(os.path.join(R, "src/data/articles"))):
    pid = f[:-5]
    if pid not in DEST: continue
    path = os.path.join(R, "src/data/articles", f)
    cur = json.load(open(path, encoding="utf-8"))
    try: orig = json.loads(subprocess.check_output(["git", "-C", R, "show", f"6ffcd6fd:src/data/articles/{f}"], stderr=subprocess.DEVNULL))
    except Exception: continue
    new = copy.deepcopy(cur); vocab = L.page_vocab(cur, DEST[pid]); changed = False
    cu = dict(L.article_units(cur))
    for loc, ot in L.article_units(orig):
        if loc not in cu: continue
        pairs = L.split_sentences(ot)
        csents = {}
        for li, s in L.split_sentences(cu[loc]):
            if s: csents[s] = csents.get(s, 0) + 1
        keep = []
        for li, s in pairs:
            if not s: keep.append(True); continue
            if csents.get(s, 0) > 0: csents[s] -= 1; keep.append(True)
            else: keep.append(False)
        if not any((not k) and s.rstrip().endswith(FRAG) for (li, s), k in zip(pairs, keep) if s): continue
        res0 = [(li, (s if k else None) if s else "") for (li, s), k in zip(pairs, keep)]
        if rebuild(ot, res0) != cu[loc]:
            for (li, s), k in zip(pairs, keep):
                if s and not k and s.rstrip().endswith(FRAG):
                    rows.append({"id": pid, "場所": loc, "断片": s, "続き": "", "判定": "触らない", "理由": "突き合わせできない（書き換えた文がある）"}); summary["触らない"] += 1
            continue
        # 文（句点まで）にまとめる
        idx = [i for i, (li, s) in enumerate(pairs) if s]
        groups = []; g = []
        for i in idx:
            g.append(i)
            if not pairs[i][1].rstrip().endswith(FRAG): groups.append(g); g = []
        if g: groups.append(g)
        for g in groups:
            frag_rm = [i for i in g if not keep[i] and pairs[i][1].rstrip().endswith(FRAG)]
            if not frag_rm: continue
            present = [i for i in g if keep[i]]
            fragtxt = "".join(pairs[i][1] for i in frag_rm); conttxt = "".join(pairs[i][1] for i in present)
            row = {"id": pid, "場所": loc, "断片": fragtxt, "続き": conttxt}
            if not present:
                row["判定"] = "もともと続きも外れていた"; summary[row["判定"]] += 1; rows.append(row); continue
            fact = any(L.tokens(pairs[i][1], vocab) or L.FACTUAL.search(pairs[i][1]) for i in present)
            adv = any(ADVICE.search(pairs[i][1]) for i in present)
            exp = all(L.classify(pairs[i][1]) or P2.search(pairs[i][1]) for i in present)
            if fact or adv:
                for i in g:
                    if not keep[i]: keep[i] = True
                row["判定"] = "断片を戻す"; row["理由"] = "続きに事実語" if fact else "続きに助言語"
            elif exp and not (loc == "lead" and frozen(pid)):
                for i in present: keep[i] = False
                row["判定"] = "続きも外す"; row["理由"] = "続きが体験の語り（事実語・助言語なし）"
            else:
                row["判定"] = "触らない"; row["理由"] = "lead 凍結" if (loc == "lead" and frozen(pid)) else "続きが体験の語りかどうか決められない"
            summary[row["判定"]] += 1; rows.append(row)
        res = [(li, (s if k else None) if s else "") for (li, s), k in zip(pairs, keep)]
        nt = rebuild(ot, res)
        if nt != cu[loc]:
            if not nt.strip(): continue
            L.set_field(new, loc, nt); changed = True
    if changed:
        tb, ta = L.tokens(L.all_text(cur), vocab), L.tokens(L.all_text(new), vocab)
        a2, n2 = copy.deepcopy(cur), copy.deepcopy(new)
        for loc, _ in L.article_units(cur): L.set_field(a2, loc, ""); L.set_field(n2, loc, "")
        bad = []
        if tb != ta: bad.append(f"トークンの増減 {sorted(tb ^ ta)}")
        if a2 != n2: bad.append("本文以外が変わる")
        if len(L.all_text(new)) < 0.3 * len(L.all_text(orig)): bad.append("30%未満")
        if bad:
            for r in rows:
                if r["id"] == pid and r["判定"] in ("断片を戻す", "続きも外す"): summary[r["判定"]] -= 1; r["判定"] = "触らない"; r["理由"] = "機械検査: " + "・".join(bad); summary["触らない"] += 1
            continue
        if not DRY: open(path, "w", encoding="utf-8").write(json.dumps(new, ensure_ascii=False, indent=2) + "\n")
if not DRY:
    json.dump({"内訳": summary, "一覧": rows}, open(os.path.join(OUT, "frag_report.json"), "w"), ensure_ascii=False, indent=1)
print(summary, "断片の文", len(rows))
