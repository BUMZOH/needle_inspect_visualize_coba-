import json
import queue
import threading
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from tkinter import messagebox
from typing import Any

# 要インストールモジュール
import keyboard
import matplotlib
import pygame
import pythoncom
from matplotlib.axes import Axes
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

# オリジナルモジュール
import kv_com
import database
import excel_manager

# ----------------------------------------------------------
# region: SETTINGS
# ----------------------------------------------------------
SETTINGS_DIR = Path(__file__).resolve().parent / "settings"
SOUNDS_DIR = Path(__file__).resolve().parent / "sounds"

MAX_WORKERS = 6

# グラフ設定
matplotlib.rcParams["font.family"] = "Meiryo"

BACKGROUND_COLOR = "#383838"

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
    """JSON設定ファイルを読み込み、コメント項目を除いた辞書を返す。"""
    with (SETTINGS_DIR / filename).open(encoding="utf-8-sig") as f:
        data = json.load(f)

    return {key: value for key, value in data.items() if key != "_comment"}


def read_plc(
    ip_address: str,
    process_devices: dict[str, str],
    counter_devices: dict[str, str],
    auto_running_device: str,
) -> dict[str, int] | None:
    """1台分のPLCデータを取得する。GUIには触れない。"""

    # 自動運転状態の確認
    auto_running = int(kv_com.read_device_u(ip_address, auto_running_device))
    if auto_running == 0:
        return None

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

    # 受信終了時の自動運転の確認(受信中に変更される恐れがあるため)
    auto_running = int(kv_com.read_device_u(ip_address, auto_running_device))
    if auto_running == 0:
        return None

    return result


def receive_all(
    ip_addresses: dict[str, str],
    process_devices: dict[str, str],
    counter_devices: dict[str, str],
    auto_running_device: str,
    part_numbers: dict[str, dict[str, str]],
    alarm_condition: dict[str, int],
    excel_settings: dict[str, Any],
    result_queue: queue.Queue,
) -> None:
    """バックグラウンドで6台と並列通信する。"""

    try:
        with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
            # futuresはキーがFutureオブジェクト、値が(machine, ip)のタプルの辞書
            futures = {
                executor.submit(
                    read_plc, ip, process_devices, counter_devices, auto_running_device
                ): (
                    machine,
                    ip,
                )
                for machine, ip in ip_addresses.items()
            }

            # 受信処理(完了順)
            for future in as_completed(futures):
                machine, ip = futures[future]
                try:
                    result = future.result()

                except Exception as e:
                    result_queue.put(("error", machine, ip, str(e)))

                else:
                    # 自動運転停止中は処理をスキップ
                    if result is None:
                        print(f"[{machine}] 自動運転停止中", flush=True)
                        continue

                    inspection_data = create_inspection_data(
                        machine, result, part_numbers, datetime.now()
                    )

                    try:
                        database.upsert_result(inspection_data)
                    except Exception as e:
                        print(f"[{machine}] DB書き込みエラー: {e}", flush=True)

                    # 異常判定
                    alarm_status = check_alarm(inspection_data, alarm_condition)

                    # 異常履歴の登録
                    new_alarm = False
                    try:
                        new_alarm = register_alarm_history(
                            inspection_data,
                            alarm_status,
                            alarm_condition,
                            excel_settings,
                        )
                        print(f"[{machine}] 新規異常: {new_alarm}", flush=True)

                    except Exception as e:
                        print(f"[{machine}] 異常履歴登録エラー: {e}", flush=True)

                    result_queue.put(
                        (
                            "result",
                            machine,
                            ip,
                            inspection_data,
                            alarm_status,
                            new_alarm,
                        )
                    )

    except Exception as e:
        result_queue.put(("error", "全体", "", str(e)))

    finally:
        result_queue.put(("done",))


