# Python subprocess の使い方 — run() と Popen() の詳細解説

## 1. 基礎事項

subprocess は別のプログラムを起動・管理するPython標準ライブラリです。pip install は不要です。

```python
import subprocess
```

親プロセスと子プロセスは別のメモリ空間を持ちます。マルチスレッドと異なり、変数を直接共有しません。外部GUI、Pythonスクリプト、Git、ping、バッチファイルなどを起動できます。

## 2. run() と Popen() の違い

| 項目 | run() | Popen() |
|---|---|---|
| 種類 | 関数 | クラス |
| 終了待ち | 自動 | 任意 |
| 戻り値 | CompletedProcess | Popenインスタンス |
| 実行中の監視 | 不向き | poll() |
| 出力取得 | capture_output | PIPEとcommunicate() |
| 途中終了 | timeout | terminate(), kill() |

```text
run:   親 → 子起動 → 終了待ち → 次の処理
Popen: 親 → 子起動 → 次の処理
             子は並行して実行
```

run は内部で Popen を利用する高水準の関数です。Popen は起動処理自体の時間は必要ですが、子の終了は待ちません。

## 3. run() の基本

```python
import subprocess

print("起動前")
subprocess.run(["notepad.exe"])
print("起動後")
```

起動したプロセスが終了すると次の処理へ進みます。ただし既存プロセスに処理を引き渡すアプリではウィンドウを閉じる前に起動プロセスが終了する場合があります。

引数はリストの各要素に分けます。

```python
subprocess.run(["ping", "127.0.0.1", "-n", "3"])
```

Windows の `ping 127.0.0.1 -n 3` に相当します。数値引数も文字列にします。空白を含むパスも一つの要素として渡します。

## 4. CompletedProcess と終了コード

```python
result = subprocess.run(["ping", "127.0.0.1", "-n", "1"])
print(type(result))
print(result.args)
print(result.returncode)
```

| 属性 | 意味 |
|---|---|
| args | 実行したコマンド |
| returncode | 終了コード |
| stdout | 取得した標準出力 |
| stderr | 取得した標準エラー出力 |

通常0は正常終了、非0は異常終了などを意味します。詳細は実行対象の仕様によります。出力を取得しなければ stdout、stderr は None です。

```python
if result.returncode == 0:
    print("正常終了")
else:
    print("異常終了")
```

run.bat の `if errorlevel 1 pause` も終了コードを利用します（1以上の判定）。

### check=True

```python
try:
    subprocess.run(["git", "status"], check=True)
except subprocess.CalledProcessError as e:
    print(f"異常終了: {e.returncode}")
```

既定の check=False では非0でも例外になりません。check=True なら CalledProcessError が発生します。起動失敗の例外とは別です。

## 5. 標準入出力

```text
親 → stdin → 子プロセス → stdout → 親
                       → stderr → 親
```

通常は親の標準入出力を引き継ぎます。

```python
result = subprocess.run(
    ["git", "--version"],
    capture_output=True,
    text=True,
)
print(result.stdout)
print(result.stderr)
```

capture_output=True は stdout と stderr を PIPE に接続します。text=True がなければ原則 bytes、指定すれば str です。

### 文字コード

```python
result = subprocess.run(
    ["ipconfig"],
    capture_output=True,
    text=True,
    encoding="cp932",
)
print(result.stdout)
```

実際の出力文字コードに合わせて指定します。Windows の全コマンドが CP932 とは限りません。UTF-8 出力なら encoding="utf-8" を使用します。

## 6. run のタイムアウト

```python
try:
    subprocess.run(["ping", "127.0.0.1", "-n", "10"], timeout=3)
except subprocess.TimeoutExpired:
    print("タイムアウトしました")
```

単位は秒です。run はタイムアウト時に直接起動した子を終了させ、終了を待って例外を送出します。孫プロセスまで終了する保証はなく、起動処理自体も必ず指定時間内に中断できるとは限りません。

## 7. Popen の基本

```python
import subprocess

print("起動前")
process = subprocess.Popen(["notepad.exe"])
print("起動後")
print(process.pid)
```

Popen は子プロセスを管理するインスタンスを返します。

| 属性・メソッド | 意味 |
|---|---|
| pid | プロセスID |
| args | コマンド |
| returncode | 終了コード（未検知なら None） |
| poll() | 終了状態を確認 |
| wait() | 終了まで待機 |
| communicate() | 入出力を処理し終了待ち |
| terminate() | 終了要求 |
| kill() | 強制終了 |

## 8. poll() — 終了状態の確認

```python
import subprocess
import time

process = subprocess.Popen(["ping", "127.0.0.1", "-n", "5"])
while process.poll() is None:
    print("実行中...")
    time.sleep(0.5)
print(f"終了コード: {process.returncode}")
```

poll は終了を待ちません。実行中なら None、終了済みなら整数を返します。

`if not process.poll():` は誤りです。None と正常終了の 0 がともに偽になるためです。`is None` で判定します。returncode は poll、wait、communicate などで更新されます。

## 9. wait() — 終了待ち

