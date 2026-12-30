# pathlib.Path の `/` 演算子の仕組みと活用方法

## 1. はじめに

Pythonの標準ライブラリ `pathlib` は、ファイルやフォルダのパスをオブジェクトとして扱うためのライブラリです。

`Path` オブジェクトでは `/` 演算子を使ってパスを組み立てられます。本資料ではWindows環境を中心に、相対パス・絶対パスの扱い、演算子オーバーロード、設定ファイルへの応用を解説します。

## 2. 基本的な使い方

```python
from pathlib import Path

base_dir = Path("C:/app")
file_path = base_dir / "report.xlsx"

print(file_path)
print(type(file_path))
```

Windowsでの出力例：

```text
C:\app\report.xlsx
<class 'pathlib.WindowsPath'>
```

`/` はここでは割り算ではなく、パスの結合を意味します。結果も文字列ではなくPathオブジェクトです。

```python
file_path = base_dir / "excel" / "daily" / "report.xlsx"
```

結果は `C:\app\excel\daily\report.xlsx` です。複数の階層を直感的に記述できます。フォルダやファイルが存在する必要はなく、この操作だけでファイルが作成されることもありません。

## 3. なぜ `/` でパスを結合できるのか

Pythonではオブジェクトの型によって演算子の意味が変わります。これを演算子オーバーロードと呼びます。

```python
print(10 / 2)  # 5.0
print(Path("data") / "report.xlsx")  # data\report.xlsx（Windows）
```

`/` に対応する特殊メソッドは `__truediv__()` です。

```python
base_dir = Path("C:/app")

p1 = base_dir / "report.xlsx"
p2 = base_dir.__truediv__("report.xlsx")

print(p1 == p2)  # True
```

通常は特殊メソッドを直接呼び出さず、演算子を使います。Pythonは左辺の型に対応する演算を試し、必要に応じて右辺の `__rtruediv__()` も利用します。

仕組みを理解するための簡略化した自作クラスの例です（実際のPathの実装ではありません）。

```python
class Sample:
    def __truediv__(self, other):
        return f"結合する値: {other}"

print(Sample() / "report.xlsx")
```

## 4. 左辺と右辺の型

```python
Path("C:/app") / "report.xlsx"       # OK
Path("C:/app") / Path("report.xlsx") # OK
"C:/app" / Path("report.xlsx")       # OK（右辺の特殊メソッド）
# "C:/app" / "report.xlsx"           # TypeError
# Path("C:/app") / 100               # TypeError
```

少なくとも一方にPath系オブジェクトが必要です。実務では左辺をPathにする書き方が読みやすく、推奨できます。

Pathは不変（イミュータブル）です。結合によって元のオブジェクトが変更されることはありません。

```python
base_dir = Path("C:/app")
report = base_dir / "report.xlsx"
print(base_dir)  # C:\app
```

## 5. 相対パスと絶対パスの扱い

添付画像の重要なポイントです。Windowsで右辺が完全な絶対パスの場合、左辺は無視されます。

```python
base_dir = Path("C:/app")

print(base_dir / "report.xlsx")
print(base_dir / "excel/report.xlsx")
print(base_dir / "D:/data/report.xlsx")
```

| 右辺 | 結果（読みやすさのため / 表記） |
|---|---|
| `report.xlsx` | `C:/app/report.xlsx` |
| `excel/report.xlsx` | `C:/app/excel/report.xlsx` |
| `D:/data/report.xlsx` | `D:/data/report.xlsx` |
| `C:/other/report.xlsx` | `C:/other/report.xlsx` |

絶対パスは既に起点を持つため、左辺を付け足す必要がないという設計です。

```python
# 通常の相対パスと完全な絶対パスに対応する場合
return (BASE_DIR / file_path).resolve()
```

この処理は関数内で使用することを想定しています。通常の相対パスと完全な絶対パスを扱うだけなら、`is_absolute()` による条件分岐は不要です。

## 6. Windows特有の注意点

Windowsには通常の相対パス・絶対パス以外の形式もあります。

