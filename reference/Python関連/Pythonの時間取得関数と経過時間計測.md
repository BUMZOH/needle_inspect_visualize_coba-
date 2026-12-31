# Pythonの時間取得関数と経過時間計測

## 1. はじめに

Pythonの標準ライブラリ `time` には複数の時計が用意されています。現在日時の取得、監視周期の管理、処理速度の測定、CPU使用時間の分析では、それぞれ適した時計が異なります。

最も重要なのは、**現在の時刻を取得することと、経過時間を計測することは別物である**という点です。本資料はPython 3.13系のCPythonを主な対象とします。

## 2. 主な関数の比較

| 関数 | 用途 | システム時刻の手動変更 | sleep時間 |
|---|---|---|---|
| `time.time()` | 現在時刻・UNIXタイムスタンプ | 影響あり | 含む（時刻補正に注意） |
| `time.monotonic()` | 経過時間・周期管理 | 影響なし | 含む |
| `time.perf_counter()` | 高分解能の処理時間計測 | 影響なし | 含む |
| `time.process_time()` | プロセス全体のCPU時間 | 影響なし | 含まない |
| `time.thread_time()` | 現在のスレッドのCPU時間 | 影響なし | 含まない |

いずれも戻り値は秒単位の `float` です。ただし時計の起点や計測対象は異なります。PCのサスペンド中の時間を含むかどうかは時計やOSの実装に依存し、通常の `sleep()` とは区別が必要です。

## 3. time.time() ― 現在時刻の取得

1970年1月1日00:00:00 UTC（UNIXエポック）からの秒数を返します。これをUNIXタイムスタンプと呼びます。通常、うるう秒は数えません。

```python
import time

print(time.time())
```

出力例（以下、本資料の出力値は説明用の例です）：

```text
1798680600.123456
```

日時に変換することもできます。

```python
import time
from datetime import datetime, timezone

timestamp = time.time()
print(datetime.fromtimestamp(timestamp))  # ローカル日時
print(datetime.fromtimestamp(timestamp, tz=timezone.utc))  # UTC
```

人間が読む日時を直接取得するなら `datetime.now()` が便利です。タイムゾーンを明示したUTC日時には `datetime.now(timezone.utc)` を使えます。

### 3.1 経過時間計測に適さない理由

システム時刻はユーザの操作やNTP、Windowsの時刻同期によって補正されることがあります。

例えば、10秒間の処理中に時計が60秒戻された場合を考えます。

```text
実際の経過時間    0秒          5秒          10秒
                  |------------|------------|
PCの時計          10:00:00     10:00:05     09:59:10
                               ↓ 60秒戻す
                               09:59:05

時刻の差分        10秒 - 60秒 = -50秒
```

```python
start = time.time()
# 処理中にシステム時刻が変更される可能性がある
elapsed = time.time() - start
```

実際には10秒経過していても、差分が負になることがあります。時計が進められた場合には、逆に過大な経過時間が得られます。

### 3.2 適した用途

- データベースへの記録時刻の保存
- アラーム発生日時、ログ、受信日時の記録
- UNIXタイムスタンプによるシステム間の日時交換

## 4. time.monotonic() ― 経過時間の管理

monotonicは「単調」を意味します。単調時計は値が逆戻りせず、システム時刻の設定変更に影響されません。同じ値が連続して返ることはあります。

```python
import time

start = time.monotonic()
time.sleep(2)
elapsed = time.monotonic() - start
print(elapsed)
```

```text
2.001234
```

時計の基準点は定義されていません。取得値そのものを日時として解釈することはできず、同じ時計で取得した値の差分に意味があります。再起動をまたぐ永続的な日時記録にも使用しません。

```text
実際の経過時間    0秒       5秒       10秒
monotonic()       100.0     105.0     110.0
PCの時計          10:00:00  09:59:05  09:59:10

monotonicの差分   110.0 - 100.0 = 10.0秒
```

### 4.1 タイムアウト処理

```python
import time

TIMEOUT = 5
start = time.monotonic()

while True:
    elapsed = time.monotonic() - start

    if elapsed >= TIMEOUT:
        print("タイムアウト")
        break

    time.sleep(0.1)
```

0.1秒ごとに経過時間を確認します。実際の終了時刻はOSのスケジューリング等によって多少遅れる可能性があります。また、ループ内の通信処理がブロックする場合には、この判定だけで通信を強制中断できません。通信ライブラリ側にもタイムアウトを設定します。

### 4.2 PLC監視の周期管理

10秒周期で、処理開始から次の処理開始までの時間を管理する例です。

```python
import time

INTERVAL = 10

while True:
    start = time.monotonic()

    # PLC通信の代わりに2秒待機
    time.sleep(2)

    elapsed = time.monotonic() - start
    remaining = max(0.0, INTERVAL - elapsed)
    time.sleep(remaining)
```

```text
処理開始      通信終了              次の処理開始
0秒           2秒                   10秒
|-------------|---------------------|
  通信 2秒          待機 8秒
```