```python
process = subprocess.Popen(["ping", "127.0.0.1", "-n", "3"])
returncode = process.wait()
print(returncode)
```

起動と終了待ちだけなら run と似ています。ただし run は出力取得やタイムアウト処理も提供します。

```python
try:
    process.wait(timeout=5)
except subprocess.TimeoutExpired:
    print("まだ終了していません")
```

| タイムアウト | 子プロセス |
|---|---|
| run(timeout=5) | 終了させる |
| wait(timeout=5) | 実行を継続する |

## 10. communicate() — PIPE の読み取り

```python
process = subprocess.Popen(
    ["git", "--version"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
)
stdout, stderr = process.communicate()
print(stdout)
print(stderr)
print(process.returncode)
```

PIPE はプロセス間のデータ受け渡し経路です。communicate は標準入力への書き込み（指定時）、標準出力・標準エラー出力の読み取り、終了待ちを行います。

### デッドロック

次のコードは大量出力時に停止する恐れがあります。

```python
process = subprocess.Popen(
    ["some_program.exe"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
)
process.wait()
```

PIPE のバッファが満杯になると子は親の読み取りを待ちます。親は子の終了を待つため、双方が進めなくなります。PIPE を使う場合は communicate を基本とします。大量出力はメモリ消費を避けるためファイルへ出力する方法もあります。

communicate の timeout も子を自動終了させません。

```python
try:
    stdout, stderr = process.communicate(timeout=5)
except subprocess.TimeoutExpired:
    process.kill()
    stdout, stderr = process.communicate()
```

## 11. terminate と kill

```python
import subprocess
import time

process = subprocess.Popen(["ping", "127.0.0.1", "-n", "30"])
time.sleep(3)
process.terminate()
process.wait()
```

| メソッド | Windows | POSIX |
|---|---|---|
| terminate() | TerminateProcess | SIGTERM |
| kill() | terminate と同等 | SIGKILL |

Windows では両方とも強制終了です。保存処理や finally が実行される保証はありません。Excel や DB を操作する子は可能な限り自発的に正常終了させます。孫プロセスも自動的に終了するとは限りません。

## 12. run と Popen の比較実験

worker.py:

```python
import time

print("子プロセス開始", flush=True)
for i in range(5):
    print(f"子プロセス処理中: {i}", flush=True)
    time.sleep(1)
print("子プロセス終了", flush=True)
```

main.py:

```python
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
WORKER_PATH = BASE_DIR / "worker.py"

print("親プロセス開始", flush=True)
subprocess.run([sys.executable, str(WORKER_PATH)])
print("親プロセス終了", flush=True)
```

run の出力例:

```text
親プロセス開始
子プロセス開始
子プロセス処理中: 0
子プロセス処理中: 1
子プロセス処理中: 2
子プロセス処理中: 3
子プロセス処理中: 4
子プロセス終了
親プロセス終了
```

run を Popen に置き換えると親は子の終了を待たず終了します。出力順は OS のスケジューリングによって変わります。親が終了しても子が必ず終了するわけではありません。

## 13. 別の Python を起動する

```python
subprocess.run(["py", "-3.13", "worker.py"])
```

Python Launcher でバージョン指定できますが、親と同じ仮想環境とは限りません。

```python
import sys
import subprocess

subprocess.run([sys.executable, "worker.py"], check=True)
```

sys.executable は現在のインタープリタのパスです。仮想環境なら通常 `.venv\Scripts\python.exe` を指します。同一アプリ内ではこの方法を標準とすると、run.bat で選んだ環境を子にも利用できます。

```text
run.bat
  └─ .venv/Scripts/python.exe main.py
       └─ sys.executable worker.py
```

### 引数

親:

```python
subprocess.run([sys.executable, "worker.py", "557", "100"], check=True)
```

子:

```python
import sys

machine_no = int(sys.argv[1])
ng_count = int(sys.argv[2])
print(machine_no)
print(ng_count)
```

sys.argv[0] はスクリプト名、以降が引数です。設備番号、Lot No、ファイルパスなどを渡せます。

## 14. cwd — カレントディレクトリ

```python
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
subprocess.run([sys.executable, "worker.py"], cwd=BASE_DIR, check=True)
```

cwd は Current Working Directory の略です。既定では親のカレントディレクトリを継承します。指定しても親のカレントディレクトリは変わりません。実行ファイルの検索規則は OS によって異なるため、実行ファイルには絶対パスを使うと確実です。

## 15. shell=True

既定は shell=False です。

```python
subprocess.run(["ping", "127.0.0.1"])
subprocess.run("dir", shell=True)
```

shell=False は通常実行ファイルを直接起動し、shell=True はシェル（Windows では通常 cmd.exe）を介します。dir は cmd の内部コマンドです。

外部入力をシェルコマンド文字列に組み込むとコマンドインジェクションの危険があります。原則 shell=False とリスト形式を採用します。

### バッチファイル

```python
subprocess.Popen(["cmd.exe", "/c", "run.bat"], cwd=BASE_DIR)
```

