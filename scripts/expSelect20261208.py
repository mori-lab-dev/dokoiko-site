#!/usr/bin/env python3
"""expSelect20261208.py — 案2 の優先 20 ページの選び方と一覧（2026-12-08）。読み取りのみ。
 母集団: Search Console のインデックス確認（logs/gsc/inspect_2026-12-01.jsonl）で「登録済み」(PASS) の旅先ページのうち、記事（src/data/articles/<id>.json）があるページ。
 並べ方: 直近の閲覧数（表示回数・logs/gsc/perf_pages_2026-12-01.csv）の多い順を基本に、旅先の種類（温泉・島・街・山・自然）と地域が散るように 20 ページ。"""
import json, csv, os, sys
from urllib.parse import unquote, quote
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
M = os.environ.get("GSC_DIR", "/Users/moririn/MORI-LAB/projects/dokoiko-site/logs/gsc")
PICK = ["suo-oshima", "isawa-onsen", "yobetsu", "ikoma-kogen", "awashima-island", "kamakura", "himeshima", "muroto-cape", "honjima", "notsuke-hanto",
        "gen_北海_黒松内温泉", "hachimantai", "shingu-wakayama", "takehara", "utsukushigahara", "ginzan-onsen", "takachihogo-shishiku", "mikurajima", "usuki", "hijori-onsen"]
ins = {}
for l in open(os.path.join(M, "inspect_2026-12-01.jsonl"), encoding="utf-8"):
    j = json.loads(l); ins[j["url"]] = j
perf = {r["page"]: r for r in csv.DictReader(open(os.path.join(M, "perf_pages_2026-12-01.csv"), encoding="utf-8"))}
dest = {d["id"]: d for d in json.load(open(os.path.join(R, "src/data/destinations.json")))}
arts = set(f[:-5] for f in os.listdir(os.path.join(R, "src/data/articles")) if f.endswith(".json"))
pool = []
for u, j in ins.items():
    if "/destinations/" not in u or j["verdict"] != "PASS":
        continue
    pid = unquote(u.rstrip("/").split("/")[-1]); p = perf.get(u) or {}
    if pid in arts and pid in dest:
        pool.append({"id": pid, "url": u, "登録": j["coverageState"], "表示": int(p.get("impressions", 0) or 0), "クリック": int(p.get("clicks", 0) or 0),
                     "順位": round(float(p.get("position", 0) or 0), 1), "種類": dest[pid].get("destType"), "地域": dest[pid].get("region"), "名前": dest[pid].get("name")})
pool.sort(key=lambda r: -r["表示"])
byid = {r["id"]: r for r in pool}
sel = [byid[i] for i in PICK]
out = {"母集団": {"登録済みの旅先ページ": 142, "うち記事あり": len(pool)}, "選んだ20": sel, "選ばなかった上位": [r["id"] for r in pool[:30] if r["id"] not in PICK]}
os.makedirs(os.path.join(R, "logs/exp_remove_20261208"), exist_ok=True)
json.dump(out, open(os.path.join(R, "logs/exp_remove_20261208/selection.json"), "w"), ensure_ascii=False, indent=1)
for i, r in enumerate(sel, 1):
    print(f"{i:2d} {r['id']} | {r['名前']} | {r['種類']} | {r['地域']} | 表示 {r['表示']} クリック {r['クリック']} 順位 {r['順位']} | {r['url']}")
print("選ばなかった上位30のうち:", out["選ばなかった上位"])
