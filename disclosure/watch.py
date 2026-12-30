#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""開示レーダーの更新が止まっていないかを見る(.github/workflows/radar.ymlが使う)。

更新は平日9:20〜18:10に約1時間おき。その時間の中で3時間(続けて3回分)届かなければIssueを作り、
GitHubからメールで知らせる。1回だけの失敗や、夜・休日では知らせない。お知らせが開いている間は増やさない。

  python3 -m disclosure.watch <開いているお知らせの作成時刻>  →  action=open/close/none を出力
"""
import json
import sys
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from disclosure.build import CLOSES, JST, OPENS, at_minute
from disclosure.site import SITE

LIMIT = timedelta(hours=3)
DATA_URL = SITE + "data.json"
LOCAL = Path(__file__).resolve().parent.parent / "radar" / "data.json"


def decide(now, updated, notice_created=None):
    """お知らせを open(作る) / close(閉じる) / none(何もしない)。"""
    now = now.astimezone(JST)
    if notice_created:
        return "close" if updated > notice_created else "none"
    if now.weekday() >= 5:
        return "none"
    waited = min(now, at_minute(now, CLOSES)) - max(updated, at_minute(now, OPENS))
    return "open" if waited >= LIMIT else "none"


def published():
    """公開中のdata.json。読めないときは、リポジトリにある同じファイルで判断する(見張りを黙らせない)。"""
    # 名乗らないと、Cloudflareに断られる(403)
    req = urllib.request.Request(f"{DATA_URL}?t={int(datetime.now().timestamp())}", headers={"User-Agent": "kaiji-radar-watch/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            return json.loads(res.read().decode("utf-8"))
    except (OSError, ValueError) as e:
        print(f"::warning::公開中のページを読めないため、リポジトリのデータで確認します: {e}", file=sys.stderr)
        return json.loads(LOCAL.read_text(encoding="utf-8"))


def main():
    created = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        data = published()
        updated = datetime.fromisoformat(data.get("ok_at") or data["fetched_at"])
        notice = datetime.fromisoformat(created.replace("Z", "+00:00")) if created else None
        action = decide(datetime.now(JST), updated, notice)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"::warning::開示レーダーの更新時刻を確認できません(次の合図で見直します): {e}", file=sys.stderr)
        print("action=none")
        return
    print(f"[radar_watch] {action}: 最後の更新は{updated:%Y-%m-%d %H:%M}", file=sys.stderr)
    print(f"action={action}\nupdated={updated:%-m月%-d日 %H:%M}")


if __name__ == "__main__":
    main()
