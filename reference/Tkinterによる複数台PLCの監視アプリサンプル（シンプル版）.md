# Tkinterによる複数台PLCの監視アプリサンプル（シンプル版）

## 1. はじめに

本資料では、Tkinterの `root.after()` と `ThreadPoolExecutor` を組み合わせ、5台のPLCを周期的に監視するアプリを解説する。

本アプリは表示を主目的とし、利用者による操作は少ない。そのため、通信中の短時間のGUI停止を許容し、実装の簡潔性・可読性・保守性を優先する。監視管理専用スレッドやQueueは導入せず、PLC通信だけをマルチスレッド化する。

## 2. 要求仕様と設計上の前提

- 「監視開始」ボタンで直ちに5台のPLCの監視を開始する。
- 5台のPLCとは独立した通信処理を並行して実行する。
- 全台の通信終了後、60秒待って次回の監視を開始する。
- 「監視停止」ボタンで次回の監視予約を取り消す。再開も可能とする。
- 通信中はGUI操作や再描画が一時的に停止することを許容する。
- 実行中の通信を強制中断する機能は持たない。

本サンプルのPLC通信は疑似処理である。実機では通信関数に適切なタイムアウトを設ける必要がある。

## 3. マルチスレッドの基礎

プロセスは実行中のプログラムの単位であり、スレッドはその中で処理を実行する流れである。同一プロセスのスレッドはメモリを共有する。

シングルスレッドでは、一つの処理が終わるまで次の処理を実行できない。マルチスレッドでは、あるスレッドがネットワークの応答を待つ間に、別のスレッドが処理を進められる。

並行処理とは複数の処理を重なり合う期間に進行させることであり、並列処理とは実際に同時に処理することである。PLC通信は主にI/Oバウンド処理であり、CPU計算よりも通信応答の待ち時間が支配的なため、スレッドによる並行処理と相性がよい。通常のGIL付きCPythonでも、ソケット通信などの待機中には他のスレッドが進行できる。

### ブロッキング

ブロッキングとは、処理が完了するなどの条件を満たすまで呼び出し元の処理が先に進めない状態をいう。待機中に必ずCPUを消費し続けるわけではない。今回の `future.result()` は未完了のFutureを待つため、メインスレッドをブロッキングする。

## 4. Tkinterとroot.after()

Tkinterの `root.mainloop()` はイベントループを実行する。ボタン操作、画面の再描画、タイマーイベントなどを処理する。

```python
root.after(60000, monitor)
```

これは60,000ミリ秒経過後に `monitor` を実行できるよう予約する処理である。新しいスレッドは生成しない。関数を指定したafterはすぐに戻るが、予約された関数は通常のメインスレッド上で実行される。

したがって、afterで予約した関数の内部で通信結果を待つと、その間はイベントループが進まない。afterの待機時間中はGUI操作が可能である。

指定時刻は厳密な実行時刻ではなく、イベントループの状況により遅れることがある。

## 5. 制御方式の比較

正常時の1台分の通信を0.2秒、異常時の通信全体の所要時間を5秒と仮定する。

| 比較項目 | A: afterのみ | B: after＋Executor | C: after＋Thread＋Executor |
|---|---|---|---|
| PLC通信 | 逐次 | 並行 | 並行 |
| 正常時の全台通信時間 | 1秒 | 約0.2秒 | 約0.2秒 |
| 1台異常時の全台通信時間 | 5.8秒 | 約5秒 | 約5秒 |
| 全台異常時の全台通信時間 | 25秒 | 約5秒 | 約5秒 |
| 全台異常時のGUI停止 | 25秒 | 約5秒 | 通信待ちによる停止なし |
| 最大管理スレッド数 | 1 | 6 | 7 |
| 実装の複雑さ | 低 | 低〜中 | 中〜高 |

数値は独立した通信、5台同時投入、リトライなし、オーバーヘッド無視という条件での理論値である。共有ロックや通信ライブラリ内部の直列化があれば、同様の短縮は保証されない。

方式Bを今回の第一候補とする。GUIの完全な応答性を追求するより、用途に合った必要最小限の構成を選択する。

## 6. 全体構成

