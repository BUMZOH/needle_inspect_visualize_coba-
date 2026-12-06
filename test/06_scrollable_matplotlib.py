"""
Tkinter + Matplotlib 学習用サンプル：複数グラフのスクロール表示

【学習目的】
4つの独立したグラフを縦に並べ、画面に収まらない部分を
スクロールバーまたはマウスホイールで表示する方法を学ぶ。

【ウィジェットの階層】
root
  ├─ frm_control（固定操作部分）
  └─ frm_main
       ├─ cvs_main（tk.Canvas：スクロール可能な表示領域）
       │    └─ frm_charts（create_windowで埋め込むFrame）
       │         ├─ FigureCanvasTkAgg 1
       │         ├─ FigureCanvasTkAgg 2
       │         ├─ FigureCanvasTkAgg 3
       │         └─ FigureCanvasTkAgg 4
       └─ scrollbar（縦スクロールバー）

【重要な考え方】
通常のFrameにはスクロール機能がないため、tk.Canvasを利用する。
FigureCanvasTkAggはグラフ描画用であり、外側のtk.Canvasとは役割が異なる。
外側のCanvasが内部Frameの表示位置を変えることで、全グラフが移動する。
画面外のグラフもメモリ上に残り、スクロールで再生成されるわけではない。

【実行環境】
Windows、Python、Tkinter、Matplotlib（pip install matplotlib）。
"""


import tkinter as tk
from tkinter import ttk

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


