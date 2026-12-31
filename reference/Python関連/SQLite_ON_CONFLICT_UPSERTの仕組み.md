# SQLiteのON CONFLICTとUPSERTの仕組み

## 1. はじめに

設備データ収集では、同じ設備・同じLotの検査結果を繰り返し受信する。初回は新規登録し、2回目以降は最新値に更新したい。このような処理をUPSERT（UPDATEとINSERTを組み合わせた呼び方）という。

SQLiteでは、INSERT文にON CONFLICT句を追加して実現できる。SQLite 3.24.0以降で利用可能である。

## 2. 今回のアプリの保存方針

直噴ニードル検査機のアプリでは、lot_noとinspect_machine_noの組み合わせを一意にする。10秒ごとの受信履歴を蓄積するのではなく、各Lot・各検査機の最新値を保存する。

以下は説明用にカラムを減らしたテーブルである。実際のアプリの19カラム定義を置き換えるものではない。

``` sql
CREATE TABLE inspection_result (
    lot_no TEXT NOT NULL,
    inspect_machine_no INTEGER NOT NULL,
    ng_total INTEGER NOT NULL,
    measured_at TEXT NOT NULL,
    PRIMARY KEY (lot_no, inspect_machine_no)
);
```

複合主キーは2項目の組み合わせに対する制約であり、各項目が単独で一意になるわけではない。

```text
  Lot No           検査機No 登録可否  
  -------------- ---------- -------------  
  261222-900-1          557 登録可能  
  261222-900-1          586 登録可能  
  261223-900-1          557 登録可能  
  261222-900-1          557 1行目と重複  
```


## 3. 通常のINSERTではどうなるか

``` sql
INSERT INTO inspection_result
VALUES ('261222-900-1', 557, 9, '2026-12-29 08:00:00');
```

同じ主キーで再度INSERTすると、通常は一意性制約違反となる。Pythonではsqlite3.IntegrityErrorとして通知される。

## 4. UPSERTの基本構文

``` sql
INSERT INTO inspection_result (
    lot_no, inspect_machine_no, ng_total, measured_at
)
VALUES (
    :lot_no, :inspect_machine_no, :ng_total, :measured_at
)
ON CONFLICT (lot_no, inspect_machine_no)
DO UPDATE SET
    ng_total = excluded.ng_total,
    measured_at = excluded.measured_at;
```

```text
  部分                意味  
  ------------------- --------------------------  
  INSERT INTO         新規登録の対象  
  VALUES              登録候補の値  
  ON CONFLICT (...)   対象とする一意性制約  
  DO UPDATE SET       重複時に更新するカラム  
  excluded            INSERTしようとした行の値  
```


``` text
INSERTを試みる
    |
    +-- 主キーの重複なし --> 新規登録
    |
    +-- 主キーの重複あり --> 指定したカラムを更新
```

## 5. ON CONFLICTの意味

CONFLICTは衝突・競合という意味である。ここでは通信エラーやスレッド競合ではなく、一意性制約の重複を指す。

`ON CONFLICT (lot_no, inspect_machine_no)` は複合主キーに対応する。対象はPRIMARY KEYやUNIQUE制約、一意インデックスに対応している必要がある。任意のカラムを指定して検索する機能ではない。

NOT NULL、CHECK、外部キー違反などを万能に処理する構文ではない。

## 6. excludedの意味

``` sql
ng_total = excluded.ng_total
```

左辺は既存行の更新対象、右辺は今回INSERTしようとした値である。excludedはPythonの変数でも実際のテーブルでもなく、SQLiteのUPSERTで使用する特別な参照名である。

```text
  データ         ng_total measured_at
  ------------ ---------- -------------
  既存行                9 08:00:00
  INSERT候補           12 08:00:10
  更新後               12 08:00:10
```


既存値を参照する場合は `inspection_result.ng_total` と書ける。

``` sql
ng_total = inspection_result.ng_total + excluded.ng_total
```

これは加算更新である。今回のPLCは累積カウントを返すので、加算すると二重計上になる。9の次に12を受信した場合、正解は12であって21ではない。今回は代入更新を採用する。

## 7. 主キーと更新対象

DO UPDATE SETに主キーを含める必要はない。主キーで既存行を特定し、残りの17カラムを更新する。指定しなかったカラムは既存値を維持する。

measured_atも毎回更新する。今回の設計では設備ごとの受信完了日時を保存するため、値が変化しなくても受信に成功すれば時刻を更新する。DBへのコミット時刻とは区別する。

## 8. SELECTによる存在確認との比較

``` text
従来方式: SELECT --> 存在判定 --> INSERTまたはUPDATE
UPSERT:   INSERT ... ON CONFLICT ... DO UPDATE
```

従来方式では存在確認と書込みの間に別の処理がデータを変更する可能性がある（TOCTOU）。適切なトランザクション設計で対処できるが、UPSERTなら一つのSQL文で判定と書込みを行える。

ただし、UPSERTでもSQLiteの書込みロックは存在する。複数スレッドから同時に書き込めば待機やdatabase is lockedが発生し得る。今回のアプリでは通信を並列化し、DB書込みをバックグラウンドで逐次実行する方針を維持する。

