# TkinterにおけるMatplotlibのFigure生成方式と終了処理の比較

## 1. はじめに

TkinterにMatplotlibを組み込む場合、Figureの生成方法には主に次の2種類がある。

- pyplotを経由する方式（`plt.subplots()` など）
- Figureクラスから直接生成する方式（`Figure()`）

以前の開発では前者を使用し、ウィンドウを閉じてもPythonプログラムが終了しない問題への対策として、明示的な終了処理を追加していた。現在は後者を採用しており、ユーザーの実際の開発環境では終了できない問題は発生していない。

本資料では、現在の方式がTkinterへの組み込みに適している理由を整理する。過去の方式は直前のチャットで説明された構成に基づく再構成であり、当時の原本コードや実行ログを本資料作成時に再確認したものではない。終了不良の根本原因については推測を含む。

## 2. 過去の方式：pyplotを経由する

```python
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

fig_main, ax_main = plt.subplots(figsize=(6, 4), dpi=100)
```

`plt.subplots()` はFigureとAxesを生成する便利な関数である。ただし、単にオブジェクトを生成するだけでなく、pyplotのFigure管理機構にFigure Managerを登録する。

Figure Managerは、バックエンドに応じてFigureの表示やウィンドウの管理を担当する。GUIバックエンドでは、通常、独立したグラフウィンドウを扱うための仕組みも生成される。TkAggでは別のTkウィンドウが生成され、非対話モードでは通常非表示となる。

そのFigureをさらに自分で作成したTkinterウィンドウに組み込む。

```python
cvs_main = FigureCanvasTkAgg(fig_main, master=root)
cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)
cvs_main.draw()
```

この場合、pyplotによる管理と、自分で作成したTkinterウィンドウによる管理が併存する。Figureを新しいCanvasに関連付けても、既存のpyplotのFigure Managerが自動的に登録解除されるわけではない。

## 3. 現在の方式：Figureを直接生成する

```python
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

fig_main = Figure(figsize=(6, 4), dpi=100)
ax_main = fig_main.add_subplot(1, 1, 1)
```

Figureを直接生成した場合、通常はpyplotのFigure管理機構に登録されない。独立したGUIウィンドウを生成するためのFigure Managerも、この操作だけでは作成されない。

```python
cvs_main = FigureCanvasTkAgg(fig_main, master=root)
cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)
cvs_main.draw()
```

グラフを表示する場所を最初から自分で作成したTkinterウィンドウに限定できる。

## 4. 構造の比較

### 過去の方式（TkAggを使用した場合の概念図）

```text
plt.subplots()
    ├── pyplotの管理機構
    │       └── Figure Manager
    │               └── 元のCanvas・GUIウィンドウ
    └── Figure / Axes
            └── 新たに作成したFigureCanvasTkAgg
                    └── 自分で作成したTkinterウィンドウ
```

### 現在の方式

```text
Figure()
    └── Figure / Axes
            └── FigureCanvasTkAgg
                    └── 自分で作成したTkinterウィンドウ
```

図は管理関係を説明するための概念図であり、実際のPythonオブジェクト間の参照関係をすべて表現したものではない。

現在の方式では、アプリが必要としないpyplot側のウィンドウ管理を介さずに済む。

## 5. 過去に発生した終了不良の推定原因

過去には、ウィンドウ右上の×ボタンを押してもPythonプログラムが正常に終了しない問題があったとされる。

考えられる原因の一つは、pyplotによって生成されたFigure ManagerやGUIウィンドウの管理状態が残っていたことである。

```text
自分で作成したTkinterウィンドウを閉じる
    ↓
pyplot側のFigure ManagerやGUI資源が残る可能性
    ↓
バックエンドやイベントループの状態によって終了に影響する可能性
```

ただし、Figure Managerの登録が残っていることだけでPythonプロセスが必ず終了しなくなるわけではない。通常、pyplotにはプロセス終了時の後処理もある。GUIバックエンド、Matplotlibのバージョン、イベントループ、スレッドなどの条件によって挙動は異なる。

当時の対策で問題が解消したという直前のチャットの説明と、現在は問題が発生していないというユーザーの報告は、この推測と矛盾しない。しかし、原因を厳密に証明したものではない。

