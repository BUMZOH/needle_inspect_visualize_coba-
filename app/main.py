import json
import queue
import threading
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from tkinter import messagebox
import matplotlib
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.ticker import MaxNLocator
from matplotlib.axes import Axes
from typing import Any

import kv_com

# ----------------------------------------------------------
# region: SETTINGS
# ----------------------------------------------------------
SETTINGS_DIR = Path(__file__).resolve().parent / "settings"
MAX_WORKERS = 6

# グラフ設定
matplotlib.rcParams["font.family"] = "Meiryo"

BAR_COLOR = "#0070C0"
ALARM_BAR_COLOR = "#C00000"

PLOT_COLOR = "#FFFFFF"
ALARM_PLOT_COLOR = "#FFC000"


NG_ITEMS = {
    "zenchou_ng": "全長",
    "kiriko_ng": "切粉",
    "sunpou_ng": "寸法",
    "yokoana_ng": "横穴",
    "tateana_ng": "縦穴",
    "gaikan_ng": "外観",
    "fure_ng": "フレ",
}
# endregion


# ----------------------------------------------------------
# region: FUNCTIONS
# ----------------------------------------------------------
def load_setting(filename: str) -> dict[str, Any]:
    with (SETTINGS_DIR / filename).open(encoding="utf-8-sig") as f:
        data = json.load(f)

    return {key: value for key, value in data.items() if key != "_comment"}


def read_plc(
    ip_address: str,
    process_devices: dict[str, str],
    counter_devices: dict[str, str],
) -> dict[str, int]:
    """1台分のPLCデータを取得する。GUIには触れない。"""
    result = {}

    # 加工情報: 16bit符号なし
    for key, device in process_devices.items():
        try:
            result[key] = int(kv_com.read_device_u(ip_address, device))
        except Exception as e:
            raise RuntimeError(f"{key} ({device}): {e}") from e

    # カウンタ: 32bit符号なし
    for key, device in counter_devices.items():
        try:
            result[key] = int(kv_com.read_device_d(ip_address, device))
        except Exception as e:
            raise RuntimeError(f"{key} ({device}): {e}") from e

    # 左右の合計を追加する。元の左右の値も残す。
    for key in counter_devices:
        if key.endswith("_left"):
            base = key.removesuffix("_left")
            result[base] = result[key] + result[f"{base}_right"]

    result["inspection_total"] = result["ok_total"] + result["ng_total"]

    return result


def receive_all(
    ip_addresses: dict[str, str],
    process_devices: dict[str, str],
    counter_devices: dict[str, str],
    result_queue: queue.Queue,
) -> None:
    """バックグラウンドで6台と並列通信する。"""
    try:
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            futures = {
                executor.submit(read_plc, ip, process_devices, counter_devices): (
                    machine,
                    ip,
                )
                for machine, ip in ip_addresses.items()
            }
            for future in as_completed(futures):
                machine, ip = futures[future]
                try:
                    result = future.result()
                except Exception as e:
                    result_queue.put(("error", machine, ip, str(e)))
                else:
                    result_queue.put(("result", machine, ip, result))

    except Exception as e:
        result_queue.put(("error", "全体", "", str(e)))

    finally:
        result_queue.put(("done",))


def draw_ng_chart(
    ax: Axes, result: dict[str, int], alarm_status: dict[str, bool]
) -> None:
    """1台分のNGカウントグラフを描画する。"""
    # 横軸ラベルとNGカウント
    labels = list(NG_ITEMS.values())
    values = [result[key] for key in NG_ITEMS]

    # 棒グラフの色を決定
    bar_colors = [
        ALARM_BAR_COLOR if alarm_status[key] else BAR_COLOR for key in NG_ITEMS
    ]

    # プロットエリアの色を決定
    plot_color = ALARM_PLOT_COLOR if any(alarm_status.values()) else PLOT_COLOR

    # グラフ初期化
    ax.clear()

    # 棒グラフ
    bars = ax.bar(
        labels,
        values,
        color=bar_colors,
        width=0.5,
        zorder=3,
    )

    # 棒の上部に数値を表示
    ax.bar_label(bars, padding=3, fontsize=10)

    # プロットエリアの背景色
    ax.set_facecolor(plot_color)

    # 縦軸の範囲
    ax.set_ylim(0, max(50, max(values) * 1.2))

    # 縦軸を整数表示
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))

    # 横方向のグリッド線
    ax.grid(
        axis="y",
        color="#DDDDDD",
        linewidth=0.8,
        zorder=0,
    )

    # グラフの枠線
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color("#CCCCCC")

    # 目盛りの設定
    ax.tick_params(axis="both", length=0, labelsize=11, labelcolor="white")


