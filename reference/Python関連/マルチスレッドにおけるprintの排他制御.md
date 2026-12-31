# Pythonのマルチスレッドにおけるprint()の出力混在と対策

## 1. はじめに

ThreadPoolExecutorなどを利用して複数のPLCと並列通信すると、各スレッドのprint()による出力が混ざることがあります。本資料では、その原因と排他制御による対策を解説します。

## 2. 出力が混ざる原因

``` python
# スレッドA
print("412号機 通信成功")

# スレッドB
print("413号機 通信成功")
```

期待する出力：

``` text
412号機 通信成功
413号機 通信成功
```

実際に起こり得る出力：

``` text
412号機 通信成功413号機 通信成功
```

print()は、引数の文字列、区切り文字（sep）、末尾文字（end、既定値は改行）などを出力します。これらは一度の不可分な操作として実行される保証がありません。

``` text
時間 ↓   スレッドA             スレッドB
         文字列を出力
                               文字列を出力
                               改行を出力
         改行を出力
```

このように途中で別スレッドが実行されると、出力が混在します。GILが存在するCPythonでも、print()全体のアトミック性は保証されません。アトミックとは、他の処理が途中に割り込めない不可分な操作であることです。

## 3. threading.Lock()による排他制御

``` python
import threading

print_lock = threading.Lock()


def worker(machine_no):
    with print_lock:
        print(f"{machine_no}号機 通信成功")
```

Lockは複数のスレッドが同じ処理区間に同時に入ることを防ぐための同期機構です。with文に入るとLockを取得し、抜けると解放します。例外が発生しても解放されます。

``` text
時間 ↓   スレッドA             スレッドB
         Lock取得
         文字列を出力          Lock取得待ち
         改行を出力            待機中
         Lock解放
                               Lock取得
                               文字列を出力
                               改行を出力
                               Lock解放
```

同じLockを取得しようとするスレッドは、先行するスレッドが解放するまで待機します。ただし、Lockはスレッドそのものを停止する仕組みではなく、同じLockを取得する処理だけを制限します。取得順序も保証されません。

with文は概念的には次の処理に相当します。

``` python
print_lock.acquire()
try:
    print("通信成功")
finally:
    print_lock.release()
```

通常は解放忘れを防げるwith文を使用します。

## 4. safe_print()関数を作る（推奨）

毎回with文を書く代わりに、共通関数にまとめます。

``` python
import threading

print_lock = threading.Lock()


def safe_print(*args, **kwargs):
    with print_lock:
        print(*args, **kwargs)
```

通常のprint()と同じ感覚で使用できます。

``` python
safe_print("412号機 通信成功")
safe_print("検査数:", 100)
safe_print("A", "B", "C", sep=",")
safe_print("通信完了", flush=True)
```

### \*argsと\*\*kwargsの役割

-   `*args`：位置引数をタプルとして受け取ります。
-   `**kwargs`：キーワード引数を辞書として受け取ります。
-   `print(*args, **kwargs)`：受け取った引数を展開してprint()に渡します。

例えば `safe_print("検査数:", 100, sep=" ")` では、argsは `("検査数:", 100)`、kwargsは `{"sep": " "}` になります。

Lockは関数の外で一度だけ生成します。関数内で毎回新しいLockを作っても、スレッド間で共有されないため排他制御になりません。また、Lockを参照して使用するだけなのでglobal宣言は不要です。

## 5. ThreadPoolExecutorを使用した実行可能なサンプル

``` python
import threading
import time
import random
from concurrent.futures import ThreadPoolExecutor

print_lock = threading.Lock()


def safe_print(*args, **kwargs):
    with print_lock:
        print(*args, **kwargs)


def read_plc(machine_no):
    safe_print(f"{machine_no}号機 通信開始")

    # PLC通信を模擬
    time.sleep(random.uniform(0.1, 1.0))

    safe_print(f"{machine_no}号機 通信完了")


def main():
    machine_list = [412, 413, 416, 421, 428]

    with ThreadPoolExecutor(max_workers=5) as executor:
        list(executor.map(read_plc, machine_list))


if __name__ == "__main__":
    main()
```

出力例（順序は実行ごとに変わります）：

``` text
412号機 通信開始
413号機 通信開始
416号機 通信開始
421号機 通信開始
428号機 通信開始
416号機 通信完了
412号機 通信完了
428号機 通信完了
413号機 通信完了
421号機 通信完了
```

