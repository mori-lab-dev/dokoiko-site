#!/usr/bin/env python3
"""47件の座標の近くの駅（手元の stations.json・LifeTrace 同梱）と、説明文に出てくる駅名の駅までの距離を出す（読むだけ）。
使い方: python3 near.py <items47.json> <stations.json> <出力.json>
"""
import json
import math
import re
import sys

items = json.load(open(sys.argv[1], encoding="utf-8"))
S = json.load(open(sys.argv[2], encoding="utf-8"))


def km(a, b, c, d):
    k = math.cos(math.radians((a + c) / 2))
    return math.hypot((b - d) * k, a - c) * 111.2


byname = {}
for s in S:
    byname.setdefault(s["name"], []).append(s)
out = []
for x in items:
    if x["lat"] is None:
        continue
    lat, lng = float(x["lat"]), float(x["lng"])
    near = sorted(S, key=lambda s: km(lat, lng, s["lat"], s["lon"]))[:3]
    text = (x["description"] or "") + (x.get("article_lead") or "") + str(x.get("representativeStation") or "") + str(x.get("accessStation") or "")
    named = []
    for m in sorted(set(re.findall(r"([一-龥ぁ-んァ-ヶー]{1,8}?)駅", text))):
        for s in byname.get(m, [])[:1]:
            named.append(f"{m}駅 {km(lat, lng, s['lat'], s['lon']):.1f}km")
    out.append({"id": x["id"], "name": x["name"], "kind": x["kind"],
                "near3": [f"{s['name']}（{s['prefecture']}）{km(lat, lng, s['lat'], s['lon']):.1f}km" for s in near],
                "named_stations": named})
json.dump(out, open(sys.argv[3], "w"), ensure_ascii=False, indent=1)
for o in out:
    print(o["id"], o["name"], "|", "・".join(o["near3"]), "|", "・".join(o["named_stations"]))
