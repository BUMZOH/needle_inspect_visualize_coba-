# 直噴ニードル検査機 NGカウント表示アプリ
## 異常Lot管理機能（Excel自動転記）仕様書

- 作成日：2026年12月30日
- 版：1.0
- 状態：仕様合意済み・実装前
- 対象：既存の直噴ニードル検査機 NGカウント表示アプリ

## 1. 目的

検査機6台の異常検知時に、SQLiteの `alarm_history` テーブルへの登録に加え、現場で使用するExcel帳票へ異常Lot情報を自動転記する。

作業者はExcel上で処置内容や対策内容を記録できるようにし、検査機から取得する情報の手入力を不要にする。既存のグラフ表示、異常色表示、音声通知、自動監視の仕様は維持する。

## 2. 開発方針

- 一度に1ステップずつ修正し、動作確認後に次へ進む。
- 変更箇所、変更前、変更後、変更理由を明示する。
- 既存構造を維持し、過剰なクラス化や抽象化は行わない。
- 型ヒント、ダブルクォーテーション、既存の命名方針を使用する。
- 正常系を先に完成させ、詳細な例外処理や再転記機能は後から実装する。
- 機能の区切りでGitにコミットする。
- GUIデザインは変更しない。

## 3. 使用技術

Windows、Python、Tkinter、Matplotlib、threading、ThreadPoolExecutor、queue.Queue、SQLite、pygame、JSON、KEYENCE PLC通信（kv_com）、Gitに加え、Excel操作に **xlwings** を使用する。

| ライブラリ | 起動中のExcel操作 | Excel起動 | 特徴 |
|---|---|---|---|
| xlwings | 可 | 可 | 簡潔なAPIで実装できるため採用 |
| openpyxl | 不可 | 不可 | ファイルを直接編集する用途向け |
| pywin32 | 可 | 可 | COMを直接操作できるがコードが煩雑になりやすい |

Windows版デスクトップExcelがインストールされていることを前提とする。アプリの仮想環境を有効化してから以下を実行する。

```powershell
python -m pip install xlwings
```

動作確認後、使用したバージョンをrequirements.txtに記録する。COM初期化にはpywin32のpythoncomを利用する方針とする。

## 4. 対象設備と既存仕様

対象号機：557、565、584、585、586、598。現在のテスト環境では557、586号機が通信可能であり、残り4台の通信エラーは想定内とする。

監視周期は現行設定で10秒、Queue確認周期は100ms。NG数が設定閾値以上になった場合に異常と判定する。

異常の識別キーは検査機号機、Lot No、検査項目の組み合わせとする。同一キーは再起動後も重複登録・再通知しない。現在の異常状態を示す `alarm_status` と、新規異常を示す `new_alarm` は引き続き独立させる。

## 5. Excel帳票仕様

対象ファイル：`直噴検査機不良ロット情報.xlsx`

| 項目 | 内容 |
|---|---|
| シート名 | Sheet1 |
| 見出し行 | 4行目 |
| データ開始行 | 5行目 |
| 自動転記範囲 | B～H列 |
| 作業者入力範囲 | I～N列 |
| 添付帳票の既存データ | 5行目にサンプルあり |
| 添付帳票での次回入力行 | 6行目 |

### 5.1 転記項目

| 列 | 帳票項目 | データキー | Excelへの入力例 |
|---|---|---|---|
| B | 記録日時 | detected_at | 2026/12/30 10:15:00 |
| C | 検査機号機 | inspect_machine_no | 557号機 |
| D | 品番 | part_number | 299533-3420 |
| E | ロット№ | lot_no | 261201-120-1 |
| F | 規定数超過不良モード | inspection_item | 全長 |
| G | NG数 | ng_count | 58 |
| H | 総数 | inspection_total | 2601 |

G列はF列で示す検査項目の左右合算NG数であり、全項目のNG合計ではない。H列は `ok_total + ng_total` で求めた総検査数とする。

### 5.2 作業者入力欄

I列：責任者（職制）、J列：処置内容、K列：対応期日、L列：完了日、M列：対策内容、N列：完了日。

Pythonからこれらの列に書き込まない。既存行、見出し、罫線、書式も原則変更しない。帳票の「編集不可」という表記は運用上の区分であり、Excelのシート保護を新たに設定する仕様ではない。

### 5.3 次回入力行

B列（設定上はdetected_atに対応する列）の最終データ行の次に追記する。データがなければstart_rowを使用する。書式だけ設定されたセルをデータ行とみなさない。途中の空白行を埋める方式ではない。

