#!/usr/bin/env python3
"""expStage2Probe20261208.py — 第2段の案（適用しない）: 過去形の体験の報告を拾う追加パターンを、公開済みの20ページと全記事で数える。読み取りのみ。
 ヒットした文は事実を含むか（含めば触らない）・助言語を含むか（含めば残す）で分ける。20ページのヒットは人が TP（体験の報告）/ FP / 要判断 に分けて logs/exp_all_20261208/stage2_hits_20pages.json に残した。"""
import json, re, sys, os, collections
sys.path.insert(0, os.path.dirname(__file__))
import expLib20261208 as L
R = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
D = {d["id"]: d for d in json.load(open(os.path.join(R, "src/data/destinations.json"), encoding="utf-8"))}
P2 = {
 "受益・させられ(てくれた)": r"(?:てくれた|てもらった|てくださった|させられた|されてしまった)",
 "心の動きの過去(後悔した・びっくり)": r"(?:後悔した|感動した|驚いた|びっくり|ほっとした|ほっとする|笑った|疲れた|迷った|悩んだ|焦った|怖かった|嬉しかった|うれしかった|悔しかった|寂しかった|名残惜し|もっとゆっくりしたかった|したくなった|行きたくなった|見入った|見とれた|見惚れた|立ち尽くし|立ち止まった)",
 "口語の評価の過去(うまかった・よかった)": r"(?:うまかった|おいしかった|美味しかった|よかった|良かった|楽しかった|楽しい|やけに|びっくりするくらい|ずるい|ありえない|とんでもな|ぜんぜん|全然|なんてこと|めちゃ|すごかった|すごく|すごい|ひどかった|固かった|冷たかった|重かった|濃かった|甘かった|軽かった)",
 "知覚の過去(見えた・聞こえた・漂っていた)": r"(?:見えた|聞こえた|漂っていた|広がっていた|響いていた|立っていた|揺れていた|光っていた|輝いていた|浮かんでいた|染まっていた|包まれた|襲われた|迎えてくれた)",
 "一人称の動作(〜てみた・〜ていた。)": r"(?:てみた|ていた。$|ながら歩いた|ながら食べた|ながら飲んだ|ながら眺め|何も考えず|ただ立っている|ただ、見ている|考えていたわけじゃない)",
}
C = {k: re.compile(v) for k, v in P2.items()}
ADV = re.compile(r"(?:といい|ほうがいい|方がいい|がおすすめ|おすすめ|べき|ください|気をつけ|注意|避け|必要|持参|予約|事前|混む|混雑|混み|すること|ておく|控え|禁止)")
n = nf = adv = 0; pages = set(); bt = collections.Counter()
A = os.path.join(R, "src/data/articles")
for f in sorted(os.listdir(A)):
    pid = f[:-5]; a = json.load(open(os.path.join(A, f), encoding="utf-8")); v = L.page_vocab(a, D.get(pid))
    for loc, t in L.article_units(a):
        for li, s in L.split_sentences(t):
            if not s: continue
            for k, rx in C.items():
                if rx.search(s):
                    n += 1
                    if L.tokens(s, v) or L.FACTUAL.search(s): nf += 1
                    elif ADV.search(s): adv += 1
                    else: pages.add(pid); bt[k] += 1
                    break
print("候補", n, "事実を含む(触らない)", nf, "助言語(残す)", adv, "外す見込み", sum(bt.values()), "記事", len(pages), dict(bt))
