# 開示レーダー

EDINETの書類を4分類(大株主の動き・自社株買い・重要な出来事・決算の数字)で見せる静的サイト。
公開URL: https://kaiji-radar.kaiji-radar.workers.dev/

```
disclosure/edinet.py         一覧と中身(CSV)の取得・読み取り。株価は扱わない
disclosure/extract.py        文章や表から、自社株買いの金額・株数と、出来事の種類・要約を抜き出す。
                             読み方を変えたら edinet.py の READING を上げる(取り込み済みの書類も読み直す)
                             訂正書類の「いつの書類の、どこを直したか」は read_fix。CSVに無いので本文のHTML(type=1)から読む。読み方の版は FIXES
disclosure/build.py          radar/data.json の更新(直近14日分)。--due で更新が必要かを判断
disclosure/archive.py        取り込んだ書類を、消さずに disclosure/archive/年-月/日付.jsonl へ残す(1年で約20MBの見込み)。
                             会社別の推移の材料。中のファイルは手で編集・削除しない
disclosure/history.py        会社ごとの履歴 radar/history/証券コード.json を作る(会社別ページが読む)。archiveと直近の書類から、いつでも作り直せる。
                             大株主の比率は提出日ではなく比率が変わった日(detail.on)で並べ、株主は名前でなく番号(by)で追う。
                             訂正(fix.id)は元の値と置き換え、取り下げは除く
disclosure/quota.py          自社株買いの残り枠(#b)の材料 radar/buybacks.json を作る。枠は始まりの日で見分け、いちばん新しい報告だけを使う。99%以上を「買い終えた」とする。
                             新しい報告から消えた未完了の枠は出さない(残っているとは言えないため)
disclosure/cross.py          動きの重なり(#x)の材料 radar/cross.json を作る。直近60日の、大株主の買い増し・自社株買い・増益。因果や値動きは書かない。
                             証券会社・運用会社など(pro)は、会社名の表を持たずに「特例対象株券等」の様式を主に使うかどうかと、名前で見分ける
disclosure/holders.py        投資家別ページ(#i/提出者番号)の材料 radar/holders/ を作る。会社別の推移を株主の側から並べ直すだけ。
                             公開先のファイル数に上限(2万)があるので、投資家ごとのファイルは作らず、番号の下2桁で分けた100個と名前の一覧にまとめる(増やさない)
disclosure/feeds.py          新着のRSS radar/rss/ を作る(会社別=証券コード.xml、全社=all.xml、4分類)。届いたRSSは後から直せないので、
                             読めていない書類(wait)は入れない。guidは書類番号のまま変えない(変えると全員に二重に届く)。
                             作った時刻は書かない(毎時間すべてのファイルが変わるため)
disclosure/backfill.py       過去1年分の書類(4種類)をarchiveに足す(backfill.yml。手動で起動)。edinet.pyのREADINGを上げたあとに起動すると、古い読み方の書類だけを読み直す。止まっても、もう一度動かせば続きから。
                             進み具合は archive/backfill.json。radar/には書かない(1時間ごとの更新とぶつからないため)
disclosure/live.py           公開中の画面・データ・RSSを外から読んで確かめる(30分おき。結果はradar-watchの記録に残る)
disclosure/watch.py          平日の更新時間に3時間続けて届かないとき、radar.ymlがIssueを1件だけ作ってメールで知らせる
disclosure/verify.py         抜き出した値を元の書類のPDFと突き合わせる(PRで自動実行)。読み方を変えたら結果を必ず見る。
                             訂正書類はPDFに直した箇所しか載らないため、対象から外している
radar/index.html             画面(計器盤の見た目)。手で編集する。data.json を読んで表示するだけ。
                             主役は中央の計器1つ。色は水色が基本で、琥珀=注意、赤=プラス・緑=マイナス(利用者の希望。動作状態だけは緑=正常・赤=停止)
                             (分類は色で分けない)。背景は黒が主役(ごく薄い点の格子)で、光は計器の周りのオーラに集める
                             飾りの文法は2つだけ。①線と四角(.mark/.tag)=途中で切れた1pxの線、端の4pxの光る四角、英字の帯。題名と見出し
                             ②六角の板(.hex)=左右を45度に落とし、光るのは左右の<>だけ。押せるもの。角丸の箱は使わない
                             一覧と上の数字のパネルの枠だけは augmented-ui(同梱。利用者の了承済み。ほかの部品は増やさない)
                             数え上げるのは件数だけ。会社名・金額・要約は出たあと動かさない
                             会社別の画面は同じファイルの中(#c/証券コード。RSSからは #c/証券コード/書類番号 で来て、その書類を開く。この形は変えない)。お気に入りはブラウザの中(localStorage)だけに保存し、外へ送らない
                             スマホ用の指定で section や .stat を丸ごと隠さない(会社別の画面まで消える)。main> や .gauge を付けて範囲を絞る
radar/core*.webp             中央の計器・オーラの絵。design/radar_*.py で描いたもの(作り方は design/README.md)
                             オーラはCSSのぼかしで作らない(作り物に見える)。光の計算で描いた画像を使う
                             動くオーラ(breathe)は、その画像の光をWebGLで締め、明るい所が不規則に生まれて広がり消えるだけ。一定の速さで回さない(「回ってるだけ」と言われた)。もやを流さない(「湯気すぎる」と言われた)、広げすぎない(黒が主役)。使えない端末・動きを減らす設定では画像のまま、見えない間は止める
                             書体は 和文=Zen Kaku Gothic New、数字=Rajdhani、英字の札=Orbitron。太さは700まで(700は題名・見出し・会社名だけ)
                             題名は1つのロゴ塊(.title: 照準のSVG・技術ラベル・IBM Plex Sans JP 700の文字・ティールの帯・途切れた線と四角)。
                             文字をぼかして光らせない・囲わない・虹色にしない・動くのは開いたとき約0.6秒だけ。高さは固定(下の配置を動かさない)
radar/guide.html             「このサイトの見方」。手で編集する。例の会社・数字は書類で確かめてから載せ、いつ時点かを書く。すすめる・予想する言い方をしない
radar/ogp.jpg                SNSで共有されたときの画像(1200×630)。design/radar_ogp.cjs で本物の画面から作る。canonicalとogのURLは disclosure/site.py と同じにする
radar/data.json, status.json, history/, holders/, buybacks.json, cross.json, rss/  自動生成(手で編集しない)。書き込むのは radar.yml だけ
.github/workflows/radar.yml  起動の判断(plan)→取得と公開(update)、停止の見張り(watch)。cron-job.orgが30分おきに起動し、必要なときだけ更新する。
                             scheduleは予備。これだけに頼らない(前のリポジトリでは予定の約2割しか動かなかった)
wrangler.jsonc               Cloudflareで radar/ だけを公開する設定
worker.js, radar/use.js      使われ方の計測。画面・ボタンの名前と回数だけを残す(個人・端末・IPは残さない)。結果は radar/stats.html(合言葉が要る。Cloudflareの Secret の STATS_KEY。ファイルに書かない)。
                             画面から数えるときは window.tally?.('名前') と書き、worker.js の NAMES と stats.html の表にも足す(テストが照合する)。
                             wrangler.jsonc の migrations は変えない(数えた回数が消える)
disclosure/site.py           公開URL。RSSの登録先なので、広めたあとは変えない
```

