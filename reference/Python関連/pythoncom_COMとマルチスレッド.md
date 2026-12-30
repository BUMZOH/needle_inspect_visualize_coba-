# PythonのマルチスレッドにおけるCOMの初期化とpythoncomの活用

## 1. はじめに

Windows版Excelをxlwingsやpywin32で操作するとき、メインスレッドでは正常に動作するのに、バックグラウンドスレッドでは次のエラーが発生することがあります。

```text
CoInitialize has not been called.
```

これは添付画像で紹介されている問題です。COMを利用するスレッドで初期化が行われていないことを示します。本資料では、この問題を出発点として、COMの基礎、初期化と終了処理、業務アプリの設計まで解説します。Windows版ExcelとPython 3.13系を想定します。

## 2. COMとは何か

COMはComponent Object Modelの略で、Microsoftが提供するソフトウェアコンポーネント間の連携技術です。異なる言語で作られたプログラムから、共通のインターフェースを通してオブジェクトの機能を利用できます。

ExcelはCOM Automationを通じてApplication、Workbook、Worksheet、Rangeなどのオブジェクトを公開しています。Pythonはこれらのプロパティを取得・変更したり、メソッドを呼び出したりできます。

```text
Pythonプログラム
    ↓
xlwings（使いやすいPythonインターフェース）
    ↓
pywin32（COMオブジェクトの操作）
    ↓
Windows COM
    ↓
Excel.exe（Excelオブジェクトモデル）
```

Windows版xlwingsの通常のデスクトップExcel操作はこの仕組みを利用します。openpyxlはExcelファイル自体を読み書きするため、通常はCOM初期化を必要としません。

```python
import xlwings as xw

wb = xw.Book("sample.xlsx")
wb.sheets[0].range("A1").value = 100
```

この短いコードの背後ではExcelへのCOM呼び出しが行われています。`.api` を使う場合だけでなく、標準のxlwings操作でもCOMが関係します。

## 3. プロセスとスレッド

プロセスは実行中のプログラムの単位、スレッドはその内部で処理を実行する単位です。Pythonのthreadingで生成したスレッドは同じプロセスのメモリを共有しますが、OSが管理する実行状態やCOMの初期化状態まで共有するわけではありません。

```text
Pythonプロセス
├── メインスレッド：Tkinter、COM初期化済みの場合がある
├── PLC通信スレッド：COM不要
└── Excel転記スレッド：COM初期化が必要
```

PLC通信やSQLite操作だけを行うスレッドには、通常COM初期化は不要です。

## 4. なぜスレッドごとに初期化するのか

COMはスレッドごとにアパートメントという実行環境を管理します。COMオブジェクトへの呼び出し方法、他のスレッドとの連携などを管理するためです。

メインスレッドでCOMが初期化されても、新しく作ったスレッドにその状態は引き継がれません。pywin32のpythoncomは通常、Pythonのメインスレッドを自動的に初期化しますが、自分で生成したスレッドでは明示的な初期化が必要です。

`import pythoncom` はモジュールを読み込む操作であり、すべてのスレッドを初期化する命令ではありません。

## 5. pythoncomとは

pythoncomはpywin32に含まれるCOM関連の低レベル機能を提供するモジュールです。別のpythoncomパッケージを探してインストールする必要はありません。

```powershell
python -m pip install pywin32 xlwings
```

仮想環境を有効にした状態で実行するか、対象のPython実行ファイルを明示します。実務では検証済みバージョンをrequirements.txtに記録します。

```python
import pythoncom
```

主な関数は次のとおりです。

| 関数 | 役割 |
|---|---|
| CoInitialize() | 現在のスレッドを通常STAとして初期化する |
| CoInitializeEx(flags) | アパートメント方式を明示して初期化する |
| CoUninitialize() | 現在のスレッドの初期化を解除する |
| PumpWaitingMessages() | 現在のスレッドに待機中のWindowsメッセージを処理する |

## 6. 基本となる初期化パターン

```python
import pythoncom


def worker() -> None:
    pythoncom.CoInitialize()
    try:
        # COMを利用する処理
        pass
    finally:
        pythoncom.CoUninitialize()
```

CoInitializeは呼び出したスレッドに作用します。CoUninitializeも同じスレッドで呼び出します。finallyを使えば、Excel操作中に例外が発生しても終了処理を実行できます。初期化自体が失敗した場合にはfinallyに入らないよう、初期化をtryの外に置いています。

