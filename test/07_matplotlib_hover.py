"""
【参考プログラム】

Matplotlibのホバー表示を確認するサンプル。

棒グラフにマウスポインタを重ねると、
機械番号と生産数をポップアップ表示する。
"""

import tkinter as tk

import mplcursors   # インストール必要
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


def main():
    root = tk.Tk()
    root.title("Matplotlib Hover Test")
    root.geometry("800x500")

    # ========================================================
    # グラフデータ
    # ========================================================

    machines = ["412", "413", "416", "421", "428"]
    production = [300, 400, 350, 280, 450]

    # ========================================================
    # グラフ作成
    # ========================================================

    fig_main = Figure(figsize=(8, 5), dpi=100)
    ax_main = fig_main.add_subplot(1, 1, 1)

    bars = ax_main.bar(
        machines,
        production,
        color="tab:blue",
    )

    ax_main.set_title("Production")
    ax_main.set_xlabel("Machine No.")
    ax_main.set_ylabel("Count")
    ax_main.set_ylim(0, 500)

    fig_main.tight_layout()

    # ========================================================
    # Tkinterへの組み込み
    # ========================================================

    cvs_main = FigureCanvasTkAgg(fig_main, master=root)
    cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # ========================================================
    # ホバー表示
    # ========================================================

    cursor = mplcursors.cursor(
        bars,
        hover=mplcursors.HoverMode.Transient,
    )

    def on_hover(sel):
        # マウスポインタが重なった棒のインデックスを取得する。
        index = sel.index

        # インデックスから機械番号と生産数を取得する。
        machine = machines[index]
        count = production[index]

        # ポップアップに表示する文字列を設定する。
        sel.annotation.set_text(
            f"Machine: {machine}\n"
            f"Production: {count}"
        )

    cursor.connect("add", on_hover)

    # ========================================================
    # 描画・メインループ
    # ========================================================

    cvs_main.draw()

    root.mainloop()


if __name__ == "__main__":
    main()