## 6. 過去の終了処理

```python
def on_close():
    plt.close(fig_main)
    root.destroy()


root.protocol("WM_DELETE_WINDOW", on_close)
root.mainloop()
```

| 処理 | 役割 |
| --- | --- |
| `plt.close(fig_main)` | pyplotで管理されているFigure Managerを閉じ、管理対象から解除する |
| `root.destroy()` | Tkinterのウィンドウと配下のウィジェットを破棄する |
| `root.protocol("WM_DELETE_WINDOW", on_close)` | ウィンドウの終了要求に独自の処理を登録する |
| `root.mainloop()` | Tkinterのイベントループを開始する |

`protocol()` で標準の終了処理を置き換えた場合は、コールバック内で必要な終了処理を行う。

`plt.close()` は任意のFigureオブジェクトを強制的にメモリから削除する関数ではない。pyplotの管理対象でないFigureに対しては通常何もしない。

## 7. 現在の終了処理

単純なグラフ表示アプリであれば、次のコードで十分である。

```python
root.mainloop()
```

ウィンドウ右上の×ボタンによるTkinterの標準終了処理でウィンドウが破棄され、イベントループから戻る。ほかにプロセスを維持する処理がなければPythonも終了する。

現在の方式ではpyplotの管理対象となるFigureを生成していないため、`plt.close(fig_main)` を実行する目的でpyplotを追加インポートする必要はない。

ただし、PLC通信、バックグラウンドスレッド、タイマー、DB接続などを使用するアプリでは、必要に応じて独自の終了処理を実装する。

## 8. 過去の方式のサンプル

ファイル名例：`test_matplotlib_pyplot_in_tkinter.py`

```python
import tkinter as tk

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


def main():
    root = tk.Tk()
    root.title("Matplotlib - pyplot")
    root.geometry("600x400")

    # pyplot経由でFigureとAxesを生成する。
    fig_main, ax_main = plt.subplots(figsize=(6, 4), dpi=100)

    ax_main.bar(["412", "413", "416"], [300, 400, 350])
    ax_main.set_title("Production")
    ax_main.set_xlabel("Machine No.")
    ax_main.set_ylabel("Count")
    fig_main.tight_layout()

    # Tkinterへの組み込み
    cvs_main = FigureCanvasTkAgg(fig_main, master=root)
    cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    cvs_main.draw()

    # pyplot側とTkinter側の終了処理
    def on_close():
        plt.close(fig_main)
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
```

## 9. 現在の方式のサンプル（推奨）

ファイル名例：`test_matplotlib_figure_in_tkinter.py`

```python
import tkinter as tk

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


def main():
    root = tk.Tk()
    root.title("Matplotlib - Figure")
    root.geometry("600x400")

    # FigureとAxesを直接生成する。
    fig_main = Figure(figsize=(6, 4), dpi=100)
    ax_main = fig_main.add_subplot(1, 1, 1)

    ax_main.bar(["412", "413", "416"], [300, 400, 350])
    ax_main.set_title("Production")
    ax_main.set_xlabel("Machine No.")
    ax_main.set_ylabel("Count")
    fig_main.tight_layout()

    # Tkinterへの組み込み
    cvs_main = FigureCanvasTkAgg(fig_main, master=root)
    cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    cvs_main.draw()

    # Tkinterの標準終了処理を使用する。
    root.mainloop()


if __name__ == "__main__":
    main()
```

両サンプルは比較のために再構成したもので、過去の原本ではない。Windows実機での比較実行は行っていない。

## 10. pyplotの管理状態を確認する実験

```python
import matplotlib.pyplot as plt
from matplotlib.figure import Figure

print(plt.get_fignums())

fig1 = Figure()
print(plt.get_fignums())

fig2, ax2 = plt.subplots()
print(plt.get_fignums())

plt.close(fig2)
print(plt.get_fignums())
```

新規Pythonプロセスでの想定結果：

```text
[]
[]
[1]
[]
```

`get_fignums()` はpyplotが管理しているFigureの番号を取得する。直接生成したFigureが存在しないという意味ではなく、pyplotの管理対象に含まれていないという意味である。

## 11. 比較表