/c は実行後終了、/k は実行後も cmd を残します。バッチファイルは shell=False でも OS によってシェルで解釈されることがあるため、信頼できない引数に注意します。

## 16. Tkinter との組み合わせ

ボタン処理で run を呼ぶと、子の終了まで GUI のメインスレッドがブロックされます。

```python
def button_click() -> None:
    subprocess.run([sys.executable, "worker.py"])
```

単に起動するなら Popen が便利です。

```python
def button_click() -> None:
    subprocess.Popen([sys.executable, "worker.py"])
```

### after と poll による終了監視

以下は worker.py を同じフォルダに置いて実行するサンプルです。

```python
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

BASE_DIR = Path(__file__).resolve().parent


def main() -> None:
    """外部プログラムの起動と終了監視を行う。"""
    root = tk.Tk()
    root.title("子プロセス起動テスト")
    root.geometry("400x150")
    process: subprocess.Popen | None = None

    def start_process() -> None:
        """子プロセスを起動する。"""
        nonlocal process
        if process is not None:
            return
        try:
            process = subprocess.Popen(
                [sys.executable, str(BASE_DIR / "worker.py")],
                cwd=BASE_DIR,
            )
        except OSError as e:
            messagebox.showerror("起動エラー", str(e), parent=root)
            return
        button.config(state=tk.DISABLED)
        status.set("実行中...")
        check_process()

    def check_process() -> None:
        """子プロセスの終了状態を確認する。"""
        nonlocal process
        if process is None:
            return
        returncode = process.poll()
        if returncode is None:
            root.after(100, check_process)
            return
        status.set(f"終了コード: {returncode}")
        button.config(state=tk.NORMAL)
        process = None

    def on_close() -> None:
        """子プロセス実行中は終了を保留する。"""
        if process is not None and process.poll() is None:
            messagebox.showinfo("実行中", "処理完了後に閉じてください。", parent=root)
            return
        root.destroy()

    status = tk.StringVar(value="待機中")
    button = tk.Button(root, text="実行開始", command=start_process)
    button.pack(pady=20)
    tk.Label(root, textvariable=status).pack()
    root.protocol("WM_DELETE_WINDOW", on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
```

```text
ボタン押下 → Popen → ボタン無効化
                 ↓
          poll() → None → after(100, ...)
                 ↓ 終了コード
          結果表示・ボタン有効化
```

専用スレッドや Queue は不要です。after は厳密な周期を保証しません。PIPE を使って出力を取得する場合は別途読み取り設計が必要です。

既存の検査機アプリの poll_queue() に poll() を組み込むこともできます。Excel同期処理を別プロセスで実行するなら、PLC監視停止だけでなく通信完了も確認し、同期中の監視再開と二重起動を防止します。子の終了コードを確認してからボタンを戻します。別プロセス化だけでファイル競合が解消するわけではありません。

## 17. 例外処理

| 例外 | 原因 |
|---|---|
| FileNotFoundError | 実行ファイルなどが見つからない |
| PermissionError | 実行権限がない |
| CalledProcessError | check=True で非0終了 |
| TimeoutExpired | 終了待ちがタイムアウト |
| UnicodeDecodeError | 出力文字コード不一致 |

```python
import subprocess

try:
    result = subprocess.run(
        ["git", "status"],
        capture_output=True,
        text=True,
        check=True,
        timeout=10,
    )
    print(result.stdout)
except FileNotFoundError:
    print("実行ファイルが見つかりません")
except subprocess.CalledProcessError as e:
    print(f"異常終了: {e.returncode}")
    print(e.stderr)
except subprocess.TimeoutExpired:
    print("タイムアウトしました")
except (OSError, UnicodeError) as e:
    print(f"実行エラー: {e}")
```

## 18. 使い分け

| 目的 | 方法 |
|---|---|
| 集計やバックアップの完了を待つ | run |
| 外部GUIを起動するだけ | Popen |
| 実行中の状態確認 | Popen + poll |
| Tkinter の終了監視 | Popen + after |
| コマンドの出力取得 | run + capture_output + text |
| Popen で出力取得 | communicate |
| 同じ仮想環境 | sys.executable |
| 作業フォルダ指定 | cwd |
| 異常終了の検知 | check=True または returncode |

## 19. まとめ

- run は外部プログラムを実行して結果を受け取る高水準の関数。
- Popen は外部プログラムを起動し、そのプロセスを自分で管理するクラス。
- poll は非ブロッキングの終了確認、wait は終了待ち、communicate は入出力処理と終了待ち。
- PIPE と wait の組み合わせによるデッドロックに注意する。
- 原則として shell=False、リスト形式、sys.executable、明示的な cwd を利用する。
- Tkinter では Popen と after を組み合わせると、不要なスレッドを増やさずに済む。

公式リファレンス: [Python 3.13 subprocess — サブプロセス管理](https://docs.python.org/ja/3.13/library/subprocess.html)

本資料は Windows を想定しています。Windows 実機でのサンプル実行は未検証です。図は Markdown のテキスト図に置き換えています。