def draw_ng_chart(
    ax: Axes, result: dict[str, int | str], alarm_status: dict[str, bool]
) -> None:
    """1台分のNGカウントグラフを描画する。"""

    # 横軸ラベルとNGカウント
    labels = list(NG_ITEMS.values())
    values = [int(result[key]) for key in NG_ITEMS]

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
    ax.bar_label(bars, padding=3, fontsize=14)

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
    ax.tick_params(axis="x", length=0, labelsize=14, labelcolor="white")
    ax.tick_params(axis="y", length=0, labelsize=10, labelcolor="white")


def draw_machine_info(
    ax: Axes,
    machine: str,
    part_number: str,
    lot_no: str,
    houden_kakoubi: str,
    houden_machine_no: int | str,
    ng_total: int,
    inspection_total: int,
) -> None:
    """グラフ上部に設備情報を描画する。"""

    machine_no = machine.removeprefix("machine_")

    # 1.設備名
    ax.text(
        -0.02,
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
        0.33,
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
        f"放電加工日:{houden_kakoubi}",
        transform=ax.transAxes,
        fontsize=14,
        color="white",
        ha="left",
        va="center",
    )

    # 5.放電号機
    ax.text(
        0.33,
        1.07,
        f"放電号機:{houden_machine_no}",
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
        f"NG={ng_total} / 合計={inspection_total}",
        transform=ax.transAxes,
        fontsize=14,
        color="white",
        ha="left",
        va="center",
    )


def check_alarm(
    result: dict[str, int | str],
    alarm_condition: dict[str, int],
) -> dict[str, bool]:
    """NG項目ごとのアラーム判定を行う。"""

    alarm_status = {}

    for key in NG_ITEMS:
        alarm_status[key] = int(result[key]) >= alarm_condition[key]

    return alarm_status


def create_excel_data(
    alarm_data: dict[str, int | str],
) -> dict[str, Any]:
    """異常履歴データからExcel転記用データを生成する。"""

    # copy しないと元のデータが上書きされるので注意
    # (alarm_dataの要素はイミュータブルなので deepcopy 不要)
    excel_data = alarm_data.copy()

    excel_data["detected_at"] = datetime.strptime(
        str(alarm_data["detected_at"]),
        "%Y-%m-%d %H:%M:%S",
    )

    excel_data["inspect_machine_no"] = f"{alarm_data['inspect_machine_no']}号機"

    excel_data["inspection_item"] = NG_ITEMS[str(alarm_data["inspection_item"])]

    return excel_data


def register_alarm_history(
    inspection_data: dict[str, int | str],
    alarm_status: dict[str, bool],
    alarm_condition: dict[str, int],
    exel_settings: dict[str, Any],
) -> bool:
    """異常履歴を登録する。新規異常が1件以上あればTrueを返す。"""

    new_alarm = False

    for key, is_alarm in alarm_status.items():
        if not is_alarm:
            continue

        alarm_data = {
            "inspect_machine_no": inspection_data["inspect_machine_no"],
            "lot_no": inspection_data["lot_no"],
            "inspection_item": key,
            "part_number": inspection_data["part_number"],
            "alarm_threshold": alarm_condition[key],
            "ng_count": inspection_data[key],
            "inspection_total": inspection_data["inspection_total"],
            "detected_at": inspection_data["recorded_at"],
        }

        if database.insert_alarm_history(alarm_data):
            new_alarm = True

            # Excelへの転記
            try:
                excel_data = create_excel_data(alarm_data)

                pythoncom.CoInitialize()    # COM初期化(別スレッド実行なので必要)
                try:
                    excel_manager.append_alarm_data(exel_settings, excel_data)
                finally:
                    pythoncom.CoUninitialize()  # COM終了処理

            except Exception as e:
                print(f"Excel転記エラー: {e}", flush=True)

    return new_alarm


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


