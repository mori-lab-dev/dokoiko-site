#!/usr/bin/env python3
"""旅先の単位（地域／スポット）と「近くの見どころ」の表を作る（2026-12-12・本人の決定）。データ（destinations.json）は変えない。
作るもの（手で直さない。直すときはこの規則を直して作り直す）:
  src/lib/destUnit.mjs   … SPOT_IDS（スポットの旅先の id）。ガチャ（ブラウザ）が読む。泊まり（1泊・2泊）では出さない
  src/lib/destNearby.mjs … NEARBY（地域 → 15km 以内のスポット・近い順に最大5）・AREA_OF（スポット → いちばん近い地域）。旅先ページ（ビルド時）が読む
  logs/unit_20261212/分け方_決定.tsv … 全旅先の分け方と理由
分け方（上から順に、最初に当てはまったもの）:
  1 離島／温泉地（destType onsen か名前が温泉）／destType city → 地域
  2 名前が市町村名（その旅先の city 欄と同じ名前なら必ず。データの city・hubCity・hubName・出発地の名前に入っていれば、寺・城など1か所の語尾でないとき）→ 地域
    説明文の1文目が「〜の町だ」「〜のエリアだ」「〜一帯だ」で終わる → 地域
  3 名前の語尾が 銀山・山地・山系・連峰・連山・三山・高原 → 地域
  4 説明文の1文目に 町・山里・集落・都市・エリア・地区・地帯・一帯・漁村・県庁所在地・聖地・霊場群 など → 地域
    （名前が寺・神社・宮・城・滝・館・公園・岬・灯台・橋・洞・庭園・園・遺跡・御嶽 などで終わる1か所のものは除く）
  5 名前の語尾が 山・滝・寺・神社・城・公園・館・岬・海岸 など → スポット（destType が city・town・onsen・island・remote・peninsula のときは地域）
  6 それ以外（12/12 の調べで「迷う」だったもの）→ 地域（本人の決定）
近くの見どころ（つなぐ条件）: 座標で 15km 以内・prefecture 欄が1県でも重なる・同じ陸（県の形の同じ多角形＝本土どうしか同じ島。海の上の座標は最も近い多角形）。
  同じ場所の重複（50m 未満か、1km 未満で名前がもう片方を含む）は近いほう1つ。1ページ最大5。
  座標が名前の場所と違う疑いの旅先（COORD_SUSPECT）は、出す側・出される側とも外す（座標を直すまで）
使い方: python3 scripts/buildDestUnit.py <県の形.geojson>（国土数値情報 N03 由来の 47 県・手元の LifeTrace 同梱データ）
"""
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEO = Path(sys.argv[1])
D = json.load(open(ROOT / "src/data/destinations.json", encoding="utf-8"))
DEPS = re.findall(r"'([^']+)'", (ROOT / "src/scripts/dokoikoConstants.js").read_text(encoding="utf-8").split("export const DEPARTURES = [", 1)[1].split("]", 1)[0])

STRONG_ONE = r"(寺|院|神社|大社|神宮|宮|城|城跡|城址|滝|館|公園|岬|灯台|橋|洞|鍾乳洞|庭園|園|苑|遺跡|古墳群|跡|御嶽|大師|美術館|博物館)$"
SPOT_NAME = re.compile(r"(山|岳|峰|ヶ岳|滝|寺|院|神社|大社|神宮|八幡宮|天満宮|宮|御嶽|城|城址|城跡|公園|庭園|美術館|博物館|資料館|記念館|会館|館|タワー|塔|大橋|橋|灯台|岬|鍾乳洞|洞窟|洞|ダム|展望台|遺跡|古墳|並木|大仏|朝市|祭|劇場|工場|製糸場|駅|ロード|横丁|五合目|湿原|池|沼|砂丘|岩|松原|ホルンフェルス|畑|牧場|浜|ビーチ|海岸|洞門|峠|稜線|カルスト|台地|ライン|スカイライン|沿線|舟下り|いかだ下り|の里|学校|中華街|みなとみらい|ハーバーランド|ベイエリア|門前|遊歩道|トンネル|大杉|桜|梅林|御苑|離宮|陵|跡|神殿|教会|天守|五重塔|動物園|水族館|園|苑|古墳群|運河|大師|渦潮|バレイ|の森|棚田|吊橋|御殿|陣屋|酒蔵|蔵元|ワイナリー|醸造所)$")
AREA_SUFFIX = re.compile(r"(銀山|山地|山系|連峰|連山|三山|高原)$")
AREA_FIRST = re.compile(r"(町|港町|山里|村|集落|都市|エリア|地区|地帯|一帯|地域|温泉地|街|城下町|宿場町|商家町|漁村|県庁所在地|聖地|霊場群)(だ|である|です|で|として|、|。)")
AREA_TYPES = {"city", "town", "onsen", "island", "remote", "peninsula"}

