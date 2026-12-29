# pygameによるMP3再生の基礎とアラーム音声再生

## 1. この資料の目的

Pythonの外部ライブラリである pygame を使い、MP3ファイルを1回だけ再生し、再生終了を待ってプログラムを終了する方法を理解する。
設備監視アプリにおける異常検知時の音声通知にも応用できる。

## 2. サンプルコード（原文）

```python
import time
from pathlib import Path

import pygame

SOUND_PATH = Path(__file__).resolve().parent / "sounds" / "alarm01.mp3"

pygame.mixer.init()

pygame.mixer.music.load(str(SOUND_PATH))

pygame.mixer.music.play(loops=0)

print("再生開始")

while pygame.mixer.music.get_busy():
    time.sleep(0.1)

print("再生終了")

pygame.mixer.quit()
```

## 3. 事前準備

pygame はPython標準ライブラリではないため、インストールが必要である。Windowsで仮想環境を使用する場合の例を示す。

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install pygame
.venv\Scripts\python.exe -m pip show pygame
```

既存の仮想環境があれば作り直す必要はない。業務アプリでは動作確認済みのpygameのバージョンを requirements.txt に記録する。Pythonとpygameの組み合わせによっては対応する配布パッケージがない場合もある。

フォルダ構成は次のとおりとする。

```text
project/
├── main.py
├── sounds/
│   └── alarm01.mp3
└── .venv/
```

実行例：

```powershell
.venv\Scripts\python.exe main.py
```

## 4. 全体の処理の流れ

```text
プログラム開始
    ↓
音声ファイルのパスを作成
    ↓
音声再生機能を初期化
    ↓
MP3ファイルを読み込む
    ↓
再生開始（1回だけ）
    ↓
再生中か？ ── Yes → 0.1秒待機 ──┐
    │  ↑                         │
    │  └─────────────────────────┘
    No
    ↓
再生終了メッセージ
    ↓
音声再生機能を終了
```

重要なのは、`play()` 自体は再生終了まで待たないという点である。後続のwhile文が待機を担当する。

## 5. import文

```python
import time
from pathlib import Path

