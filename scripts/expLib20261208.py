#!/usr/bin/env python3
"""expLib20261208.py — 体験風の語りの検出・事実トークンの比較（2026-12-08・案2）。読み取りのみの部品。
 体験風の語り = 実際に行っていないのに体験したように書いた文（一人称・感想・五感・「訪れると〜」「〜に違いない」「忘れられない」など）。
 記事（src/data/articles/<id>.json）の lead / sections[].body / modelCourse.* / tips / bestSeason を、1 文（改行または 。 で区切った 1 つ）ずつ見る。
 直さないもの: sections[].title・info・imageAlt（見出し・事実の枠・画像）、destinations.json の seo・description・spots（今回は記事だけ）。"""
import json, re, os

ARTICLE_FIELDS = ["lead", "tips", "bestSeason"]

# ---- 体験風の語りのパターン（種類: [(名前, 正規表現, 例)]） ----
PATTERNS = {
    "一人称・体験の報告": [
        ("一人称", r"(?:私|僕|ぼく|わたし|筆者|我が家|自分(?:で|の|が|は)|個人的に)", "個人的には、ベストだ／自分の足で"),
        ("行った・訪れた報告", r"(?:着いた(?:のは|とき|ころ|瞬間)|着いたら|降りた瞬間|降りたら|訪れた|行ってきた|来てみた|歩いてみた|入ってみた|食べてみた|飲んでみた|泊まってみた|見てきた|登ってきた|乗ってみた|行った(?:とき|時|日|のは)|来た(?:とき|時|のは))", "訪れたのは10月の平日／歩いてみた"),
        ("買った・撮った・頼んだ", r"(?:買った|撮った|頼んだ|注文した|もらった|食べた|飲んだ|泊まった|歩いた|登った|見た|見ていた|座った|過ごした|眺めた|立ち止まる|立ち寄った)(?:。|$|\s)", "家族への土産に、4袋買った"),
        ("聞いた・教わった", r"(?:と聞いた|という話も聞いた|教えてくれた|言われた|話していた|聞かされた|という話を聞)", "断られたという話も聞いた／教えてくれた"),
        ("実感・気づき", r"(?:と実感|実感した|気づいた|気付いた|知った|わかった|分かった|思い知)", "島に来たと実感した"),
    ],
    "感想・感情": [
        ("評価の形容", r"(?:すごい|凄い|すばらしい|素晴らしい|きれいだ|きれいで|きれいな|美しい|最高|感動|圧巻|絶景だ|見事|贅沢|極上|格別|別世界|別格|本物だ|特別だ|それだけのこと)", "眺めは、正直すごい／最高"),
        ("驚き・心の動き", r"(?:驚く|驚いた|驚き|圧倒|癒され|癒し|心地よ|たまらない|やられる|ほっと|しみじみ|ため息|息(?:が|を)止|言葉を失|思わず|うっとり|ワクワク|わくわく|ドキドキ|ぞくぞく|胸が|心が)", "息が止まった／やられる"),
        ("感じた・思った", r"(?:気がした|気がする|感じがする|感じた|感じる|思った|と思う|思わせ|感じられ|覚える|覚えた|思ったより|想像より|予想より|意外と|予想外|実物は|写真で見て)", "足が沈む感じがする／怖さを感じた"),
        ("口語の言い淀み", r"(?:なんというか|正直|ちゃんと「|ぼーっと|ぼーっ|なんだか|なんか|どこか|まるで|おもちゃみたい|いつの間にか|妙に|やたら|べたっと|でかい|じっくり見|身構え)", "なんというか、ちゃんと「海」だ"),
    ],
    "五感": [
        ("音・声", r"(?:聞こえ|耳に|音だけ|音が響|響いて|静けさ|静寂)", "波の音だけが聞こえる"),
        ("におい・味", r"(?:香り|匂い|においが|味わ|舌|口に入れ|甘さ|酸っぱ|甘い|旨み|うまみ|まろやか|とろける|ほくほく|ふわふわ|もちもち|サクサク|ぷりぷり)", "甘さと酸っぱさが、ちゃんとバランスしている"),
        ("肌・足・手の感触", r"(?:肌(?:で|に)|足(?:が|裏|元)|手触り|感触|ひんやり|ぽかぽか|ほかほか|ざわざわ|風が(?:心地|気持ち)|冷たさ|温もり|ぬくもり)", "裸足で歩くと、足が沈む"),
        ("見え方", r"(?:目の前に(?:広が|迫)|視界(?:いっぱい|が開)|目に飛び込|目を奪|染めて|染まる|輝いて|きらめ|キラキラ|光が散)", "夕日が海面をオレンジに染める"),
    ],
    "推量・断定の語り": [
        ("違いない・きっと", r"(?:に違いない|間違いない|きっと|間違いなく|絶対に(?:見え|出会|感じ|忘れ)|必ず(?:出会|見つ|感じ|心に))", "忘れられない旅になるに違いない"),
    ],
    "体験の予告・誘い": [
        ("訪れると〜", r"(?:訪れると|訪れれば|行くと|着くと|立つと|歩くと|入ると|見上げると|登ると|渡ると|足を踏み入れ|踏み入れると|目を向けると|顔を上げると|歩を進め|身を置く|浸れる|浸ること|味わえる|体感でき|体験でき)", "訪れると、時間が止まったように感じる"),
        ("忘れられない・思い出", r"(?:忘れられない|忘れがたい|思い出|心に残|心に刻|記憶に|何度でも|また来たい|また訪れ|引き戻|引き寄せ|虜|魅了|魅力に|魅せられ)", "何度でも引き戻される"),
    ],
}
COMPILED = [(cat, name, re.compile(rx), ex) for cat, lst in PATTERNS.items() for name, rx, ex in lst]