| 右辺 | `is_absolute()` | `C:/app` と結合した結果 |
|---|---|---|
| `report.xlsx` | False | `C:/app/report.xlsx` |
| `D:/data/report.xlsx` | True | `D:/data/report.xlsx` |
| `/data/report.xlsx` | False | `C:/data/report.xlsx` |
| `C:report.xlsx` | False | `C:/app/report.xlsx` |
| `D:report.xlsx` | False | `D:report.xlsx` |
| `//server/share/report.xlsx` | True | `//server/share/report.xlsx` |

`/data/report.xlsx` はドライブを持たないルート付きパスです。左辺のドライブは維持されますが、フォルダ部分は置き換わります。

`D:report.xlsx` はDドライブのカレントディレクトリを基準とするドライブ相対パスであり、`D:/report.xlsx` とは異なります。設定ファイルではこのような曖昧な形式を避けることをおすすめします。

Windowsのパスを他のOSで学習・検証する場合は `PureWindowsPath` が便利です。

```python
from pathlib import PureWindowsPath

base = PureWindowsPath("C:/app")
print(base / "D:/data/report.xlsx")
```

`PureWindowsPath` はパスの構文操作専用で、実ファイルへのアクセスや `resolve()` はできません。通常の `Path` は実行OSに応じたパス規則を使用します。

## 7. `joinpath()` との関係

```python
base_dir = Path("C:/app")

p1 = base_dir / "excel" / "report.xlsx"
p2 = base_dir.joinpath("excel", "report.xlsx")

print(p1 == p2)  # True
```

どちらも同じパス結合を行います。絶対パスを指定した場合の規則も同じです。

複数の要素がリストに入っている場合は `joinpath()` が便利です。

```python
parts = ["excel", "daily", "report.xlsx"]
file_path = base_dir.joinpath(*parts)
```

## 8. 文字列連結・os.path.joinとの比較

```python
import os
from pathlib import Path

p1 = "C:/app" + "/" + "report.xlsx"
p2 = os.path.join("C:/app", "report.xlsx")
p3 = Path("C:/app") / "report.xlsx"
```

| 方法 | 戻り値 | 特徴 |
|---|---|---|
| 文字列の `+` | str | 区切り文字や絶対パスを自分で管理する必要がある |
| `os.path.join()` | str（文字列入力時） | OSに応じた結合規則を持つ |
| `Path` の `/` | Path | 結合後もファイル操作用メソッドを利用できる |

```python
file_path = Path("C:/app") / "report.xlsx"
print(file_path.name)    # report.xlsx
print(file_path.stem)    # report
print(file_path.suffix)  # .xlsx
print(file_path.parent)  # C:\app
print(file_path.exists())
```

文字列が必要な外部ライブラリに渡す場合は `str(file_path)` を使用できます。Path対応の関数にはそのまま渡せます。

## 9. `/` と `resolve()` の役割の違い

`/` はパスを組み立てる演算子で、`resolve()` はパスを絶対化し、シンボリックリンクや `..` を解決するメソッドです。

```python
base_dir = Path("C:/app")
p = base_dir / "../data/report.xlsx"
print(p)            # C:\app\..\data\report.xlsx
print(p.resolve())  # 通常 C:\data\report.xlsx
```

実際の結果はファイルシステムやリンクの状態に依存します。

```python
p.resolve(strict=False)  # デフォルト。存在しない部分も許容する
p.resolve(strict=True)   # 存在しないパスなどでは例外が発生する
```

`strict=False` でもあらゆるエラーを無視するわけではありません。また、`resolve()` はファイルを作成せず、存在確認を保証するものでもありません。

## 10. スクリプトのフォルダを基準にする

```python
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.json"
DB_PATH = BASE_DIR / "data" / "production.db"
SOUND_PATH = BASE_DIR / "sounds" / "alarm01.mp3"
```

`__file__` は通常、実行中のモジュールのファイルパスです。`resolve()` で絶対化し、`parent` で親フォルダを取得します。

`Path.cwd()` は現在の作業ディレクトリを返すため、スクリプトの保存場所と一致するとは限りません。ExcelやバッチファイルからPythonを起動する場合にも、この違いは重要です。

Jupyter Notebookでは通常 `__file__` が定義されていないので、明示的な基準パスや `Path.cwd()` を利用します。

## 11. JSON設定ファイルへの応用