def get_houden_kakoubi(result: dict[str, int]) -> str:
    """放電加工情報から放電加工日の文字列を生成する。"""

    year = result["houden_kakoubi_year"] + 2000  # PLCには西暦下2桁が格納されている
    month = result["houden_kakoubi_month"]
    day = result["houden_kakoubi_day"]

    return f"{year:04d}/{month:02d}/{day:02d}"


def get_nc_kakoubi(result: dict[str, int]) -> str:
    """NC加工情報からNC加工日の文字列を生成する。"""

    year = result["nc_kakoubi_year"] + 2000  # PLCには西暦下2桁が格納されている
    month = result["nc_kakoubi_month"]
    day = result["nc_kakoubi_day"]

    return f"{year:04d}/{month:02d}/{day:02d}"


def create_inspection_data(
    machine: str,
    result: dict[str, int],
    part_numbers: dict[str, dict[str, str]],
    recorded_at: datetime,
) -> dict[str, int | str]:
    """PLC受信データから共通の検査データを生成する。"""

    return {
        "lot_no": get_lot_no(result),
        "inspect_machine_no": int(machine.removeprefix("machine_")),
        "part_number": get_part_number(
            machine, result["part_number_code"], part_numbers
        ),
        "nc_kakoubi": get_nc_kakoubi(result).replace("/", "-"),
        "nc_machine_no": result["nc_machine_no"],
        "nc_haraidashi": result["nc_haraidashi"],
        "houden_kakoubi": get_houden_kakoubi(result).replace("/", "-"),
        "houden_machine_no": result["houden_machine_no"],
        "zenchou_ng": result["zenchou_ng"],
        "kiriko_ng": result["kiriko_ng"],
        "sunpou_ng": result["sunpou_ng"],
        "yokoana_ng": result["yokoana_ng"],
        "tateana_ng": result["tateana_ng"],
        "gaikan_ng": result["gaikan_ng"],
        "fure_ng": result["fure_ng"],
        "ok_total": result["ok_total"],
        "ng_total": result["ng_total"],
        "inspection_total": result["inspection_total"],
        "recorded_at": recorded_at.strftime("%Y-%m-%d %H:%M:%S"),
    }


def play_alarm_sound(count: int) -> None:
    """アラーム音を指定回数再生する。"""

    if pygame.mixer.music.get_busy():
        return

    pygame.mixer.music.play(loops=count - 1)


# endregion