import pygame
```

| モジュール | 分類 | 用途 |
|---|---|---|
| time | 標準ライブラリ | 待機時間の指定 |
| pathlib | 標準ライブラリ | ファイルパスの操作 |
| pygame | 外部ライブラリ | 音声再生 |

pygameはゲーム開発向けのライブラリだが、画面を作らず音声機能だけを利用することもできる。

## 6. 音声ファイルのパスを作る

```python
SOUND_PATH = Path(__file__).resolve().parent / "sounds" / "alarm01.mp3"
```

各処理を分解すると次のようになる。

| 式 | 意味 | 結果の例 |
|---|---|---|
| `__file__` | 実行中のモジュールのファイルパス | `C:\app\main.py` |
| `Path(__file__)` | Pathオブジェクトに変換 | `WindowsPath(...)` |
| `.resolve()` | 絶対パス化し、シンボリックリンクなどを解決 | `C:\app\main.py` |
| `.parent` | 親フォルダを取得 | `C:\app` |
| `/ "sounds"` | フォルダ名を連結 | `C:\app\sounds` |
| `/ "alarm01.mp3"` | ファイル名を連結 | `C:\app\sounds\alarm01.mp3` |

Pathオブジェクトの `/` は除算ではなくパス連結として動作する。型によって演算子の意味が変わる例である。

`SOUND_PATH` の大文字表記は定数として扱うというPythonの命名慣習であり、再代入を禁止する仕組みではない。

### 6.1 カレントディレクトリとの違い

```python
Path("sounds/alarm01.mp3")
```

この相対パスはカレントディレクトリを基準に解釈される。一方、元のコードはPythonファイルの位置を基準とするため、別フォルダから起動しても音声ファイルを探しやすい。

なお、Jupyter Notebookや対話型Pythonでは通常 `__file__` が定義されない。また、パスを作っただけではファイルの存在は保証されない。

```python
print(SOUND_PATH)
print(SOUND_PATH.is_file())
```

## 7. pygame.mixer.init() ― 音声機能の初期化

```python
pygame.mixer.init()
```

mixerはpygameの音声再生・ミキシング機能を担当するモジュールである。initはinitialize（初期化）の略であり、音声出力デバイスや再生に必要な内部リソースを準備する。

`pygame.init()` で複数のpygameモジュールを初期化する方法もあるが、音声だけを使う今回の用途では `pygame.mixer.init()` で十分である。

必要に応じて初期化パラメータも指定できる。

```python
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
```

| 引数 | 意味 |
|---|---|
| frequency | サンプリング周波数（Hz） |
| size | サンプル形式。-16は符号付き16ビット |
| channels | 1はモノラル、2はステレオ |
| buffer | 音声バッファの大きさ。遅延や音切れに影響する |

この値はpygame 2系の一般的な既定値に相当する。実際の出力設定は環境によって異なることがある。通常は引数なしで開始し、問題がある場合に調整すればよい。

## 8. pygame.mixer.music.load() ― 音声ファイルの読み込み

```python
pygame.mixer.music.load(str(SOUND_PATH))
```

MP3ファイルを再生できる状態にする。loadだけでは音は鳴らない。musicは音声をストリーミング再生する仕組みであり、必ずしもファイル全体をメモリに展開するわけではない。

`str(SOUND_PATH)` はPathオブジェクトを文字列に変換している。ファイル名を文字列として渡すことで、APIとの互換性を確保しやすくなる。

ファイルが存在しない、形式が不正、読み込み権限がないなどの場合は例外が発生し得る。

## 9. pygame.mixer.music.play() ― 再生開始

```python
pygame.mixer.music.play(loops=0)
```

loopsは最初の再生に加えて何回繰り返すかを指定する。

| loops | 合計再生回数 | 約20秒のMP3の場合 |
|---:|---:|---:|
| 0 | 1回 | 約20秒 |
| 1 | 2回 | 約40秒 |
| 2 | 3回 | 約60秒 |
| 4 | 5回 | 約100秒 |
| -1 | 無限ループ | stopなどで停止するまで |

`loops=0` は再生しないという意味ではない。追加の繰り返しが0回という意味である。

今回のように元の音声をあらかじめ約20秒に編集したMP3を使う場合は `loops=0` でよい。約4秒の元ファイルを5回鳴らす場合には `loops=4` という方法もある。ただし、ループの継ぎ目が完全に無音・無遅延になる保証はない。

### 9.1 非ブロッキング処理

```python
pygame.mixer.music.play(loops=0)
print("再生開始")
```

playは再生開始を指示した後、再生完了を待たずに戻る。音声再生はpygameの内部機構で進むため、Python側では次の処理を実行できる。

```text
Python側 : play() → print() → その他の処理 → ...
音声側   :          |======= 音声再生 =======|
```

この性質により、音声を鳴らしながらPLC通信やデータ処理を続ける設計が可能になる。ただし、元のサンプル全体は後述のwhile文によってブロッキングする。

## 10. print() ― 再生開始の表示

```python
print("再生開始")
```

playが正常に戻ったことを表示する。実際にスピーカーから音が出ていることまで確認する処理ではない。音量が0、出力先が異なるなどの可能性は残る。

## 11. get_busy() ― 再生状態の取得

```python
pygame.mixer.music.get_busy()
```

| 戻り値 | 意味 |
|---|---|
| True | 音楽ストリームが再生中 |
| False | 再生中ではない |

pygame 2.0.1以降では一時停止中もFalseになる。したがってFalseは必ずしも自然な再生完了を意味しない。stopで停止した場合もFalseとなる。

この関数は `music` の状態を取得するものであり、すべてのSoundオブジェクトの再生状態を取得するものではない。

## 12. while文とtime.sleep() ― 再生終了待ち

```python
while pygame.mixer.music.get_busy():
    time.sleep(0.1)
```

再生中であれば0.1秒（100ミリ秒）待機し、再度再生状態を確認する。このように一定間隔で状態を確認する方式をポーリングという。

```text
時刻       get_busy()   処理
0.0秒      True         0.1秒待機
0.1秒      True         0.1秒待機
0.2秒      True         0.1秒待機
 ...        ...          ...
約20秒     False        while文を抜ける
```

### 12.1 なぜsleepが必要なのか

```python
# 非推奨：待機なしのポーリング
while pygame.mixer.music.get_busy():
    pass
```

待機なしではCPUが何度も状態確認を行う。これはビジーウェイトと呼ばれ、CPU資源を無駄に消費する可能性がある。

sleepを入れると、呼び出したスレッドが一時的に待機する。pygame内部の音声再生は継続する。

0.1秒は厳密な周期ではなく、OSのスケジューリングや処理時間によって実際の確認間隔は多少長くなる。再生終了の検知も通常は最大約0.1秒程度遅れるが、厳密な上限ではない。

### 12.2 sleep(20)との違い

```python
pygame.mixer.music.play()
time.sleep(20)
```

固定時間の待機ではファイルの長さが変更された場合に対応できない。get_busyによる待機なら、再生状態に応じて終了できる。

## 13. 再生終了とリソース解放

```python
print("再生終了")
pygame.mixer.quit()
```

quitはmixerの使用を終了し、音声再生に関連するリソースを解放する。再生中に呼び出せば再生も停止する。

長時間稼働する設備監視アプリでは、通常は起動時にinitし、アプリ終了時にquitする。アラーム発生のたびに初期化・終了する必要はない。

## 14. 例外発生時にも終了処理を行う改善例

```python
import time
from pathlib import Path

