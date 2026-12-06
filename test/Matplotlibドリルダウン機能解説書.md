# Tkinter・Matplotlib ドリルダウン機能 プログラム解説書

## 1. 目的

集計グラフの棒を直接クリックし、別ウィンドウに詳細グラフを表示する方法を学ぶ。このように集計情報から詳細情報へ掘り下げる操作をドリルダウン（Drill-down）と呼ぶ。

今回はクラス化やモジュール分割を行わず、最小構成でイベント処理を理解する。

## 2. 動作仕様

- メインウィンドウ：2台の機械のアラーム発生回数の合計を棒グラフで表示する。
- 詳細ウィンドウ：選択した機械の5種類のアラーム発生回数を表示する。
- 起動時は両方のウィンドウを表示し、詳細は Machine 1 とする。
- メインの棒をクリックするたびに詳細グラフを更新する。
- 詳細ウィンドウを閉じると非表示になり、棒を再クリックすると復帰する。
- メインウィンドウを閉じるとアプリ全体が終了する。

### サンプルデータ

| アラーム | Machine 1 | Machine 2 |
| --- | ---: | ---: |
| Alarm 1 | 12 | 4 |
| Alarm 2 | 5 | 18 |
| Alarm 3 | 8 | 6 |
| Alarm 4 | 3 | 10 |
| Alarm 5 | 2 | 2 |
| 合計 | 30 | 40 |

## 3. 実行環境

Windows、Python、Tkinter、Matplotlibを使用する。Tkinterは通常のWindows版Pythonに付属する。Matplotlibは以下のコマンドでインストールする。

```bash
python -m pip install matplotlib
```

ファイル名：`test_drill_down_chart.py`

```bash
python test_drill_down_chart.py
```

## 4. プログラム全文

前回提示したサンプルの動作仕様をそのまま掲載する。

```python
"""
棒グラフのドリルダウン機能の最小サンプル

メインウィンドウ：
    機械ごとのアラーム発生回数を表示する。

詳細ウィンドウ：
    クリックした機械のアラーム別発生回数を表示する。
"""

import tkinter as tk

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ============================================================
# 定数
# ============================================================

ALARM_DATA = {
    "Machine 1": [12, 5, 8, 3, 2],
    "Machine 2": [4, 18, 6, 10, 2],
}

ALARM_NAMES = [
    "Alarm 1",
    "Alarm 2",
    "Alarm 3",
    "Alarm 4",
    "Alarm 5",
]


# ============================================================
# メイン処理
# ============================================================

def main():

    # メインウィンドウ
    root = tk.Tk()
    root.title("Main Window")
    root.geometry("500x400+100+100")

    # 詳細ウィンドウ
    win_detail = tk.Toplevel(root)
    win_detail.title("Detail Window")
    win_detail.geometry("600x400+620+100")

    # --------------------------------------------------------
    # メイングラフ
    # --------------------------------------------------------

    fig_main = Figure(figsize=(5, 4), dpi=100)
    ax_main = fig_main.add_subplot(111)

    machine_names = list(ALARM_DATA.keys())
    alarm_counts = [sum(v) for v in ALARM_DATA.values()]

    bars = ax_main.bar(
        machine_names,
        alarm_counts,
        color="tab:blue",
        picker=True,
    )

    ax_main.set_title("Alarm count by machine")
    ax_main.set_ylabel("Count")
    ax_main.set_ylim(0, 50)
    ax_main.bar_label(bars)

    fig_main.tight_layout()

    cvs_main = FigureCanvasTkAgg(fig_main, master=root)
    cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    cvs_main.draw()

    # --------------------------------------------------------
    # 詳細グラフ
    # --------------------------------------------------------

    fig_detail = Figure(figsize=(6, 4), dpi=100)
    ax_detail = fig_detail.add_subplot(111)

    cvs_detail = FigureCanvasTkAgg(
        fig_detail,
        master=win_detail,
    )
    cvs_detail.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # --------------------------------------------------------
    # 詳細グラフの更新
    # --------------------------------------------------------

    def update_detail(machine_name):

        ax_detail.clear()

        detail_bars = ax_detail.bar(
            ALARM_NAMES,
            ALARM_DATA[machine_name],
            color="tab:orange",
        )

        ax_detail.set_title(f"{machine_name} - Alarm details")
        ax_detail.set_ylabel("Count")
        ax_detail.set_ylim(0, 25)
        ax_detail.bar_label(detail_bars)

        fig_detail.tight_layout()
        cvs_detail.draw()

    # --------------------------------------------------------
    # 棒グラフのクリックイベント
    # --------------------------------------------------------

    def on_pick(event):

        for machine_name, bar in zip(machine_names, bars):

            if event.artist is bar:
                update_detail(machine_name)
                win_detail.deiconify()
                win_detail.lift()
                break

    # クリックイベントの登録
    cvs_main.mpl_connect("pick_event", on_pick)

    # 詳細ウィンドウを閉じた場合は非表示にする
    win_detail.protocol("WM_DELETE_WINDOW", win_detail.withdraw)

    # 初期表示
    update_detail("Machine 1")

    root.mainloop()


if __name__ == "__main__":
    main()
```

