#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""開示レーダーの画面を、本物のChromeで動かして確かめる(部品の追加なし。操作の中身は radar_harness.html)。

画面のJSとCSSはPythonからは動かせず、「スマホだけ会社ページが消える」「戻る位置がずれる」のような不具合は
文字の一致では見つからない。radar.yml はPRのたびに必ず動かす(RADAR_BROWSER=1)。
1時間ごとの更新では飛ばす。ブラウザの不調で、データの更新まで止めないため。
"""
import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from disclosure import cross, feeds, history, holders, quota as quotas

ROOT = Path(__file__).resolve().parent.parent
CHROME = next((p for p in (shutil.which(n) for n in ("google-chrome", "chromium", "chrome")) if p), None) \
    or next((p for p in ("/opt/pw-browsers/chromium",) if os.path.isfile(p)), None)
REQUIRED = os.environ.get("RADAR_BROWSER") == "1"
WIDTHS = [[320, 375], [768, 1100], [1440, 1920], [1101, 1280]]  # 1101〜1439pxは題名とボタンが横に並ぶ、いちばん窮屈な幅


def item(doc_id, code, company, cat="holders", at="2026-12-25 10:00", detail=None, **extra):
    return {"id": doc_id, "cat": cat, "at": at, "title": "変更報告書", "filer": "テスト投資株式会社", "by": "E00001", "fixed": False,
            "code": code, "company": company, "period": None, "detail": detail or {}, "state": "ok", **extra}


def samples():
    """画面用の直近の書類と、会社ごとの履歴。形は本番と同じ。"""
    name = "株式会社第一テスト総合研究所ホールディングス"
    recent = [item(f"R{n:03}", f"{2000 + n}", f"見本{n}株式会社", at=f"2026-12-{24 - n // 9} 1{n % 6}:00", detail={"ratio": 5 + n / 10, "before": 5})
              for n in range(60)]
    recent += [
        item("H3", "1001", name, detail={"ratio": 9.99, "before": 6.2, "on": "2026-12-20"}),
        item("H4", "1001", name, at="2026-12-25 11:00", detail={"ratio": 7.5, "before": 6.2, "on": "2026-12-20"}, fixed=True, fix={"id": "H3", "text": "保有割合"}),
        item("B1", "1001", name, "buybacks", detail={"asof": "2026-11-30", "plans": [{"from": "2026-10-01", "to": "2027-09-22",
             "max": [184000, 460000000], "month": [5000, 8590400], "total": [12800, 22121000]}]}),
        item("G1", "1002", "取り下げ株式会社", detail={"ratio": 8.63, "before": 4.4}, fixed=True, fix={"gone": True}),
        item("E1", "1003", "出来事株式会社", "events", detail={"kind": "代表者の交代", "text": "代表取締役の異動"}),
        item("K1", "1003", "出来事株式会社", "results", title="有価証券報告書-第23期(2025/10/01-2026/09/30)", period="2026-09-30",
             detail={"sales": [8.2e9, 7.6e9], "operating": [1.5e9, -1.8e9], "profit": [1.2e9, 1.1e9], "basis": "連結"})]
    recent.sort(key=lambda i: (i["at"], i["id"]), reverse=True)
    recent += [item(f"M{n}", "1004", "株主の多い株式会社", at="2026-12-23 09:00", by=f"E1{n}", filer=f"投資{n}号", detail={"ratio": 5 + n, "on": f"2026-12-{10 + n}"}) for n in range(8)]
    recent += [item(f"P{n:02}", "1006", "報告の多い株式会社", at=f"2026-12-{n + 1:02} 09:00", detail={"ratio": 30 - n, "before": 31 - n, "on": f"2026-12-{n + 1:02}"}) for n in range(14)]
    recent += [item("L1", "1005", "間の抜けた株式会社", at="2026-12-20 09:00", detail={"ratio": 4.86, "before": 5.24, "on": "2026-12-10"}),
               item("L2", "1005", "間の抜けた株式会社", at="2026-12-21 09:00", detail={"ratio": 7.65, "before": 8.17, "on": "2026-12-20"})]
    recent += [item(f"V{n:02}", f"{3000 + n}", f"投資先{n}株式会社", at=f"2026-12-{22 - n // 4} 09:00", by="E20077", filer="Test Value Partners Ltd.",
                    detail={"ratio": 4.5 if n == 9 else 5 if n == 0 else 6 + n / 2, "before": None if n == 0 else 6, "on": f"2026-12-{20 - n // 4}"}) for n in range(20)]
    recent += [item("X1", "1080", "番号違いの株式会社", at="2026-12-20 09:00", detail={"ratio": 6, "before": 5}),  # 大株主がコードを書き間違えた
               item("X2", "1008", "番号違いの株式会社", "events", at="2026-12-19 09:00", detail={"kind": "代表者の交代", "text": "代表取締役の異動"})]
    recent += [item("D1", "1007", "ドルの株式会社", "results", at="2026-12-20 10:00", title="有価証券報告書-第40期(2025/01/01-2025/12/31)", detail={"foreign": True})]
    # 残り枠と重なり: 買い終えた(消却あり・増益・証券会社の買い増し)、未着手、期間終了、消却だけ
    quota = lambda doc_id, code, name, done, to="2027-09-30", size=10**10, **extra: item(doc_id, code, name, "buybacks", at="2026-12-15 09:00", detail={"asof": "2026-11-30", "plans": [
        {"from": "2026-10-01", "to": to, "max": [10**7, size], "month": [int(10**5 * done), int(size * done / 2)], "total": [int(10**7 * done), int(size * done)]}], **extra})
    recent += [quota("Q1", "1009", "買い終えた株式会社", 1, retired=[5000000, 10**9]), quota("Q2", "1010", "これから株式会社", 0), quota("Q3", "1011", "期間が過ぎた株式会社", .5, "2026-12-20"),
               item("Q4", "1012", "=消却だけ,株式会社", "buybacks", at="2026-12-15 09:00", detail={"asof": "2026-11-30", "retired": [20000, 10**7], "nothing": True}),
               item("Q5", "1009", "買い終えた株式会社", "results", at="2026-12-14 09:00", title="半期報告書-第9期", detail={"sales": [9e9, 8e9], "profit": [3e9, 2e9], "basis": "連結"}),
               item("Q6", "1009", "買い終えた株式会社", at="2026-12-14 09:00", by="E03810", filer="テスト証券株式会社", detail={"ratio": 7.2, "before": 6.1, "on": "2026-12-07"})]
    recent.sort(key=lambda i: (i["at"], i["id"]), reverse=True)
    old = [item("H1", "1001", name, at="2025-11-10 09:00", detail={"ratio": 5.1, "before": 4.0, "on": "2025-11-04"}),
           item("H2", "1001", name, at="2026-06-10 09:00", detail={"ratio": 6.2, "before": 5.1, "on": "2026-06-03"})]
    return recent, old


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if "/history/9999.json" in self.path or "/holders/98.json" in self.path:  # 読み込みの失敗(無い=404 とは別)
            return self.send_error(500)
        return super().do_GET()

    def do_POST(self):
        if self.path.endswith("/hit"):  # 計測。結果の受け取りとは別
            self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(204)
            return self.end_headers()
        self.server.result = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.send_response(204)
        self.end_headers()
        self.server.done.set()

    def log_message(self, *args):
        pass


@unittest.skipUnless(REQUIRED or (CHROME and not os.environ.get("GITHUB_ACTIONS")), "Chromeが無い、または1時間ごとの更新中")
class ScreenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert CHROME, "公開前の検査に必要なChromeが見つかりません"
        cls.temp = tempfile.TemporaryDirectory()
        site = Path(cls.temp.name)
        shutil.copytree(ROOT / "radar", site / "radar", ignore=shutil.ignore_patterns("data.json", "history", "holders", "rss", "buybacks.json", "cross.json"))
        shutil.copy(ROOT / "tests" / "radar_harness.html", site)
        recent, old = samples()
        (site / "archive/2025-11").mkdir(parents=True)
        (site / "archive/2025-11/2025-11-10.jsonl").write_text("".join(json.dumps(i) + "\n" for i in old), encoding="utf-8")
        collected = history.collect(recent, site / "archive")
        lines = {code: history.trends(rows) for code, rows in collected[0].items()}
        history.build(recent, site / "radar/history", collected=collected, lines=lines)
        holders.build(*collected, lines, site / "radar/holders")
        quotas.build(collected[0], site / "radar/buybacks.json")
        cross.build(collected[0], lines, site / "radar/cross.json")
        feeds.build(recent, collected[0], site / "radar/rss")
        (site / "radar/data.json").write_text(json.dumps({"generated_at": "2026-12-25T18:00:00+09:00", "fetched_at": "2026-12-25T18:00:00+09:00",
                                                          "errors": [], "items": recent}), encoding="utf-8")
        cls.site = site

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def drive(self, widths, least=60, flag="--force-prefers-reduced-motion"):
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(self.site)))
        server.done, server.result = threading.Event(), None
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with tempfile.TemporaryDirectory() as profile:
            url = f"http://127.0.0.1:{server.server_port}/radar_harness.html#{json.dumps(widths, separators=(',', ':'))}"
            chrome = subprocess.Popen([CHROME, "--headless=new", "--no-sandbox", "--disable-gpu", "--no-first-run", "--disable-background-networking", "--disable-component-update", flag,
                                       "--window-size=2000,900", f"--user-data-dir={profile}/p", url],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                finished = server.done.wait(90)
            finally:
                chrome.terminate()
                chrome.wait(10)
                server.shutdown()
                server.server_close()
        self.assertTrue(finished, "画面のテストが90秒で終わらない")
        self.assertGreater(len(server.result), least)
        self.assertEqual([text for ok, text in server.result if not ok], [])

    def test_aura_keeps_moving(self):
        self.drive("aura", 3, "--enable-unsafe-swiftshader")  # 画面の部品(GPU)が無い所でも、オーラを描けるようにする

    def test_phone(self):
        self.drive(WIDTHS[0])

    def test_tablet(self):
        self.drive(WIDTHS[1])

    def test_desktop(self):
        self.drive(WIDTHS[2])

    def test_every_width(self):
        self.drive("sweep", 1000)

    def test_laptop(self):
        self.drive(WIDTHS[3])


if __name__ == "__main__":
    unittest.main()