相対パスと絶対パスの両方を許可すると、アプリと同じフォルダ内のファイルも、別ドライブのファイルも指定できます。

```json
{
    "excel_file": "excel/report.xlsx"
}
```

別の場所に配置する場合：

```json
{
    "excel_file": "D:/data/report.xlsx"
}
```

Pythonコード：

```python
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def resolve_file_path(file_path: str | Path) -> Path:
    """通常の相対パスまたは絶対パスを解決する。"""
    return (BASE_DIR / file_path).resolve()


with (BASE_DIR / "config.json").open(encoding="utf-8") as f:
    config = json.load(f)

excel_path = resolve_file_path(config["excel_file"])
print(excel_path)
```

WindowsのJSONではバックスラッシュを `\\` とエスケープする必要があります。`D:/data/report.xlsx` のようにスラッシュで記述すると簡潔です。

xlwingsへの応用例：

```python
import xlwings as xw

if not excel_path.is_file():
    raise FileNotFoundError(excel_path)

wb = xw.Book(str(excel_path))
```

この例は既存ファイルを対象としています。複数のExcelインスタンスや読み取り専用状態への対策は別途必要です。

## 12. 基準フォルダの外へのアクセスに注意する

`BASE_DIR / file_path` は基準フォルダ内へのアクセスを保証しません。絶対パスや `..` によって外部を指定できます。

外部パスを許可する仕様なら問題ありませんが、基準フォルダ内に限定する仕様では検証が必要です。

```python
def resolve_local_path(file_path: str | Path) -> Path:
    base = BASE_DIR.resolve()
    target = (base / file_path).resolve()

    if not target.is_relative_to(base):
        raise ValueError("基準フォルダの外は指定できません")

    return target
```

`is_relative_to()` はPython 3.9以降で利用できます。これは解決時点のパスの検査であり、悪意あるユーザーによるリンクの差し替えなどまで防ぐ完全なセキュリティ境界ではありません。

## 13. よくある間違い

- `/` で結合しただけでファイルやフォルダが作成されると思う。
- 右辺が絶対パスでも左辺が維持されると思う。
- `resolve()` を存在確認として使用する。
- Windowsの `C:report.xlsx` を絶対パスだと思う。
- カレントディレクトリとスクリプトの保存場所を混同する。
- Pathオブジェクトを変更したつもりで、結合結果を変数に代入し忘れる。

```python
base = Path("data")
base / "report.xlsx"  # 結果を捨てている
print(base)            # data

base = base / "report.xlsx"  # 新しいオブジェクトを代入
```

## 14. 練習問題

Windowsのパス規則を使って、以下の結果を予想してから実行してください。

```python
from pathlib import PureWindowsPath

base = PureWindowsPath("C:/app")

for value in [
    "report.xlsx",
    "excel/report.xlsx",
    "D:/data/report.xlsx",
    "/data/report.xlsx",
    "../data/report.xlsx",
    "D:report.xlsx",
]:
    print(value, "->", base / value)
```

ポイントは、`..` が結合時には解決されないこと、ドライブのないルート付きパスと完全な絶対パスの違いです。

## 15. まとめ

- `/` はPathオブジェクトの演算子オーバーロードによるパス結合です。
- 結果は新しいPathオブジェクトです。
- 右辺が完全な絶対パスの場合は左辺が無視されます。
- Windowsのルート付きパスやドライブ相対パスには例外的な結合規則があります。
- `/` と `joinpath()` は同じ結合規則を持ちます。
- `resolve()` は結合とは別の操作です。
- 通常の相対パスと完全な絶対パスの両方を許可する設定では、次の簡潔なコードが便利です。

```python
return (BASE_DIR / file_path).resolve()
```

## 16. 参考資料

- [Python公式ドキュメント：pathlib](https://docs.python.org/ja/3/library/pathlib.html)
- [Python公式ドキュメント：データモデル（特殊メソッド）](https://docs.python.org/ja/3/reference/datamodel.html)
- [Python公式ドキュメント：os.path](https://docs.python.org/ja/3/library/os.path.html)

本資料は添付画像の説明を起点として、Pythonの一般的な仕様とWindows固有の注意点を補足したものです。Windows実機でのファイルシステム操作およびExcel連携の動作確認は行っていません。
