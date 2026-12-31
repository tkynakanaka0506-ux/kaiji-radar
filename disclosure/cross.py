#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""「動きの重なり」の材料 radar/cross.json を作る。

直近60日に、同じ会社で 大株主の買い増し・自社株買い・純利益の増加 のうち2つ以上があったものを並べる。
並べるのは事実だけで、互いの関係や、このあとの値動きは書かない。

証券会社や運用会社の売買は、客の注文や貸し借りでも動く。見分けるために pro を付け、画面で外せるようにする。
"""
import json
import re
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from disclosure import history, statefile
from disclosure.holders import label
from disclosure.quota import reports, used

FILE = Path(__file__).resolve().parent.parent / "radar" / "cross.json"
DAYS = 60
STEP = 0.005  # 比率は小数2桁なので、これ未満は同じとみなす
FINANCE = re.compile(r"証券(?!取引所)|銀行|信託|生命保険|火災保険|損害保険|投信|\bBank\b|\bSecurities\b|(?:^|\s)バンク|バンク・", re.I)


def pros(firms):
    """証券会社・運用会社・銀行・保険会社などの提出者番号。

    これらの会社は、経営に働きかけない売買を「特例対象株券等」という別の様式で報告する。直近1年の報告の半分以上がそれなら、まとめて pro とする。
    名前に「証券」「銀行」などが入る会社も含める。投資ファンドでも、ふつうの様式で報告するところ(Oasisなど)は含めない。
    """
    count, name = defaultdict(lambda: [0, 0]), {}
    for rows in firms.values():
        for i in rows:
            if i["cat"] == "holders" and i.get("by"):
                name[i["by"]] = i["filer"] or ""
                if not i.get("fixed"):  # 訂正の書類の名前には、どちらの様式かが書かれていない
                    count[i["by"]]["特例対象" in i["title"]] += 1
    return {by for by in name if count[by][1] and count[by][1] >= count[by][0] or FINANCE.search(name[by])}


def raised(trend, since):
    """この期間に比率が上がったか。{from, ratio, on}。初めての報告は from が無い。"""
    fresh = [p for p in trend["points"] if p[0] >= since]
    if not fresh:
        return None
    before = trend["points"][len(trend["points"]) - len(fresh) - 1][1] if len(fresh) < len(trend["points"]) else trend.get("start")
    last = fresh[-1]
    if before is not None and last[1] - before < STEP or before is None and last[1] <= 5:
        return None
    return {**({} if before is None else {"from": before}), "ratio": last[1], "on": last[0]}


def gather(firms, lines):
    newest = max((i["at"][:10] for rows in firms.values() for i in rows), default=None)
    if not newest:
        return None, []
    since = (date.fromisoformat(newest) - timedelta(days=DAYS)).isoformat()
    pro, found = pros(firms), []
    for code, rows in sorted(firms.items()):
        up = [{"by": t["by"], "name": t["name"], "pro": t["by"] in pro, **r} for t in lines.get(code, []) if (r := raised(t, since))]
        months = [i["detail"] for i in reports(rows) if i["detail"]["asof"] >= since]
        spent = {d["asof"][:7]: sum(p["month"][1] for p in d.get("plans") or [] if p.get("month")) for d in reversed(months)}  # 同じ月の報告が2つあれば、後のもの
        spent = {m: yen for m, yen in spent.items() if yen > 0}
        results = [i for i in history.current(rows) if i["cat"] == "results" and i["at"][:10] >= since and (i["detail"].get("profit") or [None, None])[1] is not None]
        latest = max(results, key=lambda i: i["at"], default=None)
        gain = latest and latest["detail"]["profit"][0] > max(0, latest["detail"]["profit"][1]) and latest
        if bool(up) + bool(spent) + bool(gain) < 2:
            continue
        row = {"code": code, "company": label(rows)}
        if up:
            row["up"] = sorted(up, key=lambda u: (u["pro"], -(u["ratio"] - u.get("from", 0))))
        if spent:
            row["buy"] = {"yen": sum(spent.values()), "months": sorted(spent)}
            rate = max((used(p) or 0 for p in months[0].get("plans") or []), default=0)
            if rate:
                row["buy"]["used"] = round(rate, 1)
        if gain:
            row["gain"] = {"profit": gain["detail"]["profit"], "at": gain["at"][:10], "half": "半期" in gain["title"]}
        found.append(row)
    return since, found


def build(firms, lines, path=FILE):
    since, found = gather(firms, lines)
    text = json.dumps({"since": since, "days": DAYS, "rows": found}, ensure_ascii=False, separators=(",", ":")) + "\n"
    if not Path(path).exists() or Path(path).read_text(encoding="utf-8") != text:
        statefile.write_text(Path(path), text)
    return len(found)