```text
メインスレッド
  root.mainloop()
      │
      ├─ 監視開始ボタン → monitor()
      │                      │
      │              ThreadPoolExecutor
      │                ├─ Worker 1 → PLC1
      │                ├─ Worker 2 → PLC2
      │                ├─ Worker 3 → PLC3
      │                ├─ Worker 4 → PLC4
      │                └─ Worker 5 → PLC5
      │                      │
      │              Future.result() で結果取得
      │              ラベル更新・Executor終了
      │                      │
      │              after(60000, monitor)
      │
      └─ 監視停止ボタン → after_cancel(after_id)
```

通信処理だけをワーカーに担当させる。GUI更新、周期管理、開始・停止制御はメインスレッドに集約する。Queue、Event、監視管理専用Threadは不要である。

## 7. サンプルコード（全文）

```python
import tkinter as tk
import time
import random

from concurrent.futures import ThreadPoolExecutor


# 設定
MONITOR_INTERVAL = 60000  # ミリ秒
PLC_LIST = [1, 2, 3, 4, 5]

# afterの予約ID
after_id = None


def read_plc(plc_no):
    """PLC通信（疑似処理）"""

    time.sleep(random.uniform(0.1, 0.3))

    value = random.randint(0, 100)

    return value


def monitor():
    """5台のPLCを並行して監視する"""

    global after_id

    with ThreadPoolExecutor(max_workers=5) as executor:

        futures = {
            plc_no: executor.submit(read_plc, plc_no)
            for plc_no in PLC_LIST
        }

        for plc_no, future in futures.items():

            try:
                value = future.result()

                plc_labels[plc_no].config(
                    text=f"PLC {plc_no}: {value}"
                )

            except Exception:
                plc_labels[plc_no].config(
                    text=f"PLC {plc_no}: 通信異常"
                )

    # 次回の監視を予約
    after_id = root.after(MONITOR_INTERVAL, monitor)


def start_monitor():
    """監視開始"""

    start_button.config(state="disabled")
    stop_button.config(state="normal")

    status_label.config(text="監視中")

    monitor()


def stop_monitor():
    """監視停止"""

    global after_id

    if after_id is not None:
        root.after_cancel(after_id)
        after_id = None

    start_button.config(state="normal")
    stop_button.config(state="disabled")

    status_label.config(text="監視停止")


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


root.mainloop()
```

## 8. 実行方法

コードを `plc_monitor_simple.py` として保存し、WindowsのPowerShellなどで実行する。

```powershell
python plc_monitor_simple.py
```

すべて標準ライブラリで構成している。通常のWindows版PythonでTkinterが利用可能なら追加のpipインストールは不要である。確認時には `MONITOR_INTERVAL = 5000` とすると5秒間隔で試験できる。

## 9. コードの詳細解説

### 9.1 設定値と予約ID

`MONITOR_INTERVAL` は通信終了から次回開始までの待機時間（ミリ秒）。`PLC_LIST` は監視対象を表す。`after_id` はTkinterが発行するタイマー予約の識別子であり、スレッドIDではない。`None` は予約なしを表す。関数内でグローバル変数に代入するため、monitorとstop_monitorでは `global after_id` を宣言している。

### 9.2 read_plc()

`time.sleep(random.uniform(0.1, 0.3))` で通信待ちを再現し、0〜100の整数を返す。この関数だけがワーカースレッドで実行される。実機ではPLCとの接続、デバイス読出し、応答の検証、切断などに置き換える。GUI操作はこの関数に含めない。

### 9.3 ThreadPoolExecutor

```python
with ThreadPoolExecutor(max_workers=5) as executor:
```

最大5本のワーカースレッドを管理するExecutorを作る。必要に応じてスレッドが生成されるため、必ず5本生成されるという意味ではない。今回の構造では毎周期Executorを作り直す。withブロックを抜ける際はshutdown(wait=True)相当の処理が行われ、実行中のタスクの完了を待ってリソースを解放する。

### 9.4 submit() と辞書内包表記

```python
futures = {
    plc_no: executor.submit(read_plc, plc_no)
    for plc_no in PLC_LIST
}
```