| 比較項目 | 過去の方式 | 現在の方式 |
| --- | --- | --- |
| Figure生成 | `plt.subplots()` | `Figure()` |
| Axes生成 | Figureと同時 | `add_subplot()` |
| pyplotの管理機構 | 使用する | 通常使用しない |
| GUI用Figure Manager | バックエンドに応じて生成 | 直接生成時は不要 |
| Tkinterへの組み込み | FigureCanvasTkAgg | FigureCanvasTkAgg |
| 描画機能 | Axesのメソッド | 同じ |
| pyplot側の終了処理 | 必要に応じて実施 | 原則不要 |
| ウィンドウ管理 | pyplotとTkinterが併存し得る | Tkinter中心 |
| 組み込みアプリの保守性 | 管理関係に注意が必要 | 比較的シンプル |

## 12. 現在の方式が優れている理由

### 12.1 不要な管理機構を介さない

Tkinterアプリでは、ウィンドウの作成・配置・終了をアプリ自身で管理する。独立したグラフウィンドウを管理するpyplotの機能は必須ではない。

### 12.2 終了処理がシンプルになる

pyplotのFigure Managerを生成しないため、その管理を解除するための終了処理も不要になる。終了時に考慮する対象が減る。

### 12.3 複数のグラフやウィンドウを管理しやすい

各FigureとCanvasを明示的な変数で管理できる。複数のFigureやAxesを扱う場合にも、どのオブジェクトを操作しているか明確になる。ただし、pyplot経由でも明示的な変数管理は可能である。

### 12.4 役割分担が明確になる

| オブジェクト | 役割 |
| --- | --- |
| `root` | Tkinterのウィンドウ・イベントループ |
| `fig_main` | Figure全体の管理・内部レイアウト |
| `ax_main` | 棒グラフや軸ラベルなどの描画設定 |
| `cvs_main` | Matplotlibの描画とTkinterとの連携 |
| `cvs_main.get_tk_widget()` | Tkinter上のウィジェット配置 |

### 12.5 KISSの原則に適している

コードの行数だけでなく、内部の管理関係をシンプルにすることが重要である。問題を回避する処理を追加するより、不要な管理機構を最初から使用しない設計のほうが理解しやすい。

ただし、直接生成方式があらゆる用途で優れているという意味ではない。Jupyter Notebookや簡単なデータ分析ではpyplotが便利である。また、直接生成によって描画速度やメモリ使用量が必ず改善するとは断定できない。

## 13. 今後の開発方針

Tkinterアプリでは以下を標準とする。

```python
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
```

```python
fig_main = Figure(figsize=(6, 4), dpi=100)
ax_main = fig_main.add_subplot(1, 1, 1)

# グラフ描画・設定
ax_main.bar(machines, production)

# グラフ内部の配置調整
fig_main.tight_layout()

# Tkinterへの組み込み
cvs_main = FigureCanvasTkAgg(fig_main, master=root)
cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)
cvs_main.draw()
```

単純なグラフ表示アプリでは標準終了処理を使用する。独自の終了処理は、実際に解放・停止すべき資源がある場合に追加する。

終了不良が再発した場合は、pyplotの使用有無だけでなく、通信処理、非デーモンスレッド、タイマー、GUIイベントループなども調査する。

## 14. まとめ

現在のFigure直接生成方式は、Tkinterにグラフを組み込むという目的に対して、管理構造がよりシンプルである。

過去の終了不良がpyplotの管理機構に起因していた可能性はあるが、根本原因は未確定である。一方、現在の開発環境で終了不良が発生していないことは、ユーザーによる実際の動作確認結果である。

今後も現在の方式を採用し、必要性が確認できない終了処理は追加しない方針とする。

## 15. 参考資料

- [Matplotlib公式：Embedding in Tk](https://matplotlib.org/stable/gallery/user_interfaces/embedding_in_tk_sgskip.html)
- [Matplotlib公式：Application interfaces](https://matplotlib.org/stable/users/explain/figure/api_interfaces.html)
- [Matplotlib公式：pyplot.close](https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.close.html)
- [Matplotlib公式：pyplot.get_fignums](https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.get_fignums.html)

参考リンクは追加学習用であり、本資料作成時にWeb上の最新版を再確認したものではない。
