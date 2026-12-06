# Matplotlibのtight_layoutの役割

## 1. 概要

`fig_main.tight_layout()` は、タイトル、軸ラベル、目盛りなどが重なったりFigureの外にはみ出したりしないように、Axesの位置と大きさを自動調整するメソッドである。

- tight：隙間の少ない、ぴったりした
- layout：配置、レイアウト

単に余白を小さくする機能ではなく、必要に応じて余白を広げる機能でもある。

## 2. なぜ必要なのか

```python
fig_main = Figure(figsize=(8, 4))
ax_main = fig_main.add_subplot(1, 1, 1)

ax_main.set_title("Production Result", fontsize=20)
ax_main.set_xlabel("Machine Number", fontsize=16)
ax_main.set_ylabel("Production Count", fontsize=16)
```

Axesは初めに既定の余白設定で配置される。通常のレイアウトでは、後から追加した文字の大きさに合わせて余白が自動的に再計算されるとは限らない。

特に、大きなフォント、長い軸ラベル、桁数の多い目盛り、斜めの目盛り文字、複数グラフ、小さなFigureでは問題が生じやすい。

```text
調整前：文字のはみ出し・隣のグラフとの重なり
+--------------------------------------+
| [ Axes 1       ] [ Axes 2       ]    |
|      軸ラベル        軸ラベル         |
+--------------------------------------+
                 ↓ tight_layout()
調整後：文字のための余白を確保
+--------------------------------------+
|    [ Axes 1 ]      [ Axes 2 ]        |
|     軸ラベル        軸ラベル          |
+--------------------------------------+
```

上図は概念図であり、実際の配置はFigureや文字のサイズによって異なる。

## 3. 内部処理の概要

1. タイトル、軸ラベル、目盛りなどの描画要素の大きさを調べる。
2. Figure外周とAxes間に必要な余白を計算する。
3. Axesの位置と大きさを調整する。
4. 次の描画時に調整結果が反映される。

| 項目 | 変更の有無 |
| --- | --- |
| Figureのサイズ | 変更しない |
| Axesの位置・大きさ | 変更する |
| Axes間の余白 | 変更する |
| フォントサイズ | 変更しない |
| グラフのデータ | 変更しない |
| 軸の表示範囲 | 基本的に変更しない |

限られたFigureの領域内でAxesを再配置する仕組みである。

## 4. 引数

```python
fig_main.tight_layout(
    pad=1.08,
    h_pad=None,
    w_pad=None,
    rect=None,
)
```

| 引数 | 意味 | 既定値 |
| --- | --- | --- |
| `pad` | Figure外周と描画要素の余白 | 1.08 |
| `h_pad` | Axes間の縦方向の余白 | None |
| `w_pad` | Axes間の横方向の余白 | None |
| `rect` | 調整対象の領域 | None |

`h_pad`、`w_pad` がNoneの場合は `pad` の値が使われる。

### 4.1 padの単位

基準フォントサイズ（通常は `rcParams["font.size"]`）に対する倍率であり、ピクセルやポイントの直接指定ではない。

基準フォントサイズが10ptの場合：

| pad | 余白の基準値 |
| ---: | ---: |
| 0.5 | 5pt |
| 1.0 | 10pt |
| 1.08 | 10.8pt |
| 2.0 | 20pt |
| 3.0 | 30pt |

文字自体の占有領域に加えて必要な余白を確保するため、Axes間の実際の距離がこの数値そのものになるわけではない。

```python
fig_main.tight_layout(pad=0.8, h_pad=1.5, w_pad=2.0)
```

### 4.2 rect

```python
fig_main.tight_layout(rect=(0.0, 0.0, 1.0, 0.9))
```

`rect=(left, bottom, right, top)` の順で指定する。Figureの左下が(0, 0)、右上が(1, 1)である。上記は上部10%を予約し、残りの領域に軸ラベルなどを含めたサブプロットを収める指定である。独自のタイトルや凡例の領域を確保する場合に便利である。

## 5. 実行タイミング

基本的にはグラフ描画・設定の後、Canvasの描画前に実行する。

