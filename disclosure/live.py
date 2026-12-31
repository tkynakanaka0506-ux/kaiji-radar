#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公開中のページを外から読んで、画面・データ・RSSが届くかを確かめる(.github/workflows/radar.ymlが使う)。

手元のファイルが正しくても、公開先(Cloudflare)に断られると、見張りもRSSも届かない。実際に読んで確かめる。
RSSを読む側の名前でも試す。届かないものがあれば記録に警告を残す(メールは増やさない)。

  python3 -m disclosure.live
"""
import json
import sys
import urllib.error
import urllib.request

from disclosure.site import SITE

ME = "kaiji-radar-watch/1.0"  # 名乗らないと、Cloudflareに断られる(403)
READERS = (ME, "Slackbot 1.0 (+https://api.slack.com/robots)", "MonitoRSS", "Feedly/1.0", "Go-http-client/1.1")
PAGES = (("", "text/html"), ("data.json", "json"), ("status.json", "json"), ("history/7203.json", "json"),
         ("holders/names.json", "json"), ("buybacks.json", "json"), ("cross.json", "json"), ("guide", "text/html"), ("ogp.jpg", "image/jpeg"))
LOCKED = "stats.json"  # 使われ方の回数。合言葉なしでは読めないこと(401)。503は、合言葉がまだ決まっていない
FEED = ("rss/all.xml", "xml")


def read(path, name, urlopen=urllib.request.urlopen):
    """(状態, 種類, ヘッダー)。届かないときは状態に理由を入れる。"""
    try:
        with urlopen(urllib.request.Request(SITE + path, headers={"User-Agent": name}), timeout=20) as res:
            body = res.read()
            kind = res.headers.get("Content-Type") or ""
            if "json" in kind:
                json.loads(body.decode("utf-8"))
            return "ok" if body else "空", kind, res.headers
    except urllib.error.HTTPError as e:
        return f"HTTP {e.code}", "", {}
    except (OSError, ValueError) as e:
        return f"{type(e).__name__}: {e}"[:160], "", {}  # 理由も残す(名前が見つからない・証明書がまだ・時間切れでは、直し方が違う)


def check(urlopen=urllib.request.urlopen):
    """届かなかったものの一覧。"""
    bad = []
    for path, want, names in [(p, w, (ME,)) for p, w in PAGES] + [(*FEED, READERS)]:
        for name in names:
            state, kind, headers = read(path, name, urlopen)
            print(f"[live] /{path} {name.split(' ')[0]}: {state} {kind} 守り={headers.get('X-Content-Type-Options') or 'なし'}")
            if state != "ok" or want not in kind:
                bad.append(f"/{path} を {name.split(' ')[0]} で読めない({state} {kind})")
            if "noindex" in (headers.get("X-Robots-Tag") or ""):  # 公開先の側で付くと、手元のファイルを見ても気づけない
                bad.append(f"/{path} が検索に出ない設定になっている")
    state = read(LOCKED, ME, urlopen)[0]
    print(f"[live] /{LOCKED} 合言葉なし: {state}")
    if state not in ("HTTP 401", "HTTP 503"):
        bad.append(f"/{LOCKED} が合言葉なしで読める" if state == "ok" else f"/{LOCKED} が答えない({state})")
    return bad


if __name__ == "__main__":
    for line in check():
        print(f"::warning::{line}", file=sys.stderr)
