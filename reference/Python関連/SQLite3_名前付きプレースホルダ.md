# Python sqlite3 における名前付きプレースホルダ

## 1. プレースホルダとは

プレースホルダとは、SQL文の中に値を後から渡すための目印です。SQL文とデータを分離し、execute() の第2引数で値を渡します。この仕組みをパラメータバインディングと呼びます。

Python標準ライブラリの sqlite3 では、代表的な方式として位置指定（`?`）と名前付き（`:名前`）があります。追加のライブラリのインストールは不要です。

## 2. 最小サンプル

以下は単独で実行できる練習用プログラムです。

```python
import sqlite3

conn = sqlite3.connect(":memory:")

conn.execute("""
    CREATE TABLE production (
        machine_no INTEGER,
        production_num INTEGER
    )
""")

# 登録するデータ
data = {
    "machine_no": 412,
    "production_num": 100
}

# 名前付きプレースホルダで登録
conn.execute("""
    INSERT INTO production (machine_no, production_num)
    VALUES (:machine_no, :production_num)
""", data)

conn.commit()

# 登録結果を確認
result = conn.execute("SELECT * FROM production").fetchall()
print(result)

conn.close()
```

実行結果：

```text
[(412, 100)]
```

`:memory:` はメモリ上にデータベースを作成する指定です。ファイルを作成せず、接続を閉じるとデータは消えます。`commit()` はトランザクションを確定する処理で、メモリ上のDBをファイルに保存する処理ではありません。`fetchall()` は検索結果をすべて取得します。標準設定では各行がタプルになり、全体はリストになります。

## 3. 名前付きプレースホルダの仕組み

```python
sql = """
    INSERT INTO production (machine_no, production_num)
    VALUES (:machine_no, :production_num)
"""
data = {"machine_no": 412, "production_num": 100}
conn.execute(sql, data)
```

| SQL文の目印 | 辞書のキー | バインドされる値 |
|---|---|---|
| `:machine_no` | `"machine_no"` | 412 |
| `:production_num` | `"production_num"` | 100 |

```text
SQL文                        Pythonの辞書
:machine_no       ←────────  "machine_no": 412
:production_num   ←────────  "production_num": 100
```

SQL文ではコロンを付け、辞書のキーにはコロンを付けません。プレースホルダを引用符で囲む必要もありません。値は単なる文字列置換ではなく、SQLのパラメータとして渡されます。

プレースホルダ名とカラム名は必ずしも同じである必要はありません。

```python
conn.execute("""
    INSERT INTO production (machine_no, production_num)
    VALUES (:machine, :count)
""", {"machine": 412, "count": 100})
```

ただし、業務アプリでは特別な理由がなければカラム名と辞書のキー名を統一すると分かりやすくなります。

## 4. 位置指定プレースホルダとの比較

位置指定方式：

```python
data = (412, 100)
conn.execute("""
    INSERT INTO production (machine_no, production_num)
    VALUES (?, ?)
""", data)
```

名前付き方式：

```python
data = {"machine_no": 412, "production_num": 100}
conn.execute("""
    INSERT INTO production (machine_no, production_num)
    VALUES (:machine_no, :production_num)
""", data)
```

位置指定方式はタプルの要素の順番で対応が決まります。例えば `(100, 412)` と間違えると、両方が整数であるためエラーにならず誤登録される可能性があります。

名前付き方式は辞書のキー名で対応が決まります。ただし、SQL側の対応関係や辞書に格納する値そのものを間違えれば、やはり誤登録は起こります。

## 5. 辞書の記述順は関係ない

```python
data = {
    "production_num": 100,
    "machine_no": 412
}
conn.execute("""
    INSERT INTO production (machine_no, production_num)
    VALUES (:machine_no, :production_num)
""", data)
```

辞書の挿入順序にかかわらず正しく対応します。ただし、INSERT文のカラム一覧とVALUES内のプレースホルダの対応は正しく記述する必要があります。

## 6. 余分なキーと不足しているキー

### 6.1 余分なキーは無視される

```python
data = {
    "machine_no": 412,
    "production_num": 100,
    "operating_time_sec": 3200,
    "alarm_count": 5
}
conn.execute("""
    INSERT INTO production (machine_no, production_num)
    VALUES (:machine_no, :production_num)
""", data)
```

SQLで使用していないキーは無視されます。PLCから取得した辞書の一部だけを登録する場合にも便利です。ただし、余分なキーの存在はエラーにならないため、入力データの検証が必要なら別途実施します。

### 6.2 必要なキーがない場合

```python
data = {"machine_no": 412}
conn.execute("""
    INSERT INTO production (machine_no, production_num)
    VALUES (:machine_no, :production_num)
""", data)
```

`production_num` が不足しているため `sqlite3.ProgrammingError` が発生します。キーが存在しないことと、値が `None` であることは異なります。`None` はSQLのNULLとしてバインドされます（制約に違反すればエラーになります）。

