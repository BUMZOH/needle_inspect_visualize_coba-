# PythonによるExcel操作 ― xlwings・pywin32・VBAとネイティブAPIの活用

## 1. はじめに

Windows版Excelでは、xlwingsやpywin32を利用することで、VBAから操作できるExcelオブジェクトモデルのほとんどをPythonから操作できる。特にxlwingsの `.api` プロパティは、標準機能にない操作を実現するための重要な手段である。本資料では仕組み、コードの変換方法、調査方法、業務アプリでの注意点を整理する。

## 2. Excel操作の仕組み

```text
VBA ───────────────────────────┐
                               ↓
Python → xlwings → pywin32 → Excelオブジェクトモデル
       └────────→ pywin32 ──────↑
```

COM（Component Object Model）はWindowsでアプリケーション間の連携などに利用される仕組みである。ExcelはCOMを通じてApplication、Workbook、Worksheet、Rangeなどのオブジェクトを公開している。VBAはExcel内部から、PythonはCOMを通じて外部からこれらを操作する。

xlwingsはWindowsではpywin32を内部で利用し、Excel操作をPythonらしい記述にまとめている。`.api` はその内部のネイティブCOMオブジェクトを取得するプロパティであり、独自の命令体系ではない。ここでいうネイティブコードとは機械語ではなく、Excel固有のオブジェクトモデルを直接操作するコードを指す。

| 技術 | 役割 |
|---|---|
| VBA | Excel内部からオブジェクトモデルを操作する言語 |
| pywin32 | PythonからWindowsのCOMなどを利用するライブラリ |
| xlwings | Excel操作を簡潔に記述するライブラリ |
| xlwingsの `.api` | ネイティブオブジェクトへの入り口 |
| openpyxl | Excelファイルそのものを読み書きするライブラリ |

## 3. 4種類のコードの比較

A1セルに100を書き込む例を比較する。Python例は対象ブックが存在し、Sheet1があることを前提とする。

### 3.1 VBA

```vb
Worksheets("Sheet1").Range("A1").Value = 100
```

### 3.2 pywin32

```python
import win32com.client

excel = win32com.client.GetActiveObject("Excel.Application")
wb = excel.ActiveWorkbook
sheet = wb.Worksheets("Sheet1")
sheet.Range("A1").Value = 100
```

起動中のExcelに接続する例である。ActiveWorkbookはユーザーの操作で変わるため、実務では対象ブックを明示的に特定する。

### 3.3 xlwings標準機能

```python
import xlwings as xw

wb = xw.Book("sample.xlsx")
sheet = wb.sheets["Sheet1"]
sheet.range("A1").value = 100
```

### 3.4 xlwingsのapi

```python
import xlwings as xw

wb = xw.Book("sample.xlsx")
sheet = wb.sheets["Sheet1"]
sheet.api.Range("A1").Value = 100
```

`sheet.api` 以降はVBAのオブジェクトモデルとほぼ同じである。`sheet.range("A1").api.Value = 100` と書いてもよい。通常の値入力なら標準機能の方が簡潔である。

## 4. openpyxlとの根本的な違い

```text
openpyxl          → Excelファイル
xlwings / pywin32 → Excel.exe → Excelファイル
```

| 機能 | openpyxl | xlwings / pywin32（Windows COM） |
|---|---|---|
| セルの読み書き・書式設定 | 可能 | 可能 |
| Excelのインストール不要 | はい | いいえ |
| 起動中のExcelの操作 | 不可 | 可能 |
| 開いているブックへの直接転記 | 不可 | 可能 |
| Excelによる数式再計算 | 不可 | 可能 |
| VBAマクロ実行 | 不可 | 可能（セキュリティ設定に依存） |
| 画面・印刷・PDF出力 | 不可 | 可能 |
| ピボットテーブル作成・操作 | 制限あり | 可能 |

openpyxlは数式を書き込めるが、Excelの計算エンジンを持たない。マクロ付きファイルのVBAを保持する機能とマクロを実行する機能も別物である。開いているファイルをopenpyxlで直接上書きする運用は、ファイルロックや変更の競合があるため避ける。

## 5. VBAと完全に同じことができるか

Excelオブジェクトモデルの操作はほぼ可能だが、VBA言語そのものをPythonから直接実行するわけではない。VBAの組み込み関数や構文はPythonに置き換える。イベント処理はpywin32のCOMイベントなどで実現できるが、メッセージ処理などの設計が必要である。UserFormはTkinterなどで代替でき、既存のVBAマクロを呼び出す方法もある。Excel内部で実行されるVBAと外部プロセスからのCOM操作には、実行環境、速度、セキュリティ、利用可能な機能の差がある。

## 6. apiの仕様はどこで調べるか