テストは`tests/test_radar.py`・`tests/test_feeds.py`・`tests/test_backfill.py`と、画面を本物のChromeで動かす`tests/test_radar_browser.py`(操作の中身は`tests/radar_harness.html`)。
画面(`radar/index.html`)に機能を足したり不具合を直したりしたら、必ず`radar_harness.html`に操作の確認を足す(文字の一致だけで済ませない)。
前回読めた項目が1割を超えて消えると`build.py`の`losses`が公開を止める。わざと変えたときだけ、radar.ymlを手動で`accept`を付けて動かす。
出典(EDINET)と加工した旨の表記を消さない。

## 守ること

- Python標準ライブラリのみ。npm・フレームワーク・ビルドツールは入れない(例外は同梱のaugmented-uiだけ)
- EDINETの公式データだけを使う。株価・売買の判断・予想は載せない。断定表現を書かない。書類に無い数字を作らない
- 取得の失敗・まだ読んでいない・該当なしを区別する。失敗を空のデータとして出さない
- 状態ファイルは必ず `disclosure/statefile.py` で読み書きする(壊れていれば止める)
- バグを直したら、必ず `tests/` に回帰テストを足す。変えたら `python3 -m unittest discover -s tests` を通す
- 会社別RSSの題名(`種類｜会社名（証券コード） 要点`)・category・guid・pubDateと `status.json` の `ok_at` は、購入者の手元の「夕方のまとめ通知」が読む。形を変えると、配ったものが動かなくなる
- 外へ読みに行くときは、必ず自分の名前(User-Agent)を付ける。付けないとCloudflareに403で断られる(見張りが黙った原因)
- キーはGitHubのSecrets(`EDINET_API_KEY`)だけに置く。リポジトリやチャットに書かない