## 7. SELECT・UPDATE・DELETEへの応用

以下の例は、接続が開いていてproductionテーブルが作成済みであることを前提とします。

### SELECT

```python
result = conn.execute("""
    SELECT * FROM production
    WHERE machine_no = :machine_no
""", {"machine_no": 412}).fetchall()
print(result)
```

### UPDATE

```python
conn.execute("""
    UPDATE production
    SET production_num = :production_num
    WHERE machine_no = :machine_no
""", {"machine_no": 412, "production_num": 200})
conn.commit()
```

### DELETE

```python
conn.execute("""
    DELETE FROM production
    WHERE machine_no = :machine_no
""", {"machine_no": 412})
conn.commit()
```

UPDATEやDELETEではWHERE条件に一致するすべての行が対象になります。

## 8. executemany()による複数行登録

辞書のリストを渡すこともできます。

```python
data_list = [
    {"machine_no": 412, "production_num": 100},
    {"machine_no": 413, "production_num": 120},
    {"machine_no": 416, "production_num": 90},
]
conn.executemany("""
    INSERT INTO production (machine_no, production_num)
    VALUES (:machine_no, :production_num)
""", data_list)
conn.commit()
```

各辞書について同じSQL文が実行されます。複数設備のデータをまとめて登録する場合に便利です。途中でエラーが発生した場合に備え、実務ではトランザクション管理とロールバックも考慮します。

## 9. SQLインジェクション対策

避けたい例：

```python
sql = f"SELECT * FROM production WHERE machine_no = {machine_no}"
conn.execute(sql)
```

推奨する例：

```python
conn.execute("""
    SELECT * FROM production WHERE machine_no = :machine_no
""", {"machine_no": machine_no})
```

プレースホルダを使うと、値がSQLの構文として解釈されることを防げます。位置指定方式でも同じ効果があります。文字列中の引用符を自分でエスケープする必要もありません。

ただし、プレースホルダでテーブル名やカラム名などの識別子を指定することはできません。動的な識別子が必要なら、許可リストなどで安全な名前に限定します。

## 10. 比較表

| 比較項目 | 位置指定 | 名前付き |
|---|---|---|
| 表記 | `?` | `:名前` |
| Python側のデータ | タプルなど | 辞書 |
| 対応方法 | 順番 | 名前 |
| 記述量 | 少ない | やや多い |
| 項目数が多い場合 | 対応を確認しにくい | 対応を確認しやすい |
| 辞書データとの相性 | タプルへの変換が必要 | そのまま渡しやすい |
| SQLインジェクション対策 | 有効 | 有効 |

Python 3.14以降のsqlite3では、名前付きプレースホルダにシーケンス（タプルなど）を渡すとProgrammingErrorになります。名前付き方式では辞書を使用する習慣を付けましょう。

## 11. 設備データ収集アプリへの応用

```python
result = {
    "machine_no": 412,
    "date_hour": 2026122911,
    "operating_time_sec": 3200,
    "production_num": 100
}

conn.execute("""
    INSERT INTO production_result (
        machine_no,
        date_hour,
        operating_time_sec,
        production_num
    )
    VALUES (
        :machine_no,
        :date_hour,
        :operating_time_sec,
        :production_num
    )
""", result)
conn.commit()
```

この例は対応するproduction_resultテーブルが作成済みであることを前提とした説明用コードです。既存アプリに組み込む場合は実際のテーブル定義に合わせてください。

PLC通信の結果を辞書として管理していれば、値を個別に取り出してタプルを組み立てる必要がありません。複数スレッドでPLC通信を並列実行し、取得した辞書をDB書き込み担当の処理に渡す設計とも相性がよいです。ただし、名前付きプレースホルダ自体はSQLiteの同時書き込みやスレッド安全性を解決する機能ではありません。

## 12. まとめ

基本形は次の3行です。

```python
sql = "INSERT INTO production VALUES (:machine_no, :production_num)"
data = {"machine_no": 412, "production_num": 100}
conn.execute(sql, data)
```

実務ではカラム一覧も明示することを推奨します。

- SQL文には `:名前` を記述する。
- 辞書のキーにはコロンを付けない。
- 値は名前で対応し、辞書の順番は関係ない。
- 余分なキーは無視され、不足したキーはエラーになる。
- SQL文と値を分離し、文字列連結やf文字列による値の埋め込みを避ける。

**名前付きプレースホルダは、SQL文とPythonの辞書を名前によって対応させる仕組みである。**

項目数が多い設備データ収集アプリでは、可読性・保守性・誤登録防止の観点から、名前付きプレースホルダを標準方式の候補とする価値があります。

参考：Python公式ドキュメント [sqlite3](https://docs.python.org/ja/3/library/sqlite3.html)
