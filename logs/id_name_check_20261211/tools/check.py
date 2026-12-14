#!/usr/bin/env python3
"""id と名前の食い違い（27＋判断できない20）の調べ・読むだけ（2026-12-11）。
1) 全旅先の座標（lat/lng）が、どの県の形の中にあるか（手元の japan_prefectures.geojson・国土数値情報 N03 由来・LifeTrace の同梱データ）。prefecture 欄と比べる
2) 47件について、名前・説明文・記事・宿の語・代表駅・座標の県・所要時間（ガチャの結果カードに出る値）を並べる
使い方: python3 check.py <作業コピー> <県の形.geojson> <出力フォルダ>
"""
import json
import math
import sys
from pathlib import Path

W, GEO, OUT = map(Path, sys.argv[1:4])
OUT.mkdir(parents=True, exist_ok=True)
D = json.load(open(W / "src/data/destinations.json", encoding="utf-8"))
G = json.load(open(GEO, encoding="utf-8"))

prefs = []
for f in G["features"]:
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    rings = []
    for p in polys:
        for k, r in enumerate(p):
            xs = [c[0] for c in r]; ys = [c[1] for c in r]
            rings.append((k == 0, (min(xs), min(ys), max(xs), max(ys)), r))
    prefs.append((f["properties"]["nam_ja"], rings))


def inside(r, x, y):
    c = False
    n = len(r)
    for i in range(n):
        x1, y1 = r[i][0], r[i][1]; x2, y2 = r[i - 1][0], r[i - 1][1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def pref_of(lat, lng):
    hits = []
    for name, rings in prefs:
        cnt = 0
        for outer, bb, r in rings:
            if bb[0] <= lng <= bb[2] and bb[1] <= lat <= bb[3] and inside(r, lng, lat):
                cnt += 1 if outer else -1
        if cnt > 0:
            hits.append(name)
    return hits


def nearest(lat, lng):
    best = (1e9, None)
    k = math.cos(math.radians(lat))
    for name, rings in prefs:
        for outer, bb, r in rings:
            if not (bb[0] - 0.3 <= lng <= bb[2] + 0.3 and bb[1] - 0.3 <= lat <= bb[3] + 0.3):
                continue
            for c in r[::2]:
                d = math.hypot((c[0] - lng) * k, c[1] - lat) * 111
                if d < best[0]:
                    best = (d, name)
    return best


rows = []
for d in D:
    lat, lng = d.get("lat"), d.get("lng")
    if lat is None or lng is None:
        rows.append({"id": d["id"], "name": d["name"], "pref": d.get("prefecture"), "geo": None, "why": "座標なし"}); continue
    h = pref_of(lat, lng)
    if h:
        geo, dist = h[0], 0.0
    else:
        dist, geo = nearest(lat, lng)
    rows.append({"id": d["id"], "name": d["name"], "pref": d.get("prefecture"), "lat": lat, "lng": lng, "geo": geo,
                 "outside_km": round(dist, 1), "on_land": bool(h)})
mismatch = [r for r in rows if r.get("geo") and r["geo"] != r["pref"]]
json.dump({"all": rows, "mismatch": mismatch}, open(OUT / "coord_pref.json", "w"), ensure_ascii=False, indent=1)
print(f"旅先 {len(rows)}・陸の上 {sum(1 for r in rows if r.get('on_land'))}・海の上（最寄りの県で見た） {sum(1 for r in rows if r.get('geo') and not r.get('on_land'))}・座標の県と prefecture 欄が違う {len(mismatch)}")
for r in mismatch:
    print("  ", r["id"], r["name"], "欄:", r["pref"], "座標:", r["geo"], f"（海の上・最寄りまで {r['outside_km']}km）" if not r["on_land"] else "")

# 47件の並べ
J = json.load(open(W / "logs/id_name_check_20261211/担当の判定.json", encoding="utf-8"))
byid = {d["id"]: d for d in D}
rb = {r["id"]: r for r in rows}
REF = ["tokyo", "osaka", "nagoya", "fukuoka", "sapporo", "sendai", "hiroshima"]
items = []
for kind in ("食い違い", "判断できない"):
    for x in J[kind]:
        d = byid.get(x["id"])
        if not d:
            continue
        art = W / "src/data/articles" / f"{d['id']}.json"
        a = json.load(open(art, encoding="utf-8")) if art.exists() else {}
        tt = d.get("travelTime") or {}
        items.append({
            "kind": kind, "id": d["id"], "name": d["name"], "pref": d.get("prefecture"), "city": d.get("city"),
            "id_reads_as": x.get("id_reads_as"), "agent_why": x.get("why"),
            "lat": d.get("lat"), "lng": d.get("lng"), "coord_pref": rb[d["id"]].get("geo"), "coord_on_land": rb[d["id"]].get("on_land"),
            "mapPoint": d.get("mapPoint"), "hubCity": d.get("hubCity"), "representativeStation": d.get("representativeStation"),
            "accessStation": d.get("accessStation"), "hotelKeyword": d.get("hotelKeyword"), "hotelArea": d.get("hotelArea"),
            "stayArea": d.get("stayArea"), "mainSpot": d.get("mainSpot"), "spots": d.get("spots"),
            "description": d.get("description"), "article_title": a.get("title"), "article_lead": a.get("lead"),
            "article_heads": [s.get("heading") or s.get("title") for s in (a.get("sections") or []) if isinstance(s, dict)][:8],
            "travelTime": {k: tt.get(k) for k in REF if k in tt}, "travelTimeEstimated": d.get("travelTimeEstimated"),
            "images_src": [(i.get("credit") or i.get("source") or i.get("title") or "") if isinstance(i, dict) else str(i) for i in (d.get("images") or [])][:3],
        })
json.dump(items, open(OUT / "items47.json", "w"), ensure_ascii=False, indent=1)
print("47件の並べ:", len(items))
