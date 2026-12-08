#!/usr/bin/env python3
"""expApplyStage2_20261209.py — 案2 第2段（過去形の体験の報告・作業コピーのみ）。元: 第1段: 事実を含まず、体験風の語りのパターンに一致する文を、全ページの記事から外す（2026-12-08）。作業コピーのみ・公開しない。
  python3 scripts/expApplyAll20261208.py [--dry]
 規則（20ページと同じ機械検査）:
  ・パターン（expLib の PATTERNS）に一致し、事実トークン（数字・地名・そのページの固有名詞・事実語）を含まない文だけを外す。
  ・事実を含む該当の文（判断が要る文）は触らない。種類別の件数と例だけ数える。
  ・助言・勧め（おすすめ・べきだ・正解だ 等）はパターンに無い＝外さない。
  ・見出し・info・画像の説明・destinations.json・seo は触らない。meta description が lead から作られるページ（seo.description が無い）の lead は触らない（外せたはずの文は数える）。
  ・単位（lead・各節の本文・モデルコース・tips・bestSeason）の文が全部外れるときは、その単位は外さない（空にしない）。
  ・数字・固有名詞のトークンが減る／増える、元の30%未満になる、本文以外が変わる、のどれかなら、そのページは直さず一覧にする。
  ・dry-run は何も書かない。"""
import json, os, re, sys, copy, subprocess, random
sys.path.insert(0, os.path.dirname(__file__))
import expLib20261208 as L
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
A = os.path.join(R, "src/data/articles"); OUT = os.path.join(R, "logs/exp_s2_20261209")
DRY = "--dry" in sys.argv
DEST = {d["id"]: d for d in json.load(open(os.path.join(R, "src/data/destinations.json"), encoding="utf-8"))}
DONE20 = set()   # 第2段は20ページも含む
GSC = "/Users/moririn/MORI-LAB/projects/dokoiko-site/logs/gsc/inspect_2026-12-01.jsonl"
from urllib.parse import unquote
REG = set()
for l in open(GSC, encoding="utf-8"):
    j = json.loads(l)
    if "/destinations/" in j["url"] and j["verdict"] == "PASS":
        REG.add(unquote(j["url"].rstrip("/").split("/")[-1]))

if not DRY and "--force" not in sys.argv:
    ch = subprocess.run(["git", "-C", R, "diff", "--name-only", "--", "src/data/articles"], capture_output=True, text=True).stdout.split()
    if ch:
        print("既に記事が直してある（git の差分あり）。やり直すなら git checkout -- src/data/articles のあとに流す"); sys.exit(2)

# 助言・勧め（案2の判断4: 外さない）。体験風の語りのパターン（「行くと」「足元」など）が助言の文に当たる誤爆を防ぐため、これを含む文は外さない（保守的: 比較の「ほうが」も残す）
ADVICE = re.compile(r"(?:といい|ほうがいい|方がいい|のがいい|がおすすめ|おすすめ|オススメ|べき|ください|ておこう|おこう|ましょう|狙い目|狙う|狙って|気をつけ|気を付け|注意|避け|必要|持って行|持っていく|持参|予約|事前|混む|混雑|混み|すること|しておく|ておく|ておきたい|おきたい|したい|た方が|たほうが|ほうが|余裕|備え|早め|早めに|無理|控え|禁止)")

P2 = {
 "受益・させられ": r"(?:てくれた|てもらった|てくださった|させられた|されてしまった)",
 "心の動きの過去": r"(?:後悔した|感動した|驚いた|びっくり|ほっとした|ほっとする|笑った|疲れた|迷った|悩んだ|焦った|怖かった|嬉しかった|うれしかった|悔しかった|寂しかった|名残惜し|もっとゆっくりしたかった|したくなった|行きたくなった|見入った|見とれた|見惚れた|立ち尽くし|立ち止まった)",
 "口語の評価の過去": r"(?:うまかった|おいしかった|美味しかった|よかった|良かった|楽しかった|やけに|びっくりするくらい|ずるい|ありえない|とんでもな|めちゃ|超(?![えす過越])|ひどかった|固かった|冷たかった|重かった|濃かった|甘かった|軽かった|ぜんぜん|全然|楽しい|すごかった|すごく|すごい)",
 "知覚の過去": r"(?:見えた|聞こえた|漂っていた|広がっていた|響いていた|立っていた|揺れていた|光っていた|輝いていた|浮かんでいた|染まっていた|包まれた|襲われた|迎えてくれた)",
 "一人称の動作": r"(?:てみた|ていた。$|ながら歩いた|ながら食べた|ながら飲んだ|ながら眺め|何も考えず|ただ立っている|ただ、見ている|考えていたわけじゃない)",
}
P2C = {k: re.compile(v) for k, v in P2.items()}
EXCL = re.compile(r"(?:(?:全然|ぜんぜん).{0,8}違|楽しい|すごい|すごく|すごかった|(?:ば|たら)(?:よかった|良かった))")   # 「〜ればよかった」型は助言にも読めるので外さない（止まる⑥への返事）   # 除外（要判断の一覧に回す）
class _L2:
    pass