## 5. ウィンドウとグラフの構成

```text
root (Tk)
  └─ cvs_main (FigureCanvasTkAgg)
       └─ fig_main (Figure)
            └─ ax_main (Axes)
                 └─ 2本の棒

win_detail (Toplevel、rootの子)
  └─ cvs_detail (FigureCanvasTkAgg)
       └─ fig_detail (Figure)
            └─ ax_detail (Axes)
                 └─ 5本の棒
```

| オブジェクト | 役割 |
| --- | --- |
| Tk | メインウィンドウ |
| Toplevel | 追加ウィンドウ |
| Figure | グラフ全体の描画領域 |
| Axes | 座標軸を持つ個別のグラフ |
| FigureCanvasTkAgg | MatplotlibのFigureをTkinterに表示する橋渡し |
| Rectangle | 棒グラフの個々の棒を表す描画オブジェクト |

`add_subplot(111)` は1行1列の1番目のグラフを作成する指定である。`pack(fill=tk.BOTH, expand=True)` はキャンバスをウィンドウの空き領域に広げる。`geometry("500x400+100+100")` は幅500、高さ400、画面左上からの位置100、100を指定する。

`Tk()` は1回だけ作成し、追加ウィンドウには `Toplevel()` を使用する。両方のイベントは1つの `root.mainloop()` で処理される。

## 6. データの集計

```python
machine_names = list(ALARM_DATA.keys())
alarm_counts = [sum(v) for v in ALARM_DATA.values()]
```

辞書から機械名と各機械の合計を取り出す。結果は以下のとおり。

```python
machine_names = ["Machine 1", "Machine 2"]
alarm_counts = [30, 40]
```

辞書の挿入順序に従うため、機械名と合計値の順序は一致する。詳細グラフでは `ALARM_DATA[machine_name]` によって選択された機械の5個の値を取得する。`ALARM_NAMES` と各データの要素数・順序は一致させる必要がある。

## 7. 棒グラフのクリックイベント（最重要）

### 7.1 picker=True

```python
bars = ax_main.bar(machine_names, alarm_counts, picker=True)
```

`picker=True` によって各棒がピッキングの対象になる。棒の上でマウスボタンを押すと、Matplotlibが対象の描画オブジェクトを検出し、`pick_event` を発生させる。

`bar()` の戻り値は `BarContainer` であり、個々の棒（Rectangle）を順番に取り出せる。

### 7.2 mpl_connect()

```python
cvs_main.mpl_connect("pick_event", on_pick)
```

イベント名と、そのイベント発生時に呼び出す関数を登録する。Tkinterのボタンの `command` と似た仕組みである。

`on_pick()` と書かず `on_pick` と書くのは、今すぐ関数を実行するのではなく、関数そのものを登録するためである。イベント発生時にはMatplotlibがイベントオブジェクトを引数として渡す。

### 7.3 event.artist と is

```python
for machine_name, bar in zip(machine_names, bars):
    if event.artist is bar:
        update_detail(machine_name)
        win_detail.deiconify()
        win_detail.lift()
        break
```

`event.artist` はクリックされた描画オブジェクトである。`zip()` は機械名と棒を同じ順番で組み合わせる。

| 繰り返し | machine_name | bar |
| --- | --- | --- |
| 1回目 | Machine 1 | 1本目のRectangle |
| 2回目 | Machine 2 | 2本目のRectangle |

`is` は値の等しさではなく、同一オブジェクトかどうかを比較する。クリックされた棒と登録済みの棒が同一なら、その機械の詳細を表示する。`break` で検索を終了する。

この方法ではマウス座標から機械番号を計算する必要がない。

## 8. 詳細グラフの更新

`update_detail(machine_name)` は以下の順番で処理する。