def main():
    # メインウィンドウの初期サイズは幅900、高さ700ピクセル。
    # グラフの合計高さより小さくし、スクロールが必要な状態を作る。
    root = tk.Tk()
    root.title("Scrollable Matplotlib")
    root.geometry("900x700")

    # --------------------------------------------------
    # 固定操作部分
    # --------------------------------------------------
    # rootに直接配置するため、グラフをスクロールしても移動しない。
    # padding=10はFrame内部の余白。fill="x"は横方向に広げる指定。
    frm_control = ttk.Frame(root, padding=10)
    frm_control.pack(fill="x")

    ttk.Label(
        frm_control,
        text="Factory Dashboard",
        font=("Yu Gothic UI", 16),
    ).pack(side="left")

    # --------------------------------------------------
    # スクロール領域
    # --------------------------------------------------
    # 残りの領域を占めるFrame。expand=Trueで余った領域を受け取り、
    # fill="both"で縦横ともに広がる。
    frm_main = ttk.Frame(root)
    frm_main.pack(fill="both", expand=True)

    # 外側のCanvasはグラフを描くためではなく、表示範囲を移動するため。
    # highlightthickness=0でCanvasのフォーカス用の枠をなくす。
    cvs_main = tk.Canvas(frm_main, highlightthickness=0)
    cvs_main.pack(side="left", fill="both", expand=True)

    # commandには関数そのものを渡す（括弧を付けない）。
    # スクロールバーを操作するとCanvasのyviewが呼び出される。
    # yviewはCanvasの縦方向の表示位置を操作するメソッド。
    scrollbar = ttk.Scrollbar(
        frm_main,
        orient="vertical",
        command=cvs_main.yview,
    )
    scrollbar.pack(side="right", fill="y")

    # 逆方向の連携：Canvasの表示位置が変わるとscrollbar.setが呼ばれ、
    # スクロールバーのつまみの位置と長さが更新される。
    # この2方向の設定によってCanvasとスクロールバーが同期する。
    cvs_main.configure(yscrollcommand=scrollbar.set)

    # --------------------------------------------------
    # グラフ格納用Frame
    # --------------------------------------------------
    # 4つのグラフをまとめて格納するFrame。
    # このFrameはpackせず、Canvasのアイテムとして埋め込む。
    frm_charts = ttk.Frame(cvs_main)

    # create_windowはCanvas内にウィジェットを配置するメソッド。
    # (0, 0)はCanvas内部の座標、nwはNorth West（左上）。
    # 戻り値window_idはFrameを埋め込んだCanvasアイテムの識別番号。
    # 後でこの番号を使って埋め込み領域の幅を変更する。
    window_id = cvs_main.create_window(
        (0, 0),
        window=frm_charts,
        anchor="nw",
    )

    # スクロール範囲の更新
    # Configureイベントはウィジェットのサイズや位置が変化した時に発生。
    # bboxはBounding Box（外接矩形）の略。
    # bbox("all")は全Canvasアイテムを囲む(x1, y1, x2, y2)を返す。
    # scrollregionに設定すると、表示領域より下の部分にも移動できる。
    def on_frame_configure(event):
        cvs_main.configure(scrollregion=cvs_main.bbox("all"))

    # bindでイベントと処理関数を結び付ける。
    # グラフの追加などでFrameのサイズが変化するたびに範囲を更新する。
    frm_charts.bind("<Configure>", on_frame_configure)

    # Canvasの幅にFrameの幅を合わせる
    # ウィンドウのサイズ変更に対応する。event.widthは変更後のCanvas幅。
    # itemconfigureで埋め込んだFrameの幅を変更する。
    # 高さは指定しないため、グラフ全体に必要な高さが維持される。
    def on_canvas_configure(event):
        cvs_main.itemconfigure(window_id, width=event.width)

    cvs_main.bind("<Configure>", on_canvas_configure)

    # --------------------------------------------------
    # マウスホイールによるスクロール（Windows）
    # --------------------------------------------------
    # Windowsの一般的なホイール1目盛りはdelta=120または-120。
    # 120で割って移動量を求め、符号を反転して上下方向を合わせる。
    # unitsはCanvasのスクロール単位であり、1ピクセルとは限らない。
    # 120未満の細かなdeltaはこの簡易実装では切り捨てられる。
    def on_mousewheel(event):
        cvs_main.yview_scroll(
            -int(event.delta / 120),
            "units",
        )

    # bind_allはアプリ全体にイベントを登録する。
    # グラフ上でもスクロールできるが、ComboboxやTreeviewを追加する際は
    # 他のウィジェットのホイール操作と競合しないよう注意する。
    root.bind_all("<MouseWheel>", on_mousewheel)

    # --------------------------------------------------
    # グラフ作成
    # --------------------------------------------------
    # iは0～3。各ループで独立したFigureとCanvasを1つずつ作る。
    # グラフ数を増やす場合はrange(4)の数字を変更すればよい。
    for i in range(4):
        # figsizeはインチ単位、dpiは1インチ当たりのピクセル数。
        # 初期サイズは800×300ピクセル。4個で高さ1200px＋余白となる。
        # add_subplot(111)は1行1列の1番目にAxesを作成する指定。
        fig = Figure(figsize=(8, 3), dpi=100)
        ax = fig.add_subplot(111)

        # 横軸は号機番号、縦軸はサンプルの生産数。
        # 先頭の棒だけiに応じて値を変え、工場ごとの差を表現する。
        ax.bar(
            [1, 2, 3, 4, 5],
            [50 + i * 10, 80, 65, 90, 70],
            color="tab:blue",
        )

        # タイトル、軸ラベル、縦軸の表示範囲を設定する。
        # loc="left"はタイトルの左寄せ。
        ax.set_title(f"FACTORY {i + 1}", loc="left")
        ax.set_xlabel("Machine No.")
        ax.set_ylabel("Production")
        ax.set_ylim(0, 120)

        # ラベルなどがFigure内に収まるよう余白を自動調整する。
        fig.tight_layout()

        # MatplotlibのFigureをTkinterに埋め込むための描画用Canvas。
        # master=frm_chartsにより、スクロール対象のFrameに所属する。
        cvs_chart = FigureCanvasTkAgg(
            fig,
            master=frm_charts,
        )
        # Figureの内容を描画する。
        cvs_chart.draw()

        # get_tk_widgetで実際のTkinterウィジェットを取得して配置する。
        # packの既定はside="top"なので、グラフが順番に縦に並ぶ。
        # fill="x"でFrameの幅に追従する。padx/padyは外側の余白。
        cvs_chart.get_tk_widget().pack(
            fill="x",
            padx=10,
            pady=5,
        )

    # イベントループを開始し、スクロールやサイズ変更などを処理する。
    root.mainloop()


# このファイルを直接実行した場合だけmain()を呼び出す。
if __name__ == "__main__":
    main()
