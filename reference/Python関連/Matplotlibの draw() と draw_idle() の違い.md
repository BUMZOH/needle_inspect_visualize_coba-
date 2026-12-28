# TkinterにおけるMatplotlibの draw() と draw_idle() の違い

## 1. 基本事項

TkinterにMatplotlibを埋め込む場合、`FigureCanvasTkAgg` の `draw()` と `draw_idle()` は、Figureの変更を画面に反映するために使用する。

- `draw()`：その場で描画処理を実行する。
- `draw_idle()`：イベントループのアイドル処理に描画を予約する。

通常のGUI更新には `draw_idle()` が適している。

## 2. draw() の仕組み

```python
bars[0].set_height(50)
canvas.draw()
print("描画処理完了")
```

`set_height()` は棒の高さを変更する。`draw()` はFigureの描画処理を同期的に実行し、処理が終わってから次の行に進む。ただし、OSによる実際の画面表示完了まで保証するものではない。

```text
データ変更
    ↓
canvas.draw()
    ↓
描画処理（完了まで待機）
    ↓
次の処理
```

## 3. draw_idle() の仕組み

```python
bars[0].set_height(80)
canvas.draw_idle()
print("描画予約完了")
```

描画を予約して、描画完了を待たずに次の処理へ進む。通常、現在のコールバックが終了してイベントループに制御が戻り、アイドル処理が実行可能になったときに描画される。

```text
データ変更
    ↓
canvas.draw_idle() ──→ 描画予約
    ↓                     │
後続処理                  │
    ↓                     │
イベントループに戻る      │
    ↓                     ↓
アイドル処理として描画を実行
```

idleとは「手が空いている」という意味である。一定時間後の実行を保証するものではない。

## 4. 複数の描画要求の集約

```python
ax.set_title("Production")
canvas.draw()
ax.set_ylim(0, 1000)
canvas.draw()
ax.set_ylabel("Count")
canvas.draw()
```

上記では3回描画する。一方、次の例では同じコールバック内でイベントループに制御を戻さなければ、通常1回に集約される。

```python
ax.set_title("Production")
canvas.draw_idle()
ax.set_ylim(0, 1000)
canvas.draw_idle()
ax.set_ylabel("Count")
canvas.draw_idle()
```

```text
draw()      : 変更 → 描画 → 変更 → 描画 → 変更 → 描画
draw_idle() : 変更 → 予約 → 変更 → 予約済み → 変更 → 予約済み
                                                       ↓
                                               後で1回描画
```

実務では、まとめて変更して最後に1回だけ予約する方が明快である。

```python
ax.set_title("Production")
ax.set_ylim(0, 1000)
ax.set_ylabel("Count")
canvas.draw_idle()
```

`draw_idle()` 自体が描画計算を高速化するわけではない。不要な描画回数を削減することが主な利点である。別々のイベント処理で予約すれば、複数回描画されることもある。

## 5. Tkinterの after_idle() との関係

Tkinterの `root.after_idle(callback)` は、アイドル処理として関数を実行する仕組みである。TkAggバックエンドの `draw_idle()` は内部で `after_idle()` を利用し、予約の重複を防止する。

概念的には `root.after_idle(canvas.draw)` に近いが、完全に同等ではない。単純に `after_idle()` を繰り返すだけでは予約が集約されないため、通常は `canvas.draw_idle()` を直接使用する。

## 6. 比較表

| 項目 | draw() | draw_idle() |
|---|---|---|
| 描画タイミング | 呼び出した時点 | アイドル処理時 |
| 描画完了を待つ | はい | いいえ |
| 予約の集約 | なし | あり |
| 描画処理のスレッド | 呼び出し元（Tkinterではメインを使用） | Tkinterのメインスレッド |
| 通常のGUI更新 | 使用可能 | 推奨 |
| 描画直後のレンダラー情報取得 | 適している | 描画がまだ終わっていない可能性がある |

## 7. 動作確認用サンプル

次のコードでは `draw_event` を利用して実際の描画タイミングも確認する。MatplotlibがインストールされたGUI環境で実行する。