COMの初期化は参照カウントを持ち、正常な初期化呼び出しごとに対応する解除が必要です。ただしCoInitializeはRPC_E_CHANGED_MODEを無視する仕様があるため、既に別方式で初期化されている可能性がある環境では次章の明示的な方式がより適切です。

## 7. STAとMTA

| 方式 | 正式名称 | 概要 |
|---|---|---|
| STA | Single-Threaded Apartment | アパートメントを一つのスレッドが担当する |
| MTA | Multi-Threaded Apartment | 複数スレッドが同じMTAに所属できる |

ExcelなどのOffice AutomationではSTAを意識した設計が適しています。MTAを指定してもExcel操作が自由に並列化できるわけではありません。

新規の専用ワーカースレッドでは、次のように方式を明示することもできます。

```python
pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
try:
    # Excel操作
    pass
finally:
    pythoncom.CoUninitialize()
```

既に異なる方式で初期化されたスレッドではRPC_E_CHANGED_MODEが発生することがあります。無理に初期化方式を変更せず、専用スレッドを設けるなど設計を見直します。

STAではメッセージ処理が必要になる場合があります。特にCOMイベントの受信や長時間待機するSTAではメッセージポンプを考慮します。単純な同期的なセル転記に毎回PumpWaitingMessagesを追加する必要があるという意味ではありません。

## 8. 最小サンプル：バックグラウンドスレッドでExcelを操作する

次の例は練習用の新規ブックを作成し、値を書き込んで保存します。既存ファイルの上書きを避けるため一意な名前を使用します。

```python
import threading
from pathlib import Path
from uuid import uuid4

import pythoncom
import xlwings as xw


def write_excel() -> None:
    pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
    try:
        path = Path(__file__).resolve().parent / f"sample_{uuid4().hex}.xlsx"
        with xw.App(visible=False, add_book=False) as app:
            wb = app.books.add()
            try:
                wb.sheets[0].range("A1").value = "COM初期化成功"
                wb.save(str(path))
            finally:
                wb.close()
        print(f"保存完了: {path}")
    finally:
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    thread = threading.Thread(target=write_excel)
    thread.start()
    thread.join()
```

join()はスレッドの終了を待つ命令です。この例はコンソールでの学習用です。Tkinterのボタン処理でjoin()すると画面が停止するため、そのまま流用しないでください。またワーカースレッドの例外はjoin()だけでは呼び出し元に再送出されません。

## 9. COMオブジェクトをスレッド間で共有しない

次は避けるべき例です。

```python
# メインスレッドで取得
wb = xw.Book("sample.xlsx")


def worker() -> None:
    pythoncom.CoInitialize()
    try:
        # 別スレッドで取得したCOMオブジェクトを使用している
        wb.sheets[0].range("A1").value = 100
    finally:
        pythoncom.CoUninitialize()
```

初期化を行っていても、別のアパートメントで取得したCOMインターフェースをそのまま使えるとは限りません。Pythonの変数が共有できることと、COMオブジェクトが安全に共有できることは別です。

推奨方法は、ファイルパス、シート名、セル番地、数値、文字列などを渡し、操作するスレッド内でExcelオブジェクトを取得することです。

```text
メインスレッド → パス・セル番地・値 → Excelスレッド
                                      └─ COMオブジェクト取得・操作
```

COMにはマーシャリングという正式なインターフェース受け渡し機構もありますが、通常のExcel転記アプリでは複雑さを増やさず、スレッド内で取得する設計を推奨します。Lockを追加するだけではアパートメント間の問題は解決しません。

## 10. 起動中のExcelへ転記する

```python
from pathlib import Path

import pythoncom
import xlwings as xw


def write_cell(path: Path, sheet_name: str, address: str, value: str) -> None:
    pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
    try:
        wb = xw.Book(str(path.resolve()))
        sheet = wb.sheets[sheet_name]
        sheet.range(address).value = value
        wb.save()
        # ユーザーが利用中のブックは勝手に閉じない
    finally:
        pythoncom.CoUninitialize()
```

