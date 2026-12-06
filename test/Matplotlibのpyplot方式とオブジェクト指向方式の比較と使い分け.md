# Matplotlibのpyplot方式とオブジェクト指向方式の比較と使い分け

## 1. はじめに

Matplotlibには、現在のグラフを暗黙的に操作するpyplotインターフェースと、FigureやAxesを明示的に操作するオブジェクト指向（Object-Oriented：OO）インターフェースがある。

通常のimport文は `import matplotlib.pyplot as plt` である。

Tkinterへの組み込みでは、次のクラスを直接使用する。

```python
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
```

別の描画ライブラリを使うわけではない。どちらも同じMatplotlibのFigure、Axes、Artistを使用する。違いは、操作対象の管理方法と画面への表示方法にある。

## 2. Matplotlibの基本構造

| オブジェクト | 役割 |
|---|---|
| Figure | 図全体を管理する。複数のAxesを持つことができる |
| Axes | 個々のグラフを管理する(発音=アクシーズ) |
| Axis | X軸、Y軸の目盛りやラベルなどを管理する(発音=アクシス) |
| Artist | 棒、線、文字などの描画要素。FigureやAxesもArtistの一種 |
| Canvas | Figureと描画・表示環境を結び付ける |
| Renderer | 描画命令を実際の画像などに変換する |

```text
Figure（図全体）
├── Axes（グラフ1）
│   ├── XAxis
│   ├── YAxis
│   └── 棒・線・文字など
├── Axes（グラフ2）
└── Axes（グラフ3）
```

AxesとAxisは別の概念である。Axesはグラフ全体、Axisは個々の座標軸を表す。

## 3. 3種類の使い方

学習上、以下の3方式に分類する。これは説明のための分類であり、独立した3種類の描画エンジンがあるわけではない。

| 方式 | 内容 | 主な用途 |
|---|---|---|
| A | pyplotによる暗黙的な操作 | 簡単なデータ確認 |
| B | pyplotでFigureを作り、Axesを直接操作 | Jupyter Notebook、データ分析 |
| C | Figureを直接作り、GUIに組み込む | Tkinterアプリ |

### 3.1 方式A：pyplot方式

```python
import matplotlib.pyplot as plt

machines = ["412", "413", "416"]
production = [300, 400, 350]

plt.figure(figsize=(6, 4))
plt.bar(machines, production)
plt.title("Production")
plt.xlabel("Machine No.")
plt.ylabel("Count")
plt.ylim(0, 500)
plt.tight_layout()
plt.show()
```

FigureやAxesを変数で管理しなくても描画できる。pyplotが現在のFigureとAxesを管理する。手軽だが、複数グラフでは操作対象を追跡する必要がある。

### 3.2 方式B：pyplot＋オブジェクト指向方式

```python
import matplotlib.pyplot as plt

machines = ["412", "413", "416"]
production = [300, 400, 350]

fig_main = plt.figure(figsize=(6, 4))
ax_main = fig_main.add_subplot(1, 1, 1)

ax_main.bar(machines, production)
ax_main.set_title("Production")
ax_main.set_xlabel("Machine No.")
ax_main.set_ylabel("Count")
ax_main.set_ylim(0, 500)
fig_main.tight_layout()
plt.show()
```

FigureとAxesを変数として保持するので、操作対象が明確になる。次のように同時に作成することも可能である。

```python
fig_main, ax_main = plt.subplots(1, 1, figsize=(6, 4))
```

pyplotをimportしていても、Axesを直接操作するコードはOO方式である。

### 3.3 方式C：Tkinter＋オブジェクト指向方式

```python
import tkinter as tk

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


def main():
    root = tk.Tk()
    root.title("Production")
    root.geometry("600x400")

    machines = ["412", "413", "416"]
    production = [300, 400, 350]

    # FigureとAxesの作成
    fig_main = Figure(figsize=(6, 4), dpi=100)
    ax_main = fig_main.add_subplot(1, 1, 1)

    # グラフの描画内容を設定
    ax_main.bar(machines, production)
    ax_main.set_title("Production")
    ax_main.set_xlabel("Machine No.")
    ax_main.set_ylabel("Count")
    ax_main.set_ylim(0, 500)
    fig_main.tight_layout()

    # Tkinterへの組み込み
    cvs_main = FigureCanvasTkAgg(fig_main, master=root)
    cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    cvs_main.draw()

    root.mainloop()


if __name__ == "__main__":
    main()
```

方式BとCのAxesを操作する部分は同じである。主な違いはFigureの作成と表示方法である。

`figsize` はインチ単位、`dpi` は1インチ当たりの描画ドット数である。6×4インチ、100dpiなら初期描画サイズは600×400ピクセル相当となる。ただしTkinterのウィンドウサイズやDPI設定に応じて実際の表示は変化する。