添付帳票には書式等を含む使用範囲がB1:N64まであるため、UsedRangeの最終行をそのまま使わない。既存データや作業者欄との衝突が疑われる場合は上書きしない。書式設定範囲を超えた場合の書式継承は今後必要に応じて検討する。

### 5.4 表示用データ変換

- detected_at：DBの日時文字列をdatetimeへ変換し、Excelの日付時刻値として入力する。表示形式は `yyyy/mm/dd hh:mm:ss` を基本とする。
- inspect_machine_no：整数557を文字列「557号機」に変換する。
- part_number、lot_no：文字列として扱い、意図しない数値・日付変換を避ける。
- inspection_item：既存のNG_ITEMSで日本語へ変換する。
- ng_count、inspection_total：数値として入力する。

| DBキー | Excel表示 |
|---|---|
| zenchou_ng | 全長 |
| kiriko_ng | 切粉 |
| sunpou_ng | 寸法 |
| yokoana_ng | 横穴 |
| tateana_ng | 縦穴 |
| gaikan_ng | 外観 |
| fure_ng | フレ |

DBの保存値自体は表示用に変更しない。

## 6. データベース仕様変更

DB名：`needle_inspection.db`。`inspection_result` は変更しない。`alarm_history` に2カラムを追加する。

| カラム | 型 | 内容 |
|---|---|---|
| inspect_machine_no | INTEGER | 検査機号機 |
| lot_no | TEXT | Lot No |
| inspection_item | TEXT | 検査項目キー |
| part_number | TEXT | 品番 |
| alarm_threshold | INTEGER | 異常判定閾値 |
| ng_count | INTEGER | 初回異常検知時の項目別NG数（追加） |
| inspection_total | INTEGER | 初回異常検知時の総検査数（追加） |
| detected_at | TEXT | 初回異常検知日時 |

全カラムNOT NULL。変更後のテーブル定義案：

```sql
CREATE TABLE IF NOT EXISTS alarm_history (
    inspect_machine_no INTEGER NOT NULL,
    lot_no TEXT NOT NULL,
    inspection_item TEXT NOT NULL,
    part_number TEXT NOT NULL,
    alarm_threshold INTEGER NOT NULL,
    ng_count INTEGER NOT NULL,
    inspection_total INTEGER NOT NULL,
    detected_at TEXT NOT NULL,
    PRIMARY KEY (inspect_machine_no, lot_no, inspection_item)
);
```

`insert_alarm_history()` のINSERT列と名前付きパラメータに2項目を追加する。既存の `ON CONFLICT (...) DO NOTHING` と `cursor.rowcount == 1` による新規登録判定は維持する。

`register_alarm_history()` のalarm_dataに以下を追加する。

```python
"ng_count": inspection_data[key],
"inspection_total": inspection_data["inspection_total"],
```

`detected_at` は既存通り `inspection_data["recorded_at"]` を使用する。PLCの追加読み出しは不要。

### 6.1 初回値の保持

閾値50の例：

| 時刻 | NG数 | 総検査数 | DB・Excelへの記録 |
|---|---:|---:|---|
| 10:00:00 | 48 | 2500 | なし |
| 10:00:10 | 52 | 2510 | 新規登録・転記 |
| 10:00:20 | 55 | 2520 | なし |
| 10:00:30 | 58 | 2530 | なし |

DBとExcelには52、2510を保持する。以降の最新値は従来通りinspection_resultに保存する。

### 6.2 DB再作成

今回はDB再作成を許容する。CREATE TABLE IF NOT EXISTSだけでは既存テーブルにカラムが追加されないため、アプリを停止し、必要な既存DBをバックアップしたうえで再作成する。dummy_data.pyの異常履歴用テストデータも新カラムに対応させる。

DB再作成により検査結果と異常記憶が失われる。Excelに既存の異常行が残っている場合は同じ異常が再転記され得るため、テスト用帳票と実運用帳票を区別する。実運用開始後は安易にDBを削除しない。

## 7. JSON設定

新規ファイル：`settings/excel_settings.json`

