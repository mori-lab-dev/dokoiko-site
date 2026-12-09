#!/usr/bin/env python3
"""C① リード外しの効果を、Search Console のエクスポート（ページ・クエリの CSV）で比べる（2026-12-09・読むだけ）。

グループ（logs/lead_c1_20261209/groups.json）
  A 外す31ページ（公開対象） / B 外さなかった8ページ / C リードを残す残り11ページ（12/1 の URL 検査で登録済みの50のうち A・B 以外）

使い方
  「前」の表だけ:
    python3 scripts/compareLeadC1_20261209.py before
  前と後を比べる（後の CSV は本人が Muse に取らせる。前と同じ形式＝列「ページ,クリック数,表示回数,CTR,掲載順位」）:
    python3 scripts/compareLeadC1_20261209.py compare \
        --after-pages <後の pages CSV> --after-start 2026-12-11 --after-end 2026-12-22 \
        [--before 28d|3mo] [--move 0.30] [--min-imp 10] [--after-queries <後の queries CSV>]

決まり
  ・期間の日数が違うので、すべて「1日あたり」に直して比べる（前 28日=28日・3か月=91日。後は --after-start〜--after-end の日数）
  ・平均掲載順位は、表示回数で重みを付けて集計する（CSV に無いページ＝表示0 は順位の計算に入れない）
  ・CSV に行が無いページは、クリック0・表示0 とみなす（Search Console は表示0のページを出さない）
  ・数が小さいページ: 前の期間の表示回数が「28日あたり --min-imp 回」未満なら「判断に使わない」（後も同じ基準を日数で換算）
  ・大きく動いた: グループ合計の 表示回数・クリック の1日あたりが、前比で ±--move（既定 30%）を超えたとき
  ・季節の注記: A が大きく動き、B と C の合計も同じ向きに動いている（前比の符号が同じ）なら「季節などの影響の可能性」と書く
出力: logs/lead_c1_20261209/before_<期間>.tsv・before_summary.json（before）／compare_<日付>.tsv・compare_<日付>.md（compare）
"""
import argparse
import csv
import json
import re
import sys
import urllib.parse
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "logs" / "lead_c1_20261209"
BEFORE_DIR = OUT / "before"            # 元の CSV の写し（元: ~/dokoiko-gsc-exports/・元は触らない）
BEFORE = {
    "28d": {"pages": "gsc_pages_20261209_28d.csv", "queries": "gsc_queries_20261209_28d.csv", "days": 28, "span": "2026-11-10〜2026-12-07"},
    "3mo": {"pages": "gsc_pages_20261209_3mo.csv", "queries": "gsc_queries_20261209_3mo.csv", "days": 91, "span": "2026-09-08〜2026-12-07"},
}
GROUP_NAMES = {"A": "外す31ページ", "B": "外さなかった8ページ", "C": "リードを残す11ページ"}


def read_pages(path):
    """CSV → {id: (clicks, imp, pos)} と、旅先 ID に対応しない行の一覧"""
    by_id, other = {}, []
    with open(path, encoding="utf-8-sig") as f:
        rd = csv.reader(f)
        head = next(rd)
        if len(head) < 5:
            raise SystemExit(f"✗ 列が足りない: {path}: {head}")
        for r in rd:
            if not r or not r[0].strip():
                continue
            url, clicks, imp, _ctr, pos = r[0].strip(), r[1], r[2], r[3], r[4]
            path_ = urllib.parse.unquote(urllib.parse.urlparse(url).path)
            m = re.fullmatch(r"/destinations/([^/]+)/?", path_)
            rec = (int(clicks or 0), int(imp or 0), float(pos or 0))
            if m:
                by_id[m.group(1)] = rec
            else:
                other.append((path_, *rec))
    return by_id, other


def agg(ids, data):
    c = sum(data.get(i, (0, 0, 0))[0] for i in ids)
    n = sum(data.get(i, (0, 0, 0))[1] for i in ids)
    w = sum(data[i][1] * data[i][2] for i in ids if i in data and data[i][1] > 0)
    return {"clicks": c, "imp": n, "ctr": (c / n if n else None), "pos": (w / n if n else None)}


def fmt_pct(x):
    return "-" if x is None else f"{x * 100:.2f}%"


def fmt_pos(x):
    return "-" if x is None else f"{x:.1f}"


def load_groups():
    g = json.loads((OUT / "groups.json").read_text())
    return {k: g[k] for k in ("A", "B", "C")}


