#!/usr/bin/env python3
"""旅先の単位（地域／スポット）と「近くの見どころ」の表を作る（2026-12-12・本人の決定）。データ（destinations.json）は変えない。
作るもの（手で直さない。直すときはこの規則を直して作り直す）:
  src/lib/destUnit.mjs   … SPOT_IDS（スポットの旅先の id）。ガチャ（ブラウザ）が読む。泊まり（1泊・2泊）では出さない
  src/lib/destNearby.mjs … NEARBY（地域 → 15km 以内のスポット・近い順に最大5）・AREA_OF（スポット → いちばん近い地域）。旅先ページ（ビルド時）が読む
  logs/unit_20261215/分け方_決定.tsv … 全旅先の分け方と理由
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


# 旧規則（2026-12-12・「迷う」は地域扱い）で出したスポットの一覧（224）。例外の組（件数が足りなくて今のまま）の「今のまま」を再現するために、そのまま残す（selectionEngine.js の unitFilter が使う）
LEGACY_SPOT_IDS = ["adachi-museum", "aizu-bandaisan", "akame-falls", "akiyoshido", "amaharashi", "aomori-aomori-2", "aomori-hirosaki-2", "ashizuri", "atsuta", "bihoro-pass", "bise", "biwako-valley", "cape-zampa", "chiba-zoo", "chinen-misaki", "chokai-san", "daisetsuzan", "echizen-cape", "echizen-cliff", "echizen-kaigan", "echizen-pottery", "fukiware", "fukui-castle", "futtsu-misaki", "gassan", "gen_北海_チキウ岬", "gen_北海_トラピスト修道院", "gen_北海_フレペの滝", "gen_北海_丸瀬布森林公園いこいの森", "gen_北海_六花の森", "gen_北海_北海道神宮", "gen_北海_十勝千年の森", "gen_北海_大雪展望台", "gen_北海_太田山神社", "gen_北海_小樽運河", "gen_北海_山彦の滝", "gen_北海_戸切地陣屋", "gen_北海_札幌八幡宮", "gen_北海_松前城", "gen_北海_浦臼神社", "gen_北海_白ひげの滝", "gen_北海_真鍋庭園", "gen_北海_知床国立公園", "gen_北海_納沙布岬", "gen_北海_襟裳岬", "gen_北海_麓郷の森", "gen_栃木_唐沢山神社", "gen_栃木_太平山神社", "gen_栃木_宇都宮二荒山神社", "gen_栃木_宇都宮城", "gen_栃木_日光杉並木", "gen_栃木_日光東照宮", "gen_茨城_偕楽園", "gen_茨城_国営ひたち海浜公園", "gen_茨城_大杉神社", "gen_茨城_大洗磯前神社", "gen_茨城_常磐神社", "gen_茨城_水戸八幡宮", "gen_茨城_水戸東照宮", "gen_茨城_水郷筑波国定公園", "gen_茨城_笠間稲荷神社", "gen_茨城_袋田の滝", "gen_茨城_酒列磯前神社", "gen_茨城_鹿島神宮", "hakkoda", "hakuto", "hakuto-tottori", "hikone-2", "himeji-castle-2", "hiroshima-2", "hitachi-seaside", "hitsujiyama", "horyuji", "hyo-sho", "iseshima", "iso", "isumi", "itsukushima", "iwakuni-castle", "iwami-kagura", "iwate-chuson", "iya-vine-2", "iya-vine-bridge", "izu-jogasaki", "izumi", "izumo-taisha", "jigokudani", "jindaiji", "kamui-misaki", "kanazawa-21st", "kasuga-gifu", "katsuoji", "katsurahama", "kawasaki-daishi", "keta-taisha", "kirifuri", "kochi-castle", "koshien", "kumamoto-castle", "kumamoto-suizenji", "matsumoto-castle-2", "meoto-iwa", "metasequoia", "mifuneyama", "miharu-takizakura", "mihonomatsubara", "mino-washi", "mitsuminejinja", "mizuki-shigeru-road", "mogami-funakudari", "moroyama-saito", "motonosumi", "mt-bizan", "mt-fuji-fifth", "mt-yamato", "muroto-cape", "myogisan", "nachi-falls", "nagano-zenkoji", "nagoya-castle", "nara-park", "nara-park-2", "narita", "naruto-uzu", "niche_佐賀_5", "niche_千葉_1", "niche_千葉_2", "niche_千葉_4", "niche_和歌山_6", "niche_大分_4", "niche_大阪_1", "niche_奈良_1", "niche_宮崎_3", "niche_宮崎_6", "niche_山口_6", "niche_山梨_5", "niche_山梨_7", "niche_岐阜_5", "niche_岐阜_8", "niche_岡山_3", "niche_島根_6", "niche_広島_6", "niche_愛知_1", "niche_東京_2", "niche_東京_6", "niche_熊本_6", "niche_石川_4", "niche_神奈川_4", "niche_福井_4", "niche_福岡_3", "niche_福岡_6", "niche_福島_5", "niche_長崎_3", "niche_長崎_4", "niche_静岡_3", "niche_静岡_4", "niche_静岡_6", "niche_香川_1", "niche_香川_6", "niche_鹿児島_2", "niche_鹿児島_3", "nichinan-coast", "niigata-bandai", "niji-no-matsubara", "nokogiriyama", "nyukasa", "okinawa-cape-hedo", "okinawa-chinen", "omiya-bonsai", "ontake", "onuma", "osorezan", "oyama-afuri", "ryugado", "ryujin-suspension", "ryusendo", "saga-castle", "saga-yoshino", "saitobaru", "sankeien", "sannai-maruyama", "sanriku-miyako", "sefa-utaki", "sendai-2", "senjojiki-aomori", "senri", "senri-bamboo", "shichirigahama", "shiga-otsu", "shigaraki-2-pottery", "shikoku-karst", "shinshiro-nagasinotown", "shoji-ueshima", "shomyodaki", "shomyoji", "shuri-castle", "soka-matsubara", "sotomo", "soya-misaki", "sozogi", "suo-sanbe", "takada-jo", "takagoya", "takamatsu-ritsurin", "takao", "takeda-castle", "tanesashi", "tomioka-silk", "toriike", "tottori-castle", "tottori-sakyu", "tottori-sakyu-2", "toyama-glass", "tsurugi-san", "umi-jigoku", "uradome", "wajima-asaichi", "wakayama-castle", "yamadera", "yamadera-2", "yoro-falls", "yutoku-inari", "zentsuji", "zuiganji"]

# ── 2026-12-15 厳しくし直した分け方（本人の判断: ガチャの行き先は「地域」だけ。日帰りも）──
# スポット = 施設・1か所を指すもの。地域 = その場所に着いて歩き回れる一帯。決めきれないものは「迷う」のまま（ガチャには出さない。ただし件数が足りない組だけ入れる）
SPOT_STRICT = re.compile(r"(アウトレット|ミュージアム|MUSEUM|公園|園地|庭園|御苑|記念館|会館|美術館|博物館|資料館|館|駅|橋|ダム|ダム湖|漁港|市場|朝市|遺跡|遺産|炭鉱|城|城跡|城址|城郭|寺|院|神社|大社|神宮|宮|観音|弁天社|荘|滝|瀑|岬|展望台|展望地|の里|蒸溜所|醸造所|シャトー|牧場|農場|ヒルズ|古墳|古墳群|番所跡|鉄道遺産|銀山跡|跡)$")
REGION_STRICT = re.compile(r"(温泉郷|温泉街|温泉地|渓谷|峡谷|峡|渓|半島|高原|諸島|列島|群島|宿場町|門前町|城下町|港町|漁師町|漁村|町並み|町|村|市|郷|エリア|地区|湖畔|島|盆地|平野|リゾート|山里|集落)$")
REGION_ANY = re.compile(r"(町並み|温泉郷|渓谷|峡谷|宿場町|門前町|城下町|港町|漁師町|山里|集落|エリア)")
# 説明文の1文目の述語（「〜は…の寺だ」「〜の施設だ」）が施設・1か所を指すもの
SPOT_FIRST = re.compile(r"(美術館|博物館|施設|醸造場|蒸溜所|牧場|岬|滝|瀑|橋|駅|寺|神社|城郭跡|城跡|史跡|祭礼|祭典|行事|氷柱|樹氷|造形|海食洞群|岩の塊|断崖|直瀑|ダム湖|展望地|展望台|隠居所)(だ|である|です|で|、|。)")
REGION_FIRST = re.compile(r"(町|村|市|集落|エリア|地区|一帯|産地|拠点|漁村|港町|宿場町|山里|里|リゾート|地域|盆地|平野|峡谷|渓谷|高原|半島|温泉街|温泉郷|町並み)(だ|である|です)。$")


# 2026-12-15（本人の判断・2回目）: 登ってその山で1日を過ごせる山（名前が 山・岳・峰 で終わり、名前か説明文に 登山・ハイキング・山頂 などの語がある）は地域。寺社1か所はスポットのまま
MOUNTAIN_WORDS = re.compile(r"(登山|ハイキング|山頂|縦走|登頂|トレッキング)")
MOUNTAIN_REGION_IDS = {"oyama-afuri"}   # 本人の例「大山阿夫利神社の大山」（説明文に登山の語は無いが、下山・ケーブルカーで山を上る場所。名前は神社だが、山で1日を過ごす）
# 迷うだった旅先を地域に戻すとき、スポットにするもの（商店街・通り1本・屋台・街道）
STREET_SPOT = re.compile(r"(商店街|通り|屋台|街道)$")


def side_unit(t):
    t = t.strip()
    if REGION_STRICT.search(t) or REGION_ANY.search(t): return "r"
    if SPOT_STRICT.search(t) or SPOT_NAME.search(t) or re.search(r"(食堂街|商店街|横丁|屋台|番所|通り)$", t): return "s"
    return None


def classify(d):
    name = re.sub(r"[（(].*?[）)]", "", d.get("name") or "").strip()
    t = d.get("destType")
    first = (d.get("description") or "").split("。")[0] + "。"
    if d.get("id") in MOUNTAIN_REGION_IDS: return "地域", "登って1日を過ごせる山（本人の例）"
    if d.get("isIsland") or t == "island": return "地域", "離島"
    if t == "onsen" or name.endswith(("温泉", "温泉郷", "温泉街")):
        if t == "onsen" and name.endswith("漁港"): return "スポット", "名前の語尾が施設（漁港）"
        return "地域", "温泉地"
    if t == "city": return "地域", "destType=city"
    city0 = re.sub(r"(市|町|村|区)$", "", (d.get("city") or "").strip())
    if name == city0 or (name in muni and not re.search(STRONG_ONE, name)): return "地域", "名前が市町村名"
    # 2つ以上を「と」で並べた名前: 町並みや一帯の語が入れば地域。ほかは、片方でも施設で、もう片方が地域でなければスポット
    if "と" in name and not name.endswith("と"):
        parts_ = [x for x in name.split("と") if x]
        us = [side_unit(x) for x in parts_]
        if "r" in us: return "地域", "「○○と○○」に町並み・一帯の語がある"
        if "s" in us: return "スポット", "「○○と○○」の形で施設を並べた名前"
    if re.search(r"(朝市|市場)$", name): return "スポット", "名前の語尾が施設（市場）"
    if REGION_STRICT.search(name) and not re.search(r"(ダム湖)$", name):
        if re.search(r"(島|村)$", name) and SPOT_FIRST.search(first) and re.search(r"(施設|美術館|博物館|牧場)(だ|である|です|で|、|。)", first):
            return "スポット", "名前の語尾は島・村だが、説明文の1文目が施設"
        return "地域", "名前の語尾が地域（町・村・渓谷・半島・島など）"
    if SPOT_STRICT.search(name): return "スポット", "名前の語尾が施設・1か所（公園・館・駅・橋・ダム・城・寺社・滝・岬・展望台・の里など）"
    if re.search(r"(町|エリア|一帯|地区|集落)(だ|である)。$", first): return "地域", "説明文の1文目が「〜の町だ」「エリアだ」など"
    if AREA_SUFFIX.search(name): return "地域", "名前の語尾（銀山・山地・高原など）"
    if AREA_FIRST.search(first) and not re.search(STRONG_ONE, name): return "地域", "説明文の1文目が町・エリアなど"
    if re.search(r"(山|岳|峰|嶽)$", name) and MOUNTAIN_WORDS.search(name + (d.get("description") or "")):
        return "地域", "登って1日を過ごせる山（名前か説明文に登山・ハイキング・山頂などの語がある）"
    if SPOT_NAME.search(name):
        return ("地域", f"名前の語尾はスポットだが destType={t}") if t in AREA_TYPES else ("スポット", "名前の語尾がスポット")
    # 12/12 の調べで「迷う」だったもの（前は地域扱い）。もう一度、説明文の1文目で分ける
    if REGION_FIRST.search(first): return "地域", "（迷う→）説明文の1文目の述語が地域（町・村・集落・産地・拠点など）"
    if SPOT_FIRST.search(first): return "スポット", "（迷う→）説明文の1文目の述語が施設・1か所（寺・施設・断崖・祭礼など）"
    # 迷うの残りのうち、説明文の1文目に、その場所が町・村・高原・渓谷・半島・盆地・地帯だと書いてあるもの（名前の町・村・市も含む）
    nm0 = re.sub(r"[（(].*?[）)]", "", name)
    if re.search(re.escape(nm0) + r"(市|町|村|区)", first) or re.search(r"(高原|渓谷|峡谷|半島|盆地|地帯|宿場町|町並み|集落)", first):
        return "地域", "（迷う→）説明文の1文目に町・村・高原・渓谷・半島・盆地などと書いてある"
    # 迷うだったものは、地域に戻す（湖・景勝地・街区はガチャに出す）。ただし商店街・通り1本・屋台・街道はスポット
    if STREET_SPOT.search(name): return "スポット", "（迷う→）商店街・通り1本・屋台・街道"
    return "地域", "（迷う→）湖・景勝地・街区などは地域に戻した（本人の判断 12/15）"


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
regions = [d for d in D if unit[d["id"]] in ("地域", "迷う") and d["id"] in L and d["id"] not in COORD_SUSPECT]   # 迷う は、近くの見どころでは今までどおり地域の側（ページは変えない）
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
unsure_ids = sorted(i for i, u in unit.items() if u == "迷う")
(ROOT / "src/lib/destUnit.mjs").write_text(head + "// スポット（山・滝・寺社・城・公園・施設など1か所）の旅先。泊まり（1泊・2泊）のガチャでは出さない（selectionEngine.js）\n"
                                           + "export const SPOT_IDS = new Set(" + json.dumps(spot_ids, ensure_ascii=False) + ");\n"
                                           + "// 迷う（地域かスポットか決めきれないもの）。ガチャには出さない（件数が足りない組だけ入れる・selectionEngine.js）\n"
                                           + "export const UNSURE_IDS = new Set(" + json.dumps(unsure_ids, ensure_ascii=False) + ");\n"
                                           + "// 旧規則（12/12）のスポット。件数が足りない組が「今のまま」になるときだけ使う（泊まりはこれを外す）\n"
                                           + "export const LEGACY_SPOT_IDS = new Set(" + json.dumps(LEGACY_SPOT_IDS, ensure_ascii=False) + ");\n", encoding="utf-8")
(ROOT / "src/lib/destNearby.mjs").write_text(head + "// NEARBY: 地域の旅先 → 15km 以内のスポット [id, km]（近い順・最大5）。AREA_OF: スポット → いちばん近い地域 [id, km]。\n"
                                             + "// つなぐ条件: prefecture 欄が重なる・同じ陸（本土どうしか同じ島）\n"
                                             + "export const NEARBY = " + json.dumps(NEARBY, ensure_ascii=False) + ";\n"
                                             + "export const AREA_OF = " + json.dumps(AREA_OF, ensure_ascii=False) + ";\n", encoding="utf-8")
out = ROOT / "logs/unit_20261215"
out.mkdir(parents=True, exist_ok=True)
with open(out / "分け方_決定.tsv", "w", encoding="utf-8") as w:
    w.write("id\t旅先\t県\tdestType\t分け方\t理由\t陸\t陸まで(km)\n")
    for r in rows: w.write("\t".join(map(str, r)) + "\n")
from collections import Counter
print("分け方", Counter(unit.values()), "・理由", Counter(r[5] for r in rows).most_common())
print("同じ場所の重複で出さなかった組", DUP)
print("スポット", len(spots), "・つないだ組", sum(len(v) for v in NEAR.values()), "（地域のページに出すのは最大5で", sum(len(v) for v in NEARBY.values()), "）・近くの見どころが出る地域", len(NEARBY), "・この辺りの旅先が出るスポット", len(AREA_OF))
