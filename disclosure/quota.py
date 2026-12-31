#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自社株買いの残り枠メーターの材料 radar/buybacks.json を作る。

会社は毎月「上限」と「これまでの累計」を報告する。枠ごとに、いちばん新しい報告の数字だけを残す。
早く買い終えた会社は次の月から報告を出さないので、直近の一覧(35日分)だけでは抜ける。だから履歴の全体から作る。
会社の数が増えても、ファイルは1つ。
"""
import json
from datetime import date, timedelta
from pathlib import Path

from disclosure import history, statefile
from disclosure.holders import label

FILE = Path(__file__).resolve().parent.parent / "radar" / "buybacks.json"
AFTER = 60   # 期間が終わった枠を残す日数
YEAR = 365   # 消却をさかのぼる日数
DONE = 99    # 上限のこの割合まで買ったら「買い終えた」。1株単位の端数が残るので、ちょうど100%にはならない


def used(plan):
    """使った割合。金額と株数のうち進んでいる方(どちらかが上限に届くと終わるため)。画面の used() と同じ決め方。"""
    if plan.get("rate"):
        return max(plan["rate"])
    if not plan.get("max") or not plan.get("total"):
        return None
    return max([t / m * 100 for t, m in zip(plan["total"], plan["max"]) if m] or [0])


def reports(rows):
    """1社の自社株買いの報告を、新しい月から順に。訂正は元の書類と置き換え、取り下げは除く。"""
    good = [i for i in history.current(rows) if i["cat"] == "buybacks" and i["state"] == "ok" and i["detail"].get("asof")]
    return sorted(good, key=lambda i: (i["detail"]["asof"], i["at"], i["id"]), reverse=True)


def gather(firms):
    """(枠の一覧, 消却の一覧)。どちらも、いちばん新しい報告の数字。"""
    papers = {code: reports(rows) for code, rows in firms.items()}
    papers = {code: found for code, found in papers.items() if found}
    newest = max((found[0]["detail"]["asof"] for found in papers.values()), default=None)
    if not newest:
        return [], []
    ended = (date.fromisoformat(newest) - timedelta(days=AFTER)).isoformat()
    plans, retired = [], []
    for code, found in sorted(papers.items()):
        name, seen = label(firms[code]), set()
        for k, i in enumerate(found):
            d = i["detail"]
            starts = {p["from"] for p in d.get("plans") or []} - seen  # 同じ枠は、始まりの日で見分ける(上限と終わりの日は途中で変わる)
            seen |= starts
            for p in d.get("plans") or []:
                if p["to"] and p["to"] < min(p["from"], d["asof"]):  # 終わったはずの日の後も報告が続く=終わりの日の書き間違い。枠を捨てずに、その日だけ使わない
                    p = {**p, "to": None, "check": True}
                if p["from"] not in starts or (p["to"] or newest) < ended:
                    continue
                if k and (used(p) or 0) < DONE:
                    continue  # 新しい報告から消えた枠。取りやめや書き直しなので、残っているとは言えない
                plans.append({"code": code, "company": name, "id": i["id"], "asof": d["asof"],
                              **{key: p[key] for key in ("from", "to", "max", "total", "month", "rate", "check") if p.get(key)}})
        gone = next((i for i in found if i["detail"].get("retired")), None)
        if gone and gone["detail"]["asof"] >= (date.fromisoformat(newest) - timedelta(days=YEAR)).isoformat():
            retired.append({"code": code, "company": name, "id": gone["id"], "asof": gone["detail"]["asof"], "shares": gone["detail"]["retired"][0]})
    return plans, retired


def build(firms, path=FILE):
    plans, retired = gather(firms)
    text = json.dumps({"plans": plans, "retired": retired}, ensure_ascii=False, separators=(",", ":")) + "\n"
    if not Path(path).exists() or Path(path).read_text(encoding="utf-8") != text:
        statefile.write_text(Path(path), text)
    return len(plans)