## 4. pyplotとOO方式の対応表

### 4.1 Figure・Axesの作成と管理

| 操作 | pyplot方式 | OO方式 |
|---|---|---|
| Figure作成 | `plt.figure()` | `Figure()` |
| Axes作成 | `plt.subplot(1, 1, 1)` | `fig.add_subplot(1, 1, 1)` |
| 現在のFigure取得 | `plt.gcf()` | 保持している `fig` を使用 |
| 現在のAxes取得 | `plt.gca()` | 保持している `ax` を使用 |
| Figureクリア | `plt.clf()` | `fig.clear()` |
| Axesクリア | `plt.cla()` | `ax.clear()` |
| レイアウト調整 | `plt.tight_layout()` | `fig.tight_layout()` |
| 画像保存 | `plt.savefig()` | `fig.savefig()` |
| 図全体のタイトル | `plt.suptitle()` | `fig.suptitle()` |

`plt.figure()` は既存Figureの選択にも使用できるが、`Figure()` は直接新しいFigureを生成する。`plt.subplot()` も既存Axesを選択する場合があり、`fig.add_subplot()` と完全に同一のAPIではない。

### 4.2 グラフ描画

| 操作 | pyplot方式 | OO方式 |
|---|---|---|
| 折れ線 | `plt.plot()` | `ax.plot()` |
| 棒グラフ | `plt.bar()` | `ax.bar()` |
| 横棒 | `plt.barh()` | `ax.barh()` |
| 散布図 | `plt.scatter()` | `ax.scatter()` |
| ヒストグラム | `plt.hist()` | `ax.hist()` |
| 円グラフ | `plt.pie()` | `ax.pie()` |
| 箱ひげ図 | `plt.boxplot()` | `ax.boxplot()` |
| 画像表示 | `plt.imshow()` | `ax.imshow()` |
| 水平線 | `plt.axhline()` | `ax.axhline()` |
| 垂直線 | `plt.axvline()` | `ax.axvline()` |
| テキスト | `plt.text()` | `ax.text()` |
| 注釈 | `plt.annotate()` | `ax.annotate()` |

### 4.3 グラフ設定

| 操作 | pyplot方式 | OO方式 |
|---|---|---|
| タイトル | `plt.title()` | `ax.set_title()` |
| X軸ラベル | `plt.xlabel()` | `ax.set_xlabel()` |
| Y軸ラベル | `plt.ylabel()` | `ax.set_ylabel()` |
| X軸範囲 | `plt.xlim()` | `ax.set_xlim()` |
| Y軸範囲 | `plt.ylim()` | `ax.set_ylim()` |
| X軸目盛り | `plt.xticks()` | `ax.set_xticks()` |
| Y軸目盛り | `plt.yticks()` | `ax.set_yticks()` |
| X軸スケール | `plt.xscale()` | `ax.set_xscale()` |
| Y軸スケール | `plt.yscale()` | `ax.set_yscale()` |
| 凡例 | `plt.legend()` | `ax.legend()` |
| グリッド線 | `plt.grid()` | `ax.grid()` |
| プロット領域背景色 | `plt.gca().set_facecolor()` | `ax.set_facecolor()` |

描画メソッドは多くの場合、`plt` を `ax` に変更するだけでよい。設定メソッドには `set_` が付くものが多い。ただし上表は操作の対応関係であり、引数や戻り値まで同じとは限らない。例えば引数なしの `plt.xlim()` は範囲を取得するが、OO方式での取得には `ax.get_xlim()` を使用する。

## 5. pyplotの内部で行われること

```python
plt.bar(machines, production)
```

概念的には次の処理に相当する。

```python
ax = plt.gca()
ax.bar(machines, production)
```

- `gca`：Get Current Axes（現在のAxesを取得）
- `gcf`：Get Current Figure（現在のFigureを取得）

必要に応じてFigureやAxesが自動作成されることもある。

```text
pyplot方式：plt.bar() → 現在のAxesを取得 → ax.bar()
OO方式    ：ax_main.bar() → 指定したAxesに直接描画
```

OO方式は現在のグラフという暗黙的な状態への依存を減らすことができる。

## 6. 複数グラフの比較

### 6.1 pyplot方式

```python
import matplotlib.pyplot as plt

plt.figure(figsize=(12, 4))

plt.subplot(1, 3, 1)
plt.bar(["412", "413"], [30, 40])
plt.title("FACTORY1")

plt.subplot(1, 3, 2)
plt.bar(["416", "421"], [20, 35])
plt.title("FACTORY2")

plt.subplot(1, 3, 3)
plt.bar(["428", "429"], [25, 45])
plt.title("FACTORY3")

plt.tight_layout()
plt.show()
```

