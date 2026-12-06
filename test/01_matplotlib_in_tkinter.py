"""
TkinterにMatplotlibのグラフを表示する最小サンプル

学習目的：
    ・FigureとAxesの役割を理解する。
    ・FigureCanvasTkAggの役割を理解する。
    ・get_tk_widget()の役割を理解する。
    ・draw()の役割を理解する。
"""

import tkinter as tk

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Agg は Anti-Grain Geometry（図形を滑らかに描画する技術）の略
# Anti-Grain Geometryは、C++で開発された高品質な2Dグラフィックス描画ライブラリ
# Matplotlibでは、グラフをピクセル画像に変換するレンダリングエンジンとして使用されている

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
    root.title("Matplotlib in Tkinter")
    root.geometry("500x400")

    # --------------------------------------------------------
    # Matplotlibグラフの作成
    # --------------------------------------------------------

    # Figure：グラフ全体を収容する領域
    # figsizeはインチ単位、dpiは1インチあたりのピクセル数
    fig_main = Figure(figsize=(5, 4), dpi=100)

    # Axes：実際にグラフを描画する領域
    # 111は1行1列の1番目という意味
    ax_main = fig_main.add_subplot(111)

    # 棒グラフを作成する
    bars = ax_main.bar(
        MACHINE_NAMES,
        ALARM_COUNTS,
        color="tab:blue",
    )

    ax_main.set_title("Alarm count by machine")
    ax_main.set_ylabel("Count")
    ax_main.set_ylim(0, 50)
    ax_main.bar_label(bars)

    fig_main.tight_layout()

    # --------------------------------------------------------
    # MatplotlibとTkinterの接続
    # --------------------------------------------------------

    # FigureCanvasTkAggはMatplotlibのFigureを
    # Tkinter上に表示するための橋渡しをするクラス。
    #
    # fig_main：
    #     表示対象となるMatplotlibのFigure
    #
    # master=root：
    #     グラフを配置する親ウィンドウ
    #
    # この処理でTkinter用のCanvasが内部に作成される。
    # ただし、この時点ではまだ配置も描画もしていない。
    cvs_main = FigureCanvasTkAgg(fig_main, master=root)

    # get_tk_widget()はFigureCanvasTkAggが内部に持っている
    # Tkinterのウィジェット（Canvas）を取得するメソッド。
    #
    # 取得したウィジェットに対してpack()を実行することで、
    # Tkinterウィンドウ内に配置する。
    #
    # fill=tk.BOTH：
    #     横方向と縦方向の両方に領域を広げる。
    #
    # expand=True：
    #     親ウィンドウ内の余った領域を割り当てる。
    cvs_main.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    # Figureの内容をレンダリングし、
    # TkinterのCanvasに描画結果を反映する。
    #
    # グラフのデータや設定を変更した場合にも、
    # draw()を実行することで表示内容を更新できる。
    cvs_main.draw()

    # --------------------------------------------------------
    # Tkinterイベントループの開始
    # --------------------------------------------------------

    root.mainloop()


if __name__ == "__main__":
    main()