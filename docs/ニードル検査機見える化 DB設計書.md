# ニードル検査機見える化 データベース設計書

## 1. 目的と範囲

PLCから受信した検査結果と加工情報をLot単位で永続化する。アプリ終了後も過去Lotを参照でき、将来の異常Lot管理の基盤とする。本書は実装前の設計書であり、Pythonコードの変更は行わない。

基準資料：main.py、process_info_device.json、counter_device.json、ip_address.json。

## 2. 基本仕様

| 項目 | 仕様 |
|---|---|
| DB | SQLite（Python標準sqlite3） |
| ファイル | needle_inspection.db（アプリフォルダ内） |
| テーブル | inspection_result |
| DB操作モジュール | database.py |
| 主キー | lot_no と inspect_machine_no の複合主キー |
| 保存単位 | 1検査機・1Lotにつき1行 |
| 更新方式 | UPSERT（新規INSERT、既存UPDATE） |
| 保存契機 | 1台分の正常受信ごと |
| 加工日 | TEXT、YYYY-MM-DD |
| measured_at | TEXT、YYYY-MM-DD HH:MM:SS、PCのローカル時刻 |

10秒ごとの履歴を蓄積する方式ではない。同じキーの最新スナップショットを保持する。別Lotは別行となり、旧Lotは削除しない。同じLotが再登場すれば同じ行を更新する。カウンタの加算はしない。

## 3. テーブル定義

全列 NOT NULL を基本とする。未取得値を0で代用して保存しない。SQLiteのINTEGERは符号付き64bitで、PLCの32bit符号なし値や左右合計を格納できる。品番とLotは文字列として扱い、先頭ゼロを保持する。

### 3.1 識別・加工情報・時刻（9列）

| カラム | 型 | 内容・取得元 |
|---|---|---|
| lot_no | TEXT | NC加工情報から合成、主キー1 |
| inspect_machine_no | INTEGER | machine_557 → 557、主キー2 |
| part_number | TEXT | part_number.jsonから変換した仕掛品番 |
| nc_kakoubi | TEXT | EM10000～10002を合成したNC加工日 |
| nc_machine_no | INTEGER | EM10003、NC加工号機 |
| nc_haraidashi | INTEGER | EM10004、払出し（1昼勤、2夜勤） |
| houden_kakoubi | TEXT | EM10005～10007を合成した放電加工日 |
| houden_machine_no | INTEGER | EM10008、放電号機 |
| measured_at | TEXT | 1台分の受信完了時刻（PC時刻） |

検査機Noは557、565、584、585、586、598。連続番号ではない。加工号機とは別の情報である。設備名の接頭辞 machine_ は保存しない。

### 3.2 NG項目（7列）

すべてINTEGER。左右の合算値のみ保存する。左右の個別値は受信するがDBには保存しない。合計は現行read_plc()で生成済み。

| 項目 | 左側の取得元（保存しない） | 右側の取得元（保存しない） | 保存カラム（合算値） |
|---|---|---|---|
| 全長 | zenchou_ng_left (DM422) | zenchou_ng_right (DM430) | zenchou_ng |
| 切粉 | kiriko_ng_left (DM442) | kiriko_ng_right (DM444) | kiriko_ng |
| 寸法 | sunpou_ng_left (DM424) | sunpou_ng_right (DM432) | sunpou_ng |
| 横穴 | yokoana_ng_left (DM450) | yokoana_ng_right (DM452) | yokoana_ng |
| 縦穴 | tateana_ng_left (DM428) | tateana_ng_right (DM436) | tateana_ng |
| 外観 | gaikan_ng_left (DM426) | gaikan_ng_right (DM434) | gaikan_ng |
| フレ | fure_ng_left (DM470) | fure_ng_right (DM472) | fure_ng |

### 3.3 検査数（3列）

| カラム | 型 | 内容 |
|---|---|---|
| ok_total | INTEGER | DM420、OK総数 |
| ng_total | INTEGER | DM438、NG総数 |
| inspection_total | INTEGER | ok_total + ng_total |

ng_totalはPLCから取得した値をそのまま保存する。各NG項目の合計から再計算しない（重複判定やカウンタの集計仕様が異なる可能性がある）。

### 3.4 保存項目の網羅性

PLC直接取得は加工情報10項目＋カウンタ16項目＝26項目。年月日6項目を加工日2列に合成（4列減）、左右14項目を合算7列に集約（7列減）、品番管理番号を除外（1列減）し、変換済み品番・総検査数・Lot No・検査機No・measured_atの5列を追加する。合計19列。品番管理番号は品番変換に引き続き使用するがDBには保存しない。

## 4. 日付とLot Noの生成

NC加工日と放電加工日はYYYY-MM-DD形式。放電加工年は現行コードの仕様に従いPLCの西暦下2桁に2000を加える。NC加工年については現行コードが year % 100 でLotを生成しており、PLCが2桁か4桁かは確定していない。実機仕様確認後に決定する（2桁なら2000を加え、4桁ならそのまま）。

例：NC加工日2026-12-22、NC号機900、払出し1 → lot_no = 261222-900-1。現行Lot生成規則を維持する。

DB保存用の日付はハイフン区切りとし、GUIの放電加工日表示（YYYY/MM/DD）は変更しない。実装時にはdatetime.date等で実在日を検証する。0年/月/日など無効な加工情報の場合は、誤ったキーを作らず保存を見送ってログに残す方針を提案する。具体的な異常値対応は後工程で確定する。

## 5. 主キーと更新例

| lot_no | inspect_machine_no | ng_total | measured_at |
|---|---:|---:|---|
| 261222-900-1 | 557 | 9 | 2026-12-29 10:00:00 |
| 261222-900-1 | 586 | 20 | 2026-12-29 10:00:00 |

