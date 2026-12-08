#!/usr/bin/env python3
"""expApply20261208.py — 案2: 優先 20 ページの記事から体験風の語りを外す（2026-12-08）。作業コピーのみ。
  python3 scripts/expApply20261208.py [--dry]
 規則:
  ・パターンに該当する文（expLib の PATTERNS）のうち、数字・地名・そのページの固有名詞・事実語（料金・時刻・アクセスなど）を含まない文は外す
  ・事実を含む該当の文は、decisions.json の判断（残す / 直す / 外す）に従う。判断が無ければそのページは直さない（止める）
  ・直した文に、元の文に無い語（漢字・カタカナの 2 字以上の語）を足さない（許可語は decisions に書く）
  ・直す前後で、数字・地名・固有名詞のトークンが減ったら止める（accepted_loss.json に理由つきで載せたものだけ許す）。新しいトークンも足さない
  ・直したあとの本文が、元の 30% 未満になるページは直さない
 書き換える場所: lead / sections[].body / modelCourse.* / tips / bestSeason のみ（見出し・info・imageAlt・他のデータは変えない）"""
import json, os, re, sys, copy
sys.path.insert(0, os.path.dirname(__file__))
import expLib20261208 as L
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
A = os.path.join(R, "src/data/articles"); OUT = os.path.join(R, "logs/exp_remove_20261208")
DRY = "--dry" in sys.argv
DEST = {d["id"]: d for d in json.load(open(os.path.join(R, "src/data/destinations.json"), encoding="utf-8"))}
sel = json.load(open(os.path.join(OUT, "selection.json"), encoding="utf-8"))["選んだ20"]
DEC = {}
for d in json.load(open(os.path.join(OUT, "decisions.json"), encoding="utf-8")):
    DEC[(d["id"], d["文"])] = d
ACC = {(a["id"], a["トークン"]): a["理由"] for a in json.load(open(os.path.join(OUT, "accepted_loss.json"), encoding="utf-8"))}
WORDS = re.compile(r"[一-龥々ヶ]{2,}|[ァ-ヴー]{2,}|[0-9０-９][0-9０-９,，.．]*")

def rebuild(sent_list):
    """[(行, 文 or None)] から本文を作り直す。全部外れた行は消し、空行の連続は 1 つにして、先頭と末尾の空行は消す。"""
    lines = {}
    order = []
    for li, s in sent_list:
        if li not in lines:
            lines[li] = []; order.append(li)
        if s is not None:
            lines[li].append(s)
    out = []
    for li in order:
        txt = "".join(lines[li])
        orig_blank = txt == ""
        out.append(txt)
    # 空行の整理: 元から空行だった行は空のまま、文が全部外れて空になった行は消す（元から空行だった行は line 内に '' が入っている）
    return out

def desc_from_lead(pid):
    """title・description は触らない。seo.description が無いページは、description が記事の lead から作られる（[id].astro）ので、その lead は直さない。"""
    d = DEST.get(pid) or {}
    return not (((d.get("seo") or {}).get("description")) or (((d.get("carFree") or {}).get("seo") or {}).get("description")))

def process(art, pid):
    vocab = L.page_vocab(art, DEST.get(pid))
    freeze = {"lead"} if desc_from_lead(pid) else set()
    new = copy.deepcopy(art)
    removed, rewritten, kept_flag, problems = [], [], [], []
    for loc, text in L.article_units(art):
        if loc in freeze:
            continue                                       # description に使われる lead は変えない
        pairs = L.split_sentences(text)
        res = []
        for li, s in pairs:
            if not s:
                res.append((li, "")); continue
            hit = L.classify(s)
            key = (pid, s)
            dec = DEC.get(key)
            has_fact = bool(L.tokens(s, vocab)) or bool(L.FACTUAL.search(s))
            if dec:
                act = dec["action"]
            elif hit and has_fact:
                problems.append(f"判断が無い（事実を含む該当の文）: {loc} {s}"); res.append((li, s)); continue
            elif hit:
                act = "外す"; dec = {"理由": "・".join(sorted({h['種類'] for h in hit}))}
            else:
                res.append((li, s)); continue
            ctx = {"場所": loc, "文": s, "種類": sorted({h["種類"] for h in hit}), "理由": dec.get("理由", "")}
            if act == "外す":
                removed.append(ctx); res.append((li, None))
            elif act == "直す":
                nw = dec["新"]
                allowed = set(WORDS.findall(s)) | set(dec.get("許可語", []))
                extra = [w for w in WORDS.findall(nw) if w not in allowed and not any(w in a for a in allowed)]
                if extra:
                    problems.append(f"直した文に元に無い語: {extra} / {nw}")
                rewritten.append(dict(ctx, 新=nw)); res.append((li, nw))
            else:
                kept_flag.append(ctx); res.append((li, s))
        # 本文を作り直す
        lines = {}; order = []
        for li, s in res:
            if li not in lines:
                lines[li] = []; order.append(li)
            if s is not None:
                lines[li].append(s)
        orig_lines = text.split("\n")
        out = []
        for li in order:
            joined = "".join(lines[li])
            if joined == "" and orig_lines[li].strip() != "":
                continue                                  # 全部外れた行は消す
            out.append(joined)
        while out and out[0] == "": out.pop(0)
        while out and out[-1] == "": out.pop()
        cl = []
        for x in out:                                     # 空行の連続を 1 つに
            if x == "" and cl and cl[-1] == "": continue
            cl.append(x)
        nt = "\n".join(cl)
        if not nt.strip():
            problems.append(f"本文が空になる: {loc}")
        L.set_field(new, loc, nt)
    return new, removed, rewritten, kept_flag, problems