## 9. DO NOTHINGとの違い

``` sql
ON CONFLICT (lot_no, inspect_machine_no) DO NOTHING
```

重複した場合は既存行を変更しない。初回登録だけを残したい場合に適する。最新の検査数を保存したい今回の用途にはDO UPDATEが適する。

INSERT OR REPLACEは別の仕組みであり、一意性制約に衝突した既存行を削除して挿入する動作を伴う。外部キーやトリガーなどへの影響も異なるため、通常のUPDATEと同じものとして扱わない。

## 10. 条件付き更新（発展）

``` sql
ON CONFLICT (lot_no, inspect_machine_no)
DO UPDATE SET
    ng_total = excluded.ng_total,
    measured_at = excluded.measured_at
WHERE excluded.measured_at >= inspection_result.measured_at;
```

古いデータが遅れて到着したときの上書きを防ぐ例である。同一の固定長日時形式・同一タイムゾーンを前提とする。秒単位で同時刻になった場合やPC時計の変更には別途考慮が必要である。現在の逐次保存設計では必須ではなく、今回は導入しない。

## 11. Pythonで実際に試す

以下はインメモリDBを使用する独立した練習コードであり、実際のneedle_inspection.dbには影響しない。

``` python
import sqlite3

conn = sqlite3.connect(":memory:")
try:
    conn.execute("""
        CREATE TABLE inspection_result (
            lot_no TEXT NOT NULL,
            inspect_machine_no INTEGER NOT NULL,
            ng_total INTEGER NOT NULL,
            measured_at TEXT NOT NULL,
            PRIMARY KEY (lot_no, inspect_machine_no)
        )
    """)

    sql = """
        INSERT INTO inspection_result (
            lot_no, inspect_machine_no, ng_total, measured_at
        ) VALUES (
            :lot_no, :inspect_machine_no, :ng_total, :measured_at
        )
        ON CONFLICT (lot_no, inspect_machine_no)
        DO UPDATE SET
            ng_total = excluded.ng_total,
            measured_at = excluded.measured_at
    """

    data = {
        "lot_no": "261222-900-1",
        "inspect_machine_no": 557,
        "ng_total": 9,
        "measured_at": "2026-12-29 08:00:00",
    }
    conn.execute(sql, data)
    conn.commit()
    print(conn.execute("SELECT * FROM inspection_result").fetchall())

    data["ng_total"] = 12
    data["measured_at"] = "2026-12-29 08:00:10"
    conn.execute(sql, data)
    conn.commit()
    print(conn.execute("SELECT * FROM inspection_result").fetchall())

    data["inspect_machine_no"] = 586
    conn.execute(sql, data)
    conn.commit()
    print(conn.execute("SELECT * FROM inspection_result ORDER BY inspect_machine_no").fetchall())
finally:
    conn.close()
```

期待結果：

``` text
[('261222-900-1', 557, 9, '2026-12-29 08:00:00')]
[('261222-900-1', 557, 12, '2026-12-29 08:00:10')]
[('261222-900-1', 557, 12, '2026-12-29 08:00:10'), ('261222-900-1', 586, 12, '2026-12-29 08:00:10')]
```

名前付きプレースホルダには辞書を渡す。SQL文字列への直接埋め込みを避け、値の型や引用符をSQLiteに処理させる。必要なキーが不足するとエラーになる。commitで保存を確定し、finallyで接続を閉じる。

## 12. 実務上の落とし穴

-   複合主キーの片方だけをON CONFLICTに指定しない（その片方に別の一意制約がない限りエラー）。
-   累積カウンタを加算しない。
-   Lot Noの生成規則や検査機Noの型を統一する。識別情報が誤っていれば別行の登録や意図しない上書きが起こる。
-   同じLot・同じ検査機でカウンタをリセットすると、最新値によって以前の値が上書きされる。履歴や再検査単位が必要なら別の設計が必要。
-   UPSERTは履歴保存ではない。異常発生時の値を永久に残したい場合は異常履歴テーブルなどを検討する。
-   CREATE TABLE IF NOT EXISTSは既存テーブルに制約を追加しない。PRAGMA table_infoなどで実際の構造を確認する。
-   DB書込みエラーとPLC通信エラーは区別する。受信成功が保存成功を意味するわけではない。
-   DO UPDATE中に別の制約違反が起きれば失敗し得る。UPSERTはすべてのエラーを回避する機能ではない。

## 13. まとめ

**ON CONFLICTは重複時の処理を指定し、excludedは新しく登録しようとした値を参照する。**

今回のアプリでは、Lot Noと検査機Noの複合主キーを使い、累積カウントを最新値に置き換える。SQL側に存在判定を任せることで、Python側の処理をシンプルにできる。

参考（公式ドキュメント）：

-   [SQLite UPSERT](https://www.sqlite.org/lang_upsert.html)
-   [Python sqlite3](https://docs.python.org/ja/3/library/sqlite3.html)

※説明用の4カラムテーブルを使用した教材であり、実際の19カラム設計や既存プログラムは変更していない。
