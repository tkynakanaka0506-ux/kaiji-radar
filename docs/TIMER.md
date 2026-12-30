# 外部タイマー(cron-job.org)の設定

GitHubの定時起動だけでは、1時間おきに動かない(前のリポジトリの実測で、予定の約2割)。そのため外から30分おきに合図を送る。
合図のたびに必要かを判断し、平日9:20〜18:10で前回から50分以上たっているときだけ更新する。

| 項目 | 入れるもの |
| --- | --- |
| Title | `kaiji-radar` |
| URL | `https://api.github.com/repos/tkynakanaka0506-ux/kaiji-radar/actions/workflows/radar.yml/dispatches` |
| 実行間隔 | 30分おき(毎時5分と35分) |
| Request method | `POST` |
| Request body | `{"ref":"main"}` |
| 失敗時の通知 | オン |

Headers

| Key | Value |
| --- | --- |
| `Authorization` | `Bearer ` の後にGitHubの鍵(間に半角の空白を1つ) |
| `Accept` | `application/vnd.github+json` |
| `Content-Type` | `application/json` |

鍵は <https://github.com/settings/personal-access-tokens> で作る。対象は`kaiji-radar`、権限は`Actions`の Read and write だけ。
鍵はcron-job.orgにだけ貼る。チャット・メール・リポジトリには貼らない。

| テスト実行の結果 | 意味 |
| --- | --- |
| 204・200 | 成功 |
| 401 | 鍵の写し間違い、期限切れ、`Bearer `の抜け |
| 403・404 | 鍵の対象に`kaiji-radar`が無い、権限が違う、URLの間違い |
| 422 | Request bodyの間違い |