submitは関数と引数をExecutorに渡し、処理結果を管理するFutureを返す。通信完了を待ってから次のsubmitを実行するわけではない。

辞書内包表記を通常のfor文で書くと以下のとおりである。

```python
futures = {}
for plc_no in PLC_LIST:
    futures[plc_no] = executor.submit(read_plc, plc_no)
```

辞書のキーはPLC番号、値はFutureである。これにより、通信結果や例外がどのPLCに対応するかを簡単に判別できる。

### 9.5 Future.result()

```python
for plc_no, future in futures.items():
    value = future.result()
```

Futureは処理の完了状態、戻り値、例外を管理するオブジェクトである。result()は完了済みなら直ちに結果を返し、未完了なら完了まで待つ。ワーカーで例外が発生した場合は、その例外を呼び出し元で再送出する。

重要なのは、5台すべてをsubmitしてからresult()を呼び出している点である。結果をPLC番号順に取得しても、通信そのものは並行して進む。

例えばPLC1が5秒、PLC2〜5が0.2秒で終了する場合、最初のresult()で約5秒待つが、残り4台はすでに完了しているため結果をすぐ取得できる。合計は約5秒であり、5.8秒にはならない。

一方、次のようにsubmit直後にresult()を呼ぶと実質的に逐次処理になる。

```python
for plc_no in PLC_LIST:
    value = executor.submit(read_plc, plc_no).result()
```

as_completed()を使えば完了順に結果を取得できるが、今回の方式ではイベントループが通信完了まで戻らないため、画面への即時反映という利点は限定的である。単純な辞書のfor文で十分である。

### 9.6 例外処理とGUI更新

PLCごとにtry/exceptを設けることで、1台の通信異常が他のPLCの結果取得を妨げないようにしている。`label.config()` はメインスレッドで実行されるため、ワーカーからTkinterを直接操作する必要がない。

ただし、ラベルの設定変更と実際の画面の再描画は別である。monitor()が終了してイベントループに制御が戻ってから、通常は画面が再描画される。

サンプルでは簡潔性を優先してExceptionを捕捉している。実機では想定する通信例外を限定し、PLC番号と例外内容をログに記録することが望ましい。GUI更新時の例外まで通信異常と誤認しないよう、通信結果取得とGUI更新の例外処理を分ける方法もある。

### 9.7 監視開始・停止

start_monitor()は開始ボタンを無効化し、停止ボタンを有効化してmonitor()を直接呼ぶ。したがって初回通信は60秒後ではなく直ちに始まる。ただし初回の「監視中」表示も通信完了まで再描画されない場合がある。

stop_monitor()はafter_cancel()で次回予約を取り消す。after_cancel()はすでに実行中の関数や通信スレッドを中断する機能ではない。通信中のクリックはイベントループが再開するまで処理されない。通常のボタン操作では開始ボタンの無効化により多重予約を防ぐ。外部からstart_monitor()を直接呼び出すよう拡張する場合は、別途状態チェックが必要になる。

## 10. 時系列で理解する

```text
時刻       メインスレッド                 ワーカー
0.0秒      開始ボタン → submit 5件        5台の通信開始
0.0〜0.3秒 result()で待機                 各PLCの通信
0.3秒      結果取得・GUI設定・with終了    全通信終了
0.3秒      次回予約・イベントループ復帰
0.3〜60.3秒 GUI操作可能                   ワーカーなし
60.3秒     次回monitor()実行              新たな通信開始
```

通信時間を0.3秒とした概念例である。異常時に5秒かかれば、その間はメインスレッドが待機するが、全台が独立して通信するなら異常台数が増えても所要時間はおおむね最長の通信時間で決まる。

## 11. 監視周期の定義

本サンプルは通信終了から60秒待機する固定遅延方式である。通信に5秒かかれば開始間隔は約65秒になる。

開始間隔を約60秒にしたい場合は、monitor()の冒頭で `time.perf_counter()` を記録し、末尾で経過時間を差し引く方法がある。

