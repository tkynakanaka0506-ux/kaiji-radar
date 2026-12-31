#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""会社ごとの履歴 radar/history/証券コード.json を作る。会社別ページが読む。

材料は、消さずに残している書類(disclosure/archive)と、画面用の直近の書類。いつでも材料から作り直せる。
大株主の比率は、提出日ではなく比率が変わった日(報告義務発生日)で並べる。何回分もまとめて出す株主がいるため。
訂正された書類は訂正後の値に置き換え、取り下げられた書類は推移に入れない。
"""
import html
import json
import re
import unicodedata
from pathlib import Path

from disclosure import archive
from disclosure import statefile

FOLDER = Path(__file__).resolve().parent.parent / "radar" / "history"
CODE = re.compile(r"[1-9][0-9A-Z][0-9][0-9A-Z]")


def current(items):
    """訂正と取り下げを当てはめたあとの、今も有効な書類。元の書類と複数の訂正は、最後の1件だけにする。"""
    order = sorted(items, key=lambda i: (i["at"], i["id"]))
    target = {i["id"]: (i.get("fix") or {}).get("id") for i in order}

    def root(doc_id):
        seen = set()
        while target.get(doc_id) and doc_id not in seen:
            seen.add(doc_id)
            doc_id = target[doc_id]
        return doc_id

    alive = {}
    for item in order:
        fix = item.get("fix") or {}
        if fix.get("gone"):
            if target.get(fix.get("id")):  # 訂正の取り下げ。元の書類に戻る
                alive[root(item["id"])] = next((i for i in order if i["id"] == root(item["id"])), None)
            else:
                alive.pop(root(item["id"]), None)
        else:
            alive[root(item["id"])] = item
    return [i for i in alive.values() if i]


def changed(item):
    """比率が変わった日。無いときと、提出日より後になっている書き間違いは、提出日で代える。"""
    return min(item["detail"].get("on") or "9999", item["at"][:10])


def trends(items):
    """大株主ごとの比率の推移 [{by, name, points: [[日付, 比率], …], start: 最初の報告に書かれた前回の比率,
    gaps: {点の番号: 書類に書かれた前回の比率}}]。gapsは、1つ前の点と「前回」が合わない所(間の報告が見つからない)。"""
    groups = {}
    for item in current([i for i in items if i["cat"] == "holders"]):
        ratio = item["detail"].get("ratio")
        if ratio is not None and ratio <= 100:
            groups.setdefault(item.get("by") or item["filer"], []).append(item)
    found = []
    for by, rows in groups.items():
        rows.sort(key=lambda i: (changed(i), i["at"], i["id"]))
        points = {}
        for i in rows:
            points[changed(i)] = i["detail"]["ratio"]  # 同じ日の報告は、最後の値
        start = rows[0]["detail"].get("before")
        gaps, days = {}, list(points)
        for n in range(1, len(days)):
            told = [i["detail"]["before"] for i in rows if changed(i) == days[n] and i["detail"].get("before") is not None]
            if told and all(abs(b - points[days[n - 1]]) > .011 for b in told):
                gaps[n] = told[-1]
        found.append({"by": by, "name": max(rows, key=lambda i: i["at"])["filer"], "points": [list(p) for p in points.items()],
                      **({"gaps": gaps} if gaps else {}),
                      **({"start": start} if start is not None and start <= 100 else {})})
    return sorted(found, key=lambda t: (t["points"][-1][0], t["points"][-1][1]), reverse=True)


def same(name):
    """会社名を比べるための形。空白・中点と「(株)」の違いをそろえる。"""
    return re.sub(r"[\s・]", "", unicodedata.normalize("NFKC", name or "")).replace("(株)", "株式会社").casefold()


def correct(items):
    """大株主の書類に書かれた証券コードの間違いを正す。書かれた元のコードは wrote に残す。

    大株主の書類のコードは提出者の手書きなので、打ち間違い(7501→7051)やEDINETコードの記入(E423…)がある。
    会社が自分で出した書類のコードは確かなので、会社名でそれと突き合わせる。同じ名前の会社が2つあるときは正さない。
    会社自身の書類が無いときは、ほかの大株主がそろって書いているコードを使う。決め手が無ければ、そのままにする。
    """
    official, owner, told = {}, {}, {}
    for i in items:
        if i["cat"] != "holders" and i.get("code") and i.get("company"):
            official.setdefault(same(i["company"]), set()).add(i["code"])
            owner.setdefault(i["code"], set()).add(same(i["company"]))
    holders = [i for i in items if i["cat"] == "holders" and i.get("company")]
    for i in holders:
        i["company"] = html.unescape(i["company"])
        i["code"] = i.pop("wrote", i.get("code"))  # 前に正したものも、書かれたコードから決め直す
        if CODE.fullmatch(i["code"] or "") and i["code"] not in owner:
            told.setdefault(same(i["company"]), set()).add(i["code"])
    for i in holders:
        name, code = same(i["company"]), i["code"]
        right = official.get(name)
        if not right and (not CODE.fullmatch(code or "") or code in owner):
            right = told.get(name)  # コードの形が違うか、別の会社のコードになっている
        if right and len(right) == 1 and code not in right:
            i["code"] = next(iter(right))
            if code:
                i["wrote"] = code
        elif code and not CODE.fullmatch(code):
            i["code"], i["wrote"] = None, code


def collect(items, source=archive.FOLDER):
    """残した書類と直近の書類を、会社ごとに新しい順で並べる。({証券コード: 書類}, 集め始めた日)"""
    merged = {}
    for path in sorted(Path(source).glob("*/*.jsonl")):
        merged.update(archive.load(path))
    merged.update({i["id"]: i for i in items})
    correct(list(merged.values()))  # itemsの中身も正される
    first = {}
    for i in merged.values():
        first[i["cat"]] = min(first.get(i["cat"], "9999"), i["at"][:10])
    since = max(first.values(), default=None)  # 4分類がすべてそろっている最初の日(自社株買いだけは、もっと前からある)
    firms = {}
    for item in merged.values():
        if CODE.fullmatch(item.get("code") or "") and (item["state"] != "wait" or item["detail"]):
            firms.setdefault(item["code"], []).append({k: v for k, v in item.items() if k not in ("v", "tries")})
    for rows in firms.values():
        for i in rows:
            if i["cat"] == "events" and i["detail"]:  # 前の読み方で残した要約の、先頭に残った区切り。読み直さずに出すときだけ外す
                i["detail"] = {**i["detail"], "text": (i["detail"].get("text") or "").lstrip("、, ") or None}
        rows.sort(key=lambda i: (i["at"], i["id"]), reverse=True)
    return firms, {"since": since, "holders": first.get("holders")}


def build(items, folder=FOLDER, source=archive.FOLDER, collected=None, lines=None):
    """全社分を作り、内容が変わったファイルだけを書く。書いた数を返す。lines: 計算済みの {証券コード: trends}"""
    firms, start = collected or collect(items, source)
    lines = lines or {code: trends(rows) for code, rows in firms.items()}
    written = 0
    for code, rows in firms.items():
        text = json.dumps({"code": code, **start, "trends": lines[code], "items": rows},
                          ensure_ascii=False, separators=(",", ":")) + "\n"
        path = Path(folder) / f"{code}.json"
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            statefile.write_text(path, text)
            written += 1
    statefile.drop_leftovers(folder, firms, ".json")
    return written
