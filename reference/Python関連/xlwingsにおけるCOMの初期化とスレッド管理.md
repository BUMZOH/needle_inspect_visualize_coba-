# Python・xlwingsにおけるCOMの初期化とスレッド管理

## 1. はじめに

Windows上でxlwingsを使ってExcelを操作する場合、バックグラウンドスレッドではCOMの初期化を意識する必要がある。本資料では、メインスレッドで明示的な初期化が通常不要な理由、別スレッドで必要になる理由、Excelブックの再取得との違いを整理する。

## 2. COMとは

COM（Component Object Model）は、Windowsでソフトウェアの機能を他のプログラムから利用するための仕組みである。ExcelはCOM Automationを通じてブック、シート、セルなどを外部から操作できる。Windows版xlwingsは内部でpywin32などを利用してExcelを操作する。

```text
Python → xlwings → pywin32 / COM → Excel
```

`pythoncom` はpywin32に含まれるモジュールであり、COMの初期化などを扱う。

## 3. 初期化と終了処理

```python
import pythoncom

pythoncom.CoInitialize()
try:
    # COMを利用する処理
    pass
finally:
    pythoncom.CoUninitialize()
```

| 関数 | 役割 |
|---|---|
| `CoInitialize()` | 呼び出したスレッドでCOMを利用する準備を行う |
| `CoUninitialize()` | そのスレッドで行ったCOM初期化に対応する終了処理を行う |

COMの初期化はプロセス全体ではなくスレッド単位である。初期化と終了は同じスレッドで行う。成功した初期化呼び出しには原則として対応する終了呼び出しが必要である。既に初期化済みの場合でも、同じ方式での成功した再初期化は対応する終了処理を必要とする。

`CoUninitialize()` はExcelを閉じる命令ではない。ブックの保存、閉じる操作、Excelの終了は別の処理である。

## 4. メインスレッドではなぜ不要なのか

通常のPythonアプリでは、起動時にメインスレッドで `pythoncom` が初めてインポートされる際、pywin32がCOMを自動的に初期化する。既定の方式はSTA（Single-Threaded Apartment）であり、`sys.coinit_flags` が設定されている場合はその設定が使われる。

xlwingsのインポートに伴ってpythoncomが読み込まれることもある。このため、通常は次のコードだけでExcelを操作できる。

```python
import xlwings as xw

book = xw.Book("sample.xlsx")
book.sheets[0].range("A1").value = 100
book.save()
```

これはCOMが不要という意味ではない。**必要な初期化がライブラリによって既に行われている**という意味である。自分で初期化していない分について、通常のメインスレッドのコードで独自に `CoUninitialize()` を呼ぶ必要もない。

## 5. 別スレッドではなぜ自分で初期化するのか

```text
Pythonプロセス
├── メインスレッド
│   ├── import pythoncom（通常はここで自動初期化）
│   └── Excel操作
└── threading.Threadで生成したスレッド
    ├── CoInitialize()
    ├── Excel操作
    └── CoUninitialize()
```

新しく生成したスレッドには、メインスレッドのCOM初期化状態は引き継がれない。初期化されていないスレッドでCOMを使用すると、例えば `CoInitialize has not been called` というエラーが発生することがある。

また、別スレッドで再び `import pythoncom` と書いても、通常は `sys.modules` に登録済みのモジュールが再利用されるため、初期化処理が再実行されるわけではない。

**モジュールの読み込み状態は通常同一インタープリタ内で共有されるが、COMの初期化状態はスレッド単位である。**

## 6. Excelブックを毎回取得しても初期化が必要な理由

```python
book = xw.Book(str(excel_path))
```

この処理はExcelブックを取得するものであり、COMの初期化そのものとは役割が異なる。既に開いているブックを取得する場合も、新しく開く場合も、Windows版ではCOMを利用する。

避けたい例：

```python
book = xw.Book("sample.xlsx")

def worker():
    # メインスレッドで取得したオブジェクトを別スレッドで使用
    book.sheets[0].range("A1").value = 100
```

推奨する基本形：

```python
import threading
import pythoncom
import xlwings as xw


def write_excel(path: str) -> None:
    book = xw.Book(path)
    book.sheets[0].range("A1").value = 100
    book.save()


def worker(path: str) -> None:
    pythoncom.CoInitialize()
    try:
        write_excel(path)
    finally:
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    thread = threading.Thread(target=worker, args=("sample.xlsx",))
    thread.start()
    thread.join()
```

Excel操作を別関数にすることで、正常終了時にはその関数内のローカル参照が終了処理より先に解放される構造になる。COMオブジェクトをグローバル変数やQueueに保持しないことも重要である。例外のトレースバックなどによって参照が残る場合もあるため、関数分割だけであらゆる参照の解放が保証されるわけではない。

| 対策 | 目的 |
|---|---|
| COM初期化 | 現在のスレッドでCOMを利用する準備 |
| ブックの再取得 | 別スレッドから取得済みのCOMオブジェクトを持ち込まない |
| COM終了処理 | 自分が行った初期化に対応する解放 |

## 7. 今回の直噴ニードル検査機アプリへの適用

今回のアプリでは、`receive_all()` がバックグラウンドスレッドで動作し、ThreadPoolExecutorでPLC通信を並列実行する。`register_alarm_history()` はPLC通信のワーカースレッドではなく、`receive_all()` を実行しているスレッドで呼ばれる。