```json
{
    "_comment": [
        "異常Lot情報のExcel転記設定です。",
        "file_path: 転記先Excelファイルのパス",
        "sheet_name: 転記先シート名",
        "start_row: データ入力開始行",
        "columns: データ項目とExcel列の対応"
    ],
    "file_path": "直噴検査機不良ロット情報.xlsx",
    "sheet_name": "Sheet1",
    "start_row": 5,
    "columns": {
        "detected_at": "B",
        "inspect_machine_no": "C",
        "part_number": "D",
        "lot_no": "E",
        "inspection_item": "F",
        "ng_count": "G",
        "inspection_total": "H"
    }
}
```

既存のload_setting()を活用し、_commentを除外する。相対パスはアプリフォルダ（main.pyの所在）基準とし、絶対パスにも対応する。カレントディレクトリには依存しない。列対応、シート名、開始行はハードコードしない。

## 8. ファイル構成

```text
プロジェクトフォルダ/
├── main.py
├── database.py
├── excel_manager.py                  # 新規
├── kv_com.py
├── dummy_data.py
├── needle_inspection.db
├── 直噴検査機不良ロット情報.xlsx
├── settings/
│   ├── general_settings.json
│   ├── ip_address.json
│   ├── process_info_device.json
│   ├── counter_device.json
│   ├── alarm_condition.json
│   ├── part_number.json
│   └── excel_settings.json          # 新規
└── sounds/
    └── alarm01.mp3
```

| ファイル | 役割 |
|---|---|
| main.py | 設定読み込み、異常判定、DB・Excel連携、GUI |
| database.py | テーブル作成、検査結果・異常履歴登録 |
| excel_manager.py | Excel起動、対象ブック取得、入力行決定、転記、保存 |
| dummy_data.py | DB登録などの単体動作確認 |

Excel操作は関数として分離する。具体的な関数名や引数は実装ステップで決定する。

## 9. Excel起動・保存仕様

| 状態 | 処理 |
|---|---|
| Excel未起動 | Excelを起動し、対象ファイルを開く |
| Excel起動済み、対象ブック未オープン | 対象ファイルを開く |
| 対象ブックが既に開いている | そのブックを使用する |
| 新規異常の転記後 | ブックを上書き保存する |
| Pythonアプリ終了時 | Excelは開いたままにする |

アプリ起動時に対象ブックを確認する。複数Excelインスタンスも考慮し、ファイル名だけでなく正規化したフルパスで対象を識別する。対象ファイルを勝手に新規作成したり、他のブックを閉じたりしない。

転記時にも対象ブックを取得し直す。保存はブック全体に対して行われるため、作業者の未保存編集も同時に保存されることに留意する。対象ブックが途中で閉じられた場合の再オープンなど、細部は実装時に確認する。

## 10. 異常検知時の処理フロー

```text
receive_all()（バックグラウンドスレッド）
    ├── PLC6台並列通信
    ├── 共通検査データ生成
    ├── inspection_resultへUPSERT
    ├── check_alarm()
    ├── register_alarm_history()
    │     └── 異常項目ごとに処理
    │           ├── alarm_data生成
    │           ├── insert_alarm_history()
    │           ├── True（新規登録）
    │           │     ├── new_alarm = True
    │           │     └── Excelへ1行転記・保存
    │           └── False（登録済み）→ 転記しない
    └── Queueへ結果送信
              ↓
poll_queue()（メインスレッド）
    ├── alarm_statusに従ってグラフ更新
    └── new_alarmがTrueなら音声通知
```

同一設備で複数の異常項目が発生した場合は、項目ごとに1行ずつ転記する。別Lot、別設備、別検査項目は別の異常として扱う。既存のQueueメッセージ構造は維持する。

Excel転記の成否とDB新規登録の判定は区別する。Excel転記失敗によって新規異常の音声通知やGUI更新が失われないようにすることを基本とする。詳細な失敗時の制御は実装時に決定する。

## 11. スレッド構成とCOM

PLC通信は従来通りThreadPoolExecutorで並列化する。DB書き込みとExcel転記はreceive_all()側で逐次実行する。Excel専用の常駐スレッドは現段階では追加しない。

WindowsのxlwingsはCOMを利用するため、メインスレッドで取得したBook、Sheet、Range等のオブジェクトをバックグラウンドスレッドへ渡さない。

バックグラウンドスレッドでExcel操作を行う際は、同じスレッド内でCOMを初期化し、対象ブックを取得して転記・保存し、finally等でCOM初期化を解除する。スレッド間で共有するのはパス、設定辞書、検査データなどの通常のPythonデータとする。

Tkinterの操作はメインスレッドのみで実行する。Excel操作の遅延により受信処理全体が長引く可能性はあるが、既存のreceivingフラグによる重複起動防止を維持する。

