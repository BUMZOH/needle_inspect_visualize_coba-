# Tkinterによる複数台PLCの監視アプリサンプル（プロ仕様）

> この方式はマルチスレッドを駆使し、UIと通信処理を完全に独立させたプロ仕様である
> UIの反応が良くなる代わりにかなり複雑である
> UIの反応速度があまり問題にならない場合は別資料の「シンプル版」を推奨する

## 1. はじめに

本資料では、5台のPLCを周期的に監視するGUIアプリを題材に、PythonのマルチスレッドとTkinterのイベント駆動型処理を学ぶ。通信は疑似処理であり、実機への接続は行わない。Python標準ライブラリだけで動作する構成である。

## 2. 要求仕様

- 監視開始ボタンで直ちに初回監視を開始する。
- 5台のPLCと並行通信する。
- 全台の通信完了から60秒後に次回監視を開始する。
- 通信中もGUIを操作できる。
- 監視停止ボタンで次回以降の監視を停止する。実行中の通信は完了を待つ。
- 停止完了後に再開できる。多重起動を防止する。

## 3. マルチスレッドの基礎

### 3.1 プロセスとスレッド

プロセスは実行中のプログラムの資源管理単位であり、スレッドはその中で命令を実行する流れである。同一プロセスのスレッドはメモリを共有するが、各自の実行位置やスタックを持つ。共有メモリは便利だが、同時更新による競合に注意が必要である。

### 3.2 並行処理と並列処理

並行処理は複数の仕事を重なった期間に進めること、並列処理は同時刻に複数の仕事を実行することである。単一CPUコアでも切り替えによって並行処理は可能である。通常のGIL有効なCPythonではPythonバイトコードのCPU並列実行には制約があるが、通信待ちなどのI/O処理では別スレッドが進められる。PLC通信はI/Oバウンド処理であり、スレッドと相性がよい。

### 3.3 ブロッキング

`time.sleep()`、未完了の `Future.result()`、`Event.wait()` などは呼び出したスレッドを待機させる。待機中は通常、CPUを使って条件を繰り返し確認する必要がない。重要なのは、どのスレッドをブロッキングするかである。GUIスレッドを止めると画面描画やボタン操作が滞るが、監視管理スレッドの待機は問題ない。

### 3.4 イベント駆動とポーリング

イベント駆動は通知やタイマーなどを契機に処理する方式であり、ポーリングは周期的に状態を確認する方式である。本サンプルではGUIはイベント駆動、PLC監視とキュー確認はポーリング、停止指示を待つ `Event.wait()` は通知によって解除できる待機である。これらは排他的な概念ではなく、組み合わせて利用できる。

## 4. 全体構成

```text
メインスレッド（Tkinter）
  ├─ 監視開始 → Thread.start()
  ├─ 監視停止 → stop_event.set()
  └─ root.after(100, check_queue)
                    ↑ Queue（結果・エラー・終了通知）
監視管理スレッド ────┘
  ├─ ThreadPoolExecutor(max_workers=5)
  │    ├─ worker → PLC 1
  │    ├─ worker → PLC 2
  │    ├─ worker → PLC 3
  │    ├─ worker → PLC 4
  │    └─ worker → PLC 5
  ├─ as_completed() / Future.result()
  └─ stop_event.wait(60)
```

| 機能 | 役割 |
|---|---|
| mainloop | GUIイベントループ |
| after | GUI側のキュー確認予約 |
| Thread | 監視周期と通信結果の管理 |
| ThreadPoolExecutor | 最大5本の通信ワーカー管理 |
| Future | 個々の通信の状態・結果・例外 |
| Event | 停止指示と解除可能な待機 |
| Queue | スレッド間の安全なデータ受け渡し |

明示的に管理するスレッドは最大7本（GUI1、管理1、通信5）。ワーカーは必要に応じて生成され、プール内で再利用される。OSやライブラリ内部のスレッドはこの数に含めない。

## 5. 制御方式の比較

| 方式 | GUI応答性 | 特徴 |
|---|---|---|
| afterのみ | 通信中に停止 | 最も単純だが通信待ちに弱い |
| 管理Threadのみ | 維持 | 逐次通信なら1台の遅延が後続に影響 |
| after＋Executor | 維持可能 | Futureの完了確認や周期管理をGUI側で行う |
| after＋Thread＋Executor | 維持 | GUIと監視の責務を分離できる |

今回は最後の方式を採用する。唯一の正解ではなく、監視処理をGUIから独立させたい場合に適した設計である。

## 6. サンプルコード（全文）