### 6.2 OO方式

```python
import matplotlib.pyplot as plt

fig_main = plt.figure(figsize=(12, 4))

ax_factory1 = fig_main.add_subplot(1, 3, 1)
ax_factory2 = fig_main.add_subplot(1, 3, 2)
ax_factory3 = fig_main.add_subplot(1, 3, 3)

ax_factory1.bar(["412", "413"], [30, 40])
ax_factory1.set_title("FACTORY1")

ax_factory2.bar(["416", "421"], [20, 35])
ax_factory2.set_title("FACTORY2")

ax_factory3.bar(["428", "429"], [25, 45])
ax_factory3.set_title("FACTORY3")

fig_main.tight_layout()
plt.show()
```

```text
fig_main
+-------------+-------------+-------------+
| FACTORY1    | FACTORY2    | FACTORY3    |
| ax_factory1 | ax_factory2 | ax_factory3 |
+-------------+-------------+-------------+
```

後から特定のグラフだけを操作できる。

```python
ax_factory2.set_facecolor("yellow")
ax_factory3.set_ylim(0, 100)
fig_main.canvas.draw_idle()
```

表示中のGUIでは再描画を要求する。Jupyterの静的出力ではセルの再表示などが必要になる場合がある。

`add_subplot(nrows, ncols, index)` の引数は行数、列数、配置位置（1始まり）である。今後は `add_subplot(111)` という省略記法ではなく、`add_subplot(1, 1, 1)` の3引数形式に統一する。

## 7. 表示方法とバックエンド

通常のMatplotlibでは `plt.show()` を使い、選択されたバックエンドに表示を任せる。GUIバックエンドならウィンドウ、Jupyterのinlineバックエンドならセル出力に表示される。非対話型バックエンドでは画面表示できない場合もある。

Tkinterへの組み込みでは次のようにする。

```python
cvs_main = FigureCanvasTkAgg(fig_main, master=root)
cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)
cvs_main.draw()
root.mainloop()
```

| 処理 | 意味 |
|---|---|
| `FigureCanvasTkAgg()` | FigureをTkinterで表示するCanvasを作る |
| `get_tk_widget()` | Tkinterのウィジェットを取得する |
| `pack()` | ウィジェットを配置する |
| `draw()` | Figureの内容を描画する |
| `mainloop()` | Tkinterのイベントループを開始する |

AggはAnti-Grain Geometryの略で、ラスタ画像の描画を担当する。TkAggはAggで描画した画像をTkinterの画面に表示するバックエンドである。

```text
Figure → FigureCanvasTkAgg → Aggによる描画 → Tkinterウィジェット
```

通常のpyplotでもTkAggバックエンドが選択されることがある。違いはTkinterを使っているか否かだけではなく、誰がウィンドウとCanvasを管理するかである。

## 8. 表示・イベント処理の対応関係

| 操作 | 通常のMatplotlib | Tkinter組み込み |
|---|---|---|
| ウィンドウ管理 | Matplotlibのバックエンド | Tkinter |
| Canvas準備 | 自動 | `FigureCanvasTkAgg()` |
| ウィジェット配置 | 自動 | `pack()` / `grid()` |
| 表示 | `plt.show()` | `draw()` と `mainloop()` |
| 再描画 | `fig.canvas.draw()` | `cvs_main.draw()` |
| 遅延再描画 | `fig.canvas.draw_idle()` | `cvs_main.draw_idle()` |
| イベント登録 | `fig.canvas.mpl_connect()` | `cvs_main.mpl_connect()` |
| ウィンドウを閉じる | `plt.close(fig)` | `root.destroy()` など |

`plt.show()` と `draw()` は厳密には同じ機能ではない。drawは描画、mainloopはイベント管理である。Tkinterに組み込んだFigureでは `fig_main.canvas` と `cvs_main` は同じCanvasを参照する。

イベント登録の例：

```python
cvs_main.mpl_connect("pick_event", on_pick)
```

通常のMatplotlibでも同じイベントAPIを使用できる。棒をクリック対象にする場合は `ax.bar(..., picker=True)` などでpickを有効にする。

## 9. グラフ描画関数の共通化

Axesを引数として受け取る描画関数を作成すると、Jupyter NotebookとTkinterの両方で使用できる。

### 9.1 共通モジュール：chart_production.py

```python
def draw_production_chart(ax, machines, production):
    ax.clear()
    ax.bar(machines, production)
    ax.set_title("Production")
    ax.set_xlabel("Machine No.")
    ax.set_ylabel("Count")
    ax.set_ylim(0, 500)
```

