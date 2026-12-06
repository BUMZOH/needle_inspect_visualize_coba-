"""
複数のMatplotlibグラフのクリックイベントを学習するサンプル。

1つのFigureに複数のAxesを配置し、1つのon_pick関数で
クリックされた工場と機械を特定する。

FACTORIESに工場データを追加するだけでグラフを増やせる。
棒オブジェクトを辞書のキーにすることで、工場別のif文を不要にする。
"""

import tkinter as tk
from tkinter import messagebox

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ============================================================
# 定数・工場データ
# ============================================================

MAX_COLUMNS = 3

# 工場ごとのデータを辞書にまとめ、それらをリストで管理する。
# machine_namesとalarm_countsは同じ順序・同じ要素数にする。
FACTORIES = [
    {
        "name": "FACTORY1",
        "machine_names": ["Machine 1", "Machine 2"],
        "alarm_counts": [30, 40],
        "color": "tab:blue",
    },
    {
        "name": "FACTORY2",
        "machine_names": ["Machine 3", "Machine 4"],
        "alarm_counts": [20, 35],
        "color": "tab:orange",
    },
    {
        "name": "FACTORY3",
        "machine_names": ["Machine 5", "Machine 6"],
        "alarm_counts": [25, 45],
        "color": "tab:green",
    },
]


# ============================================================
# グラフ描画
# ============================================================

def draw_chart(ax, factory):
    """1工場分の棒グラフを描画し、棒の集合（BarContainer）を返す。"""
    bars = ax.bar(
        factory["machine_names"],
        factory["alarm_counts"],
        color=factory["color"],
        picker=True,
    )
    ax.set_title(factory["name"])
    ax.set_ylabel("Count")
    ax.set_ylim(0, 50)
    ax.bar_label(bars)

    return bars


# ============================================================
# メイン処理
# ============================================================

def main():
    root = tk.Tk()
    root.title("Matplotlib Pick Event - Multiple Charts")

    # 最大3列とし、グラフ数に応じて行数を自動計算する。
    # 3個なら1行3列、6個なら2行3列となる。
    chart_count = len(FACTORIES)
    cols = min(MAX_COLUMNS, chart_count)
    rows = (chart_count + cols - 1) // cols

    root.geometry(f"1200x{400 * rows}")
    fig_main = Figure(figsize=(12, 4 * rows), dpi=100)

    # --------------------------------------------------------
    # グラフ作成とクリック判定用辞書の構築 【重要】
    # --------------------------------------------------------

    # キー：棒オブジェクト（Rectangle）
    # 値  ：(工場名, 機械名) のタプル
    bar_info = {}

    for index, factory in enumerate(FACTORIES, start=1):
        # add_subplotの位置番号は1から始まる。
        ax = fig_main.add_subplot(rows, cols, index)
        bars = draw_chart(ax, factory)

        # zipで機械名と棒オブジェクトを1つずつ組み合わせる。
        # 描画時に対応関係を登録しておけば、クリック時に
        # 工場や機械を順番に検索する必要がない。
        for machine_name, bar in zip(factory["machine_names"], bars):
            bar_info[bar] = (factory["name"], machine_name)

    fig_main.tight_layout()

    # --------------------------------------------------------
    # Tkinterへの組み込み（Canvasは1つだけ）
    # --------------------------------------------------------

    cvs_main = FigureCanvasTkAgg(fig_main, master=root)
    cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    cvs_main.draw()

    # --------------------------------------------------------
    # クリックイベント処理
    # --------------------------------------------------------

    def on_pick(event):
        # event.artistはクリックされたオブジェクト。
        # get()はキーが存在しなければNoneを返す。
        info = bar_info.get(event.artist)
        if info is None:
            return

        # タプルを2つの変数に展開する（アンパック）。
        factory_name, machine_name = info

        messagebox.showinfo(
            title="クリック通知",
            message=f"{factory_name} の {machine_name} がクリックされました。",
            parent=root,
        )

    # グラフ数に関係なくイベント登録は1回だけでよい。
    cvs_main.mpl_connect("pick_event", on_pick)

    root.mainloop()


if __name__ == "__main__":
    main()