ファイル名例：`plc_monitor_sample.py`。前回提示したコードをそのまま掲載する。

```python
import tkinter as tk
import threading
import queue
import time
import random

from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed


# 設定
MONITOR_INTERVAL = 60
PLC_LIST = [1, 2, 3, 4, 5]

# スレッド間の制御
stop_event = threading.Event()
q = queue.Queue()

monitor_thread = None


def read_plc(plc_no):
    """PLC通信（疑似処理）"""

    time.sleep(random.uniform(1, 3))

    value = random.randint(0, 100)

    return plc_no, value


def monitor():
    """周期的なPLC監視"""

    try:
        with ThreadPoolExecutor(max_workers=5) as executor:

            while not stop_event.is_set():

                futures = [
                    executor.submit(read_plc, plc_no)
                    for plc_no in PLC_LIST
                ]

                for future in as_completed(futures):

                    try:
                        plc_no, value = future.result()

                        q.put(("result", plc_no, value))

                    except Exception as e:
                        q.put(("error", str(e)))

                # 次回監視まで待機
                if stop_event.wait(MONITOR_INTERVAL):
                    break

    finally:
        q.put(("stopped",))


def start_monitor():
    """監視開始"""

    global monitor_thread

    # 多重起動防止
    if monitor_thread is not None:
        if monitor_thread.is_alive():
            return

    stop_event.clear()

    monitor_thread = threading.Thread(
        target=monitor,
        daemon=True,
    )

    monitor_thread.start()

    status_label.config(text="監視中")

    start_button.config(state="disabled")
    stop_button.config(state="normal")


def stop_monitor():
    """監視停止"""

    stop_event.set()

    status_label.config(text="停止処理中")

    stop_button.config(state="disabled")


def check_queue():
    """監視結果の受け取りとGUI更新"""

    for _ in range(100):

        try:
            data = q.get_nowait()

        except queue.Empty:
            break

        if data[0] == "result":

            _, plc_no, value = data

            plc_labels[plc_no].config(
                text=f"PLC {plc_no}: {value}"
            )

        elif data[0] == "error":

            print(data[1])

        elif data[0] == "stopped":

            status_label.config(text="監視停止")

    # 監視スレッドの終了を確認
    if monitor_thread is not None:
        if not monitor_thread.is_alive():
            start_button.config(state="normal")
            stop_button.config(state="disabled")

    root.after(100, check_queue)


# GUI作成
root = tk.Tk()
root.title("PLC監視アプリ")
root.geometry("400x350")

status_label = tk.Label(
    root,
    text="監視停止",
    font=("", 18),
)
status_label.pack(pady=15)

start_button = tk.Button(
    root,
    text="監視開始",
    command=start_monitor,
    width=20,
)
start_button.pack(pady=5)

stop_button = tk.Button(
    root,
    text="監視停止",
    command=stop_monitor,
    width=20,
    state="disabled",
)
stop_button.pack(pady=5)

plc_labels = {}

for plc_no in PLC_LIST:

    label = tk.Label(
        root,
        text=f"PLC {plc_no}: ---",
        font=("", 14),
    )

    label.pack(pady=3)

    plc_labels[plc_no] = label


root.after(100, check_queue)

root.mainloop()
```

## 7. 実行方法

WindowsのPowerShellで `python plc_monitor_sample.py` を実行する。Tkinterが利用できるかは `python -m tkinter` で確認できる。動作確認時は `MONITOR_INTERVAL = 5` に変更すると待ち時間を短縮できる。実機通信やGUIの実行検証は本資料作成時には行っていない。

## 8. コードの詳細解説

### 8.1 importと共有変数

`tkinter` はGUI、`threading` は管理スレッドと停止イベント、`queue` は結果転送、`time` と `random` は疑似通信に使用する。`concurrent.futures` は通信タスクを管理する。

`monitor_thread = None` はまだ監視スレッドが作成されていない状態を表す。`global monitor_thread` は関数内でモジュールの変数に新しいThreadオブジェクトを代入するために必要である。EventやQueueのメソッドを呼ぶだけならglobal宣言は不要である。

### 8.2 read_plc()：通信ワーカー

`random.uniform(1, 3)` は1〜3秒の疑似通信時間を生成する。`sleep()` で停止するのはこの関数を実行しているワーカーだけである。戻り値 `(plc_no, value)` はPLC番号と取得値をまとめたタプルである。GUIを直接操作しないことが重要である。

### 8.3 monitor()：監視管理

