# Matplotlibの ax.text() ― 文字列の配置と座標系

## 1. 基本事項

`ax.text()` は、Axes（グラフの描画領域）内やその周辺に任意の文字列を配置するメソッドです。号機番号、通信状態、測定値の注釈などに利用できます。

```python
ax.text(
    0.00, 1.22,
    f"【{machine_no}号機】",
    transform=ax.transAxes,
    fontsize=18,
    color="white",
    fontweight="bold",
    ha="left",
    va="center",
)
```

このコードは、グラフの左上より少し上に号機番号を白色の太字で配置します。

| パラメータ | 設定値 | 意味 |
|---|---|---|
| `x` | `0.00` | 水平方向の基準座標 |
| `y` | `1.22` | 垂直方向の基準座標 |
| `s` | f文字列 | 表示する文字列 |
| `transform` | `ax.transAxes` | 使用する座標系 |
| `fontsize` | `18` | フォントサイズ（ポイント） |
| `color` | `"white"` | 文字色 |
| `fontweight` | `"bold"` | 文字の太さ |
| `ha` | `"left"` | 水平方向の揃え位置 |
| `va` | `"center"` | 垂直方向の揃え位置 |

## 2. transform ― 座標系の指定

`transform=ax.transAxes` は、Axesの左下を (0, 0)、右上を (1, 1) とする相対座標を使用する指定です。データの値や軸の表示範囲には依存しません。

```text
(0, 1.22) ●【412号機】
          :
(0, 1)    +-----------------------+ (1, 1)
          |                       |
          |          ●            |
          |       (0.5, 0.5)      |
          |                       |
(0, 0)    +-----------------------+ (1, 0)
```

| 座標 | 位置 |
|---|---|
| (0, 0) | 左下 |
| (0, 1) | 左上 |
| (1, 0) | 右下 |
| (1, 1) | 右上 |
| (0.5, 0.5) | 中央 |
| (0.5, 1.1) | 上端より高さの10%分上 |
| (0, 1.22) | 左端、上端より高さの22%分上 |

0〜1の範囲に限定されず、負数や1を超える値も指定できます。今回、Axesの高さが200ピクセルなら、上端から200 × 0.22 = 44ピクセル上が文字の基準点です。ウィンドウのサイズが変われば、この距離も変わります。文字サイズそのものが同じ比率で拡大されるわけではありません。

## 3. データ座標と相対座標の違い

`transform` を省略すると、通常は `ax.transData` が使用されます。

```python
ax.text(2, 80, "目標値")
```

これはデータ上のX=2、Y=80に文字を配置します。軸の表示範囲を変更すると画面上の位置も変わります。

```python
ax.text(0.5, 0.5, "通信状態", transform=ax.transAxes)
```

こちらは軸の範囲に関係なくAxes中央を基準点とします。

| 座標系 | 基準 | 用途 |
|---|---|---|
| `ax.transData` | データの値 | 測定値、異常箇所の注釈 |
| `ax.transAxes` | Axes領域 | 号機番号、状態表示 |
| `fig.transFigure` | Figure全体 | ダッシュボード全体のタイトル |

Figure全体に文字を配置するなら `fig.text(0.5, 0.95, "生産実績", ha="center")` も便利です。`fig.text()` はデフォルトでFigure相対座標を使用します。

## 4. 表示文字列とフォント

`f"【{machine_no}号機】"` はf文字列です。`machine_no = 412` なら `【412号機】` になります。

- `fontsize=18`：18ポイント。1ポイントは1/72インチであり、ピクセル数はDPIに依存します。
- `color="white"`：白色。`"#FFFFFF"` や `"#FF8800"` のようなカラーコードも使用できます。白背景では白文字が見えない点に注意します。
- `fontweight="bold"`：太字。`light`、`normal`、`medium`、`semibold`、`heavy` などや数値（例：700）も指定できます。実際の太さは利用可能なフォントに依存します。
- 日本語が文字化けする場合は、日本語グリフを持つフォントを指定します。Windowsでは `fontfamily="Meiryo"` などが候補です（インストール状況によります）。

## 5. ha ― horizontal alignment

`ha` は `horizontalalignment` の略です。指定したX座標に文字領域のどの位置を合わせるかを決めます。

```text
                  基準X座標
                      |
left                  |[文字列]
center             [文字列]
right           [文字列]|
```

| 値 | 意味 |
|---|---|
| `left` | 左端を基準点に合わせる（デフォルト） |
| `center` | 中央を基準点に合わせる |
| `right` | 右端を基準点に合わせる |

`ha="left"` と `horizontalalignment="left"` は同じ意味です。グラフ全体に対する左揃えではなく、指定した座標に対する左揃えである点が重要です。

## 6. va ― vertical alignment

`va` は `verticalalignment` の略です。指定したY座標に文字領域のどの位置を合わせるかを決めます。

```text
 top            center          bottom
                                  [文字]
----------------[文字]------------------- 基準Y座標
 [文字]
```