def draw_machine_info(ax: Axes, machine: str, part_number: str, lot_no: str) -> None:
    """グラフ上部に設備情報を描画する。"""
    machine_no = machine.removeprefix("machine_")

    # 1.設備名
    ax.text(
        0.00,
        1.22,
        f"【{machine_no}】号機",
        transform=ax.transAxes,
        fontsize=18,
        color="white",
        fontweight="bold",
        ha="left",
        va="center",
    )

    # 2.仕掛かり品番
    ax.text(
        0.25,
        1.22,
        f"仕掛品番:{part_number}",
        transform=ax.transAxes,
        fontsize=14,
        color="white",
        ha="left",
        va="center",
    )

    # 3.Lot No
    ax.text(
        0.65,
        1.22,
        f"Lot No:{lot_no}",
        transform=ax.transAxes,
        fontsize=14,
        color="white",
        ha="left",
        va="center",
    )

    # 4.放電加工日
    ax.text(
        0.00,
        1.07,
        "放電加工日:2026/12/25",
        transform=ax.transAxes,
        fontsize=14,
        color="white",
        ha="left",
        va="center",
    )

    # 5.放電号機
    ax.text(
        0.37,
        1.07,
        "放電号機:999",
        transform=ax.transAxes,
        fontsize=14,
        color="white",
        ha="left",
        va="center",
    )

    # 6.NG合計 / 合計
    ax.text(
        0.65,
        1.07,
        "NG=155/合計=123456",
        transform=ax.transAxes,
        fontsize=14,
        color="white",
        ha="left",
        va="center",
    )


def check_alarm(
    result: dict[str, int],
    alarm_condition: dict[str, int],
) -> dict[str, bool]:
    """NG項目ごとのアラーム判定を行う。"""
    alarm_status = {}

    for key in NG_ITEMS:
        alarm_status[key] = result[key] >= alarm_condition[key]

    return alarm_status


def get_part_number(
    machine: str,
    part_number_code: int,
    part_numbers: dict[str, dict[str, str]],
) -> str:
    """設備名と品番管理番号から仕掛品番を取得する。"""

    return part_numbers.get(machine, {}).get(str(part_number_code), "UNKNOWN")


def get_lot_no(result: dict[str, int]) -> str:
    """NC加工情報からLot Noを生成する。"""
    year = result["nc_kakoubi_year"]
    month = result["nc_kakoubi_month"]
    day = result["nc_kakoubi_day"]
    machine_no = result["nc_machine_no"]
    haraidashi = result["nc_haraidashi"]

    return f"{year % 100:02d}{month:02d}{day:02d}" f"-{machine_no:03d}-{haraidashi:01d}"


# endregion