1. `ax_detail.clear()` で既存の棒、タイトル、軸設定などを消去する。
2. `ax_detail.bar()` で選択した機械のデータを描画する。
3. タイトル、Y軸ラベル、表示範囲、棒の数値ラベルを再設定する。
4. `fig_detail.tight_layout()` で余白を調整する。
5. `cvs_detail.draw()` で画面に反映する。

`clear()` はAxesの内容を消すだけで、FigureやTkinterウィンドウを破棄しない。したがって、毎回ウィンドウやキャンバスを作り直す必要はない。

`draw()` は描画を実行する。将来、頻繁な更新が必要ならイベントループに再描画を予約する `draw_idle()` も選択肢になるが、今回は単純な `draw()` で十分である。

## 9. 詳細ウィンドウの表示管理

```python
win_detail.protocol("WM_DELETE_WINDOW", win_detail.withdraw)
```

閉じるボタンが押されたときの処理を登録する。通常の破棄処理の代わりに `withdraw()` を呼び出す。

| メソッド | 動作 |
| --- | --- |
| withdraw() | ウィンドウを非表示にする |
| deiconify() | 非表示・最小化されたウィンドウを通常表示に戻す |
| lift() | ウィンドウを前面方向へ移動する |
| destroy() | ウィンドウを破棄する |

非表示にしておけば、既存のキャンバスを再利用できる。`destroy()` したウィンドウは `deiconify()` では復帰できない。なお、前面表示の挙動はOSのウィンドウ管理にも依存する。

## 10. 関数の構成

`update_detail()` と `on_pick()` は `main()` の内部に定義している。これらの関数は外側の `main()` にある `ax_detail` や `bars` などを参照できる。この仕組みを利用することで、ウィンドウやグラフをグローバル変数にする必要がない。

末尾の `if __name__ == "__main__":` は、このファイルを直接実行したときだけ `main()` を呼び出すための記述である。

## 11. 処理フロー

```mermaid
flowchart TD
    A[アプリ起動] --> B[2つのウィンドウを作成]
    B --> C[メイングラフと初期詳細を描画]
    C --> D[イベント待機]
    D --> E[棒をクリック]
    E --> F[pick_event 発生]
    F --> G[on_pick 実行]
    G --> H[クリックされた機械を特定]
    H --> I[update_detail 実行]
    I --> J[詳細グラフを再描画]
    J --> K[詳細ウィンドウを表示]
    K --> D
```

## 12. 動作確認項目

| 操作 | 期待結果 |
| --- | --- |
| アプリ起動 | メインに30・40、詳細にMachine 1を表示 |
| Machine 2の棒をクリック | 詳細が4、18、6、10、2に切り替わる |
| Machine 1の棒をクリック | 詳細が12、5、8、3、2に戻る |
| 棒のない余白をクリック | 詳細が変化しない |
| 詳細ウィンドウを閉じる | メインは残る |
| 再度棒をクリック | 詳細ウィンドウが復帰する |
| メインウィンドウを閉じる | アプリ全体が終了する |

## 13. 実用アプリへの応用

| 集計グラフ | 詳細グラフ |
| --- | --- |
| 機械別アラーム回数 | アラーム種類別発生回数 |
| 機械別停止時間 | 停止要因別停止時間 |
| 機械別稼働時間 | 稼働状況タイムライン |
| 日別生産数 | 時間帯別生産数 |
| 機械別不良数 | 検査項目別不良数 |
| 検査項目別不良数 | 測定値のヒストグラム |

実用化時には、定数の代わりにSQLiteなどから選択機械のデータを取得する構成に変更できる。メイングラフを再描画する場合は、クリック判定に使用する `bars` も新しい棒に更新する必要がある。

### 最小サンプルとしての制約

- Y軸上限は固定値（50、25）。実データでは最大値に応じた調整が必要。
- 左クリック限定ではない。必要なら `event.mouseevent.button` で判定する。
- 発生回数0の棒は高さがないため選択しづらい。実用時には機械名クリックなどの代替操作を検討する。
- DBアクセスが長時間かかる場合はGUIの応答停止に注意する。
- ウィンドウ位置は固定値であり、画面サイズによって調整が必要。

## 14. まとめ

今回の中心技術は `picker=True`、`mpl_connect()`、`event.artist` の3つである。これらを組み合わせれば、グラフそのものを検索条件の入力インターフェースとして利用できる。

Tkinterの `Toplevel()` とMatplotlibのAxesの再描画を組み合わせることで、シンプルな構造のまま集計画面と詳細画面を連携できる。

本資料は前回のサンプルコードを変更せずに解説したものである。資料作成時にWindows上でのGUI再実行は行っていない。