```text
メインスレッド（Tkinter）
└── receive_all() のスレッド
    ├── ThreadPoolExecutor → read_plc() × 6台
    ├── SQLite登録・異常判定
    ├── register_alarm_history()
    │   └── 新規異常の場合のみExcel転記
    └── Queueへ受信完了通知
```

### 変更前

`receive_all()` の先頭で初期化し、末尾のfinallyで終了していた。この方法も、同一スレッドでExcel操作を行う限り妥当である。ただし、PLC通信や異常のない周期にも初期化が実行される。

### 変更後

`register_alarm_history()` の新規異常登録後のExcel転記部分に初期化と終了処理を移動する。

```python
# Excelへの転記
try:
    excel_data = create_excel_data(alarm_data)

    # COM初期化（別スレッドでExcelを操作するため）
    pythoncom.CoInitialize()
    try:
        excel_manager.append_alarm_data(excel_settings, excel_data)
    finally:
        pythoncom.CoUninitialize()

except Exception as e:
    print(f"Excel転記エラー: {e}", flush=True)
```

変数名は `excel_settings` に統一した例である。実際の関数の引数名も一致させること。

この構成では異常がない場合や登録済みの異常の場合にはCOMを初期化しない。複数の新規異常があれば転記ごとに初期化・終了する。通常はExcel操作に比べて小さい負荷と考えられるが、実測はしていない。

`receive_all()` のfinallyにある `result_queue.put(("done",))` は受信完了通知なので削除しない。

## 8. try / finallyを使用する理由

Excel転記中に例外が発生しても、COM初期化が成功していれば終了処理を実行するためである。初期化自体は内側のtryより前に置くことで、初期化が例外を送出した場合に対応する終了処理を誤って実行することを避ける。

| 状況 | 初期化 | 終了処理 |
|---|---|---|
| 新規異常なし | なし | なし |
| Excel用データ生成失敗 | なし | なし |
| 初期化が例外を送出 | 失敗 | なし |
| Excel転記成功 | 実行 | 実行 |
| Excel転記失敗 | 実行 | 実行 |

なお、今回の既存設計ではDBへの新規異常登録が成功した後にExcel転記する。転記に失敗しても新規異常フラグは維持されるが、DBで登録済みと判定される場合には次周期で自動再転記されない可能性がある。これはCOM初期化とは別の設計課題である。

## 9. xlwings内部での自動初期化について

xlwingsのWindows向け実装にもCOMを初期化する箇所があるため、明示的な初期化を省略しても動作する場合がある。ただし、バージョンや呼び出し経路によって異なる。今回の利用バージョンの内部実装は確認していない。

従って、COMの初期化自体は必要だが、アプリ側の明示的な呼び出しがあらゆるxlwings操作で絶対に必要とは限らない。業務アプリでは、別スレッドでの初期化を明示する方針が分かりやすい。自分の初期化と終了を対応させても、ライブラリ内部の初期化回数まで管理できるわけではない。

## 10. 補足：STAとMTA

COMにはSTAとMTA（Multi-Threaded Apartment）というスレッドモデルがある。`CoInitialize()` は通常STAで初期化する。`CoInitializeEx()` では方式を明示できる。

`CoInitialize()` は既に異なる方式で初期化されている場合の `RPC_E_CHANGED_MODE` を無視する仕様がある。そのため、初期化方式が混在する複雑な環境では `CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)` を使って不一致を検出し、成功した初期化だけを終了する方法もある。今回の通常の新規受信スレッドでは、基本形を採用する方針とする。

## 11. 今後の業務アプリ開発における基本方針

- メインスレッドではpythoncomによる通常の自動初期化を利用する。
- 自分で生成した別スレッドでCOMを利用するときは初期化・終了処理を明示する。
- 初期化と終了処理は同一スレッドで対応させる。
- Excelオブジェクトは使用するスレッドで取得し、スレッド間で共有しない。
- Queueには辞書、数値、文字列などの通常のデータを渡す。
- リソースの確保と解放は実際に使用する処理の近くに配置する。
- COM初期化はExcelへの同時書き込みを防ぐ排他制御ではない。複数スレッドから同時にExcelを編集する場合は別途設計が必要である。

## 12. まとめ

メインスレッドで明示的なCOM初期化が通常不要なのは、pythoncomが初期化を自動的に行うためである。別スレッドではその状態が引き継がれないため、原則として自分で初期化と終了処理を管理する。

Excelブックの再取得とCOM初期化は別の対策であり、どちらもマルチスレッドでのExcel操作を理解する上で重要である。

本資料は今回のコード構成と一般的なCOM・pywin32の仕様に基づく。Windows実機での動作検証および利用中のxlwings内部実装の確認は行っていない。

### 参考資料（公式ドキュメント）

- [pywin32: pythoncom.CoInitialize](https://timgolden.me.uk/pywin32-docs/pythoncom__CoInitialize_meth.html)
- [pywin32: pythoncom.CoInitializeEx](https://timgolden.me.uk/pywin32-docs/pythoncom__CoInitializeEx_meth.html)
- [Microsoft: CoInitializeEx](https://learn.microsoft.com/en-us/windows/win32/api/combaseapi/nf-combaseapi-coinitializeex)
- [xlwings: Threading and Multiprocessing](https://docs.xlwings.org/en/stable/threading_and_multiprocessing.html)