# ----------------------------------------------------------
# region: MAIN PROCESS
# ----------------------------------------------------------
def main() -> None:
    root = tk.Tk()
    root.title("直噴ニードル検査機 - 通信テスト")
    root.geometry("1400x900")

    try:
        ip_addresses = load_setting("ip_address.json")
        process_devices = load_setting("process_info_device.json")
        counter_devices = load_setting("counter_device.json")
        alarm_condition = load_setting("alarm_condition.json")
        part_numbers = load_setting("part_number.json")

    except (OSError, ValueError, AttributeError) as e:
        messagebox.showerror(
            "設定ファイルエラー", f"{type(e).__name__}\n\n{e}", parent=root
        )
        root.destroy()
        return

    # APPLICATION STATE ----------
    result_queue = queue.Queue()
    receiving = False
    success_count = 0
    error_count = 0

    # region: CALLBACK FUNCTIONS ----------
    def start_receive() -> None:
        nonlocal receiving, success_count, error_count

        if receiving:
            return

        receiving = True
        success_count = error_count = 0
        receive_button.config(state=tk.DISABLED)
        status.set("データ受信中...")
        print("\n========== データ受信開始 ==========", flush=True)

        threading.Thread(
            target=receive_all,
            args=(ip_addresses, process_devices, counter_devices, result_queue),
            daemon=True,
        ).start()

    def poll_queue() -> None:
        nonlocal receiving, success_count, error_count

        while True:
            try:
                message = result_queue.get_nowait()
            except queue.Empty:
                break

            kind = message[0]

            if kind == "done":
                receiving = False
                receive_button.config(state=tk.NORMAL)
                summary = f"受信完了: 成功{success_count}台 / エラー{error_count}件"
                status.set(summary)
                print(f"========== {summary} ==========", flush=True)
                continue

            _, machine, ip, payload = message
            print(f"\n[{machine}] {ip}", flush=True)

            if kind == "error":
                error_count += 1
                print(f"通信・データ取得エラー: {payload}", flush=True)

            else:
                success_count += 1

                for key, value in payload.items():
                    print(f"   {key}: {value}")

                # 対象設備のグラフを更新
                if machine in axes:
                    alarm_status = check_alarm(payload, alarm_condition)
                    part_number = get_part_number(
                        machine, payload["part_number_code"], part_numbers
                    )
                    lot_no = get_lot_no(payload)

                    draw_ng_chart(axes[machine], payload, alarm_status)
                    draw_machine_info(axes[machine], machine, part_number, lot_no)

                    canvas.draw_idle()

        root.after(100, poll_queue)

    def on_close() -> None:
        if receiving:
            messagebox.showinfo(
                "通信中", "データ受信完了後に閉じてください。", parent=root
            )
        else:
            root.destroy()

    # endregion

    # region: GUI LAYOUT ----------
    # ヘッダーフレーム
    header_frame = tk.Frame(root)
    header_frame.pack(fill=tk.X, padx=10, pady=5)

    # タイトル
    title_label = tk.Label(
        header_frame,
        text="■ 直噴ニードル検査機 NGカウント表示",
        font=("Meiryo", 24),
    )
    title_label.pack(side=tk.LEFT, padx=10)

    # データ受信ボタン
    receive_button = tk.Button(
        header_frame,
        text="データ受信",
        command=start_receive,
        font=("Meiryo", 14),
        width=20,
    )
    receive_button.pack(side=tk.RIGHT, pady=10)

    # ステータスラベル
    status = tk.StringVar(value="待機中")
    tk.Label(header_frame, textvariable=status, font=("Meiryo", 14)).pack(
        side=tk.RIGHT, padx=10
    )

    # Figureの生成
    fig = Figure(
        figsize=(14, 8),
        dpi=100,
        facecolor="#383838",
    )

    # Axesの生成と初期描画
    axes: dict[str, Axes] = {}  # 設備名と対象グラフ(ax)を保持

    # 初期表示用データ
    initial_result: dict[str, int] = {key: 0 for key in NG_ITEMS}
    initial_alarm_status = check_alarm(initial_result, alarm_condition)

    for i, machine in enumerate(ip_addresses, start=1):
        ax = fig.add_subplot(3, 2, i)
        axes[machine] = ax

        draw_ng_chart(ax, initial_result, initial_alarm_status)
        draw_machine_info(ax, machine, "UNKNOWN", "UNKNOWN")

    # グラフ周囲の余白調整
    fig.tight_layout(pad=2.0)

    # Tkinterへの埋め込み
    canvas = FigureCanvasTkAgg(fig, master=root)
    canvas.draw()

    canvas.get_tk_widget().pack(
        fill=tk.BOTH,
        expand=True,
        padx=10,
        pady=10,
    )
    # endregion

    root.protocol("WM_DELETE_WINDOW", on_close)

    root.after(100, poll_queue)

    root.mainloop()


# endregion

# ----------------------------------------------------------
# region: ENTRY POINT
# ----------------------------------------------------------
if __name__ == "__main__":
    main()

# endregion