この例は指定ブックを取得し、必要なら開く簡易例です。複数のExcelインスタンスで同一ブックが開いている場合などには、対象インスタンスの明示が必要です。実務では読み取り専用、保存先、ファイルの存在、他のユーザーによる編集を確認してください。COMオブジェクトは初期化解除前に使用を終え、長期間保持しないようにします。厳密に寿命を分離するならExcel操作を別の内部関数にまとめ、その関数が戻ってから初期化解除する設計が便利です。

## 11. ThreadPoolExecutorの場合

```python
from concurrent.futures import ThreadPoolExecutor

import pythoncom


def excel_task() -> None:
    pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
    try:
        # このスレッド内でExcelオブジェクトを取得して操作
        pass
    finally:
        pythoncom.CoUninitialize()


with ThreadPoolExecutor(max_workers=1) as executor:
    future = executor.submit(excel_task)
    future.result()
```

ThreadPoolExecutorはスレッドを再利用します。タスクごとに初期化と解除を対応させると管理が容易です。initializerで初期化する方式もありますが、標準のExecutorには対応するスレッド終了時のfinalizer引数がないため、解除方法まで設計する必要があります。

PLC通信は複数スレッドで並列化しても、同一Excelブックへの書き込みは原則として一つの担当に集約します。max_workers=1は同じExecutor内のタスクを直列化するだけであり、別プロセスや別Executorからの操作までは防ぎません。

## 12. TkinterとQueueを組み合わせる設計

```text
PLC通信（並列）
    ↓ 検査結果
監視処理・異常判定
    ↓ Queue（通常のPythonデータ）
Excel専用スレッド（逐次転記）
    ↓ 結果通知Queue
Tkinterメインスレッド（afterで取得・表示）
```

TkinterのUI操作はメインスレッドで行います。Excelワーカーから直接Labelなどを操作しません。QueueにはxlwingsのBookやRangeではなく、辞書、タプル、文字列などを格納します。

### 専用ワーカーの構造例

```python
import queue
import threading
from pathlib import Path

import pythoncom
import xlwings as xw

jobs: queue.Queue[tuple[str, str, str] | None] = queue.Queue()
results: queue.Queue[tuple[bool, str]] = queue.Queue()


def append_record(path: str, sheet_name: str, message: str) -> None:
    wb = xw.Book(str(Path(path).resolve()))
    sheet = wb.sheets[sheet_name]
    bottom = sheet.cells.last_cell.row
    cell = sheet.range((bottom, 2))
    if cell.formula not in (None, ""):
        raise RuntimeError("基準列の最下行にデータがあります")
    last_row = cell.end("up").row
    next_row = max(last_row + 1, 5)
    sheet.range((next_row, 2)).value = message
    wb.save()


def excel_worker() -> None:
    try:
        pythoncom.CoInitializeEx(pythoncom.COINIT_APARTMENTTHREADED)
    except Exception as exc:
        results.put((False, f"COM初期化失敗: {exc}"))
        return

    try:
        while True:
            job = jobs.get()
            try:
                if job is None:
                    break
                append_record(*job)
                results.put((True, "Excel転記完了"))
            except Exception as exc:
                results.put((False, str(exc)))
            finally:
                jobs.task_done()
    finally:
        pythoncom.CoUninitialize()
```

起動時に `threading.Thread(target=excel_worker).start()` でワーカーを開始し、`jobs.put((path, "Sheet1", "異常発生"))` で依頼します。終了時は新規依頼を停止してから `jobs.put(None)` で終了を指示します。GUIではafterで終了を確認してから画面を閉じる設計が適しています。

このコードは構造を学ぶための例で、既存ブックのB列5行目以降に文字列を追記する想定です。初期化失敗時の未処理ジョブ回収、再試行、永続化、メッセージポンプが必要なイベント連携などは別途設計します。

## 13. COM初期化だけでは解決できない問題

| エラー・状況 | 主な原因と対策 |
|---|---|
| CoInitialize has not been called (0x800401F0) | 操作するスレッドで初期化する |
| RPC_E_CHANGED_MODE (0x80010106) | 初期化方式の不一致。専用スレッドを検討 |
| RPC_E_WRONG_THREAD (0x8001010E) | 不適切なスレッドからインターフェースを使用している可能性 |
| RPC_E_CALL_REJECTED (0x80010001) | Excelが操作を受け付けない状態など。状況を確認 |
| Excelが閉じられた | 古いCOMオブジェクトを破棄し、対象を再取得 |
| 保存できない | 読み取り専用、アクセス権、ファイルロックなどを確認 |

