# Tkinterとグローバルホットキーの連携 — プログラム解説書

対象ファイル：`08_tkinter_global_hotkey.py`

## 1. 目的と動作仕様

Windows上で、Tkinterアプリが非アクティブまたは最小化されていても、F12キーを検知し、Entryに「アラーム停止」と表示する。現場の異常通知アプリへの応用を想定した検証用プログラムである。

通常のTkinterのキーイベント（`root.bind("<F12>", ...)`）はアプリにキーボードフォーカスがある場合に利用する。一方、keyboardライブラリはOSのキーボードイベントを監視するため、別のアプリを操作していても検知できる。

今回のユーザー環境では動作成功が報告されている。ただし、全条件での長時間試験を実施したという意味ではない。また、実際のアラーム停止やPLC制御は行わず、文字列の表示のみを行う。

## 2. 実行環境

- Windows、Python、Tkinter（通常のWindows版Pythonに付属）
- 外部ライブラリ：keyboard
- 標準ライブラリ：queue

仮想環境を使用する場合は、プロジェクトのディレクトリで以下を実行する。

```bat
.venv\Scripts\python.exe -m pip install keyboard
.venv\Scripts\python.exe 08_tkinter_global_hotkey.py
```

## 3. プログラム全文

添付されたソースコードを変更せず掲載する。

```python
import tkinter as tk
from tkinter import ttk
import keyboard
import queue


def main():
    root = tk.Tk()
    root.title("グローバルホットキーテスト")
    root.geometry("400x150")

    # スレッド間のデータ受け渡し用
    message_queue = queue.Queue()

    # ウィジェット作成
    ent_message = ttk.Entry(root, font=("Yu Gothic UI", 14))
    ent_message.pack(padx=20, pady=30, fill=tk.X)

    # F12キーが押されたときの処理
    def stop_alarm():
        message_queue.put("アラーム停止")

    # キューの定期確認
    def check_queue():
        while not message_queue.empty():
            message = message_queue.get_nowait()

            ent_message.delete(0, tk.END)
            ent_message.insert(0, message)

        root.after(100, check_queue)

    # アプリ終了処理
    def on_close():
        keyboard.remove_hotkey(hotkey)
        root.destroy()

    # グローバルホットキー登録
    hotkey = keyboard.add_hotkey("f12", stop_alarm)

    # キューの定期確認開始
    root.after(100, check_queue)

    # ウィンドウ終了イベント登録
    root.protocol("WM_DELETE_WINDOW", on_close)

    root.mainloop()


if __name__ == "__main__":
    main()
```

## 4. 全体の仕組み

```text
キーボードでF12を押す
        |
        v
keyboard側の別スレッド
  stop_alarm()
  message_queue.put("アラーム停止")
        |
        v
  Queue（共有の受け渡し場所）
        |
        v
Tkinterのメインスレッド
  check_queue()（約100msごと）
  message_queue.get_nowait()
        |
        v
  Entryの文字列を更新
```

ポイントは、キーの検知と画面の更新を別々のスレッドに担当させることである。keyboard側は通知を渡すだけで、Tkinterのウィジェットを直接操作しない。

## 5. import処理

| モジュール | 役割 |
| --- | --- |
| `tkinter` | ウィンドウ生成、イベントループ |
| `ttk` | Entryなどのテーマ付きウィジェット |
| `keyboard` | グローバルホットキーの検知 |
| `queue` | スレッド間の安全なデータ受け渡し |

## 6. main関数とウィンドウの作成

```python
root = tk.Tk()
root.title("グローバルホットキーテスト")
root.geometry("400x150")
```

`tk.Tk()` はメインウィンドウを生成する。`title()` はタイトル、`geometry()` は初期サイズ（幅400、高さ150ピクセル）を指定する。

```python
ent_message = ttk.Entry(root, font=("Yu Gothic UI", 14))
ent_message.pack(padx=20, pady=30, fill=tk.X)
```

Entryは1行の文字列を入力・表示するウィジェットである。親はroot、フォントはYu Gothic UIの14ポイント。`padx` と `pady` は外側の余白、`fill=tk.X` は横方向に利用可能な幅まで広げる指定である。

