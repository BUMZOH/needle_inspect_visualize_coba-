# Tkinter：pack() の fill と expand の役割

## 1. はじめに

Tkinter の `pack()` は、ウィジェットを親ウィジェット内に配置するためのレイアウト管理機能である。

```python
cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)
```

`fill` と `expand` は似ているが、役割が異なる。

- `expand`：余ったスペースをウィジェットの割り当て領域に追加する。
- `fill`：割り当てられた領域の中でウィジェット本体を拡大する。

**expand で場所を確保し、fill でその場所を埋める。**

## 2. fill の役割

fill は「満たす」「埋める」という意味である。
割り当て領域の中で、ウィジェットをどの方向に拡大するかを指定する。

| 設定 | 文字列 | 意味 |
| --- | --- | --- |
| `tk.NONE` | `"none"` | 拡大しない（デフォルト） |
| `tk.X` | `"x"` | 横方向に拡大する |
| `tk.Y` | `"y"` | 縦方向に拡大する |
| `tk.BOTH` | `"both"` | 縦横両方向に拡大する |

十分な割り当て領域がある場合のイメージを以下に示す。外枠は割り当て領域、`#` はウィジェット本体を表す。

```text
 NONE             X
+------------+   +------------+
|            |   |            |
|    ####    |   |############|
|            |   |            |
+------------+   +------------+

 Y                BOTH
+------------+   +------------+
|    ####    |   |############|
|    ####    |   |############|
|    ####    |   |############|
+------------+   +------------+
```

`fill=tk.BOTH` を指定しても、割り当て領域そのものが増えるわけではない。

## 3. expand の役割

expand は「拡大する」「広げる」という意味である。
親ウィジェットに余ったスペースがある場合、そのスペースを割り当て領域に追加するかどうかを指定する。

| 設定 | 意味 |
| --- | --- |
| `expand=False` | 余ったスペースを追加しない（デフォルト） |
| `expand=True` | 余ったスペースを追加する |

`expand=True` だけでは、ウィジェット本体が拡大するとは限らない。`fill` の指定も必要になる。

## 4. fill と expand の組み合わせ

以下は `side=tk.TOP`（デフォルト）でウィジェットを1つ配置し、親に十分な余裕がある場合の説明である。

| fill | expand | 結果 |
| --- | --- | --- |
| NONE | False | 本来のサイズで上部中央に配置 |
| BOTH | False | 横幅いっぱいに拡大するが、高さは基本的に維持 |
| NONE | True | 領域は拡大するが、本体は元のサイズで中央に配置 |
| BOTH | True | 領域も本体も拡大し、親全体を埋める |

`side=tk.TOP` または `tk.BOTTOM` では、割り当て領域は通常、残りの横幅全体を持つ。`expand` は余った縦方向のスペースの配分に関係する。
`side=tk.LEFT` または `tk.RIGHT` の場合は、縦横の関係が逆になる。

## 5. 動作確認用サンプルプログラム

ファイル名：`test_pack_fill_expand.py`

Matplotlibを使わず、Frameだけでレイアウトの変化を確認する。

```python
"""
pack() の fill と expand の学習用プログラム

【学習目的】
fill と expand の役割の違いを理解する。

【確認方法】
1. fill と expand の設定を変更する。
2. プログラムを実行する。
3. ウィンドウのサイズをマウスで変更する。
4. Frameのサイズや位置の変化を確認する。
"""

import tkinter as tk


def main():
    root = tk.Tk()
    root.title("pack - fill and expand")
    root.geometry("600x400")

    # 親ウィンドウの背景色
    root.configure(bg="lightgray")

    # 確認用Frame（要求サイズ：200 x 100ピクセル）
    frm_test = tk.Frame(
        root,
        width=200,
        height=100,
        bg="skyblue",
    )

    # --------------------------------------------------
    # 学習用設定
    # --------------------------------------------------
    # fill: NONE / X / Y / BOTH
    # expand: False / True
    # side: 省略時は TOP
    frm_test.pack(
        fill=tk.BOTH,
        expand=True,
    )

    root.mainloop()


if __name__ == "__main__":
    main()
```

### 実習

1. `fill=tk.BOTH` のまま `expand=True` と `False` を切り替える。
2. `expand=True` のまま `fill` を4種類切り替える。
3. ウィンドウを拡大・縮小し、水色のFrameと灰色の余白を観察する。

## 6. 複数のウィジェットがある場合

同じ方向に配置された複数のウィジェットに `expand=True` を指定すると、余ったスペースが分配される。

例えば、上段・中段・下段を配置する場合は以下のように指定する。

```python
frm_top.pack(fill=tk.X, expand=False)
frm_middle.pack(fill=tk.BOTH, expand=True)
frm_bottom.pack(fill=tk.X, expand=False)
```

```text
+----------------------------------+
| frm_top                          |
+----------------------------------+
|                                  |
| frm_middle                       |
| 余ったスペースを使用               |
|                                  |
+----------------------------------+
| frm_bottom                       |
+----------------------------------+
```

ウィンドウを拡大すると、上段と下段の高さは基本的に維持され、中段が拡大する。工場向けダッシュボードなどで便利な構成である。

## 7. Matplotlibへの応用

### 7.1 グラフを親領域いっぱいに表示する場合

```python
cvs_main.get_tk_widget().pack(
    fill=tk.BOTH,
    expand=True,
)
```

- `get_tk_widget()`：FigureCanvasTkAgg が持つTkinterウィジェットを取得する。
- `expand=True`：親の余ったスペースを割り当てる。
- `fill=tk.BOTH`：割り当て領域の縦横いっぱいに表示する。

### 7.2 スクロール可能な複数グラフの場合

```python
cvs_chart.get_tk_widget().pack(
    fill="x",
    padx=10,
    pady=5,
)
```

各グラフを横方向に拡大し、縦方向は基本的に本来の高さを維持する。`expand` は省略しているため `False` となる。

`padx` と `pady` は外側の余白である。

### 7.3 定数と文字列

以下の2つは同じ意味である。

```python
fill=tk.BOTH
fill="both"
```

`tk.BOTH` は文字列 `"both"` が定義された定数である。

## 8. まとめ

| オプション | 対象 | 役割 |
| --- | --- | --- |
| expand | 割り当て領域 | 余ったスペースを確保する |
| fill | ウィジェット本体 | 確保されたスペースを埋める |

**expand で場所を確保し、fill でその場所を埋める。**

なお、図は仕組みを理解するための模式図である。実際の配置は `side`、`anchor`、余白、他のウィジェットなどにも影響される。サンプルのGUI実行確認は未実施である。