## 12. 異常時の課題と今後の対策

SQLiteとExcelは別々の保存先であり、両方の更新を単一トランザクションで保証することはできない。

```text
DB登録成功 → Excel転記・保存失敗
                    ↓
次回監視ではDB登録済みのため自動再転記されない
```

現段階では正常系の完成を優先する。転記失敗は少なくともコンソールで識別できるようにし、後日logging導入時に永続的な記録を検討する。

| 課題 | 今後の検討 |
|---|---|
| DB登録成功後のExcel失敗 | DBに転記状態を持たせ、未転記を再処理する |
| Excel入力成功・保存失敗 | 再転記時の重複防止と保存状態確認 |
| セル編集中・ダイアログ表示中 | COMエラー処理、再試行 |
| 読み取り専用・ファイルロック | 状態確認と通知 |
| ファイルやシートが存在しない | 起動時の検証、エラー通知 |
| JSON設定の不正 | 必須キー、列重複、入力範囲などの検証 |
| DB再作成による重複 | DBと帳票の整合性確認 |
| Excel保存の長時間化 | 必要に応じて専用スレッド等を検討 |

転記完了フラグや自動再試行は今回の初期実装範囲外とする。現場での確実な異常管理に使用する前に、失敗時の復旧方法を整備する必要がある。

## 13. 実装ロードマップ

- [ ] STEP 1：database.pyのalarm_historyテーブル定義とINSERT処理に2カラムを追加する。
- [ ] STEP 2：main.pyのregister_alarm_history()を変更する。
- [ ] STEP 3：dummy_data.pyを更新し、DB再作成・新規登録・重複登録の動作確認を行う。
- [ ] STEP 4：Gitコミット（DB仕様変更の区切り）。
- [ ] STEP 5：xlwings導入と単体テスト（起動、既存ブック取得、入力、保存）。
- [ ] STEP 6：excel_settings.jsonを作成する。
- [ ] STEP 7：excel_manager.pyを作成する。
- [ ] STEP 8：アプリ起動時のExcel確認処理を追加する。
- [ ] STEP 9：異常履歴登録処理とExcel転記を連携する。
- [ ] STEP 10：総合動作確認を行う。
- [ ] STEP 11：Gitコミット（異常Lot管理機能の正常系完成）。

各ステップはユーザーの実装開始指示後に進める。前のステップの動作確認を終えるまで次へ進まない。

## 14. 動作確認項目

| No. | テスト内容 | 期待結果 |
|---:|---|---|
| 1 | 新規DB生成 | 追加2カラムが存在する |
| 2 | 新規異常登録 | NG数と総検査数が保存される |
| 3 | 同一キー再登録 | 初回値が維持される |
| 4 | Excel未起動でアプリ起動 | 対象帳票が開く |
| 5 | 対象帳票を開いた状態で起動 | 既存ブックを使用する |
| 6 | 閾値未満 | 転記されない |
| 7 | 閾値到達・超過 | B～H列に1行追加される |
| 8 | 同一異常継続 | 重複転記されない |
| 9 | 同一設備で2項目異常 | 2行追加される |
| 10 | 別Lot・別設備の異常 | 新規行が追加される |
| 11 | アプリ再起動後の同一異常 | 重複転記されない（DB維持時） |
| 12 | 既存行と作業者入力欄 | 内容が維持される |
| 13 | 転記後の保存確認 | Excelを開き直しても転記内容が残る |
| 14 | アプリ終了 | Excelが開いたままになる |
| 15 | 自動監視中のExcel転記 | GUI応答性、異常色、音声通知が維持される |
| 16 | 転記失敗の確認 | 失敗を識別でき、既知の制約を確認できる |

テストには帳票のコピーを使用する。実機6台での確認は通信可能な環境が整ってから実施する。

## 15. 仕様の確定範囲

本書は2026年12月30日の仕様相談で合意した内容を整理したものである。既存のmain.py、database.py、JSON設定、および添付Excel帳票を基準とする。

添付帳票のシート名、見出し行、既存サンプル行、使用範囲はファイル構造から確認済み。Excelの実際の画面表示、COM動作、保存、PLC実機通信は未検証である。具体的な関数名、起動時にExcelが開けない場合のアプリ継続可否、途中で閉じられた場合の扱い、詳細なエラー処理は実装時に相談して決定する。

本仕様書作成時点では、既存ソースコード、DB、Excel帳票を変更していない。