# ----------------------------------------------------------
# region: MAIN PROCESS
# ----------------------------------------------------------
def main() -> None:
    """各機能とGUIを初期化し、監視アプリを起動する。"""

    root = tk.Tk()
    root.title("直噴ニードル検査機 - 見える化アプリ")
    root.geometry("1400x900")
    root.configure(bg=BACKGROUND_COLOR)

    # region: LOADING SETTINGS ----------
    try:
        general_settings = load_setting("general_settings.json")
        ip_addresses = load_setting("ip_address.json")
        process_devices = load_setting("process_info_device.json")
        counter_devices = load_setting("counter_device.json")
        alarm_condition = load_setting("alarm_condition.json")
        part_numbers = load_setting("part_number.json")
        excel_settings = load_setting("excel_settings.json")

        auto_running_device = general_settings["auto_running_device"]
        monitor_interval_ms = general_settings["monitor_interval_sec"] * 1000
        alarm_sound_file = general_settings["alarm_sound_file"]
        alarm_sound_count = general_settings["alarm_sound_count"]
        alarm_stop_key = general_settings["alarm_stop_key"]

    except (OSError, ValueError, AttributeError) as e:
        messagebox.showerror(
            "設定ファイルエラー", f"{type(e).__name__}\n\n{e}", parent=root
        )
        root.destroy()
        return
    # endregion

    # region: INITIALIZE ----------
    # データベースの初期化
    try:
        database.create_table()
    except Exception as e:
        messagebox.showerror(
            "データベース初期化エラー",
            f"{type(e).__name__}\n\n{e}",
            parent=root,
        )
        root.destroy()
        return

    # Excelの初期化
    try:
        # 対象Excelブックを開くだけ(別スレッドで再取得する)
        excel_manager.get_book(excel_settings["file_path"])
    except Exception as e:
        messagebox.showerror(
            "Excel初期化エラー",
            f"{type(e).__name__}\n\n{e}",
            parent=root,
        )
        root.destroy()
        return

    # 音声再生機能の初期化
    try:
        pygame.mixer.init()
        pygame.mixer.music.load(str(SOUNDS_DIR / alarm_sound_file))
    except Exception as e:
        pygame.mixer.quit()
        messagebox.showerror(
            "音声再生初期化エラー",
            f"{type(e).__name__}\n\n{e}",
            parent=root,
        )
        root.destroy()
        return
    # endregion

    # APPLICATION STATE ----------
    result_queue = queue.Queue()
    receiving = False
    monitoring = False
    monitor_after_id: str | None = None
    success_count = 0
    error_count = 0
    previous_pressed = False  # アラーム停止用キー

    # region: CALLBACK FUNCTIONS ----------
    def start_receive() -> None:
        """別スレッドで全設備のデータ受信を開始する。受信中は何もしない。"""
        nonlocal receiving, success_count, error_count

        if receiving:
            return

        receiving = True
        success_count = error_count = 0
        status.set("データ受信中...")
        print("\n========== データ受信開始 ==========", flush=True)

        threading.Thread(
            target=receive_all,
            args=(
                ip_addresses,
                process_devices,
                counter_devices,
                auto_running_device,
                part_numbers,
                alarm_condition,
                excel_settings,
                result_queue,
            ),
            daemon=True,
        ).start()

    def monitor_loop() -> None:
        """データ受信を開始し、次回の監視処理を予約する。"""
        nonlocal monitor_after_id

        monitor_after_id = None

        if not monitoring:
            return

        start_receive()

        monitor_after_id = root.after(monitor_interval_ms, monitor_loop)

    def start_monitor() -> None:
        """定期監視を開始し、監視ボタンの表示と動作を切り替える。"""
        nonlocal monitoring

        if monitoring:
            return

        monitoring = True

        receive_button.config(text="監視停止", command=stop_monitor)

        print("========== 監視開始 ==========", flush=True)

        monitor_loop()

    def stop_monitor() -> None:
        """定期監視を停止する。実行中の通信は中断しない。"""
        nonlocal monitoring, monitor_after_id

        monitoring = False

        if monitor_after_id is not None:
            root.after_cancel(monitor_after_id)
            monitor_after_id = None

        receive_button.config(text="監視開始", command=start_monitor)

        if receiving:
            status.set("監視停止 (通信完了待ち)")
        else:
            status.set("監視停止中")

        print("========== 監視停止 ==========")

    def poll_queue() -> None:
        """Queueとアラーム停止キーを監視し、GUI更新と音声制御を行う。"""
        nonlocal receiving, success_count, error_count
        nonlocal previous_pressed

        # アラーム音停止キーの監視
        pressed = keyboard.is_pressed(alarm_stop_key)
        if pressed and not previous_pressed:
            pygame.mixer.music.stop()
        previous_pressed = pressed

        # 監視ループ
        while True:
            try:
                message = result_queue.get_nowait()
            except queue.Empty:
                break

            kind = message[0]

            if kind == "done":
                receiving = False

                # 最終受信日時の更新
                if success_count > 0:
                    now = datetime.now()
                    last_update.set(f"LAST UPDATE on {now:%Y-%m-%d %H:%M:%S}")

                summary = f"受信完了: 成功{success_count}台 / エラー{error_count}件"
                if monitoring:
                    status.set(f"監視中 / {summary}")
                else:
                    status.set("監視停止中")

                print(f"========== {summary} ==========", flush=True)
                continue

            if kind == "error":
                _, machine, ip, payload = message

                print(f"\n[{machine}] {ip}", flush=True)

                error_count += 1
                print(f"通信・データ取得エラー: {payload}", flush=True)

            else:
                _, machine, ip, payload, alarm_status, new_alarm = message

                print(f"\n[{machine}] {ip}", flush=True)

                success_count += 1

                for key, value in payload.items():
                    print(f"   {key}: {value}")

                # 対象設備のグラフを更新
                if machine in axes:

                    # 新規異常検知時のみアラーム音を再生
                    if new_alarm:
                        play_alarm_sound(alarm_sound_count)

                    part_number = payload["part_number"]
                    lot_no = payload["lot_no"]
                    houden_kakoubi = payload["houden_kakoubi"].replace("-", "/")
                    houden_machine_no = payload["houden_machine_no"]
                    ng_total = payload["ng_total"]
                    inspection_total = payload["inspection_total"]

                    draw_ng_chart(axes[machine], payload, alarm_status)
                    draw_machine_info(
                        axes[machine],
                        machine,
                        part_number,
                        lot_no,
                        houden_kakoubi,
                        houden_machine_no,
                        ng_total,
                        inspection_total,
                    )

                    canvas.draw_idle()

        root.after(100, poll_queue)

    def on_close() -> None:
        """監視を停止し、通信中でなければアプリを終了する。"""
        stop_monitor()

        if receiving:
            messagebox.showinfo(
                "通信中", "データ受信完了後に閉じてください。", parent=root
            )
        else:
            pygame.mixer.quit()
            root.destroy()

    # endregion

    # region: GUI LAYOUT ----------
    # ヘッダーフレーム
    header_frame = tk.Frame(root, bg=BACKGROUND_COLOR)
    header_frame.pack(fill=tk.X, padx=10, pady=5)

    # ヘッダー下部の区切り線
    separator = tk.Frame(root, bg="white", height=2)
    separator.pack(fill=tk.X)

    # タイトル
    title_label = tk.Label(
        header_frame,
        text="■ 直噴ニードル検査機 NGカウント表示",
        font=("Meiryo", 32),
        bg=BACKGROUND_COLOR,
        fg="white",
    )
    title_label.pack(side=tk.LEFT, padx=10)

    # 最終受信日時
    last_update = tk.StringVar(value="LAST UPDATE on ----/--/-- --:--:--")
    last_update_label = tk.Label(
        header_frame,
        textvariable=last_update,
        font=("Meiryo", 12),
        bg=BACKGROUND_COLOR,
        fg="white",
    )
    last_update_label.pack(side=tk.LEFT, padx=10, pady=(20, 0))

    # 監視開始・停止ボタン
    receive_button = tk.Button(
        header_frame,
        text="監視開始",
        command=start_monitor,
        font=("Meiryo", 12),
        width=12,
    )
    receive_button.pack(side=tk.RIGHT, pady=10)

    # ステータスラベル
    status = tk.StringVar(value="監視停止中")
    tk.Label(
        header_frame,
        textvariable=status,
        font=("Meiryo", 12),
        bg=BACKGROUND_COLOR,
        fg="white",
    ).pack(side=tk.RIGHT, padx=10, pady=(20, 0))

    # Figureの生成
    fig = Figure(
        figsize=(14, 8),
        dpi=100,
        facecolor=BACKGROUND_COLOR,
    )

    # Axesの生成と初期描画
    axes: dict[str, Axes] = {}  # 設備名と対象グラフ(ax)を保持

    # 初期表示用データ
    initial_result: dict[str, int | str] = {key: 0 for key in NG_ITEMS}
    initial_alarm_status = check_alarm(initial_result, alarm_condition)

    for i, machine in enumerate(ip_addresses, start=1):
        ax = fig.add_subplot(3, 2, i)
        axes[machine] = ax

        draw_ng_chart(ax, initial_result, initial_alarm_status)
        draw_machine_info(ax, machine, "UNKNOWN", "UNKNOWN", "UNKNOWN", "UNKNOWN", 0, 0)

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
