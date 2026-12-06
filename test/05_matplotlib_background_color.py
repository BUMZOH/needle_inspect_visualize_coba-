"""
Matplotlibのプロットエリアの背景色を変更するサンプル

TkinterにMatplotlibの棒グラフを組み込み、
2つのボタンでプロットエリアの背景色を切り替える。

    白色ボタン：通常状態
    黄色ボタン：注意状態

グラフのデータや軸の設定は変更せず、
set_facecolor()によって背景色だけを変更する。

背景色の変更後はdraw()によってグラフを再描画する。
"""

import tkinter as tk
from tkinter import ttk

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ============================================================
# 定数
# ============================================================

# グラフ表示用のサンプルデータ
MACHINE_NAMES = ["Machine 1", "Machine 2"]
ALARM_COUNTS = [30, 40]

# プロットエリアの背景色
NORMAL_COLOR = "white"
ALERT_COLOR = "yellow"


# ============================================================
# メイン処理
# ============================================================

def main():

    # --------------------------------------------------------
    # メインウィンドウの作成
    # --------------------------------------------------------

    root = tk.Tk()
    root.title("Matplotlib Background Color")
    root.geometry("600x500")

    # --------------------------------------------------------
    # ボタン配置用フレームの作成
    # --------------------------------------------------------

    frm_buttons = ttk.Frame(root)
    frm_buttons.pack(fill=tk.X, pady=10)

    # --------------------------------------------------------
    # グラフの作成
    # --------------------------------------------------------

    fig_main = Figure(figsize=(5, 4), dpi=100)

    ax_main = fig_main.add_subplot(111)

    bars = ax_main.bar(
        MACHINE_NAMES,
        ALARM_COUNTS,
        color="tab:blue",
    )

    ax_main.set_title("Alarm count by machine")
    ax_main.set_ylabel("Count")
    ax_main.set_ylim(0, 50)
    ax_main.bar_label(bars)

    # 起動時のプロットエリアの背景色を白色にする。
    ax_main.set_facecolor(NORMAL_COLOR)

    fig_main.tight_layout()

    # --------------------------------------------------------
    # Tkinterへのグラフの組み込み
    # --------------------------------------------------------

    cvs_main = FigureCanvasTkAgg(fig_main, master=root)

    cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    cvs_main.draw()

    # --------------------------------------------------------
    # 背景色を変更する関数
    # --------------------------------------------------------

    def change_background_color(color):

        # Axesの背景色を変更する。
        # グラフのデータや軸の設定はそのまま維持される。
        ax_main.set_facecolor(color)

        # 変更内容を画面に反映するために再描画する。
        cvs_main.draw()

    # --------------------------------------------------------
    # ボタンの作成
    # --------------------------------------------------------

    btn_white = ttk.Button(
        frm_buttons,
        text="白色（通常）",
        command=lambda: change_background_color(NORMAL_COLOR),
    )
    btn_white.pack(side=tk.LEFT, padx=10)

    btn_yellow = ttk.Button(
        frm_buttons,
        text="黄色（注意）",
        command=lambda: change_background_color(ALERT_COLOR),
    )
    btn_yellow.pack(side=tk.LEFT, padx=10)

    # --------------------------------------------------------
    # イベントループの開始
    # --------------------------------------------------------

    root.mainloop()


if __name__ == "__main__":
    main()