import pygame

SOUND_PATH = Path(__file__).resolve().parent / "sounds" / "alarm01.mp3"


def main():
    if not SOUND_PATH.is_file():
        raise FileNotFoundError(f"音声ファイルがありません: {SOUND_PATH}")

    pygame.mixer.init()
    try:
        pygame.mixer.music.load(str(SOUND_PATH))
        pygame.mixer.music.play(loops=0)
        print("再生開始")

        while pygame.mixer.music.get_busy():
            time.sleep(0.1)

        print("再生終了")
    finally:
        pygame.mixer.quit()


if __name__ == "__main__":
    main()
```

try/finallyにより、初期化成功後の処理で例外が発生しても終了処理を実行できる。例外そのものを握りつぶすわけではない。初期化自体が失敗した場合はtryに入らず、その例外が呼び出し元へ伝わる。

main関数と `if __name__ == "__main__":` を使うことで、他のモジュールからimportしただけで再生が始まることを防げる。

## 15. 設備監視・Tkinterアプリに組み込む場合

元のコードは単体の再生確認用として適している。しかしTkinterのメインスレッドやPLC通信スレッドでwhile文を実行すると、そのスレッドは再生終了まで次の処理に進めない。

Tkinterでは `after()` を使って再生状態を確認する方法がある。

```python
def check_sound():
    if pygame.mixer.music.get_busy():
        root.after(100, check_sound)
    else:
        print("再生終了")
```

再生開始後に `root.after(100, check_sound)` を呼び出す。これは組み込み用の部分コードであり、rootの生成、mixerの初期化、終了処理は別途必要である。GUIの操作はメインスレッドに限定し、PLC通信スレッドからの通知はQueueなどを通じて渡す構成にすると管理しやすい。

再生終了を知る必要がなければ、playを呼んだ後に待機処理を設けない設計も可能である。

### 15.1 再生中に再び異常を検知した場合

musicは同時に1つの音楽ストリームを扱う。再生中にplayを再度呼ぶと再生が最初からやり直される。複数のスレッドから無秩序にload/play/quitを呼び出す設計は避け、音声再生の管理箇所を1つにまとめる。

異常通知を受けたときの方針は別途決める必要がある。

- 毎回再生し直す。
- 再生中なら新しい再生要求を無視する。
- 再生要求をキューに蓄積する。
- 異常の立ち上がり時だけ再生する（前回状態の記憶が必要）。

`loops=0` は1回のplay呼び出しにつき1回再生する設定であり、同じ異常に対してアプリ全体で1回だけ再生する仕組みではない。

### 15.2 設定ファイルとlogging

業務アプリではファイル名をgeneral_settings.jsonなどに分離する方法もある。

```json
{
    "alarm_sound_file": "alarm01.mp3"
}
```

これは設定キーの例であり、既存の設定仕様を変更するものではない。実際のアプリでは既存キー名に合わせる。

また、再生開始・終了・例外をloggingで記録すると、無人運転時にも後から状況を確認しやすくなる。音声通知だけに依存せず、必要な異常表示や記録も併用する。

## 16. その他の主な音声操作

| メソッド | 用途 |
|---|---|
| `music.stop()` | 再生停止 |
| `music.pause()` | 一時停止 |
| `music.unpause()` | 一時停止解除 |
| `music.set_volume(0.5)` | 音量を50%相当に設定（0.0〜1.0） |
| `music.get_volume()` | 設定音量の取得 |
| `music.fadeout(1000)` | 1000ミリ秒かけてフェードアウト（完了までブロックする） |
| `music.unload()` | 読み込んだ音楽のリソースを解放 |

`music` は長い音声のストリーミング再生に適している。一方、`pygame.mixer.Sound` は音声データをメモリに読み込んで複数のチャンネルで再生する用途に適する。Soundで利用できるファイル形式はmusicと同一とは限らないため、MP3をそのまま使えると仮定しないこと。

## 17. まとめ

| 処理 | 役割 |
|---|---|
| `Path(__file__).resolve().parent` | スクリプトのあるフォルダを取得 |
| `mixer.init()` | 音声機能の初期化 |
| `music.load()` | 音声ファイルの読み込み |
| `music.play(loops=0)` | 1回だけ再生開始（終了を待たない） |
| `music.get_busy()` | 再生状態の確認 |
| `time.sleep(0.1)` | ポーリング時のCPU負荷を抑える |
| `mixer.quit()` | 音声機能の終了 |

最も重要なポイントは、**playは非ブロッキングだが、while文による再生終了待ちは呼び出し元のスレッドをブロックする**という違いである。

参考：pygame公式ドキュメント（[mixer](https://www.pygame.org/docs/ref/mixer.html)、[music](https://www.pygame.org/docs/ref/music.html)）。本資料は提示コードを基にした解説であり、実機での音声出力試験は行っていない。