Excelがセル編集中、ダイアログ表示中、計算中などの場合には呼び出しが拒否されることがあります。初期化はExcelを常に操作可能にする命令ではありません。

一時的な失敗への再試行は回数と待機時間を制限します。書き込み後に保存だけ失敗した場合、同じ追記処理を最初から再実行すると重複する可能性があります。

## 14. 異常履歴転記への応用

設備データ収集アプリでは、SQLiteを正式な記録先とし、Excelを閲覧・報告用の出力先とする設計も有効です。

- PLC通信を並列化する。
- 異常判定後にSQLiteへ記録する。
- Excel転記は専用ワーカーへ依頼する。
- 転記結果を記録し、失敗したデータを後から再処理できるようにする。
- 号機・Lot・検査項目などの一意な識別情報を使って重複を防ぐ。

SQLiteとExcelへの書き込みは一つのトランザクションではありません。Excel保存の失敗でSQLiteの記録まで消さないようにし、必要に応じて転記済み状態を管理します。

## 15. よくある誤解

- COM初期化はExcelの起動ではない。COMを利用するためのスレッド側の準備である。
- CoUninitializeはExcelを閉じる命令ではない。自分で起動したExcelの終了管理は別に行う。
- メインスレッドで一度初期化すれば全スレッドで使えるわけではない。
- GILやLockがあってもCOMの初期化やアパートメントの規則は不要にならない。
- xlwingsのapiだけでなく標準機能でもCOMが使用される。
- COM初期化によってExcelがマルチスレッドで高速に処理できるようになるわけではない。

## 16. 練習方法

練習用Excelファイルを用意し、メインスレッドからセルに書き込む実験を行います。次に新しいthreading.Thread内でブックを取得して書き込む実験を行い、初期化の有無による違いを確認します。ライブラリの内部処理や既存の初期化状態によっては、初期化を省いた例でも必ずエラーになるとは限りません。

続いてtry/finallyを追加し、意図的に存在しないシート名を指定して例外時にも解除処理が実行されることを確認します。最後にQueueを用いて複数の転記依頼を一つのワーカーで処理します。本番のExcelファイルではなく練習用ファイルを使ってください。

## 17. 推奨開発標準

1. COMを使用する新規ワーカースレッドでは明示的に初期化する。
2. 初期化と解除を同じスレッドで対応させ、try/finallyを使用する。
3. Excelオブジェクトは操作するスレッド内で取得し、他スレッドへ渡さない。
4. 同一ブックへの転記は一つの担当に集約する。
5. TkinterのUI更新はQueueとafterを使ってメインスレッドで行う。
6. Excelの所有権を意識し、ユーザーが開いたExcelを勝手に終了しない。
7. エラーを記録し、転記失敗や重複に備える。

## 18. 参考資料

- [Microsoft: Initializing the COM Library](https://learn.microsoft.com/en-us/windows/win32/learnwin32/initializing-the-com-library)
- [Microsoft: CoInitializeEx](https://learn.microsoft.com/en-us/windows/win32/api/combaseapi/nf-combaseapi-coinitializeex)
- [Microsoft: Processes, Threads, and Apartments](https://learn.microsoft.com/en-us/windows/win32/com/processes--threads--and-apartments)
- [pywin32: pythoncom.CoInitialize](https://mhammond.github.io/pywin32/pythoncom__CoInitialize_meth.html)
- [pywin32: pythoncom.CoInitializeEx](https://mhammond.github.io/pywin32/pythoncom__CoInitializeEx_meth.html)
- [xlwings: Threading and Multiprocessing](https://docs.xlwings.org/en/stable/threading_and_multiprocessing.html)

リンク先の最新状態は今回再確認していません。コードはWindows版Excelを想定した学習用であり、実機での動作検証は行っていません。

## 19. まとめ

COMの初期化状態はプロセス全体ではなくスレッドに関係します。Excel操作を行うスレッド自身で初期化し、操作を終えたら同じスレッドで解除します。

**COMを使うスレッドで初期化し、COMオブジェクトもそのスレッドで取得・操作する。**

この原則と、Excel書き込みの直列化、Tkinterのメインスレッド限定のUI操作を組み合わせることで、保守しやすい設備データ収集アプリを構築できます。