# ---- 事実トークン（数字・時刻・金額・固有名詞）----
NUM = re.compile(r"[0-9０-９][0-9０-９,，.．]*(?:\s?(?:km|㎞|m|㍍|メートル|キロ|分|時間|時|円|月|日|年|%|％|台|人|軒|本|便|歳|度|号|番|階|泊|室|席|品|個|枚|倍|割|種|名|か所|カ所|ヶ所|㌔|ha|cm|mm))?")
KATA = re.compile(r"[ァ-ヴー]{3,}")
PLACE = re.compile(r"[一-龥々ヶ]{1,6}(?:山|川|島|湯|温泉|港|駅|橋|寺|神社|岬|湾|浜|町|市|村|県|峠|湖|沼|滝|城|公園|館|岳|谷|渓谷|海岸|半島|高原|湿原|神宮|大社|ダム|空港|海水浴場|牧場|農園|博物館|美術館|ロープウェイ|展望台|灯台|砂丘|洞|池|原|野|浦|崎|瀬|礁|畑|通り|街|横丁|商店街|キャンプ場|道の駅|旅館|ホテル|食堂|茶屋|神|院|堂|宮|塔|門|石|窟|洞窟)")
FACTUAL = re.compile(r"[0-9０-９]|(?:km|㎞|メートル|キロ|円|分|時間|休館|定休|営業|開館|閉館|無料|有料|予約|駐車場|バス|電車|フェリー|船|徒歩|車で|出発|到着)")

def page_vocab(art, dest=None):
    """そのページの固有名詞（見出し・info・画像の説明・旅先名・見どころ名にあるカタカナ語と地名語）。本文の文が「固有名詞を含む」かの判定に使う。"""
    texts = [art.get("lead", "")[:0]]
    for sec in art.get("sections") or []:
        texts += [sec.get("title", ""), sec.get("info", ""), sec.get("imageAlt", "")]
    if dest:
        texts += [dest.get("name", ""), dest.get("displayName", "") or ""]
        for sp in dest.get("spots") or []:
            texts.append(sp.get("name", "") if isinstance(sp, dict) else str(sp))
    v = set()
    for t in texts:
        for rx in (KATA, PLACE):
            for m in rx.finditer(t or ""):
                v.add(re.sub(r"\s+", "", m.group()))
    return v

def tokens(text, vocab=None):
    """事実トークン = 数字（単位つき）・地名語・そのページの固有名詞（vocab）にあるカタカナ語。一般のカタカナ語（バランス・シーズン等）は数えない。"""
    out = set()
    for m in NUM.finditer(text):
        t = re.sub(r"\s+", "", m.group())
        if t:
            out.add(t)
    for m in PLACE.finditer(text):
        t = re.sub(r"\s+", "", m.group())
        if len(t) <= 2 and not (vocab and t in vocab):
            continue                                       # 「砂浜」「高原」のような 2 字までの一般の語は、そのページの固有名詞（見出し・info にある）のときだけ数える
        out.add(t)
    if vocab:
        for m in KATA.finditer(text):
            t = re.sub(r"\s+", "", m.group())
            if t in vocab:
                out.add(t)
    return out

def split_sentences(text):
    """(行番号, 文) の列。改行で区切り、1 行の中に 。 が複数あれば文ごとに分ける。空行は (行番号, '') で残す。"""
    res = []
    for li, line in enumerate(str(text).split("\n")):
        if not line.strip():
            res.append((li, ""))
            continue
        parts = re.findall(r"[^。！？!?]+[。！？!?]?|[。！？!?]+", line)
        for p in parts:
            if p.strip():
                res.append((li, p))
    return res

def classify(sentence):
    hit = []
    for cat, name, rx, ex in COMPILED:
        m = rx.search(sentence)
        if m:
            hit.append({"種類": cat, "型": name, "一致": m.group()})
    return hit

def article_units(art):
    """記事の本文の単位 [(場所, テキスト)]。title・info・imageAlt は含めない。"""
    u = []
    if art.get("lead"):
        u.append(("lead", art["lead"]))
    for i, s in enumerate(art.get("sections") or []):
        if s.get("body"):
            u.append((f"sections[{i}].body", s["body"]))
    mc = art.get("modelCourse") or {}
    for k in ("daytrip", "onenight"):
        if mc.get(k):
            u.append((f"modelCourse.{k}", mc[k]))
    for k in ARTICLE_FIELDS[1:]:
        if art.get(k):
            u.append((k, art[k]))
    return u

def get_field(art, loc):
    if loc == "lead": return art.get("lead", "")
    if loc.startswith("sections["):
        i = int(loc[9:loc.index("]")]); return art["sections"][i]["body"]
    if loc.startswith("modelCourse."): return art["modelCourse"][loc.split(".")[1]]
    return art.get(loc, "")

def set_field(art, loc, val):
    if loc == "lead": art["lead"] = val
    elif loc.startswith("sections["):
        i = int(loc[9:loc.index("]")]); art["sections"][i]["body"] = val
    elif loc.startswith("modelCourse."): art["modelCourse"][loc.split(".")[1]] = val
    else: art[loc] = val

def all_text(art):
    return "\n".join(t for _, t in article_units(art))

# 対象外にしたもの（体験の語りではなく、助言・勧めなので外さない）: おすすめ・オススメ・べきだ・すべき・正解だ・ベスト・損はない・外せない・必見・絶対に必要だ（持ち物・装備の助言）
GENERIC_TOKENS = {"都市", "都市部", "市", "町", "村", "県", "道", "神", "院", "堂", "宮", "塔", "門", "石", "原", "野", "池", "街", "通り", "ホテル", "旅館", "食堂", "茶屋"}
