# Pythonの例外チェーン ― raise ... from e の仕組み

## 1. はじめに

PLC通信などで発生した例外に、設備番号やデバイス番号などの情報を追加して上位の処理に伝えたい場合があります。その際に役立つのが例外チェーン（exception chaining）です。

``` python
for key, device in process_devices.items():
    try:
        result[key] = int(kv_com.read_device_u(ip_address, device))
    except Exception as e:
        raise RuntimeError(f"{key} ({device}): {e}") from e
```

結論として、`from e` は必須ではありません。しかし、元の例外を直接の原因として明示するため、意図的に例外を変換する場合には推奨されます。

## 2. コードの意味

-   `except Exception as e`：発生した通常の例外を捕捉し、例外オブジェクトを `e` に束縛する。
-   `RuntimeError(...)`：加工情報のキー、デバイス番号、元のエラーメッセージを含む新しい例外オブジェクトを生成する。
-   `raise`：新しい例外を送出する。
-   `from e`：元の例外オブジェクトを新しい例外の直接的な原因として設定する。

例えば、DM100の読み込みでタイムアウトした場合、上位には次のような情報が伝わります。

``` text
TimeoutError: timed out
    ↓ 原因として保持
RuntimeError: cycle_time (DM100): timed out
```

なお、`{e}` は通常、元の例外の文字列表現です。例外クラス名やトレースバックそのものを埋め込むわけではありません。`from e` は文字列ではなく例外オブジェクトを保持します。

## 3. from e がない場合（暗黙的な例外チェーン）

``` python
try:
    value = int("ABC")
except Exception as e:
    raise RuntimeError(f"数値変換失敗: {e}")
```

トレースバックの表示例（ファイル名・行番号は省略）：

``` text
Traceback (most recent call last):
    ...
ValueError: invalid literal for int() with base 10: 'ABC'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
    ...
RuntimeError: 数値変換失敗: invalid literal for int() with base 10: 'ABC'
```

途中の英文は「上記の例外を処理している途中で、別の例外が発生しました」という意味です。Pythonは例外処理中に別の例外が発生すると、元の例外を自動的に `__context__` に保持します。したがって、from e を省略しても元の例外情報が直ちに失われるわけではありません。

## 4. from e がある場合（明示的な例外チェーン）

``` python
try:
    value = int("ABC")
except Exception as e:
    raise RuntimeError(f"数値変換失敗: {e}") from e
```

表示例：

``` text
Traceback (most recent call last):
    ...
ValueError: invalid literal for int() with base 10: 'ABC'

The above exception was the direct cause of the following exception:

Traceback (most recent call last):
    ...
RuntimeError: 数値変換失敗: invalid literal for int() with base 10: 'ABC'
```

途中の英文は「上記の例外が、以下の例外の直接的な原因です」という意味です。意図的に例外を変換したことが明確になります。

## 5. 例外オブジェクトの属性

  属性                     意味
  ------------------------ ------------------------------------------------------
  `__context__`            例外処理中に発生した新しい例外から参照できる元の例外
  `__cause__`              明示的に指定した原因となる例外
  `__traceback__`          例外の発生箇所や呼び出し経路を表すトレースバック
  `__suppress_context__`   暗黙的なコンテキストの通常表示を抑制するか

``` python
try:
    try:
        int("ABC")
    except Exception as e:
        raise RuntimeError("数値変換失敗") from e
except Exception as e:
    print(type(e).__name__)
    print(type(e.__cause__).__name__)
    print(e.__cause__ is e.__context__)
    print(e.__suppress_context__)
```

実行結果：

``` text
RuntimeError
ValueError
True
True
```

この例では、新しい例外の `__cause__` と `__context__` は同じ元の例外を参照します。`__suppress_context__` が True でも、明示的な原因は通常のトレースバックに表示されます。

## 6. from None の意味

``` python
try:
    int("ABC")
except Exception:
    raise RuntimeError("数値変換失敗") from None
```

通常のトレースバックでは新しい RuntimeError だけが表示されます。元の例外は `__context__` に残るため、完全に消去されるわけではありません。利用者向けに内部実装の詳細を隠したい場合などに使用できますが、原因調査に必要な情報まで見えなくなる点に注意します。

## 7. raise の使い分け

  ---------------------------------------------------------------------------------------------------------
  書き方                                   動作
  ---------------------------------------- ----------------------------------------------------------------
  `raise`                                  現在処理中の例外をそのまま再送出する

  `raise RuntimeError("異常")`             新しい例外を送出する。例外処理中なら暗黙的チェーンが形成される

  `raise RuntimeError("異常") from e`      新しい例外を送出し、元の例外を直接の原因として明示する

  `raise RuntimeError("異常") from None`   新しい例外を送出し、元の例外の通常表示を抑制する
  ---------------------------------------------------------------------------------------------------------

単に元の例外を上位へ伝えるだけなら、except 内で引数なしの `raise` を使います。`raise e` は再送出した行をトレースバックに追加するため、単純な再送出では引数なしの raise が適しています。

## 8. print(e) とトレースバックの違い

``` python
import traceback

try:
    try:
        int("ABC")
    except Exception as e:
        raise RuntimeError(f"数値変換失敗: {e}") from e
except Exception as e:
    print(type(e).__name__)
    print(e)
    traceback.print_exc()
```

`print(e)` は新しい例外のメッセージだけを表示します。`type(e).__name__` は新しい例外のクラス名（RuntimeError）を表示します。これらの表示は from e の有無では変わりません。

一方、`traceback.print_exc()` は現在処理中の例外のトレースバックを、例外チェーンを含めて標準エラー出力に表示します。`logging.exception()` も except 内で詳細な例外情報をログに記録する際に利用できます。

## 9. Tkinter・PLC通信アプリでの活用

``` python
for key, device in process_devices.items():
    try:
        result[key] = int(kv_com.read_device_u(ip_address, device))
    except Exception as e:
        raise RuntimeError(f"{key} ({device}): {e}") from e
```

この設計では、読み込みや整数変換に失敗すると、その関数の処理を中断して上位に例外を伝えます。元の例外を握りつぶして処理を継続するわけではありません。ただし、広い Exception を捕捉するとプログラム自身のバグも RuntimeError に変換され得るため、詳細なトレースバックを残すことが重要です。

ThreadPoolExecutor を利用する場合、ワーカー内で発生した例外は Future に保持され、`future.result()` を呼び出した側で再送出されます。例外チェーンも保持されます。

Tkinterではバックグラウンドスレッドから直接ダイアログを表示せず、Queueなどで結果をメインスレッドに渡します。詳細な原因を調査する必要がある場合は、例外オブジェクトまたは整形済みのトレースバックも保持します。`str(e)` だけをQueueに入れると、受信側では例外チェーンをたどれません。

## 10. 今後の推奨方針

-   元の例外をそのまま伝える場合：`raise`
-   情報を追加して例外を変換する場合：`raise ... from e`
-   意図的に元の例外の通常表示を省略する場合：`raise ... from None`
-   利用者には分かりやすいメッセージを表示し、原因調査用には詳細なトレースバックを残す。

## 11. まとめ

`from e` は例外の発生に必須ではありません。暗黙的な例外チェーンでも元の例外は保持されます。しかし、意図的に例外を変換するときは、直接の原因を明示することでコードの意図が明確になり、トラブル調査にも役立ちます。

**例外を変換するときは、元の異常原因を残しながら、上位の処理に必要な情報を補強する。**

参考：Python公式ドキュメント「[例外の連鎖](https://docs.python.org/ja/3/tutorial/errors.html#exception-chaining)」
