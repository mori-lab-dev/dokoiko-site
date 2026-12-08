# 旅先ガチャ「引かれた回数ランキング」: GA4 Data API の設定手順（本人の作業・1枚）

2026-12-08。ランキングは **GA4 の `gacha_result` イベントを、ビルドのときに GA4 Data API で読んで** 作ります（新しい保存先は作りません）。
サイトはすでに結果が出るたびに GA4 へ `gacha_result`（`destination_id` と `result_source=gacha`）を送っています（同じ端末の連打は1分に1回まで）。
診断の `quiz_complete`（`destination_id`）と同じ形です。**IP・端末の情報は送っていません。**

## 本人がやること（5つ・約15分）

1. **GA4 のプロパティ ID を控える**
   GA4 → 管理（歯車）→ プロパティの詳細 → 「プロパティ ID」（数字だけ。測定 ID `G-WCJKVC2DXY` とは別物）。
2. **Google Cloud で Analytics Data API を有効にする**
   [Google Cloud コンソール](https://console.cloud.google.com/) → プロジェクトを選ぶ（なければ新規。名前は任意）→
   「API とサービス」→「ライブラリ」→「Google Analytics Data API」→「有効にする」。
3. **サービスアカウントを作る**
   「IAM と管理」→「サービスアカウント」→「作成」（名前例: `dokoiko-ga4-reader`・ロールは付けない）→ 作成後、
   そのアカウントの「キー」→「鍵を追加」→「新しい鍵」→ JSON → ダウンロード。
   サービスアカウントのメールアドレス（`…@…iam.gserviceaccount.com`）を控える。
4. **GA4 にサービスアカウントを「閲覧者」で追加する**
   GA4 → 管理 → プロパティのアクセス管理 →「＋」→ ユーザーを追加 → 手順3のメールアドレス → ロール「閲覧者」。
5. **鍵とプロパティ ID を置く（リポジトリには入れない）**
   JSON のキーを `~/.private/ga4_reader.json`（権限 600）に、プロパティ ID を `~/.private/ga4_property_id.txt` に置く。
   置いたら、Claude Code に「GA4 の設定が済んだ」と伝える。

## 設定が済んだあとに作る物（まだ作らない）

- ビルド（prebuild）で、直近30日の `gacha_result` を `destination_id` ごとに集計し、上位10件を `src/data/gachaRanking.json` に書く
  （Data API の `runReport`・ディメンション `customEvent:destination_id`・指標 `eventCount`・イベント名フィルタ `gacha_result`）。
- 直近30日の合計が **100 回未満なら出さない**（結果画面の下に10件・トップに上位3件。いずれも非表示）。
- 集計は静的サイトのビルド時だけ（1日1回のビルド）。鍵はビルドする Mac だけに置き、公開物には入れない。

## 先に GA4 側でやっておくこと（ランキングを出すために必要）

- **カスタムディメンション `destination_id`（イベントスコープ）を登録する**
  GA4 → 管理 → カスタム定義 → カスタムディメンション → 作成 → 名前「destination_id」・スコープ「イベント」・イベントパラメータ「destination_id」。
  登録しないと Data API から `customEvent:destination_id` で読めません。登録後に溜まった分から集計できます（遡りません）。
  診断の `quiz_complete` と共用なので、すでに登録済みなら不要です。
- `result_source` も同様に登録しておくと、診断（`quiz_complete`）とガチャ（`gacha_result`）を分けて数えられます（任意）。

## 注意

- GA4 の値は、遅延（最大 24〜48 時間）と、広告ブロック・同意の拒否による欠けがあります。順位は「目安」の扱いです。
- 鍵（JSON）は **誰にも渡さない・チャットに貼らない・リポジトリに入れない**。漏れたときは Cloud コンソールで鍵を削除して作り直す。