## 7. スレッドとQueue

スレッドとは、同一プロセス内で独立して処理を進める実行単位である。今回、Tkinterのイベントループとkeyboardのホットキーコールバックは異なるスレッドで動作する。

Tkinterの操作を別スレッドから直接行うと、イベントループの状態や終了タイミングによって例外や待ち状態が発生する可能性がある。環境によっては動作する場合もあるが、画面操作をメインスレッドに集約する方が安全である。

```python
message_queue = queue.Queue()
```

Queueは複数スレッドから安全にデータを受け渡すための標準ライブラリの仕組みである。FIFO（First In, First Out：先入れ先出し）で、先に登録されたデータから取り出す。

```text
put("A") → put("B") → put("C")

取り出し順：A → B → C
```

| メソッド | 意味 |
| --- | --- |
| `put(value)` | データを追加する |
| `empty()` | 空かどうかを確認する |
| `get_nowait()` | 待機せずデータを取り出す |

`get_nowait()` は空の場合に `queue.Empty` を発生させる。今回の構成では取り出し側がメインスレッドだけなので、空でないことを確認してから取り出す方法で問題になりにくい。複数の取り出し側を追加する場合は、`queue.Empty` を捕捉する方式が適切である。

## 8. F12キーが押されたときの処理

```python
def stop_alarm():
    message_queue.put("アラーム停止")
```

この関数はkeyboard側から呼び出されるコールバック関数である。コールバックとは、イベントが発生した際にライブラリから呼び出される関数のこと。

ここでは文字列をQueueに追加するだけで、Entryを更新しない。短時間で処理を終えられ、画面更新の責任をTkinter側に任せられる。

```python
hotkey = keyboard.add_hotkey("f12", stop_alarm)
```

第1引数は検知するキー、第2引数は呼び出す関数である。`stop_alarm()` ではなく `stop_alarm` と記述することで、関数をその場で実行せず登録する。戻り値の `hotkey` は後で登録を解除するために保持する。

## 9. Queueの定期確認とEntry更新

```python
def check_queue():
    while not message_queue.empty():
        message = message_queue.get_nowait()

        ent_message.delete(0, tk.END)
        ent_message.insert(0, message)

    root.after(100, check_queue)
```

処理順序は以下のとおり。

1. Queueにデータが存在するか確認する。
2. データを1件取り出す。
3. Entryの先頭（0）から末尾（`tk.END`）までを削除する。
4. 先頭位置に新しい文字列を挿入する。
5. Queueが空になるまで繰り返す。
6. 次回の確認を100ms後に予約する。

`while` を使用することで、確認の間にF12が複数回押された場合も、蓄積された通知を順番に処理できる。ただし同じ文字列で上書きするため、表示だけでは押下回数を判別できない。

## 10. after()の詳しい仕組み

```python
root.after(100, check_queue)
```

`after()` は指定時間が経過した後に、Tkinterのイベントループで関数を実行するよう予約するメソッドである。100の単位はミリ秒で、0.1秒に相当する。

```text
起動時に予約
    ↓ 約100ms
check_queue() → 次回を予約 → 関数終了
    ↓ 約100ms
check_queue() → 次回を予約 → 関数終了
    ↓
繰り返し
```

`after()` 自体は繰り返しタイマーではない。関数の最後で次回の実行を予約しているため定期処理になる。直接自分自身を呼び出す再帰処理ではなく、呼び出しスタックが積み重なることもない。

`time.sleep(0.1)` をメインスレッドで繰り返す方法とは異なり、待ち時間中にもウィンドウ操作や描画ができる。

100msは厳密な実行周期ではない。メインスレッドが別の処理で忙しい場合は実行が遅れる。通常の軽い処理では通知から表示までおおむね0〜100ms程度に処理時間が加わる。

## 11. 最小化中でも動作する理由

最小化はウィンドウを画面上に表示しない状態にする操作であり、通常はPythonプロセスやTkinterのイベントループを停止しない。