| 値 | 意味 |
|---|---|
| `top` | 文字領域の上端を合わせる |
| `center` | 文字領域の垂直中央を合わせる |
| `bottom` | 文字領域の下端を合わせる |
| `baseline` | 文字のベースラインを合わせる（デフォルト） |
| `center_baseline` | ベースラインを考慮した中央揃え |

ベースラインとは、文字を並べる基準となる線です。英字の g や p などはその線より下にはみ出します。文字領域の下端とは異なります。

今回の `ha="left", va="center"` は、文字領域の左端かつ垂直中央を (0, 1.22) に合わせる指定です。

## 7. 動作確認用サンプル

```python
import matplotlib.pyplot as plt

fig, ax = plt.subplots(figsize=(6, 4))
fig.subplots_adjust(top=0.75)
fig.set_facecolor("#303030")
ax.bar(["A", "B", "C"], [40, 70, 55])
ax.text(0, 1.22, "Machine 412", transform=ax.transAxes,
        fontsize=18, color="white", fontweight="bold",
        ha="left", va="center")
ax.text(0.5, 0.5, "Center", transform=ax.transAxes,
        ha="center", va="center")
plt.show()
```

フォント環境に依存しないようサンプルの文字は英語にしています。座標や `ha`、`va` を変更して動作を確認してください。例えば中央上部なら `(0.5, 1.1)` と `ha="center"`、右上なら `(1, 1.1)` と `ha="right"` が便利です。

## 8. その他の便利なパラメータ

| パラメータ | 例 | 意味 |
|---|---|---|
| `rotation` | `90` | 回転角度（度） |
| `alpha` | `0.5` | 不透明度（0〜1） |
| `zorder` | `10` | 描画順（大きいほど手前） |
| `fontfamily` | `"Meiryo"` | フォントの種類 |
| `fontstyle` | `"italic"` | 斜体など |
| `clip_on` | `False` | Axesによるクリッピングを無効化 |
| `bbox` | 辞書 | 文字の背景や枠線 |

異常メッセージを前面に表示する例：

```python
ax.text(0.5, 0.5, "通信異常", transform=ax.transAxes,
        fontsize=20, color="red", fontweight="bold",
        ha="center", va="center", zorder=10)
```

背景色付きのメッセージ：

```python
ax.text(0.5, 0.5, "通信異常", transform=ax.transAxes,
        fontsize=20, color="white", fontweight="bold",
        ha="center", va="center", zorder=10,
        bbox={"facecolor": "red", "edgecolor": "none",
              "boxstyle": "round,pad=0.5"})
```

## 9. 戻り値とTkinterでの更新

`ax.text()` は `Text` オブジェクトを返します。変数に保持すれば、後から文字列や色を変更できます。

```python
status_text = ax.text(0.5, 0.5, "通信正常",
                      transform=ax.transAxes, color="green",
                      ha="center", va="center")
```

更新時（`canvas` は作成済みの `FigureCanvasTkAgg`）：

```python
status_text.set_text("通信異常")
status_text.set_color("red")
status_text.set_fontsize(20)
canvas.draw_idle()
```

| メソッド | 意味 |
|---|---|
| `set_text()` | 文字列の変更 |
| `set_color()` | 色の変更 |
| `set_fontsize()` | サイズの変更 |
| `set_position((x, y))` | 座標の変更 |
| `set_visible()` | 表示・非表示 |
| `set_zorder()` | 描画順の変更 |
| `remove()` | Axesから文字を削除 |

更新のたびに `ax.text()` を呼ぶと新しいTextオブジェクトが追加され、古い文字が残って重なります。既存のオブジェクトを更新する方式が効率的です。ただし `ax.clear()` でAxesを初期化した場合は、文字も作り直す必要があります。

Tkinterでは、ワーカースレッドでPLC通信を行い、Queueを介してメインスレッドへ結果を渡します。Textの変更と `canvas.draw_idle()` はメインスレッドで実行します。

## 10. 描画領域外の文字と余白

`y=1.22` のようにAxes外に文字を配置しても、Figure内に十分な余白があれば表示できます。`clip_on=False` でもFigureやGUIウィジェットの外まで描画できるわけではありません。

```python
fig.subplots_adjust(top=0.8)
```

`top=0.8` はサブプロット領域の上端をFigure高さの80%の位置に設定します。必要な余白はAxesの高さやフォントサイズに依存するため、実際の画面で調整してください。自動レイアウトを使用している場合はその設定との兼ね合いにも注意します。

## 11. まとめ

- `transform`：どの座標系を使うか。
- `ha`：基準座標に文字領域のどの水平位置を合わせるか。
- `va`：基準座標に文字領域のどの垂直位置を合わせるか。
- `ax.transData`：データに関連する注釈。
- `ax.transAxes`：号機番号、通信状態などの画面レイアウト。
- `fig.transFigure`：Figure全体を基準にする配置。
- Tkinterの定期更新では既存のTextを変更して `canvas.draw_idle()` を呼ぶ。

**データに関連する文字は ax.transData、画面レイアウトに関連する文字は ax.transAxes。**

この使い分けを覚えておくと、Matplotlibをダッシュボードの画面構成にも活用できます。

※ サンプルは学習用であり、GUI上での実行検証は行っていません。