557号機の同じLotでNGが12になれば、その行だけ更新する。586号機の行は変わらない。557号機が別Lotを受信したら新しい行を追加する。

複合主キーは両列の組み合わせの一意性を保証する。lot_no単独、inspect_machine_no単独をUNIQUEにはしない。自動採番IDは不要。Lot Noが品番を含まない現行仕様なので、同じ検査機で同じLot Noが別品番にも使われる可能性がないか、現場仕様を確認する。衝突があるなら主キーの再検討が必要。

## 6. CREATE TABLE 定義案（実装前レビュー用）

```sql
CREATE TABLE IF NOT EXISTS inspection_result (
    lot_no TEXT NOT NULL,
    inspect_machine_no INTEGER NOT NULL,
    part_number TEXT NOT NULL,
    nc_kakoubi TEXT NOT NULL,
    nc_machine_no INTEGER NOT NULL,
    nc_haraidashi INTEGER NOT NULL,
    houden_kakoubi TEXT NOT NULL,
    houden_machine_no INTEGER NOT NULL,
    zenchou_ng INTEGER NOT NULL,
    kiriko_ng INTEGER NOT NULL,
    sunpou_ng INTEGER NOT NULL,
    yokoana_ng INTEGER NOT NULL,
    tateana_ng INTEGER NOT NULL,
    gaikan_ng INTEGER NOT NULL,
    fure_ng INTEGER NOT NULL,
    ok_total INTEGER NOT NULL,
    ng_total INTEGER NOT NULL,
    inspection_total INTEGER NOT NULL,
    measured_at TEXT NOT NULL,
    PRIMARY KEY (lot_no, inspect_machine_no)
);
```

SQLiteの型指定だけでは日付の妥当性や整数の範囲を完全に保証しない。入力検証は実装時に追加する。CREATE TABLE IF NOT EXISTSは既存テーブルの列変更を行わないため、将来のスキーマ変更には移行処理が必要。

## 7. UPSERT設計

INSERT ... ON CONFLICT(lot_no, inspect_machine_no) DO UPDATE SET ... を使用する。主キー以外の全列を受信値で更新する。excluded.カラム名は今回INSERTしようとした値を表す。measured_atも毎回更新する。INSERT OR REPLACEは既存行を削除して挿入し直す挙動があるため採用しない。SQLの値はプレースホルダで渡す。トランザクションをコミットし、失敗時はロールバックする。

## 8. モジュール分割とスレッド設計

```text
main.py             GUI、監視制御、PLC受信、保存用データへの変換
kv_com.py           PLC通信（既存）
database.py         DB初期化、接続、CREATE TABLE、UPSERT、将来のSELECT
needle_inspection.db 保存先（自動生成）
settings/           既存JSON設定群
```

推奨する処理経路：

```text
PLC 6台 → ThreadPoolExecutor → receive_all（通信結果集約）
                                 ├→ DB保存（逐次、database.py）
                                 └→ result_queue → poll_queue → GUI更新
```

DB書込みはメインスレッドでは行わない。SQLiteのロック待ちでGUIが止まるのを防ぐ。PLC通信スレッド6本から同時に書くのではなく、receive_allの集約側で逐次保存する案を初期実装として推奨する。接続は使用するスレッド内で生成・終了する。DB初期化は監視開始前に実施する。各設備の受信完了時にmeasured_atを確定し、DB処理待ちの時刻やGUI描画時刻を記録しない。現行のLAST UPDATEは全体受信終了時刻なので別概念である。

DB保存失敗はPLC通信失敗と区別し、正常受信結果のGUI表示は維持する。保存失敗時の再試行や永続キューは後工程で検討する。初期案ではDB待ちが長いと次の受信周期が遅れる可能性があるため、必要なら専用DB書込みスレッドとQueueに分離する。

## 9. 保存条件と注意事項

- 通信に成功した設備だけ保存。通信失敗時や起動時のダミー0は保存しない。
- 監視停止後も進行中の正常受信は保存する案とする。
- カウンタが変わらなくてもmeasured_atは更新する。
- PLCは複数デバイスを順次読出すため、Lot切替中に異なるLotの情報が混在する可能性がある。将来はLot情報の前後照合やPLC側スナップショット等を検討する。
- 同一Lotでカウンタがリセットされた場合も最新値で上書きされる。最大値や異常発生時点の履歴を保持する要件は別途設計する。
- アラーム判定結果、閾値、異常発生履歴は今回の保存対象外。将来の異常Lot管理では別テーブル等を検討する。
- 品番変換がUNKNOWNの場合の保存可否、無効なLotの扱いは実装前に確認する。

## 10. 実装・確認の順序

1. 本設計の列名、主キー、日付仕様、保存時刻の意味を確定。
2. database.pyを作成し、DBとテーブルを初期化。
3. ダミーデータでINSERTを確認。
4. 同じ複合キーでUPDATE、異なる検査機・LotでINSERTを確認。
5. PLC受信処理へ組み込み、正常受信時だけ保存することを確認。
6. 通信異常、DB書込み失敗、再起動、Lot切替を確認。
7. 異常値対策と異常Lot管理は別工程で実施。

## 11. 確定事項と実装前の確認事項

DB名・テーブル名・モジュール名・保存先、変換済み品番の保存、measured_atのローカル時刻採用、バックグラウンドでの逐次書込みは承認済み。今回の変更で品番管理番号と左右個別値を保存対象から除外し、19列に確定した。NC加工年のPLC仕様、Lot Noの衝突可能性、無効値の保存条件は引き続き確認が必要。現時点ではアプリへの実装や実機試験は行っていない。