muni = set(DEPS)
for d in D:
    for k in ("hubCity", "hubName"):
        if d.get(k): muni.add(d[k])
    for c in re.split(r"[・、,／/（）()]", d.get("city") or ""):
        c = c.strip()
        if c: muni.add(re.sub(r"(市|町|村|区)$", "", c))


def classify(d):
    name = re.sub(r"[（(].*?[）)]", "", d.get("name") or "").strip()
    t = d.get("destType")
    first = (d.get("description") or "").split("。")[0] + "。"
    if d.get("isIsland") or t == "island": return "地域", "離島"
    if t == "onsen" or name.endswith(("温泉", "温泉郷", "温泉街")): return "地域", "温泉地"
    if t == "city": return "地域", "destType=city"
    city0 = re.sub(r"(市|町|村|区)$", "", (d.get("city") or "").strip())
    if name == city0 or (name in muni and not re.search(STRONG_ONE, name)): return "地域", "名前が市町村名"
    if re.search(r"(町|エリア|一帯|地区|集落)(だ|である)。$", first): return "地域", "説明文の1文目が「〜の町だ」「エリアだ」など"
    if AREA_SUFFIX.search(name): return "地域", "名前の語尾（銀山・山地・高原など）"
    if AREA_FIRST.search(first) and not re.search(STRONG_ONE, name): return "地域", "説明文の1文目が町・エリアなど"
    if SPOT_NAME.search(name):
        return ("地域", f"名前の語尾はスポットだが destType={t}") if t in AREA_TYPES else ("スポット", "名前の語尾がスポット")
    return "地域", "決まらない（迷う）→ 地域"


# ── 陸（県の形の多角形） ──
parts = []   # (県, 番号, 外周, 穴, bbox)
for f in json.load(open(GEO, encoding="utf-8"))["features"]:
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for i, p in enumerate(polys):
        xs = [c[0] for c in p[0]]; ys = [c[1] for c in p[0]]
        parts.append((f["properties"]["nam_ja"], i, p[0], p[1:], (min(xs), min(ys), max(xs), max(ys))))


