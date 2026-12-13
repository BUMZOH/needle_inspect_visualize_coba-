import tkinter as tk
from tkinter import ttk
import keyboard
import queue


def main():
    root = tk.Tk()
    root.title("グローバルホットキーテスト")
    root.geometry("400x150")

    # スレッド間のデータ受け渡し用
    message_queue = queue.Queue()

    # ウィジェット作成
    ent_message = ttk.Entry(root, font=("Yu Gothic UI", 14))
    ent_message.pack(padx=20, pady=30, fill=tk.X)

    # F12キーが押されたときの処理
    def stop_alarm():
        message_queue.put("アラーム停止")

    # キューの定期確認
    def check_queue():
        while not message_queue.empty():
            message = message_queue.get_nowait()

            ent_message.delete(0, tk.END)
            ent_message.insert(0, message)

        root.after(100, check_queue)

    # アプリ終了処理
    def on_close():
        keyboard.remove_hotkey(hotkey)
        root.destroy()

    # グローバルホットキー登録
    hotkey = keyboard.add_hotkey("f12", stop_alarm)

    # キューの定期確認開始
    root.after(100, check_queue)

    # ウィンドウ終了イベント登録
    root.protocol("WM_DELETE_WINDOW", on_close)

    root.mainloop()


if __name__ == "__main__":
    main()