`with ThreadPoolExecutor(max_workers=5)` はプールの生成と終了を管理する。withを抜ける際は原則として投入済みタスクの完了を待ち、ワーカーを終了させる。プールはwhileの外側で作成するため、監視周期ごとに作り直さない。

`while not stop_event.is_set()` は停止フラグが立っていない間だけ監視を繰り返す。

```python
futures = [executor.submit(read_plc, plc_no) for plc_no in PLC_LIST]
```

`submit()` は関数と引数を登録し、結果そのものではなくFutureを返す。`read_plc(plc_no)` と書いて渡すと、その場で関数を実行してしまうので注意する。リスト内包表記は5回のsubmitをまとめて書いたものである。

### 8.4 Futureとas_completed()

Futureは未開始、実行中、完了、キャンセルなどの状態を持つ。`result()` は未完了なら待機し、成功なら戻り値を返し、失敗ならワーカー内の例外を再送出する。

通常の `for future in futures` はリストの登録順に取り出すだけであり、完了を待つ機能はない。その後の `future.result()` が待機を担当する。一方 `as_completed(futures)` は完了したFutureを順次取り出せるようにするイテレータである。完了済みのFutureを渡されるので、通常その直後のresultで通信完了を待つ必要はない。同時に完了したタスクの順番は保証されない。

例えばPLC1が5秒、PLC2が1秒なら、登録順のresultではPLC2の結果取得も5秒後になり得る。as_completedならPLC2の結果を約1秒でGUIに渡せる。どちらでも全タスクの完了時間は概ね最も遅い通信に依存する。

`try/except` は1台の失敗で他の結果取得が中断されないようにする。`finally` は監視関数から抜ける際に終了通知を送る。ただしプロセスの強制終了時まで保証するものではない。

### 8.5 Event：停止フラグと待機

| メソッド | 意味 |
|---|---|
| set() | フラグをTrueにし待機者を起こす |
| clear() | フラグをFalseに戻す |
| is_set() | 現在のフラグを確認する |
| wait(60) | Trueになるか60秒経過するまで待つ |

`wait()` はフラグがTrueならTrue、タイムアウトならFalseを返す。すでにset済みならすぐ戻る。停止指示が通信中に来ても記憶されるので、その後のwaitはすぐ解除される。sleepと異なり60秒待ち切る必要はない。

Eventは実行中の通信を強制終了する機能ではない。通信と停止指示が重なった場合、投入中または投入済みのタスクは完了する設計である。

### 8.6 start_monitor()：開始と多重起動防止

`is_alive()` はスレッドがまだ実行中か確認する。前回のスレッドが生きている間は新しい監視を開始しない。終了したThreadオブジェクトは再startできないので毎回新規生成する。前回の終了を確認してからEventをclearすることが重要である。

`target=monitor` は関数オブジェクトを渡す。`target=monitor()` はGUI側でその場で実行してしまう。

`daemon=True` は管理スレッドをデーモンスレッドにする指定だが、Executorのタスクまで即時終了させる保証はない。実運用では明示的な終了手順を設ける。

### 8.7 stop_monitor()：停止要求

ボタンのコールバックではEventをsetし、表示を停止処理中に変更するだけである。`join()` をここで呼ばないためGUIは応答を維持する。joinは対象スレッドの終了を待つブロッキング操作である。

### 8.8 Queue：結果転送

Queueは内部の同期機構によって複数スレッドから安全にput/getできる。共有リストに独自のロックを追加するより、目的に合った標準機能を利用する方が簡潔である。

| メッセージ | 意味 |
|---|---|
| `("result", plc_no, value)` | 通信成功 |
| `("error", str(e))` | 通信失敗 |
| `("stopped",)` | 管理関数の終了通知 |

1要素タプルには末尾のカンマが必要である。`_, plc_no, value = data` はタプルのアンパックであり、`_` は使用しないメッセージ種別を受け取る慣習的な変数名である。

### 8.9 check_queue()：GUI側のポーリング

`get_nowait()` はキューが空なら待機せず `queue.Empty` を送出する。`get()` をGUIで無期限に待つと画面が止まる。空かどうかを先にemptyで確認するより、取得を試みて例外を処理する方式が安全である。

`for _ in range(100)` は1回の呼び出しで最大100件を処理する上限である。空ならbreakし、残りがあれば次回に処理する。100件処理が常に短時間で終わる保証はないので、実際の更新負荷に合わせる。

`plc_labels` はPLC番号をキー、Labelオブジェクトを値とする辞書であり、対応するラベルだけを更新できる。