最も重要な考え方は、**apiの先にある機能はExcel自身の機能である**ということである。xlwings公式サイトに個別のCOMメソッドが網羅されていないのは、Excelのオブジェクトモデルをそのまま利用する仕組みだからである。

| 資料 | 用途 |
|---|---|
| [xlwings Python API](https://docs.xlwings.org/en/stable/api/index.html) | 標準機能を調べる |
| [xlwings Missing Features](https://docs.xlwings.org/en/stable/missing_features.html) | apiの位置付けを理解する |
| [Microsoft Excel VBA オブジェクトモデル](https://learn.microsoft.com/ja-jp/office/vba/api/overview/excel/object-model) | COMのメソッド、プロパティ、引数、戻り値を調べる |
| [Excel VBA 定数一覧](https://learn.microsoft.com/ja-jp/office/vba/api/overview/excel/enumerations) | VBA定数の数値を調べる |
| [pywin32ドキュメント](https://mhammond.github.io/pywin32/) | COMの呼び出し方、例外、スレッドを調べる |

調査の流れは次の通りである。

```text
実現したいExcel操作
    ↓
xlwings標準機能を調べる
    ├─ 可能 → 標準機能を使う
    └─ 不足 → VBAリファレンス・マクロ記録で調査
                  ↓
              .api を使って実装
                  ↓
              実際のExcelで検証
```

## 7. Excelオブジェクトの対応関係

| VBA / COM | xlwings | ネイティブオブジェクト |
|---|---|---|
| Application | app | app.api |
| Workbook | wb | wb.api |
| Worksheet | sheet | sheet.api |
| Range | rng | rng.api |
| Chart関連 | chart | chart.api（実体がChartかChartObjectか確認） |

```text
Application
  └─ Workbooks
       └─ Workbook
            └─ Worksheets
                 └─ Worksheet
                      └─ Range
```

`.api` でCOMオブジェクトを取得した後は、そのCOMオブジェクトのメソッドやプロパティを使用する。途中でxlwings独自の `.range()` や `.value` に戻ることはできない。元のxlwingsオブジェクトを別の変数に保持しておくと便利である。

## 8. VBAからPythonへの変換ルール

### 8.1 プロパティ

```vb
Range("A1").WrapText = True
```

```python
sheet.range("A1").api.WrapText = True
```

プロパティはオブジェクトの状態や設定値を表す。読み取り専用のものもある。

### 8.2 メソッドと名前付き引数

```vb
Worksheets("Sheet1").Protect Password:="1234"
```

```python
sheet.api.Protect(Password="1234")
```

メソッドはオブジェクトに対する操作である。Pythonでは呼び出しに括弧が必要で、名前付き引数は `=` を使う。COMラッパーによっては名前付き引数が使えない場合もあり、その際は型ライブラリや引数順を確認する。

| VBA | Python |
|---|---|
| `Password:="1234"` | `Password="1234"` |
| `True` / `False` | `True` / `False` |
| `' コメント` | `# コメント` |
| `Set obj = ...` | `obj = ...` |
| `Nothing` | `None`（対応する場合） |
| `With ... End With` | オブジェクトを変数に格納 |

VBAの省略引数、Empty、Null、Nothingは同じものではない。COMで引数を省略する必要がある場合は `pythoncom.Missing` なども検討する。VBAのコレクションは一般に1始まりだが、xlwingsのPython式インデックスは0始まりである。

### 8.3 VBA定数

```vb
Range("A1").HorizontalAlignment = xlCenter
```

```python
sheet.range("A1").api.HorizontalAlignment = -4108
```

数値を直接書くと意味が分かりにくいため、名前付き定数を優先する。

```python
from xlwings.constants import HAlign

sheet.range("A1").api.HorizontalAlignment = HAlign.xlHAlignCenter
```

VBAの定数名とxlwingsの定数名が異なることがある。Microsoftの列挙型一覧と実際のライブラリを確認する。pywin32では型ライブラリのラッパーを生成した環境で `win32com.client.constants` を利用できる場合もある。

## 9. apiの具体例

以下は前節までの `wb` と `sheet` が取得済みであることを前提とする。

### 9.1 文字列の折り返し

```python
sheet.range("A1").api.WrapText = True
```

### 9.2 入力規則

```python
from xlwings.constants import DVType

validation = sheet.range("A1").api.Validation
validation.Delete()
validation.Add(Type=DVType.xlValidateList, Formula1="OK,NG")
```

既存の入力規則を置き換える例である。削除が必要か確認し、リスト区切り文字の地域設定にも注意する。

### 9.3 印刷範囲

```python
sheet.api.PageSetup.PrintArea = "$A$1:$H$30"
```

### 9.4 シート保護

```python
sheet.api.Protect(Password="1234")
```

シート保護は誤操作防止であり、強固な情報セキュリティ対策ではない。

### 9.5 ウィンドウ最大化

```python
from xlwings.constants import WindowState

wb.app.api.WindowState = WindowState.xlMaximized
```

`xlMaximized` は -4137 である。

### 9.6 既存VBAマクロの実行

```python
macro = wb.macro("Module1.CreateReport")
macro()
```

これはxlwings標準機能である。マクロが存在するブック（通常はxlsmなど）と実行許可が必要である。既存マクロを呼び出すことと、PythonからCOMを直接操作することは区別する。

## 10. Excelのマクロ記録機能による調査

1. Excelの「開発」タブを開く（表示されていなければリボンのユーザー設定で有効化する）。
2. 「マクロの記録」を開始する。
3. 実現したい操作を手動で行う。
4. 記録を終了する。
5. Alt + F11でVBAエディタを開く。
6. 記録されたコードを確認する。
7. 必要なメソッドやプロパティをVBAリファレンスで調べ、Pythonへ変換する。

記録コードの例：

```vb
Sub Macro1()
    Range("A1").Select
    With Selection
        .HorizontalAlignment = xlCenter
        .VerticalAlignment = xlCenter
        .WrapText = True
        .ShrinkToFit = False
    End With
End Sub
```

Pythonへの変換：

```python
from xlwings.constants import HAlign, VAlign

rng = sheet.range("A1").api
rng.HorizontalAlignment = HAlign.xlHAlignCenter
rng.VerticalAlignment = VAlign.xlVAlignCenter
rng.WrapText = True
rng.ShrinkToFit = False
```

マクロ記録にはSelect、Selection、Activateなどが多く登場する。対象を直接指定できる場合は不要である。記録されるすべての設定を再現する必要もない。必要な処理だけ抽出する。ただしFreezePanesなど、アクティブウィンドウや選択状態に依存する機能もある。すべてのExcel操作が記録できるわけではない。

## 11. VBAエディタのオブジェクトブラウザー

Alt + F11でVBAエディタを開き、F2を押す。ライブラリをExcelに絞り、Range、Worksheet、WrapTextなどを検索する。クラス、メンバー、引数、戻り値、定数の情報を確認できる。F1からヘルプを参照できる場合もある。インストール済みExcelの型ライブラリを調べられる点が便利である。

## 12. Pythonから調査する方法

```python
print(type(sheet))
print(type(sheet.api))
print(dir(sheet.api))
```

出力される型は環境によって異なるが、xlwingsのSheetとpywin32のCOMラッパーの違いを確認できる。COMは動的に属性を解決することがあるため、dir()ですべての機能が表示されるとは限らない。VS Codeの補完やhelp()も同様であり、公式リファレンスを優先する。

```python
from xlwings import constants
from xlwings.constants import HAlign

print(dir(constants))
print(dir(HAlign))
print(HAlign.xlHAlignCenter)  # -4108
```

Jupyter Notebookで小さな操作を試す方法も有効である。ただし実際のExcelブックを変更するので、練習用ファイルを使用する。

## 13. 検索キーワードの工夫

| 操作 | 検索キーワード |
|---|---|
| セルの折り返し | Excel VBA WrapText |
| 印刷範囲 | Excel VBA PageSetup PrintArea |
| シート保護 | Excel VBA Worksheet Protect |
| ウィンドウ固定 | Excel VBA FreezePanes |
| ピボットテーブル | Excel VBA PivotTable |
| PythonでのCOM呼び出し | pywin32 Excel PageSetup |
| 定数 | Excel VBA XlHAlign |
| COMエラー | pywin32 Excel COM error |

xlwings apiという語だけに限定しない。Excel VBAで機能の仕様を調べ、pywin32でPythonからの呼び出し方を調べると効率がよい。

## 14. AIへの依頼方法

次のように依頼すると、調査の方向性が明確になる。

> Windows環境でxlwingsを使ってExcelを操作しています。まずxlwings標準機能で実現できるか確認してください。標準機能で不足する場合はapiプロパティを利用してください。MicrosoftのExcel VBAオブジェクトモデルリファレンスを参照し、メソッド、プロパティ、引数、定数を解説してください。VBAマクロの呼び出しではなく、PythonからCOMを直接操作する方式としてください。

マクロ記録で生成したVBAコードを添付し、不要なSelectなどを除去して変換するよう依頼してもよい。AIの提案は実際のExcelで検証する。

## 15. xlwingsとpywin32の使い分け

| 項目 | xlwings | pywin32 |
|---|---|---|
| 読みやすさ | Pythonらしく簡潔 | COMに近い |
| 詳細なExcel操作 | api経由で可能 | 直接可能 |
| VBA知識の活用 | 可能 | 可能 |
| Excel以外のCOM操作 | 主目的ではない | 可能 |
| OS | Windows、macOS（一部機能差あり） | Windows |

標準機能とapiは混在できる。

```python
import xlwings as xw

wb = xw.Book("sample.xlsx")
sheet = wb.sheets["Sheet1"]

sheet.range("A1").value = "検査結果"
sheet.range("A2").value = "異常発生"
sheet.range("A2").api.WrapText = True
sheet.api.PageSetup.PrintArea = "$A$1:$H$30"
wb.save()
```

Excel以外のCOM操作や詳細なイベント制御などが必要ならpywin32の直接利用も検討する。macOSのapiはWindowsのCOMとは異なるため、本資料のコードはWindows専用と考える。

## 16. 設備データ収集アプリへの応用

検査装置の異常履歴をExcelに転記する場合、対象ブックが開いていなければ開き、開いていればそのブックを取得し、データを追記して保存する。ユーザーが開いたExcelは勝手に閉じない。対象ブックはActiveWorkbookに頼らず、フルパスなどで特定する。複数のExcelインスタンスで同名ブックが開いている場合も考慮する。

複数セルへの転記は可能な限り一括で行う。

```python
sheet.range("B2:H2").value = [[
    "2026-12-30 08:00:00", 412, "ABC123", "LOT001",
    "寸法検査", 100, 2000,
]]
wb.save()
```

固定行への書き込みを示す練習例であり、実務では追記行の決定、JSONの列対応、日時型、保存結果の確認などが必要である。

## 17. 業務アプリでの注意点

| 状況 | 対策 |
|---|---|
| セル編集中・ダイアログ表示中 | COM呼び出しが拒否・待機される可能性を考慮する |
| 複数Excelインスタンス | 対象ブックを明示的に特定する |
| ユーザーがExcelを閉じた | COMオブジェクトを再取得する |
| 読み取り専用 | `wb.api.ReadOnly` などで確認する |
| 保存失敗 | 例外を記録し、再試行や通知を設計する |
| 大量のセル操作 | 範囲単位でまとめて読み書きする |
| マクロ実行 | 信頼できるマクロとセキュリティ設定を確認する |

### 17.1 マルチスレッドとCOM

COMオブジェクトをスレッド間でそのまま共有しない。Excel操作専用スレッドを用意し、Queueで通常のPythonデータを渡す構成が扱いやすい。COMを使用するワーカースレッドでは初期化と終了処理を適切に行い、同じスレッド内でExcelオブジェクトを取得・使用・解放する。

```python
import pythoncom
import xlwings as xw


def write_excel(path):
    pythoncom.CoInitialize()
    try:
        wb = xw.Book(path)
        try:
            wb.sheets["Sheet1"].range("A1").value = 100
            wb.save()
        finally:
            del wb
    finally:
        pythoncom.CoUninitialize()
```

これは初期化の最小例であり、再試行やExcelの所有権管理は含まない。TkinterのUI操作はメインスレッドで行い、Excel処理の結果はQueueとafter()で受け取る。COMのイベントを扱う場合はメッセージポンプなど追加の設計が必要になる。

### 17.2 DBとExcelの整合性

SQLiteへの異常履歴登録とExcel保存は別々の処理であり、単一のDBトランザクションではまとめられない。DBを正式な記録とし、Excelへの転記失敗を記録して再処理できる設計が望ましい。保存結果が不明な状態で無条件に追記を再試行すると二重記録になるため、履歴IDなどで重複を防ぐことも検討する。

## 18. 今後の開発標準案

- 原則としてxlwings標準機能を使用する。
- 不足する機能だけapiを使用する。
- apiの仕様はMicrosoftのVBAリファレンスで調べる。
- マクロ記録とオブジェクトブラウザーを積極的に利用する。
- VBA定数は可能な限り名前付き定数で記述する。
- 不必要なSelect、Activate、ActiveWorkbookへの依存を避ける。
- COMオブジェクトのスレッド間共有を避ける。
- 実際のWindows版Excelで動作確認する。

## 19. まとめ

**xlwingsのapiは、Excelのオブジェクトモデルへの入り口である。**

xlwingsでできることは何か、という視点だけでなく、Excel自身にその機能があるか、COM経由で利用できるか、という視点で考える。VBAの公式資料、既存コード、書籍、マクロ記録はPythonによるExcel操作でも有用な資産である。xlwingsの使いやすさとpywin32の自由度を両立させることができる。

本資料のコードはWindows版Excelを前提とした解説用サンプルであり、実機での動作確認およびリンク先の最新状態の再確認は行っていない。Excelやライブラリのバージョン、地域設定、COMラッパーによって動作が異なる場合がある。