```python
import tkinter as tk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

root = tk.Tk()
root.title("draw / draw_idle")

fig = Figure(figsize=(5, 3))
ax = fig.add_subplot(111)
bars = ax.bar(["A", "B", "C"], [10, 20, 30])
ax.set_ylim(0, 100)

canvas = FigureCanvasTkAgg(fig, master=root)
canvas.get_tk_widget().pack()
canvas.draw()


def on_draw(event):
    print("draw_event: 描画処理", flush=True)


canvas.mpl_connect("draw_event", on_draw)


def update_with_draw():
    print("draw 開始", flush=True)
    for height in (40, 50, 60):
        bars[0].set_height(height)
        canvas.draw()
    print("draw 終了", flush=True)


def update_with_draw_idle():
    print("draw_idle 開始", flush=True)
    for height in (70, 80, 90):
        bars[0].set_height(height)
        canvas.draw_idle()
    print("draw_idle 終了", flush=True)


tk.Button(root, text="draw", command=update_with_draw).pack()
tk.Button(root, text="draw_idle", command=update_with_draw_idle).pack()
root.mainloop()
```

通常の出力例（ウィンドウのリサイズなどによる追加描画は除く）：

```text
draw 開始
draw_event: 描画処理
draw_event: 描画処理
draw_event: 描画処理
draw 終了

draw_idle 開始
draw_idle 終了
draw_event: 描画処理
```

`draw_event` はレンダリングに伴うイベントであり、物理画面への表示完了を示すものではない。

## 8. draw_idle() はマルチスレッドではない

描画を後回しにすることと、別スレッドで実行することは異なる。描画そのものはメインスレッドで実行されるため、重い描画中はGUIの反応が遅れる。

```python
canvas.draw_idle()
time.sleep(10)  # メインスレッドでは避ける
```

この例ではイベントループに制御が戻らず、描画も待たされる。`draw_idle()` はGUIのフリーズを根本的に解決する仕組みではない。長時間の通信処理はワーカースレッドへ分離し、描画頻度やデータ量も必要に応じて抑える。

## 9. PLCデータ収集アプリへの適用

TkinterのUI操作とMatplotlibのグラフ操作はメインスレッドに集約する。ワーカーから直接 `draw_idle()` を呼び出さない。

```text
ワーカースレッド：PLC通信
        ↓ queue.put(result)
      Queue
        ↓ after() による定期確認
メインスレッド：データ取得
        ↓
グラフのデータ変更
        ↓
canvas.draw_idle()
        ↓
イベントループに戻る
        ↓
再描画
```

例えば、最新値だけを表示するグラフなら、次のようにQueueの複数の結果をまとめて処理できる（既存のroot、canvas、bars、result_queueを使用する部分コード）。

```python
import queue


def check_queue():
    latest = None
    for _ in range(100):
        try:
            latest = result_queue.get_nowait()
        except queue.Empty:
            break

    if latest is not None:
        for bar, value in zip(bars, latest):
            bar.set_height(value)
        canvas.draw_idle()

    root.after(100, check_queue)
```

この例は最新値表示専用で、途中の値を表示しない。全件保存やアラーム判定が必要なデータは別途漏れなく処理すること。1回の取得件数を制限して、Queueへの投入が続いてもイベントループへ戻れるようにしている。

## 10. 業務アプリでの推奨方針

| 用途 | 推奨 |
|---|---|
| 起動時の初回描画 | draw() |
| PLCデータ受信後 | draw_idle() |
| ボタン操作による更新 | draw_idle() |
| 定期更新 | draw_idle() |
| 複数の描画要素を変更した後 | draw_idle() |
| 最新の描画結果を直後に利用する場合 | draw() |

初回描画でも `draw_idle()` は使用できる。上記は必須の規則ではなく、業務アプリ向けの設計方針である。

## 11. まとめ

- `draw()` は今すぐ描画する。
- `draw_idle()` はイベントループの手が空いたときの描画を予約する。
- `draw_idle()` は未処理の描画要求を集約できる。
- 別スレッドで描画する仕組みではない。
- Tkinterではグラフの変更も描画要求もメインスレッドで行う。

**Tkinterにおける通常のグラフ更新は、原則として draw_idle() を使用する。**

参考：Matplotlib公式API https://matplotlib.org/stable/api/backend_bases_api.html#matplotlib.backend_bases.FigureCanvasBase.draw_idle

※ サンプルは学習用であり、この資料作成時にはGUIでの実行検証を行っていない。