`root.after(100, check_queue)` は100ms後以降に関数を実行する予約であり、新しいスレッドは生成しない。関数が終了してmainloopに制御が戻ってから次のイベントが処理される。自己呼び出しのように見えるが通常の再帰ではない。処理時間や他のイベントによって実行は遅れる。

### 8.10 GUI構築

`command=start_monitor` はボタンを押したときに実行する関数の登録である。初期状態では停止ボタンを無効にする。5台分のLabelをループで作成し辞書に登録する。最後にafterで初回キュー確認を予約しmainloopを開始する。

## 9. 動作の時系列

```text
開始ボタン
  ↓ 管理Thread開始
  ↓ 5件submit
  ├─ PLC2完了 → Queue → GUI更新
  ├─ PLC4完了 → Queue → GUI更新
  └─ 残りのPLC完了 → Queue → GUI更新
  ↓ Event.wait(60)
  ↓ タイムアウトなら次の監視へ
```

待機中に停止するとEventが解除され、プールを終了し終了通知を送る。通信中に停止すると全通信の完了を待ってから終了する。停止中もキュー確認は継続する。

| 状態 | 開始ボタン | 停止ボタン |
|---|---|---|
| 停止 | 有効 | 無効 |
| 監視中 | 無効 | 有効 |
| 停止処理中 | 無効 | 無効 |

## 10. 周期の定義

本コードは通信終了から60秒待つ固定遅延方式である。通信が3秒なら開始間隔は約63秒になる。開始から60秒間隔を目指す場合は `from time import perf_counter` を追加し、各周期の開始時刻を計測する。

```python
start_time = perf_counter()
# ここで全PLCの通信と結果取得を行う
elapsed = perf_counter() - start_time
if stop_event.wait(max(0, MONITOR_INTERVAL - elapsed)):
    break
```

これはwhile内部に組み込む変更例である。通信が60秒以上かかる場合は次回を直ちに開始するため、過負荷時に周期を飛ばす方針も検討する。厳密な時刻同期やリアルタイム性は保証しない。

## 11. 動作確認項目

| 操作 | 期待結果 |
|---|---|
| 起動 | 停止表示、開始のみ有効 |
| 開始 | 5台の値が順次表示される |
| 通信中にウィンドウ操作 | GUIが応答する |
| 次回周期まで待つ | 値が再更新される |
| 待機中に停止 | 60秒待たず終了する |
| 通信中に停止 | 通信完了後に終了する |
| 停止完了後に再開 | 新しい監視スレッドが開始する |
| 1台のread_plcで例外を発生させる | 他のPLCの結果取得が継続する |

## 12. 実機導入時の注意点とサンプルの限界

- 疑似通信を実際のPLC通信関数（例：KEYENCE KV用通信モジュール）に置き換える。接続・送受信にタイムアウトを設定する。Futureの待機タイムアウトだけでは通信自体は止まらない。
- PLCごとに独立した接続を使用するなど、通信ライブラリのスレッド安全性を確認する。共有ソケットを無条件に複数ワーカーで使用しない。
- エラー通知にPLC番号を含めるには `future_to_plc = {executor.submit(read_plc, n): n for n in PLC_LIST}` のように対応表を作る。通信失敗時は古い値を正常値と誤認しないように、異常表示や最終成功時刻を設ける。
- `WM_DELETE_WINDOW` で停止要求を出し、afterでis_aliveを確認してからdestroyする正常終了処理を追加する。GUIスレッドで長時間joinしない。
- 元コードには小さな競合の余地がある。check_queueが空を確認した直後に管理スレッドが終了通知をputして終了すると、開始ボタンが先に有効化され、再開後に古い終了通知を処理する可能性がある。実運用では終了通知で状態を変更する代わりに、is_aliveがFalseになった時点で残りの通知を処理し、停止状態への遷移と開始ボタンの有効化をまとめて行うか、監視世代IDで古い通知を識別する。本文の全文コードは前回の学習用コードを保持しているため、この修正は未適用である。
- この監視は一般的な状態監視用であり、安全回路や非常停止の代替には使用しない。

## 13. まとめ

本サンプルではGUI、監視管理、PLC通信の責務を分離した。root.afterはスレッドを増やす機能ではなく、GUIスレッドでの処理予約である。Threadは監視管理を独立させ、Executorは複数PLCとの通信を並行化する。Eventは停止指示と待機、Queueは結果転送を担当する。

ブロッキングをすべて排除する必要はない。GUIをブロッキングせず、待機してもよい管理スレッドで通信完了や周期を待つことが重要である。KISSの観点からも、それぞれの機能を目的に応じて使い分け、不要な抽象化や独自同期機構を増やさないことを基本方針とする。