def inside(r, x, y):
    c = False
    for i in range(len(r)):
        x1, y1 = r[i][0], r[i][1]; x2, y2 = r[i - 1][0], r[i - 1][1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def land(lat, lng):
    for pref, i, outer, holes, bb in parts:
        if bb[0] <= lng <= bb[2] and bb[1] <= lat <= bb[3] and inside(outer, lng, lat) and not any(inside(h, lng, lat) for h in holes):
            return f"{pref}#{i}", 0.0
    best = (1e9, None)
    k = math.cos(math.radians(lat))
    for pref, i, outer, holes, bb in parts:
        if not (bb[0] - 0.5 <= lng <= bb[2] + 0.5 and bb[1] - 0.5 <= lat <= bb[3] + 0.5): continue
        for c in outer:
            dd = math.hypot((c[0] - lng) * k, c[1] - lat) * 111
            if dd < best[0]: best = (dd, f"{pref}#{i}")
    return best[1], best[0]


def hav(a, b):
    r = math.pi / 180
    x = math.sin((b["lat"] - a["lat"]) * r / 2) ** 2 + math.cos(a["lat"] * r) * math.cos(b["lat"] * r) * math.sin((b["lng"] - a["lng"]) * r / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(x))


pp = lambda p: {x.strip() for x in re.split(r"[・、,/／]", p or "") if x.strip()}
rows, unit, L = [], {}, {}
for d in D:
    u, why = classify(d)
    unit[d["id"]] = u
    if isinstance(d.get("lat"), (int, float)) and isinstance(d.get("lng"), (int, float)):
        L[d["id"]] = land(d["lat"], d["lng"])
    rows.append((d["id"], d["name"], d.get("prefecture") or "", d.get("destType") or "", u, why, L.get(d["id"], (None, 0))[0] or "", round(L.get(d["id"], (None, 0))[1], 1)))
byId = {d["id"]: d for d in D}
# 座標が名前の場所と違う疑いの旅先（座標を直すまで、近くの見どころ・この辺りの旅先のどちらにも出さない。2026-12-12 本人の決定）
#   12/11 の調べ（logs/id_name_check_20261211/まとめ_座標と名前.md）の「名前と座標が別の場所を指している疑い」11 と、同じ調べで座標がずれている疑いとした雲仙温泉（unzen2）
#   ＋ 12/12 の見本で見つかった同じ型の1件（九頭竜湖・西野ダム展望台: 座標が越前大野の町の中にあり、越前大野と 0.4km）
COORD_SUSPECT = {
    "niche_島根_4", "niche_島根_1", "shimokitazawa-nyuto", "saga-arima", "echizen-cliff", "kasuga-gifu",
    "uryunuma", "mt-yatsugatake", "niche_宮崎_6", "sakunami-onsen", "okishima",
    "unzen2",
    "niche_福井_4",
}
regions = [d for d in D if unit[d["id"]] == "地域" and d["id"] in L and d["id"] not in COORD_SUSPECT]
spots = [d for d in D if unit[d["id"]] == "スポット" and d["id"] in L and d["id"] not in COORD_SUSPECT]
NEAR, AREA = {}, {}
for s in spots:
    for r in regions:
        if not (pp(s.get("prefecture")) & pp(r.get("prefecture"))): continue
        if L[s["id"]][0] != L[r["id"]][0]: continue
        km = hav(s, r)
        if km > 15: continue
        NEAR.setdefault(r["id"], []).append((km, s["id"]))
        if s["id"] not in AREA or km < AREA[s["id"]][0]: AREA[s["id"]] = (km, r["id"])
# 同じ場所の重複（座標がほぼ同じ 50m 未満、または 1km 未満で片方の名前がもう片方を含む。例: かずら橋／祖谷のかずら橋）は、近いほう1つだけ出す
_nm = lambda x: re.sub(r"[（(].*?[）)]", "", x)


def same_place(a, b):
    km = hav(byId[a], byId[b])
    na, nb = _nm(byId[a]["name"]), _nm(byId[b]["name"])
    return km < 0.05 or (km < 1 and (na in nb or nb in na))


NEARBY, DUP = {}, 0
for rid, v in sorted(NEAR.items()):
    picked = []
    for km, sid in sorted(v):
        if any(same_place(sid, p) for p, _ in picked):
            DUP += 1; continue
        picked.append((sid, round(km, 1)))
    NEARBY[rid] = [list(x) for x in picked[:5]]
AREA_OF = {sid: [rid, round(km, 1)] for sid, (km, rid) in sorted(AREA.items())}

head = "// 生成: python3 scripts/buildDestUnit.py（2026-12-12・本人の決定）。手で直さない。規則は scripts/buildDestUnit.py の冒頭\n"
spot_ids = sorted(i for i, u in unit.items() if u == "スポット")
(ROOT / "src/lib/destUnit.mjs").write_text(head + "// スポット（山・滝・寺社・城・公園・施設など1か所）の旅先。泊まり（1泊・2泊）のガチャでは出さない（selectionEngine.js）\n"
                                           + "export const SPOT_IDS = new Set(" + json.dumps(spot_ids, ensure_ascii=False) + ");\n", encoding="utf-8")
(ROOT / "src/lib/destNearby.mjs").write_text(head + "// NEARBY: 地域の旅先 → 15km 以内のスポット [id, km]（近い順・最大5）。AREA_OF: スポット → いちばん近い地域 [id, km]。\n"
                                             + "// つなぐ条件: prefecture 欄が重なる・同じ陸（本土どうしか同じ島）\n"
                                             + "export const NEARBY = " + json.dumps(NEARBY, ensure_ascii=False) + ";\n"
                                             + "export const AREA_OF = " + json.dumps(AREA_OF, ensure_ascii=False) + ";\n", encoding="utf-8")
out = ROOT / "logs/unit_20261212"
out.mkdir(parents=True, exist_ok=True)
with open(out / "分け方_決定.tsv", "w", encoding="utf-8") as w:
    w.write("id\t旅先\t県\tdestType\t分け方\t理由\t陸\t陸まで(km)\n")
    for r in rows: w.write("\t".join(map(str, r)) + "\n")
from collections import Counter
print("分け方", Counter(unit.values()), "・理由", Counter(r[5] for r in rows).most_common())
print("同じ場所の重複で出さなかった組", DUP)
print("スポット", len(spots), "・つないだ組", sum(len(v) for v in NEAR.values()), "（地域のページに出すのは最大5で", sum(len(v) for v in NEARBY.values()), "）・近くの見どころが出る地域", len(NEARBY), "・この辺りの旅先が出るスポット", len(AREA_OF))