単純に通信後に10秒sleepすると開始間隔は約12秒になります。上記では通信時間を差し引きます。処理が10秒を超えた場合は待機を省略します。厳密な固定周期や遅延時のスキップ制御は別途設計が必要です。

停止可能な監視スレッドでは `stop_event.wait(remaining)` を利用すると待機中にも停止要求に反応できます。TkinterのメインスレッドではsleepでGUIを止めず、`after()` やワーカースレッドを利用します。

### 4.3 適した用途

PLC通信周期、タイムアウト、定期実行、アラーム継続時間、一定時間経過後の処理、スレッドの待機時間管理などです。

## 5. time.perf_counter() ― 処理速度の測定

perfはperformanceの略です。短い処理時間の測定に利用できる高分解能の時計です。sleepやI/O待機も含む実際の経過時間を計測します。

```python
import time

start = time.perf_counter()
total = sum(range(1_000_000))
elapsed = time.perf_counter() - start
print(f"処理時間：{elapsed:.9f} 秒")
```

```text
処理時間：0.012345678 秒
```

適した用途は、アルゴリズムの比較、PLC通信時間、SQLite登録時間、Excel転記時間、並列処理の速度比較、改善前後の測定などです。

短いコードを厳密に比較したい場合は、繰り返し測定する標準ライブラリ `timeit` も便利です。1回の計測だけではOSや他の処理の影響を受けます。

### 5.1 monotonic()との違い

Python 3.13以降のCPythonでは `perf_counter()` と `monotonic()` は同じ時計を使用します。したがって、現在の環境では基本的に同じ種類の経過時間を測定できます。

それでも用途によって使い分けると、コードの意図が明確になります。

```python
# タイムアウト・周期管理
start = time.monotonic()

# パフォーマンス測定
start = time.perf_counter()
```

```text
monotonic()       時間を管理したい
perf_counter()    処理速度を測定したい
```

これは可読性のための推奨であり、片方では他方の用途を実現できないという意味ではありません。異なる時計の取得値を混ぜて差分を計算することは避けます。

## 6. time.process_time() ― プロセス全体のCPU時間

現在のプロセスが消費したユーザCPU時間とシステムCPU時間の合計を返します。実際の経過時間ではありません。CPUを使用していないsleepやI/O待機時間は含まれません。

```python
import time

start = time.process_time()
time.sleep(3)
elapsed = time.process_time() - start
print(elapsed)
```

```text
0.000125
```

3秒待機してもCPUはほとんど仕事をしていないため、CPU時間はほぼ0秒です。ただし、同じプロセスの別スレッドがCPUを使用していれば、その時間も含まれます。

複数のCPUコアを同時に利用した場合、プロセスのCPU時間が実際の経過時間を超えることもあります。子プロセスのCPU時間は含みません。

CPUバウンド処理の分析、アルゴリズムの計算コスト調査、I/O待機とCPU使用の区別に適しています。

## 7. time.thread_time() ― スレッド単位のCPU時間

呼び出したスレッドのユーザCPU時間とシステムCPU時間の合計を返します。sleepは含みません。対応するOSで利用できます。

```text
Pythonプロセス
│
├── メインスレッド
├── PLC通信スレッド1
├── PLC通信スレッド2
└── PLC通信スレッド3

process_time()  → プロセス全体のCPU時間
thread_time()   → 呼び出したスレッドのCPU時間
```

```python
import time

start = time.thread_time()
total = sum(range(1_000_000))
elapsed = time.thread_time() - start
print(elapsed)
```

特定のスレッドのCPU使用時間を調べる場合に便利です。開始値と終了値は同じスレッドで取得します。通常の設備データ収集アプリでは頻繁に使用する必要はありません。

## 8. 5つの関数を比較する実験

```python
import time

functions = [
    time.time,
    time.monotonic,
    time.perf_counter,
    time.process_time,
    time.thread_time,
]

for func in functions:
    start = func()
    time.sleep(2)
    elapsed = func() - start
    print(f"{func.__name__:15s} : {elapsed:.6f} 秒")
```

出力例（全体の実行時間は約10秒）：

```text
time           : 2.001234 秒
monotonic      : 2.001125 秒
perf_counter   : 2.001032 秒
process_time   : 0.000125 秒
thread_time    : 0.000087 秒
```

```text
2秒間のsleepを計測した場合のイメージ

time()           |####################| 約2秒
monotonic()      |####################| 約2秒
perf_counter()   |####################| 約2秒
process_time()   |                    | ほぼ0秒
thread_time()    |                    | ほぼ0秒
```

CPU時間を取得する2つの関数だけが明らかに異なる結果になります。なお、この実験は他のスレッドがほとんど動いておらず、システム時刻が変更されない場合を想定しています。

### 8.1 I/O待機とCPU時間を比較する実験

