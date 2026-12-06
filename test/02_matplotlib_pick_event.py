
"""
Matplotlibの棒グラフのクリックイベントを学習するサンプル

学習目的：
    ・TkinterにMatplotlibのグラフを表示する。
    ・picker=Trueの役割を理解する。
    ・mpl_connect()によるイベント登録を理解する。
    ・event.artistによるクリック対象の特定方法を理解する。
    ・メッセージウィンドウを表示する。
"""

import tkinter as tk
from tkinter import messagebox

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ============================================================
# 定数
# ============================================================

MACHINE_NAMES = ["Machine 1", "Machine 2"]
ALARM_COUNTS = [30, 40]


# ============================================================
# メイン処理
# ============================================================

def main():

    # --------------------------------------------------------
    # Tkinterウィンドウの作成
    # --------------------------------------------------------

    root = tk.Tk()
    root.title("Matplotlib Pick Event")
    root.geometry("500x400")

    # --------------------------------------------------------
    # Matplotlibグラフの作成
    # --------------------------------------------------------

    fig_main = Figure(figsize=(5, 4), dpi=100)
    ax_main = fig_main.add_subplot(111)

    # picker=Trueを指定することで、
    # 棒がクリックされたときにpick_eventが発生する。
    #
    # 戻り値のbarsには、描画された棒のオブジェクトが
    # 格納されている。
    bars = ax_main.bar(
        MACHINE_NAMES,
        ALARM_COUNTS,
        color="tab:blue",
        picker=True,
    )

    ax_main.set_title("Alarm count by machine")
    ax_main.set_ylabel("Count")
    ax_main.set_ylim(0, 50)
    ax_main.bar_label(bars)

    fig_main.tight_layout()

    # --------------------------------------------------------
    # MatplotlibとTkinterの接続
    # --------------------------------------------------------

    # MatplotlibのFigureをTkinterで扱えるようにする。
    cvs_main = FigureCanvasTkAgg(fig_main, master=root)

    # 内部のTkinterウィジェットを取得して配置する。
    cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # グラフをレンダリングして表示に反映する。
    cvs_main.draw()

    # --------------------------------------------------------
    # クリックイベント処理
    # --------------------------------------------------------

    def on_pick(event):
        """
        棒グラフがクリックされたときに実行される関数。

        event：
            Matplotlibから自動的に渡されるイベント情報。
        event.artist：
            クリックされた描画オブジェクト。
        """

        # 機械名と棒のオブジェクトを1組ずつ取り出す。
        for machine_name, bar in zip(MACHINE_NAMES, bars):

            # クリックされたオブジェクトと、
            # 現在調べている棒が同一かどうかを判定する。
            #
            # isは2つの変数が同じオブジェクトを
            # 参照しているかどうかを調べる演算子。
            if event.artist is bar:

                # メッセージウィンドウを表示する。
                messagebox.showinfo(
                    title="クリック通知",
                    message=f"{machine_name} がクリックされました。",
                    parent=root,
                )

                # 対象の棒が見つかったのでループを終了する。
                break

    # --------------------------------------------------------
    # イベントの登録
    # --------------------------------------------------------

    # mpl_connect()はMatplotlibのイベントと
    # 実行する関数を関連付けるメソッド。
    #
    # "pick_event"：
    #     選択可能な描画オブジェクトがクリックされたイベント。
    #
    # on_pick：
    #     イベント発生時に実行する関数。
    #
    # on_pick()ではなくon_pickと記述する。
    # ここでは関数を実行せず、関数そのものを登録する。
    # mpl = Matplotlib
    cvs_main.mpl_connect("pick_event", on_pick)

    # --------------------------------------------------------
    # Tkinterイベントループの開始
    # --------------------------------------------------------

    root.mainloop()


if __name__ == "__main__":
    main()
