#!/usr/bin/env python3
"""ドット文字（DotGothic16）に字が無い旅先名・都道府県名を数え、表を作る（2026-12-14・本人の決定「B 駅の行先表示」）。
データは変えない。字が無い旅先は、名前だけ本文の書体で出す（src/lib/dotFallback.mjs の DOT_FALLBACK_IDS）。

  python3 -I scripts/buildDotFallback.py <DotGothic16.ttf>
出力: src/lib/dotFallback.mjs・logs/dot_board_20261215/字が無い.tsv
フォントの cmap（format 4 と 12）だけを読む。外部のライブラリは使わない。
"""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONT = Path(sys.argv[1])


def cmap_codepoints(path):
    b = path.read_bytes()
    num = struct.unpack(">H", b[4:6])[0]
    tables = {}
    for i in range(num):
        tag, _cs, off, ln = struct.unpack(">4sIII", b[12 + 16 * i: 28 + 16 * i])
        tables[tag.decode("latin-1")] = (off, ln)
    off = tables["cmap"][0]
    n = struct.unpack(">H", b[off + 2: off + 4])[0]
    cps = set()
    for i in range(n):
        pid, eid, sub = struct.unpack(">HHI", b[off + 4 + 8 * i: off + 12 + 8 * i])
        s = off + sub
        fmt = struct.unpack(">H", b[s: s + 2])[0]
        if fmt == 4:
            segx2 = struct.unpack(">H", b[s + 6: s + 8])[0]
            seg = segx2 // 2
            ends = struct.unpack(f">{seg}H", b[s + 14: s + 14 + segx2])
            starts = struct.unpack(f">{seg}H", b[s + 16 + segx2: s + 16 + 2 * segx2])
            deltas = struct.unpack(f">{seg}h", b[s + 16 + 2 * segx2: s + 16 + 3 * segx2])
            ro_pos = s + 16 + 3 * segx2
            ros = struct.unpack(f">{seg}H", b[ro_pos: ro_pos + segx2])
            for k in range(seg):
                for c in range(starts[k], ends[k] + 1):
                    if c == 0xFFFF:
                        continue
                    if ros[k] == 0:
                        g = (c + deltas[k]) & 0xFFFF
                    else:
                        p = ro_pos + 2 * k + ros[k] + 2 * (c - starts[k])
                        g = struct.unpack(">H", b[p: p + 2])[0]
                        if g:
                            g = (g + deltas[k]) & 0xFFFF
                    if g:
                        cps.add(c)
        elif fmt == 12:
            ng = struct.unpack(">I", b[s + 12: s + 16])[0]
            for k in range(ng):
                a, e, g = struct.unpack(">III", b[s + 16 + 12 * k: s + 28 + 12 * k])
                cps.update(range(a, e + 1))
    return cps


CPS = cmap_codepoints(FONT)
D = json.load(open(ROOT / "src/data/destinations.json", encoding="utf-8"))
miss_ids, rows = [], []
for d in D:
    for field in ("displayName", "name"):
        pass
    shown = d.get("displayName") or d["name"]   # トップとシェア画像が出す名前（gachaCore.pick と同じ）
    miss = sorted({ch for ch in shown if ord(ch) not in CPS and not ch.isspace()})
    if miss:
        miss_ids.append(d["id"])
        rows.append((d["id"], shown, d.get("prefecture", ""), "".join(miss)))
prefs = sorted({d.get("prefecture", "") for d in D})
pref_miss = {p: "".join(sorted({ch for ch in p if ord(ch) not in CPS})) for p in prefs}
pref_miss = {p: m for p, m in pref_miss.items() if m}

head = "// 自動生成: scripts/buildDotFallback.py（2026-12-15）。手で直さない。データは変えない。\n"
(ROOT / "src/lib/dotFallback.mjs").write_text(
    head + "// ドット文字（DotGothic16）に字が無い旅先。名前だけ本文の書体で出す（トップの結果の板・シェア画像）\n"
    + "export const DOT_FALLBACK_IDS = new Set(" + json.dumps(miss_ids, ensure_ascii=False) + ");\n"
    + "// 都道府県名で字が無いもの（都道府県名はもともと本文の書体。数えるだけ）\n"
    + "export const DOT_PREF_MISSING = " + json.dumps(pref_miss, ensure_ascii=False) + ";\n", encoding="utf-8")
out = ROOT / "logs/dot_board_20261215"
out.mkdir(parents=True, exist_ok=True)
with open(out / "字が無い.tsv", "w", encoding="utf-8") as w:
    w.write("id\t出す名前\t都道府県\t字が無い文字\n")
    for r in rows:
        w.write("\t".join(r) + "\n")
print(f"フォントの字 {len(CPS)}・旅先 {len(D)}・名前に字が無い旅先 {len(miss_ids)}・都道府県 {len(prefs)}（字が無い {len(pref_miss)}）")
allmiss = {}
for r in rows:
    for ch in r[3]:
        allmiss[ch] = allmiss.get(ch, 0) + 1
print("字が無い文字:", " ".join(f"{c}({n})" for c, n in sorted(allmiss.items(), key=lambda x: -x[1])))
for r in rows[:30]:
    print("  ", r[0], r[1], r[3])