keyboardはアプリのフォーカスとは独立してキーを監視し、Tkinterは最小化中もQueueを確認する。したがって、ウィンドウを復元したときには更新されたEntryの内容を確認できる。今回のコードはウィンドウを自動復元したり、別アプリに文字を入力したりするものではない。

## 12. アプリ終了処理

```python
def on_close():
    keyboard.remove_hotkey(hotkey)
    root.destroy()

root.protocol("WM_DELETE_WINDOW", on_close)
```

`WM_DELETE_WINDOW` はウィンドウの閉じる操作に対応するイベントである。通常の閉じる処理を `on_close()` に置き換える。

まず登録したホットキーを解除し、その後ウィンドウを破棄する。`root.destroy()` により通常は `mainloop()` が終了し、main関数も終了する。ホットキー解除はkeyboardの全内部スレッドを明示的に停止する操作とは異なる。今回のコードは通常のウィンドウ終了を対象としており、異常終了時の例外処理までは実装していない。

## 13. mainloop()と起動順序

`root.mainloop()` はウィンドウの描画、操作イベント、afterで予約された処理を実行するイベントループである。元のコンソール版にあった `keyboard.wait()` は不要となる。追加すると配置によってはGUIの開始や終了を妨げる。

起動順序：ウィンドウ生成 → Queue生成 → Entry生成 → 各関数の定義 → ホットキー登録 → 定期確認予約 → 終了イベント登録 → mainloop開始。

```python
if __name__ == "__main__":
    main()
```

ファイルを直接実行した場合のみmainを呼び出す。他のファイルからimportしただけではウィンドウを起動しない。

各コールバックはmainの内部関数として定義されているため、外側のmainにあるQueueやEntryを参照できる。これをクロージャの仕組みという。`on_close()` の定義時点でhotkeyがまだ代入されていなくても、通常は登録後に呼び出されるため問題ない。

## 14. 動作確認手順

- [ ] 起動直後にEntryが空であることを確認する。
- [ ] アクティブな状態でF12を押し、表示を確認する。
- [ ] Entryを空にしてから別アプリをアクティブにし、F12を押す。
- [ ] Entryを空にして最小化し、F12を押してから復元する。
- [ ] F12を連打・長押しして異常終了しないか確認する。
- [ ] 閉じるボタンで終了し、Pythonプロセスが残っていないか確認する。
- [ ] 再起動を繰り返しても正常に検知できるか確認する。

同じ文字列が残っていると新たな検知に成功したか分からないため、各試験前にEntryを空にする。

## 15. 実用化時の注意点

今回のF12登録では `suppress` を指定していないため、通常は他のアプリにもF12が伝わる。Excelの名前を付けて保存やブラウザの開発者ツールなどと競合する可能性がある。専用USBキーボードでF13〜F24を設定できる場合は、競合の少ないキーとして検討する。

Windowsでは `keyboard.add_hotkey("f12", stop_alarm, suppress=True)` により通常のキー入力を抑制する設定も可能だが、他アプリへの影響があるため今回のコードには採用していない。

グローバルホットキーはOSの状態、権限、他のフック、リモート接続などの影響を受ける可能性がある。画面ロック中やセキュアデスクトップでの検知を保証するものではない。実際の現場PCで長時間試験を行うことが望ましい。

また、長押しや連打により通知が複数発生する可能性がある。実際のアラーム停止処理を追加する際には、重複実行しても問題がない設計や必要に応じた連打対策を検討する。時間のかかるPLC通信などをメインスレッドで実行すると画面更新が止まるため、別途処理方法を検討する。人の安全に関わる非常停止機能の代替には使用しない。

## 16. まとめ

今回のサンプルで重要なのは、グローバルホットキーの検知そのものに加え、別スレッドからGUIへ安全に通知を渡す構造である。

- keyboard：アプリのフォーカスに依存しないキー検知
- Queue：スレッド間のデータ受け渡し
- after：メインスレッドでの定期確認
- mainloop：GUIイベント処理
- remove_hotkey：終了時の登録解除

この構成は、キー入力以外にもバックグラウンドの通信処理や監視処理からTkinterに通知する場合に応用できる。クラス化や複雑なスレッド管理を追加せず、役割を分離したシンプルな構成である。
