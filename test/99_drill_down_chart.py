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
    ax_main = fig_main.add_subplot(1, 1, 1)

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
    ax_detail = fig_detail.add_subplot(1, 1, 1)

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