通信処理は並列のままで、出力だけが直列化されます。list()でmap()の結果を消費するため、ワーカーで発生した例外も呼び出し側に伝わります。

## 6. 排他制御の範囲は最小限にする

良い例：

``` python
result = read_plc_data(ip_address)
with print_lock:
    print(result)
```

悪い例：

``` python
with print_lock:
    result = read_plc_data(ip_address)
    print(result)
```

後者ではPLC通信まで直列化され、並列通信のメリットが失われます。通常のデバッグ出力程度ならLockの負荷は小さいですが、大量の出力や遅い出力先では待機時間が増えることがあります。

## 7. 注意事項

### 7.1 すべての出力で同じLockを使う

通常のprint()や別のLockを使う出力は、この排他制御に従いません。外部ライブラリの出力や別プロセスの出力まで保護するものでもありません。

### 7.2 複数回の呼び出しは一体ではない

``` python
safe_print("通信結果:", end=" ")
safe_print(100)
```

この2回の間には別スレッドの出力が入る可能性があります。次のようにまとめます。

``` python
safe_print("通信結果:", 100)
```

複数行をまとめたい場合も、改行を含む文字列を1回で渡す方法が簡単です。

### 7.3 flush=Trueは排他制御ではない

``` python
print("通信完了", flush=True)
```

flush=Trueは出力バッファをフラッシュする指定です。表示の遅延対策にはなりますが、出力の混在防止にはなりません。

### 7.4 同じLockを二重取得しない

``` python
# 悪い例：デッドロックになる
with print_lock:
    safe_print("通信完了")
```

通常のLockは再入可能ではありません。safe_print()の内部で再び同じLockを取得しようとして待ち続けます。safe_print()はLockを取得していない状態で呼び出します。

## 8. loggingモジュールを使う方法

運用時のログには標準ライブラリloggingが適しています。

``` python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(threadName)s] %(levelname)s %(message)s",
)

logging.info("412号機 通信成功")
```

loggingはスレッドセーフになるよう設計されており、標準のハンドラーは出力時にLockを使用します。日時、スレッド名、重要度、ファイル保存なども管理できます。ただし、同じ出力先に通常のprint()や別ハンドラーから書き込む場合まで一括して保護する保証はありません。既定のStreamHandlerの出力先は標準エラー出力です。

## 9. Queueによる出力の一元管理

複数のワーカーがQueueにメッセージを入れ、単一の出力担当スレッドが取り出して表示する方法もあります。ワーカーから遅い出力処理を分離できますが、終了時の未処理メッセージの扱いなど、追加設計が必要です。loggingにはQueueHandlerとQueueListenerも用意されています。

## 10. 対策の比較
```text
  方法                  出力混在対策   導入の手軽さ
  --------------------- -------------- --------------
  通常のprint()         ×              ◎
  print(flush=True)     ×              ◎
  Lock + print()        ◎              ○
  safe_print()          ◎              ◎
  logging               ◎              ○
  Queueによる一元管理    ◎              △
```

※ ◎は同じ排他制御または単一の出力経路をすべての対象スレッドが利用する場合です。

## 11. 共通モジュールとして再利用する

`thread_utils.py`：

``` python
import threading

_print_lock = threading.Lock()


def safe_print(*args, **kwargs):
    """複数スレッドからの出力を排他制御する。"""
    with _print_lock:
        print(*args, **kwargs)
```

使用側：

``` python
from thread_utils import safe_print

safe_print("通信成功")
```

すべてのモジュールから同じ共通関数をインポートすれば、通常の同一プロセス内の利用では同じLockを共有できます。先頭のアンダースコアは内部利用を意図する命名規約です。

## 12. 設備データ収集アプリにおける使い分け

-   開発時のデバッグ出力：safe_print()
-   運用時のログ記録：logging
-   PLC並列通信：ThreadPoolExecutor
-   TkinterのGUI更新：Queue + after()（メインスレッドで更新）

safe_print()はコンソール出力の対策であり、Tkinterのウィジェットを別スレッドから安全に操作するための仕組みではありません。

## 13. まとめ

print()の1回の呼び出しはアトミックであるとは限りません。共通のLockを使用して出力全体を保護すれば、協調するスレッド間の出力混在を防げます。排他制御は必要最小限にし、PLC通信などの時間がかかる処理はLockの外で実行します。

デバッグ用にはsafe_print()を共通化し、正式な運用ログにはloggingを使用する方針が実用的です。
