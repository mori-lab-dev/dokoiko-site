#!/usr/bin/env python3
"""折りたたみの直しの前後比べ（読むだけ）。前 = wt_lead_abc_1211/dist（041da275）、後 = wt_fold_1212/dist（0afcaebe＋直し）
前後の間に案C（139旅先の説明文）と誤り2件（wajima-asaichi・一関）の変更が入るので、その旅先は比べない。
見ること: meta description・ld+json が同じ／本文の文字（タグを除き「続きを読む ↓」を除く）が同じ／「続きを読む」の数"""
import json
import re
import sys
import unicodedata
from pathlib import Path

A = Path("/Users/moririn/MORI-LAB/projects/wt_lead_abc_1211/dist/destinations")
B = Path("/Users/moririn/MORI-LAB/projects/wt_fold_1212/dist/destinations")
skip = {r["id"] for r in json.load(open("/Users/moririn/MORI-LAB/projects/wt_fold_1212/logs/lead_c_20261211/rewrite_table.json", encoding="utf-8"))}
skip |= {"wajima-asaichi", "ichinoseki"}
N = lambda s: unicodedata.normalize("NFC", s)


def parts(h):
    meta = re.findall(r'<meta name="description" content="([^"]*)"', h)
    ld = re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', h, re.S)
    body = h[h.find("<body"):]
    body = re.sub(r"<script.*?</script>|<style.*?</style>", "", body, flags=re.S)
    txt = re.sub(r"<[^>]+>", "", body)
    folds = txt.count("続きを読む ↓")
    txt = re.sub(r"\s+", "", txt.replace("続きを読む ↓", ""))
    return meta, ld, txt, folds


n = same = 0
bad = []
fold_change = {}
for d in sorted(B.iterdir()):
    pid = N(d.name)
    fa, fb = A / d.name / "index.html", d / "index.html"
    if not fa.exists() or not fb.exists():
        continue
    if pid in skip:
        continue
    n += 1
    ma, la, ta, ka = parts(fa.read_text(encoding="utf-8"))
    mb, lb, tb, kb = parts(fb.read_text(encoding="utf-8"))
    p = []
    if ma != mb: p.append("meta")
    if la != lb: p.append("ld+json")
    if ta != tb: p.append("本文の文字")
    if p: bad.append((pid, p))
    else: same += 1
    if ka != kb: fold_change[pid] = (ka, kb)
print(f"比べた旅先ページ {n}（案C と誤り2件の {len(skip)} は除く）・meta・ld+json・本文の文字が同じ {same}・違う {len(bad)}")
for b in bad[:20]: print("  ", b)
from collections import Counter
print("「続きを読む」の数が変わったページ", len(fold_change), Counter(f"{a}→{b}" for a, b in fold_change.values()))