```python
fig_main = Figure(figsize=(8, 4), dpi=100)
ax_main = fig_main.add_subplot(1, 1, 1)

ax_main.bar(machines, production)
ax_main.set_title("Production")
ax_main.set_xlabel("Machine No.")
ax_main.set_ylabel("Count")
ax_main.set_ylim(0, 500)

fig_main.tight_layout()

cvs_main = FigureCanvasTkAgg(fig_main, master=root)
cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)
cvs_main.draw()
```

上記はTkinterのmain関数内を想定した抜粋である。先にtight_layoutを実行すると、後から追加した文字はその時点の計算に反映されない。

## 6. 動作確認用サンプルプログラム

推奨ファイル名：`test_tight_layout.py`

2つのボタンで標準的な余白設定とtight_layout適用後を比較する。違いが分かりやすいよう、フォントを意図的に大きくしている。

```python
"""tight_layoutの有無を比較する学習用サンプル。"""

import tkinter as tk
from tkinter import ttk

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


def main():
    root = tk.Tk()
    root.title("tight_layout Test")
    root.geometry("800x450")

    # ========================================================
    # グラフ作成
    # ========================================================

    fig_main = Figure(figsize=(8, 4), dpi=100)
    ax_factory1 = fig_main.add_subplot(1, 2, 1)
    ax_factory2 = fig_main.add_subplot(1, 2, 2)

    ax_factory1.bar(
        ["412", "413", "416"],
        [3000, 4000, 3500],
        color="tab:blue",
    )
    ax_factory2.bar(
        ["421", "428", "429"],
        [2500, 3500, 4500],
        color="tab:orange",
    )

    ax_factory1.set_title("FACTORY1", fontsize=20)
    ax_factory2.set_title("FACTORY2", fontsize=20)

    for ax in [ax_factory1, ax_factory2]:
        ax.set_xlabel("Machine Number", fontsize=16)
        ax.set_ylabel("Production Count", fontsize=16)
        ax.set_ylim(0, 5000)

    # ========================================================
    # ボタンのイベント処理
    # ========================================================

    def disable_tight_layout():
        # 標準的な余白設定に戻す。
        fig_main.subplots_adjust(
            left=0.125,
            right=0.9,
            bottom=0.11,
            top=0.88,
            wspace=0.2,
            hspace=0.2,
        )
        cvs_main.draw()

    def enable_tight_layout():
        # 描画要素に応じて余白を自動調整する。
        fig_main.tight_layout()
        cvs_main.draw()

    # ========================================================
    # 操作ボタン
    # ========================================================

    frm_buttons = ttk.Frame(root)
    frm_buttons.pack(fill=tk.X, pady=10)

    btn_disable = ttk.Button(
        frm_buttons,
        text="tight_layout OFF",
        command=disable_tight_layout,
    )
    btn_disable.pack(side=tk.LEFT, padx=10)

    btn_enable = ttk.Button(
        frm_buttons,
        text="tight_layout ON",
        command=enable_tight_layout,
    )
    btn_enable.pack(side=tk.LEFT, padx=10)

    # ========================================================
    # Matplotlibの組み込み
    # ========================================================

    cvs_main = FigureCanvasTkAgg(fig_main, master=root)
    cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    cvs_main.draw()

    root.mainloop()


if __name__ == "__main__":
    main()
```

OFFは自動調整の結果を標準的な固定余白に戻す操作であり、継続的なレイアウトエンジンのON/OFFを切り替えるものではない。Windows実機でのGUI動作確認は行っていない。

## 7. 1回だけの調整と継続的な調整

```python
fig_main.tight_layout()
```

基本的に呼び出した時点で1回だけ調整する。その後ウィンドウをリサイズしても、文字の大きさを考慮した余白の再計算が毎回行われるわけではない。

継続的な調整を行うには、Figure作成時にレイアウトエンジンを指定する。

```python
fig_main = Figure(figsize=(8, 4), dpi=100, layout="tight")
```

| 指定方法 | 調整タイミング |
| --- | --- |
| `fig_main.tight_layout()` | 呼び出したとき |
| `Figure(layout="tight")` | 描画時 |
| `Figure(layout="constrained")` | 描画時（より高度な方式） |

## 8. constrained layout

