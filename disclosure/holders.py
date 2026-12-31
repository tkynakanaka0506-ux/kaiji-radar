#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""投資家別ページの材料 radar/holders/ を作る。会社別の推移(history.trends)を、株主の側から並べ直すだけ。

公開先のファイル数には上限(2万)があるので、投資家ごとのファイルは作らない。
提出者番号の下2桁で100個に分けた 00.json〜99.json に、まとめて入れる。投資家が増えてもファイルは増えない。
names.json は、投資家と会社を名前で探すための一覧。
"""
import json
import re
from pathlib import Path

from disclosure import statefile

FOLDER = Path(__file__).resolve().parent.parent / "radar" / "holders"
NUMBER = re.compile(r"E\d{5}")


def label(rows):
    """会社名。会社自身の書類の名前を優先する(大株主の書類の名前は、提出者の手書き)。rowsは新しい順。"""
    return next((i["company"] for i in rows if i["cat"] != "holders" and i.get("company")), None) \
        or next((i["company"] for i in rows if i.get("company")), None)


def gather(firms, lines):
    """{提出者番号: {name, rows: [{code, company, points, start?, gaps?}]}}。新しく変わった順。"""
    found, last = {}, {}
    for code, trends in lines.items():
        for t in trends:
            if not NUMBER.fullmatch(t["by"] or ""):
                continue
            one = found.setdefault(t["by"], {"name": None, "rows": []})
            one["rows"].append({"code": code, "company": label(firms[code]), **{k: t[k] for k in ("points", "start", "gaps") if k in t}})
    for rows in firms.values():
        for i in rows:
            if i["cat"] == "holders" and i.get("by") in found and (i["at"], i["id"]) > last.get(i["by"], ("", "")):
                last[i["by"]] = (i["at"], i["id"])
                found[i["by"]]["name"] = i["filer"]  # 名前が変わった投資家は、いちばん新しい名前
    for one in found.values():
        one["rows"].sort(key=lambda r: (r["points"][-1][0], r["points"][-1][1], r["code"]), reverse=True)
    return found


def build(firms, start, lines, folder=FOLDER):
    """内容が変わったファイルだけを書き、その数を返す。"""
    found = gather(firms, lines)
    files = {f"{n:02}": {"since": start.get("holders"), "holders": {}} for n in range(100)}
    for by in sorted(found):
        files[by[-2:]]["holders"][by] = found[by]
    files["names"] = {
        "holders": sorted(([by, one["name"], len(one["rows"]), one["rows"][0]["points"][-1][0]] for by, one in found.items()), key=lambda h: (-h[2], h[0])),
        "firms": [[code, label(rows)] for code, rows in sorted(firms.items()) if label(rows)]}
    written = 0
    for name, body in files.items():
        text = json.dumps(body, ensure_ascii=False, separators=(",", ":")) + "\n"
        path = Path(folder) / f"{name}.json"
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            statefile.write_text(path, text)
            written += 1
    return written
