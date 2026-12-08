#!/usr/bin/env python3
"""imgCleanup20261208.py — 出どころ不明の画像の整理（2026-12-08・作業コピー）。
 ・外部と分かった/推定の 37 枚: Wikimedia Commons のファイルページ（公開の API で extmetadata を読んだ結果 = logs/img_cleanup_20261208/commons_meta.json）で、
   作者・ライセンス・出典が分かり、今の画像と見た目の指紋が一致（距離 ≤ 12）し、再利用できる（NC・ND でない）ものだけ imageCredit を入れて残す。それ以外は外す
 ・確認できなかった 247 枚は外す
 ・外す = 画像ファイルを backup/images_unverified_20261208/ に git mv（削除しない）。見どころは spots[].imageUrl を消し、images[] から外したファイルを外す
  python3 scripts/imgCleanup20261208.py [--dry]"""
import json, os, subprocess, sys
R = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); DRY = "--dry" in sys.argv
L = os.path.join(R, "logs/img_cleanup_20261208")
cls = json.load(open(os.path.join(L, "classified.json"), encoding="utf-8"))
meta = {m["id"]: m for m in json.load(open(os.path.join(L, "commons_meta.json"), encoding="utf-8"))}
DP = os.path.join(R, "src/data/destinations.json"); dests = json.load(open(DP, encoding="utf-8")); D = {d["id"]: d for d in dests}
BK = "backup/images_unverified_20261208"
keep, remove = [], []
for c in cls:
    m = meta.get(c["旅先ID"]) if c["種類"] == "ヒーロー" else None
    lic = (m or {}).get("ライセンス") or ""
    if c["分類"] == "確認できなかった":
        remove.append(dict(c, 判定="外す", 外す理由="出どころを確認できなかった")); continue
    if not m:
        remove.append(dict(c, 判定="外す", 外す理由="Commons のファイルページが特定できない（撮影者名・機材だけ）")); continue
    if m.get("指紋の距離", 999) > 12:
        remove.append(dict(c, 判定="外す", 外す理由=f"記録の Commons ファイル（{m['title']}）と今の画像が別の写真（指紋の距離 {m['指紋の距離']}）", Commons=m["出典URL"], 作者=m["作者"], ライセンス=lic)); continue
    if any(x in lic.upper() for x in ("NC", "ND")) or not lic:
        remove.append(dict(c, 判定="外す", 外す理由=f"再利用の条件が合わない（{lic or 'ライセンス不明'}）")); continue
    keep.append(dict(c, 判定="残す", Commons=m["出典URL"], 作者=m["作者"], ライセンス=lic, ライセンスURL=m.get("ライセンスURL"), 表示が必要=m.get("表示が必要")))
print("残す", len(keep), "外す", len(remove))
if DRY: sys.exit()
for k in keep:
    d = D[k["旅先ID"]]
    d["imageCredit"] = {"author": k["作者"], "license": k["ライセンス"], "url": k["Commons"], "licenseUrl": k.get("ライセンスURL") or None,
                        "attributionRequired": str(k.get("表示が必要")).lower() == "true", "source": "Wikimedia Commons", "checkedAt": "2026-12-08"}
moved = []
for r in remove:
    src = r["画像"]; dst = os.path.join(BK, src)
    os.makedirs(os.path.join(R, os.path.dirname(dst)), exist_ok=True)
    subprocess.run(["git", "-C", R, "mv", src, dst], check=True)
    url = "/" + src.split("public/", 1)[1]
    d = D[r["旅先ID"]]
    if r["種類"] != "ヒーロー":
        for s in d.get("spots") or []:
            if isinstance(s, dict) and s.get("imageUrl") == url: s.pop("imageUrl", None)
    if d.get("images"): d["images"] = [u for u in d["images"] if u != url]
    moved.append({"旅先ID": r["旅先ID"], "元": src, "退避先": dst})
open(DP, "w", encoding="utf-8").write(json.dumps(dests, ensure_ascii=False, indent=2) + "\n")
json.dump({"残す": keep, "外す": remove, "移した": moved}, open(os.path.join(L, "result.json"), "w"), ensure_ascii=False, indent=1)
