"""
複数のMatplotlibグラフのクリックイベントを学習するサンプル。

1つのFigureに2つのAxesを配置し、1つのon_pick関数で
クリックされた工場と機械を特定する。
"""

import tkinter as tk
from tkinter import messagebox

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ============================================================
# 定数
# ============================================================

FACTORY1_MACHINE_NAMES = ["Machine 1", "Machine 2"]
FACTORY1_ALARM_COUNTS = [30, 40]

FACTORY2_MACHINE_NAMES = ["Machine 3", "Machine 4"]
FACTORY2_ALARM_COUNTS = [20, 35]


# ============================================================
# メイン処理
# ============================================================

def main():
    root = tk.Tk()
    root.title("Matplotlib Pick Event - Two Charts")
    root.geometry("1000x400")

    # --------------------------------------------------------
    # 1つのFigureに2つのAxesを作成する。
    # 121：1行2列の1番目、122：1行2列の2番目
    # --------------------------------------------------------

    fig_main = Figure(figsize=(10, 4), dpi=100)
    ax_factory1 = fig_main.add_subplot(121)
    ax_factory2 = fig_main.add_subplot(122)

    # FACTORY1の棒グラフ
    bars_factory1 = ax_factory1.bar(
        FACTORY1_MACHINE_NAMES,
        FACTORY1_ALARM_COUNTS,
        color="tab:blue",
        picker=True,
    )
    ax_factory1.set_title("FACTORY1")
    ax_factory1.set_ylabel("Count")
    ax_factory1.set_ylim(0, 50)
    ax_factory1.bar_label(bars_factory1)

    # FACTORY2の棒グラフ
    bars_factory2 = ax_factory2.bar(
        FACTORY2_MACHINE_NAMES,
        FACTORY2_ALARM_COUNTS,
        color="tab:orange",
        picker=True,
    )
    ax_factory2.set_title("FACTORY2")
    ax_factory2.set_ylabel("Count")
    ax_factory2.set_ylim(0, 50)
    ax_factory2.bar_label(bars_factory2)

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
        # event.artistはクリックされた棒のオブジェクト。
        # event.artist.axesは、その棒が所属するAxes。
        # isを使って、どちらのAxesに所属するかを判定する。
        if event.artist.axes is ax_factory1:
            factory_name = "FACTORY1"
            machine_names = FACTORY1_MACHINE_NAMES
            bars = bars_factory1

        elif event.artist.axes is ax_factory2:
            factory_name = "FACTORY2"
            machine_names = FACTORY2_MACHINE_NAMES
            bars = bars_factory2

        else:
            return

        # 対象工場の棒だけを調べ、機械名を特定する。
        for machine_name, bar in zip(machine_names, bars):
            if event.artist is bar:
                messagebox.showinfo(
                    title="クリック通知",
                    message=f"{factory_name} の {machine_name} がクリックされました。",
                    parent=root,
                )
                break

    # 2つのAxesが同じCanvasにあるため、イベント登録は1回でよい。
    cvs_main.mpl_connect("pick_event", on_pick)

    root.mainloop()


if __name__ == "__main__":
    main()