import subprocess
if "--force" not in sys.argv:
    changed = subprocess.run(["git", "-C", R, "diff", "--name-only", "--", "src/data/articles"], capture_output=True, text=True).stdout.split()
    if changed:
        print("既に記事が直してある（git の差分あり）。2 回流すと 2 回目は何も外れず、報告が空になる。やり直すなら git checkout -- src/data/articles のあとに流す（--force で強行）")
        sys.exit(2)
summary = []
for r in sel:
    pid = r["id"]; path = os.path.join(A, pid + ".json")
    art = json.load(open(path, encoding="utf-8"))
    new, removed, rewritten, kept_flag, problems = process(art, pid)
    vocab = L.page_vocab(art, DEST.get(pid))
    before_t, after_t = L.all_text(art), L.all_text(new)
    tb, ta = L.tokens(before_t, vocab), L.tokens(after_t, vocab)
    lost = sorted(t for t in tb - ta if t not in L.GENERIC_TOKENS)
    fixed_text = "\n".join([sec.get("title", "") + sec.get("info", "") + sec.get("imageAlt", "") for sec in art.get("sections") or []])
    still_on_page = {t: "見出し・info・画像の説明に同じ語が残る" for t in lost if t in fixed_text}
    lost = [t for t in lost if t not in still_on_page]
    added = sorted(ta - tb)
    lost_ok = {t: ACC[(pid, t)] for t in lost if (pid, t) in ACC}
    lost_ng = [t for t in lost if (pid, t) not in ACC]
    if lost_ng: problems.append(f"数字・固有名詞が減った: {lost_ng}")
    if added: problems.append(f"数字・固有名詞が増えた: {added}")
    # 触らない場所が変わっていないか
    a2, n2 = copy.deepcopy(art), copy.deepcopy(new)
    for loc, _ in L.article_units(art):
        L.set_field(a2, loc, ""); L.set_field(n2, loc, "")
    if a2 != n2: problems.append("本文以外（見出し・info・画像の説明など）が変わっている")
    ratio = len(after_t) / max(len(before_t), 1)
    status = "直した"
    if ratio < 0.30:
        status = "薄くなりすぎるので直さない"
    elif problems:
        status = "止めた（問題あり）"
    rep = {"id": pid, "名前": r["名前"], "状態": status, "leadを直していない（descriptionに使われるため）": desc_from_lead(pid), "文字数": {"前": len(before_t), "後": len(after_t), "割合": round(ratio, 3)},
           "外した文の数": len(removed), "直した文の数": len(rewritten), "該当だが残した文の数": len(kept_flag),
           "外した文": removed, "直した文": rewritten, "残した該当の文": kept_flag, "減った数字・固有名詞": lost_ok, "本文から消えたが見出し・infoに残る語": sorted(still_on_page), "問題": problems,
           "前": {"units": {loc: t for loc, t in L.article_units(art)}}, "後": {"units": {loc: t for loc, t in L.article_units(new)}}}
    if not DRY:                                       # dry-run は報告を書かない（書くと、直したあとの記事で空の報告に上書きされる）
        os.makedirs(os.path.join(OUT, "report"), exist_ok=True)
        json.dump(rep, open(os.path.join(OUT, "report", pid + ".json"), "w"), ensure_ascii=False, indent=1)
    if status == "直した" and not DRY:
        open(path, "w", encoding="utf-8").write(json.dumps(new, ensure_ascii=False, indent=2) + "\n")
    summary.append({k: rep[k] for k in ("id", "名前", "状態", "文字数", "外した文の数", "直した文の数", "該当だが残した文の数", "減った数字・固有名詞", "問題")})
if not DRY:
    json.dump(summary, open(os.path.join(OUT, "apply_summary.json"), "w"), ensure_ascii=False, indent=1)
for s in summary:
    print(f"{s['id'].ljust(22)} {s['状態']} 文字 {s['文字数']['前']}→{s['文字数']['後']}（{s['文字数']['割合']:.0%}）外す{s['外した文の数']}・直す{s['直した文の数']}・残す{s['該当だが残した文の数']} 減:{list(s['減った数字・固有名詞'])} 問題:{s['問題'][:2]}")