```python
fig_main = Figure(
    figsize=(8, 4),
    dpi=100,
    layout="constrained",
)
```

constrainedは「制約された」という意味である。タイトル、軸ラベル、カラーバーなどの配置上の制約を考慮する。

| 比較項目 | tight_layout | constrained layout |
| --- | --- | --- |
| 基本的な余白調整 | 良好 | 良好 |
| 複数グラフ | 対応 | より柔軟 |
| 複雑な配置 | 制限あり | より柔軟 |
| カラーバー | 一部対応 | より柔軟 |
| 1回だけの調整 | 容易 | 通常は描画時に調整 |
| 手動調整との併用 | 比較的容易 | 制約あり |

`layout="constrained"` と `tight_layout()` は基本的に併用しない。tight_layoutを呼ぶとconstrained layoutが無効になる。

## 9. 手動調整：subplots_adjust

```python
fig_main.subplots_adjust(
    left=0.15,
    right=0.95,
    bottom=0.15,
    top=0.90,
    wspace=0.3,
    hspace=0.3,
)
```

| 引数 | 意味 |
| --- | --- |
| left | Axes配置領域の左端（Figure相対座標） |
| right | 右端（Figure相対座標） |
| bottom | 下端（Figure相対座標） |
| top | 上端（Figure相対座標） |
| wspace | Axes平均幅に対する横方向の間隔の比率 |
| hspace | Axes平均高さに対する縦方向の間隔の比率 |

例えばright=0.95は右端の座標であり、右余白はFigure幅の5%となる。固定レイアウトのダッシュボードでは有効な方法である。

## 10. リアルタイム更新アプリでの注意点

```python
def update_chart():
    ax_main.clear()
    ax_main.bar(machines, production)
    ax_main.set_title("Production")

    fig_main.tight_layout()
    cvs_main.draw()
    root.after(1000, update_chart)
```

この例では毎秒余白が再計算される。タイトルや軸ラベル、目盛りの占有領域が変わらないなら、毎回実行する必要はない。

目盛りが3桁から4桁に変わるなどすると、Axesの位置が微妙に移動することがある。現場用ダッシュボードでは、表示位置の安定性も重要である。

| 状況 | 推奨方法 |
| --- | --- |
| 起動時のグラフ作成 | tight_layout() |
| データのみ更新 | 文字の占有領域が変わらなければ再調整不要 |
| グラフ数・フォントサイズの変更 | tight_layout()を再実行 |
| 頻繁なウィンドウサイズ変更 | 自動レイアウトエンジンも検討 |
| 固定レイアウト | subplots_adjust()も検討 |

## 11. 制限事項

Figureが小さすぎる場合や複雑な配置では、すべての重なりを解消できるとは限らない。Figureを大きくする、文字を短くする、フォントサイズを調整するなどの対策が必要になる場合もある。

## 12. 今後のコーディング方針（KISS）

まずは引数なしの `fig_main.tight_layout()` を使用する。余白に不満がある場合に限ってpadなどを変更し、必要に応じてsubplots_adjustや自動レイアウトエンジンを検討する。

## 13. まとめ

- tight_layoutは文字のはみ出しやグラフ同士の重なりを軽減する。
- Figureサイズやフォントサイズではなく、Axesの位置と大きさを調整する。
- 基本的にはグラフ設定の完了後に1回実行する。
- draw()は調整結果を描画する処理であり、tight_layout()とは役割が異なる。
- 固定レイアウトやリアルタイム更新では、毎回の自動調整が最適とは限らない。

## 14. 参考資料

- [Matplotlib公式：Tight layout guide](https://matplotlib.org/stable/users/explain/axes/tight_layout_guide.html)
- [Matplotlib公式：Figure.tight_layout](https://matplotlib.org/stable/api/_as_gen/matplotlib.figure.Figure.tight_layout.html)
- [Matplotlib公式：Constrained layout guide](https://matplotlib.org/stable/users/explain/axes/constrainedlayout_guide.html)
- [Matplotlib公式：Figure.subplots_adjust](https://matplotlib.org/stable/api/_as_gen/matplotlib.figure.Figure.subplots_adjust.html)

参考リンクは追加学習用であり、今回新たにWebで確認したものではない。
