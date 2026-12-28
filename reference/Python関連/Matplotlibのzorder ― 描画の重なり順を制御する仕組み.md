# Matplotlibのzorder ― 描画の重なり順を制御する仕組み

## 1. zorderとは

`zorder` はMatplotlibの描画要素（Artist）の重なり順を指定する設定である。同一Axes内では原則として数値が小さい要素から描画され、大きい要素が手前に重なる。ExcelやPowerPointの「最前面へ移動」「最背面へ移動」に近い考え方である。

Z座標そのものではなく、描画順を表す数値であり、棒の高さや幅、データ値には影響しない。

```text
手前（最後に描画）
    数値ラベル      zorder=6
    目標値の基準線  zorder=5
    折れ線          zorder=4
    棒グラフ        zorder=3
    背景領域        zorder=1
    グリッド線      axisbelow=True（0.5）
奥（先に描画）
```

不透明な要素が重なる場合、手前の要素が奥の要素を隠す。透明度（alpha）が設定されている場合は奥の要素が透けて見える。

## 2. 今回のコード

```python
bars = ax.bar(
    labels,
    values,
    color=BAR_COLOR,
    width=0.5,
    zorder=3,
)
```

| 引数 | 意味 |
|---|---|
| labels | 横軸のカテゴリ |
| values | 棒の高さ |
| color | 棒の色 |
| width | 棒の幅 |
| zorder | 描画の重なり順 |

通常、棒グラフを構成するRectangle（Patch）のzorderは1である。今回は3を指定して、通常のグリッド線などよりも手前に配置している。`bars` は棒をまとめたBarContainerであり、個々の棒に指定が適用される。

## 3. デフォルト値

代表的な描画要素の初期値は以下のとおりである。

| 描画要素 | zorder |
|---|---:|
| 画像（AxesImage） | 0 |
| 図形（Patch）、棒グラフ | 1 |
| 折れ線（Line2D） | 2 |
| 主目盛り（Major Tick）の線 | 2.01 |
| テキスト（Text） | 3 |
| 凡例（Legend） | 5 |

グリッド線や目盛りの実効的な描画順はAxis全体の描画順にも依存する。上表は代表的なArtistの値であり、すべての要素が独立してこの順番で描画されるという意味ではない。

## 4. 動作確認用サンプル

```python
import matplotlib.pyplot as plt

labels = ["A", "B", "C", "D", "E"]
values = [72, 85, 54, 91, 65]

fig, ax = plt.subplots()

# グリッド線を背面に配置
ax.set_axisbelow(True)
ax.grid(axis="y", linestyle="--")

# 棒グラフ
bars = ax.bar(labels, values, color="steelblue", width=0.5, zorder=3)

# 目標値の基準線
ax.axhline(y=60, color="red", linestyle="--", zorder=4)

# 数値ラベル
ax.bar_label(bars, padding=3, zorder=5)

ax.set_ylim(0, 110)
plt.show()
```

この例ではグリッド線、棒グラフ、基準線、数値ラベルの順に手前へ配置する。

### 比較実験

基準線の `zorder=4` を `zorder=0` に変更して実行する。棒と重なる部分の基準線が棒に隠れる。次に4へ戻すと基準線が棒の上に描画される。基準線の値60や棒の高さは変化しない。

```text
基準線が背面             基準線が前面
      ███                     ███
------███------         ---------------
      ███                     ███
```

## 5. グリッド線とset_axisbelow()

グリッド線はAxisの一部として描画されるため、`ax.grid(zorder=...)` だけでは他のArtistとの重なり順を意図どおりに制御できない場合がある。

```python
ax.set_axisbelow(True)
ax.grid(axis="y", linestyle="--")
```

| set_axisbelowの値 | Axisのzorder | 通常の描画位置 |
|---|---:|---|
| True | 0.5 | 通常の棒・折れ線より背面（画像より前面） |
| "line" | 1.5 | 通常の棒より前面、折れ線より背面 |
| False | 2.5 | 通常の棒・折れ線より前面 |

この位置関係は他のArtistがデフォルトのzorderを使用する場合のものである。例えば棒を3に設定すると、Axisが2.5でも棒が手前になる。

より細かく指定する必要があれば `ax.yaxis.set_zorder(0.5)` などでAxis自体の描画順を設定できる。ただし通常はset_axisbelowで十分である。

## 6. 数値の指定と変更

整数に限定されず、小数や負の数も指定できる。連番にする必要もない。

```python
ax.axhline(60, zorder=4.5)
```

作成済みのArtistも変更できる。

```python
for bar in bars:
    bar.set_zorder(3)

print(bars[0].get_zorder())
```

Tkinterに埋め込んだグラフで変更を画面に反映する場合は、必要に応じて `canvas.draw_idle()` などで再描画を要求する。

## 7. 注意点

- 同じzorderの場合、同一Axes内の通常のArtistでは後から追加された要素が手前になることが多い。重要な重なり順は異なる値で明示する。
- zorderは透明度を変更しない。透明度はalphaで設定する。
- zorderは描画範囲のクリッピングを解除しない。
- 異なるAxes（twinxなど）ではAxes単位の描画順が優先されるため、個々のArtistのzorderだけでは重なり順を制御できない場合がある。
- グリッド線はAxis単位の描画順に注意する。

## 8. 業務アプリでの推奨設定例

設備可動率、生産実績、異常判定などのグラフでは、重要な基準線が棒グラフに隠れないようにする。

| 描画要素 | 推奨設定例 |
|---|---:|
| グリッド線 | set_axisbelow(True) |
| 背景領域 | 1 |
| 棒グラフ | 3 |
| 折れ線 | 4 |
| 目標値・異常判定基準線 | 5 |
| 数値ラベル | 6 |
| 凡例 | 10 |

これはMatplotlibの必須規則ではなく、業務アプリで統一して使うための設計例である。

複数のグラフで同じ設定を使用する場合は定数化してもよい。

```python
BAR_ZORDER = 3
TARGET_LINE_ZORDER = 5
LABEL_ZORDER = 6

ax.set_axisbelow(True)
bars = ax.bar(labels, values, zorder=BAR_ZORDER)
ax.axhline(60, color="red", zorder=TARGET_LINE_ZORDER)
ax.bar_label(bars, zorder=LABEL_ZORDER)
```

## 9. まとめ

- zorderは描画要素の重なり順を指定する。
- 数値が大きいほど手前、小さいほど背面に描画される。
- 数値の絶対値ではなく、他の要素との大小関係が重要である。
- グリッド線の描画順にはset_axisbelow()を活用する。
- データ値や棒の高さには影響しない。

**重要な情報を隠さないように、描画の重なり順を明示的に管理する。**