def classify2(s):
    return [{"種類": k, "型": k, "一致": m.group()} for k, rx in P2C.items() for m in [rx.search(s)] if m]
def desc_from_lead(pid):
    d = DEST.get(pid) or {}
    return not (((d.get("seo") or {}).get("description")) or (((d.get("carFree") or {}).get("seo") or {}).get("description")))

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

# 案2 の判断（止まる⑤への返事 1）: 外した文の直後の文が指示語で始まり、事実語も助言語も含まないときは同じ規則で外す（安定するまで繰り返す）。
# 「それでも・それから・それに・そのため・その上」などの接続語は指示語に数えない。
DEMO = re.compile(r"^(?!それでも|それから|それに|それで|そのため|その上|そのうえ)(?:これ|それ|ここ|そこ|この|その|あの|あれ|そんな|こんな|あんな|こうした|そうした|こういう|そういう|ああいう)")

def dangling_pass(loc, res, vocab, freeze_lead, rm_here, kept_dem, frozen_dem):
    seen = set(); changed = True
    while changed:
        changed = False; prev = False
        for idx, (li, s) in enumerate(res):
            if s == "": continue
            if s is None: prev = True; continue
            if prev and DEMO.match(s):
                has_fact = bool(L.tokens(s, vocab)) or bool(L.FACTUAL.search(s))
                if has_fact or ADVICE.search(s):
                    if (loc, s) not in seen: seen.add((loc, s)); kept_dem.append({"場所": loc, "文": s, "理由": "事実語を含む" if has_fact else "助言語を含む"})
                elif loc == "lead" and freeze_lead:
                    if (loc, s) not in seen: seen.add((loc, s)); frozen_dem.append({"場所": loc, "文": s, "種類": ["指示語で追加"]})
                elif s.rstrip().endswith(("、", "，", ",")):
                    if (loc, s) not in seen: seen.add((loc, s)); kept_dem.append({"場所": loc, "文": s, "理由": "文の途中で切れている（読点で終わる断片）"})
                else:
                    res[idx] = (li, None); rm_here.append({"場所": loc, "文": s, "種類": ["指示語で追加"]}); changed = True; prev = True; continue
            prev = False

def process(art, pid):
    vocab = L.page_vocab(art, DEST.get(pid)); freeze_lead = desc_from_lead(pid)
    new = copy.deepcopy(art); removed = []; facts = []; frozen = []; protected = []; advice = []; kept_dem = []; frozen_dem = []; excluded = []
    for loc, text in L.article_units(art):
        res = []; rm_here = []; fact_here = []
        for li, s in L.split_sentences(text):
            if not s: res.append((li, "")); continue
            hit = classify2(s)
            if not hit: res.append((li, s)); continue
            has_fact = bool(L.tokens(s, vocab)) or bool(L.FACTUAL.search(s))
            types = sorted({h["種類"] for h in hit})
            if has_fact:
                fact_here.append({"場所": loc, "文": s, "種類": types, "事実": sorted(L.tokens(s, vocab))[:4] or ["事実語"]}); res.append((li, s)); continue
            if s.rstrip().endswith(("、", "，", ",")):
                excluded.append({"場所": loc, "文": s, "種類": types, "理由": "文の途中で切れている（読点で終わる断片）"}); res.append((li, s)); continue
            if EXCL.search(s):
                excluded.append({"場所": loc, "文": s, "種類": types}); res.append((li, s)); continue
            if ADVICE.search(s):
                advice.append({"場所": loc, "文": s, "種類": types}); res.append((li, s)); continue
            if loc == "lead" and freeze_lead:
                frozen.append({"場所": loc, "文": s, "種類": types}); res.append((li, s)); continue
            rm_here.append({"場所": loc, "文": s, "種類": types}); res.append((li, None))
        facts += fact_here
        if rm_here:
            dangling_pass(loc, res, vocab, freeze_lead, rm_here, kept_dem, frozen_dem)
            nt = rebuild(text, res)
            if not nt.strip():
                protected += rm_here                                   # 単位が全部外れる → 外さない
                continue
            L.set_field(new, loc, nt); removed += rm_here
    return new, removed, facts, frozen, protected, advice, kept_dem, frozen_dem, excluded