```python
import time

wall_start = time.perf_counter()
cpu_start = time.process_time()

time.sleep(2)
total = sum(range(1_000_000))

wall_elapsed = time.perf_counter() - wall_start
cpu_elapsed = time.process_time() - cpu_start

print(f"経過時間：{wall_elapsed:.6f} 秒")
print(f"CPU時間 ：{cpu_elapsed:.6f} 秒")
```

経過時間には2秒の待機と計算処理の両方が含まれます。CPU時間には主に計算処理が含まれます。ただし両者の差が厳密なI/O待機時間になるわけではありません。OSによる実行待ちや他スレッドのCPU使用なども影響します。

## 9. time.get_clock_info() ― 時計の仕様を確認する

```python
import time

for name in (
    "time",
    "monotonic",
    "perf_counter",
    "process_time",
    "thread_time",
):
    print(name)
    print(time.get_clock_info(name))
    print()
```

Windowsでの出力例（実装・分解能は環境依存）：

```text
monotonic
namespace(implementation='QueryPerformanceCounter()',
          monotonic=True,
          adjustable=False,
          resolution=1e-07)
```

| 属性 | 意味 |
|---|---|
| `implementation` | 使用する時計の実装 |
| `monotonic` | 値が逆戻りしないか |
| `adjustable` | 時計を設定によって変更できるか（緩やかな時刻補正はこの属性の対象外） |
| `resolution` | 時計の分解能（秒） |

分解能が `1e-07` 秒なら100ナノ秒です。ただし、分解能は計測精度そのものを保証するものではありません。時計の誤差、関数呼び出しのコスト、OSのスケジューリングなども影響します。

## 10. ナノ秒単位で取得する関数

| 秒単位（float） | ナノ秒単位（int） |
|---|---|
| `time()` | `time_ns()` |
| `monotonic()` | `monotonic_ns()` |
| `perf_counter()` | `perf_counter_ns()` |
| `process_time()` | `process_time_ns()` |
| `thread_time()` | `thread_time_ns()` |

```text
1秒 = 1,000ミリ秒
    = 1,000,000マイクロ秒
    = 1,000,000,000ナノ秒
```

```python
import time

start = time.perf_counter_ns()
total = sum(range(1_000_000))
elapsed = time.perf_counter_ns() - start

print(f"{elapsed} ns")
print(f"{elapsed / 1_000_000_000} 秒")
```

整数で取得するため、浮動小数点数による精度の損失を避けられます。特に大きな時計の値から短い時間差を求める場合に有用です。ただし、ナノ秒単位で返るからといって、1ナノ秒の精度で測定できるわけではありません。通常の設備データ収集では秒単位の関数で十分です。

## 11. 設備データ収集アプリでの使い分け

| 処理内容 | 推奨関数 |
|---|---|
| PLC通信の10秒周期管理 | `time.monotonic()` |
| PLC通信のタイムアウト管理 | `time.monotonic()` |
| アラーム継続時間管理 | `time.monotonic()` |
| PLC通信速度の測定 | `time.perf_counter()` |
| SQLite登録速度の測定 | `time.perf_counter()` |
| Excel転記速度の測定 | `time.perf_counter()` |
| データ受信日時の記録 | `datetime.now()` |
| アラーム発生日時の記録 | `datetime.now()` |
| UNIXタイムスタンプの保存 | `time.time()` |
| CPU使用時間の分析 | `time.process_time()` |
| 個別スレッドのCPU時間の分析 | `time.thread_time()` |

### 11.1 記録時刻と処理時間を同時に取得する例

```python
import time
from datetime import datetime

start = time.perf_counter()

# PLC通信を想定
time.sleep(0.5)

received_at = datetime.now()
elapsed = time.perf_counter() - start

print(f"受信日時：{received_at:%Y-%m-%d %H:%M:%S}")
print(f"通信時間：{elapsed:.3f} 秒")
```

日時と経過時間を別々の時計で取得するのがポイントです。ここでは受信日時をローカル日時として記録しています。複数拠点間で日時を交換する場合はUTCやタイムゾーン付き日時も検討します。

## 12. まとめ

すべての関数を覚える必要はありません。普段の業務アプリでは、まず以下の4つを使い分ければ十分です。

```text
datetime.now()       現在の日時を取得する
time.time()          UNIXタイムスタンプを取得する
time.monotonic()     経過時間を管理する
time.perf_counter()  処理速度を測定する
```

**現在の時刻と経過時間は別物です。**

PCの時刻変更があり得る工場の常駐監視アプリでは、周期管理やタイムアウト管理に `time.monotonic()` を使用することを推奨します。性能測定には `time.perf_counter()` を使用すると、コードの意図が明確になります。

## 参考資料

- [Python 3.13 公式ドキュメント：time](https://docs.python.org/ja/3.13/library/time.html)
- [Python 3.13 公式ドキュメント：datetime](https://docs.python.org/ja/3.13/library/datetime.html)
- [Python 3.13 公式ドキュメント：timeit](https://docs.python.org/ja/3.13/library/timeit.html)

※ 出力例は説明用の数値であり、Windows実機での測定結果ではありません。