この関数はTkinterやpyplotに依存しない。Axesを受け取り、その描画内容を設定する。`ax.clear()` は以前の描画内容や軸設定を消すため、必要な設定を再度行う。

### 9.2 Jupyter Notebookから利用する

```python
import matplotlib.pyplot as plt
from chart_production import draw_production_chart

fig_main = plt.figure(figsize=(6, 4))
ax_main = fig_main.add_subplot(1, 1, 1)

draw_production_chart(
    ax_main,
    ["412", "413", "416"],
    [300, 400, 350],
)

fig_main.tight_layout()
plt.show()
```

### 9.3 Tkinterから利用する

```python
import tkinter as tk
from tkinter import ttk

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from chart_production import draw_production_chart


def main():
    root = tk.Tk()
    root.title("Production")
    root.geometry("600x450")

    fig_main = Figure(figsize=(6, 4), dpi=100)
    ax_main = fig_main.add_subplot(1, 1, 1)
    cvs_main = FigureCanvasTkAgg(fig_main, master=root)

    def update_chart():
        draw_production_chart(
            ax_main,
            ["412", "413", "416"],
            [300, 400, 350],
        )
        fig_main.tight_layout()
        cvs_main.draw()

    btn_update = ttk.Button(
        root, text="更新", command=update_chart
    )
    btn_update.pack(pady=5)
    cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    update_chart()
    root.mainloop()


if __name__ == "__main__":
    main()
```

更新ボタンのデータは説明用の固定値である。実際のアプリではSQLiteなどから取得した最新データを渡す。

```text
chart_production.py（共通描画関数）
        ├── Jupyter Notebook：分析・検証
        └── Tkinter：現場用アプリ
```

Jupyter Notebookで試作したグラフをTkinterへ移植しやすくなる。描画と画面管理を分けるだけなので、過度な抽象化も必要ない。なお、clearして棒を作り直す場合、棒オブジェクトをキーにしたクリック判定用辞書も再構築する必要がある。

## 10. 3方式の総合比較

| 比較項目 | A：pyplot | B：pyplot＋OO | C：直接OO |
|---|---|---|---|
| コードの短さ | ◎ | ○ | ○ |
| 学習の容易さ | ◎ | ○ | ○ |
| 操作対象の明確さ | △ | ◎ | ◎ |
| 複数グラフ管理 | △ | ◎ | ◎ |
| 描画の関数化 | △ | ◎ | ◎ |
| コード再利用性 | △ | ◎ | ◎ |
| Jupyter Notebook | ◎ | ◎ | △ |
| 簡単なデータ分析 | ◎ | ◎ | ○ |
| Tkinter組み込み | △ | △ | ◎ |
| GUIアプリの保守性 | △ | ○ | ◎ |

評価は実装・管理のしやすさに関する定性的な目安であり、速度やメモリの実測結果ではない。

## 11. 今後の使い分け

- 一時的なデータ確認：方式A（pyplot）
- Jupyter Notebookでの本格的な分析：方式B（pyplot＋OO）
- Tkinterアプリ開発：方式C（直接OO）

Jupyter NotebookでもAxesを直接操作する方式を積極的に使用することで、Tkinterアプリと描画コードを統一できる。

コードの短さよりも、操作対象が明確で、読みやすく、デバッグしやすいことを優先する。必要な部分だけ関数化し、過度な抽象化は避ける（KISS）。

## 12. まとめ

pyplotはMatplotlibを手軽に操作するインターフェースであり、OO方式は各オブジェクトを直接操作する方法である。

最も重要な対応関係は以下の通り。

| pyplot | OO |
|---|---|
| `plt.figure()` | `Figure()` |
| `plt.subplot()` | `fig.add_subplot()` |
| `plt.bar()` | `ax.bar()` |
| `plt.title()` | `ax.set_title()` |
| `plt.xlabel()` | `ax.set_xlabel()` |
| `plt.ylim()` | `ax.set_ylim()` |
| `plt.savefig()` | `fig.savefig()` |

Tkinter用に別の描画ライブラリを学んでいるわけではない。Tkinterの開発を通してMatplotlib本来のオブジェクト構造を学んでいると考えることができる。

## 13. 参考資料（Matplotlib公式）

- [Application Interfaces](https://matplotlib.org/stable/users/explain/figure/api_interfaces.html)
- [Embed in Tk](https://matplotlib.org/stable/gallery/user_interfaces/embedding_in_tk_sgskip.html)
- [Backends](https://matplotlib.org/stable/users/explain/figure/backends.html)

本資料は今回のチャットを基に整理し、APIの厳密な違いや再描画時の注意点を補足した。サンプルのWindows実機でのGUI動作確認は行っていない。