```python
# monitor() の冒頭
start_time = time.perf_counter()

# 通信処理などを実行した後
elapsed_ms = (time.perf_counter() - start_time) * 1000
wait_ms = max(0, int(MONITOR_INTERVAL - elapsed_ms))
after_id = root.after(wait_ms, monitor)
```

これは変更案であり、全文コードには適用していない。処理が60秒を超える場合は待機が0となるため、連続実行を避けたい場合には最低待機時間や超過時のスキップ方針を設ける。厳密な時刻同期を保証するものではない。

## 12. 実機導入時の注意事項

- ソケット接続・送受信・再試行を含む通信全体の最大所要時間を確認する。個別のsocket timeoutが5秒でも通信全体が5秒以内とは限らない。
- `future.result(timeout=5)` は結果待ちの制限であり、実行中のワーカーを強制停止しない。with終了時にも完了を待つため、これだけではGUI停止時間を制限できない。
- 各PLCの接続を独立させる。共有ソケットやスレッドセーフでない通信オブジェクトの同時利用は避ける。
- 通信異常と正常値を明確に区別し、最終取得時刻やデータの鮮度を表示することも検討する。
- 通信中はウィンドウを閉じる操作にも即応できない。OSから応答なしと判定される可能性がある。
- GUIの監視停止ボタンは設備の非常停止や安全制御の代替ではない。

毎分5本程度のワーカーを生成・破棄するコストは通常小さいが、実際のPCで確認する。頻度が増えた場合にはExecutorの再利用も検討できる。ただし終了処理が増えるため、現段階では採用しない。

## 13. 動作確認方法

| 試験 | 方法 | 期待結果 |
|---|---|---|
| 初期状態 | アプリ起動 | 監視停止、開始のみ有効 |
| 開始 | 開始ボタン | 5台分の値を取得 |
| 周期 | 5秒設定で待機 | 通信終了後約5秒で再取得 |
| 停止 | 待機中に停止ボタン | 次回予約が取り消される |
| 再開 | 停止後に開始 | 直ちに再取得 |
| 異常 | PLC3で例外を発生 | PLC3だけ通信異常表示 |
| GUI停止 | PLC3の処理を5秒に変更 | 通信中はGUIが応答せず、終了後に復帰 |
| 全台遅延 | 全台で5秒sleep | 通信全体が約5秒で終了 |

異常試験ではread_plc()の先頭に次のコードを一時的に追加する。

```python
if plc_no == 3:
    time.sleep(5)
    raise TimeoutError("疑似通信タイムアウト")
```

この試験は実際のネットワークタイムアウトを検証するものではなく、待機と例外処理の挙動を確認するためのものである。

## 14. より高度な構成へ移行する判断基準

通信中もGUIを操作したい、通信時間が長い・予測できない、監視停止を即座に受け付けたい、別の表示更新を止めたくない、といった要求が出た場合は構成を見直す。

監視管理Thread＋Executor＋Queue＋Event方式にすれば、結果待ちをGUIから分離できる。あるいはExecutorを保持し、afterでFuture.done()を定期確認して完了した結果だけを取得する方式もある。後者は専用管理ThreadやQueueを省けるが、Futureや終了状態の管理が増える。いずれも通信自体を即時中断できるとは限らない。

## 15. まとめ — KISSを重視した設計

今回の方式は、PLC通信の並行化によって通信時間を短縮しつつ、短時間のGUI停止を許容することで構造を簡潔にしたものである。

| 機能 | 採用技術 |
|---|---|
| GUI・周期管理 | mainloop / after |
| PLC並行通信 | ThreadPoolExecutor |
| 結果取得 | Future.result() |
| GUI更新 | メインスレッドで直接更新 |
| 監視停止 | after_cancel |
| 多重起動防止 | ボタンの状態管理 |

最も高度な方式が常に最適とは限らない。要求を満たす範囲でシンプルな方式を選び、実運用で問題が発生したときに必要な機能を追加する。

**通信中の短時間のGUI停止を許容できる表示主体のアプリでは、root.after()＋ThreadPoolExecutorを第一候補とする。**

本資料は先に提示したシンプル版のコードをそのまま収録した解説書である。実機通信・GUIの実行試験は未実施であり、通信時間の数値は仮定に基づく。