def cmd_before(a):
    G = load_groups()
    known = {i for v in G.values() for i in v}
    dest_ids = {d["id"] for d in json.load(open(ROOT / "src/data/destinations.json", encoding="utf-8"))}
    summary = {}
    for key, cfg in BEFORE.items():
        data, other = read_pages(BEFORE_DIR / cfg["pages"])
        unknown_dest = sorted(i for i in data if i not in dest_ids)
        lines = ["グループ\tID\tクリック\t表示回数\tCTR\t平均掲載順位\t判断に使う"]
        gs = {}
        for g, ids in G.items():
            for i in ids:
                c, n, p = data.get(i, (0, 0, 0.0))
                use = n * 28 / cfg["days"] >= a.min_imp
                lines.append(f"{g} {GROUP_NAMES[g]}\t{i}\t{c}\t{n}\t{fmt_pct(c / n if n else None)}\t{fmt_pos(p if n else None)}\t{'使う' if use else '使わない（表示が少ない）'}")
            s = agg(ids, data)
            s["usable"] = sum(1 for i in ids if data.get(i, (0, 0, 0))[1] * 28 / cfg["days"] >= a.min_imp)
            s["pages"] = len(ids)
            s["in_csv"] = sum(1 for i in ids if i in data)
            gs[g] = s
            lines.append(f"{g} 合計\t{len(ids)}ページ（CSV にある {s['in_csv']}）\t{s['clicks']}\t{s['imp']}\t{fmt_pct(s['ctr'])}\t{fmt_pos(s['pos'])}\t使える {s['usable']}")
        (OUT / f"before_{key}.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
        summary[key] = {"span": cfg["span"], "days": cfg["days"], "groups": gs,
                        "rows_not_destination": [{"path": o[0], "clicks": o[1], "imp": o[2]} for o in other],
                        "destination_rows_not_in_data": unknown_dest,
                        "destination_rows_outside_groups": len([i for i in data if i in dest_ids and i not in known])}
    # description が替わる 7 ページ: 前の CTR と、名前を含むクエリ（クエリの CSV はページと結びついていないので、名前の一致で拾う）
    T = {t["id"]: t for t in json.loads((OUT / "table.json").read_text())}
    D = {d["id"]: d for d in json.load(open(ROOT / "src/data/destinations.json", encoding="utf-8"))}
    seven = [t["id"] for t in T.values() if t["desc_changes"] and not t["excluded"]]
    q7 = {}
    for key, cfg in BEFORE.items():
        data, _ = read_pages(BEFORE_DIR / cfg["pages"])
        with open(BEFORE_DIR / cfg["queries"], encoding="utf-8-sig") as f:
            rd = csv.reader(f)
            next(rd)
            qs = [(r[0], int(r[1] or 0), int(r[2] or 0), r[3], r[4]) for r in rd if r]
        for i in seven:
            nm = D[i]["name"]
            keys = {nm, nm.replace("温泉", ""), nm.replace("の滝", ""), D[i].get("displayName") or nm}
            keys = {k for k in keys if len(k) >= 2}
            hit = [q for q in qs if any(k in q[0] for k in keys)]
            c, n, p = data.get(i, (0, 0, 0.0))
            q7.setdefault(i, {})[key] = {"clicks": c, "imp": n, "ctr": fmt_pct(c / n if n else None), "pos": fmt_pos(p if n else None),
                                         "queries_by_name": [{"query": q[0], "clicks": q[1], "imp": q[2], "ctr": q[3], "pos": q[4]} for q in hit]}
    summary["desc_changed_7"] = q7
    (OUT / "before_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: (v if k == "desc_changed_7" else {**v, "rows_not_destination": len(v["rows_not_destination"])}) for k, v in summary.items()}, ensure_ascii=False, indent=1)[:6000])


def cmd_compare(a):
    G = load_groups()
    cfg = BEFORE[a.before]
    bdata, _ = read_pages(BEFORE_DIR / cfg["pages"])
    adata, other = read_pages(Path(a.after_pages))
    s, e = date.fromisoformat(a.after_start), date.fromisoformat(a.after_end)
    adays = (e - s).days + 1
    bdays = cfg["days"]
    out = [f"# C① リード外しの前後（前 {cfg['span']}・{bdays}日 → 後 {a.after_start}〜{a.after_end}・{adays}日）",
           "",
           f"- 1日あたりに直して比べる。平均掲載順位は表示回数で重み付け。大きく動いた＝合計の表示回数・クリックの1日あたりが前比 ±{a.move * 100:.0f}% を超えた",
           f"- 判断に使うページ＝前と後の両方で、表示回数が28日あたり {a.min_imp} 回以上",
           ""]
    tsv = ["グループ\tID\t前クリック/日\t後クリック/日\t前表示/日\t後表示/日\t前CTR\t後CTR\t前順位\t後順位\t判断に使う"]
    res = {}
    for g, ids in G.items():
        for i in ids:
            bc, bn, bp = bdata.get(i, (0, 0, 0.0))
            ac, an, ap = adata.get(i, (0, 0, 0.0))
            use = bn * 28 / bdays >= a.min_imp and an * 28 / adays >= a.min_imp
            tsv.append(f"{g}\t{i}\t{bc / bdays:.3f}\t{ac / adays:.3f}\t{bn / bdays:.2f}\t{an / adays:.2f}\t{fmt_pct(bc / bn if bn else None)}\t{fmt_pct(ac / an if an else None)}\t{fmt_pos(bp if bn else None)}\t{fmt_pos(ap if an else None)}\t{'使う' if use else '使わない'}")
        usable = [i for i in ids if bdata.get(i, (0, 0, 0))[1] * 28 / bdays >= a.min_imp and adata.get(i, (0, 0, 0))[1] * 28 / adays >= a.min_imp]
        b, af = agg(ids, bdata), agg(ids, adata)
        r = {"pages": len(ids), "usable": len(usable),
             "imp_day": (b["imp"] / bdays, af["imp"] / adays), "clk_day": (b["clicks"] / bdays, af["clicks"] / adays),
             "ctr": (b["ctr"], af["ctr"]), "pos": (b["pos"], af["pos"])}
        r["imp_chg"] = (r["imp_day"][1] / r["imp_day"][0] - 1) if r["imp_day"][0] else None
        r["clk_chg"] = (r["clk_day"][1] / r["clk_day"][0] - 1) if r["clk_day"][0] else None
        r["big"] = [k for k in ("imp_chg", "clk_chg") if r[k] is not None and abs(r[k]) > a.move]
        res[g] = r
    out.append("| グループ | ページ（判断に使う） | 表示/日 前→後（差） | クリック/日 前→後（差） | CTR 前→後 | 平均掲載順位 前→後 | 大きく動いた |")
    out.append("|---|---|---|---|---|---|---|")
    for g, r in res.items():
        ch = lambda x: "-" if x is None else f"{x * 100:+.0f}%"
        out.append(f"| {g} {GROUP_NAMES[g]} | {r['pages']}（{r['usable']}） | {r['imp_day'][0]:.2f}→{r['imp_day'][1]:.2f}（{ch(r['imp_chg'])}） | "
                   f"{r['clk_day'][0]:.3f}→{r['clk_day'][1]:.3f}（{ch(r['clk_chg'])}） | {fmt_pct(r['ctr'][0])}→{fmt_pct(r['ctr'][1])} | "
                   f"{fmt_pos(r['pos'][0])}→{fmt_pos(r['pos'][1])} | {'・'.join({'imp_chg': '表示', 'clk_chg': 'クリック'}[k] for k in r['big']) or 'なし'} |")
    notes = []
    for k, label in (("imp_chg", "表示回数"), ("clk_chg", "クリック")):
        A_, B_, C_ = res["A"][k], res["B"][k], res["C"][k]
        if A_ is not None and abs(A_) > a.move and B_ is not None and C_ is not None and (A_ > 0) == (B_ > 0) == (C_ > 0):
            notes.append(f"- {label}: A が {A_ * 100:+.0f}% 動いたが、B（{B_ * 100:+.0f}%）と C（{C_ * 100:+.0f}%）も同じ向き → 季節などの影響の可能性（リード外しの効果とは言えない）")
        elif A_ is not None and abs(A_) > a.move and (B_ is None or C_ is None):
            notes.append(f"- {label}: A が {A_ * 100:+.0f}% 動いた。B か C の前の値が 0 で、季節の影響と比べられない → 判断を保留")
        elif A_ is not None and abs(A_) > a.move:
            notes.append(f"- {label}: A が {A_ * 100:+.0f}% 動き、B・C とは向きが違う → リード外しの影響の候補（数が小さいので、次の回でも同じ向きか確かめる）")
    if res["A"]["usable"] < 10:
        notes.append(f"- 注意: A で判断に使えるページは {res['A']['usable']} だけ。数が小さく、ぶれが大きい")
    out += ["", "## 注記", *(notes or ["- 大きく動いたグループは無い"])]
    tag = a.after_end.replace("-", "")
    (OUT / f"compare_{tag}.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    (OUT / f"compare_{tag}.tsv").write_text("\n".join(tsv) + "\n", encoding="utf-8")
    print("\n".join(out))


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("before")
    b.add_argument("--min-imp", type=float, default=10)
    c = sp.add_parser("compare")
    c.add_argument("--after-pages", required=True)
    c.add_argument("--after-queries")
    c.add_argument("--after-start", required=True)
    c.add_argument("--after-end", required=True)
    c.add_argument("--before", choices=["28d", "3mo"], default="28d")
    c.add_argument("--move", type=float, default=0.30)
    c.add_argument("--min-imp", type=float, default=10)
    a = ap.parse_args()
    (cmd_before if a.cmd == "before" else cmd_compare)(a)


if __name__ == "__main__":
    main()