summary = []; skipped = []
os.makedirs(os.path.join(OUT, "report"), exist_ok=True)
files = sorted(f for f in os.listdir(A) if f.endswith(".json"))
for f in files:
    pid = f[:-5]
    if pid in DONE20: continue
    if pid not in DEST:
        skipped.append({"id": pid, "理由": "旅先ページが無い記事（触らない・集計から分ける）"}); continue
    path = os.path.join(A, f); art = json.load(open(path, encoding="utf-8"))
    if not L.article_units(art):
        skipped.append({"id": pid, "理由": "本文の単位が無い（groups だけの統合ページなど）"}); continue
    new, removed, facts, frozen, protected, advice, kept_dem, frozen_dem, excluded = process(art, pid)
    vocab = L.page_vocab(art, DEST.get(pid))
    bt, at = L.all_text(art), L.all_text(new)
    tb, ta = L.tokens(bt, vocab), L.tokens(at, vocab)
    lost = sorted(t for t in tb - ta if t not in L.GENERIC_TOKENS); added = sorted(ta - tb)
    problems = []
    if lost: problems.append(f"数字・固有名詞が減った: {lost}")
    if added: problems.append(f"数字・固有名詞が増えた: {added}")
    a2, n2 = copy.deepcopy(art), copy.deepcopy(new)
    for loc, _ in L.article_units(art): L.set_field(a2, loc, ""); L.set_field(n2, loc, "")
    if a2 != n2: problems.append("本文以外が変わっている")
    ratio = len(at) / max(len(bt), 1)
    status = "対象外（外す文なし）" if not removed else "直した"
    if removed and ratio < 0.30: status = "薄くなりすぎるので直さない"
    elif removed and problems: status = "止めた（問題あり）"
    rep = {"id": pid, "名前": (DEST.get(pid) or {}).get("name"), "登録済み": pid in REG, "状態": status, "文字数": {"前": len(bt), "後": len(at), "割合": round(ratio, 3)},
           "外した文の数": len(removed), "事実を含む該当の文の数": len(facts), "lead凍結で外せなかった文の数": len(frozen), "全部外れるので外さなかった文の数": len(protected), "助言のため残した文の数": len(advice), "指示語で追加して外した文の数": sum(1 for x in removed if x["種類"] == ["指示語で追加"]), "除外した要判断の文": excluded, "要判断の文の数": len(excluded), "指示語で始まるが事実語・助言語があり残した文": kept_dem, "指示語で始まるがlead凍結で外せなかった文": frozen_dem,
           "外した文": removed, "事実を含む該当の文": facts, "lead凍結": frozen, "全部外れるので外さなかった文": protected, "助言のため残した文": advice, "問題": problems}
    if not DRY:
        json.dump(rep, open(os.path.join(OUT, "report", pid + ".json"), "w"), ensure_ascii=False, indent=1)
        if status == "直した":
            open(path, "w", encoding="utf-8").write(json.dumps(new, ensure_ascii=False, indent=2) + "\n")
    rep_s = {k: rep[k] for k in ("id", "名前", "登録済み", "状態", "文字数", "外した文の数", "事実を含む該当の文の数", "lead凍結で外せなかった文の数", "全部外れるので外さなかった文の数", "助言のため残した文の数", "指示語で追加して外した文の数", "要判断の文の数", "問題")}
    rep_s["種類"] = {}
    for x in removed:
        for t in x["種類"]: rep_s["種類"][t] = rep_s["種類"].get(t, 0) + 1
    summary.append(rep_s)
if not DRY:
    json.dump(summary, open(os.path.join(OUT, "apply_summary.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(skipped, open(os.path.join(OUT, "skipped_pages.json"), "w"), ensure_ascii=False, indent=1)
n = len(summary); fixed = [s for s in summary if s["状態"] == "直した"]
print("対象", n, "直した", len(fixed), "外す文なし", sum(1 for s in summary if s["状態"].startswith("対象外")), "薄い", sum(1 for s in summary if s["状態"].startswith("薄")), "止めた", sum(1 for s in summary if s["状態"].startswith("止めた")), "スキップ", len(skipped))
print("外した文", sum(s["外した文の数"] for s in fixed), "文字", sum(s["文字数"]["前"] for s in fixed), "→", sum(s["文字数"]["後"] for s in fixed))
