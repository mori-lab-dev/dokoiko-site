#!/usr/bin/env python3
"""旅先の単位（地域／スポット／迷う）を機械で分ける（読むだけ・2026-12-12）
手がかり: 名前の語尾・名前が市町村名と同じか・destType・subType・離島か・説明文の語。
使い方: python3 classify.py <作業コピー> <出力 json>"""
import json
import re
import sys
from pathlib import Path

W = Path(sys.argv[1])
D = json.load(open(W / "src/data/destinations.json", encoding="utf-8"))

SPOT_NAME = re.compile(r"(山|岳|峰|ヶ岳|滝|寺|院|神社|大社|神宮|八幡宮|天満宮|宮|御嶽|城|城址|城跡|公園|庭園|美術館|博物館|資料館|記念館|会館|館|タワー|塔|大橋|橋|灯台|岬|鍾乳洞|洞窟|洞|ダム|展望台|遺跡|古墳|並木|大仏|朝市|祭|劇場|工場|製糸場|駅|ロード|横丁|五合目|湿原|池|沼|砂丘|岩|松原|ホルンフェルス|畑|牧場|浜|ビーチ|海岸|洞門|峠|稜線|カルスト|台地|ライン|スカイライン|鉄道沿線|沿線|舟下り|いかだ下り|の里|学校|ガラス美術館|中華街|みなとみらい|ハーバーランド|ベイエリア|門前|遊歩道|トンネル|大杉|桜|梅林|御苑|離宮|陵|跡|神殿|教会|天守|五重塔|動物園|水族館|の滝|ヶ滝|園|苑|古墳群|運河|大師|渦潮|バレイ|の森|棚田|吊橋|大吊橋|五重塔|御殿|陣屋|酒蔵|蔵元|ワイナリー|醸造所)$")
AREA_NAME = re.compile(r"(温泉|温泉郷|温泉街|温泉村|島|諸島|列島|群島|高原|渓|渓谷|峡|峡谷|郷|町|村|宿|宿場町|町並み|古い町並み|街|街道|半島|湾|湖畔|盆地|平野|地区|地方|エリア|一帯|集落|市|港町|漁村)$")
AREA_TYPES = {"city", "town", "onsen", "island", "remote", "peninsula"}
SPOT_TYPES = {"sight", "historic", "nature", "mountain", "food"}


def muni(d):
    c = re.sub(r"(市|町|村|区)$", "", (d.get("city") or "").strip())
    return c


rows = []
for d in D:
    name = re.sub(r"[（(].*?[）)]", "", d.get("name") or "").strip()
    desc = d.get("description") or ""
    t = d.get("destType")
    island = bool(d.get("isIsland") or t == "island")
    sn = bool(SPOT_NAME.search(name))
    an = bool(AREA_NAME.search(name))
    is_muni = (bool(muni(d)) and (name == muni(d) or name == d.get("city"))) or any(name + x in desc for x in ("市", "町", "村")) or any(name + x in (d.get("city") or "") for x in ("市", "町", "村"))
    why = []
    if island:
        cls = "地域"; why.append("離島")
    elif t == "onsen" or name.endswith(("温泉", "温泉郷", "温泉街")):
        cls = "地域"; why.append("温泉地")
    elif t == "city":
        cls = "地域"; why.append("destType=city")
    elif re.search(r"(町|港町|村|エリア|一帯|地域|温泉地|街|城下町|宿場町|集落)(だ|である|です)?。", desc.split("。")[0] + "。") and not re.search(r"(寺|院|神社|大社|神宮|宮|城|滝|館|公園|岬|山|岳|峰)$", name):
        cls = "地域"; why.append("説明文の1文目が町・エリア")
    elif is_muni:
        cls = "地域"; why.append("名前が市町村名")
    elif an and not sn:
        cls = "地域" if t in AREA_TYPES or t in {"sight", "nature", "historic", "mountain"} else "迷う"; why.append("名前の語尾が地域")
        if name.endswith("島") and not island:
            cls = "迷う"; why.append("名前は島だが離島でない")
    elif sn and not an:
        cls = "スポット" if t in SPOT_TYPES else "迷う"; why.append("名前の語尾がスポット")
        if t in AREA_TYPES: why.append(f"destType={t}")
    elif t in AREA_TYPES:
        cls = "地域"; why.append(f"destType={t}")
    elif t in SPOT_TYPES:
        cls = "迷う"; why.append(f"destType={t}・名前で決まらない")
    else:
        cls = "迷う"; why.append("手がかりなし")
    rows.append({"id": d["id"], "name": name, "pref": d.get("prefecture"), "destType": t, "tier": d.get("tier"), "cls": cls, "why": why, "lat": d.get("lat"), "lng": d.get("lng")})
json.dump(rows, open(sys.argv[2], "w"), ensure_ascii=False, indent=1)
from collections import Counter
print(Counter(r["cls"] for r in rows))
print(Counter((r["cls"], r["why"][0]) for r in rows).most_common(20))
